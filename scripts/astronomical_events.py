"""Bounded scheduling of modeled markers and independently sourced celestial events."""
from dataclasses import dataclass

from .calendar_recurrence import DateRule
from .campaign_calendar import CampaignMoment, validate_range
from .celestial_cycles import SEASON_REFERENCES

ECLIPSE_ALIGNMENTS = {"solar eclipse": "conjunction", "lunar eclipse": "opposition"}
EVENT_TYPES = frozenset((
    *ECLIPSE_ALIGNMENTS, "meteor shower", "solstice", "equinox", "rare alignment", "other",
))


@dataclass(frozen=True)
class EclipseGeometry:
    """Independently supplied syzygy and orbital-node geometry for one eclipse."""

    maximum: CampaignMoment
    syzygy: str
    node_distance_degrees: float
    node_limit_degrees: float

    def __post_init__(self):
        if not isinstance(self.maximum, CampaignMoment) or self.syzygy not in ECLIPSE_ALIGNMENTS.values():
            raise ValueError("eclipse geometry requires a campaign instant and syzygy")
        if (type(self.node_distance_degrees) not in (int, float)
                or type(self.node_limit_degrees) not in (int, float)
                or not 0 <= self.node_distance_degrees <= 90
                or not 0 < self.node_limit_degrees <= 90):
            raise ValueError("invalid eclipse node geometry")


@dataclass(frozen=True)
class EventSchedule:
    """A sourced first event interval with an optional calendar recurrence."""

    event_id: str
    event_type: str
    start: CampaignMoment
    end: CampaignMoment
    orbital_basis: str
    visibility_region: str
    prediction_status: str
    verification_status: str
    source_refs: tuple[str, ...]
    recurrence: DateRule | None = None
    eclipse: EclipseGeometry | None = None

    def __post_init__(self):
        validate_range(self.start, self.end)
        if self.start == self.end:
            raise ValueError("an event needs a positive duration")
        if self.event_type not in EVENT_TYPES:
            raise ValueError("invalid astronomical event type")
        if any(not isinstance(value, str) or not value.strip()
               for value in (self.event_id, self.orbital_basis, self.visibility_region)):
            raise ValueError("an event needs an identifier, basis and visibility region")
        if (self.prediction_status not in ("modeled", "predicted", "scheduled", "unpredicted")
                or self.verification_status not in ("unverified", "observed")):
            raise ValueError("invalid astronomical event status")
        if (not isinstance(self.source_refs, tuple) or not self.source_refs
                or any(not isinstance(source, str) or not source.strip() for source in self.source_refs)):
            raise ValueError("an event needs source references")
        if self.recurrence is not None:
            if not isinstance(self.recurrence, DateRule) or self.recurrence.anchor != self.start:
                raise ValueError("event recurrence must be anchored at the first start")
            if self.verification_status == "observed":
                raise ValueError("observation applies to a single event occurrence")
        if self.event_type in ECLIPSE_ALIGNMENTS:
            geometry = self.eclipse
            if (not isinstance(geometry, EclipseGeometry) or self.recurrence is not None
                    or geometry.syzygy != ECLIPSE_ALIGNMENTS[self.event_type]
                    or geometry.node_distance_degrees > geometry.node_limit_degrees
                    or not self.start <= geometry.maximum < self.end):
                raise ValueError("an eclipse needs matching syzygy and sufficient node alignment in its interval")
        elif self.eclipse is not None:
            raise ValueError("eclipse geometry is only for eclipses")


@dataclass(frozen=True)
class AstronomicalEvent:
    occurrence_id: str
    start: CampaignMoment
    end: CampaignMoment
    schedule: EventSchedule


def _season_schedules():
    schedules = []
    for northern, southern, kind, month, day in SEASON_REFERENCES:
        start = CampaignMoment.from_month(1, month, day, 12)
        schedules.append(EventSchedule(
            f"northern-{northern}-{kind}", kind, start, start.add(minutes=1),
            f"annual reference, northern {northern} and southern {southern}",
            "global calendar marker", "modeled", "unverified",
            ("docs/celestial-cycles.md#solar-model",), recurrence=DateRule("annual", start),
        ))
    return tuple(schedules)


SEASON_SCHEDULES = _season_schedules()


def upcoming_events(start, end, schedules=(), *, include_seasons=True):
    """Project events starting in [start, end), without creating observations."""
    validate_range(start, end)
    registry = (*SEASON_SCHEDULES, *schedules) if include_seasons else tuple(schedules)
    identifiers = set()
    events = []
    for schedule in registry:
        if not isinstance(schedule, EventSchedule):
            raise ValueError("registry entries must be event schedules")
        if schedule.event_id in identifiers:
            raise ValueError(f"duplicate astronomical event id: {schedule.event_id}")
        identifiers.add(schedule.event_id)
        duration = schedule.start.minutes_until(schedule.end)
        if schedule.recurrence is None:
            starts = (schedule.start,) if start <= schedule.start < end else ()
        else:
            starts = (item.start for item in schedule.recurrence.occurrences(start, end))
        for moment in starts:
            events.append(AstronomicalEvent(
                f"{schedule.event_id}@{moment.absolute_minute}", moment,
                moment.add(minutes=duration), schedule,
            ))
    return tuple(sorted(events, key=lambda event: (event.start, event.occurrence_id)))

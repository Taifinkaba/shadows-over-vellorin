"""Read-only holiday and personal scheduling on the campaign calendar."""
from dataclasses import dataclass, field
import re

if __package__:
    from .calendar_recurrence import DateRule, Occurrence
    from .campaign_calendar import CampaignMoment, MINUTES_PER_DAY, integer, month_day, month_number, validate_range
else:
    from calendar_recurrence import DateRule, Occurrence
    from campaign_calendar import CampaignMoment, MINUTES_PER_DAY, integer, month_day, month_number, validate_range


SCOPE_LEVELS = frozenset({
    "worldwide", "continent", "kingdom", "region", "settlement", "religion",
    "culture", "species", "guild", "profession", "family", "person", "business",
})
EVENT_KINDS = frozenset({
    "birthday", "relationship-anniversary", "wedding-anniversary", "wedding",
    "memorial", "family-reunion", "romantic-date", "medical-appointment",
    "business-meeting", "training", "leave-request", "vacation",
    "personal-celebration", "private-reminder", "community-activity",
    "holiday-celebration",
})
CELESTIAL_KINDS = frozenset({
    "full-moon", "new-moon", "solstice", "equinox", "meteor-shower", "eclipse",
})
EVENT_STATUSES = frozenset({"scheduled", "cancelled", "completed"})
IDENTIFIER = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass(frozen=True)
class Schedule:
    """A calendar rule, optionally restricted to one month or linked to astronomy."""
    rule: DateRule | None = None
    annual_month: str | None = None
    duration_minutes: int | None = None
    celestial_kind: str | None = None
    celestial_ref: str | None = None

    def __post_init__(self):
        if self.annual_month is not None:
            month_number(self.annual_month)
            if self.rule is None or self.rule.kind != "nth-weekday":
                raise ValueError("an annual month needs an nth-weekday rule")
        if self.duration_minutes is not None:
            integer(self.duration_minutes, "event duration in minutes", 1)
            if self.rule is not None and self.rule.duration_days != 1:
                raise ValueError("specify duration in days or minutes")
        if self.celestial_kind is not None or self.celestial_ref is not None:
            if self.celestial_kind not in CELESTIAL_KINDS or not self.celestial_ref:
                raise ValueError("a celestial dependency needs a kind and source reference")
            if self.rule is not None and self.rule.kind != "once":
                raise ValueError("resolve a celestial dependency with a sourced one-time date")

    @property
    def unresolved(self):
        return self.rule is None

    @property
    def length_minutes(self):
        if self.duration_minutes is not None:
            return self.duration_minutes
        return self.rule.duration_days * MINUTES_PER_DAY

    def occurrence_at(self, start):
        return Occurrence(
            start,
            start.add(minutes=self.length_minutes),
            start.add(days=-self.rule.preparation_days),
        )

    def starts(self, start, end):
        if self.rule is None:
            return
        selected_month = month_number(self.annual_month) if self.annual_month is not None else None
        for occurrence in self.rule.occurrences(start, end):
            if selected_month is None or month_day(occurrence.start.annual_day)[0] == selected_month:
                yield occurrence.start


@dataclass(frozen=True)
class Adoption:
    """All selectors must match. Alternative participation scopes use separate rows."""
    selectors: dict[str, tuple[str, ...]]
    source_refs: tuple[str, ...]

    def __post_init__(self):
        if (not self.selectors or not self.source_refs
                or set(self.selectors) - SCOPE_LEVELS
                or any(not ids for ids in self.selectors.values())
                or ("worldwide" in self.selectors and self.selectors != {"worldwide": ("all",)})):
            raise ValueError("invalid or unsourced holiday adoption scope")

    def matches(self, context):
        return "worldwide" in self.selectors or all(
            not set(ids).isdisjoint(context.get(level, ()))
            for level, ids in self.selectors.items()
        )


@dataclass(frozen=True)
class Audience:
    """Viewer identities are exact persona IDs supplied by the authorized caller."""
    visibility: str = "private"
    reader_ids: tuple[str, ...] = ()

    def __post_init__(self):
        if self.visibility not in {"public", "private"}:
            raise ValueError("invalid calendar visibility")
        if self.visibility == "public" and self.reader_ids:
            raise ValueError("public visibility does not use private reader IDs")

    def includes(self, viewer_id):
        return self.visibility == "public" or (viewer_id is not None and viewer_id in self.reader_ids)


@dataclass(frozen=True)
class Holiday:
    id: str
    name: str
    description: str
    schedule: Schedule
    source_refs: tuple[str, ...]
    canon_status: str
    verification_status: str
    adoption: tuple[Adoption, ...] = ()
    audience: Audience = field(default_factory=lambda: Audience("public"))
    attendance_optional: bool = True
    traditions: tuple[str, ...] = ()
    food_and_drinks: tuple[str, ...] = ()
    clothing: tuple[str, ...] = ()
    gift_customs: tuple[str, ...] = ()
    community_activities: tuple[str, ...] = ()
    business_implications: tuple[str, ...] = ()
    travel_implications: tuple[str, ...] = ()

    def eligible(self, context):
        return any(adoption.matches(context) for adoption in self.adoption)


@dataclass(frozen=True)
class Invitation:
    persona_id: str
    response: str = "pending"

    def __post_init__(self):
        if not self.persona_id or self.response not in {"pending", "accepted", "declined"}:
            raise ValueError("invalid calendar invitation")


@dataclass(frozen=True)
class EventChange:
    """An explicit change to one occurrence, keyed to its original start."""
    original_start: CampaignMoment
    source_refs: tuple[str, ...]
    status: str = "scheduled"
    new_start: CampaignMoment | None = None

    def __post_init__(self):
        if not self.source_refs or self.status not in EVENT_STATUSES:
            raise ValueError("event changes need source evidence and a valid status")


@dataclass(frozen=True)
class ScheduledEvent:
    id: str
    name: str
    kind: str
    schedule: Schedule
    organizer_id: str
    source_refs: tuple[str, ...]
    audience: Audience = field(default_factory=Audience)
    invitations: tuple[Invitation, ...] = ()
    changes: tuple[EventChange, ...] = ()
    related_owner_ids: tuple[str, ...] = ()
    holiday_id: str | None = None
    eligibility: tuple[Adoption, ...] = ()

    def __post_init__(self):
        if (not IDENTIFIER.fullmatch(self.id) or not self.name.strip()
                or not self.organizer_id or not self.source_refs or self.kind not in EVENT_KINDS):
            raise ValueError("event needs an ID, name, organizer, supported kind and evidence")
        if (self.kind == "holiday-celebration") != (self.holiday_id is not None):
            raise ValueError("a holiday celebration needs its holiday definition ID")
        if len({item.persona_id for item in self.invitations}) != len(self.invitations):
            raise ValueError("duplicate invitation")
        if len({change.original_start for change in self.changes}) != len(self.changes):
            raise ValueError("duplicate occurrence change")
        for change in self.changes:
            original = change.original_start
            if not any(self.schedule.starts(original, original.add(minutes=1))):
                raise ValueError("change does not identify an original occurrence")
            if change.new_start is not None:
                self.schedule.occurrence_at(change.new_start)

    def visible_to(self, viewer_id):
        return (self.audience.includes(viewer_id) or self.organizer_id == viewer_id
                or any(item.persona_id == viewer_id for item in self.invitations))


@dataclass(frozen=True)
class CalendarOccurrence:
    entry_id: str
    name: str
    original_start: CampaignMoment
    window: Occurrence
    status: str
    days_until: int

    @property
    def rescheduled(self):
        return self.original_start != self.window.start


def _window_results(entry, start, end, *, include_preparation, changes, status):
    schedule = entry.schedule
    if schedule.unresolved or start == end:
        return
    # A running occurrence can begin before the query. Preparation can begin
    # inside the query for an occurrence whose actual start lies after it.
    earliest = CampaignMoment.from_minutes(max(0, start.absolute_minute - schedule.length_minutes + 1))
    latest = end.add(days=schedule.rule.preparation_days) if include_preparation else end
    exceptions = {item.original_start: item for item in changes}
    candidates = (
        (original, original, status)
        for original in schedule.starts(earliest, latest)
        if original not in exceptions
    )
    revised = (
        (item.original_start, item.new_start or item.original_start, item.status)
        for item in changes
    )
    for items in (candidates, revised):
        for original, effective, occurrence_status in items:
            window = schedule.occurrence_at(effective)
            opens = window.preparation_deadline if include_preparation else window.start
            if opens < end and start < window.end:
                yield CalendarOccurrence(
                    entry.id, entry.name, original, window, occurrence_status,
                    start.days_until(window.start),
                )


def _occurrence_order(item):
    return item.window.start, item.entry_id, item.original_start


def holiday_occurrences(holidays, start, end, *, context=None, viewer_id=None,
                        catalog=False, include_preparation=False):
    """Return locally adopted projections, or visible definitions in catalog mode."""
    validate_range(start, end)
    scope = context or {}
    results = (
        item
        for holiday in holidays
        if holiday.audience.includes(viewer_id) and (catalog or holiday.eligible(scope))
        for item in _window_results(
            holiday, start, end, include_preparation=include_preparation,
            changes=(), status="projected",
        )
    )
    return sorted(results, key=_occurrence_order)


def event_occurrences(events, start, end, *, viewer_id=None, context=None,
                      include_preparation=False, statuses=frozenset({"scheduled"})):
    """Return scheduled events visible to one exact persona or the public."""
    validate_range(start, end)
    scope = context or {}
    results = (
        item
        for event in events
        if event.visible_to(viewer_id)
        and (not event.eligibility or any(adoption.matches(scope) for adoption in event.eligibility))
        for item in _window_results(
            event, start, end, include_preparation=include_preparation,
            changes=event.changes, status="scheduled",
        )
        if item.status in statuses
    )
    return sorted(results, key=_occurrence_order)

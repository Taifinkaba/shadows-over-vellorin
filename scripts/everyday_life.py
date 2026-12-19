"""Activity opportunities and authorized downtime review on the campaign clock."""
from collections import defaultdict
from dataclasses import dataclass

if __package__:
    from .agency import schedule_conflicts, tick
    from .agency_context import agency_context
    from .campaign_calendar import CampaignMoment, MINUTES_PER_DAY, validate_range
    from .cultural_calendar import ScheduledEvent, event_occurrences
    from .seasonal_ecology import daily_hour_match, seasonal_window
    from .validate import read_json
else:
    from agency import schedule_conflicts, tick
    from agency_context import agency_context
    from campaign_calendar import CampaignMoment, MINUTES_PER_DAY, validate_range
    from cultural_calendar import ScheduledEvent, event_occurrences
    from seasonal_ecology import daily_hour_match, seasonal_window
    from validate import read_json


MAX_DOWNTIME_DAYS = 90
CATEGORIES = frozenset({"domestic", "social", "recreation", "development", "rest", "work", "community"})
STATUS = frozenset({"scheduled", "attempted", "completed", "cancelled"})
PROGRESSION_REVIEW = frozenset({"meaningful-practice", "training", "professional-work", "discovery"})


def activity_opportunities(profiles, local, *, category=None, interests=None, skills=None,
                           permissions=None, resources=None, viewer_id=None, location_verified=None):
    """Read an activity menu for one site, leaving permission and access evidence explicit."""
    result = []
    for profile in profiles:
        if ((category is not None and profile["category"] != category)
                or (interests is not None and profile["id"] not in interests)
                or (profile.get("visibility", "public") == "private"
                    and (viewer_id is None or viewer_id not in profile.get("reader_ids", ())))):
            continue
        if profile.get("locations") and local.location_id not in profile["locations"]:
            continue
        if profile.get("regions") and local.region_id not in profile["regions"]:
            continue
        restricted_weather = profile.get("avoid_weather", ())
        conditions = local.environment
        tags = set(conditions.get("ground_conditions", ())) | set(conditions.get("warnings", ()))
        limits = {
            "site": location_verified,
            "season": seasonal_window(profile.get("windows"), local) if profile.get("windows") else True,
            "weather": (not bool(tags.intersection(restricted_weather)) if local.weather_status not in {"unestablished", "unresolved"} else None)
            if restricted_weather else True,
        }
        if profile.get("hours"):
            limits["hours"] = daily_hour_match(profile["hours"], local.at)
        for field, available in (("skills", skills), ("permissions", permissions), ("resources", resources)):
            required = profile.get(field)
            limits[field] = (None if available is None else set(required) <= set(available)) if required else True
        status = "unsuitable" if False in limits.values() else "unresolved" if None in limits.values() else "available"
        result.append({
            "id": profile["id"], "category": profile["category"], "description": profile["description"],
            "status": status, "conditions": limits, "duration_minutes": profile.get("duration_minutes"),
            "optional_resources": profile.get("optional_resources", ()),
            "expected_cost_cp": profile.get("expected_cost_cp"),
            "potential_outcomes": profile.get("potential_outcomes", ()),
            "source_refs": profile["source_refs"],
        })
    return tuple(result)


def _agency_slot(row):
    status = row["current_status"]
    stamp = row.get("actual_start") if status == "active" else row.get("planned_start")
    start = tick(stamp) if status in {"active", "scheduled"} else None
    duration = row.get("estimated_duration")
    return (start, start + duration) if start is not None and duration is not None else None


def npc_availability(root, actor, start, end, *, viewer_id, appointments=(),
                     location_confirmed=None, health_allows=None, capacity_confirmed=None):
    """Use the actor's independent agenda, the viewer's knowledge and exact-persona appointments."""
    validate_range(start, end)
    # The agency authority accepts reviewed public handles only. Other personas do not
    # inherit the handle's social context.
    privacy = read_json(root / "state/relationships/registry.json")
    perception = viewer_id if viewer_id in privacy["public_identity_refs"] else None
    agency = agency_context(root, actor, persona=perception)
    rows = []
    unknown_commitment = False
    for commitment in agency["activities"]:
        if commitment["current_status"] not in {"active", "scheduled"}:
            continue
        span = _agency_slot(commitment)
        if span is None:
            day = commitment.get("planned_start")
            if not day or (start.year, start.annual_day) <= (day["year"], day["day"]) <= (end.year, end.annual_day):
                unknown_commitment = True
        elif span[0] < end.absolute_minute and start.absolute_minute < span[1]:
            rows.append(commitment["activity_id"])
    calendar = []
    for event in appointments:
        invitation = next((item for item in event.invitations if item.persona_id == actor), None)
        if event.organizer_id == actor or (invitation and invitation.response == "accepted"):
            calendar.extend(event_occurrences([event], start, end, viewer_id=viewer_id))
    factors = (location_confirmed, health_allows, capacity_confirmed)
    status = ("busy" if rows or calendar else "unavailable" if False in factors else
              "unresolved" if unknown_commitment or None in factors else "available-for-invitation")
    return {"actor_id": actor, "status": status, "commitment_refs": tuple(rows),
            "appointments": tuple(calendar), "perception": agency["perception"],
            "ambitions": agency["long_term_ambitions"]}


@dataclass(frozen=True)
class ActivityBooking:
    """An evidenced booking, attempt or completion pointing at the actual event owner."""
    event: ScheduledEvent
    participants: tuple[str, ...]
    location_id: str
    status: str = "scheduled"
    outcome_ref: str | None = None
    played_at: CampaignMoment | None = None

    def __post_init__(self):
        accepted = {invite.persona_id for invite in self.event.invitations if invite.response == "accepted"}
        if (self.status not in STATUS or not self.location_id or not self.participants
                or len(self.participants) != len(set(self.participants))
                or not set(self.participants) <= accepted | {self.event.organizer_id}
                or (self.status in {"attempted", "completed"}) != bool(self.outcome_ref)
                or bool(self.outcome_ref) != isinstance(self.played_at, CampaignMoment)):
            raise ValueError("activity status, participants and actual evidence must agree")


def close_activity_review(activities, last_played, *, authorized_play=False, resolved_refs=(), previously_used=()):
    """Filter to actual evidenced outcomes and reject replays before owner reconciliation."""
    if authorized_play is not True or not isinstance(last_played, CampaignMoment):
        raise ValueError("activity close requires the actual authorized final instant")
    resolved = set(resolved_refs)
    used = set(previously_used)
    actual = []
    for activity in activities:
        if activity.status not in {"attempted", "completed"}:
            continue
        if (activity.played_at > last_played or activity.outcome_ref not in resolved
                or activity.outcome_ref in used):
            raise ValueError("activity outcome is unsupported, duplicated or beyond played time")
        used.add(activity.outcome_ref)
        actual.append(activity)
    return tuple(actual)


def progression_review(activity, *, qualifying_basis=None):
    """Route evidenced play to the existing progression authority without awarding XP."""
    return ("character-progression" if activity.status == "completed"
            and qualifying_basis in PROGRESSION_REVIEW else None)


@dataclass(frozen=True)
class DowntimeSlot:
    activity_id: str
    actors: tuple[str, ...]
    location_id: str
    start: CampaignMoment
    end: CampaignMoment
    source_ref: str
    concurrency_ref: str | None = None

    def __post_init__(self):
        validate_range(self.start, self.end)
        if (self.start == self.end or not all((self.activity_id, self.actors, self.location_id, self.source_ref))
                or len(set(self.actors)) != len(self.actors)):
            raise ValueError("a downtime slot requires distinct actors and a sourced, positive interval")


@dataclass(frozen=True)
class DowntimePlan:
    start: CampaignMoment
    end: CampaignMoment
    authority_ref: str
    slots: tuple[DowntimeSlot, ...]

    @property
    def elapsed_minutes(self):
        return self.start.minutes_until(self.end)

    def snapshot(self):
        """Serialize proposed slots only, for caller-owned storage."""
        return {"start": self.start.stamp(), "end": self.end.stamp(), "authority_ref": self.authority_ref,
                "slots": [{"activity_id": slot.activity_id, "actors": list(slot.actors),
                           "location_id": slot.location_id, "source_ref": slot.source_ref,
                           "concurrency_ref": slot.concurrency_ref, "start": slot.start.stamp(),
                           "end": slot.end.stamp()} for slot in self.slots]}


def plan_downtime(start, end, slots, *, now, authorized_play=False, authority_ref=None,
                  actor_permissions=(), agency_commitments=(), concurrency_limits=None,
                  company_authority=None, company_ids=(), legion_authority=None, legion_ids=()):
    """Check bounded elapsed time, consent and sourced concurrency. Never advance the clock."""
    validate_range(start, end)
    if (authorized_play is not True or not authority_ref or start != now
            or not 0 < start.minutes_until(end) <= MAX_DOWNTIME_DAYS * MINUTES_PER_DAY):
        raise ValueError("downtime needs authorized play, the current clock and a bounded interval")
    slots = tuple(slots)
    if len(slots) > 256 or len({slot.activity_id for slot in slots}) != len(slots):
        raise ValueError("limit downtime processing to distinct relevant activity IDs")
    permitted = set(actor_permissions)
    concurrency_limits = concurrency_limits or {}
    if any(type(limit) is not int or limit < 2 for limit in concurrency_limits.values()):
        raise ValueError("concurrency needs an existing per-actor capacity of at least two")
    slots_by_actor = defaultdict(list)
    company = set(company_ids) | {"crossroads-company"}
    legion = set(legion_ids) | {"shadow-legion"}
    rows = []
    for slot in slots:
        actors = set(slot.actors)
        if (slot.start < start or slot.end > end or not actors <= permitted
                or (actors & company and company_authority != "garrun-flintbeard")
                or (actors & legion and not legion_authority)
                or (slot.concurrency_ref is not None and any(
                    (actor, slot.concurrency_ref) not in concurrency_limits for actor in actors
                ))):
            raise ValueError("downtime slot lacks interval, participant, company or capability authority")
        for actor in actors:
            slots_by_actor[actor].append(slot)
        rows.append(dict(
            current_status="scheduled", planned_start=slot.start.stamp(),
            estimated_duration=slot.start.minutes_until(slot.end), actor_ids=slot.actors,
            exclusive=slot.concurrency_ref is None, location_id=slot.location_id,
        ))
    agency_commitments = tuple(agency_commitments)
    schedule_conflicts([*agency_commitments, *rows])
    for actor, booked in slots_by_actor.items():
        external = [span for row in agency_commitments if actor in row["actor_ids"]
                    if (span := _agency_slot(row)) is not None]
        boundaries = {slot.start.absolute_minute for slot in booked}
        boundaries.update(start_minute for start_minute, _ in external)
        for at in boundaries:
            active = [slot for slot in booked if slot.start.absolute_minute <= at < slot.end.absolute_minute]
            if not active:
                continue
            count = len(active) + sum(left <= at < right for left, right in external)
            if count > 1:
                capabilities = {slot.concurrency_ref for slot in active}
                if len(capabilities) != 1 or count > concurrency_limits.get((actor, active[0].concurrency_ref), 0):
                    raise ValueError("simultaneous activity exceeds the actor's authorized capacity")
    return DowntimePlan(start, end, authority_ref, slots)


def restore_downtime(snapshot, **authorities):
    """Revalidate a saved proposal against current authorization and commitments."""
    start = CampaignMoment.from_stamp(snapshot["start"])
    end = CampaignMoment.from_stamp(snapshot["end"])
    slots = (
        DowntimeSlot(row["activity_id"], tuple(row["actors"]), row["location_id"],
                     CampaignMoment.from_stamp(row["start"]), CampaignMoment.from_stamp(row["end"]),
                     row["source_ref"], row["concurrency_ref"])
        for row in snapshot["slots"]
    )
    return plan_downtime(start, end, slots, authority_ref=snapshot["authority_ref"], **authorities)

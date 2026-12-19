"""Pure VLTS projections. Calendar stamps use the agency owner's canonical minute."""
from dataclasses import dataclass, replace
import json
import re
from hashlib import sha256

if __package__:
    from .agency import commitments, tick
    from .campaign_calendar import CampaignMoment
    from .validate import read_json, require
    from .reconcile_events import verify_batch
    from .shared_events import validate_ledger
else:
    from agency import commitments, tick
    from campaign_calendar import CampaignMoment
    from validate import read_json, require
    from reconcile_events import verify_batch
    from shared_events import validate_ledger


def routes(root, origin=None, destination=None, mode=None):
    """GM comparison only. Preserve qualifiers and direction including unapproved edges."""
    for entry in read_json(root / "index.json")["entries"]:
        if not entry["id"].startswith("route-"):
            continue
        text = (root / entry["path"]).read_text()
        edge = json.loads(re.search(r"```json\n(.*?)\n```", text, re.S)[1])
        for reverse in (False, True):
            a, b = edge["start"], edge["destination"]
            if reverse:
                if not edge["bidirectional"]:
                    continue
                a, b = b, a
            if (origin and origin != a) or (destination and destination != b):
                continue
            confirmed = edge["classification"] == "CONFIRMED CANON" and (
                not reverse or edge["reverse_status"] == "CONFIRMED CANON")
            yield dict(route=entry["id"], origin=a, destination=b, confirmed=confirmed,
                       reverse=reverse, evidence=edge, distance=edge["distance"],
                       estimates=[d for d in edge["durations"] if not reverse and (not mode or d["mode"] == mode)])


def atlas(origin, destination, mode):
    if __package__:
        from .worldforge import ACTIVE_EDITION, load_atlas, player_export, journey, straight_line
    else:
        from worldforge import ACTIVE_EDITION, load_atlas, player_export, journey, straight_line
    data = player_export(load_atlas(edition=ACTIVE_EDITION))
    return {"straight_line": straight_line(data, origin, destination),
            "planning_only": journey(data, origin, destination, mode, planning=True)}


def stamp(minutes):
    require(type(minutes) is int and minutes >= 0, "invalid minute")
    return CampaignMoment.from_minutes(minutes).stamp()


def estimate(start, parts):
    """Only add evidenced exact minute components. Unknown components keep ETA unknown."""
    at = tick(start)
    for name, minutes, source in parts:
        if minutes is None or at is None:
            return None
        require(name and source and type(minutes) is int and minutes >= 0, "unsupported estimate")
        at += minutes
    return stamp(at) if parts and at is not None else None


def conditions(**observations):
    allowed = {"terrain", "road", "weather", "season", "daylight", "jurisdiction", "hazard", "services"}
    require(observations.keys() <= allowed and all(value and source for value, source in observations.values()),
            "unsupported condition or modifier")
    return tuple(sorted(observations.items()))


def weather_inputs(projection):
    """Adapt an authorized weather snapshot to VLTS condition sources and planning inputs."""
    labels = tuple(projection["ground_conditions"])
    air = projection["air"]
    light = projection.get("illumination") or {}
    condition_id = projection.get("id")
    source = f"weather:{condition_id}" if condition_id else None
    details = {}
    if source:
        if projection["status"] == "modeled":
            details["weather"] = (projection["pattern"], source)
        if labels:
            details["road"] = (", ".join(labels), source)
        if light.get("astronomical_light"):
            details["daylight"] = (light["astronomical_light"], source)
    warnings = projection["warnings"]
    low_traction = {"mud", "ice", "standing-water", "packed-snow"}.intersection(labels)
    traction = "at risk" if low_traction else "check locally" if labels else None
    navigation = light.get("modeled_unlit_visibility_km")
    wetness = air["precipitation_type"]
    temperature = projection["temperature_c"]
    return dict(
        conditions=conditions(**details), road_conditions=labels, wagon_traction=traction,
        atmospheric_visibility_km=air["visibility_km"], unlit_visibility_km=navigation,
        travel_speed_review=bool(low_traction or warnings) if labels or warnings else None,
        navigation_difficulty="at risk" if navigation is not None and navigation <= 1 else None,
        river_crossing_review="check flood conditions" if "flood-risk" in warnings else None,
        campsite_review="check drainage and shelter" if wetness not in (None, "none") or low_traction else None,
        shelter_availability=None, water_availability=None,
        exposure=dict(temperature_c=temperature, wind_m_s=air["wind_m_s"], wetness=wetness,
                      ground_conditions=labels, available_shelter=None),
        animal_care=dict(temperature_c=temperature, wind_m_s=air["wind_m_s"], wetness=wetness,
                         traction=traction, endurance_review=bool(warnings) if temperature is not None else None,
                         water_requirements_review=None if temperature is None else temperature >= 30,
                         rest_requirements=None, shelter_availability=None),
    )


def clothing_inputs(assessment):
    """Use one exposure assessment alongside route evidence, without applying a modifier."""
    if __package__:
        from .environmental_exposure import gameplay_inputs
    else:
        from environmental_exposure import gameplay_inputs
    return gameplay_inputs(assessment)


ACTIVE = {"Traveling", "Temporarily stopped", "Resting", "Camping", "Delayed", "Interrupted",
          "Rerouted", "Returning", "Unresolved"}
EDGES = {"Proposed": {"Planning", "Cancelled"}, "Planning": {"Ready", "Cancelled"},
         "Ready": {"Planning", "Departed", "Cancelled"}, "Departed": ACTIVE | {"Arrived", "Cancelled"},
         **{key: ACTIVE | {"Arrived", "Cancelled"} for key in ACTIVE}}


@dataclass(frozen=True)
class Trip:
    key: str
    origin: str
    intended: str
    actors: tuple
    leader: str
    company: bool = False
    status: str = "Proposed"
    route: str | None = None
    point: str | None = None
    departure: int | None = None
    through: int | None = None
    target: str | None = None
    arrival: int | None = None
    actual: str | None = None
    records: tuple = ()


def step(trip, status, *, ref, source, at=None, position=None, edge=None, approvals=(),
         authorized_play=False, observations=(), activities=(), capacity=None, deadlines=()):
    require(status in EDGES.get(trip.status, ()) and trip.key and trip.origin and trip.intended
            and trip.leader in trip.actors and (not trip.company or trip.leader == "garrun-flintbeard")
            and ref and source and ref not in {r[0] for r in trip.records}, "invalid journey transition")
    require(len(set(trip.actors)) == len(trip.actors), "duplicate passenger")
    require(observations == conditions(**dict(observations)), "unverified observations")
    changes = {}
    if status in {"Ready", "Departed", "Returning", "Rerouted"}:
        require(edge and edge["confirmed"] is True and edge["origin"] == (trip.point or trip.origin)
                and edge["destination"] == (trip.origin if status == "Returning" else trip.intended)
                and {"choice", "access", "transport", "conditions", "leadership"} <= set(approvals),
                "unverified direction, transport or decision")
        changes.update(route=edge["route"], target=edge["destination"])
    if status == "Cancelled" and trip.departure is not None:
        require(position == trip.point and "withdrawal" in approvals, "confirm withdrawal in place")
    if status in {"Proposed", "Planning", "Ready", "Cancelled"} and trip.departure is None:
        require(at is None and position is None and not activities, "plan cannot move")
        end = None
    else:
        end = tick(at)
        require(authorized_play is True and end is not None and position, "actual evidence required")
        if status == "Departed":
            require(position == trip.origin and trip.route == edge["route"] and not activities,
                    "departure mismatch")
            changes.update(departure=end)
        else:
            require(trip.through is not None and end >= trip.through, "backdated segment")
            if status in {"Resting", "Camping", "Temporarily stopped"}:
                require(position == trip.point, "record movement before stopping")
            if position != trip.point or activities:
                require(end > trip.through, "elapsed interval required")
            if status in {"Returning", "Rerouted"}:
                require(position == trip.point, "reroute from last position")
            if status in {"Camping", "Resting"}:
                require("site" in approvals, "verify site")
            if status == "Arrived":
                require("arrival" in approvals and end > trip.departure, "arrival evidence required")
                require(position == trip.target or "alternate" in approvals, "unexpected destination")
                changes.update(arrival=end, actual=position)
            commitments(activities, capacity or {})
            for activity in activities:
                if activity.get("organization") == "shadow-legion":
                    require(all(activity.get(k) for k in ("directive", "members", "range_evidence",
                                                         "resource_evidence", "permission", "outcome")),
                            "unsupported Legion operation")
                require(activity["current_status"] == "active" and activity.get("travel_authority")
                        and trip.through <= tick(activity["actual_start"])
                        and tick(activity["actual_start"]) + activity["estimated_duration"] <= end,
                        "activity outside verified interval")
        changes.update(point=position, through=end)
    due = tuple(key for key, date in deadlines if end is not None and tick(date) is not None
                and trip.through is not None and trip.through < tick(date) <= end)
    record = (ref, status, source, end, position, changes.get("route", trip.route), observations, due)
    return replace(trip, status=status, records=trip.records + (record,), **changes)


def thought(start, end, mp, *, previous_end=None, duration_authority=None):
    require(duration_authority and type(mp) is int and mp >= 40 and tick(end) > tick(start)
            and (previous_end is None or tick(start) - tick(previous_end) >= 10), "verify duration, recovery or MP")
    return dict(subjective_minutes=6*(tick(end)-tick(start)), personal_mp=mp-40)


def claim(domain, basis):
    require(domain and basis, "missing business identity")
    return "travel-" + sha256(json.dumps([domain, basis]).encode()).hexdigest()


def reconcile(root, previous, current, old_file, *, event_id, persona, domain, basis, owner,
              evidence, authorized_play=False, allow_calendar=False):
    require(authorized_play is True and evidence and persona, "no maintenance effects")
    validate_ledger(root, current, private=True)
    verify_batch(previous, current, old_file, lambda path: (root/path).read_bytes(), allow_calendar=allow_calendar)
    events = [e for e in current["events"][len(previous["events"]):] if e["event_id"] == event_id]
    require(len(events) == 1, "expected one fresh event")
    event = events[0]
    kinds = {"travel": "travel-encounter", "finance": "financial-transaction",
             "inventory": "inventory-transfer", "calendar": "calendar-progression",
             "relationship": "relationship-development", "quest": "quest-progression",
             "discovery": "discovery", "faction": "faction-operation", "ecology": "ecological-development"}
    require(event["event_type"] == kinds.get(domain), "wrong event type")
    refs = {"finance": "financial_transaction_refs", "inventory": "inventory_transaction_refs",
            "relationship": "relationship_event_refs"}
    if domain in refs:
        require({"path": owner, "id": basis} in event[refs[domain]], "missing owner transaction")
    require(event["confirmation_status"] == "confirmed" and event["visibility"] == "gm-restricted"
            and event["public_persona_id"] == persona and event["reconciliation_status"] in {"staged", "reconciled"}
            and set(evidence) <= set(event["source_refs"])
            and any(c["domain"] == domain and c["claim_id"] == claim(domain, basis) and c["owner_path"] == owner
                    for c in event["state_changes"] + event["resource_changes"]), "travel evidence mismatch")


def itinerary(root, stops, mode, *, reviews=None):
    """Resolve explicit waypoints against the entity graph. A missing link stays a gap."""
    require(len(stops) >= 2 and all(stops) and mode, "missing endpoints or mode")
    options = tuple(routes(root, mode=mode))
    legs = []
    for origin, destination in zip(stops, stops[1:]):
        choices = []
        for edge in options:
            if (edge["origin"], edge["destination"]) != (origin, destination):
                continue
            key = (edge["route"], origin, destination, mode)
            review = (reviews or {}).get(key, {})
            supported = edge["confirmed"] and bool(review.get("source")) and all(
                review.get(field) is True for field in ("access", "passable", "transport", "jurisdiction"))
            choices.append(dict(route=edge["route"], confirmed=edge["confirmed"],
                                distance=edge["distance"], estimates=edge["estimates"],
                                conditions=review.get("conditions"), services=review.get("services"),
                                supplies=review.get("supplies"), deadlines=review.get("deadlines"),
                                verified_for_mode=supported))
        legs.append(dict(origin=origin, destination=destination, choices=choices))
    return legs

"""Validate agency proposals and historical references without applying gameplay."""
from collections import Counter
from pathlib import Path
import re

from jsonschema import Draft202012Validator

if __package__:
    from .autonomy import evidence
    from .validate import read_json, repository_file, require
else:
    from autonomy import evidence
    from validate import read_json, repository_file, require

STORE = Path("state/agency")
ROOT = Path(__file__).resolve().parents[1]
PRIVATE = {"private_personality", "hidden_agendas", "personal_secrets"}
INTENSITY = {
    "Road danger": 3, "Criminal organizations": 4, "Corruption and betrayal": 3,
    "NPC independence": 5, "Combat difficulty": 3, "Dark subject matter": 3,
    "Consequences and persistence": 4,
}
TRANSITIONS = {
    "proposed": {"scheduled", "abandoned"}, "scheduled": {"active", "abandoned"},
    "active": {"interrupted", "suspended", "completed", "failed", "abandoned"},
    "interrupted": {"active", "suspended", "failed", "abandoned"},
    "suspended": {"active", "failed", "abandoned"}, "unverified": set(),
    "completed": set(), "failed": set(), "abandoned": set(),
}
DECISIONS = {"cooperate", "deceive", "refuse", "negotiate", "withdraw", "retreat", "surrender", "protect",
             "assist", "select-contract", "honor-payment", "fight", "defend", "request-assistance",
             "attempt-restraint", "continue", "abandon"}
COMBAT_INTENT = {"fight", "defend", "attempt-restraint"}


def tick(stamp):
    """Exact campaign minute for validated stamps. Unverified minutes stay unknown."""
    if not stamp or stamp["time"] is None:
        return None
    require(type(stamp["year"]) is int and stamp["year"] > 0
            and type(stamp["day"]) is int and 1 <= stamp["day"] <= 365
            and re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", stamp["time"]),
            "invalid campaign timestamp")
    hour, minute = map(int, stamp["time"].split(":"))
    return ((stamp["year"] - 1) * 365 + stamp["day"] - 1) * 1440 + 60 * hour + minute


def actual_span(row):
    start = tick(row["actual_start"])
    end = tick(row["actual_end"])
    return start, end


def schedule_conflicts(rows):
    slots = []
    for row in rows:
        status = row["current_status"]
        if status not in {"active", "scheduled"}:
            continue
        start = tick(row["actual_start"] if status == "active" else row["planned_start"])
        duration = row["estimated_duration"]
        if status == "active":
            require(start is not None and duration is not None and row["actual_end"] is None,
                    "active scheduling needs a verified start and a bounded duration")
        if start is not None and duration is not None:
            require(type(duration) is int and duration > 0, "activity duration must be positive")
            slots.append((row, start, start + duration))
    for i, (left, start, end) in enumerate(slots):
        for right, other, other_end in slots[i + 1:]:
            if max(start, other) < min(end, other_end):
                shared = set(left["actor_ids"]) & set(right["actor_ids"])
                require(not shared or not (left["exclusive"] or right["exclusive"]
                        or not left["location_id"] or left["location_id"] != right["location_id"]),
                        "incompatible simultaneous actor commitments")


def commitments(rows, capacity):
    """Check simultaneous active allocations and occupancy without spending anything."""
    schedule_conflicts(rows)
    active = [(row, *actual_span(row)) for row in rows if row["current_status"] == "active"]
    # At every start boundary, check the total reserved pool across concurrent activities.
    for _, at, _ in active:
        total = Counter()
        for row, start, _ in active:
            if start <= at < start + row["estimated_duration"]:
                for item in row["committed_resources"]:
                    require(type(item["amount"]) is int and item["amount"] > 0, "invalid resource reservation")
                    total[(item["owner_ref"], item["resource_id"], item["unit"])] += item["amount"]
        require(all(amount <= capacity.get(key, 0) for key, amount in total.items()),
                "activity exceeds verified resources")


def transition(before, after, *, authorized_play=False, elapsed_until=None, worked_minutes=None,
               satisfied=(), verified_events=(),
               used_events=(), capacity=None, concurrent=()):
    """Verify a proposed change against played authority. Returns no state or effects."""
    require(authorized_play, "activity changes require authorized gameplay")
    require(before["activity_id"] == after["activity_id"] and before["actor_ids"] == after["actor_ids"],
            "activity identity changed")
    preserved = ("objective_ref", "originating_system", "required_resources", "prerequisites",
                 "completion_conditions", "interruption_conditions")
    require(all(before[key] == after[key] for key in preserved), "activity requirements changed without separate reconciliation")
    status = after["current_status"]
    require(status in TRANSITIONS[before["current_status"]], "invalid activity transition or replay")
    refs = set(after["related_event_refs"]) - set(before["related_event_refs"])
    require(refs and refs <= set(verified_events) and not refs & set(used_events),
            "activity requires fresh resolved event evidence")
    limit = tick(elapsed_until)
    require(limit is not None, "played calendar cutoff is required")
    if status == "scheduled":
        require(after["actual_start"] is None and not after["committed_resources"],
                "a schedule does not apply an activity or commit resources")
        schedule_conflicts([*concurrent, after])
    if status == "active":
        start = tick(after["actual_start"])
        planned = after["planned_start"]
        require(start is not None and start <= limit, "activity has not started in played time")
        if planned:
            planned_minute = tick({**planned, "time": planned["time"] or "00:00"})
            require(start >= planned_minute, "activity precedes its scheduled day or time")
        require(set(after["prerequisites"]) <= set(satisfied), "missing activity prerequisites")
        def amounts(items):
            total = Counter()
            for item in items:
                total[(item["owner_ref"], item["resource_id"], item["unit"])] += item["amount"]
            return total
        require(not amounts(after["required_resources"]) - amounts(after["committed_resources"]),
                "required resources are not committed")
        commitments([*concurrent, after], capacity or {})
    if status == "completed":
        start, end = actual_span(after)
        require(before["actual_start"] == after["actual_start"] and start is not None and end is not None
                and start <= end <= limit and before["estimated_duration"] is not None
                and before["estimated_duration"] == after["estimated_duration"]
                and type(worked_minutes) is int and before["estimated_duration"] <= worked_minutes <= end - start,
                "activity completion lacks sufficient played time")
        require(set(before["completion_conditions"]) <= set(satisfied) and after["actual_outcome"],
                "completion must have supported conditions and an actual outcome")
    if status in {"interrupted", "suspended"}:
        require(bool(set(before["interruption_conditions"]) & set(satisfied)), "missing interruption evidence")


def validate_decision(decision, *, actor, player_controlled, authorized_play=False, available=False,
                      known=(), capabilities=(), previous=None):
    """Validate an independent choice and its inputs, leaving resolution to existing rules."""
    fields = {"request_id", "choice", "reason_refs", "outcome", "protected_boundary", "capability_ref"}
    require(fields <= decision.keys() <= fields | {"intent"} and type(decision["protected_boundary"]) is bool,
            "decision has unsupported fields")
    require(authorized_play and actor not in set(player_controlled), "decision lacks independent gameplay authority")
    require(available, "actor is unavailable")
    require(decision["choice"] in DECISIONS and decision["reason_refs"], "decision requires a supported action and reason")
    require(set(decision["reason_refs"]) <= set(known), "actor cannot use undisclosed knowledge")
    require(decision["outcome"] is None, "agency cannot guarantee or alter a resolved outcome")
    intent = decision.get("intent")
    require(intent is None or (decision["choice"] in COMBAT_INTENT and intent in {"lethal", "nonlethal"}
                               and (decision["choice"] != "attempt-restraint" or intent == "nonlethal")),
            "invalid combat intent")
    if decision["choice"] in COMBAT_INTENT:
        require(decision["capability_ref"] in capabilities, "combat intent needs an existing capability")
    if decision["protected_boundary"]:
        require(decision["choice"] in {"refuse", "withdraw", "negotiate"}, "protected boundary cannot be overridden")
    if previous and previous["choice"] == "refuse" and decision["choice"] not in {"refuse", "withdraw"}:
        require(previous["request_id"] != decision["request_id"]
                or bool(set(decision["reason_refs"]) - set(previous["reason_refs"])),
                "repeated request alone cannot reverse refusal")


def witness_knowledge(rows, actor, *, as_of):
    """Direct receipts and explicitly delivered reports only. Never join identity aliases."""
    cutoff = tick(as_of)
    if cutoff is None:
        return []
    result = []
    for row in rows:
        own = row["witness_id"] == actor
        stamp = tick(row["observation_time"] if own else row["report_time"])
        if stamp is None or stamp > cutoff:
            continue
        if own or row["report_recipient"] == actor and row["reported_information"] is not None:
            result.append({"event": row["observed_event_id"] if own else None,
                           "information": row["observed_information"] if own else row["reported_information"],
                           "recognized_identity": row["recognized_identity"] if own else None,
                           "standing": row["corroboration_status"] if own else "testimony"})
    return result


def validate_receipts(root, *, agendas=(), witnesses=(), event_ids=(), private=False):
    """Validate individual receipts. Undisclosed content stays in the private backend."""
    root = Path(root)
    schema = read_json(root / STORE / "schema.json")["$defs"]
    index = {r["id"]: r for r in read_json(root / "index.json")["entries"]}
    identities = read_json(root / "state/relationships/registry.json")["public_identity_refs"]
    public = set(read_json(root / "state/characters/access.json")["people"]) | identities.keys()
    require(private or not agendas, "hidden agendas require external private storage")
    for entry in agendas:
        Draft202012Validator(schema["agenda"]).validate(entry)
        require({entry["actor_id"], *entry["involved_participants"]} <= index.keys(), "unknown agenda participant")
        for ref in entry["source_refs"]:
            repository_file(root, ref, "agenda evidence")
    witness_keys = set()
    for row in witnesses:
        Draft202012Validator(schema["witness"]).validate(row)
        key = (row["witness_id"], row["observed_event_id"], row["report_recipient"])
        require(key not in witness_keys, "duplicate witness receipt")
        witness_keys.add(key)
        permitted = index.keys() | identities.keys() if private else public
        require(row["observed_event_id"] in event_ids and
                {i for key in ("witness_id", "observed_actor", "recognized_identity", "report_recipient")
                 if (i := row[key]) is not None} <= permitted, "unknown or restricted witness receipt")
        require(private or row["visibility"] == "reviewed-reference", "restricted witness receipt must remain private")
        require(row["recognized_identity"] is None or private or row["observed_actor"] == row["recognized_identity"],
                "public receipt cannot connect distinct identity handles")
        if row["observation_location"]:
            require(index.get(row["observation_location"], {}).get("type") == "locations", "unknown witness location")
        require((row["report_recipient"] is None) == (row["report_time"] is None)
                == (row["reported_information"] is None), "reports require recipient, date and information")
        seen, reported = tick(row["observation_time"]), tick(row["report_time"])
        require(seen is None or reported is None or reported >= seen, "witness report precedes observation")
        for ref in row["source_refs"]:
            repository_file(root, ref, "witness evidence")


def validate_agency(root):
    root = Path(root)
    data = read_json(root / STORE / "registry.json")
    schema = read_json(root / STORE / "schema.json")["$defs"]
    require(data.keys() == {"schema_version", "profiles", "activities", "authority_refs"}
            and data["schema_version"] == 1, "invalid agency registry")
    settings = repository_file(root, data["authority_refs"]["settings"], "agency settings").read_text()
    found = {name: int(value) for name, value in re.findall(r"(?m)^\| ([^|]+?) \| ([1-5])/5 \|$", settings)}
    require(found == INTENSITY, "agency settings differ from established values")
    for ref in data["authority_refs"].values():
        repository_file(root, ref, "agency authority")
    index = {r["id"]: r for r in read_json(root / "index.json")["entries"]}
    policy = read_json(root / "state/characters/access.json")["people"]
    controlled = set(read_json(root / "state/relationships/registry.json")["player_controlled_refs"])
    public_actors = set(policy) - controlled
    restricted_paths = {r["path"] for key, r in index.items()
                        if r["visibility"] == "gm-secret" or key in controlled}
    seen = set()
    for role in data["profiles"]:
        Draft202012Validator(schema["profile"]).validate(role)
        ident = role["actor_id"]
        require(ident in public_actors and ident not in seen and index[ident]["visibility"] != "gm-secret"
                and role["visibility"] == "reviewed-reference" and all(role[key] is None for key in PRIVATE),
                "invalid actor or restricted agency material")
        seen.add(ident)
        require(not restricted_paths.intersection(role["source_refs"]), "restricted agency source")
        require(index[ident]["path"] in role["source_refs"], "profile must cite its original owner")
        for field, claims in role.items():
            if field not in {"actor_id", "source_refs", "visibility", "verification_status"}:
                for claim in claims or []:
                    require(claim["source_ref"] in role["source_refs"], "agency evidence is outside owner provenance")
                    evidence(root, claim)
    ids = set()
    for row in data["activities"]:
        Draft202012Validator(schema["activity"]).validate(row)
        require(row["activity_id"] not in ids and set(row["actor_ids"]) <= public_actors
                and row["visibility"] == "reviewed-reference", "duplicate or restricted activity reference")
        ids.add(row["activity_id"])
        require(row["current_status"] in {"proposed", "unverified"} and row["actual_start"] is None
                and row["actual_end"] is None and row["actual_outcome"] is None and row["progress"] is None
                and not row["committed_resources"] and not row["related_event_refs"],
                "baseline activity references must carry no gameplay effects")
        require(not restricted_paths.intersection(row["source_refs"]), "restricted activity source")
        require(row["objective_ref"] in row["source_refs"], "activity objective must cite its authority")
        require(row["location_id"] is None or index.get(row["location_id"], {}).get("type") == "locations",
                "unknown activity location")
        for source in row["source_refs"]:
            repository_file(root, source, "activity evidence")
    return data

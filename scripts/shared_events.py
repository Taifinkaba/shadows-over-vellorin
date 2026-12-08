"""Validate and retrieve shared event references without applying effects."""
import argparse
from pathlib import Path
import json
import re

from jsonschema import Draft202012Validator

if __package__:
    from .validate import read_json, repository_file, require
else:
    from validate import read_json, repository_file, require

REGISTRY = "state/events/registry.json"
SCHEMA = "state/events/schema.json"
FINANCE = {"state/finance-ledger.json", "state/dsi-finance-ledger.json"}
REF_FIELDS = ("financial_transaction_refs", "inventory_transaction_refs", "relationship_event_refs")
CHANGE_FIELDS = ("state_changes", "resource_changes")
LIVE = {"staged", "reconciled"}
ROOT = Path(__file__).resolve().parents[1]
OWNER_FOLDERS = {
    "combat": {"characters", "creatures", "mechanics"},
    "inventory": {"items", "properties", "characters", "creatures", "mechanics", "mounts", "locations"},
    "quest": {"quests"}, "character": {"characters", "creatures"},
    "faction": {"factions"}, "guild": {"factions", "quests", "mechanics"},
    "magic": {"characters", "creatures", "mechanics"},
    "research": {"mechanics", "projects"}, "business": {"locations", "projects", "factions"},
    "travel": {"locations", "mechanics", "quests"}, "religion": {"factions", "locations", "mechanics"},
    "ecology": {"creatures", "locations", "mechanics"},
    "discovery": {"quests", "locations", "mechanics", "characters", "creatures"},
}


def owner_allowed(domain, path, indexed):
    if path == "state/checkpoint.json":
        return domain in {"calendar", "combat", "character", "magic", "travel"}
    if domain == "calendar":
        return False
    if domain == "relationship":
        return path.startswith(("state/relationships/records/", "state/relationships/events/",
                                "state/relationships/groups/", "state/relationships/profiles-"))
    if domain == "finance":
        return path in FINANCE
    if domain == "magic" and path == "state/theron-capabilities.json":
        return True
    return indexed.get(path) in OWNER_FOLDERS[domain]


def timestamp(event):
    return event["campaign_year"], event["campaign_day"], event["campaign_time"]


def validate_ledger(root, ledger=None, *, private=False, committed=False):
    root = Path(root)
    if ledger is None:
        ledger = read_json(root / REGISTRY)
    Draft202012Validator(read_json(root / SCHEMA)).validate(ledger)
    index = {r["id"]: r for r in read_json(root / "index.json")["entries"]}
    indexed = {r["path"]: r["type"] for r in index.values()}
    relationship = read_json(root / "state/relationships/registry.json")
    personas = set(relationship["public_identity_refs"])
    people = set(read_json(root / "state/characters/access.json")["people"])
    # The underlying player name and its restricted character-card references are never projected.
    player = set(relationship["player_controlled_refs"]) - personas
    known = set(index) | personas
    secrets = {i for i, entry in index.items() if entry["visibility"] == "gm-secret"}
    secret_paths = {index[i]["path"] for i in secrets | player if i in index}
    events = ledger["events"]
    event_ids = [e["event_id"] for e in events]
    require(len(set(event_ids)) == len(events), "duplicate event ID")
    prior = {}
    claims = set()
    last_sequence = {}
    session_rows = {}
    files = {}
    checkpoint = read_json(root / "state/checkpoint.json")
    checkpoint_match = re.fullmatch(r"Year (\d+) Day (\d+)", checkpoint["date"])

    def resolve_ref(ref, field):
        path, ident = ref["path"], ref["id"]
        if field == "financial_transaction_refs":
            require(path in FINANCE, "financial reference must use its authoritative ledger")
        elif field == "relationship_event_refs":
            require(path in relationship["events"], "invalid VLRS event owner")
        else:
            require(owner_allowed("inventory", path, indexed), "invalid inventory owner")
        source = repository_file(root, path, "transaction reference")
        if path not in files:
            files[path] = read_json(source) if source.suffix == ".json" else source.read_text()
        data = files[path]
        if field == "financial_transaction_refs":
            groups = (data.get(key, []) for key in ("transactions", "post_arc_transactions", "contracts",
                                                    "year859_internal_transfers", "year860_internal_transfers"))
            ids = {row.get("id") for group in groups if isinstance(group, list)
                   for row in group if isinstance(row, dict)}
        elif field == "relationship_event_refs":
            ids = {row["event_id"] for row in data}
        else:
            # Custody Markdown registers stable transaction anchors explicitly.
            ids = set(re.findall(r"(?m)^<!-- inventory-transaction: ([a-z0-9-]+) -->$", data))
        require(ident in ids, f"unknown transaction reference: {path}#{ident}")

    for e in events:
        ident = e["event_id"]
        year, day, time = timestamp(e)
        sequence, session = e["chronological_sequence"], e["session_id"]
        status = e["reconciliation_status"]
        refs = [ref for key in REF_FIELDS for ref in e[key]]
        changes = [change for key in CHANGE_FIELDS for change in e[key]]
        require((day is None or year is not None) and (time is None or day is not None)
                and (e["timestamp_precision"] != "unknown" or time is None)
                and (e["timestamp_precision"] != "confirmed" or day is not None),
                f"{ident}: inconsistent timestamp precision")
        require(sequence is None or session is not None, f"{ident}: sequence requires a session")
        if sequence is not None:
            partition = (session, e["visibility"] == "public")
            require(sequence > last_sequence.get(partition, 0), f"{ident}: invalid chronological sequence")
            last_sequence[partition] = sequence
            session_rows.setdefault(session, []).append(e)
        actors = set(e["actor_ids"]) | set(e["affected_entity_ids"])
        require(actors <= known and (e["public_persona_id"] is None or e["public_persona_id"] in personas),
                f"{ident}: unknown actor, entity or public persona")
        for kind, values in (("locations", [e["location_id"]] if e["location_id"] else []),
                             ("quests", e["quest_refs"]), ("factions", e["faction_refs"])):
            require(all(index.get(i, {}).get("type") == kind for i in values), f"{ident}: invalid {kind} reference")
        all_ids = actors | set(e["quest_refs"]) | set(e["faction_refs"]) | {e["location_id"]}
        visibility = e["visibility"]
        require(private or visibility == "public", f"{ident}: restricted event data belongs in the private store")
        if visibility == "public":
            require(not refs and not (all_ids & (secrets | player))
                    and actors <= people | personas and not any(c["domain"] in {"finance", "relationship"} for c in changes),
                    f"{ident}: restricted event data belongs in the private store")
        require(not e["audience"] or visibility in {"discovered", "identity-restricted"},
                f"{ident}: invalid audience policy")
        for grant in e["audience"]:
            require(grant["observer_id"] in known and (grant["persona_id"] is None or grant["persona_id"] in personas)
                    and (visibility != "identity-restricted" or grant["persona_id"] == e["public_persona_id"] is not None),
                    f"{ident}: invalid discovery grant")
            repository_file(root, grant["source_ref"], "discovery evidence")
        for path in e["source_refs"]:
            require(visibility != "public" or path not in secret_paths and path != "state/checkpoint.json"
                    and path not in FINANCE and not path.startswith("state/relationships/"),
                    f"{ident}: restricted source path in public event")
            repository_file(root, path, "event evidence")
        require(set(e["related_event_ids"]) <= prior.keys(), f"{ident}: related links must reference earlier rows")
        original = e["correction_of"]
        if e["event_type"] == "administrative-correction":
            require(original in prior and e["correction_note"] and e["confirmation_status"] == "confirmed"
                    and timestamp(prior[original]) == timestamp(e) and not refs and not e["resource_changes"]
                    and all(c["domain"] not in {"calendar", "finance"} for c in changes),
                    f"{ident}: correction must cite earlier evidence and cannot replay resources or advance time")
        else:
            require(original is None and e["correction_note"] is None, f"{ident}: unexpected correction metadata")
        if status in LIVE:
            require(e["confirmation_status"] == "confirmed" and sequence is not None and day is not None and changes,
                    f"{ident}: live reconciliation requires confirmed sequenced outcome and owner changes")
            if status == "reconciled":
                require(checkpoint_match is not None
                        and (year, day, time or "00:00") <= (*map(int, checkpoint_match.groups()), checkpoint["time"]),
                        f"{ident}: reconciled outcome is later than the authoritative checkpoint")
        else:
            require(not changes, f"{ident}: historical and scheduled entries cannot apply effects")
        require(not committed or status != "staged", f"{ident}: staged entries cannot ship")
        require(status != "scheduled" or not refs, f"{ident}: scheduled event already claims an effect")
        for change in changes:
            path, domain = change["owner_path"], change["domain"]
            require(visibility != "public" or path not in secret_paths, f"{ident}: restricted change owner")
            require(owner_allowed(domain, path, indexed), f"{ident}: change points outside the {domain} authority")
            require(change["before_sha256"] != change["after_sha256"] and change["after_sha256"] is not None,
                    f"{ident}: missing changed owner fingerprint")
            repository_file(root, path, "changed owner")
        for field in REF_FIELDS:
            for ref in e[field]:
                resolve_ref(ref, field)
        keys = {("transaction", r["path"], r["id"]) for r in refs}
        if status in LIVE:
            keys |= {("effect", c["domain"], c["claim_id"]) for c in changes}
            require(len(keys) == len(refs) + len(changes), f"{ident}: repeated operation within event")
        require(not keys & claims, f"{ident}: duplicate transaction or effect claim")
        claims.update(keys)
        prior[ident] = e
    for entries in session_rows.values():
        previous = (0, 0, None)
        sequences = set()
        for row in sorted(entries, key=lambda item: item["chronological_sequence"]):
            sequence = row["chronological_sequence"]
            require(sequence not in sequences, f"{row['event_id']}: duplicate session sequence")
            sequences.add(sequence)
            year, day, time = timestamp(row)
            if day is None or row["correction_of"]:
                continue
            require((year, day) >= previous[:2]
                    and ((year, day) != previous[:2] or not (time and previous[2]) or time >= previous[2]),
                    f"{row['event_id']}: dates run backward within session")
            if time is not None or (year, day) != previous[:2]:
                previous = (year, day, time)
    return ledger


def public_context(ledger, *, observer=None, persona=None):
    """Use only when observer/persona were independently established by the caller."""
    visible = []
    for e in ledger["events"]:
        if e["confirmation_status"] != "confirmed" or e["reconciliation_status"] in {"scheduled", "staged"}:
            continue
        permitted = e["visibility"] == "public" or (
            e["visibility"] in {"discovered", "identity-restricted"} and observer is not None
            and any(g["observer_id"] == observer and g["persona_id"] == persona for g in e["audience"]))
        if permitted:
            # Never project owner paths, operations, participants of restricted events or raw evidence.
            fields = ("event_type", "campaign_year", "campaign_day", "campaign_time",
                      "timestamp_precision", "reconciliation_status")
            if e["visibility"] == "public":
                fields += ("event_id", "location_id", "actor_ids", "affected_entity_ids", "public_persona_id")
            visible.append({key: e[key] for key in fields})
    return visible


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("validate", "context"))
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    ledger = validate_ledger(args.root, committed=True)
    print(json.dumps(public_context(ledger), indent=2) if args.mode == "context"
          else f"Shared event registry valid: {len(ledger['events'])} public references")


if __name__ == "__main__":
    main()

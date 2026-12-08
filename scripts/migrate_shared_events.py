"""Export bounded historical references to a private store outside the checkout."""
import argparse
import json
import os
from pathlib import Path
import re

if __package__:
    from .shared_events import ROOT, validate_ledger
    from .validate import read_json, repository_file, require
else:
    from shared_events import ROOT, validate_ledger
    from validate import read_json, repository_file, require

FINANCE = "state/finance-ledger.json"


def historical_event(event_id, event_type, system, source, *, year=None, day=None, time=None):
    return dict(event_id=event_id, schema_version=1, event_type=event_type, originating_system=system,
                campaign_year=year, campaign_day=day, campaign_time=time,
                timestamp_precision="confirmed" if day is not None else "unknown",
                chronological_sequence=None, session_id=None, location_id=None,
                actor_ids=[], affected_entity_ids=[], public_persona_id=None, visibility="gm-restricted",
                audience=[], source_refs=[source], related_event_ids=[], state_changes=[], resource_changes=[],
                financial_transaction_refs=[], inventory_transaction_refs=[], relationship_event_refs=[],
                quest_refs=[], faction_refs=[], confirmation_status="confirmed", correction_of=None,
                correction_note=None, reconciliation_status="historical-reference")


def historical_references(root):
    root = Path(root)
    result = []
    for path in read_json(root / "state/relationships/registry.json")["events"]:
        for legacy in read_json(repository_file(root, path, "relationship event history")):
            if legacy["classification"] != "historical":
                continue
            when = legacy["occurred_at"] or {}
            row = historical_event("vlrs-" + legacy["event_id"], "relationship-development",
                                   "vlrs", path, year=when.get("year"), day=when.get("day"),
                                   time=when.get("time"))
            if legacy["resolution"]["outcome"] == "provisional":
                row["confirmation_status"] = "reported"
                if row["campaign_day"] is not None:
                    row["timestamp_precision"] = "estimated"
            row["relationship_event_refs"] = [{"path": path, "id": legacy["event_id"]}]
            result.append(row)
    for legacy in read_json(root / FINANCE)["transactions"]:
        if not legacy["id"].startswith("y862-d117-") or legacy["status"] not in {"paid", "received"}:
            continue
        when = re.fullmatch(r"Year (\d+) Day (\d+)", legacy["date"] or "")
        year, day = map(int, when.groups()) if when else (None, None)
        row = historical_event("finance-" + legacy["id"], "financial-transaction",
                               "finance", FINANCE, year=year, day=day)
        row["financial_transaction_refs"] = [{"path": FINANCE, "id": legacy["id"]}]
        result.append(row)
    public = validate_ledger(root, committed=True)
    validate_ledger(root, {"schema_version": 1, "events": public["events"] + result}, private=True, committed=True)
    return {"schema_version": 1, "events": result}


def export(root, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    require(not output.is_relative_to(root), "historical export must be outside the public checkout")
    result = historical_references(root)
    descriptor = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    return len(result["events"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    print(f"Exported {export(args.root, args.output)} private historical references")

"""Validate combat references and any draft encounter passed to this module."""
from pathlib import Path

from jsonschema import Draft202012Validator

if __package__:
    from .combat_balance import report
    from .validate import read_json, repository_file, require
else:
    from combat_balance import report
    from validate import read_json, repository_file, require


def _validate(schema, value):
    error = next(Draft202012Validator(schema).iter_errors(value), None)
    require(error is None, str(error) if error else "")


def validate_encounter(root, draft):
    schema = read_json(root / "state/combat/schema.json")
    _validate({**schema, "$ref": "#/$defs/encounter", "required": [], "additionalProperties": True}, draft)
    records = {row["id"]: row for row in read_json(root / "index.json")["entries"]}
    if draft["location_id"]:
        require(records.get(draft["location_id"], {}).get("type") == "locations", "invalid combat location")
    ids = {p["actor_id"] for p in draft["participants"]}
    require(len(ids) == len(draft["participants"]), "duplicated encounter participant")
    require(set(draft["action_order"]) <= ids, "invalid action order")
    for path in draft["source_refs"]:
        repository_file(root, path, "encounter source")
    for p in draft["participants"]:
        require(records.get(p["actor_id"], {}).get("type") in {"characters", "creatures", "mounts"}
                and p["encounter_id"] == draft["encounter_id"], "invalid participant reference")
        for actual, maximum in ((p["current_hp"], p["maximum_hp"]), (p["current_mp"], p["maximum_mp"])):
            require(actual is None or maximum is None or actual <= maximum, "resource exceeds maximum")
        require(p["source_refs"], "participant lacks evidence")
        for path in p["source_refs"]:
            repository_file(root, path, "participant source")


def validate_combat(root):
    directory = root / "state/combat"
    if not directory.exists():
        return
    refs = read_json(directory / "references.json")
    require(refs["schema_version"] == 1 and refs["active_encounter"] is None
            and all(v is None for v in refs["universal_rules"].values()), "unsupported active combat defaults")
    for paths in refs["authority"].values():
        for path in paths:
            repository_file(root, path, "combat evidence")
    schema = read_json(directory / "schema.json")
    Draft202012Validator.check_schema(schema)
    history = read_json(directory / "historical-deaths.json")
    _validate(schema, history)
    index = {row["id"]: row for row in read_json(root / "index.json")["entries"]}
    ids = set()
    for row in history["records"]:
        require(row["death_event_id"] not in ids and row["reconciliation_status"] == "historical-reference",
                "historical death entries must be unique and read-only")
        ids.add(row["death_event_id"])
        require(row["actor_id"] is None or index.get(row["actor_id"], {}).get("type") in {"characters", "creatures", "mounts"},
                "invalid historical individual")
        require(row["source_refs"] and row["confirmation_evidence"], "historical death lacks source")
        require(row["campaign_time"] is None or row["campaign_day"] is not None, "death time lacks day")
        require(row["campaign_day"] is None or row["campaign_year"] is not None, "death day lacks year")
        for path in (*row["source_refs"], *row["confirmation_evidence"]):
            repository_file(root, path, "historical combat evidence")
    require(read_json(directory / "balancing-report.json") == report(root), "stale candidate balancing report")


if __name__ == "__main__":
    validate_combat(Path(__file__).resolve().parents[1])
    print("Combat references and candidate report validated")

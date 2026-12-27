"""Validate inventory reference routes and project explicitly requested player panels."""
from pathlib import Path

from jsonschema import Draft202012Validator

if __package__:
    from .equipment import equipment_context, validate_equipment
    from .inventory_balance import report
    from .validate import read_json, repository_file, require
else:
    from equipment import equipment_context, validate_equipment
    from inventory_balance import report
    from validate import read_json, repository_file, require

DIRECTORY = Path("state/inventory")
PANELS = {"equipped-gear", "personal-inventory", "consumables", "magical-storage", "books-and-research",
          "botanical-specimens", "salvaged-materials", "property-storage", "wagon-cargo", "mount-equipment",
          "party-supplies", "business-inventories"}


def build_inventory_context(root, persona, *, observer=None, panels=(), equipment_view=None,
                            checkpoint=None):
    root = Path(root)
    result = {"inventory": {}}
    if observer not in {"player", "gm"}:
        return result
    if panels:
        require(set(panels) <= PANELS, "unknown inventory panel")
        rows = read_json(root / DIRECTORY / "references.json")["references"]
        result["inventory"] = {
            panel: [{key: row[key] for key in ("reference_id", "status", "qualification")}
                    for row in rows if row["panel"] == panel and persona in row["player_personas"]]
            for panel in dict.fromkeys(panels)
        }
    if equipment_view is not None:
        require(equipment_view in {"compact", "expanded"}, "unknown equipment view")
        result["equipment"] = equipment_context(root, persona, observer=observer,
                                                expanded=equipment_view == "expanded", checkpoint=checkpoint)
    return result


def validate_inventory(root):
    directory = root / DIRECTORY
    if not directory.is_dir():
        return
    schema = read_json(directory / "schema.json")
    Draft202012Validator.check_schema(schema)
    registry = read_json(directory / "references.json")
    error = next(Draft202012Validator(schema).iter_errors(registry), None)
    require(error is None, error.message if error else "")
    index = {row["id"]: row for row in read_json(root / "index.json")["entries"]}
    personas = set(read_json(root / "state/relationships/registry.json")["public_identity_refs"])
    for ref in (*registry["integrations"], registry["as_of_source"]):
        repository_file(root, ref, "inventory integration")
    identifiers = set()
    for row in registry["references"]:
        ident = row["reference_id"]
        require(ident not in identifiers and row["panel"] in PANELS, "duplicate reference or unknown panel")
        identifiers.add(ident)
        owner = index.get(row["authority_id"])
        require(owner and owner["visibility"] != "gm-secret", "unknown or restricted inventory authority")
        allowed = {owner["path"], registry["as_of_source"]}
        require(row["source_ref"] in allowed and set(row["player_personas"]) <= personas,
                "inventory source or persona is invalid")
        source = repository_file(root, row["source_ref"], "inventory evidence")
        require(row["source_quote"] is None or row["source_quote"] in source.read_text(),
                f"{ident}: inventory source quote missing")
    require(report() == read_json(directory / "balancing-report.json"), "stale logistics balance report")
    validate_equipment(root, index)

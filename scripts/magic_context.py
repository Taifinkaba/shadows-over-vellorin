"""Compact magic retrieval for public taxonomy and trusted reviewer contexts."""
from pathlib import Path

if __package__:
    from .magic_registry import DIRECTORY, registry, technique_audit
    from .validate import read_json
else:
    from magic_registry import DIRECTORY, registry, technique_audit
    from validate import read_json


def build_magic_context(root, persona, *, observer=None, discipline=None, classification=None, species=None,
                        institution=None, research=None, equipment=None, certification=None, character=None,
                        persona_action=None):
    root = Path(root)
    reviewer = observer == "gm"
    rows = registry(root)
    visible = {r["discipline_id"] for r in rows if reviewer or r["visibility"] == "public"}
    matches = []
    if any((discipline, classification, species, institution, research, equipment)):
        for row in rows:
            if row["discipline_id"] not in visible:
                continue
            if discipline and discipline.casefold() not in {row["discipline_id"], row["canonical_name"].casefold(),
                                                               *(name.casefold() for name in row["alternate_names"])}:
                continue
            if classification and classification != row["classification"]:
                continue
            if any(select and (not reviewer or select not in row[field]) for select, field in (
                    (species, "associated_species"), (institution, "institutional_refs"),
                    (research, "research_refs"), (equipment, "equipment_refs"))):
                continue
            matches.append(row if reviewer else {key: row[key] for key in ("discipline_id", "canonical_name",
                "classification", "current_status", "associated_elements")} | {
                "parent_discipline_refs": [p for p in row["parent_discipline_refs"] if p in visible]})
    result = {"discipline_references": matches[:12]}
    if reviewer and character == "theron-ashvale":
        if __package__:
            from .campaign_context import permits_ability, read_capabilities
        else:
            from campaign_context import permits_ability, read_capabilities
        data, index = read_capabilities(root)
        if certification:
            result["review_references"] = [
                {"id": row["id"], "certification": row["certification"],
                 "owner_refs": [index[owner]["path"] for owner in row["owner_ids"]]}
                for row in data["entries"] if row["certification"] == certification][:12]
        if persona_action and persona == "venom":
            result["persona_policy_decision"] = permits_ability(data["venom_policy"], persona_action)
    if reviewer and certification in {"uncertified", "see-existing-owner"}:
        authority = read_json(root / DIRECTORY / "authority-references.json")
        result["technique_review_counts"] = [
            row for row in technique_audit(root, authority["technique_sources"])
            if row["functional_certification"] == certification]
    return result

"""Validate the Phase III review queue without adopting its values."""
from collections import Counter
from math import isfinite
import re

if __package__:
    from .character_context import ADULT_APPAREL, STORE, read_sheet
    from .validate import read_json, repository_file, require
else:
    from character_context import ADULT_APPAREL, STORE, read_sheet
    from validate import read_json, repository_file, require

PENDING = "pending-player-review"
ABILITY_FIELDS = {
    "id", "name", "owner", "classification", "mastery_requirement", "resource_cost",
    "resource_source", "range", "duration", "effect", "damage_or_restoration",
    "limitation", "target_restrictions", "counterplay", "evidence", "approval",
}
FORM_KINDS = {
    "proposed-form", "ancestral-tradition", "historical-lead", "qualified-reference", "related-form",
}
HUMANOID_INCH_FIELDS = {
    "height", "chest", "waist", "hips", "shoulders", "arm_length", "inseam", "hand", "neck",
    "foot_size", "underbust", "bust", "chest_reference",
}


def validate_measurements(values, ident):
    for field, row in values.items():
        expected = "lb" if field == "weight" else "in"
        require(field in HUMANOID_INCH_FIELDS | {"weight"}, f"{ident}: unknown draft measurement {field}")
        require(type(row.get("value")) in (int, float) and isfinite(row["value"]) and row["value"] > 0
                and row.get("unit") == expected, f"{ident}: invalid draft {field}")
    if {"bust", "underbust"} <= values.keys():
        require(values["bust"]["value"] >= values["underbust"]["value"],
                f"{ident}: proposed underbust exceeds bust")
    if "height" in values:
        for key in ("arm_length", "inseam", "hand", "shoulders", "foot_size"):
            require(key not in values or values[key]["value"] < values["height"]["value"],
                    f"{ident}: draft {key} exceeds standing height")


def validate_forms(draft, ident):
    require(draft["form_record_status"] in FORM_KINDS, f"{ident}: invalid historical/form classification")
    if draft["form_record_status"] == "related-form":
        require("proposed_person_form" not in draft, f"{ident}: related form acquired transformation")
        return
    animal = draft["proposed_true_form"]
    for field, unit in {"length": "ft", "standing_height": "ft", "wingspan": "ft", "weight": "US short ton"}.items():
        row = animal[field]
        require(type(row["value"]) in (float, int) and isfinite(row["value"]) and row["value"] > 0
                and row["unit"] == unit, f"{ident}: invalid True Dragon draft scale")
    require(animal["standing_height"]["value"] < animal["length"]["value"], f"{ident}: inconsistent true-form scale")
    person = draft["proposed_person_form"]
    require(person["apparent_age"]["value"] >= 18 and person["permission"] and person["appearance_species"],
            f"{ident}: form age, design or approval gate missing")
    validate_measurements(person["measurements"], ident)


def validate_completion(root, records, carried_queue):
    """Validate the supplemental proposals on roots that have completed Phase III."""
    base = root / STORE
    path = base / "phase-iii-designs.json"
    if not path.is_file():
        return
    data = read_json(path)
    scene_free_owners = {key for key, row in records.items()
                         if row["type"] in {"characters", "creatures"} and row["visibility"] != "gm-secret"}
    proposals = data["proposals"]
    require(data["schema_version"] == 1 and set(data["batches"]) == set("ABCDEFGHI")
            and set(proposals) <= scene_free_owners, "invalid Phase III batch or proposal owner")
    repository_file(root, data["source_ref"], "character completion authorization")
    for row in carried_queue:
        require(proposals.get(row["entity_id"], {}).get("carried_design") == row["appearance"],
                "existing pending design lost its approval boundary")
    owner_paths = {row["id"]: row["path"] for row in read_json(root / "index.json")["entries"]}
    all_ability_ids = set()
    for ident, draft in proposals.items():
        require(draft["entity_id"] == ident and draft["batch"] in data["batches"]
                and draft["approval"] == PENDING and draft["evidence"] == "proposed-design",
                f"{ident}: invalid design identity or approval")
        require(owner_paths[ident] in draft["source_refs"], f"{ident}: absent character authority")
        for ref in draft["source_refs"]:
            repository_file(root, ref, "character draft source")
        sheet = (read_sheet(root / owner_paths[ident])
                 if "physical_design" in draft or draft.get("proposed_abilities") else {})
        if "physical_design" in draft:
            physical = draft["physical_design"]
            values = physical["measurements"]
            validate_measurements(values, ident)
            require(physical["anatomy"] not in {"dragon", "wyvern", "tortle", "animal", "spirit", "construct"} or not values,
                    f"{ident}: incompatible humanoid measurements")
            require(not ADULT_APPAREL & values.keys(), f"{ident}: intimate dimensions outside established sizing authority")
            if draft.get("adult_status") == "minor":
                require(not values, f"{ident}: minor design requires age-neutral reference dimensions")
            existing = sheet.get("living_profile", {}).get("sections", {}).get("appearance", {})
            retained = {key for key, claim in existing.items() if claim["evidence"] not in {"unknown", "proposed-design"}}
            require(not retained & values.keys(), f"{ident}: draft replaces sourced physical evidence")
        if "form_record_status" in draft:
            validate_forms(draft, ident)
        names = Counter()
        ability_refs = sheet.get("abilities") or []
        known = {re.sub(r"[^a-z0-9]", "", ref.split(":", 1)[0].casefold())
                 for ref in ability_refs if isinstance(ref, str)}
        for ability in draft.get("proposed_abilities", ()):
            slug = re.sub(r"[^a-z0-9]", "", ability["name"].casefold())
            require(set(ability) == ABILITY_FIELDS and ability["owner"] == ident
                    and ability["id"].startswith(ident + "--") and ability["id"] not in all_ability_ids
                    and slug and slug not in known and ability["evidence"] == "proposed-design"
                    and ability["approval"] == PENDING, f"{ident}: duplicated or active proposed ability")
            require(type(ability["resource_cost"]) is int and ability["resource_cost"] >= 0
                    and ability["resource_source"] in {"personal MP", "personal dragon MP"}
                    and all(ability[key] for key in ABILITY_FIELDS - {"resource_cost"}),
                    f"{ident}: incomplete proposed technique")
            names[slug] += 1
            all_ability_ids.add(ability["id"])
        require(all(count == 1 for count in names.values()), f"{ident}: repeated technique name")

    artwork = read_json(base / "phase-iii-artwork.json")
    require(artwork["schema_version"] == 1 and set(artwork["items"]) <= set(proposals),
            "artwork queue contains an unsourced owner")
    for ident, prompt in artwork["items"].items():
        require(set(prompt) == {"priority", "prompt", "views", "approval"}
                and prompt["approval"] == PENDING and 1 <= prompt["priority"] <= 4
                and bool(prompt["prompt"].strip()) and {"front", "three_quarter", "detail"} <= prompt["views"].keys(),
                f"{ident}: artwork proposal incomplete or published")

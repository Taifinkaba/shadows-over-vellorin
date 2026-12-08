"""Validate cultural provenance, ownership separation and reviewed references."""
import argparse
from pathlib import Path

from jsonschema import Draft202012Validator

if __package__:
    from .character_context import art_manifest
    from .culture_context import ROOT, STORE, SUPPORTED
    from .name_registry import config as naming_config, index_entries
    from .validate import read_json, repository_file, require
else:
    from character_context import art_manifest
    from culture_context import ROOT, STORE, SUPPORTED
    from name_registry import config as naming_config, index_entries
    from validate import read_json, repository_file, require


def validate_individual_field(ident, key, value):
    """Validate explicit personal evidence without turning culture into a capability."""
    if value is None:
        return
    if key == "mixed_heritage":
        require(type(value) is bool, f"{ident}: mixed heritage requires an explicit boolean or unknown")
    elif key == "religious_observance":
        require(isinstance(value, dict) and value.get("status") in {"established", "none", "unknown"}
                and value.keys() <= {"status", "traditions", "participation", "personal_beliefs"},
                f"{ident}: invalid individual observance")
        if value["status"] in {"none", "unknown"}:
            require(all(not detail for field, detail in value.items() if field != "status"),
                    f"{ident}: none or unknown observance cannot grant affiliations")
    elif key == "language_references":
        require(isinstance(value, list) and all(isinstance(entry, dict)
                and entry.keys() == {"language_id", "proficiency", "literacy"}
                and isinstance(entry["language_id"], str) and entry["language_id"]
                and entry["proficiency"] in {None, "learning", "basic", "conversational", "fluent"}
                and entry["literacy"] in {None, "none", "limited", "literate"} for entry in value),
                f"{ident}: invalid language reference or proficiency")
        require(len({entry["language_id"] for entry in value}) == len(value), f"{ident}: duplicate language")
    elif key == "ancestral_backgrounds":
        require(isinstance(value, list) and all(isinstance(item, str) and item.strip() for item in value),
                f"{ident}: ancestral backgrounds need explicit references")


def validate_cultures(root, *, deep=True):
    root = Path(root)
    indexed = index_entries(root)
    publishing = read_json(root / "state/naming/publication.json")["noncharacter_ids"]
    naming = naming_config(root)
    data = read_json(root / STORE / "registry.json")
    wardrobe = read_json(root / STORE / "wardrobe.json")
    for name, payload in (("registry", data), ("wardrobe", wardrobe)):
        Draft202012Validator(read_json(root / STORE / f"{name}.schema.json")).validate(payload)
    cultures = {c["culture_id"]: c for c in data["cultures"]}
    require(len(cultures) == len(data["cultures"]), "VLCuS: duplicate culture IDs")
    regions = data["regions"]
    languages = data["domains"]["language_references"]["entries"]
    language_ids = {r["language_id"] for r in languages}
    require(len(language_ids) == len(languages), "VLCuS: duplicate language IDs")
    require(all(row["naming_pack_ref"] in naming["packs"] for row in data["domains"]["inspiration_studies"]["studies"]),
            "VLCuS: design study must cite an existing VNIR inspiration pack")
    require(set(regions) <= set(publishing), "VLCuS: region has not been reviewed for publication")
    unsafe_paths = {r["path"] for r in indexed.values() if r["visibility"] == "gm-secret"}
    restricted_actors = set(read_json(root / "state/relationships/registry.json")["player_controlled_refs"])
    unsafe_paths |= {indexed[i]["path"] for i in restricted_actors if i in indexed}

    def sources(refs, label):
        require(not set(refs) & unsafe_paths, f"VLCuS: restricted evidence for {label}")
        if deep:
            for ref in refs:
                repository_file(root, ref, label)

    for ident, region in regions.items():
        require(ident == region["region_id"] and indexed[ident]["path"] == region["geographic_ref"]
                and indexed[ident]["type"] == "locations" and region["naming_region_ref"] == ident
                and ident in naming["regions"], "VLCuS: invalid regional owner or naming cross-reference")
        require(set(region["culture_refs"]) == {key for key, entry in cultures.items() if ident in entry["associated_regions"]},
                "VLCuS: region and culture membership references differ")
        require(set(region["language_refs"]) <= language_ids, "VLCuS: unknown regional language")
        for observation in region["observations"]:
            require(observation["verification_status"] in {SUPPORTED, "approved-geography"},
                    "VLCuS: prospective ideas belong outside regional observations")
            sources(observation["source_refs"], "regional observation")
    for row in cultures.values():
        require(set(row["languages"] or []) <= language_ids, "VLCuS: cultural language lacks a registry reference")
    for row in [*cultures.values(), *languages]:
        require((row["verification_status"] == SUPPORTED) == (row["visibility"] == "reviewed-reference"),
                "VLCuS: cultural proposal must stay in the design view")
        require(set(row.get("associated_regions", row.get("regional_refs", []))) <= regions.keys(),
                "VLCuS: invalid cultural or language region")
        sources(row["source_refs"], "culture or language authority")
    for domain in data["domains"].values():
        for claim in domain.get("references", []):
            sources(claim["source_refs"], "domain authority")
    public = read_json(root / "state/characters/access.json")["people"]
    artwork = {row["id"]: row for row in art_manifest(root)["records"]}
    ids = set()
    for item in wardrobe["outfits"]:
        ident = item["owner_id"]
        require(item["outfit_id"] not in ids and ident in public and ident not in restricted_actors,
                "VLCuS: duplicate outfit or restricted wardrobe owner")
        ids.add(item["outfit_id"])
        for art in item["artwork_refs"]:
            row = artwork.get(art, {})
            require(row.get("entity_id") == ident and row.get("public") and row.get("approval") == "approved-reference",
                    "VLCuS: wardrobe points to incompatible artwork")
        require(set(item["cultural_influences"] or []) <= cultures.keys(), "VLCuS: unknown wardrobe influence")
        require((item["verification_status"] == SUPPORTED) == (item["visibility"] == "reviewed-reference"),
                "VLCuS: prospective wardrobe must stay in the design view")
        require(item["verification_status"] == SUPPORTED or not item["ownership_refs"] and not item["equipment_refs"],
                "VLCuS: wardrobe proposal claims ownership or equipment")
        sources([*item["source_refs"], *item["equipment_refs"], *item["ownership_refs"]], "wardrobe authority")
    return len(cultures), len(regions), len(wardrobe["outfits"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    culture_count, region_count, outfits = validate_cultures(args.root)
    print(f"VLCuS valid: {culture_count} cultural references, {region_count} regions, {outfits} wardrobe references")

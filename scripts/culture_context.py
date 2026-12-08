"""Read-only cultural context from indexed regional references and VLCS claims."""
import argparse
import json
from pathlib import Path

if __package__:
    from .character_context import SECTION_FIELDS, art_manifest, get_context
    from .name_registry import config as naming_config, name_key
    from .validate import read_json
else:
    from character_context import SECTION_FIELDS, art_manifest, get_context
    from name_registry import config as naming_config, name_key
    from validate import read_json

ROOT = Path(__file__).resolve().parents[1]
STORE = Path("state/cultures")
CULTURE_FIELDS = SECTION_FIELDS["culture"]
UNKNOWN_FIELDS = CULTURE_FIELDS | {"species", "subspecies", "birthplace", "citizenship", "languages", "literacy"}
PUBLISHED_ART = ("id", "file", "form", "era")
SUPPORTED = "supported-reference"


def registry(root):
    return read_json(Path(root) / STORE / "registry.json")


def regional_context(root, query, *, design=False):
    data = registry(root)
    naming = naming_config(root)
    region_id = next((key for key in data["regions"] if name_key(key) == name_key(query)), None)
    if region_id is None:
        public = read_json(Path(root) / "state/naming/publication.json")["noncharacter_ids"]
        index = read_json(Path(root) / "index.json")["entries"]
        region_id = next((r["id"] for r in index if r["id"] in data["regions"] and r["id"] in public
                          and name_key(r["title"]) == name_key(query)), None)
    if region_id is None:
        raise ValueError("region has no reviewed cultural reference")
    region = data["regions"][region_id]
    convention = naming["regions"][region["naming_region_ref"]]
    result = {"region_id": region_id, "geographic_ref": region["geographic_ref"],
              "observations": region["observations"], "population_description": region["population_description"],
              "migration_history": region["migration_history"], "language_refs": region["language_refs"],
              "naming_convention": convention["confirmed_convention"], "naming_packs": convention["inspiration_packs"],
              "cultures": [{key: value for key, value in culture.items() if value is not None}
                           for culture in data["cultures"] if culture["culture_id"] in region["culture_refs"]
                           and culture["visibility"] == "reviewed-reference" and culture["verification_status"] == SUPPORTED]}
    if design:
        result["prospective_design"] = {
            "questions": region["design_questions"], "environmental_clothing": region["environmental_clothing_design"],
            "cultures": [culture for culture in data["cultures"] if culture["culture_id"] in region["culture_refs"]
                         and culture["visibility"] == "design-only"],
            "naming_research_packs": list(naming["packs"]),
        }
    return result


def topic_context(root, topic, *, design=False):
    domain = registry(root)["domains"].get(topic.replace("-", "_"))
    if domain is None:
        raise ValueError("unknown cultural reference topic")
    result = {"topic": topic, "references": [row for row in domain.get("references", [])
                                               if row["verification_status"] == SUPPORTED]}
    if "entries" in domain:
        result["entries"] = [row for row in domain["entries"] if row["visibility"] == "reviewed-reference"
                             and row["verification_status"] == SUPPORTED]
    if design:
        result["design_framework"] = {key: value for key, value in domain.items() if key not in {"references", "entries"}}
    return result


def character_culture(root, record):
    ident = record["id"]
    sections = record["sections"]
    claims = sections.get("culture_reference", {})
    values = {key: claims.get(key, {}).get("value") for key in sorted(UNKNOWN_FIELDS)}
    values["species"] = record["species"]
    social = sections.get("social", {})
    appearance = sections.get("appearance", {})
    wardrobe = read_json(Path(root) / STORE / "wardrobe.json")["outfits"]
    return {"id": ident, "name": record["name"], "individual": values,
            "claim_sources": {key: row["source_refs"] for key, row in claims.items()},
            "reviewed_scene_locations": record["locations"],
            "speech": {**{key: appearance[key] for key in ("speech", "voice") if key in appearance},
                       **{key: social[key] for key in ("communication_style", "humor_style") if key in social}},
            "appearance": appearance,
            "wardrobe_references": [{k: row[k] for k in ("outfit_id", "outfit_name", "outfit_category",
                                                         "constituent_items", "materials", "artwork_refs", "source_refs")}
                                    for row in wardrobe if row["owner_id"] == ident
                                    and row["visibility"] == "reviewed-reference" and row["verification_status"] == SUPPORTED],
            "approved_artwork": [{key: row[key] for key in PUBLISHED_ART}
                                 for row in art_manifest(Path(root))["records"]
                                 if row["entity_id"] == ident and row["public"] and row["file"]
                                 and row["approval"] == "approved-reference"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--region")
    group.add_argument("--character")
    group.add_argument("--topic")
    parser.add_argument("--design", action="store_true", help="include prospective art and setting guidance")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    if args.design and args.character:
        parser.error("--design applies to a regional or topical reference")
    if args.region:
        result = regional_context(args.root, args.region, design=args.design)
    elif args.topic:
        result = topic_context(args.root, args.topic, design=args.design)
    else:
        result = get_context(args.root, args.character, "culture")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

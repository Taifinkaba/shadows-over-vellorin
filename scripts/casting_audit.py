"""Aggregate sourced descriptors without reading artwork or inferring demographics."""
import argparse
from collections import Counter
import json
from pathlib import Path

if __package__:
    from .character_context import art_manifest, population_sheet, read_sheet, active_social
    from .culture_context import ROOT
    from .validate import read_json
else:
    from character_context import art_manifest, population_sheet, read_sheet, active_social
    from culture_context import ROOT
    from validate import read_json

CHARACTERS = Path("state/characters")
EVIDENCE = {"established-played", "player-approved-design"}
ASSESS = {
    "skin_tone": ("appearance", ("skin",)),
    "hair_texture": ("appearance", ("hair_texture",)),
    "facial_description": ("appearance", ("face", "nose", "jawline", "cheekbones", "lips", "eye_shape", "facial_hair")),
    "body_shape": ("appearance", ("body_shape", "body_type", "build")),
    "height": ("appearance", ("height",)), "weight": ("appearance", ("weight",)),
    "ancestral_background": ("culture", ("ancestral_backgrounds", "ancestral_region", "ethnic_heritage")),
    "cultural_background": ("culture", ("cultural_upbringing", "family_traditions")),
    "religious_observance": ("culture", ("religious_observance",)),
    "named_language": ("culture", ("language_references",)),
    "clothing": ("equipment", ("visual_attire", "clothing")),
}


def _range(values, measurement):
    factors = {"ft": 12.0, "in": 1.0, "cm": 1 / 2.54, "m": 100 / 2.54} if measurement == "height" else {
        "lb": 1.0, "kg": 2.2046226218}
    numbers = [v["value"] * factors[v["unit"]] for v in values
               if isinstance(v, dict) and v.get("unit") in factors and isinstance(v.get("value"), (int, float))]
    return {"unit": "in" if measurement == "height" else "lb", "numeric_count": len(numbers),
            "unique_values": len({round(n, 2) for n in numbers}),
            "min": round(min(numbers), 2) if numbers else None, "max": round(max(numbers), 2) if numbers else None}


def repeated(values, *, minimum=3):
    return {str(label): count for label, count in sorted(Counter(values).items(), key=lambda pair: (-pair[1], pair[0]))[:12] if count >= minimum}


def audit_cast(root):
    root = Path(root)
    data = {key: read_json(root / CHARACTERS / filename)["profiles"] for key, filename in
            (("forms", "forms.json"), ("adoption", "phase-iv-references.json"),
             ("population", "phase-v-references.json"))}
    owners = [row for row in read_json(root / "index.json")["entries"] if row["type"] == "characters"]
    social = active_social(root)
    locations = read_json(root / CHARACTERS / "access.json")["people"]
    artworks = {row["entity_id"] for row in art_manifest(root)["records"]
                if row["approval"] == "approved-reference" and row["file"]}
    known = Counter()
    human = Counter()
    human_skin = set()
    samples = {key: [] for key in ("height", "weight")}
    patterns = {key: [] for key in ("skin_tone", "hair_texture", "body_shape", "clothing", "personality",
                                   "species", "region", "profession", "age")}
    for owner in owners:
        if owner["visibility"] == "gm-secret":
            continue
        ident = owner["id"]
        original = read_sheet(root / owner["path"])
        sheet = population_sheet(ident, original, data["forms"], data["adoption"], data["population"])
        sections = sheet.get("living_profile", {}).get("sections", {})

        def value(section, field):
            claim = sections.get(section, {}).get(field, {})
            return claim.get("value") if claim.get("evidence") in EVIDENCE else None

        species = value("identity", "species") or original.get("ancestry")
        human_owner = isinstance(species, str) and species.strip().casefold() == "human"
        if human_owner:
            human["owners"] += 1
        for key, (section, fields) in ASSESS.items():
            explicit = next((entry for field in fields if (entry := value(section, field)) is not None), None)
            if key == "named_language" and explicit is None:
                explicit = value("identity", "languages")
            if explicit is None:
                continue
            known[key] += 1
            if human_owner and key in {"skin_tone", "hair_texture", "body_shape", "ancestral_background"}:
                human[key] += 1
                if key == "skin_tone" and isinstance(explicit, str):
                    human_skin.add(explicit.casefold())
            if key in samples:
                samples[key].append(explicit)
            if key in patterns and isinstance(explicit, str):
                patterns[key].append(explicit.casefold())
        portrayal = social.get(ident, {}).get("personality_traits") or []
        if portrayal:
            known["personality"] += 1
            patterns["personality"].extend(sorted({str(trait).casefold() for trait in portrayal}))
        display = {"species": species,
                   "profession": value("identity", "profession") or original.get("role"),
                   "region": locations.get(ident, {}).get("region")}
        for key, val in display.items():
            if isinstance(val, str) and val.strip():
                known[key] += 1
                patterns[key].append(val.strip().casefold())
        age = value("identity", "reference_age") or original.get("age")
        if type(age) is int:
            known["age"] += 1
            patterns["age"].append("under-18" if age < 18 else "18–34" if age < 35 else "35–64" if age < 65 else "65-plus")
        if ident in artworks:
            known["approved_artwork"] += 1
    restricted = sum(row["visibility"] == "gm-secret" for row in owners)
    count = len(owners) - restricted
    naming = read_json(root / "state/naming/frequency-audit.json")
    return {"schema_version": 1, "indexed_characters": len(owners), "sealed_skipped": restricted,
            "coverage": {key: {"documented": known[key], "unknown": count - known[key]}
                         for key in [*ASSESS, "personality", "species", "region", "profession", "age", "approved_artwork"]},
            "measurement_variation": {key: _range(values, key) for key, values in samples.items()},
            "species_groups": dict(Counter(patterns["species"]).most_common()),
            "human_reference": {"owners": human["owners"],
                                "skin_tone_documented": human["skin_tone"],
                                "distinct_skin_tone_labels": len(human_skin),
                                "hair_texture_documented": human["hair_texture"],
                                "body_shape_documented": human["body_shape"],
                                "ancestral_background_documented": human["ancestral_background"]},
            "profession_distinct_labels": len(set(patterns["profession"])),
            "age_bands": dict(Counter(patterns["age"])), "pattern_signals": {
                key: repeated(patterns[key]) for key in ("skin_tone", "hair_texture", "body_shape", "clothing", "personality", "region")},
            "naming_audit": {"source_ref": "state/naming/frequency-audit.json",
                             "similar_name_pairs": naming["indexed_coverage_and_aggregate_audit"]["similar_canonical_pair_count"]}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps(audit_cast(args.root), ensure_ascii=False, indent=2))

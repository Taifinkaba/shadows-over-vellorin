"""Validate lineage identity and provenance independently of trait certification."""

import json
import re


CLASSIFICATIONS = {
    "ancestry", "mixed-lineage", "acquired-condition", "constructed-personhood",
    "culture-or-profession", "sapient-nonhumanoid", "symbiotic-personhood",
}
STATUS_FIELDS = {
    "canon_existence": {"confirmed", "approved-future", "proposed"},
    "anatomy_completeness": {"unknown", "partial", "complete"},
    "ability_completeness": {"unknown", "partial", "complete"},
    "mechanics_certification": {"not-certified", "partially-certified", "certified"},
    "population_evidence": {"unknown", "individual-presence", "community-observed"},
    "culture_evidence": {"unknown", "individual-report", "community-observed"},
}
TRAIT_FIELDS = {
    "anatomy", "maturity", "lifespan", "physiology", "senses", "movement",
    "innate_traits", "healing_or_repair", "limitations", "mixed_lineage",
    "habitat_affinity", "culture",
}


def normalized(label):
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")


def validate_species(root, records, require, repository_file, unique_json):
    file = root / "entities/mechanics/species-and-lineage-registry.md"
    match = re.search(r"```json\n(.*?)\n```", file.read_text(), re.S)
    require(match is not None, "species: missing registry payload")
    try:
        data = json.loads(match[1], object_pairs_hook=unique_json)
    except ValueError as exc:
        require(False, f"species: invalid registry payload: {exc}")
    require(data["schema_version"] == 1 and isinstance(data["lineages"], list)
            and data["lineages"] and isinstance(data["source_variants"], list),
            "species: invalid registry structure")
    records_by_id = {row["id"]: row for row in data["lineages"]}
    require(len(records_by_id) == len(data["lineages"]), "species: duplicate lineage ID")
    names = set()
    for ident, row in records_by_id.items():
        require(ident and ident == normalized(row["name"]), "species: invalid stable lineage ID")
        require(row["classification"] in CLASSIFICATIONS and TRAIT_FIELDS <= row.keys(),
                f"species: invalid classification or incomplete trait fields for {ident}")
        for field, values in STATUS_FIELDS.items():
            require(row.get(field) in values, f"species: invalid {field} for {ident}")
        require(isinstance(row["aliases"], list) and all(isinstance(a, str) for a in row["aliases"]),
                f"species: invalid aliases for {ident}")
        for alias in [ident, *(normalized(alias) for alias in row["aliases"])]:
            require(alias and alias not in names, f"species: duplicate ID or alias {alias}")
            names.add(alias)
        family = row["family_id"]
        require(family is None or family in records_by_id and family != ident,
                f"species: invalid family for {ident}")
        require(row["source_refs"] and row["source_publication"] and row["source_label"],
                f"species: missing evidence for {ident}")
        for source in row["source_refs"]:
            repository_file(root, source, f"species: source for {ident}")
        for character in row["character_refs"]:
            require(character in records and records[character]["type"] in {"characters", "creatures"},
                    f"species: missing individual reference for {ident}")
        if row["canon_existence"] != "confirmed":
            require(not row["character_refs"] and row["population_evidence"] == "unknown",
                    f"species: prospective population promoted for {ident}")
        if row["mechanics_certification"] != "not-certified":
            require(row["innate_traits"] and row["limitations"],
                    f"species: certification requires trait limits for {ident}")
        if row["classification"] == "culture-or-profession":
            require(row["innate_traits"] is None, f"species: culture cannot grant innate mechanics for {ident}")
    for variant in data["source_variants"]:
        require(variant["source_label"] and variant["source_publication"],
                "species: missing variant provenance")
        if "lineage_id" in variant:
            require(variant["lineage_id"] in records_by_id, "species: invalid mapped variant")

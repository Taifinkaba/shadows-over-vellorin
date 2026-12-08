"""Check VNIR policy, sources, and the reviewed naming projection."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator

if __package__:
    from .name_registry import ACCESS_REF, PERSON_TYPES, ROOT, SPECIES_REF, STORE, STRUCTURES, config, derive_registry, index_entries
    from .validate import read_json, repository_file, require
else:
    from name_registry import ACCESS_REF, PERSON_TYPES, ROOT, SPECIES_REF, STORE, STRUCTURES, config, derive_registry, index_entries
    from validate import read_json, repository_file, require

KINSHIP = {"confirmed-relatives", "confirmed-unrelated", "common-surname", "assumed-surname",
           "shared-historical-affiliation", "unresolved-relationship"}


def validate_naming(root, *, deep=True):
    root = Path(root)
    indexed = index_entries(root)
    resources = config(root)
    publication = read_json(root / STORE / "publication.json")
    review = read_json(root / STORE / "collision-review.json")
    require(all(doc["schema_version"] == 1 for doc in (resources, publication, review)), "VNIR: unsupported version")
    ids = publication["noncharacter_ids"]
    require(len(ids) == len(set(ids)) and all(i in indexed and indexed[i]["type"] not in PERSON_TYPES
                                             and indexed[i]["visibility"] != "gm-secret" for i in ids),
            "VNIR: invalid noncharacter publication scope")
    thresholds = resources["thresholds"]
    require(0 < thresholds["local_similarity"] <= thresholds["similarity"] <= 1
            and all(type(thresholds[field]) is int and thresholds[field] >= 2
                    for field in ("min_similarity_length", "affix_length", "frequency")),
            "VNIR: invalid similarity or frequency threshold")
    packs = resources["packs"]
    for ident, pack in packs.items():
        require(pack["label"] and pack["guidance"] and pack["inspiration_model"]
                and pack["structures"] and set(pack["structures"]) <= STRUCTURES,
                f"VNIR: invalid naming resource {ident}")
        if pack["mode"] == "reference":
            url = urlsplit(pack["reference_url"])
            require(url.scheme == "https" and bool(url.netloc) and "phonotactics" not in pack,
                    f"VNIR: research pack lacks attribution or contains unreviewed generation data: {ident}")
        else:
            require(pack["mode"] == "synthetic" and pack["reference_url"] is None
                    and all(pack["phonotactics"][key] for key in ("onsets", "medials", "codas", "bynames"))
                    and set(pack["entity_forms"]) <= set(pack["structures"])
                    and all(pack["entity_forms"].values()), f"VNIR: invalid fictional pack {ident}")
    for ident, region in resources["regions"].items():
        require(indexed.get(ident, {}).get("path") == region["source_path"]
                and indexed[ident]["type"] == "locations" and set(region["inspiration_packs"]) <= packs.keys(),
                "VNIR: invalid naming region or source")
        require(region["confirmed_convention"] is None or region.get("convention_source"),
                "VNIR: confirmed regional convention requires separate evidence")
        if region.get("convention_source"):
            repository_file(root, region["convention_source"], "naming convention evidence")
    require(resources["species_reference"] == SPECIES_REF, "VNIR: name resources must use the lineage authority")
    require(review["authority"] == "state/identity-reviews.json", "VNIR: wrong identity review authority")
    legacy = read_json(root / review["authority"])["reviews"]
    positions = [r["authority_position"] for r in review["cases"].values()]
    require(set(positions) == set(range(len(legacy))) and len(positions) == len(legacy),
            "VNIR: historical identity review coverage differs")
    for item in review["cases"].values():
        original = legacy[item["authority_position"]]
        digest = sha256(json.dumps(original, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        category = "confirmed-distinct" if original["status"] == "distinct-records" else "historical-ambiguity"
        require(item["expected_status"] == original["status"] and item["classification"] == category
                and item["authority_sha256"] == digest and set(original["entity_ids"]) <= indexed.keys(),
                "VNIR: collision disposition or identity authority differs")
    for row in review["same_name_exceptions"].values():
        owners = row["entity_ids"]
        require(len(owners) == 2 and len(set(owners)) == 2 and set(owners) <= indexed.keys()
                and row["source_refs"] == [indexed[ident]["path"] for ident in owners]
                and row["classification"] == "confirmed-distinct" and row["reason"],
                "VNIR: named exception must cite each distinct owner")
        for ref in row["source_refs"]:
            repository_file(root, ref, "same-name exception evidence")
    for row in review["kinship"].values():
        require(row["classification"] in KINSHIP and row["note"], "VNIR: invalid kinship review")
        repository_file(root, row["source_ref"], "kinship evidence")
    if not deep:
        return 0
    schema = Draft202012Validator(read_json(root / STORE / "record.schema.json"))
    rows = derive_registry(root)
    public = {row["entity_id"] for row in rows}
    controlled = set(read_json(root / "state/relationships/registry.json")["player_controlled_refs"])
    personas = set(read_json(root / "state/relationships/registry.json")["public_identity_refs"])
    access = read_json(root / ACCESS_REF)["people"]
    for row in rows:
        schema.validate(row)
        require(row["entity_id"] not in controlled - personas and set(row["confirmed_family_refs"]) <= public,
                "VNIR: protected identity in naming projection")
        if row["entity_type"] == "public-persona":
            require(not row["aliases"] and not row["confirmed_family_refs"] and row["source_refs"] == [
                "state/relationships/registry.json"], "VNIR: public identity has a restricted link")
        if row["entity_type"] in PERSON_TYPES:
            require(row["aliases"] == access[row["entity_id"]].get("aliases", []),
                    "VNIR: naming projection exceeds reviewed alias policy")
    return len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    print(f"VNIR valid: {validate_naming(args.root)} independently reviewed names and personas")

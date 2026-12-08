"""Validate VLCS evidence, artwork, and the server-side publication boundary."""
import argparse
from collections import Counter
from pathlib import Path
import re
import sys

from jsonschema import Draft202012Validator

if __package__:
    from .character_context import ADULT_APPAREL, EVIDENCE, KINDS, SECTION_FIELDS, STORE, ROOT, art_manifest, directory
    from .validate import read_json, repository_file, require
    from .character_artwork import ART_MIMES, CANDIDATE, validate_artwork_adoption, validate_image
else:
    from character_context import ADULT_APPAREL, EVIDENCE, KINDS, SECTION_FIELDS, STORE, ROOT, art_manifest, directory
    from validate import read_json, repository_file, require
    from character_artwork import ART_MIMES, CANDIDATE, validate_artwork_adoption, validate_image


MEASUREMENTS = {"height", "weight", "length", "wingspan", "chest", "bust", "underbust", "waist",
                "hips", "shoulders", "inseam", "hand", "arm_length", "neck", "horn_size"}
SAFE_ART_DIRS = {"artwork/character-references", "artwork/characters", "artwork/companions", "artwork/player-cards", "artwork/dragons"}
PUBLIC_REVIEW_FIELDS = {"display_name", "aliases", "species", "profession", "locations", "region", "living_status",
                        "relationship_categories", "combat", "social", "economics", "history", "relationships"}


def validate_profile(profile, sheet, ident, evidence_file, schema):
    errors = list(Draft202012Validator(schema).iter_errors(profile))
    require(not errors, f"{ident}: invalid living profile: {errors[0].message if errors else ''}")
    kind = profile["kind"]
    require(kind in KINDS, f"{ident}: unrecognized anatomy profile")
    sections = profile["sections"]
    for section, fields in sections.items():
        require(section in SECTION_FIELDS and set(fields) <= SECTION_FIELDS[section], f"{ident}: unsupported profile fields")
        for key, evidence in fields.items():
            require(evidence["evidence"] in EVIDENCE, f"{ident}: invalid evidence state")
            for path in evidence["source_refs"]:
                evidence_file(path)
            value = evidence["value"]
            if evidence["evidence"] in {"unknown","not-applicable","restricted"}:
                require(value is None, f"{ident}: unknown or restricted value exported")
            else:
                require(value is not None, f"{ident}: evidence claim requires a value")
            if section == "culture":
                if __package__:
                    from .validate_cultures import validate_individual_field
                else:
                    from validate_cultures import validate_individual_field
                validate_individual_field(ident, key, value)
                if key == "language_references" and value:
                    references = read_json(evidence_file("state/cultures/registry.json"))["domains"]["language_references"]["entries"]
                    available = {row["language_id"] for row in references
                                 if evidence["visibility"] != "player_known" or row["visibility"] == "reviewed-reference"}
                    require(all(row["language_id"] in available for row in value), f"{ident}: unknown or unpublished language")
                if key in {"ancestral_region", "current_residence"} and value is not None:
                    locations = {row["id"] for row in read_json(evidence_file("index.json"))["entries"]
                                 if row["type"] == "locations" and (evidence["visibility"] != "player_known"
                                                                  or row["visibility"] != "gm-secret")}
                    require(isinstance(value, str) and value in locations, f"{ident}: unknown or restricted location")
            if section == "appearance" and key in MEASUREMENTS and value is not None:
                units = {"lb","kg"} if key == "weight" else {"in","ft","cm","m"}
                require(isinstance(value, dict) and type(value.get("value")) in (int,float)
                        and value["value"] > 0 and value.get("unit") in units, f"{ident}: invalid {key} unit or value")
            if section == "appearance" and key in ADULT_APPAREL:
                require(type(sheet.get("age")) is int and sheet["age"] >= 18 or
                        ident in {"morga-ironroot","sylvara-emberveil"} and
                        sections["identity"]["reference_age"]["value"] >= 18 and evidence["scope"] == "design-reference",
                        f"{ident}: adult apparel eligibility unverified")
                require(kind not in {"animal","construct","dragon","wyvern","tortle","spirit"}, f"{ident}: inappropriate apparel field")
                if key == "bra_size":
                    require(isinstance(value, dict) and re.fullmatch(r"[0-9]+[A-Z]+", value.get("label","")) is not None
                            and "convention" in value and evidence["scope"] == "design-reference",
                            f"{ident}: garment label requires convention qualification")
            if section == "combat" and key in sheet and sheet[key] is not None and evidence["scope"] == "current":
                require(value == sheet[key], f"{ident}: supplemental profile conflicts with current combat owner")
    appearance = sections.get("appearance",{})
    if {"bust","underbust"} <= appearance.keys():
        a,b = [appearance[key]["value"] for key in ("bust","underbust")]
        scale = {"ft":12,"in":1,"cm":1/2.54,"m":100/2.54}
        require(a["value"]*scale[a["unit"]] >= b["value"]*scale[b["unit"]], f"{ident}: underbust exceeds bust")
    masteries = sections.get("skills",{}).get("mastery",{}).get("value",{})
    require(isinstance(masteries,dict) and len({key.casefold() for key in masteries}) == len(masteries)
            and all(type(v) is int and 0 <= v <= 5 for v in masteries.values()), f"{ident}: invalid or duplicate mastery")
    abilities = sections.get("magic",{}).get("abilities",{}).get("value",[])
    require(isinstance(abilities,list) and len({a["id"] for a in abilities}) == len(abilities), f"{ident}: duplicate ability ID")
    for ability in abilities:
        require(ability["id"] and ability["name"] and ability["resource"] and type(ability["activation_cost"]) is int
                and ability["activation_cost"] >= 0 and ability["certification"] in {"played","unverified","proposed"},
                f"{ident}: invalid ability tariff, resource or certification")
    if ident == "fenn-quickwhistle":
        require(sheet["sex"] == "male" and sections["identity"]["pronouns"]["value"] == "he/him",
                "Fenn’s established pronouns must be preserved")


def validate_vlcs(root, records, *, verify_artwork=True):
    base = root / STORE
    owner_ids = {ident for ident, row in records.items() if row["type"] in {"characters","creatures"}}
    access = read_json(base / "access.json")
    require(access["schema_version"] == 1 and set(access["people"]) <= owner_ids, "invalid reviewed publication IDs")
    for ident, review in access["people"].items():
        require(records[ident]["visibility"] != "gm-secret" and set(review) <= PUBLIC_REVIEW_FIELDS,
                "restricted or unreviewed field in public character policy")
    perceptions = access.get("perceptions", {})
    known = read_json(root / "state/relationships/registry.json")["public_identity_refs"]
    require(set(perceptions) <= set(known) and not set(perceptions) & owner_ids,
            "public perceptions must use the relationship registry’s distinct references")
    for ident, ref in perceptions.items():
        require(set(ref) == {"name","profession","rank","source_ref","living_status"} and ref["name"] == known[ident],
                "perception has an unreviewed field or a different public name")
        repository_file(root, ref["source_ref"], "public perception evidence")
    public_ids = set(access["people"]) | set(perceptions)
    for view, members in access["views"].items():
        require(len(set(members)) == len(members) and set(members) <= public_ids, f"invalid people view {view}")
    for edge in access["public_connections"]:
        require({edge["source"],edge["target"]} <= set(access["people"]), "hidden character graph endpoint")
        repository_file(root, edge["source_ref"], "character graph evidence")
    art = art_manifest(root)
    require(art["schema_version"] == 1, "invalid artwork version")
    seen_ids, files, digests = set(), set(), set()
    for row in art["records"]:
        ident, ref = row["id"], row["file"]
        require(ident not in seen_ids and row["entity_id"] in owner_ids | set(perceptions)
                and set(row["subjects"]) <= owner_ids | set(perceptions),
                "duplicate artwork or invalid subject")
        seen_ids.add(ident)
        for source in row["source_refs"]:
            if verify_artwork or not source.startswith("artwork/"):
                repository_file(root, source, "artwork evidence")
        if ref is None:
            require(not row["public"] and row["approval"] == "pending-bytes-and-review"
                    and str(Path(row["reserved_destination"]).parent) in SAFE_ART_DIRS,
                    "pending artwork must have a repository reservation and no public URL")
        else:
            require(str(Path(ref).parent) in SAFE_ART_DIRS and ref not in files
                    and row["approval"] in {"existing-gallery", "approved-reference", CANDIDATE}, "invalid artwork resource or approval")
            if row["approval"] == CANDIDATE:
                require(row["public"] and row["entity_id"] in access["people"]
                        and row["subjects"] == [row["entity_id"]] and row["review_status"] == "visual-review-passed"
                        and row["collection"] in {"I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"}
                        and row["visibility"] == "public-review",
                        f"{ident}: missing or restricted candidate review")
            if verify_artwork:
                image_file = repository_file(root, ref, "artwork file")
                validate_image(image_file, row, digests, require)
            if row["entity_id"] in perceptions:
                require(row["approval"] == "approved-reference" and row["subjects"] == [row["entity_id"]]
                        and row["source_refs"] == [perceptions[row["entity_id"]]["source_ref"]],
                        "public perception artwork must cite only its public identity")
            require(not row["public"] or row["entity_id"] in public_ids,"artwork exposes an unreviewed identity")
            files.add(ref)
    gallery = {p.relative_to(root).as_posix() for folder in SAFE_ART_DIRS if (root/folder).is_dir() for p in (root/folder).iterdir() if p.is_file() and p.suffix in ART_MIMES}
    if verify_artwork:
        require(gallery == files, "character artwork manifest coverage differs")
    review_ledger = base / "phase-vii-artwork-review.json"
    if review_ledger.is_file():
        production = read_json(base / "phase-vi-production.json")
        population = read_json(base / "phase-v-coverage.json")["owners"]
        eligible = {ident for ident, owner in population.items()
                    if owner["artwork_prompt_status"] == "production-reference"}
        require(eligible <= production["owners"].keys(), "eligible character or creature lacks an artwork production entry")
        validate_artwork_adoption(root, art["records"], production, read_json(review_ledger), repository_file, require)
    elif any(row.get("approval_source") for row in art["records"]):
        require(False, "approved artwork is missing the review ledger")
    forms=read_json(base/"forms.json")
    schema=read_json(base/"profile.schema.json")
    for ident,profile in forms["profiles"].items():
        require(ident in owner_ids,"invalid form owner")
        validate_profile(profile,{},ident,lambda ref: repository_file(root,ref,"form evidence"),schema)
    designs = read_json(base / "design-queue.json")["proposals"]
    require(len({d["entity_id"] for d in designs}) == len(designs),"duplicate design proposal")
    for design in designs:
        require(design["entity_id"] in owner_ids and design["status"]=="proposed-design","design approval boundary differs")
        for ref in design["source_refs"]:
            repository_file(root,ref,"design proposal evidence")
    if (base / "phase-iii-designs.json").is_file():
        if __package__:
            from .character_designs import validate_completion
        else:
            from character_designs import validate_completion
        validate_completion(root, records, designs)
    if (base / "phase-iv-references.json").is_file():
        if __package__:
            from .character_adoption import validate_adoption
        else:
            from character_adoption import validate_adoption
        validate_adoption(root, records, schema, validate_profile)
    if (base / "phase-v-coverage.json").is_file():
        if __package__:
            from .character_population import validate_population
        else:
            from character_population import validate_population
        validate_population(root, deep=verify_artwork)
    phase_review = base / "phase-ii-design-review.json"
    if phase_review.is_file():
        review = read_json(phase_review)
        comparisons = review["comparisons"]
        require(review["schema_version"] == 1 and len({row["entity_id"] for row in comparisons}) == len(comparisons),
                "invalid or duplicate design comparisons")
        for row in comparisons:
            require(row["entity_id"] in owner_ids and row["disposition"] and row["source_refs"],
                    "design comparison requires a verified owner and disposition")
            for ref in row["source_refs"]:
                repository_file(root, ref, "design comparison evidence")
        for candidate in review["unresolved_identity_candidates"]:
            require(candidate["status"] == "candidate-unverified" and candidate["potential_match"] in owner_ids,
                    "unresolved identity candidates must remain distinct from confirmed aliases")
        prompts = read_json(base / "phase-ii-prompts.json")
        require(prompts["schema_version"] == 1 and set(prompts["prompts"]) <= owner_ids
                and all(isinstance(text, str) and text.strip() for text in prompts["prompts"].values()),
                "invalid Phase II artwork prompt")
    audit = read_json(base / "completeness.json")
    public_owners = {ident for ident in owner_ids if records[ident]["visibility"] != "gm-secret"}
    require(Counter(row["id"] for row in audit["owners"]) == Counter(public_owners),
            "per-owner public audit coverage is stale or includes restricted identities")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root",type=Path,default=ROOT)
    args=cli.parse_args()
    records={r["id"]:r for r in read_json(args.root/"index.json")["entries"]}
    validate_vlcs(args.root,records)
    data=directory(args.root)
    print(f"VLCS valid: {len(data['people'])} reviewed player-facing profiles")


if __name__=="__main__":
    main()

"""Check population coverage and the authority of Phase V reference claims."""
from math import isfinite

if __package__:
    from .character_context import ADULT_APPAREL, SECTION_FIELDS, STORE, read_sheet
    from .validate import read_json, repository_file, require
else:
    from character_context import ADULT_APPAREL, SECTION_FIELDS, STORE, read_sheet
    from validate import read_json, repository_file, require

SOURCE_BOUND = "exempt-source-bound"
NOT_HUMANOID = {"animal", "construct", "dragon", "spirit", "tortle", "wyvern"}
FITTING_FIELDS = {"chest", "waist", "hips", "shoulders", "inseam", "hand", "foot_size", "arm_length", "neck"}
MEASUREMENTS = FITTING_FIELDS | {"height", "weight", "length", "wingspan"}
DISPOSITIONS = {SOURCE_BOUND, "reviewed-and-enriched", "reviewed-priority-reference"}
SCOPE_BY_EVIDENCE = {"established-played": "reference", "historical": "historical",
                     "player-approved-design": "design-reference"}


def validate_population(root, *, deep=True):
    base = root / STORE
    path = base / "phase-v-coverage.json"
    if not path.is_file():
        return
    entries = {r["id"]: r for r in read_json(root / "index.json")["entries"] if r["type"] in {"characters", "creatures"}}
    coverage = read_json(path)
    owners = coverage["owners"]
    eligible = {i for i, r in entries.items() if r["visibility"] != "gm-secret"}
    require(owners.keys() == eligible, "Phase V must account for every reviewable owner")
    if deep:
        require(coverage["restricted_indexed_owner_count"] == len(entries) - len(eligible),
                "Phase V restricted-owner aggregate is stale")
    prior_backlog = read_json(base / "phase-iv-backlog.json")["uncovered_owners"]
    refs = read_json(base / "phase-v-references.json")
    reference = refs["source_ref"]
    profiles = refs["profiles"]
    require(profiles.keys() <= owners.keys() and "theron-ashvale" not in profiles,
            "Phase V cannot adopt references for a secret or player-controlled owner")
    require(all(i == row["owner_id"] and row["status"] in DISPOSITIONS and row["source_refs"]
                and (row["status"] != SOURCE_BOUND or row["exemption"])
                for i, row in owners.items()), "missing per-owner review disposition")
    require(all(owners[i]["status"] == SOURCE_BOUND or i in profiles for i in prior_backlog),
            "previously uncovered owner lacks a reference or explicit exemption")
    if not deep:
        return

    review = read_json(base / "phase-v-decisions.json")["owners"]
    previous = read_json(base / "phase-iv-decisions.json")["owners"]
    expected = {i: set(row["deferred"]) for i, row in previous.items() if row["deferred"]}
    require({i: set(rows) for i, rows in review.items()} == expected, "previously deferred field lacks a disposition")
    access = read_json(base / "access.json")["people"]
    forms = read_json(base / "forms.json")["profiles"]
    prior_profiles = read_json(base / "phase-iv-references.json")["profiles"]
    repository_file(root, reference, "Phase V authorization")
    for ident, row in profiles.items():
        owner_path = entries[ident]["path"]
        require(row["owner_ref"] == owner_path and row["sections"], f"{ident}: reference owner mismatch")
        sheet = read_sheet(root / owner_path)
        established = sheet.get("living_profile", forms.get(ident, {})).get("sections", {})
        prior = prior_profiles.get(ident, {}).get("sections", {})
        appearance = row["sections"].get("appearance", {})
        age = sheet.get("age") or row["sections"].get("identity", {}).get("reference_age", {}).get("value")
        require(not appearance.keys() & ADULT_APPAREL, f"{ident}: intimate apparel extends beyond existing authority")
        if age is None or age < 18 or row["kind"] in NOT_HUMANOID:
            require(not appearance.keys() & FITTING_FIELDS, f"{ident}: fitting requires compatible anatomy and adult reference")
        for section, fields in row["sections"].items():
            require(section in SECTION_FIELDS and fields.keys() <= SECTION_FIELDS[section],
                    f"{ident}: unsupported population field")
            for field, claim in fields.items():
                previous_claim = established.get(section, {}).get(field) or prior.get(section, {}).get(field, {})
                require(previous_claim.get("evidence") in {None, "unknown", "proposed-design"},
                        f"{ident}: population reference would overwrite established {field}")
                require(claim["value"] is not None and owner_path in claim["source_refs"]
                        and reference in claim["source_refs"] and SCOPE_BY_EVIDENCE.get(claim["evidence"]) == claim["scope"],
                        f"{ident}: invalid provenance or current-state claim")
                require(claim["visibility"] in {"player_known", "gm_reference"}
                        and (claim["visibility"] != "player_known" or ident in access),
                        f"{ident}: disclosure without publication approval")
                for source in claim["source_refs"]:
                    repository_file(root, source, "Phase V claim")
                if section == "appearance" and field in MEASUREMENTS:
                    value = claim["value"]
                    unit = "lb" if field == "weight" else "ft" if field in {"length", "wingspan"} else "in"
                    require(isinstance(value, dict) and type(value.get("value")) in (int, float)
                            and isfinite(value["value"]) and value["value"] > 0 and value.get("unit") == unit,
                            f"{ident}: invalid reference measurement")

    techniques = read_json(base / "phase-v-techniques.json")["techniques"]
    old = read_json(base / "phase-iv-techniques.json")["techniques"]
    deferred = {i for i, row in old.items() if row["definition_status"] == "deferred-definition"}
    require(techniques.keys() == deferred, "deferred techniques need individual review")
    for ident, row in techniques.items():
        require(row["owner"] == old[ident]["owner"] and row["name"] == old[ident]["name"]
                and row["functional_certification"] == "uncertified" and row["individual_mastery"] == "unverified"
                and row["discovery"] == "unreviewed" and row["effect_limits"] and row["review_reason"],
                f"{ident}: review cannot grant active capability")
        if row["definition_status"] == "approved-design":
            require(row["approval"] == "approved-definition-only" and entries[row["owner"]]["status"] == "canon",
                    f"{ident}: definition owner requires established identity")
    briefs = read_json(base / "phase-v-artwork.json")["items"]
    require(briefs.keys() <= profiles.keys() and all("file" not in row and row["prompt"] for row in briefs.values()),
            "artwork briefs cannot be published as image files")

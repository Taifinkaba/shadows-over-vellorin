"""Check approved Phase IV references against their original owners."""
if __package__:
    from .character_context import ADULT_APPAREL, STORE, read_sheet
    from .character_designs import validate_measurements
    from .validate import read_json, repository_file, require
else:
    from character_context import ADULT_APPAREL, STORE, read_sheet
    from character_designs import validate_measurements
    from validate import read_json, repository_file, require

ASSESSMENT_TOTALS = {"rhovan-ashfang": 19, "morga-ironroot": 31, "sylvara-emberveil": 15}


def validate_adoption(root, records, schema, validate_profile):
    base = root / STORE
    evidence_file = base / "phase-iv-references.json"
    if not evidence_file.is_file():
        return
    authority = read_json(evidence_file)
    reference = authority["source_ref"]
    repository_file(root, reference, "Phase IV authority")
    decisions = read_json(base / "phase-iv-decisions.json")["owners"]
    drafts = read_json(base / "phase-iii-designs.json")["proposals"]
    access = read_json(base / "access.json")
    forms = read_json(base / "forms.json")["profiles"]
    owner_paths = {row["id"]: row["path"] for row in read_json(root / "index.json")["entries"]}
    require(set(decisions) == set(drafts), "Phase IV must account for every Phase III packet")
    require(set(authority["profiles"]) <= decisions.keys(), "unknown Phase IV profile owner")
    for ident, row in authority["profiles"].items():
        require(records[ident]["visibility"] != "gm-secret" and row["owner_ref"] == owner_paths[ident],
                f"{ident}: restricted or mismatched Phase IV owner")
        sheet = read_sheet(root / row["owner_ref"])
        prior = sheet.get("living_profile", forms.get(ident, {})).get("sections", {})
        for section, fields in row["sections"].items():
            for field, claim in fields.items():
                require(section + "." + field in decisions[ident]["adopted"] and reference in claim["source_refs"]
                        and claim["evidence"] == "player-approved-design" and claim["scope"] == "design-reference",
                        f"{ident}: missing field-level design approval")
                require(field not in prior.get(section, {}) or prior[section][field]["evidence"] in {"unknown", "proposed-design"},
                        f"{ident}: Phase IV would overwrite supported evidence")
                require(claim["visibility"] != "player_known" or ident in access["people"],
                        f"{ident}: reference has no player disclosure authorization")
        appearance = row["sections"].get("appearance", {})
        require(not appearance.keys() & ADULT_APPAREL, f"{ident}: adult apparel beyond existing authority")
        measures = {key: claim["value"] for key, claim in appearance.items()
                    if isinstance(claim["value"], dict) and claim["value"].get("unit") in {"in", "lb"}}
        if row["kind"] not in {"dragon", "wyvern", "animal", "spirit", "construct", "tortle"}:
            validate_measurements(measures, ident)
        if ident == "mira-thorne":
            require(not measures, "Mira Thorne is a minor")
        if ident == "theron-ashvale":
            require(set(row["sections"]) == {"appearance"}, "Theron's characterization and progression are player-controlled")
        person = row["sections"].get("species_details", {}).get("person_form_reference")
        if person:
            require(drafts[ident]["form_record_status"] == "proposed-form"
                    and person["visibility"] == "gm_reference"
                    and person["value"]["permission"].startswith("Illustration only."),
                    f"{ident}: illustration asserts transformation permission")
        assessment = row["sections"].get("combat", {}).get("prospective_assessment")
        if assessment:
            values = assessment["value"]
            total = ASSESSMENT_TOTALS.get(ident)
            require(total is not None and values["natural_defense"] + values["equipment_total"] == total
                    and values["equipped_defense"] == total and sheet["equipped_defense"] == total,
                    f"{ident}: prospective DEF does not balance against authoritative equipped total")
        if ident == "fenn-quickwhistle":
            require(sheet["sex"] == "male", "Fenn remains male")
        # The full approved overlay is validated separately from the base owner.
        overlay = {"schema_version": 1, "kind": row["kind"], "sections": row["sections"]}
        if ident == "fenn-quickwhistle":
            overlay["sections"] = {"identity": prior["identity"], **row["sections"]}
        validate_profile(overlay, sheet, ident, lambda path: repository_file(root, path, "Phase IV claim source"), schema)

    expected_abilities = {a["id"]: a for d in drafts.values() for a in d.get("proposed_abilities", ())}
    techniques = read_json(base / "phase-iv-techniques.json")["techniques"]
    require(set(techniques) == set(expected_abilities), "per-technique review coverage differs")
    for ident, technique in techniques.items():
        prior = expected_abilities[ident]
        require(technique["owner"] == prior["owner"] and technique["name"] == prior["name"]
                and technique["definition_status"] in {"approved-design", "deferred-definition", "existing-authority"}
                and technique["functional_certification"] in {"uncertified", "see-existing-owner"}
                and technique["individual_mastery"] in {"unverified", "see-existing-owner"}
                and technique["theoretical_knowledge"] == "unverified" and technique["discovery"] == "unreviewed"
                and technique["effect_limits"] and type(technique["resource_cost"]) is int and technique["resource_cost"] > 0,
                f"{ident}: unsafe activation or unbounded technique review")
        if technique["definition_status"] == "approved-design":
            require(technique["approval"] == "approved-definition-only"
                    and technique["functional_certification"] == "uncertified",
                    f"{ident}: definition review falsely grants mastery")
    production = read_json(base / "phase-iv-artwork.json")["items"]
    drafts_art = read_json(base / "phase-iii-artwork.json")["items"]
    require(production.keys() == drafts_art.keys(), "artwork production review lost a prompt")
    for ident, row in production.items():
        require(1 <= row["priority"] <= 5 and "file" not in row and row["prompt"],
                f"{ident}: production brief pretends to supply an artwork file")

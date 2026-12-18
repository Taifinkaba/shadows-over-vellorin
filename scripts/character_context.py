"""Read character authorities for VLCS and build a reviewed encyclopedia view."""
import argparse
import json
from pathlib import Path
import re

import yaml

if __package__:
    from .validate import read_json
else:
    from validate import read_json

ROOT = Path(__file__).resolve().parents[1]
STORE = "state/characters"
KINDS = {"humanoid", "tiefling", "firbolg", "tabaxi", "gnoll", "tortle", "dragon", "wyvern", "construct", "spirit", "animal", "unclassified"}
EVIDENCE = {"established-played", "player-approved-design", "historical", "provisional",
            "proposed-design", "session-reference", "unknown", "not-applicable", "conflicting", "restricted"}
ATTRIBUTES = ("str", "dex", "con", "int", "wis", "cha")
BASE_COMBAT = ("rank", "level", "hp", "hp_max", "mp", "mp_max", "defense", "equipped_defense", *ATTRIBUTES)
ADULT_APPAREL = {"bust", "underbust", "bra_size"}
APPEARANCE_FIELDS = {
    "height", "weight", "body_type", "body_shape", "build", "musculature", "chest", "bust", "underbust", "bra_size",
    "waist", "hips", "shoulders", "inseam", "arm_length", "hand", "foot_size", "neck", "skin", "skin_texture", "skin_undertone", "pigmentation", "freckles",
    "fur", "scales", "mane", "muzzle", "digit_structure", "hair", "hair_length", "hair_texture", "hairstyle",
    "eyes", "eye_shape", "face", "jawline", "cheekbones", "lips", "facial_hair", "grooming", "disabilities", "nose", "ears", "horns", "horn_size", "tusks", "claws", "tail", "wings", "shell",
    "scars", "tattoos", "birthmarks", "distinctive_features", "posture", "gait", "voice", "accent", "speech",
    "visual_reference", "bearing_reference", "length", "wingspan", "shell_dimensions", "shell_color", "shell_condition", "limb_structure",
}
SECTION_FIELDS = {
    "identity": {"given_name", "family_name", "titles", "nicknames", "aliases", "perceived_identities", "species",
                 "subspecies", "lineage", "sex", "pronouns", "gender_identity", "chronological_age", "apparent_age",
                 "reference_age", "birth_date", "birthplace", "citizenship", "languages", "occupation", "profession",
                 "social_standing", "living_status", "sapience", "adult_eligibility", "breed"},
    "appearance": APPEARANCE_FIELDS,
    "culture": {"ethnic_heritage", "ancestral_backgrounds", "mixed_heritage", "ancestral_region", "nationality",
                "current_residence", "cultural_upbringing", "family_traditions", "language_references",
                "religious_observance", "social_circumstances", "personal_preferences", "speech_characteristics"},
    "combat": set(BASE_COMBAT) | {"separate_pools", "class", "conditional_defense", "unspent_attributes",
                "physical_resistance", "magical_resistance", "elemental_resistances", "movement",
                "prospective_assessment", "weapon_damage", "reported_defense", "defensive_capabilities", "behavior", "vulnerabilities", "transformations"},
    "skills": {"mastery", "previous_mastery", "unverified_progression", "training", "literacy", "certification", "research",
               "professional_reference", "theoretical_mastery", "practical_mastery", "transferable_knowledge", "techniques"},
    "magic": {"abilities", "healing_certification", "affinity", "forms", "breath", "resistances", "constraints"},
    "equipment": {"equipped", "stored", "clothing", "visual_attire", "tools", "books", "consumables", "integrity", "ownership",
                  "custody", "enchantments", "mounts", "wagons", "bonuses"},
    "economics": {"ledger_ref", "employment", "income", "salary", "expenses", "businesses", "property",
                  "debts", "investments", "receivables", "obligations", "sharing"},
    "history": {"background", "family", "education", "first_appearance", "last_appearance", "residence",
                "last_location", "current_location", "factions", "former_affiliations", "responsibilities", "objectives",
                "assignments", "accomplishments", "injuries", "milestones", "schedule"},
    "species_details": {"true_form", "humanoid_form", "true_form_reference", "person_form_reference", "illustration_reference", "affinity", "lifespan", "territory", "cultural_background", "locomotion",
                        "materials", "core", "purpose", "creator", "authorization", "autonomy", "sapience",
                        "memory", "communication", "power_source", "repair", "maintenance", "condition",
                        "manifestation", "consciousness", "bond_owner", "bond_strength", "resources", "restrictions",
                        "markings", "shell_mass_scope", "temperament", "training", "health", "carrying_capacity", "pulling_capacity",
                        "owner", "custodian", "companions"},
}
MODES = {
    "naming": ("identity",),
    "agency": ("identity", "social"),
    "culture": ("identity", "culture", "appearance", "artwork"),
    "compact": ("identity", "identity_reference", "appearance", "social", "combat"),
    "full": ("identity", "identity_reference", "appearance", "visual_attire", "social", "combat", "combat_assessment", "historical_combat", "skills", "magic", "equipment", "economics",
             "relationships", "history", "species_details", "historical_skills", "artwork"),
    "appearance": ("identity", "identity_reference", "appearance", "appearance_reference", "visual_attire", "species_details"),
    "artwork": ("identity", "appearance", "artwork", "species_details"),
    "combat": ("identity", "combat", "combat_assessment", "historical_combat", "skills", "magic", "equipment"),
    "social": ("identity", "social", "relationships"),
    "professional": ("identity", "skills", "historical_skills", "economics", "history"),
    "relationship": ("identity", "relationships"),
    "history": ("identity", "history"),
    "party": ("identity", "social", "combat", "skills"),
    "faction": ("identity", "history", "social"),
    "design-review": ("identity", "appearance", "appearance_reference", "social", "species_details",
                      "historical_combat", "skills", "magic", "equipment", "artwork"),
}


def read_sheet(path):
    if not path.is_file():
        return {}
    return parse_sheet(path.read_text())


def parse_sheet(text):
    """Parse a current sheet or an immutable pre-event snapshot."""
    match = re.search(r"\n## Character sheet\s*\n```yaml\n(.*?)\n```", text, re.S)
    return yaml.load(match[1], Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))["character_sheet"] if match else {}


def art_manifest(root):
    return read_json(root / STORE / "artwork.json")


def profile_kind(sheet, entity, policy):
    if sheet.get("living_profile"):
        return sheet["living_profile"]["kind"]
    for kind, ids in policy["kinds"].items():
        if entity["id"] in ids:
            return kind
    ancestry = str(sheet.get("ancestry", "")).casefold()
    if ancestry in KINDS:
        return ancestry
    if "construct" in ancestry or "sentinel" in ancestry:
        return "construct"
    if "spirit" in ancestry or ancestry == "dryad":
        return "spirit"
    return "humanoid" if entity["type"] == "characters" else "unclassified"


def active_social(root):
    registry = read_json(root / "state/relationships/registry.json")
    profiles = {}
    for ref in registry["profiles"]:
        payload = read_json(root / ref)
        profiles.update((p["character_id"], p) for p in payload)
    return profiles


def known_claims(sheet, section, *, reference_design=False):
    claims = sheet.get("living_profile", {}).get("sections", {}).get(section, {})
    admitted = {"established-played", "player-approved-design"}
    if reference_design:
        admitted.update({"session-reference", "provisional", "historical"})
    return {key: value for key, value in claims.items()
            if value["visibility"] == "player_known" and value["evidence"] in admitted and key not in ADULT_APPAREL}


def cultural_claims(sheet):
    claims = {}
    for section, fields in (("identity", {"subspecies", "birthplace", "citizenship", "languages"}),
                            ("skills", {"literacy"}), ("culture", SECTION_FIELDS["culture"])):
        claims.update({key: value for key, value in known_claims(sheet, section).items() if key in fields})
    return claims


def owned_value(value, source, scope="reference"):
    return dict(value=value, evidence="owner-record" if value is not None else "unknown", scope=scope, source_refs=[source])


def historical_readings(sheet, section):
    """Publish only historical claims already cleared for player access."""
    claims = sheet.get("living_profile", {}).get("sections", {}).get(section, {})
    return {key: claim for key, claim in claims.items()
            if claim["visibility"] == "player_known" and claim["scope"] == "historical"
            and claim["evidence"] in {"established-played", "historical"}}


def design_review(root, ident):
    path = root / STORE / "phase-iii-designs.json"
    if not path.is_file():
        return {}
    draft = read_json(path)["proposals"].get(ident)
    if not draft:
        return {}
    artwork = read_json(root / STORE / "phase-iii-artwork.json")["items"].get(ident)
    return {"pending_design": draft, "pending_artwork": artwork}


def supplemental_registry(root, filename, member):
    path = root / STORE / filename
    return read_json(path)[member] if path.is_file() else {}


def reference_sheet(sheet, form, adopted):
    """Compose the view with established owner claims taking precedence."""
    profile = sheet.get("living_profile", form)
    if not adopted:
        return {**sheet, "living_profile": profile} if profile else sheet
    sections = {key: dict(fields) for key, fields in profile.get("sections", {}).items()}
    for key, values in adopted["sections"].items():
        target = sections.setdefault(key, {})
        for field, claim in values.items():
            if field not in target or target[field]["evidence"] in {"unknown", "proposed-design"}:
                target[field] = claim
    return {**sheet, "living_profile": {
        "schema_version": 1, "kind": profile.get("kind", adopted["kind"]), "sections": sections,
    }}


def population_sheet(ident, sheet, forms, adopted, population):
    reference = reference_sheet(sheet, forms.get(ident, {}), adopted.get(ident))
    return reference_sheet(reference, {}, population.get(ident))


def directory(root, *, include_candidates=False):
    """Build public data with reviewed IDs and an explicit section projection."""
    root = Path(root)
    rows = {e["id"]: e for e in read_json(root / "index.json")["entries"]}
    policy = read_json(root / STORE / "access.json")
    artwork = art_manifest(root)["records"]
    if not include_candidates:
        artwork = [item for item in artwork if item["approval"] != "quality-reviewed-candidate"]
    review_ledger = root / STORE / "phase-vii-artwork-review.json"
    reviews = read_json(review_ledger)["reviews"] if include_candidates and review_ledger.is_file() else {}
    forms = read_json(root / STORE / "forms.json")["profiles"]
    social = active_social(root)
    adoption = supplemental_registry(root, "phase-iv-references.json", "profiles")
    population = supplemental_registry(root, "phase-v-references.json", "profiles")
    groups = policy["views"]
    portraits = {}
    for art in artwork:
        if art["file"] and art["public"]:
            projection = {
                key: art[key] for key in ("id", "type", "form", "era", "approval", "notes",
                                           "collection", "priority", "width", "height") if key in art
            }
            if art["id"] in reviews:
                review = reviews[art["id"]]
                projection.update(disposition=review["disposition"], corrected=bool(review.get("correction")))
            portraits.setdefault(art["entity_id"], []).append(projection)
    result = []
    for ident, review in policy["people"].items():
        e = rows[ident]
        if e["visibility"] == "gm-secret":
            continue
        s = read_sheet(root / e["path"])
        evidence_sheet = population_sheet(ident, s, forms, adoption, population)
        kind = profile_kind(evidence_sheet, e, policy)
        portrait = portraits.get(ident, [])
        identity_evidence = known_claims(evidence_sheet, "identity")
        identity_values = {key: claim["value"] for key, claim in identity_evidence.items()}
        labels = dict(name=review.get("display_name", s.get("name", e["title"])),
                      aliases=review.get("aliases", []), species=review.get("species") or s.get("ancestry") or identity_values.get("species"),
                      sex=s.get("sex") or identity_values.get("sex"), age=s.get("age") or identity_values.get("reference_age"),
                      profession=review.get("profession") or identity_values.get("profession"),
                      factions=[name for name, members in groups.items() if ident in members],
                      locations=review.get("locations", []), region=review.get("region"), living_status=review.get("living_status"),
                      relationship_categories=review.get("relationship_categories", []))
        combat = {key: owned_value(s.get(key), e["path"], "last verified sheet reading") for key in BASE_COMBAT} if review.get("combat") else {}
        appearance = known_claims(evidence_sheet, "appearance")
        historical_combat = historical_readings(evidence_sheet, "combat")
        cultural_identity = cultural_claims(evidence_sheet)
        reviewed_identity = {k: identity_evidence[k] for k in ("reference_age", "pronouns", "species", "profession")
                             if k in identity_evidence}
        rank = s.get("rank") if combat else None
        rank_reference = historical_combat.get("rank", {}).get("value")
        art_sources = list(dict.fromkeys(source for item in artwork if item["entity_id"] == ident and item["public"]
                                         for source in item["source_refs"]))
        profile = social.get(ident, {})
        public_social = {key: profile[key] for key in ("personality_traits", "core_values", "ambitions", "interests", "likes",
                                               "communication_style", "conflict_style", "humor_style", "favorite_foods",
                                               "habits", "strengths", "weaknesses")
                         if review.get("social") and profile.get("visibility") == "player_known" and profile.get(key)}
        if (review.get("social") and profile.get("visibility") == "player_known"
                and kind not in {"dragon", "wyvern"} and profile.get("portrayal_reference")):
            public_social["portrayal_reference"] = profile["portrayal_reference"]
        sources = [e["path"]]
        if ident in population:
            published_sections = [known_claims(evidence_sheet, section) for section in ("identity", "appearance", "skills", "species_details")]
            sources.extend(ref for fields in published_sections for claim in fields.values() for ref in claim["source_refs"])
        record = dict(id=ident, kind=kind, **labels, rank=rank or rank_reference,
                      level=(s.get("level") if combat else None) or historical_combat.get("level", {}).get("value"), artwork=portrait, source_refs=list(dict.fromkeys(sources)),
                      verification=("historical-assessment" if historical_combat else "source-supported" if combat or appearance else "limited-reference"),
                      completeness="detailed" if appearance and combat else "partial",
                      sections={"identity_reference": reviewed_identity, "culture_reference": cultural_identity, "appearance": appearance, "social": public_social, "combat": combat,
                                "historical_combat": historical_combat,
                                "appearance_reference": known_claims(evidence_sheet, "equipment").get("clothing", {}),
                                "visual_attire": known_claims(evidence_sheet, "equipment").get("visual_attire", {}),
                                "combat_assessment": known_claims(evidence_sheet, "combat").get("prospective_assessment", {}),
                                "skills": known_claims(evidence_sheet, "skills"), "historical_skills": historical_readings(s, "skills"), "magic": known_claims(evidence_sheet, "magic"),
                                "equipment": s.get("equipment", []) if review.get("combat") else [],
                                "economics": review.get("economics", []), "history": review.get("history", []),
                                "relationships": review.get("relationships", []),
                                "species_details": known_claims(evidence_sheet, "species_details"),
                                "artwork": {"approved": portrait, "source_refs": art_sources}})
        result.append(record)
    for ident, review in policy.get("perceptions", {}).items():
        result.append(dict(id=ident, kind="public-perception", name=review["name"], aliases=[],
                           species=None, sex=None, age=None, profession=review["profession"],
                           factions=[name for name, members in groups.items() if ident in members],
                           locations=[], region=None, living_status=review["living_status"],
                           relationship_categories=["adventuring"], rank=review["rank"], level=None,
                           artwork=portraits.get(ident, []), source_refs=[review["source_ref"]], verification="source-supported",
                           completeness="partial", sections={key: {} for key in ("appearance", "social", "combat",
                               "skills", "magic", "equipment", "economics", "relationships", "history",
                               "species_details", "artwork")}))
    payload = {"schema_version": 1, "people": sorted(result, key=lambda row: row["name"].casefold()),
               "connections": policy["public_connections"], "views": list(groups)}
    if include_candidates:
        public = {row["id"]: row for row in result}
        payload["closed_artwork_reviews"] = [
            {"name": public[r["owner"]]["name"], "species": public[r["owner"]]["species"],
             "form": r["form"], "status": r["disposition"], "notes": r["observation"]}
            for r in reviews.values() if r["disposition"] in {"duplicate", "rejected"}
            and r["owner"] in public
        ]
    return payload


def get_context(root, ident, mode="compact", sections=None):
    if __package__:
        from .name_registry import derive_registry, find_name, name_key
    else:
        from name_registry import derive_registry, find_name, name_key
    catalog = directory(root)
    if mode == "naming":
        matches = find_name(derive_registry(root, catalog=catalog), ident)
        if len(matches) != 1:
            raise ValueError("name does not resolve to one reviewed owner or public identity")
        return matches[0]
    people = catalog["people"]
    matches = [row for row in people if row["id"] == ident]
    if not matches:
        key = name_key(ident)
        matches = [row for row in people if key and key in {name_key(label) for label in [row["name"], *row["aliases"]]}]
    if len(matches) != 1:
        raise ValueError("character not in reviewed player context" if not matches else "ambiguous reviewed character name")
    record = matches[0]
    if mode == "agency":
        if __package__:
            from .agency_context import agency_context
        else:
            from agency_context import agency_context
        return agency_context(root, record["id"], catalog=catalog)
    if mode == "culture":
        if __package__:
            from .culture_context import character_culture
        else:
            from culture_context import character_culture
        return character_culture(root, record)
    if mode not in MODES or mode == "design-review":
        raise ValueError("unsupported player context mode")
    selected = set(sections or MODES[mode])
    result = {key: record[key] for key in ("id", "name", "kind", "verification", "source_refs")}
    if "identity" in selected:
        result["identity"] = {k: record[k] for k in ("aliases", "species", "sex", "age", "profession", "factions", "locations")}
    result.update((key, value) for key, value in record["sections"].items() if key in selected and value)
    if mode == "artwork":
        result["approved_artwork_files"] = [
            {key: art[key] for key in ("id", "file", "form", "era", "source_refs")}
            for art in art_manifest(Path(root))["records"]
            if art["entity_id"] == record["id"] and art["file"] and art["public"]
            and art["approval"] == "approved-reference"
        ]
        parts = [f"Medieval high-fantasy portrait of {record['name']}."]
        for key, claim in record["sections"]["appearance"].items():
            value = claim["value"]
            figure = f'{value["value"]} {value["unit"]}' if isinstance(value, dict) and "unit" in value else value
            parts.append(f"{key.replace('_', ' ').capitalize()}: {figure}.")
        if record["species"]:
            parts.append(f"Species: {record['species']}.")
        approved_clothing = record["sections"].get("visual_attire", {}).get("value")
        approved_clothing = approved_clothing or record["sections"].get("appearance_reference", {}).get("value")
        if approved_clothing:
            parts.append(f"Approved reference clothing: {approved_clothing}")
        if record["sections"]["equipment"]:
            parts.append("Documented equipment: " + ", ".join(record["sections"]["equipment"]))
        traits = record["sections"]["social"].get("personality_traits", [])
        if traits:
            parts.append("Character bearing: " + ", ".join(traits) + ".")
        parts.append("Use the referenced form and era. Leave undocumented visual traits, attire and posture provisional.")
        result["prompt"] = " ".join(parts)
    return result



def local_context(root, ident, mode="full"):
    """Local repository reference. Keep private stores and secret owners outside this reader."""
    root = Path(root)
    rows = {row["id"]: row for row in read_json(root / "index.json")["entries"]}
    entity = rows.get(ident)
    if entity is None or entity["type"] not in {"characters", "creatures"} or entity["visibility"] == "gm-secret":
        raise ValueError("unknown or restricted local character reference")
    sheet = read_sheet(root / entity["path"])
    forms = read_json(root / STORE / "forms.json")["profiles"]
    relation_registry = read_json(root / "state/relationships/registry.json")
    social = active_social(root).get(ident)
    references = [ref for ref in relation_registry["records"] if ident in read_json(root / ref)["participants"]]
    result = {"id": ident, "name": sheet.get("name", entity["title"]), "mode": mode,
              "source_refs": list(dict.fromkeys([entity["path"]] + sheet.get("source_refs", [])))}
    selected = set(MODES[mode])
    if "identity" in selected:
        result["identity"] = {key: sheet.get(key) for key in ("name","aliases","ancestry","sex","age","role")}
    adopted = supplemental_registry(root, "phase-iv-references.json", "profiles")
    population = supplemental_registry(root, "phase-v-references.json", "profiles")
    reference = population_sheet(ident, sheet, forms, adopted, population)
    profile = reference.get("living_profile", {}).get("sections", {})
    if "combat_assessment" in selected and "prospective_assessment" in profile.get("combat", {}):
        result["combat_assessment"] = profile["combat"]["prospective_assessment"]
    for supplemental in (adopted.get(ident), population.get(ident)):
        if supplemental:
            result["source_refs"] = list(dict.fromkeys(result["source_refs"] + [
                claim_ref for fields in supplemental["sections"].values()
                for claim in fields.values() for claim_ref in claim["source_refs"]
            ]))
    if "identity" in selected and "identity" in profile:
        for key, field in (("ancestry", "species"), ("sex", "sex"), ("age", "reference_age"), ("role", "profession")):
            if result["identity"][key] is None and field in profile["identity"]:
                result["identity"][key] = profile["identity"][field]["value"]
    if "historical_combat" in selected:
        historical = profile.get("combat", {})
        result["historical_combat"] = {key: claim for key, claim in historical.items()
                                       if claim["scope"] == "historical"}
    if "combat" in selected:
        if ident == "theron-ashvale":
            checkpoint = read_json(root / "state/checkpoint.json")
            result["combat"] = dict(checkpoint["theron"], source_ref="state/checkpoint.json")
            result["separate_resources"] = checkpoint["resources"]
            result["capability_ref"] = "state/theron-capabilities.json"
        else:
            result["combat"] = {key: sheet.get(key) for key in BASE_COMBAT}
    for section, fields in profile.items():
        if section in selected:
            result.setdefault("profile_evidence", {})[section] = fields
    if "species_details" in selected and "species_details" in profile:
        result["species_details"] = profile["species_details"]
    if "social" in selected and social:
        result["social_profile"] = social
    if "relationships" in selected:
        result["relationship_refs"] = references
    if "history" in selected:
        result["recorded_context"] = sheet.get("recorded_context")
        result["assignment_owner_ref"] = "entities/mechanics/independent-assignments.md"
    if "economics" in selected:
        result["cash"] = sheet.get("personal_cash")
        if ident == "theron-ashvale":
            result["financial_owner_ref"] = "state/finance-ledger.json"
    if "equipment" in selected:
        result["equipment"] = sheet.get("equipment", [])
    if "skills" in selected:
        result["skills"] = sheet.get("skills", [])
    if "magic" in selected:
        result["abilities"] = sheet.get("abilities", [])
    if "artwork" in selected:
        result["artwork"] = [art for art in art_manifest(root)["records"] if art["entity_id"] == ident]
        result["approved_artwork"] = [art for art in result["artwork"] if art["approval"] == "approved-reference"]
        prompts = root / STORE / "phase-ii-prompts.json"
        drafts = read_json(prompts)["prompts"] if prompts.is_file() else {}
        production = supplemental_registry(root, "phase-v-artwork.json", "items").get(ident)
        if production is None:
            production = supplemental_registry(root, "phase-iv-artwork.json", "items").get(ident)
        result["image_prompt"] = production["prompt"] if production else drafts.get(ident) or sheet.get("image_generator_prompt")
    if "magic" in selected:
        techniques = supplemental_registry(root, "phase-iv-techniques.json", "techniques")
        techniques.update(supplemental_registry(root, "phase-v-techniques.json", "techniques"))
        reviewed = [row for row in techniques.values() if row["owner"] == ident]
        if reviewed:
            result["technique_definition_review"] = reviewed
    if mode == "design-review":
        result.update(design_review(root, ident))
        decisions = supplemental_registry(root, "phase-iv-decisions.json", "owners")
        if ident in decisions:
            result["adoption_decision"] = decisions[ident]
        review = supplemental_registry(root, "phase-v-decisions.json", "owners")
        if ident in review:
            result["resolved_decisions"] = review[ident]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("character", nargs="?")
    for field in ("faction", "species", "location"):
        parser.add_argument("--" + field)
    parser.add_argument("--mode", choices=MODES, default="compact")
    parser.add_argument("--section", action="append")
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--gm-local", action="store_true", help="read GM references locally with no secret backend")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    if args.gm_local and args.mode in {"naming", "culture", "agency"}:
        parser.error("naming, culture, and agency modes serve the reviewed public view")
    if args.gm_local and not args.character:
        parser.error("--gm-local requires an exact entity ID")
    if args.mode == "design-review" and not args.gm_local:
        parser.error("design-review requires --gm-local")
    if args.character:
        try:
            result = local_context(args.root, args.character, args.mode) if args.gm_local else get_context(args.root, args.character, args.mode, args.section)
        except ValueError as exc:
            parser.error(str(exc))
    elif args.mode == "agency":
        parser.error("agency mode requires an NPC")
    elif args.mode == "culture":
        if not args.location:
            parser.error("culture mode requires a character or --location")
        if __package__:
            from .culture_context import regional_context
        else:
            from culture_context import regional_context
        result = regional_context(args.root, args.location)
    elif args.mode == "naming":
        if __package__:
            from .name_registry import naming_context
        else:
            from name_registry import naming_context
        result = naming_context(args.root, faction=args.faction, location=args.location, species=args.species, limit=max(0, args.limit))
    else:
        rows = directory(args.root)["people"]
        for field in ("faction", "species", "location"):
            value = getattr(args, field)
            if value:
                key = {"faction": "factions", "species": "species", "location": "locations"}[field]
                rows = [r for r in rows if value.casefold() in str(r[key]).casefold()]
        result = [{k: r[k] for k in ("id", "name", "species", "profession", "kind", "source_refs")}
                  for r in rows[:max(0, args.limit)]]
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

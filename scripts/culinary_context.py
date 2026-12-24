"""The final culinary catalog, panel routes, and optional session handoff review."""
from dataclasses import dataclass

from jsonschema import Draft202012Validator

if __package__:
    from .culinary_catering import festival_reference
    from .culinary_magic import EFFECTS, LIFECYCLE
    from .culinary_migration import historical_records, historical_view
    from .culinary_system import DIRECTORY, _identified, _shape, _sources
    from .validate import read_json, require
else:
    from culinary_catering import festival_reference
    from culinary_magic import EFFECTS, LIFECYCLE
    from culinary_migration import historical_records, historical_view
    from culinary_system import DIRECTORY, _identified, _shape, _sources
    from validate import read_json, require

FILES = ("release", "regional-cuisine", "historical-references")
SECTIONS = ("recipe-catalog", "regional-cuisine", "business-categories", "businesses", "menus", "professions",
            "employment", "festival-planning", "magical-research", "magical-preparations", "historical-references",
            "culinary-profile", "known-recipes", "kitchens", "prepared-meals")
REVIEW_FIELDS = {
    "businesses": {"name", "category", "status", "location", "menu_ref"},
    "menus": {"dish", "recipe", "category", "availability", "quote_cp", "service", "dietary_review"},
    "employment": {"role", "status", "qualification"},
    "magical-preparations": {"recipe", "status", "certified_effects", "usable_servings"},
    "culinary-profile": {"rank", "techniques", "recipes", "practiced_recipes", "mastered_recipes",
                         "signature_dishes", "education", "accessible_books", "qualifications", "employment",
                         "favorite_dishes", "preferred_drinks", "dietary_requirements", "food_memories", "equipment"},
    "known-recipes": {"id", "name", "knowledge", "qualification"},
    "kitchens": {"name", "status", "capabilities", "capacity"},
    "prepared-meals": {"recipe", "quality", "servings", "condition", "usable_until"},
}
PANELS = {
    "culinary-profile": "Cooking profile", "known-recipes": "Recipe book", "available-books": "Culinary library",
    "accessible-ingredients": "Ingredient inventory", "equipment-catalog": "Cooking equipment",
    "kitchens": "Available kitchens", "prepared-meals": "Prepared meals", "preservation": "Food preservation",
    "magical-research": "Culinary research", "preferences": "Food preferences",
    "businesses": "Commercial kitchens", "festival-planning": "Festival catering",
}
ACTIONS = {
    "review-ingredients": "Review available ingredients", "browse-recipes": "Browse known recipes",
    "check-requirements": "Check preparation requirements", "change-servings": "Review preparation for a different serving count",
    "review-substitutions": "Review ingredient substitutions", "prepare-meal": "Propose preparing a meal",
    "study-cookbook": "Propose studying an accessible cookbook", "practice-technique": "Propose practicing a cooking technique",
    "preserve-ingredients": "Propose preserving ingredients", "serve-meal": "Propose serving an individual meal",
    "shared-dining": "Propose communal dining", "commercial-production": "Draft a commercial production plan",
    "experiment": "Draft an experimental recipe review",
}


def load_release(root, catalog):
    schema_file = root / DIRECTORY / "release.schema.json"
    if not schema_file.exists() and not any((root / DIRECTORY / f"{name}.json").exists() for name in FILES):
        return {}
    schema = read_json(schema_file)
    Draft202012Validator.check_schema(schema)
    data = {name: read_json(root / DIRECTORY / f"{name}.json") for name in FILES}
    for name, value in data.items():
        _shape(schema, name, value)
    release = data["release"]
    index = {item["id"]: item for item in read_json(root / "index.json")["entries"]}
    restricted = {row["path"] for row in index.values() if row["visibility"] == "gm-secret"}
    _sources(root, release["source_refs"], restricted)
    require(set(release["effects"]) == EFFECTS and tuple(release["research_stages"]) == LIFECYCLE,
            "magical coverage must match the independently gated lifecycle")
    release["roles"] = _identified(release["roles"], "culinary professions")
    require(len(release["roles"]) == 20, "culinary profession coverage differs from approved design")
    require(len({row["domain"] for row in release["numerical_candidates"]}) == len(release["numerical_candidates"]),
            "duplicate numerical candidate")
    regions = _identified(data["regional-cuisine"]["traditions"], "culinary tradition")
    cultures = {row["culture_id"] for row in read_json(root / "state/cultures/registry.json")["cultures"]}
    for row in regions.values():
        _sources(root, row["source_refs"], restricted)
        require(set(row["recipes"]) <= {id for id, recipe in catalog.recipes.items() if recipe["status"] == "proposed"}
                and set(row["cultures"]) <= cultures, "regional associations require reviewed prospective sources")
        require(not row["cultures"] or "state/cultures/registry.json" in row["source_refs"], "unsourced culture")
        for location in row["locations"]:
            require(location in index and index[location]["type"] == "locations"
                    and index[location]["path"] in row["source_refs"] and index[location]["path"] not in restricted,
                    "invalid culinary locality owner")
    historical = historical_records(root, data["historical-references"], index)
    return {**release, "regional": regions, "history": historical}


def recipe_card(recipe, *, status, plan=None, cost=None, certification=()):
    return {key: recipe[key] for key in ("id", "name", "meal_categories", "dining_class", "ingredient_rarity",
                "culinary_properties", "minimum_rank_ref", "techniques", "ingredients", "required_equipment",
                "preparation_minutes", "cooking_minutes", "servings")} | {
                "knowledge_status": status, "preparation_eligibility": plan["eligibility"] if plan is not None else "unresolved",
                "estimate_cp": cost, "certified_effects": tuple(certification)}


def release_context(root, catalog, persona, section, subject, *, gm=False, disclosures=(), verified_sources=()):
    data = load_release(root, catalog)
    if not data:
        return {"status": "unknown"}
    if section == "historical-references":
        return historical_view(data["history"], persona, subject=subject, gm=gm)
    if section == "festival-planning":
        return festival_reference(root, persona, gm=gm) if subject in (None, "grand-festival") else {"status": "unknown"}
    if section == "business-categories":
        return {"categories": [name for name in data["business_categories"] if subject in (None, name)]}
    if section == "professions":
        return {"roles": [row for ident, row in data["roles"].items() if subject in (None, ident)]}
    if section == "magical-research":
        return {"categories": data["magical_categories"], "phases": data["research_stages"],
                **({"design_effects": data["effects"]} if gm else {}), "status": "reference"}
    if section == "regional-cuisine":
        return {"records": [row for ident, row in data["regional"].items() if subject in (None, ident)]} if gm else {
            "status": "unknown"}
    if section == "recipe-catalog":
        if not gm:
            return {"status": "unknown"}
        return {"cards": [recipe_card(recipe, status="prospective" if recipe["status"] == "proposed" else "reference")
                          for ident, recipe in catalog.recipes.items() if ident == subject],
                "status": "reference" if subject in catalog.recipes else "exact-recipe-required"}
    view = []
    for row in disclosures:
        if (row.section == section and row.subject == subject and row.viewer == persona
                and row.reviewed.value is True and set(row.reviewed.refs) <= set(verified_sources)):
            view.append({key: item for key, item in row.data.items() if key in REVIEW_FIELDS[section]})
    return {"status": "scoped" if view else "unknown", "records": view}


def workspace_panel(root, section, *, persona, gm, subject=None, checkpoint_id=None):
    """A bounded GM-only panel. It has no gameplay mutation endpoint."""
    require(gm is True and section in PANELS.keys() | {"recipe-catalog"}, "unavailable culinary panel")
    if __package__:
        from .culinary_system import culinary_context
        from .living_world_context import _identifier, _scope
    else:
        from culinary_system import culinary_context
        from living_world_context import _identifier, _scope
    cp = read_json(root / "state/checkpoint.json")
    require(checkpoint_id is None or checkpoint_id == _identifier(cp), "stale culinary panel")
    actor = _scope(cp, scope="gm", persona=persona)
    return culinary_context(root, actor, section=section, subject=subject, gm=True)


@dataclass(frozen=True)
class ClosureClaim:
    event_id: str
    claim_id: str
    domain: str
    owner_path: str
    at: object


CLOSE_DOMAINS = {"inventory", "finance", "relationship", "character", "magic", "research", "business", "ecology",
                 "combat", "discovery", "guild", "faction"}


def closure_review(claims, *, at, verified_events=()):
    """Accept only evidence already resolved by END SESSION's exact instant."""
    require(len({(c.domain, c.claim_id) for c in claims}) == len(claims), "duplicate culinary owner claim")
    for claim in claims:
        require(claim.event_id in verified_events and claim.claim_id and claim.owner_path and claim.at <= at
                and claim.domain in CLOSE_DOMAINS, "culinary closure requires an already played owner claim")
    return tuple((claim.event_id, claim.domain, claim.claim_id, claim.owner_path) for claim in claims)

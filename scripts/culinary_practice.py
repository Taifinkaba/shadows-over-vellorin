"""Validate applied culinary reference data and route scoped reviews."""
from dataclasses import dataclass, replace

from jsonschema import Draft202012Validator

if __package__:
    from .campaign_calendar import validate_range
    from .culinary_education import competence_evidence
    from .culinary_equipment import review_stations
    from .culinary_preferences import preference_context
    from .culinary_system import DIRECTORY, Evidence, _identified, _shape, _sources, plan_preparation
    from .session_bridge import reviewed_batch
    from .validate import read_json, require
else:
    from campaign_calendar import validate_range
    from culinary_education import competence_evidence
    from culinary_equipment import review_stations
    from culinary_preferences import preference_context
    from culinary_system import DIRECTORY, Evidence, _identified, _shape, _sources, plan_preparation
    from session_bridge import reviewed_batch
    from validate import read_json, require

FILES = ("education", "books", "ingredients", "equipment", "preservation", "practice-references")
DESIGNS = {"books", "ingredient-catalog", "equipment-catalog", "practice-references"}
FIELDS = {
    "rank": {"rank", "title", "status"},
    "competence": {"technique", "stage", "status"},
    "familiarity": {"recipe", "known", "instructions_accessible", "theoretical", "practiced", "mastered", "signature"},
    "available-books": {"book", "status", "study_ready", "mode"},
    "accessible-ingredients": {"id", "material_ref", "quantity", "unit", "condition", "preparation_state"},
    "stations": {"id", "capabilities", "serving_capacity", "status"},
    "preservation-reviews": {"status", "method", "method_supported", "projected_review_at"},
    "meal-experiences": {"occasion", "quality", "descriptors", "factors", "at"},
}
SECTIONS = (*sorted(DESIGNS), "education", "preservation", "preferences", *FIELDS)


def load_practice(root, catalog):
    schema_path = root / DIRECTORY / "practice.schema.json"
    if not schema_path.exists() and not any((root / DIRECTORY / f"{name}.json").exists() for name in FILES):
        return {}
    schema = read_json(schema_path)
    Draft202012Validator.check_schema(schema)
    datasets = {name: read_json(root / DIRECTORY / f"{name}.json") for name in FILES}
    for name, data in datasets.items():
        _shape(schema, name, data)

    original = _identified(read_json(root / "index.json")["entries"], "culinary index")
    restricted = {row["path"] for row in original.values() if row["visibility"] == "gm-secret"}
    def owner(ident, sources, kinds=None):
        definition = original.get(ident)
        require(definition and definition["path"] in sources and definition["path"] not in restricted
                and (kinds is None or definition["type"] in kinds), "invalid culinary owner reference")

    education = datasets["education"]
    ranks = _identified(education["ranks"], "culinary rank")
    require(list(ranks) == catalog.classifications["culinary_rank_refs"], "culinary rank sequence differs from foundation")
    _sources(root, education["source_refs"], restricted)
    _sources(root, datasets["preservation"]["source_refs"], restricted)
    for candidate in _identified(education["threshold_candidates"], "study threshold").values():
        _sources(root, candidate["source_refs"], restricted)

    books = _identified(datasets["books"]["books"], "culinary books")
    require(sorted(b["volume"] for b in books.values() if b["volume"] is not None) == list(range(1, 6))
            and len(books) == 20, "culinary library requires five volumes and fifteen specialties")
    for book in books.values():
        _sources(root, book["source_refs"], restricted)
        require(set(book["techniques"]) <= catalog.ids("techniques") and set(book["recipes"]) <= catalog.recipes.keys()
                and set(book["recommended_ranks"]) <= ranks.keys(), "invalid curriculum reference")
        if book["volume"] is not None:
            n = book["volume"]
            require(book["recommended_ranks"] == list(ranks)[2*n - 2:2*n] and book["series"],
                    "foundational book covers the wrong ranks")
        require(book["availability"] is book["ownership_refs"] is book["access_refs"] is None,
                "title catalog contains physical books or access grants")
        require(book["rarity"] is None or book["rarity"] in catalog.ids("ingredient_rarities"), "invalid book rarity")
        _sources(root, book["historical_evidence"] or (), restricted)

    ingredient_data = datasets["ingredients"]
    ingredients = _identified(ingredient_data["ingredients"], "culinary ingredients")
    for ingredient in ingredients.values():
        refs = ingredient["source_refs"]
        _sources(root, refs, restricted)
        require(ingredient["category"] in ingredient_data["categories"]
                and ingredient["rarity"] in (None, *catalog.ids("ingredient_rarities")), "invalid ingredient category or rarity")
        require(set(ingredient["substitutions"] or ()) <= ingredients.keys() - {ingredient["id"]},
                "invalid ingredient substitution")
        require(set(ingredient["preservation"] or ()) <= set(datasets["preservation"]["methods"]),
                "unknown preservation method")
        material = ingredient["source_material_ref"]
        require(material is None or ingredient["status"] == "owner-reference", "design ingredient claims an original owner")
        if material is not None:
            owner(material, refs, {"items", "creatures", "mechanics"})
        for location in ingredient["region_refs"] or ():
            owner(location, refs, {"locations"})
        for field in ("edibility_refs", "seasonal_refs", "condition_refs", "price_refs", "research_refs"):
            _sources(root, ingredient[field] or (), restricted)
        if ingredient["certification"] is not None:
            _sources(root, (ingredient["certification"],), restricted)

    equipment_data = datasets["equipment"]
    equipment = _identified(equipment_data["equipment"], "culinary equipment")
    for item in equipment.values():
        _sources(root, item["source_refs"], restricted)
        require(item["category"] in catalog.ids("equipment_categories")
                and set(item["capabilities"]) <= catalog.ids("equipment_capabilities")
                and set(item["techniques"] or ()) <= catalog.ids("techniques"), "unknown equipment classifications")
        if item["category"] == "runic-kitchen":
            require(item["status"] == "research-only" and item["mana_pool_ref"] is item["certification"] is None,
                    "runic designs cannot be activated by a catalog")
        require(item["owner_refs"] is item["access_refs"] is None, "equipment definitions cannot grant ownership")
        _sources(root, item["price_refs"] or (), restricted)

    refs = _identified(datasets["practice-references"]["references"], "culinary practice references")
    for row in refs.values():
        _sources(root, row["source_refs"], restricted)
        for ident in row["owner_ids"]:
            owner(ident, row["source_refs"])
    return {**datasets, "books": books, "ingredient-catalog": ingredients, "equipment-catalog": equipment,
            "practice-references": refs}


@dataclass(frozen=True)
class Disclosure:
    viewer: str
    subject: str
    section: str
    reviewed: Evidence
    data: dict


def practice_context(data, persona, section, subject, *, gm=False, disclosures=(), profiles=(), verified_sources=()):
    if section in DESIGNS:
        if not gm:
            return {"status": "unknown"}
        return {"status": "reference", "records": [row for ident, row in data[section].items() if subject in (None, ident)]}
    if section == "education":
        education = data["education"]
        return {"ranks": [r for r in education["ranks"] if subject in (None, r["id"])],
                "technique_stages": education["technique_stages"], "methods": education["methods"],
                **({"threshold_candidates": education["threshold_candidates"]} if gm else {})}
    if section == "preservation":
        return {"methods": [method for method in data["preservation"]["methods"] if subject in (None, method)]}
    if section == "preferences":
        matched = [profile for profile in profiles if subject == profile.character]
        require(len(matched) <= 1, "ambiguous culinary profile")
        if matched:
            view = preference_context(matched[0], persona, verified_sources=verified_sources, gm=gm)
            if gm or view["status"] == "scoped":
                return view
        return {"status": "unknown"}
    rows = []
    for entry in disclosures:
        if (entry.section == section and entry.subject == subject and (gm or entry.viewer == persona)
                and entry.reviewed.value is True and set(entry.reviewed.refs) <= set(verified_sources)):
            rows.append({key: value for key, value in entry.data.items() if key in FIELDS[section]})
    return {"status": "scoped" if rows else "unknown", "records": rows}


def prepare_scene(catalog, data, recipe_id, prep, *, start, end, kitchen, reservations, existing=(),
                  rank_review=None, techniques=(), infusion=None):
    """Adapt reviewed station intervals and sliced persona-specific skill evidence to the existing planner."""
    validate_range(start, end)
    require(all(row.start <= start < end <= row.end for row in reservations),
            "each offered station must cover the assessed preparation interval")
    require(prep.available_minutes in (None, start.minutes_until(end)), "preparation interval differs from the owner")
    reviewed = review_stations(catalog, data["equipment"], kitchen, reservations, existing=existing)
    require(not (prep.equipment and reservations), "supply existing stations or reviewed reservations, not both")
    competence = competence_evidence(catalog, data["education"], rank_review=rank_review, techniques=techniques)
    verified = replace(prep, equipment=reviewed["stations"] if reservations else prep.equipment,
                       competence={**prep.competence, **competence}, available_minutes=start.minutes_until(end))
    return {**plan_preparation(catalog, recipe_id, verified, infusion=infusion), "station_review": reviewed["restrictions"]}


def review_owner_changes(root, prior_ledger, candidate_ledger, before, expected, *, event_id, claim_id):
    """Require the culinary action's existing event and claim in an isolated owner review."""
    require(event_id and claim_id and any(row[0] == event_id and row[2] == claim_id for row in expected),
            "culinary owner changes need the played event and stable claim")
    return reviewed_batch(root, prior_ledger, candidate_ledger, before, expected)

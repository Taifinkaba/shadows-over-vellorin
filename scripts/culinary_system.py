"""Read-only recipe catalog, preparation assessment, and sourced cooking receipts."""
from collections import deque
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

from jsonschema import Draft202012Validator

if __package__:
    from .validate import read_json, repository_file, require
else:
    from validate import read_json, repository_file, require

DIRECTORY = Path("state/culinary")
RULES = "docs/culinary-system.md"
FILES = ("schema", "classifications", "recipes", "references")
DIMENSIONS = (
    "dining_classes", "ingredient_rarities", "dish_qualities", "culinary_properties",
    "meal_categories", "equipment_categories", "equipment_capabilities", "recipe_knowledge",
    "ordinary_meal_effects", "preparation_modes",
)
REQUIREMENTS = ("ingredients", "optional_ingredients", "fuel", "water")
MODES_WITH_CHECKS = {
    "uncertain-preparation", "unfamiliar-technique", "environmental-difficulty", "controlled-experimentation",
}


def _identified(rows, label):
    result = {row["id"]: row for row in rows}
    require(len(result) == len(rows), f"{label}: duplicate ID")
    return result


def _shape(schema, name, data):
    validator = Draft202012Validator({"$defs": schema["$defs"], "$ref": f"#/$defs/{name}"})
    error = next(validator.iter_errors(data), None)
    require(error is None, f"culinary {name} {error.json_path}: {error.message}" if error else "")


def _sources(root, refs, restricted_paths):
    for path in refs:
        require(path not in restricted_paths, f"culinary reference is restricted: {path}")
        repository_file(root, path, "culinary source")


def validate_recipe(recipe, catalog, *, allow_synthetic=False):
    """Check local structure and independent vocabularies. The loader checks owner evidence."""
    _shape(catalog.schema, "recipe", recipe)
    status = recipe["status"]
    require(status != "synthetic" or allow_synthetic, "synthetic recipes are fixture-only")
    provenance = {"established": "historical", "proposed": "prospective", "synthetic": "synthetic"}
    require(recipe["provenance"] == provenance[status], "recipe status and provenance disagree")
    require(status == "established" or recipe["visibility"] == "gm-reference",
            "inactive recipes require design visibility")
    require((recipe["visibility"] == "discovered") == (recipe["discovery_ref"] is not None),
            "discovery visibility requires a stable discovery reference")
    for key, dimension in (
        ("dining_class", "dining_classes"), ("ingredient_rarity", "ingredient_rarities"),
        ("meal_categories", "meal_categories"), ("culinary_properties", "culinary_properties"),
        ("quality_outcomes", "dish_qualities"), ("ordinary_meal_effect_refs", "ordinary_meal_effects"),
        ("required_equipment", "equipment_capabilities"), ("optional_equipment", "equipment_capabilities"),
        ("techniques", "techniques"),
    ):
        value = recipe[key]
        values = (value,) if isinstance(value, str) else value or ()
        require(set(values) <= catalog.ids(dimension), f"{recipe['id']}: invalid {key}")
    require(recipe["minimum_rank_ref"] in (None, "none", *catalog.classifications["culinary_rank_refs"]),
            "unknown culinary rank reference")
    require(not set(recipe["required_equipment"] or ()) & set(recipe["optional_equipment"] or ()),
            "equipment capability cannot be both required and optional")
    capacity = recipe["capacity"]
    if capacity is not None:
        partial_min = capacity["min_partial_servings"]
        require(partial_min is None or capacity["allow_partial"] is True, "incompatible partial-batch rules")
        require(partial_min is None or recipe["servings"] is None or partial_min < recipe["servings"],
                "partial batch minimum must be below base servings")
    if recipe["batch_size"] is not None:
        _quantity(recipe["batch_size"]["quantity"])
    ingredients = [row for key in REQUIREMENTS for row in recipe[key] or ()]
    _identified(ingredients, "recipe requirements")
    for row in ingredients:
        if row["quantity"] is not None:
            _quantity(row["quantity"])
        _identified([{"id": sub["material_ref"]} for sub in row["substitutions"]], "substitutions")
        for sub in row["substitutions"]:
            require(sub["material_ref"] != row["material_ref"]
                    and sub["culinary_function"] == row["culinary_function"],
                    f"{row['id']}: incompatible substitution or culinary function")


@dataclass(frozen=True)
class CulinaryCatalog:
    schema: dict
    classifications: dict
    recipes: dict
    references: dict

    def ids(self, dimension):
        return {row["id"] for row in self.classifications[dimension]}


def load_catalog(root):
    """Load committed public-safe evidence. Private receipts stay with their original owners."""
    schema, classifications, recipes, references = (read_json(root / DIRECTORY / f"{name}.json") for name in FILES)
    Draft202012Validator.check_schema(schema)
    for name, data in (("classification", classifications), ("recipe", recipes), ("reference", references)):
        _shape(schema, f"{name}_registry", data)
    for dimension in (*DIMENSIONS, "techniques"):
        _identified(classifications[dimension], dimension)
    for technique in classifications["techniques"]:
        groups = set(technique["disciplines"])
        require(groups <= set(classifications["disciplines"]), "unknown culinary discipline")
        require((groups == {"magical-cuisine"}) == (technique["status"] == "research-only")
                and ("magical-cuisine" not in groups or groups == {"magical-cuisine"}),
                "magical technique must remain research-only")
    regional_path = root / DIRECTORY / "regional-recipes.json"
    regional = read_json(regional_path) if regional_path.is_file() else {"recipes": []}
    if regional_path.is_file():
        _shape(schema, "recipe_registry", regional)
        require(all(row["status"] == "proposed" for row in regional["recipes"]),
                "editorial regional catalog cannot activate recipes")
    catalog = CulinaryCatalog(schema, classifications,
                              _identified([*recipes["recipes"], *regional["recipes"]], "recipes"),
                              _identified(references["references"], "historical references"))
    index = _identified(read_json(root / "index.json")["entries"], "index")
    restricted = {row["path"] for row in index.values() if row["visibility"] == "gm-secret"}

    def owners(ids, refs, kind=None):
        for ident in ids:
            row = index.get(ident)
            require(row is not None and row["path"] not in restricted and (kind is None or row["type"] in kind)
                    and row["path"] in refs, f"culinary owner reference is unknown, restricted or unsourced: {ident}")

    culture_ids = set()
    if any(recipe["culture_refs"] for recipe in catalog.recipes.values()):
        cultures = read_json(root / "state/cultures/registry.json")
        culture_ids = {row["culture_id"] for row in cultures["cultures"]}
    for recipe in catalog.recipes.values():
        validate_recipe(recipe, catalog)
        refs = recipe["source_refs"]
        _sources(root, refs, restricted)
        require(set(recipe["culture_refs"] or ()) <= culture_ids, "unknown cultural origin")
        require(not recipe["culture_refs"] or "state/cultures/registry.json" in refs, "unsourced cultural origin")
        owners(recipe["region_refs"] or (), refs, {"locations"})
        _sources(root, (*(recipe["preservation_refs"] or ()), *(recipe["magical_certification_refs"] or ())), restricted)
        if recipe["difficulty_ref"] is not None:
            _sources(root, (recipe["difficulty_ref"],), restricted)
        for key in REQUIREMENTS:
            for row in recipe[key] or ():
                if row["material_ref"] is not None:
                    owners((row["material_ref"],), refs, {"items", "creatures", "mechanics"})
                for sub in row["substitutions"]:
                    _sources(root, sub["source_refs"], restricted)
                    owners((sub["material_ref"],), sub["source_refs"], {"items", "creatures", "mechanics"})
    for record in catalog.references.values():
        _sources(root, record["source_refs"], restricted)
        owners(record["owner_ids"], record["source_refs"])
    return catalog


def _quantity(value, *, allow_zero=False):
    require(type(value) in {int, str, Fraction}, "use an exact integer, decimal string or fraction")
    try:
        quantity = Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("invalid exact culinary quantity") from exc
    require(quantity >= 0 if allow_zero else quantity > 0, "invalid culinary quantity")
    return quantity


def _unit(unit):
    return None if unit is None else (unit["kind"], unit["id"])


@dataclass(frozen=True)
class Evidence:
    """A tri-state finding. Refs are owner receipts reviewed by the trusted caller."""
    value: bool | None = None
    refs: tuple[str, ...] = ()

    def __post_init__(self):
        require(self.value is None or (type(self.value) is bool and bool(self.refs)), "verified evidence needs sources")


UNKNOWN = Evidence()


@dataclass(frozen=True)
class IngredientLot:
    id: str
    material_ref: str
    quantity: int | str | Fraction | None
    unit: tuple[str, str] | None
    access: Evidence = UNKNOWN
    preparation_state: str | None = None
    condition: str | None = None
    properties: frozenset[str] = frozenset()
    dietary_clearances: frozenset[str] = frozenset()
    substitution_clearances: frozenset[str] = frozenset()
    measurements_ref: str | None = None
    compatibility_reviewed: Evidence = UNKNOWN


@dataclass(frozen=True)
class Station:
    id: str
    capabilities: frozenset[str] | None
    access: Evidence = UNKNOWN
    serving_capacity: int | None = None
    capability_ref: str | None = None
    category: str | None = None
    resources: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Preparation:
    actor: str
    persona: str
    location: str | None
    servings: int
    available_minutes: int | None = None
    location_access: Evidence = UNKNOWN
    authorized: Evidence = UNKNOWN
    ingredients: tuple[IngredientLot, ...] = ()
    equipment: tuple[Station, ...] = ()
    inventory_reviewed: Evidence = UNKNOWN
    equipment_reviewed: Evidence = UNKNOWN
    competence: dict[str, Evidence] = field(default_factory=dict)
    environment: Evidence = UNKNOWN
    prerequisites: dict[str, Evidence] = field(default_factory=dict)
    parallel_stations: Evidence = UNKNOWN
    dietary_restrictions: frozenset[str] = frozenset()
    dietary_review: Evidence = UNKNOWN
    interval_ref: str | None = None
    visible_recipe_ids: frozenset[str] = frozenset()


def _batch_plan(recipe, servings, blocked, unknown):
    base = recipe["servings"]
    if base is None:
        unknown.append("base servings")
        return None
    if servings == base or servings < base and (recipe["capacity"] or {}).get("allow_scaling") is False:
        return {"full": 1, "partial_servings": 0, "batch_count": 1, "scale": Fraction(1)}
    capacity = recipe["capacity"] or {}
    if capacity.get("allow_scaling") is not True:
        (blocked if capacity.get("allow_scaling") is False else unknown).append("batch scaling")
        return None
    full, partial = divmod(servings, base)
    if partial:
        if capacity.get("allow_partial") is False:
            # Whole batches may produce surplus; this is an estimate before adjudication.
            full += 1
            partial = 0
        elif capacity.get("allow_partial") is None or capacity.get("min_partial_servings") is None:
            unknown.append("partial-batch limits")
            return None
        elif partial < capacity["min_partial_servings"]:
            full += 1
            partial = 0
    count = full + bool(partial)
    limit = capacity.get("max_batches")
    if limit is None:
        unknown.append("recipe batch capacity")
    elif isinstance(limit, int) and count > limit:
        blocked.append("recipe batch capacity")
    return {"full": full, "partial_servings": partial, "batch_count": count, "scale": Fraction(full * base + partial, base)}


def _compatible(row, lot, dietary):
    if lot.material_ref == row["material_ref"]:
        restrictions = dietary | set(row["dietary_tags"])
        return restrictions <= lot.dietary_clearances
    for sub in row["substitutions"]:
        if sub["material_ref"] != lot.material_ref:
            continue
        restrictions = set(row["substitution_restrictions"]) | set(sub["restrictions"])
        diet = dietary | set(row["dietary_tags"]) | set(sub["dietary_tags"])
        # The clearance is recipe-slot specific. No substitution carries over magic.
        return (row["id"] in lot.substitution_clearances
                and restrictions <= lot.substitution_clearances
                and diet <= lot.dietary_clearances
                and set(sub["required_properties"]) <= lot.properties)
    return False


def _lot_match(row, lot, dietary):
    """True for verified usable stock, false for incompatibility, None for an open check."""
    material_ids = {row["material_ref"], *(sub["material_ref"] for sub in row["substitutions"])}
    if (lot.material_ref not in material_ids or lot.access.value is False
            or lot.condition in {"spoiled", "contaminated"}):
        return False
    if lot.unit is not None and lot.unit != _unit(row["unit"]):
        return False
    for key in ("preparation_state", "condition"):
        actual = getattr(lot, key)
        if row[key] != "any" and actual is not None and actual != row[key]:
            return False
    if lot.access.value is None or lot.unit is None or lot.quantity is None or not lot.measurements_ref:
        return None
    if any(row[key] != "any" and getattr(lot, key) is None for key in ("preparation_state", "condition")):
        return None
    if not _compatible(row, lot, dietary):
        return False if lot.compatibility_reviewed.value is True else None
    return True


def _allocate(demands, lots, matches):
    """Exact bipartite allocation. A residual path can move a flexible slot to another lot."""
    start, end = ("inventory", ""), ("required", "")
    edges = {}

    def edge(left, right, capacity):
        edges.setdefault(left, {})[right] = capacity
        edges.setdefault(right, {})[left] = Fraction(0)

    for lot_id, quantity in lots.items():
        edge(start, ("lot", lot_id), quantity)
    for req_id, quantity in demands.items():
        target = ("requirement", req_id)
        edge(target, end, quantity)
        for lot_id in matches[req_id]:
            edge(("lot", lot_id), target, quantity)

    while start in edges and end in edges:
        parent = {start: None}
        queue = deque([start])
        while queue and end not in parent:
            node = queue.popleft()
            for neighbor, capacity in edges[node].items():
                if capacity > 0 and neighbor not in parent:
                    parent[neighbor] = node
                    queue.append(neighbor)
        if end not in parent:
            break
        route = []
        node = end
        while parent[node] is not None:
            route.append((parent[node], node))
            node = parent[node]
        amount = min(edges[left][right] for left, right in route)
        for left, right in route:
            edges[left][right] -= amount
            edges[right][left] += amount

    coverage = {req: quantity - edges[("requirement", req)][end] for req, quantity in demands.items()}
    allocation = tuple({"requirement": req, "lot": lot, "quantity": str(edges[("requirement", req)][("lot", lot)])}
                       for req in demands for lot in matches[req] if edges[("requirement", req)][("lot", lot)] > 0)
    return coverage, allocation


def _ingredients(recipe, prep, batch, blocked, unknown):
    requirements, verified, possible, demands = [], {}, {}, {}
    unverified = []
    lots = _identified([{"id": lot.id, "lot": lot} for lot in prep.ingredients], "ingredient lots")
    stock = {ident: _quantity(record["lot"].quantity, allow_zero=True) for ident, record in lots.items()
             if record["lot"].quantity is not None}
    for key in REQUIREMENTS:
        essential = key != "optional_ingredients"
        if recipe[key] is None and essential:
            unknown.append(key)
        for row in recipe[key] or ():
            ident = row["id"]
            known = row["quantity"] is not None and batch is not None
            quantity = _quantity(row["quantity"]) * batch["scale"] if known else None
            requirements.append({"id": ident, "kind": key, "essential": essential, "quantity": quantity,
                                 "unit": _unit(row["unit"]), "material_ref": row["material_ref"]})
            if not essential:
                continue
            if quantity is None or any(row[field] is None for field in
                                       ("material_ref", "unit", "preparation_state", "condition")):
                unverified.append(ident)
                continue
            fits = {lot_id: _lot_match(row, item["lot"], prep.dietary_restrictions) for lot_id, item in lots.items()}
            demands[ident] = quantity
            verified[ident] = [lot_id for lot_id, fit in fits.items() if fit is True]
            possible[ident] = [lot_id for lot_id, fit in fits.items() if fit is not False]

    coverage, allocation = _allocate(demands, stock, verified)
    # A provisional pool estimates only whether unknown lots could cover remaining demand.
    # Count each lot once even when it could serve several requirements.
    total = sum(demands.values())
    provisional = {ident: stock[ident] if ident in stock and record["lot"].measurements_ref else total
                   for ident, record in lots.items()}
    potential, _ = _allocate(demands, provisional, possible)
    missing = []
    for ident, need in demands.items():
        if coverage[ident] == need:
            continue
        if prep.inventory_reviewed.value is True and potential[ident] < need:
            missing.append(ident)
        else:
            unverified.append(ident)
    if missing:
        blocked.append("ingredients")
    if unverified:
        unknown.append("ingredient quantities, condition or access")
    for row in requirements:
        if row["quantity"] is not None:
            row["quantity"] = str(row["quantity"])
    return tuple(requirements), tuple(missing), tuple(unverified), allocation


def _stations(recipe, prep, batch, blocked, unknown, catalog):
    required = recipe["required_equipment"]
    capacity_review = {"verified_waves": None, "parallel_review_needed": False, "verified_station_capacities": {}}
    if required is None:
        unknown.append("equipment requirements")
        return capacity_review, (), (), ()
    _identified([{"id": station.id} for station in prep.equipment], "equipment stations")
    verified, possible, known = [], [], set()
    for station in prep.equipment:
        require(station.category is None or station.category in catalog.ids("equipment_categories"),
                "unknown equipment category")
        require(station.capabilities is None or station.capabilities <= catalog.ids("equipment_capabilities"),
                "unknown station capability")
        capacity = station.serving_capacity
        require(capacity is None or type(capacity) is int and capacity > 0, "invalid station serving capacity")
        if station.access.value is False:
            continue
        if station.access.value is True and station.capability_ref:
            known.update(station.capabilities or ())
        if station.capabilities is not None and not set(required) <= station.capabilities:
            continue
        if station.access.value is True and station.capability_ref and station.capabilities is not None and capacity:
            verified.append(station)
        else:
            possible.append(station)
    missing = set(required) - known
    complete = prep.equipment_reviewed.value is True
    possible_capabilities = set().union(*(s.capabilities or set(required) for s in possible))
    unverified = missing if not complete else missing & possible_capabilities
    missing -= unverified
    capacity_review["verified_station_capacities"] = {s.id: s.serving_capacity for s in verified}
    if batch is None:
        return capacity_review, tuple(sorted(missing)), tuple(sorted(unverified)), tuple(possible)
    largest = recipe["servings"] if batch["full"] else batch["partial_servings"]
    capable = [station for station in verified if station.serving_capacity >= largest]
    uncertain_capacity = any(station.serving_capacity is None or station.serving_capacity >= largest for station in possible)
    if not capable:
        if complete and not uncertain_capacity:
            blocked.append("equipment or station capacity")
        else:
            unknown.append("equipment access or station capacity")
        return capacity_review, tuple(sorted(missing)), tuple(sorted(unverified)), tuple(possible)
    capacity_review["verified_waves"] = batch["batch_count"]
    if batch["batch_count"] == 1 or prep.parallel_stations.value is False:
        return capacity_review, (), (), ()
    # Parallel review covers these named stations, workers, and the single clock.
    candidates = capable if batch["partial_servings"] == 0 else [
        station for station in verified if station.serving_capacity >= batch["partial_servings"]]
    could_parallelize = len(candidates) + len(possible) > 1 or not complete
    if prep.parallel_stations.value is None or any(not station.resources for station in candidates):
        capacity_review["parallel_review_needed"] = could_parallelize
        return capacity_review, (), (), tuple(possible)
    resources = set()
    for station in candidates:
        require(not resources & station.resources, "parallel stations share equipment or staff")
        resources.update(station.resources)
    full_waves, remainder = divmod(batch["full"], len(capable))
    waves = full_waves + bool(remainder)
    if batch["partial_servings"] and (len(candidates) == len(capable) and not remainder or not waves):
        waves += 1
    capacity_review["verified_waves"] = waves
    capacity_review["parallel_review_needed"] = waves == batch["batch_count"] and (bool(possible) or not complete)
    return capacity_review, (), (), tuple(possible)


def plan_preparation(catalog, recipe_id, prep, *, fixture_recipe=None, infusion=None):
    """Assess a single exact persona and scene using reviewed inputs, without applying a change."""
    require(prep.actor and prep.persona, "preparation needs actor and active persona")
    require(type(prep.servings) is int and prep.servings > 0, "invalid requested servings")
    require(prep.available_minutes is None or type(prep.available_minutes) is int and prep.available_minutes >= 0,
            "invalid available preparation interval")
    recipe = catalog.recipes.get(recipe_id)
    fixture = fixture_recipe is not None
    if fixture:
        validate_recipe(fixture_recipe, catalog, allow_synthetic=True)
        require(fixture_recipe["status"] == "synthetic" and fixture_recipe["id"] == recipe_id
                and recipe is None, "fixture must use an isolated synthetic recipe")
        recipe = fixture_recipe
    require(recipe is not None, "unknown recipe reference")
    blocked, unknown = [], []

    def require_fact(label, evidence):
        if evidence.value is not True:
            (blocked if evidence.value is False else unknown).append(label)

    if recipe["status"] == "proposed":
        blocked.append("prospective recipe")
    if not fixture and recipe["visibility"] != "public" and recipe_id not in prep.visible_recipe_ids:
        unknown.append("persona recipe access")
    if prep.location is None:
        unknown.append("location")
    require_fact("location and workspace access", prep.location_access)
    require_fact("actor, role and owner authorization", prep.authorized)
    require_fact("environmental suitability", prep.environment)
    if prep.dietary_restrictions:
        require_fact("dietary compatibility", prep.dietary_review)
    techniques = recipe["techniques"]
    rank, specialized = recipe["minimum_rank_ref"], recipe["specialized_prerequisites"]
    for label, value in (("techniques", techniques), ("minimum rank", rank), ("specialized prerequisites", specialized)):
        if value is None:
            unknown.append(label)
    skills = tuple(dict.fromkeys([*(techniques or ()), *(specialized or ()),
                                  *((rank,) if rank not in ("none", None) else ())]))
    for skill in skills:
        require_fact(f"competence: {skill}", prep.competence.get(skill, UNKNOWN))
    research = {technique["id"] for technique in catalog.classifications["techniques"]
                if technique["status"] == "research-only"}
    requires_magic = bool(research.intersection(techniques or ())
                          or set(recipe["culinary_properties"]) & {"enchanted", "alchemical", "medicinal"})
    certified = False
    if requires_magic:
        if __package__:
            from .culinary_magic import permits_preparation
        else:
            from culinary_magic import permits_preparation
        certified = permits_preparation(infusion, recipe, prep.actor, prep.persona)
        if not certified:
            blocked.append("special effects and magical preparation are outside this release" if fixture
                           else "special effects and magical preparation require scoped certification")
    declared = set()
    for key in ("environmental_restrictions", "other_prerequisites"):
        if recipe[key] is None:
            unknown.append(key.replace("_", " "))
        for ident in recipe[key] or ():
            declared.add(ident)
            require_fact(f"{key.replace('_', ' ')}: {ident}", prep.prerequisites.get(ident, UNKNOWN))
    for label, evidence in prep.prerequisites.items():
        if label not in declared:
            require_fact(label, evidence)
    batch = _batch_plan(recipe, prep.servings, blocked, unknown)
    requirements, missing, unverified, allocation = _ingredients(recipe, prep, batch, blocked, unknown)
    if certified:
        exact = sum(_quantity(row["quantity"]) for row in allocation if row["lot"] == infusion.ingredient_lot)
        if batch is None or (batch["batch_count"], prep.servings, exact) != (
                infusion.batches, infusion.servings, _quantity(infusion.quantity)) or batch["partial_servings"]:
            blocked.append("infusion requires the certified whole batches and exact allocated ingredient")
    capacity, equipment_missing, equipment_unknown, possible = _stations(recipe, prep, batch, blocked, unknown, catalog)
    if equipment_missing:
        blocked.append("required equipment")
    if equipment_unknown:
        unknown.append("required equipment access")
    waves = capacity["verified_waves"]
    timing = {}
    for step in ("preparation", "cooking", "resting"):
        minutes = recipe[f"{step}_minutes"]
        if minutes is None:
            unknown.append(f"{step} duration")
        timing[f"{step}_minutes"] = None if minutes is None or waves is None else minutes * waves
    elapsed = sum(timing.values()) if all(value is not None for value in timing.values()) else None
    if prep.available_minutes is None or not prep.interval_ref:
        unknown.append("available interval")
    elif elapsed is not None and elapsed > prep.available_minutes:
        if capacity["parallel_review_needed"]:
            unknown.append("parallel station capacity and authorization")
        else:
            blocked.append("insufficient time for the verified station schedule")
    facts = (prep.location_access, prep.authorized, prep.inventory_reviewed, prep.equipment_reviewed,
             prep.environment, prep.parallel_stations, prep.dietary_review,
             *prep.competence.values(), *prep.prerequisites.values(),
             *(evidence for lot in prep.ingredients for evidence in (lot.access, lot.compatibility_reviewed)),
             *(station.access for station in prep.equipment))
    source_refs = tuple(dict.fromkeys([
        *recipe["source_refs"], *(ref for f in facts for ref in f.refs),
        *(lot.measurements_ref for lot in prep.ingredients if lot.measurements_ref),
        *(s.capability_ref for s in prep.equipment if s.capability_ref),
        *((prep.interval_ref,) if prep.interval_ref else ()),
        *(ref for key in REQUIREMENTS for row in recipe[key] or ()
          for sub in row["substitutions"] for ref in sub["source_refs"]),
    ]))
    return {
        "eligibility": "ineligible" if blocked else "unresolved" if unknown else "eligible",
        "actor": prep.actor, "persona": prep.persona, "recipe": recipe_id, "location": prep.location,
        "fixture": fixture, "intended_servings": prep.servings, "base_servings": recipe["servings"],
        "proposed_batch_count": batch["batch_count"] if batch else None,
        "full_batches": batch["full"] if batch else None,
        "partial_batch_servings": batch["partial_servings"] if batch else None,
        "planned_batch_yield": str(batch["scale"] * recipe["servings"]) if batch else None,
        "actual_servings": None, "wasted_or_unusable_servings": None,
        "ingredient_requirements": requirements, "missing_ingredients": missing,
        "unverified_ingredients": unverified, "proposed_allocation": allocation,
        "required_equipment": recipe["required_equipment"], "missing_equipment": equipment_missing,
        "unverified_equipment": equipment_unknown, "unverified_stations": tuple(station.id for station in possible),
        "skill_prerequisites": skills, "environmental_suitability": prep.environment.value,
        "environmental_restrictions": recipe["environmental_restrictions"],
        "other_prerequisites": recipe["other_prerequisites"],
        "capacity_limitations": {"recipe": recipe["capacity"], **capacity},
        **timing, "total_minutes": elapsed, "blocked": tuple(dict.fromkeys(blocked)),
        "uncertainties": tuple(dict.fromkeys(unknown)), "source_refs": source_refs,
    }


@dataclass(frozen=True)
class CookingRule:
    ruling_ref: str
    threshold: int | None = None
    tie_succeeds: bool | None = None
    modifiers: dict[str, int] = field(default_factory=dict)
    modifier_refs: dict[str, str] = field(default_factory=dict)
    quality_by_result: dict[str, str] = field(default_factory=dict)


def resolve_cooking(catalog, plan, *, check_id, technique, mode, rule, context, previous_ids=(), rng=None,
                    fixture_recipe=None, infusion=None):
    """Stage a check receipt for the shared-event workflow. Resources and actual yield need review."""
    if __package__:
        from .combat_resolution import authorize
        from .living_world_play import resolve_check
    else:
        from combat_resolution import authorize
        from living_world_play import resolve_check

    require(check_id and check_id not in previous_ids, "check already resolved or missing its stable ID")
    require(mode in catalog.ids("preparation_modes"), "unknown preparation mode")
    recipe = catalog.recipes.get(plan["recipe"])
    if fixture_recipe is not None:
        validate_recipe(fixture_recipe, catalog, allow_synthetic=True)
        require(recipe is None and plan["fixture"] and fixture_recipe["status"] == "synthetic"
                and fixture_recipe["id"] == plan["recipe"], "invalid synthetic cooking fixture")
        recipe = fixture_recipe
    require(recipe is not None and recipe["status"] in {"established", "synthetic"}, "recipe is inactive")
    require(technique in (recipe["techniques"] or ()), "technique is outside the recipe")
    requires_magic = (set(recipe["techniques"] or ()) & {row["id"] for row in catalog.classifications["techniques"]
                                                        if row["status"] == "research-only"}
                      or bool(set(recipe["culinary_properties"]) & {"enchanted", "alchemical", "medicinal"}))
    if requires_magic:
        if __package__:
            from .culinary_magic import permits_preparation
        else:
            from culinary_magic import permits_preparation
        require(permits_preparation(infusion, recipe, plan["actor"], plan["persona"])
                and technique == infusion.certificate.technique
                and context.get("operation_id") == infusion.production_event
                and (plan["proposed_batch_count"], plan["intended_servings"]) == (infusion.batches, infusion.servings)
                and infusion.operation_ref in context["verified_rules"],
                "magical technique is research-only without verified preparation and certification")
    receipt = {"id": check_id, "actor": plan["actor"], "persona": plan["persona"],
               "recipe": recipe["id"], "technique": technique, "rule_ref": rule.ruling_ref,
               "preparation_mode": mode, "actual_servings": None, "wasted_or_unusable_servings": None,
               "quality": None, "check": None, "fixture": plan["fixture"],
               "operation_id": context.get("operation_id"), "claim_id": context.get("claim_id")}
    verified = context["verified_rules"]
    require(rule.ruling_ref in verified, "cooking needs a verified governing rule")
    require(context.get("active_persona") == plan["persona"], "cooking check persona mismatch")
    require(set(rule.quality_by_result) <= {"routine", "succeeded", "failed"}
            and set(rule.quality_by_result.values()) <= set(recipe["quality_outcomes"] or ()),
            "quality adjudication is outside the recipe's sourced outcomes")
    if rule.quality_by_result:
        require(context.get("quality_ruling_ref") in verified, "quality classification needs its own reviewed ruling")
        receipt["quality_ruling_ref"] = context["quality_ruling_ref"]
    if mode == "insufficient-prerequisites":
        require(plan["eligibility"] != "eligible", "preparation has no identified eligibility gap")
        return {**receipt, "outcome": plan["eligibility"]}
    if mode == "interrupted-preparation":
        require(context.get("authorized_play") and plan["actor"] in context["authorized_actors"],
                "interruption requires authorized gameplay")
        require(context.get("interruption_ref") in verified, "interruption needs independent evidence")
        return {**receipt, "outcome": "interrupted", "interruption_ref": context["interruption_ref"]}

    require(plan["eligibility"] == "eligible", "cooking requires verified prerequisites")
    if mode == "routine-proven-work":
        authorize(context, plan["actor"], recipe["id"], (rule.ruling_ref,))
        require(context.get("routine_proof_ref") in verified, "routine work needs demonstrated competence")
        require(not rule.modifiers and rule.threshold is None, "routine work needs no check")
        return {**receipt, "outcome": "routine", "quality": rule.quality_by_result.get("routine"),
                "routine_proof_ref": context["routine_proof_ref"]}

    require(mode in MODES_WITH_CHECKS, "unsupported check mode")
    require(recipe["difficulty_ref"] in (None, rule.ruling_ref), "rule differs from the recipe's sourced difficulty")
    require(rule.threshold is not None and set(rule.modifiers) == set(rule.modifier_refs)
            and set(rule.modifier_refs.values()) <= set(verified), "difficulty and modifiers need verified sources")
    roll = resolve_check(check_id=check_id, previous_ids=previous_ids, modifiers=rule.modifiers, context=context,
                         actor=plan["actor"], target=recipe["id"], rule_ref=rule.ruling_ref,
                         tie_succeeds=rule.tie_succeeds, threshold=rule.threshold, rng=rng)
    outcome = "succeeded" if roll["succeeded"] else "failed"
    return {**receipt, "outcome": outcome, "quality": rule.quality_by_result.get(outcome),
            "check": {**roll, "modifier_refs": dict(rule.modifier_refs)}}


@dataclass(frozen=True)
class RecipeDiscovery:
    persona: str
    recipe_id: str
    discovery_ref: str
    knowledge: str
    evidence_ref: str


def culinary_context(root, persona, *, section="rules", subject=None, gm=False, discoveries=(), preparation=None,
                     disclosures=(), profiles=(), verified_sources=()):
    """Return one bounded section. Local GM grants and exact-persona disclosures are caller-reviewed."""
    if __package__:
        from .culinary_practice import SECTIONS, load_practice, practice_context
    else:
        from culinary_practice import SECTIONS, load_practice, practice_context
    if __package__:
        from .culinary_context import SECTIONS as RELEASE_SECTIONS, release_context
    else:
        from culinary_context import SECTIONS as RELEASE_SECTIONS, release_context
    catalog = load_catalog(root)
    if section in RELEASE_SECTIONS:
        return release_context(root, catalog, persona, section, subject, gm=gm, disclosures=disclosures,
                               verified_sources=verified_sources)
    if section in SECTIONS:
        data = load_practice(root, catalog)
        return practice_context(data, persona, section, subject, gm=gm, disclosures=disclosures,
                                profiles=profiles, verified_sources=verified_sources) if data else {"status": "unknown"}
    if section == "rules":
        return {"source_refs": (RULES,), "status": "reference",
                "sections": ("classifications", "techniques", "recipes", "ingredients", "equipment", "eligibility", *SECTIONS, *RELEASE_SECTIONS)}
    if section == "classifications":
        if subject is None:
            return {key: catalog.classifications[key] for key in (*DIMENSIONS, "culinary_rank_refs")}
        require(subject in (*DIMENSIONS, "culinary_rank_refs"), "unknown culinary classification dimension")
        return {"dimension": subject, "records": catalog.classifications[subject]}
    if section == "techniques":
        return {"techniques": [row for row in catalog.classifications["techniques"]
                               if subject is None or row["id"] == subject or subject in row["disciplines"]]}
    if section == "references" and gm:
        return {"references": [row for ident, row in catalog.references.items() if subject in (None, ident)]}
    if section == "equipment" and subject not in catalog.recipes:
        equipment = {key: [row for row in catalog.classifications[key] if subject in (None, row["id"])]
                     for key in ("equipment_categories", "equipment_capabilities")}
        return equipment if any(equipment.values()) else {"status": "unknown"}
    require(section in {"recipes", "ingredients", "equipment", "eligibility"} or section == "references",
            "unknown culinary context section")
    if section == "references":
        return {"status": "unknown"}
    if subject is None:
        return {"status": "recipe-id-required"}

    recipe = catalog.recipes.get(subject)
    known = []
    if recipe is not None and persona:
        known = [record.knowledge for record in discoveries if record.persona == persona
                 and record.recipe_id == subject and record.discovery_ref == recipe["discovery_ref"]
                 and record.evidence_ref and record.knowledge in catalog.ids("recipe_knowledge")
                 and record.knowledge != "unknown-recipe"]
    visibility = recipe["visibility"] if recipe else None
    public = visibility == "public"
    disclosed = visibility == "discovered" and bool(known)
    if not (recipe is not None and recipe["status"] != "synthetic" and (gm or public or disclosed)):
        return {"status": "unknown"}
    if disclosed and not gm and "accessible-recipe-instructions" not in known:
        return {"status": "player-discovered", "id": subject, "name": recipe["name"], "knowledge": tuple(known)}
    status = ("prospective" if recipe["status"] == "proposed" else "public-knowledge" if public
              else "player-discovered" if disclosed else "gm-reference")
    if section == "eligibility":
        if preparation is None:
            return {"status": status, "eligibility": "unresolved"}
        require(preparation.persona == persona, "culinary planning persona mismatch")
        plan = plan_preparation(catalog, subject, preparation)
        if gm:
            return {"status": status, "plan": plan}
        return {"status": status, "eligibility": plan["eligibility"]}
    if not gm:
        recipe = _player_recipe(recipe)
    if section == "ingredients":
        return {"status": status, **{key: recipe[key] for key in REQUIREMENTS}}
    if section == "equipment":
        return {"status": status, **{key: recipe[key] for key in ("required_equipment", "optional_equipment")}}
    return {"status": status, "recipe": recipe, "knowledge": tuple(dict.fromkeys(known))}


def _player_recipe(recipe):
    private = {"source_refs", "visibility", "discovery_ref", "difficulty_ref",
               "magical_certification_refs", "preservation_refs"}
    result = {key: value for key, value in recipe.items() if key not in private}
    for key in REQUIREMENTS:
        if recipe[key] is not None:
            result[key] = [{**row, "substitutions": [
                {field: value for field, value in sub.items() if field != "source_refs"}
                for sub in row["substitutions"]]} for row in recipe[key]]
    return result

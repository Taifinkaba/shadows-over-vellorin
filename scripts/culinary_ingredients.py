"""Project identified ingredients from original inventory and ecology evidence."""
if __package__:
    from .culinary_system import Evidence, IngredientLot, _quantity
    from .ecology import stage_outcome
    from .inventory import Change, stage
    from .validate import require
else:
    from culinary_system import Evidence, IngredientLot, _quantity
    from ecology import stage_outcome
    from inventory import Change, stage
    from validate import require

UNUSABLE = {"damaged", "contaminated", "spoiled"}


def ingredient_lot(definition, item, *, unit, access, measurement_ref, edibility=Evidence(), processing_state=None,
                   properties=(), dietary_clearances=(), substitution_clearances=(), compatibility=Evidence()):
    require(item.definition_id in {definition["id"], definition["source_material_ref"]} and unit[1] == item.unit,
            "wrong culinary material or source unit")
    require(item.owner is not None or access.value is not True, "title or lawful permission needs an original owner")
    if item.condition in UNUSABLE or edibility.value is False:
        access = Evidence(False, (*access.refs, *edibility.refs, measurement_ref or item.item_id))
    elif edibility.value is not True or item.condition in (None, "unknown"):
        access = Evidence()
    return IngredientLot(item.item_id, definition["source_material_ref"] or definition["id"],
                         item.quantity if item.quantity_precision == "exact" else None,
                         unit, access, processing_state, item.condition, frozenset(properties),
                         frozenset(dietary_clearances), frozenset(substitution_clearances),
                         measurement_ref, compatibility)


def review_sourcing(registry, method, *, authorized, legal, specimen, usable, tools, competence, processing, storage,
                    owner_permission, yield_evidence, quantity=None, unit=None, sapien=False, true_dragon=False):
    require(method in registry["sourcing"], "unknown source route")
    if quantity is not None:
        require(unit and _quantity(quantity) > 0, "yield needs an exact owner measurement")
    facts = (legal, specimen, usable, tools, competence, processing, storage, owner_permission, yield_evidence)
    require(authorized in (None, True, False), "invalid sourcing authorization")
    denied = authorized is False or any(f.value is False for f in facts) or sapien or true_dragon
    ready = authorized is True and all(f.value is True for f in facts) and quantity is not None
    return {"status": "ineligible" if denied else "reviewable" if ready else "unresolved", "method": method,
            "quantity": quantity if ready and not denied else None, "unit": unit if ready and not denied else None,
            "source_refs": tuple(dict.fromkeys(ref for f in facts for ref in f.refs))}


def stage_harvest(review, receipt, *, target, supported_yield, elapsed, previous=(), verified_evidence=()):
    require(review["status"] == "reviewable" and review["method"] != "merchant-purchase"
            and target is not None and not target.get("true_dragon")
            and receipt.kind == "harvest" and receipt.unit == review["unit"]
            and receipt.quantity == _quantity(review["quantity"]),
            "harvest requires a matching reviewed noncommercial yield")
    return stage_outcome(receipt, authorized_play=True, resolved=True, previous=previous,
                         verified_evidence=verified_evidence, harvest_access="lawful",
                         remains_condition="usable", supported_yield=supported_yield, tools_ready=True,
                         elapsed=elapsed, target=target)


def stage_gathered_lot(review, definition, inventory, output, *, inventory_id, event_id, sequence, at,
                       evidence, context, ecology_receipt=None):
    """Route an actual harvest into the original inventory owner after separate title review."""
    require(review["status"] == "reviewable" and review["method"] != "merchant-purchase"
            and output.definition_id == (definition["source_material_ref"] or definition["id"])
            and output.quantity_precision == "exact" and _quantity(output.quantity) == _quantity(review["quantity"])
            and output.unit == review["unit"] and output.owner and output.condition not in {None, "unknown", *UNUSABLE}
            and set(review["source_refs"]) <= set(context["verified_evidence"])
            and output.item_id in context.get("verified_harvest_title", ()),
            "gathered lot differs from the reviewed yield or requires title evidence")
    if review["method"] in {"hunting", "fishing", "livestock-production", "lawful-monster-harvest"}:
        require(ecology_receipt is not None and ecology_receipt.kind == "harvest"
                and (ecology_receipt.event_id, ecology_receipt.material, ecology_receipt.unit, ecology_receipt.quantity)
                == (event_id, output.definition_id, output.unit, output.quantity),
                "animal material needs the matching original ecology claim")
    return stage(inventory, inventory_id=inventory_id, event_id=event_id, sequence=sequence, at=at.stamp(),
                 changes=(Change("acquire", output.item_id, output),), evidence=evidence, context=context)

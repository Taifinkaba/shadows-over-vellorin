"""Review actual batches, storage and individual meal experiences without owner writes."""
from dataclasses import dataclass

if __package__:
    from .campaign_calendar import CampaignMoment
    from .culinary_preservation import Storage, _decrement, _exact
    from .culinary_system import Evidence, _quantity
    from .inventory import Change, Receipt, stage
    from .relationship_events import apply_relationship_event
    from .validate import require
else:
    from campaign_calendar import CampaignMoment
    from culinary_preservation import Storage, _decrement, _exact
    from culinary_system import Evidence, _quantity
    from inventory import Change, Receipt, stage
    from relationship_events import apply_relationship_event
    from validate import require

DESCRIPTORS = set("""satisfied comforted warmed delighted refreshed nostalgic appreciative impressed disappointed
unsatisfied bored-with-repetitive-provisions concerned-about-food-quality""".split())
OCCASIONS = set("""family-meal romantic-dinner campfire-meal friendly-gathering hospitality gifted-dish
celebratory-banquet cultural-exchange reconciliation-meal professional-dining""".split())
FACTORS = set("""ingredient-quality freshness preferences hunger existing-condition temperature environment
company service presentation cultural-relevance past-experiences individual-choice""".split())


@dataclass(frozen=True)
class Batch:
    item_id: str
    recipe: str
    cook: str
    produced_at: CampaignMoment
    quality: str
    input_provenance: tuple[str, ...]
    produced_servings: int
    production_event: str
    storage: Storage = Storage()
    usable_minutes: int | None = None
    usable_period_ref: str | None = None


def stage_cooked_batch(catalog, plan, cooking, inventory, batch, output, consumed, *, started_at, outcome, inventory_id,
                       sequence, evidence, context, additional_inputs=None):
    """Bind played yield to the verified plan and stage a single owner transaction."""
    require(plan["eligibility"] == "eligible" and not plan["fixture"] and not cooking["fixture"]
            and plan["recipe"] == cooking["recipe"] == batch.recipe
            and plan["actor"] == cooking["actor"] == batch.cook and plan["persona"] == cooking["persona"]
            and cooking["outcome"] in {"routine", "succeeded", "failed"}
            and cooking["id"] in context.get("verified_checks", ()), "cooked batch must match a resolved sourced check")
    require(isinstance(started_at, CampaignMoment) and type(plan["total_minutes"]) is int
            and started_at.minutes_until(batch.produced_at) >= plan["total_minutes"],
            "cooked batch needs actual elapsed preparation time")
    recipe = catalog.recipes.get(batch.recipe)
    require(recipe and recipe["status"] == "established" and not cooking["fixture"]
            and batch.quality in (recipe["quality_outcomes"] or ())
            and batch.quality == cooking["quality"] and outcome.value is True
            and set(outcome.refs) <= set(context["verified_evidence"]), "played batch yield or achieved quality is unverified")
    require(type(batch.produced_servings) is int and batch.produced_servings > 0
            and batch.produced_servings <= _quantity(plan["planned_batch_yield"])
            and batch.production_event == cooking.get("operation_id")
            and (batch.item_id, batch.produced_servings) == (output.item_id, _exact(output))
            and output.definition_id == batch.recipe and output.unit == "serving" and output.owner,
            "output does not match the verified meal batch")
    require(batch.usable_minutes is None or type(batch.usable_minutes) is int and batch.usable_minutes > 0
            and batch.usable_period_ref in context["verified_evidence"], "meal usable period needs evidence")
    items = {item.item_id: item for item in inventory.items}
    required = {}
    for allocation in plan["proposed_allocation"]:
        lot = allocation["lot"]
        required[lot] = required.get(lot, 0) + _quantity(allocation["quantity"])
    consumed = {lot: _quantity(amount) for lot, amount in consumed.items()}
    additional_inputs = additional_inputs or {}
    require(all(lot in required and amount <= required[lot] or lot in additional_inputs
                and additional_inputs[lot].value is True
                and set(additional_inputs[lot].refs) <= set(context["verified_evidence"])
                for lot, amount in consumed.items())
            and (bool(consumed) or not required)
            and tuple(sorted(consumed)) == tuple(sorted(batch.input_provenance))
            and set(consumed) <= items.keys() and batch.item_id not in items,
            "cooked servings require reconciled ingredient lots and quantities")
    changes = [_decrement(items[lot], amount, "process-input") for lot, amount in consumed.items()]
    changes.append(Change("produce", output.item_id, output))
    return stage(inventory, inventory_id=inventory_id, event_id=batch.production_event, sequence=sequence,
                 at=batch.produced_at.stamp(), changes=changes, evidence=evidence, context=context)


def batch_view(inventory, batch):
    require(any(r.event_id == batch.production_event and any(c.kind == "produce" and c.item_id == batch.item_id
                and c.result.unit == "serving" and c.result.definition_id == batch.recipe
                and c.result.quantity == batch.produced_servings for c in r.changes) for r in inventory.receipts),
            "prepared meal needs its production receipt")
    item = next((i for i in inventory.items if i.item_id == batch.item_id), None)
    remaining = _exact(item) if item is not None else 0
    require(remaining <= batch.produced_servings, "remaining servings exceed production")
    return {"recipe": batch.recipe, "cook": batch.cook, "quality": batch.quality,
            "produced_at": batch.produced_at.stamp(), "produced_servings": batch.produced_servings,
            "remaining_servings": remaining, "condition": item.condition if item else None,
            "storage_method": batch.storage.method, "usable_minutes": batch.usable_minutes,
            "input_provenance": batch.input_provenance}


@dataclass(frozen=True)
class Consumption:
    event_id: str
    batch_id: str
    diner: str
    persona: str
    servings: int
    at: CampaignMoment
    choice: Evidence


@dataclass(frozen=True)
class MealConsumptionReceipt:
    action: Consumption
    inventory_receipt: Receipt


def stage_consumption(inventory, batch, consumption, *, diet, storage_review, inventory_id, sequence, evidence,
                      context, freshness=Evidence()):
    view = batch_view(inventory, batch)
    require(consumption.batch_id == batch.item_id and consumption.at >= batch.produced_at
            and consumption.diner in context.get("authorized_diners", ())
            and consumption.persona == context.get("active_persona")
            and consumption.choice.value is True and set(consumption.choice.refs) <= set(evidence)
            and type(consumption.servings) is int and 0 < consumption.servings <= view["remaining_servings"],
            "meal needs consent, exact servings and original custody")
    storage_clear = storage_review["status"] == "within-reviewed-period"
    inspected = freshness.value is True and set(freshness.refs) <= set(evidence)
    require(diet["status"] == "compatible" and (storage_clear or inspected)
            and storage_review["status"] != "unusable"
            and view["condition"] not in {None, "unknown", "spoiled", "contaminated"},
            "meal needs reviewed dietary and storage clearance")
    item = next(i for i in inventory.items if i.item_id == batch.item_id)
    receipt = stage(inventory, inventory_id=inventory_id, event_id=consumption.event_id, sequence=sequence,
                    at=consumption.at.stamp(), changes=(_decrement(item, consumption.servings, "consume"),),
                    evidence=evidence, context=context)
    return MealConsumptionReceipt(consumption, receipt)


def meal_experience(catalog, batch, consumed, inventory, *, occasion, descriptors, factors, ordinary_effects=(),
                    verified_sources=(), previous_ids=()):
    consumption = consumed.action
    exists = False
    for r in inventory.receipts:
        if (r != consumed.inventory_receipt or r.event_id != consumption.event_id or r.timestamp != (
                consumption.at.year, consumption.at.annual_day, consumption.at.stamp()["time"])
                or not consumption.choice.refs or not set(consumption.choice.refs) <= set(r.evidence)):
            continue
        before = next((i for i in r.before if i.item_id == batch.item_id), None)
        after = next((i for i in r.after if i.item_id == batch.item_id), None)
        exists = (before is not None and _exact(before) - (_exact(after) if after else 0) == consumption.servings
                  and any(c.kind == "consume" and c.item_id == batch.item_id for c in r.changes))
    require(exists and consumption.event_id not in previous_ids and consumption.batch_id == batch.item_id
            and occasion in OCCASIONS, "meal experience needs a distinct consumed portion and documented occasion")
    require(set(descriptors) <= DESCRIPTORS and set(factors) <= FACTORS, "unknown meal observation")
    require(all(e.value is True and set(e.refs) <= set(verified_sources) for e in (*descriptors.values(), *factors.values())),
            "descriptive response requires individual evidence")
    ordinary_effects = ordinary_effects or {}
    require(set(ordinary_effects) <= catalog.ids("ordinary_meal_effects")
            and all(e.value is True and set(e.refs) <= set(verified_sources) for e in ordinary_effects.values()),
            "ordinary nourishment and recovery need separate evidence")
    return {"id": consumption.event_id, "diner": consumption.diner, "persona": consumption.persona,
            "batch": batch.item_id, "at": consumption.at.stamp(), "occasion": occasion,
            "quality": batch.quality, "descriptors": tuple(descriptors), "factors": tuple(factors),
            "ordinary_review_refs": {key: e.refs for key, e in (ordinary_effects or {}).items()}}


def review_meal_relationship(record, event, experience, *, effect_claim_id, previous_claims=(), reviewed=Evidence(),
                             verified_sources=(), public=False):
    stable_claim = f"meal-{experience['id']}-{event.get('direction_ref')}"
    require(effect_claim_id == stable_claim and effect_claim_id not in previous_claims and reviewed.value is True
            and set(reviewed.refs) <= set(verified_sources)
            and any(direction["perception_id"] == event.get("direction_ref")
                    and direction["source_id"] == experience["diner"] for direction in record["directions"])
            and event.get("occurred_at") == experience["at"]
            and event["source_refs"] and set(event["source_refs"]) <= set(verified_sources)
            and event["event_type"] == "shared-activity" and not event.get("consequential"),
            "meal relationship effect needs a distinct sourced ordinary interaction")
    require(not any(event.get(key) for key in ("sentiments_added", "sentiments_resolved", "assessment_changes",
                                               "detail_changes")),
            "ordinary meal review cannot create broader relationship effects")
    require(all(type(change["base_delta"]) is int and 0 <= change["base_delta"] <= 2
                and change["attribute"] in {"friendship", "trust", "respect", "familiarity"}
                for change in event.get("attribute_changes", ())), "ordinary meal effect must remain within its scope")
    # The owner rechecks directions, evidence, repetition modifiers, and replay against its original record.
    return {"claim_id": effect_claim_id, "meal_event": experience["id"],
            "preview": apply_relationship_event(record, event, public=public)}

"""Route culinary research and independently certified effects to the original magic owners."""
from dataclasses import dataclass, replace

if __package__:
    from .culinary_commerce import _evidence
    from .culinary_system import Evidence, _quantity
    from .magic_combat import spend_preview
    from .magic_engineering import stage_engineering
    from .validate import require
else:
    from culinary_commerce import _evidence
    from culinary_system import Evidence, _quantity
    from magic_combat import spend_preview
    from magic_engineering import stage_engineering
    from validate import require

RESOURCE_EFFECTS = {"hp-restoration", "mp-restoration"}
EFFECTS = RESOURCE_EFFECTS | {"stamina-support", "elemental-resistance", "temperature-tolerance", "recovery-support",
                             "sensory-enhancement", "environmental-adaptation", "condition-treatment"}
LIFECYCLE = ("ingredient-identification", "culinary-theory", "property-analysis", "experimental-preparation",
             "stability-assessment", "controlled-trials", "documented-results", "safety-review",
             "practical-certification", "approved-production", "monitoring")


def review_research(stage, *, evidence, authorized, prior=(), verified=(), conditions=None, materials=(),
                    tools=(), resources=None, observations=(), failures=()):
    phases = tuple(prior)
    require(len(phases) <= len(LIFECYCLE) and phases == LIFECYCLE[:len(phases)]
            and stage in LIFECYCLE and (stage == LIFECYCLE[len(phases)] if len(phases) < len(LIFECYCLE)
                                         else stage == "monitoring"), "research stage is out of order")
    complete = authorized is True and _evidence(evidence, verified) and bool(conditions)
    if LIFECYCLE.index(stage) >= LIFECYCLE.index("experimental-preparation"):
        complete = complete and bool(materials and tools and resources)
    return {"status": "reviewable" if complete else "unresolved", "phase": stage,
            "observations": tuple(observations) if complete else (), "failures": tuple(failures) if complete else (),
            "effect_certified": None}


def stage_research(review, *, supporting_actors=(), **engineering):
    require(review["status"] == "reviewable" and len(set(supporting_actors)) == len(supporting_actors)
            and set(supporting_actors) <= set(engineering["context"].get("available_collaborators", ())),
            "culinary research requires actual approved collaborators and equipment")
    return stage_engineering(**engineering)


@dataclass(frozen=True)
class Certificate:
    id: str
    governing_rule: str
    recipe: str
    technique: str
    ingredient: str
    ingredient_unit: str
    ingredient_per_batch: object
    equipment: str
    effect: str
    strength: int
    duration_minutes: int
    mana_cost: int
    max_servings: int
    pool_kind: str
    activation: str
    recipient_scope: frozenset[str]
    contraindications: frozenset[str]
    stacking_key: str
    effective_from: object
    effective_until: object
    equipment_certification: str
    ingredient_certification: str


@dataclass(frozen=True)
class Mana:
    owner: str
    id: str
    kind: str
    current: int
    maximum: int


@dataclass(frozen=True)
class InfusionReview:
    certificate: Certificate
    actor: str
    persona: str
    ingredient_lot: str
    quantity: str
    batches: int
    servings: int
    at: object
    before: Mana
    after: Mana
    production_event: str
    operation_ref: str


def review_infusion(cert, *, actor, persona, practitioner, equipment, maintenance, ingredient, lot_id,
                    material, unit, quantity, edibility, mana, access, batches, servings, at, equipment_id,
                    production_event, operation_ref, verified=(), previous_ids=(), authorized=False):
    verified = set(verified)
    require(actor and persona and production_event and production_event not in previous_ids and operation_ref in verified
            and authorized is True and at is not None and cert.id in verified and cert.governing_rule in verified
            and cert.equipment_certification in verified and cert.ingredient_certification in verified
            and cert.effective_from <= at and (cert.effective_until is None or at < cert.effective_until)
            and cert.effect in EFFECTS and cert.activation and cert.recipient_scope and cert.stacking_key,
            "magical cooking requires an independently approved applicable certificate")
    require(all(_evidence(fact, verified) for fact in (practitioner, equipment, maintenance, ingredient, edibility, access))
            and (material, unit, equipment_id, mana.kind) == (cert.ingredient, cert.ingredient_unit, cert.equipment,
                                                              cert.pool_kind) and mana.owner and mana.id and lot_id,
            "unverified edible ingredient, professional scope, equipment or mana access")
    require(all(type(n) is int and n >= 0 for n in (cert.strength, cert.duration_minutes, cert.mana_cost,
                                                   mana.current, mana.maximum))
            and all(type(n) is int and n > 0 for n in (batches, servings, cert.max_servings))
            and cert.strength > 0 and (cert.effect in RESOURCE_EFFECTS or cert.duration_minutes > 0)
            and mana.current <= mana.maximum and servings <= cert.max_servings * batches
            and _quantity(quantity) == _quantity(cert.ingredient_per_batch) * batches,
            "magical batch, finite cost or quantity is outside applicable scope")
    remainder = spend_preview(mana.current, cert.mana_cost * batches)
    return InfusionReview(cert, actor, persona, lot_id, str(_quantity(quantity)), batches, servings, at, mana,
                          replace(mana, current=remainder), production_event, operation_ref)


def permits_preparation(review, recipe, actor, persona):
    return (isinstance(review, InfusionReview) and recipe["status"] == "established"
            and (review.certificate.recipe, review.actor, review.persona) == (recipe["id"], actor, persona)
            and review.certificate.id in (recipe["magical_certification_refs"] or ())
            and review.certificate.governing_rule and review.certificate.technique in (recipe["techniques"] or ()))


def confirm_infused_output(review, batch, inventory, *, mana_receipts, at=None):
    """Bind the staged infusion to actual owner evidence and the consumed source lot."""
    record = next((r for r in inventory.receipts if r.event_id == review.production_event), None)
    require(record and batch.production_event == review.production_event and batch.recipe == review.certificate.recipe
            and batch.cook == review.actor and batch.produced_servings == review.servings
            and batch.produced_at == review.at and (at is None or at >= batch.produced_at)
            and (review.production_event, review.before, review.after) in mana_receipts,
            "magical serving requires an actual produced batch and finite mana receipt")
    used = next((i for i in record.before if i.item_id == review.ingredient_lot), None)
    left = next((i for i in record.after if i.item_id == review.ingredient_lot), None)
    require(used and used.definition_id == review.certificate.ingredient
            and used.unit == review.certificate.ingredient_unit and used.quantity_precision == "exact"
            and any(c.kind == "process-input" and c.item_id == review.ingredient_lot for c in record.changes)
            and _quantity(used.quantity) - (_quantity(left.quantity, allow_zero=True) if left else 0) == _quantity(review.quantity),
            "encoded effect requires the exact certified input lot")
    require(any(c.kind == "produce" and c.item_id == batch.item_id and c.result.definition_id == batch.recipe
                and c.result.quantity == batch.produced_servings and c.result.unit == "serving" for c in record.changes),
            "encoded effect lacks original serving output")
    return review


def resolve_effect(review, batch, consumed, inventory, *, recipient_type, traits, activation, authorized, at,
                   effect_claim, applied_claims=(), active_effects=(), mana_receipts=(), verified=(),
                   recipient_clearance=Evidence(), original_resource=None):
    """Return an owner proposal. Existing combat, magic or condition owners apply it at reconciliation."""
    confirm_infused_output(review, batch, inventory, mana_receipts=mana_receipts, at=at)
    cert = review.certificate
    action, receipt = consumed.action, consumed.inventory_receipt
    require(authorized is True and cert.id in verified and cert.governing_rule in verified
            and _evidence(recipient_clearance, verified) and action.batch_id == batch.item_id
            and receipt in inventory.receipts and receipt.event_id == action.event_id
            and receipt.timestamp == (action.at.year, action.at.annual_day, action.at.stamp()["time"])
            and action.at >= batch.produced_at and action.at <= at
            and recipient_type in cert.recipient_scope and not set(traits) & cert.contraindications
            and activation == cert.activation and type(action.servings) is int and action.servings > 0
            and (cert.effective_until is None or at < cert.effective_until)
            and (batch.usable_minutes is None or at < batch.produced_at.add(minutes=batch.usable_minutes)),
            "certified effect is outside authorized recipient, activation or time scope")
    before = next((i for i in receipt.before if i.item_id == batch.item_id), None)
    after = next((i for i in receipt.after if i.item_id == batch.item_id), None)
    require(before and any(change.item_id == batch.item_id and change.kind == "consume" for change in receipt.changes)
            and _quantity(before.quantity) - (_quantity(after.quantity, allow_zero=True) if after else 0) == action.servings,
            "effect must match the exact consumed portion")
    stable = f"culinary-effect-{action.event_id}-{cert.id}"
    require(effect_claim == stable and stable not in applied_claims and not any(
        owner == action.diner and scope == cert.stacking_key and (expiry is None or at < expiry)
        for owner, scope, expiry in active_effects), "duplicate or incompatible culinary effect")
    proposal = {"claim_id": stable, "recipient": action.diner, "effect": cert.effect, "rule_ref": cert.governing_rule,
                "strength": cert.strength * action.servings, "stacking_key": cert.stacking_key,
                "expires": at.add(minutes=cert.duration_minutes).stamp() if cert.duration_minutes else None}
    if cert.effect in RESOURCE_EFFECTS:
        require(original_resource is not None, "restoration needs the original current reading")
        owner, pool, current, maximum = original_resource
        require(owner == action.diner and pool == cert.effect.split("-", 1)[0]
                and all(type(n) is int and n >= 0 for n in (current, maximum))
                and current <= maximum, "restoration belongs to a different or unverified resource")
        proposal.update(owner_domain="combat" if pool == "hp" else "magic",
                        resource=pool, before=current, proposed_after=min(maximum, current + proposal["strength"]))
    else:
        proposal["owner_domain"] = "character"
    return proposal


def monster_material(*, eligible, target, legal, edibility, research, verified=()):
    if target.get("true_dragon") or target.get("sapience") != "non-sapient" or target.get("spirit") is True:
        return {"status": "prohibited"}
    ready = eligible is True and all(_evidence(fact, verified) for fact in (legal, edibility, research))
    return {"status": "reviewable" if ready else "unresolved", "certified_effect": None}


def medicinal_review(*, documented, exposure, illness, treatment=None, verified=()):
    """Refer observed fictional findings to the existing condition or magic authority."""
    require(documented in {"nourishment", "medicinal-research", "alchemical-research",
                           "contamination", "suspected-illness", "certified-restoration"}, "invalid culinary condition classification")
    return {"classification": documented, "exposure_verified": _evidence(exposure, verified),
            "illness_verified": _evidence(illness, verified),
            "treatment_ref": treatment if treatment in verified else None, "mechanical_change": None}

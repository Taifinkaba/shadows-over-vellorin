"""Review storage and stage conservation-checked transformations in inventory."""
from dataclasses import dataclass, replace

if __package__:
    from .campaign_calendar import CampaignMoment, validate_range
    from .culinary_system import Evidence, _quantity
    from .inventory import Change, stage
    from .seasonal_commerce import preservation_review
    from .validate import require
else:
    from campaign_calendar import CampaignMoment, validate_range
    from culinary_system import Evidence, _quantity
    from inventory import Change, stage
    from seasonal_commerce import preservation_review
    from validate import require


@dataclass(frozen=True)
class Storage:
    method: str | None = None
    condition: str | None = None
    source_ref: str | None = None
    temperature: str | None = None
    moisture: str | None = None
    container_condition: str | None = None
    processing_state: str | None = None
    magic_certification: Evidence = Evidence()


@dataclass(frozen=True)
class StorageRule:
    minutes: int
    temperature: str
    moisture: str
    container_condition: str
    processing_state: str
    freshness: str
    method: str | None
    source_ref: str


def review_storage(registry, definition, item, storage, *, stored_at=None, as_of=None, rule=None,
                   authorized=False, verified_sources=()):
    require(storage.method is None or storage.method in registry["methods"], "unknown preservation method")
    if stored_at is not None and as_of is not None:
        validate_range(stored_at, as_of)
    elapsed = stored_at.minutes_until(as_of) if stored_at is not None and as_of is not None else None
    certified = storage.magic_certification.value is True and set(storage.magic_certification.refs) <= set(verified_sources)
    if rule is not None:
        require(type(rule.minutes) is int and rule.minutes > 0 and rule.source_ref, "invalid storage duration")
    base = preservation_review({**definition, "spoilage": None if rule is None else rule.source_ref},
                               {"condition": storage.condition, "source_ref": storage.source_ref
                                if storage.source_ref in verified_sources else None, "method": storage.method,
                                "capability_ref": storage.magic_certification.refs[0] if certified else None},
                               elapsed_minutes=elapsed, authorized_play=authorized)
    if item.condition in {"spoiled", "contaminated"}:
        return {**base, "status": "unusable", "projected_review_at": None, "loss_recorded": False}
    eligible = (rule is not None and rule.source_ref in verified_sources
                and base["spoilage_review"] == "owner-review"
                and (rule.temperature, rule.moisture, rule.container_condition, rule.processing_state, rule.freshness,
                     rule.method) == (storage.temperature, storage.moisture, storage.container_condition,
                                      storage.processing_state, item.condition, storage.method)
                and all(v is not None for v in (rule.temperature, rule.moisture, rule.container_condition,
                                                 rule.processing_state, rule.freshness)))
    return {**base, "status": ("review-due" if elapsed >= rule.minutes else "within-reviewed-period")
            if eligible else "unresolved", "elapsed_minutes": elapsed,
            "projected_review_at": stored_at.add(minutes=rule.minutes).stamp() if eligible else None,
            "loss_recorded": False}


def _exact(item):
    require(item is not None and item.quantity_precision == "exact" and item.quantity is not None,
            "transformation requires an exact owner quantity")
    return _quantity(item.quantity)


def _decrement(item, amount, kind):
    remaining = _exact(item) - _quantity(amount)
    require(remaining >= 0, "not enough verified stock")
    return Change(kind, item.item_id, replace(item, quantity=remaining) if remaining else None)


@dataclass(frozen=True)
class Processing:
    method: str
    start: CampaignMoment
    end: CampaignMoment
    operator: str
    tools: Evidence
    competence: Evidence
    conditions: Evidence
    result: Evidence
    storage: Storage
    main_lot_id: str
    amount: int | str
    loss: int | str
    output: object
    consumables: tuple = ()
    usable_minutes: int | None = None
    usable_period_ref: str | None = None


def stage_preservation(registry, definition, inventory, process, *, inventory_id, event_id, sequence, evidence, context):
    validate_range(process.start, process.end)
    require(process.method in registry["methods"] and process.method in (definition.get("preservation") or ())
            and process.start < process.end and process.operator in context.get("authorized_operators", ()),
            "preservation method, completed interval or operator is unverified")
    checks = (process.tools, process.competence, process.conditions, process.result)
    if process.method == "validated-magic":
        checks += (process.storage.magic_certification,)
    sources = set(context["verified_evidence"])
    require(all(check.value is True and set(check.refs) <= sources for check in checks)
            and process.storage.source_ref in sources and process.storage.condition,
            "preservation tools, storage, operator or conditions lack evidence")
    require(process.usable_minutes is None or type(process.usable_minutes) is int and process.usable_minutes > 0
            and process.usable_period_ref in sources, "sourced usable period needed")
    items = {item.item_id: item for item in inventory.items}
    raw = items.get(process.main_lot_id)
    require(raw is not None and raw.definition_id in {definition["id"], definition["source_material_ref"]}
            and raw.condition not in {None, "unknown", "spoiled", "contaminated"},
            "preservation needs an identified usable lot")
    require(process.output.owner == raw.owner and raw.owner and process.output.unit == raw.unit
            and process.output.definition_id == raw.definition_id
            and process.output.condition not in {None, "unknown", "spoiled", "contaminated"}
            and _exact(process.output) + _quantity(process.loss, allow_zero=True) == _quantity(process.amount),
            "preservation must conserve the original measured material and title")
    claims = (process.main_lot_id, *(lot_id for lot_id, _ in process.consumables))
    require(len(set(claims)) == len(claims) and set(claims) <= items.keys()
            and process.output.item_id not in items, "duplicate or unknown material claim")
    changes = [_decrement(raw, process.amount, "process-input")]
    changes.extend(_decrement(items[lot], amount, "process-input") for lot, amount in process.consumables)
    changes.append(Change("produce", process.output.item_id, process.output))
    return stage(inventory, inventory_id=inventory_id, event_id=event_id, sequence=sequence, at=process.end.stamp(),
                 changes=changes, evidence=evidence, context=context)

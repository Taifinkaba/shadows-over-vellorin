"""Validate engineering evidence and stage future outcomes without writing campaign state."""
from dataclasses import dataclass, replace
from pathlib import Path

from jsonschema import Draft202012Validator

if __package__:
    from .agency import tick, transition
    from .reconcile_events import verify_batch
    from .shared_events import validate_ledger
    from .validate import read_json, repository_file, require
else:
    from agency import tick, transition
    from reconcile_events import verify_batch
    from shared_events import validate_ledger
    from validate import read_json, repository_file, require

REF = Path("state/magic/engineering-references.json")
PROPOSALS = Path("state/magic/proposal-catalog.json")
KINDS = {"research", "experiment", "prototype", "certification", "manufacturing", "enchantment", "upgrade",
         "repair", "maintenance", "material-processing", "energy-transfer"}
EXPERIMENT_OUTCOMES = {"no-result", "inconclusive", "incomplete", "failed", "partial", "observed", "demonstrated"}
PRODUCTION = {"manufacturing", "enchantment", "upgrade", "repair", "material-processing"}
OUTCOMES = {
    "research": {"started", "recorded", "incomplete"},
    "prototype": {"built-prototype", "failed", "incomplete"},
    "certification": {"certified"},
    "manufacturing": {"manufactured", "incomplete", "failed"},
    "enchantment": {"inscribed", "incomplete", "failed"},
    "upgrade": {"upgraded", "incomplete", "failed"},
    "repair": {"repaired", "incomplete", "failed"},
    "maintenance": {"inspected", "maintained"},
    "material-processing": {"processed", "incomplete", "failed"},
    "energy-transfer": {"transferred"},
    "experiment": EXPERIMENT_OUTCOMES,
}


def nonnegative(value):
    return type(value) is int and value >= 0


@dataclass(frozen=True)
class Reservoir:
    pool_id: str
    stored: int
    capacity: int


def preview_transfer(source, destination, amount, delivered, *, route_ref, approved_routes):
    """Conserve finite mana using source-authorized tariffs and independent pools."""
    require(source.pool_id != destination.pool_id and (source.pool_id, destination.pool_id, route_ref) in approved_routes,
            "transfer needs a permitted route between distinct pools")
    require(all(nonnegative(v) for v in (amount, delivered, source.stored, source.capacity,
                                         destination.stored, destination.capacity)), "invalid mana units")
    require(0 < amount <= source.stored <= source.capacity and delivered <= amount
            and destination.stored + delivered <= destination.capacity, "transfer would create mana or exceed capacity")
    return replace(source, stored=source.stored - amount), replace(destination, stored=destination.stored + delivered)


@dataclass(frozen=True)
class EngineeringReceipt:
    event_id: str
    operation_id: str
    kind: str
    actor: str
    owner_path: str
    sequence: int
    timestamp: tuple
    outcome: str
    scope: tuple
    evidence: tuple
    inventories: tuple
    payments: tuple
    reservoirs_before: tuple[Reservoir, ...]
    reservoirs_after: tuple[Reservoir, ...]


def stage_engineering(*, event_id, operation_id, kind, actor, owner_path, sequence, start, end, outcome,
                      scope=(), evidence=(), inventory_ids=(), payment_ids=(), context, previous=(), transfer=None):
    require(context["authorized_play"] is True and context["resolved_outcome"] is True,
            "engineering requires an actual authorized outcome")
    require(kind in KINDS and event_id and operation_id and type(sequence) is int and sequence > 0
            and (actor, owner_path) in context["authorized_owners"], "invalid engineering identity or owner")
    start_tick, end_tick = tick(start), tick(end)
    require(start_tick is not None and end_tick is not None and start_tick <= end_tick,
            "engineering requires sourced external time")
    require(context["prerequisites_met"] and context["resources_verified"] and context["access_verified"]
            and evidence and set(evidence) <= set(context["verified_evidence"]), "engineering evidence or access missing")
    require(outcome in OUTCOMES[kind], "outcome does not match engineering operation")
    require(kind == "certification" or not scope, "only an explicit certification records approved scope")
    if kind == "certification":
        require(outcome == "certified" and scope and set(scope) <= set(context.get("tested_scope", ()))
                and context.get("competent_authority") is True, "certification exceeds demonstrated scope")
    if kind in PRODUCTION:
        require(context.get("verified_compatibility") is True and context.get("supported_capacity") is True
                and inventory_ids, "fabrication or repair needs verified fit, capacity and owner movement")
    if kind == "prototype" and outcome == "built-prototype":
        require(inventory_ids, "prototype design is not a physical instance")
    if kind == "manufacturing" and outcome == "manufactured":
        units, capacity = context.get("produced_units"), context.get("verified_production_capacity")
        require(nonnegative(units) and nonnegative(capacity) and 0 < units <= capacity,
                "manufacturing exceeds verified production capacity")
    if kind == "upgrade" and outcome == "upgraded":
        version = context.get("version_transition")
        require(version and len(version) == 3 and all(version) and version[1] != version[2],
                "upgrade needs a verified instance, predecessor and new version")
    before, after = (), ()
    require((kind == "energy-transfer") == (transfer is not None), "energy transfer needs a finite approved pool transition")
    if transfer is not None:
        source, destination, amount, delivered, route_ref = transfer
        before = (source, destination)
        after = preview_transfer(source, destination, amount, delivered, route_ref=route_ref,
                                 approved_routes=context.get("approved_routes", ()))
    require(all(len(ids) == len(set(ids)) and set(ids) <= set(context.get(field, ()))
                for ids, field in ((inventory_ids, "inventory_ids"), (payment_ids, "payment_ids"))),
            "unverified or duplicate finance or inventory references")
    require(all(r.event_id != event_id and r.operation_id != operation_id and r.sequence < sequence for r in previous),
            "duplicate or out-of-order engineering receipt")
    return EngineeringReceipt(event_id, operation_id, kind, actor, owner_path, sequence,
                              tuple(end[k] for k in ("year", "day", "time")), outcome, tuple(scope), tuple(evidence),
                              tuple(inventory_ids), tuple(payment_ids), before, after)


def reconcile_engineering(root, receipt, registry, *, previous, old_file, allow_calendar=False):
    validate_ledger(root, registry, private=True)
    verify_batch(previous, registry, old_file, lambda path: (root / path).read_bytes(), allow_calendar=allow_calendar)
    matches = [e for e in registry["events"][len(previous["events"]):] if e["event_id"] == receipt.event_id]
    require(len(matches) == 1, "engineering requires a new shared event")
    event = matches[0]
    changes = (*event["state_changes"], *event["resource_changes"])
    require(event["reconciliation_status"] in {"staged", "reconciled"} and event["visibility"] != "public"
            and event["chronological_sequence"] == receipt.sequence
            and tuple(event[k] for k in ("campaign_year", "campaign_day", "campaign_time")) == receipt.timestamp
            and receipt.actor in event["actor_ids"] and set(receipt.evidence) <= set(event["source_refs"])
            and any(c["owner_path"] == receipt.owner_path and c["claim_id"] == f"engineering-{receipt.operation_id}"
                    and c["domain"] in {"research", "magic", "inventory", "business"} for c in changes),
            "shared event disagrees with engineering owner")
    for field, domain, ids in (("inventory_transaction_refs", "inventory", receipt.inventories),
                               ("financial_transaction_refs", "finance", receipt.payments)):
        records = event[field]
        require({r["id"] for r in records} == set(ids)
                and all(any(c["domain"] == domain and c["owner_path"] == r["path"] for c in changes) for r in records),
                "engineering effect lacks its linked finance or inventory owner")
    return receipt


def independent_research(before, after, *, agency_inputs, collaborators_available, materials_available):
    require(collaborators_available and materials_available, "independent research needs participants and resources")
    return transition(before, after, **agency_inputs)


def engineering_context(root, persona, *, observer=None, subject=None, review=False, grants=()):
    result = {"engineering_references": []}
    if not subject:
        return result
    trusted = review and observer == "gm"
    data = read_json(Path(root) / REF)
    result["engineering_references"] = [
        row if trusted else {field: row[field] for field in ("reference_id", "category", "status")}
        for row in data["authorities"] if subject == row["reference_id"]
        and (trusted or observer == "player" and (persona, row["reference_id"]) in grants)
    ]
    if trusted:
        result["candidate_reviews"] = [row for row in data["candidate_reviews"]
                                        if subject in (row["candidate_id"], row["discipline_id"])]
    return result


def validate_engineering(root):
    if not (root / REF).is_file():
        return
    schema = read_json(root / "state/magic/engineering-schema.json")
    Draft202012Validator.check_schema(schema)
    data = read_json(root / REF)
    error = next(Draft202012Validator(schema).iter_errors(data), None)
    require(error is None, error.message if error else "")
    index = {r["id"]: r for r in read_json(root / "index.json")["entries"]}
    ids = set()
    for row in data["authorities"]:
        owner = index.get(row["authority_id"])
        require(row["reference_id"] not in ids and owner and owner["path"] == row["source_ref"]
                and owner["visibility"] != "gm-secret", "invalid or duplicate engineering authority")
        ids.add(row["reference_id"])
        source = repository_file(root, row["source_ref"], "engineering authority")
        require(row["source_quote"] is None or row["source_quote"] in source.read_text(),
                "missing engineering evidence quotation")
    for path in data["integration_refs"]:
        repository_file(root, path, "engineering integration")
    catalog = read_json(root / PROPOSALS)["candidates"]
    expected = {r["candidate_id"]: r for r in catalog if r["group"] == "engineering" or r["discipline_id"] == "enchantment"}
    reviews = {r["candidate_id"]: r for r in data["candidate_reviews"]}
    require(len(reviews) == len(data["candidate_reviews"]) == len(expected) == 44 and reviews.keys() == expected.keys(),
            "engineering review must cross-reference exactly the existing candidates")
    for ident, row in reviews.items():
        prior = expected[ident]
        require(row["discipline_id"] == prior["discipline_id"] and row["sourcebook_id"] == prior["sourcebook_id"]
                and row["adoption_status"] == prior["adoption_status"] and row["disposition"] == prior["disposition"]
                and row["certification_status"] == "uncertified" and row["authority_ref"] in ids,
                "review changes proposal authority")
    balance = read_json(root / "state/magic/engineering-balancing.json")
    require(balance["active_campaign_rules"] is False, "engineering fixtures cannot activate rules")
    for row in balance["examples"]:
        inbound, delivered, lost = (row[k] for k in ("input_mp", "output_mp", "loss_mp"))
        require(all(nonnegative(v) for v in (inbound, delivered, lost)) and delivered + lost == inbound,
                "synthetic energy accounting is inconsistent")

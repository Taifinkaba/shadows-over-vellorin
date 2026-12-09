"""Stage evidence-backed inventory changes. Existing owners retain persistent state."""
from dataclasses import dataclass, replace
from fractions import Fraction

if __package__:
    from .agency import tick
    from .validate import require
else:
    from agency import tick
    from validate import require

MOVES = {"move", "load", "unload", "return", "loan", "deliver", "equip", "unequip", "recover-custody"}
TITLE = {"purchase", "sale", "inheritance", "gift", "barter"}
ADDITIONS = {"acquire", "produce", "recover"}
REMOVALS = {"consume", "process-input", "destroy", "loss"}
WORK = {"produce", "process-input", "repair", "preserve"}
CONDITION = {"damage", "repair", "preserve", "spoilage"}


@dataclass(frozen=True)
class Item:
    item_id: str
    definition_id: str
    unit: str
    quantity: int | Fraction | None
    owner: str | None
    custodian: str | None = None
    container: str | None = None
    location: str | None = None
    condition: str | None = None
    integrity: int | None = None
    maximum_integrity: int | None = None
    weight_each: Fraction | int | None = None
    volume_each: Fraction | int | None = None
    unique: bool = False
    equipped: bool = False
    living: bool | None = None
    legal_status: str | None = None
    quantity_precision: str = "exact"
    carrier: str | None = None


@dataclass(frozen=True)
class Container:
    container_id: str
    weight_capacity: Fraction | int | None = None
    volume_capacity: Fraction | int | None = None
    contents_count_toward_parent: bool | None = None
    living_allowed: bool | None = None


@dataclass(frozen=True)
class Change:
    kind: str
    item_id: str
    result: Item | None
    split_from: str | None = None


@dataclass(frozen=True)
class Receipt:
    inventory_id: str
    event_id: str
    sequence: int
    timestamp: tuple
    evidence: tuple
    financial_ids: tuple
    recovery_claims: tuple
    changes: tuple
    before: tuple
    after: tuple


@dataclass(frozen=True)
class Inventory:
    items: tuple[Item, ...]
    containers: tuple[Container, ...] = ()
    receipts: tuple[Receipt, ...] = ()


def measured(value):
    return type(value) in {int, Fraction} and value >= 0


def item_index(items):
    rows = {row.item_id: row for row in items}
    require(len(rows) == len(items), "duplicate inventory instance")
    unique = {r.definition_id for r in rows.values() if r.unique}
    for row in rows.values():
        require(row.item_id and row.definition_id and row.unit, "inventory identifiers and unit required")
        require(row.quantity is None or measured(row.quantity), "invalid quantity")
        require(row.quantity_precision in {"exact", "approximate", "minimum", "unknown"}
                and (row.quantity is None) == (row.quantity_precision == "unknown"), "invalid quantity precision")
        if row.unique:
            require(row.quantity == 1 and row.quantity_precision == "exact", "unique item requires exactly one instance")
        for value in (row.weight_each, row.volume_each):
            require(value is None or measured(value), "invalid physical measurement")
        require(row.integrity is None or type(row.integrity) is int and row.integrity >= 0, "invalid item integrity")
        require(row.maximum_integrity is None or type(row.maximum_integrity) is int and row.maximum_integrity >= 0,
                "invalid maximum integrity")
        require(row.integrity is None or row.maximum_integrity is None or row.integrity <= row.maximum_integrity,
                "integrity exceeds verified maximum")
    require(all(sum(r.definition_id == definition for r in rows.values()) == 1 for definition in unique),
            "duplicate unique artifact")
    return rows


def contents_load(items, containers, container_id):
    """Return independently known weight and volume in the caller's verified common units."""
    items = item_index(items)
    specs = {row.container_id: row for row in containers}
    require(len(specs) == len(containers) and container_id in specs, "unknown or duplicate container")

    def measure(parent, chain):
        require(parent not in chain, "recursive container")
        weight, volume = 0, 0
        for item in items.values():
            if item.container != parent:
                continue
            quantity = item.quantity if item.quantity_precision == "exact" else None
            mass = quantity * item.weight_each if quantity is not None and item.weight_each is not None else None
            space = quantity * item.volume_each if quantity is not None and item.volume_each is not None else None
            if item.item_id in specs:
                nested, _ = measure(item.item_id, (*chain, parent))
                if specs[item.item_id].contents_count_toward_parent is True:
                    mass = None if mass is None or nested is None else mass + nested
                elif specs[item.item_id].contents_count_toward_parent is None:
                    mass = None
            weight = None if weight is None or mass is None else weight + mass
            volume = None if volume is None or space is None else volume + space
        return weight, volume

    return measure(container_id, ())


def stage(inventory, *, inventory_id, event_id, sequence, at, changes, evidence, context, financial_ids=()):
    require(context["authorized_play"] and context["resolved"], "inventory requires completed authorized gameplay")
    require(inventory_id and event_id and type(sequence) is int and sequence > 0 and tick(at) is not None,
            "inventory receipt needs identity, sequence and time")
    require(evidence and set(evidence) <= set(context["verified_evidence"]), "missing inventory evidence")
    require(all(x.inventory_id != inventory_id and x.event_id != event_id for x in inventory.receipts), "duplicate inventory event")
    require(len(set(financial_ids)) == len(financial_ids), "duplicated payment reference")
    require(not set(financial_ids) & {i for r in inventory.receipts for i in r.financial_ids}, "duplicate payment link")
    changes = tuple(changes)
    require(changes and len({c.item_id for c in changes}) == len(changes), "missing or repeated item changes")
    before = item_index(inventory.items)
    after = before.copy()
    container_specs = {row.container_id: row for row in inventory.containers}
    require(len(container_specs) == len(inventory.containers), "duplicate container")
    arrivals = set()
    recovery_claims = []
    for change in changes:
        item_id, kind, new = change.item_id, change.kind, change.result
        old = before.get(item_id)
        require(item_id in context["authorized_items"] and (old is None or item_id in context["reachable_items"]),
                "item is out of reach or unauthorized")
        require(new is None or new.item_id == item_id, "an item identifier cannot change")
        if kind in {"purchase", "sale"}:
            require(financial_ids and set(financial_ids) <= set(context.get("verified_financial_ids", ())),
                    "purchase or sale requires its verified payment")
        if kind in TITLE:
            require(item_id in context.get("title_authority", ()) and new is not None and new.owner,
                    "title change requires independent authority")
        if kind in WORK:
            require(context.get("verified_work"), "requires verified inputs, tools, work and elapsed time")
        if kind in {"recover", "recover-custody"}:
            claim = context.get("verified_recovery", {}).get(item_id)
            require(isinstance(claim, str) and claim, "recovery requires a resolved provenance claim")
            require(claim not in recovery_claims and all(claim not in r.recovery_claims for r in inventory.receipts),
                    "recovery claim already recorded")
            recovery_claims.append(claim)
        if kind in CONDITION:
            require(item_id in context.get("verified_condition", ()), "condition change requires actual evidence")
        if new is not None and new.location is not None and (old is None or new.location != old.location):
            require(new.location in context.get("reachable_locations", ()), "location cannot be reached")
        if old is None:
            require(kind in ADDITIONS | {"split-in", "purchase", "gift", "inheritance", "barter"}
                    and new is not None, "unknown item")
            if kind != "split-in":
                require(item_id in context.get("verified_acquisitions", ()), "new instance requires acquisition evidence")
        elif new is None:
            require(kind in REMOVALS and old.quantity is not None and old.quantity_precision == "exact",
                    "only verified removal can close an item")
        else:
            require(new.definition_id == old.definition_id and new.unit == old.unit and new.unique == old.unique,
                    "definition or unit changed")
            if kind in MOVES | TITLE | CONDITION:
                require((new.quantity, new.quantity_precision) == (old.quantity, old.quantity_precision),
                        "movement, title or condition cannot change quantity")
            else:
                require(kind in REMOVALS | {"split-out"} and old.quantity_precision == new.quantity_precision == "exact"
                        and measured(old.quantity) and measured(new.quantity) and new.quantity < old.quantity,
                        "decrement needs a verified positive amount")
            require(new.owner == old.owner or kind in TITLE, "custody or possession does not transfer ownership")
            require(new.legal_status == old.legal_status or
                    item_id in context.get("verified_legal_status", ()), "legal status requires separate evidence")
            if kind in CONDITION | REMOVALS | {"split-out"}:
                require((new.custodian, new.carrier, new.container, new.location, new.equipped, new.legal_status)
                        == (old.custodian, old.carrier, old.container, old.location, old.equipped, old.legal_status),
                        "quantity or condition changes cannot move an item or alter custody")
            if new.equipped != old.equipped:
                require(kind in {"equip", "unequip"}
                        and item_id in context.get("permitted_equipment", ()), "equipment unavailable to current persona")
            require((new.integrity, new.condition) == (old.integrity, old.condition) or kind in CONDITION,
                    "condition change requires a condition receipt")
            require((new.weight_each, new.volume_each, new.maximum_integrity, new.living)
                    == (old.weight_each, old.volume_each, old.maximum_integrity, old.living),
                    "movement cannot remeasure or recertify an item")
        if new is None:
            del after[item_id]
        else:
            after[item_id] = new
            if new.container is not None and (old is None or old.container != new.container):
                require(new.container in container_specs and new.container in context["reachable_containers"],
                        "unknown or inaccessible destination")
                require(container_specs[new.container].living_allowed is not False or new.living is False,
                        "living or unidentified contents are prohibited")
                arrivals.add(new.container)
    splits = [change for change in changes if change.kind == "split-in"]
    for split_out in (change for change in changes if change.kind == "split-out"):
        origin = before[split_out.item_id]
        offspring = [piece.result for piece in splits if piece.split_from == origin.item_id]
        require(offspring and not origin.unique and all(
            measured(piece.quantity) and piece.quantity > 0 and piece.quantity_precision == "exact"
            and (piece.definition_id, piece.unit, piece.owner, piece.custodian, piece.condition, piece.legal_status,
                 piece.weight_each, piece.volume_each, piece.living) ==
                (origin.definition_id, origin.unit, origin.owner, origin.custodian, origin.condition, origin.legal_status,
                 origin.weight_each, origin.volume_each, origin.living) for piece in offspring)
            and split_out.result.quantity + sum(piece.quantity for piece in offspring) == origin.quantity,
            "stack split must preserve definition, provenance and quantity")
    require(all(any(c.kind == "split-out" and c.item_id == piece.split_from for c in changes) for piece in splits),
            "stack split lacks source decrement")
    item_index(tuple(after.values()))
    for item in after.values():
        parent = item.container
        chain = set()
        while parent:
            require(parent in container_specs and parent not in chain, "unresolved or recursive parent container")
            require(container_specs[parent].living_allowed is not False or item.living is False,
                    "living or unidentified contents are prohibited through nested containers")
            chain.add(parent)
            outer = after.get(parent)
            parent = outer.container if outer else None
    ancestor_arrivals = set(arrivals)
    for destination in arrivals:
        parent = after.get(destination)
        while parent and parent.container:
            ancestor_arrivals.add(parent.container)
            parent = after.get(parent.container)
    for container_id, spec in container_specs.items():
        outer = after.get(container_id)
        if outer and outer.container:
            require(outer.container in container_specs, "unresolved parent container")
        if container_id in before and container_id not in after:
            require(not any(i.container == container_id for i in after.values()), "nonempty container cannot disappear")
        weight, volume = contents_load(tuple(after.values()), inventory.containers, container_id)
        for use, limit in ((weight, spec.weight_capacity), (volume, spec.volume_capacity)):
            require(limit is None or measured(limit), "invalid capacity")
            require(use is None or limit is None or use <= limit, "known capacity exceeded")
            if container_id in ancestor_arrivals and (use is None or limit is None):
                require(container_id in context.get("verified_fit", ()), "unresolved fit needs scene evidence")
    return Receipt(inventory_id, event_id, sequence, (at["year"], at["day"], at["time"]),
                   tuple(evidence), tuple(financial_ids), tuple(recovery_claims), changes,
                   inventory.items, tuple(after.values()))


def apply(inventory, receipt):
    require(inventory.items == receipt.before, "inventory receipt is stale or partially applied")
    require(all(x.inventory_id != receipt.inventory_id and x.event_id != receipt.event_id for x in inventory.receipts),
            "inventory event already applied")
    require(not inventory.receipts or (inventory.receipts[-1].sequence < receipt.sequence
                                       and inventory.receipts[-1].timestamp <= receipt.timestamp),
            "inventory receipts must follow chronology")
    return replace(inventory, items=receipt.after, receipts=(*inventory.receipts, receipt))

"""Owner-linked culinary offers, supplier review, and exact copper forecasts."""
from dataclasses import dataclass
from fractions import Fraction
from math import ceil

if __package__:
    from .culinary_system import Evidence, _quantity
    from .economy import cp
    from .economy_reconciliation import Movement, stage
    from .inventory import item_index
    from .validate import require
else:
    from culinary_system import Evidence, _quantity
    from economy import cp
    from economy_reconciliation import Movement, stage
    from inventory import item_index
    from validate import require

COSTS = {"ingredients", "fuel", "water", "labor", "packaging", "preservation", "transport", "rent",
         "tax", "commission", "waste", "overhead"}
SUPPLIER_STEPS = {
    None: {"planned"}, "planned": {"request-sent", "canceled"}, "request-sent": {"response-received", "canceled"},
    "response-received": {"agreed", "canceled"}, "agreed": {"dispatched", "failed", "canceled"},
    "dispatched": {"partial", "delivered", "failed"}, "partial": {"partial", "delivered", "failed", "canceled"},
    "delivered": set(), "failed": set(), "canceled": set(),
}


@dataclass(frozen=True)
class Business:
    id: str
    owner_ref: str
    category: str
    status: str
    legal_owner: str | None = None
    manager: str | None = None
    location: str | None = None
    hours_ref: str | None = None
    kitchens: tuple[str, ...] = ()
    seats: int | None = None
    service_capacity: int | None = None
    storage_ref: str | None = None
    menu_ref: str | None = None
    staff_refs: tuple[str, ...] = ()
    supplier_refs: tuple[str, ...] = ()
    employment_refs: tuple[str, ...] = ()
    expense_refs: tuple[str, ...] = ()
    inventory_refs: tuple[str, ...] = ()
    sales_refs: tuple[str, ...] = ()
    reputation_ref: str | None = None
    permit_refs: tuple[str, ...] = ()
    seasonal_refs: tuple[str, ...] = ()
    obligation_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class Price:
    copper: int | None
    status: str
    source_ref: str
    counterparty: str | None = None
    valid_until: object = None


@dataclass(frozen=True)
class MenuEntry:
    id: str
    dish: str
    recipe: str | None
    meal_categories: tuple[str, ...]
    dining_class: str | None = None
    rarity: str | None = None
    portion_size: str | None = None
    quote: Price | None = None
    history: tuple[Price, ...] = ()
    seasonal_refs: tuple[str, ...] = ()
    preparation_minutes: int | None = None
    dietary_refs: tuple[str, ...] = ()
    substitution_refs: tuple[str, ...] = ()
    pairing_refs: tuple[str, ...] = ()
    combination_refs: tuple[str, ...] = ()
    multi_course_refs: tuple[str, ...] = ()
    services: tuple[str, ...] = ()


@dataclass(frozen=True)
class Menu:
    id: str
    business: str
    entries: tuple[MenuEntry, ...]
    schema_version: int = 1


def _evidence(fact, verified):
    return fact.value is True and set(fact.refs) <= set(verified)


def review_menu(catalog, registry, business, menu, entry_id, *, at, opening, stock, available_portions,
                portions, verified=(), buyer=None):
    require(menu.schema_version == 1 and menu.id and menu.business == business.id and business.owner_ref
            and business.category in registry["business_categories"] and business.status in registry["business_states"],
            "invalid menu, business classification, or owner")
    require(all(value is None or type(value) is int and value >= 0 for value in
                (business.seats, business.service_capacity)), "invalid business capacity")
    entries = {entry.id: entry for entry in menu.entries}
    require(len(entries) == len(menu.entries) and entry_id in entries, "unknown or duplicate menu entry")
    entry = entries[entry_id]
    require(entry.dish and (entry.recipe is None or entry.recipe in catalog.recipes)
            and set(entry.meal_categories) <= catalog.ids("meal_categories")
            and entry.dining_class in (None, *catalog.ids("dining_classes"))
            and entry.rarity in (None, *catalog.ids("ingredient_rarities"))
            and set(entry.services) <= {"special-order", "takeaway", "catering", "table-service"},
            "invalid menu classifications")
    require(entry.preparation_minutes is None or type(entry.preparation_minutes) is int
            and entry.preparation_minutes >= 0, "invalid menu preparation time")
    require(type(portions) is int and portions > 0 and (available_portions is None or type(available_portions) is int
            and available_portions >= 0), "invalid service quantity")
    for price in (*entry.history, *((entry.quote,) if entry.quote else ())):
        cp(price.copper, nullable=True)
        require(price.source_ref and price.status in {"estimate", "historical", "quote", "agreed", "paid"},
                "invalid price evidence status")
    require(all(p.status == "historical" for p in entry.history), "price history must be historical")
    price = entry.quote
    quote = (price if price and price.status in {"quote", "agreed"} and price.source_ref in verified and buyer
             and price.counterparty == buyer and (price.valid_until is None or at <= price.valid_until) else None)
    unavailable = (business.status != "operational" or opening.value is False or stock.value is False
                   or available_portions is not None and portions > available_portions and _evidence(stock, verified)
                   or business.service_capacity is not None and portions > business.service_capacity)
    ready = (business.legal_owner and business.owner_ref in verified and _evidence(opening, verified) and _evidence(stock, verified)
             and available_portions is not None and quote and quote.copper is not None)
    return {"status": "unavailable" if unavailable else "quoted" if ready else "unresolved",
            "seller": business.legal_owner, "buyer": buyer, "menu_entry": entry.id, "recipe": entry.recipe,
            "portions": portions, "unit_quote_cp": quote.copper if quote else None,
            "total_quote_cp": quote.copper * portions if quote and quote.copper is not None else None,
            "quote_status": quote.status if quote else None, "quote_ref": quote.source_ref if quote else None,
            "historical_prices_cp": tuple(p.copper for p in entry.history)}


def forecast(*, batches, servings_per_batch, expected_sold, quoted_price, batch_costs, overhead,
             waste=0, variable_sale_cp=None):
    """Compute one scenario. Unknown inputs propagate without creating a payment."""
    for value in (batches, servings_per_batch, expected_sold, waste):
        require(value is None or type(value) is int and value >= 0, "invalid production counts")
    cp(quoted_price, nullable=True)
    cp(variable_sale_cp, nullable=True)
    for costs in (batch_costs, overhead):
        require(set(costs) <= COSTS, "unknown cost category")
        for value in costs.values():
            cp(value, nullable=True)
    volume = batches * servings_per_batch if None not in (batches, servings_per_batch) else None
    require(None in (volume, expected_sold, waste) or expected_sold + waste <= volume, "sales and waste exceed capacity")
    unit_batch = sum(batch_costs.values()) if None not in batch_costs.values() else None
    total = unit_batch * batches if None not in (unit_batch, batches) else None
    fixed = sum(overhead.values()) if None not in overhead.values() else None
    gross = expected_sold * quoted_price if None not in (expected_sold, quoted_price) else None
    variable = (expected_sold * variable_sale_cp) if None not in (expected_sold, variable_sale_cp) else None
    margin = quoted_price - variable_sale_cp if None not in (quoted_price, variable_sale_cp) else None
    threshold = ceil(Fraction(total + fixed, margin)) if None not in (total, fixed, margin) and margin > 0 else None
    return {"status": "forecast", "capacity_servings": volume, "expected_sold": expected_sold,
            "unsold_portions": volume - expected_sold - waste if None not in (volume, expected_sold, waste) else None,
            "waste_portions": waste, "batch_cost_cp": unit_batch,
            "unit_cost_cp": str(Fraction(unit_batch, servings_per_batch)) if unit_batch is not None and servings_per_batch else None,
            "cost_of_production_cp": total, "gross_revenue_cp": gross,
            "gross_profit_cp": gross - total if None not in (gross, total) else None,
            "operating_expenses_cp": fixed + variable if None not in (fixed, variable) else None,
            "net_forecast_cp": gross - total - fixed - variable if None not in (gross, total, fixed, variable) else None,
            "break_even_sales": threshold, "break_even_feasible": threshold <= volume - waste
            if None not in (threshold, volume, waste) else None}


def realized_report(book, *, account_id, sale_ids, expense_ids):
    ids = (*sale_ids, *expense_ids)
    require(len(set(ids)) == len(ids), "duplicate commercial receipt")
    require(any(a.account_id == account_id and a.currency == "CP" for a in book.accounts),
            "realized totals require one original copper account")
    by_id = {receipt.transaction_id: receipt for receipt in book.receipts}
    require(set(ids) <= by_id.keys(), "unverified actual revenue or expenses")
    revenue, expenses = 0, 0
    for ident in ids:
        inbound = ident in sale_ids
        legs = [leg for leg in by_id[ident].movements if leg.currency == "CP" and
                ((inbound and leg.destination == account_id and leg.category in {"sale", "purchase", "business-revenue"})
                 or (not inbound and leg.source == account_id and leg.category in {
                     "purchase", "operating-expense", "tax", "wage", "commission", "rent", "service-fee", "refund"}))]
        require(legs, "transaction is outside this owner's actual operation")
        if inbound:
            revenue += sum(leg.amount for leg in legs)
        else:
            expenses += sum(leg.amount for leg in legs)
    return {"recognized_revenue_cp": revenue, "paid_expenses_cp": expenses, "realized_net_cp": revenue - expenses}


def stage_food_trade(book, reviewed, inventory_receipt, *, lot_id, buyer_account, seller_account,
                     transaction_id, event_id, sequence, at, proof, context):
    """Link an actual parcel title transfer to the existing finance staging workflow."""
    require(reviewed["status"] == "quoted" and reviewed["quote_status"] == "agreed"
            and reviewed["buyer"] != reviewed["seller"] and _evidence(proof, context["evidence"])
            and reviewed["quote_ref"] in context["evidence"] and inventory_receipt.event_id == event_id
            and inventory_receipt.timestamp == (at.year, at.annual_day, at.stamp()["time"]),
            "sale requires the agreed quote and matching completed inventory evidence")
    before, after = item_index(inventory_receipt.before), item_index(inventory_receipt.after)
    movement = next((row for row in inventory_receipt.changes if row.item_id == lot_id), None)
    accounts = {row.account_id: row.owner_id for row in book.accounts}
    require(movement and movement.kind in {"purchase", "sale"} and lot_id in before and lot_id in after
            and before[lot_id].owner == reviewed["seller"] == accounts.get(seller_account)
            and after[lot_id].owner == reviewed["buyer"] == accounts.get(buyer_account)
            and before[lot_id].unit == after[lot_id].unit == "serving"
            and (reviewed["recipe"] is None or after[lot_id].definition_id == reviewed["recipe"])
            and before[lot_id].quantity == after[lot_id].quantity == reviewed["portions"]
            and before[lot_id].quantity_precision == after[lot_id].quantity_precision == "exact"
            and transaction_id in inventory_receipt.financial_ids, "sale lacks exact portions or original title change")
    return stage(book, transaction_id=transaction_id, event_id=event_id, sequence=sequence, timestamp=at.stamp(),
                 movements=(Movement(buyer_account, seller_account, "CP", reviewed["total_quote_cp"], "purchase"),),
                 rule_refs=tuple(dict.fromkeys((*proof.refs, reviewed["quote_ref"]))),
                 counterparty=reviewed["seller"], context=context)


@dataclass(frozen=True)
class SupplierStep:
    id: str
    order: str
    supplier: str
    buyer: str
    product: str
    unit: str
    status: str
    at: object
    proof: Evidence
    quantity: object = None
    confirmed_price_cp: int | None = None
    payment_terms: str | None = None
    due: object = None
    delivery_site: str | None = None
    transport_ref: str | None = None
    storage_ref: str | None = None
    invoice_ref: str | None = None


def review_supply(history, *, verified=()):
    require(history and len({step.id for step in history}) == len(history), "missing or duplicate supplier reference")
    initial = history[0]
    signature = initial.order, initial.supplier, initial.buyer, initial.product, initial.unit
    require(all(signature) and initial.supplier != initial.buyer, "supplier order needs distinct owners and a material")
    previous, agreed, received, agreement = None, None, 0, None
    for row in history:
        require(row.status in SUPPLIER_STEPS[previous.status if previous else None]
                and (row.order, row.supplier, row.buyer, row.product, row.unit) == signature
                and row.at is not None and (previous is None or previous.at <= row.at)
                and _evidence(row.proof, verified), "supplier stage lacks ordered owner evidence")
        cp(row.confirmed_price_cp, nullable=True)
        if row.status == "agreed":
            require(row.payment_terms and row.delivery_site and row.due and row.confirmed_price_cp is not None,
                    "accepted supplier terms are incomplete")
            agreed, agreement = _quantity(row.quantity), row
        if row.status in {"partial", "delivered"}:
            require(row.delivery_site == agreement.delivery_site, "delivery site differs from the accepted terms")
            received += _quantity(row.quantity)
            require(received <= agreed and (received == agreed) == (row.status == "delivered"), "delivery differs from agreement")
        previous = row
    return {"order": initial.order, "status": previous.status, "agreed": agreed, "received": received if agreed else None,
            "outstanding": agreed - received if agreed else None, "invoice_ref": previous.invoice_ref,
            "delivery_confirmed": previous.status == "delivered"}

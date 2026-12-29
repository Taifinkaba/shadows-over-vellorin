"""Read-only service scenarios and original-owner festival references."""
from collections import defaultdict
from dataclasses import dataclass
import re

if __package__:
    from .culinary_commerce import _evidence, forecast
    from .culinary_system import _quantity
    from .economy import copper, cp
    from .seasonal_commerce import festival_plan
    from .validate import read_json, require
else:
    from culinary_commerce import _evidence, forecast
    from culinary_system import _quantity
    from economy import copper, cp
    from seasonal_commerce import festival_plan
    from validate import read_json, require


def festival_reference(root, persona, *, gm=False):
    checkpoint = read_json(root / "state/checkpoint.json")
    plan = festival_plan(root, checkpoint, persona=persona)
    if not plan:
        return {"status": "unknown"}
    if not gm:
        return plan
    register = read_json(root / plan["source_ref"])
    row = next(r["record"] for r in register["register"] if r["id"] == plan["plan_id"])
    budget = dict(entry.rstrip(".").split(": ", 1) for entry in row["budget"] if ": " in entry)

    def amount(label):
        value = budget.get(label, "")
        return copper(gp=int(value.removesuffix(" GP").replace(",", ""))) if re.fullmatch(r"[0-9,]+ GP", value) else None

    expense = re.search(r"expense ([0-9]+) CP", row["correspondence"])
    # A scoped principal can retrieve their own proposed share. There is no combined account view.
    budget_summary = {"proposed_staff": row["staff"], "base_budget_cp": amount("Base operating expenditure"),
            "contingency_cp": amount("Contingency"), "maximum_budget_cp": amount("Maximum budget"),
            "own_proposed_contribution_cp": amount(f"{persona.capitalize()} proposed contribution"),
            "recorded_aggregate_transfers_cp": row["actual_transfers_cp"],
            "historical_correspondence_expense_cp": int(expense[1]) if expense else None}
    if plan["status"] == "completed":
        return {**plan, "original_plan": budget_summary}
    return {**plan, **budget_summary}


@dataclass(frozen=True)
class Service:
    id: str
    recipe: str
    menu_category: str
    stall: str
    portions: int | None
    preparation: dict | None
    start: object
    end: object
    station_resources: frozenset[str]
    dependencies: tuple[str, ...] = ()
    staff_refs: tuple[str, ...] = ()


def plan_catering(*, event, start, end, attendance, services, inventory_quantities, reservations=(), deliveries=None,
                  requirements=(), resources=None, costs=None, verified=(), shifts=None):
    require(event and start < end and (attendance is None or type(attendance) is int and attendance >= 0)
            and len({row.id for row in services}) == len(services), "invalid event scenario")
    quantities = defaultdict(lambda: 0)
    produced, gaps, unresolved = {}, [], []
    if attendance is None:
        unresolved.append("attendance")
    if not services:
        unresolved.append("service menu")
    deliveries, resources, shifts = deliveries or {}, resources or {}, shifts or {}
    conflicts = set()

    def workers(service):
        return {shifts[ref].worker for ref in service.staff_refs if ref in shifts}
    for i, row in enumerate(services):
        require(row.id and row.recipe and row.menu_category and row.stall and start <= row.start < row.end <= end
                and (row.portions is None or type(row.portions) is int and row.portions > 0),
                "service is outside the planned event or lacks a menu reference")
        for other in (*services[i + 1:], *reservations):
            if row.start < other.end and other.start < row.end and (
                    row.station_resources & other.station_resources or set(row.staff_refs) & set(other.staff_refs)
                    or workers(row) & workers(other)):
                conflicts.update((row.id, other.id))
        for ref in row.dependencies:
            if not deliveries.get(ref, {}).get("delivery_confirmed"):
                unresolved.append(f"{row.id}:delivery:{ref}")
        if not row.staff_refs or any(s not in shifts or not (shifts[s].start <= row.start < row.end <= shifts[s].end
                                                            and shifts[s].station in row.station_resources)
                                     for s in row.staff_refs):
            unresolved.append(f"{row.id}:staffing")
        plan = row.preparation
        if row.portions is None or plan is None or plan["eligibility"] == "unresolved":
            unresolved.append(f"{row.id}:preparation")
            continue
        require(plan["recipe"] == row.recipe and plan["intended_servings"] == row.portions,
                "catering preparation is for a different recipe or scale")
        if (plan["eligibility"] != "eligible" or plan["total_minutes"] > row.start.minutes_until(row.end)
                or row.id in conflicts or not row.station_resources):
            gaps.append(f"{row.id}:production-capacity")
            continue
        produced[row.id] = {"portions": row.portions, "batches": plan["proposed_batch_count"]}
        for item in plan["proposed_allocation"]:
            quantities[item["lot"]] += _quantity(item["quantity"])
    gaps.extend(f"{ident}:overlapping-resources" for ident in sorted(conflicts))
    for lot, needed in quantities.items():
        known = inventory_quantities.get(lot)
        if known is None:
            unresolved.append(f"stock:{lot}")
        elif _quantity(known, allow_zero=True) < needed:
            gaps.append(f"stock:{lot}")
    confirmed = []
    for requirement in requirements:
        proof = resources.get(requirement)
        if proof is None or proof.value is None or not set(proof.refs) <= set(verified):
            unresolved.append(requirement)
        elif proof.value is False:
            gaps.append(requirement)
        else:
            confirmed.append(requirement)
    calculation = forecast(**costs) if costs is not None else None
    return {"event": event, "status": "forecast", "readiness": "limited" if gaps else "unresolved" if unresolved else "reviewable",
            "attendance": attendance, "confirmed_resources": tuple(confirmed), "missing": tuple(dict.fromkeys(gaps)),
            "unresolved": tuple(dict.fromkeys(unresolved)), "production": produced,
            "inventory_demand": {key: str(value) for key, value in quantities.items()},
            "estimated_costs": calculation}


def vendor_review(*, organizer, vendor, application, action, space, status, proof, verified=(), previous_ids=()):
    require(organizer and vendor and organizer != vendor and application and action and action not in previous_ids
            and status in {"application", "registration", "rental", "active", "settlement", "refund", "closed"},
            "invalid vendor operation")
    ready = bool(space and _evidence(proof, verified))
    return {"status": "reviewable" if ready else "unresolved", "application": application, "action": action,
            "organizer": organizer, "inventory_owner": vendor, "sales_owner": vendor,
            "payment_required": status in {"rental", "settlement", "refund"}, "committed": False}


def competition_review(registry, *, kind, criteria, organizer=None, participants=(), judges=(), start=None, end=None,
                       facilities=None, rules=None, proof=None, outcome=None, verified=()):
    require(kind in registry["competitions"] and set(criteria) <= set(registry["judging"]),
            "unknown competition or judging criterion")
    ready = bool(organizer and participants and judges and facilities and rules in verified and proof
                 and _evidence(proof, verified) and start and end and start < end)
    return {"status": "reviewable" if ready else "design", "actual_outcome": outcome if ready else None,
            "scheduled": False, "prize": None, "progression": None}


def investment_shares(contributions, *, verified, expected_owner):
    """Use completed receipts in an approved organizer view, with no cross-account inference."""
    totals = {}
    for ident, owner, copper_amount in contributions:
        require(ident not in totals and (ident, owner, expected_owner) in verified, "invalid contribution ownership or replay")
        cp(copper_amount)
        totals[ident] = copper_amount
    value = sum(totals.values())
    return {ident: str(_quantity(amount) / value) if amount > 0 and value else None for ident, amount in totals.items()}

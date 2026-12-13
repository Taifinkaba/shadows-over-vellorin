"""Read-only VLQS settlements and private shared-event reconciliation."""
from dataclasses import dataclass
from hashlib import sha256
import json

if __package__:
    from .economy import cp
    from .living_guilds import claim as guild_claim, settlement
    from .quests import live_id
    from .reconcile_events import verify_batch
    from .shared_events import validate_ledger
    from .validate import require
else:
    from economy import cp
    from living_guilds import claim as guild_claim, settlement
    from quests import live_id
    from reconcile_events import verify_batch
    from shared_events import validate_ledger
    from validate import require


@dataclass(frozen=True)
class Statement:
    quest: str
    terms: str
    gross: int
    commission: int
    expenses: int
    reimbursement: int
    payable: int
    received: int
    outstanding: int
    student_tithe: int
    net_after_costs: int
    transactions: tuple[str, ...]


def account(root, q, *, verified, costs=(), receipts=(), student_net_cp=0,
            student_eligibility_ref=None, prior=(), allocations=()):
    """Amounts are CP. Costs are (receipt, category, paid, reimbursed under terms).
    Receipts include advances and payments actually received after commission.
    Allocations are (account, CP, agreement reference) for an explicit distribution.
    """
    require(q.status == "Payment authorized" and q.approved_cp is not None
            and live_id(q.need.key), "no authorized settlement")
    seen = set()
    expenses = reimbursement = received = 0
    for ref, category, amount, refund in costs:
        require(ref and ref in verified and ref not in seen and cp(refund) <= cp(amount)
                and (not refund or category in q.terms.reimbursable), "unsupported or repeated expense")
        seen.add(ref)
        expenses += amount
        reimbursement += refund
    ids = []
    for ref, amount in receipts:
        require(ref and ref in verified and ref not in seen and cp(amount) > 0, "invalid or duplicate receipt")
        seen.add(ref)
        ids.append(ref)
        received += amount
    # Expenses are paid by participants, not a second deduction by the employer.
    quote = settlement(root, contract_id=q.need.key, institution=q.need.guild, gross_cp=q.approved_cp,
                       registered=bool(q.need.guild),
                       commission_basis_cp=(q.terms.partial_commission_basis_cp if q.partial else q.terms.commission_basis_cp),
                       reimbursement_cp=reimbursement, terms_ref=q.terms.ref, verified=verified,
                       student_net_cp=student_net_cp, student_eligibility_ref=student_eligibility_ref, prior=prior)
    payable = q.approved_cp - quote["commission_cp"] + reimbursement
    require(received <= payable and student_net_cp <= min(received, payable - reimbursement), "overpayment or unpaid student earnings")
    tithe = quote["post_payment_tithe_cp"]
    net = received - expenses - tithe
    if allocations:
        require(all(account_id and ref in verified for account_id, _, ref in allocations)
                and len({account_id for account_id, _, _ in allocations}) == len(allocations)
                and sum(cp(value) for _, value, _ in allocations) == net,
                "distribution must match actual funds and documented accounts")
    return Statement(q.need.key, q.terms.ref, q.approved_cp, quote["commission_cp"], expenses, reimbursement,
                     payable, received, payable - received, tithe, net, tuple(ids))


@dataclass(frozen=True)
class Effect:
    kind: str
    basis: str
    recipient: str
    source: str
    quantity: int = 1
    title: str | None = None
    observer: str | None = None


def check_effects(effects, *, verified, previous=(), awards=()):
    """Use owner-native award IDs, item lots and experience bases across systems."""
    used = set(previous)
    for effect in effects:
        key = (effect.kind, effect.basis, effect.recipient)
        require(effect.kind in {"xp", "benefit", "material", "item", "reputation", "relationship", "salvage"}
                and effect.basis and effect.recipient and effect.source in verified
                and type(effect.quantity) is int and effect.quantity > 0, "unverified effect")
        if effect.kind in {"salvage", "material", "item"}:
            key = ("inventory", effect.basis)
            require(effect.title in {"lawful", "agreed-transfer"} and effect in awards,
                    "custody, evidence or disputed property cannot grant title")
        elif effect.kind in {"reputation", "relationship"}:
            require(effect.observer and effect in awards, "missing observer-specific reaction")
            key += (effect.observer,)
        else:
            require(effect in awards, "missing original award authority")
        require(key not in used, "repeated quest effect")
        used.add(key)
    return frozenset(used)


PROGRESSION = {"discovery", "acceptance", "assignment", "progress", "objective", "evidence", "amend",
               "withdrawal", "failure", "expiry", "verification", "authorization", "closure", "follow-up"}
DOMAINS = {**dict.fromkeys(PROGRESSION, "quest"), "payment": "finance", "expense": "finance",
           "commission": "finance", "tithe": "finance", "item": "inventory", "material": "inventory",
           "salvage": "inventory", "xp": "character", "reputation": "relationship",
           "relationship": "relationship", "benefit": "quest"}
TRANSACTIONS = {"finance": ("financial-transaction", "financial_transaction_refs"),
                "inventory": ("inventory-transfer", "inventory_transaction_refs"),
                "relationship": ("relationship-development", "relationship_event_refs")}


def claim(quest, kind, basis, *, guild=None):
    require(live_id(quest) and kind in DOMAINS and basis, "unknown or proposed effect")
    if guild and kind in {"commission", "payment", "tithe", "acceptance", "verification"}:
        return guild_claim(kind, guild, quest)
    # The same inventory lot cannot become another grant by changing the quest or label.
    if DOMAINS[kind] == "inventory" or kind == "xp":
        identity = [DOMAINS[kind], basis]
    else:
        identity = [quest, kind, basis]
    return "quest-" + sha256(json.dumps(identity).encode()).hexdigest()


def reconcile(root, previous, current, old_file, *, authorized_play, event_id, quest, kind, basis,
              owner_path, persona, evidence, transaction=None, guild=None, allow_calendar=False):
    require(authorized_play is True and evidence, "no maintenance reconciliation")
    expected = claim(quest, kind, basis, guild=guild)
    validate_ledger(root, current, private=True)
    verify_batch(previous, current, old_file, lambda path: (root / path).read_bytes(), allow_calendar=allow_calendar)
    fresh = [e for e in current["events"][len(previous["events"]):] if e["event_id"] == event_id]
    require(len(fresh) == 1, "event must be fresh")
    event = fresh[0]
    domain = DOMAINS[kind]
    event_type, refs = TRANSACTIONS.get(domain, ("quest-progression", None))
    changes = event["state_changes"] + event["resource_changes"]
    if guild and kind in {"acceptance", "verification"}:
        event_type = "guild-activity"
        domain = "guild"
    require(event["event_type"] == event_type and quest in event["quest_refs"]
            and (not guild or guild in event["faction_refs"])
            and event["public_persona_id"] == persona and event["visibility"] == "gm-restricted"
            and event["confirmation_status"] == "confirmed"
            and event["reconciliation_status"] in {"staged", "reconciled"}
            and set(evidence) <= set(event["source_refs"])
            and any(c["domain"] == domain and c["claim_id"] == expected and c["owner_path"] == owner_path
                    for c in changes), "event disagrees with quest, evidence or owner")
    if domain == "quest":
        require(owner_path == f"entities/quests/{quest}.md", "wrong quest owner")
    if refs:
        require(transaction and {"path": owner_path, "id": transaction} in event[refs],
                "missing owner transaction")

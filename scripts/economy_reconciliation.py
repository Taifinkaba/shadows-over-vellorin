"""Stage completed economic movements without altering any ledger."""
from dataclasses import dataclass, replace
from fractions import Fraction
import json

if __package__:
    from .economy import check, cp
    from .shared_events import validate_ledger
    from .reconcile_events import verify_batch
    from .agency import tick
else:
    from economy import check, cp
    from shared_events import validate_ledger
    from reconcile_events import verify_batch
    from agency import tick


@dataclass(frozen=True)
class Account:
    account_id: str
    owner_id: str
    currency: str
    balance: int | None
    restricted: int | None = None

    @property
    def available(self):
        if self.balance is None or self.restricted is None:
            return None
        return self.balance - self.restricted


@dataclass(frozen=True)
class Movement:
    source: str | None
    destination: str | None
    currency: str
    amount: int
    category: str
    obligation_ref: str | None = None


@dataclass(frozen=True)
class Receipt:
    transaction_id: str
    event_id: str
    sequence: int
    timestamp: tuple
    rule_refs: tuple
    counterparty: str
    movements: tuple
    before: tuple
    after: tuple


@dataclass(frozen=True)
class Book:
    accounts: tuple
    receipts: tuple = ()


INCOME = {"sale", "purchase", "quest-reward", "reward-advance", "wage", "commission", "rent", "service-fee",
          "business-revenue", "salvage-proceeds", "interest"}
EXPENSE = {"purchase", "operating-expense", "tax", "toll", "wage", "commission", "rent", "service-fee", "interest"}
NEUTRAL = {"transfer", "loan-principal", "principal-repayment", "bank-deposit", "bank-withdrawal",
           "escrow-deposit", "escrow-release", "security-deposit", "refund", "currency-exchange", "capital-expenditure",
           "investment", "dividend", "gift", "donation", "reimbursement", "compensation", "correction"}
TERMS = {"loan-principal", "principal-repayment", "interest", "escrow-deposit", "escrow-release", "reward-advance",
         "security-deposit", "refund", "reimbursement", "correction"}


def stage(book, *, transaction_id, event_id, sequence, timestamp, movements, rule_refs, counterparty, context):
    """Use adjudicated evidence, including an exact payment and reachable accounts."""
    check(context["authorized_play"] and context["completed"], "payment requires completed authorized play")
    check(transaction_id and event_id and type(sequence) is int and sequence > 0 and tick(timestamp) is not None,
          "payment needs a stable identity, sequence and exact time")
    check(counterparty in context["counterparties"] and rule_refs and set(rule_refs) <= set(context["evidence"]),
          "unverified counterparty or source")
    check(all(old.transaction_id != transaction_id and old.event_id != event_id for old in book.receipts),
          "duplicate payment")
    accounts = {account.account_id: account for account in book.accounts}
    check(len(accounts) == len(book.accounts) and movements, "missing movements or duplicated accounts")
    movements = tuple(movements)
    check(movements and len(set(movements)) == len(movements), "duplicated or empty movement")
    exchange = tuple(m for m in movements if m.category == "currency-exchange")
    if exchange:
        check(len(exchange) == 2 and exchange[0].currency != exchange[1].currency
              and isinstance(context.get("exchange_rate"), Fraction) and context["exchange_rate"] > 0
              and exchange[0].amount * context["exchange_rate"] == exchange[1].amount,
              "exchange requires two currency legs and an exact agreed rate")
    for leg in movements:
        cp(leg.amount)
        check(leg.amount > 0 and leg.source != leg.destination and (leg.source or leg.destination), "invalid movement")
        check(leg.category in INCOME | EXPENSE | NEUTRAL, "unknown payment classification")
        check(leg.category not in TERMS or leg.obligation_ref is not None and leg.obligation_ref in context.get("terms", ()),
              "missing confirmed agreement or release conditions")
        if leg.category == "salvage-proceeds":
            check(context.get("sale_verified") and context.get("disposal_authorized"), "salvage requires an authorized sale")
        if leg.category == "purchase":
            check(context.get("sale_verified"), "purchase requires seller, stock and final price evidence")
        for account_id, direction in ((leg.source, -1), (leg.destination, 1)):
            if account_id is None:
                continue
            check(account_id in accounts and (account_id, direction) in context["access"], "inaccessible account")
            account = accounts[account_id]
            check(context.get("verified_owners", {}).get(account_id) == account.owner_id, "account owner mismatch")
            check(account.currency == leg.currency and account.available is not None, "unknown balance or wrong currency")
            cp(account.balance)
            cp(account.restricted)
            check(account.available >= 0, "invalid restriction")
            change = direction * leg.amount
            outgoing_restricted = leg.category == "escrow-release" and direction < 0
            incoming_restricted = leg.category in {"escrow-deposit", "security-deposit"} and direction > 0
            check(direction > 0 or leg.amount <= (account.restricted if outgoing_restricted else account.available),
                  "insufficient accessible funds")
            restricted = account.restricted + (change if outgoing_restricted or incoming_restricted else 0)
            accounts[account_id] = replace(account, balance=account.balance + change, restricted=restricted)
    return Receipt(transaction_id, event_id, sequence, (timestamp["year"], timestamp["day"], timestamp["time"]),
                   tuple(rule_refs), counterparty, movements, book.accounts, tuple(accounts.values()))


def apply(book, receipt):
    check(book.accounts == receipt.before, "stale account balances")
    check(all(old.transaction_id != receipt.transaction_id and old.event_id != receipt.event_id
              for old in book.receipts), "duplicate payment")
    check(not book.receipts or (book.receipts[-1].sequence < receipt.sequence
              and book.receipts[-1].timestamp <= receipt.timestamp), "payments must follow chronology")
    return replace(book, accounts=receipt.after, receipts=(*book.receipts, receipt))


def reconcile(root, book, receipt, ledger, *, previous, old_file, allow_calendar=False):
    """Check a complete staged bundle and prevent replay of a previously posted owner entry."""
    validate_ledger(root, ledger, private=True)
    verify_batch(previous, ledger, old_file, lambda path: (root / path).read_bytes(), allow_calendar=allow_calendar)
    events = [event for event in ledger["events"] if event["event_id"] == receipt.event_id]
    check(len(events) == 1, "payment requires a unique shared event")
    event = events[0]
    stamp = tuple(event[k] for k in ("campaign_year", "campaign_day", "campaign_time"))
    check(event["event_type"] == "financial-transaction" and event["visibility"] != "public"
          and event["confirmation_status"] == "confirmed"
          and event["reconciliation_status"] in {"staged", "reconciled"}
          and event["chronological_sequence"] == receipt.sequence and stamp == receipt.timestamp
          and receipt.transaction_id in {ref["id"] for ref in event["financial_transaction_refs"]}
          and all(any(change["domain"] == "finance" and change["owner_path"] == ref["path"]
                      for change in (*event["state_changes"], *event["resource_changes"]))
                  for ref in event["financial_transaction_refs"])
          and set(receipt.rule_refs) <= set(event["source_refs"]), "receipt disagrees with financial event")
    for ref in event["financial_transaction_refs"]:
        prior = json.loads(old_file(ref["path"]))
        check(all(row.get("id") != ref["id"] for group in prior.values() if isinstance(group, list)
                  for row in group if isinstance(row, dict)), "payment already posted by its financial owner")
    return apply(book, receipt)


def cash_report(book, account_id):
    account = next((a for a in book.accounts if a.account_id == account_id), None)
    check(account is not None, "unknown report account")
    totals = dict(inflow=0, outflow=0, realized_income=0, realized_expense=0)
    for receipt in book.receipts:
        for leg in receipt.movements:
            if leg.destination == account_id:
                totals["inflow"] += leg.amount
                if leg.category in INCOME:
                    totals["realized_income"] += leg.amount
            if leg.source == account_id:
                totals["outflow"] += leg.amount
                if leg.category in EXPENSE:
                    totals["realized_expense"] += leg.amount
    return {**totals, "currency": account.currency, "balance": account.balance,
            "available": account.available, "restricted": account.restricted}


def quest_report(*, promised, advances, settlements, expenses, commission, salvage=0):
    """Final settlements must exclude the portion of the promise already advanced."""
    cp(promised, nullable=True)
    for value in (advances, settlements, expenses, commission, salvage):
        cp(value)
    received = advances + settlements
    check(promised is None or received <= promised, "advance duplicated or reward exceeds verified agreement")
    return dict(received=received, unpaid=None if promised is None else promised - received,
                net_realized=received + salvage - expenses - commission)


def independently_due(before, after, *, agency_inputs, financial_terms, activity_evidence):
    """Time and a VLAS transition permit review, never an automatic posting."""
    if __package__:
        from .agency import transition
    else:
        from agency import transition
    check(financial_terms and activity_evidence, "independent operation requires terms and actual opportunity")
    return transition(before, after, **agency_inputs)


@dataclass(frozen=True)
class Obligation:
    obligation_id: str
    creditor: str
    debtor: str
    currency: str
    amount: int | None
    due_at: tuple | None
    status: str
    paid: int = 0


def obligation_view(obligation, *, as_of):
    """Derive a review status without collecting, compounding or defaulting."""
    cp(obligation.amount, nullable=True)
    cp(obligation.paid)
    outstanding = None if obligation.amount is None else obligation.amount - obligation.paid
    check(outstanding is None or outstanding >= 0, "payments exceed obligation")
    now = tick(dict(zip(("year", "day", "time"), as_of)))
    due = None if obligation.due_at is None else tick(dict(zip(("year", "day", "time"), obligation.due_at)))
    status = obligation.status
    if status in {"agreed", "due", "partially-paid", "overdue"}:
        if outstanding == 0:
            status = "paid"
        elif now is not None and due is not None and now > due:
            status = "overdue"
        elif obligation.paid:
            status = "partially-paid"
        elif now is not None and now == due:
            status = "due"
    return {"status": status, "outstanding": outstanding, "currency": obligation.currency}


def negotiation_quote(decision, *, actor, agency_inputs, quoted_amount=None):
    """Validate an independent quote or refusal without booking cash or trust."""
    if __package__:
        from .agency import validate_decision
    else:
        from agency import validate_decision
    validate_decision(decision, actor=actor, **agency_inputs)
    choice = decision["choice"]
    check(choice in {"cooperate", "negotiate", "refuse", "withdraw"}, "unsupported negotiation decision")
    check((choice in {"refuse", "withdraw"}) == (quoted_amount is None), "quote disagrees with merchant decision")
    return {"decision": choice, "quoted_amount": cp(quoted_amount, nullable=True)}


def succession_review(evidence_status, *, death_ref, succession_authority, custody_refs=()):
    """Return a reviewable estate link while leaving payments and legal title to owners."""
    check(evidence_status == "confirmed-dead" and death_ref and succession_authority,
          "succession requires confirmed death and competent authority")
    return {"death_ref": death_ref, "authority": succession_authority, "custody_refs": tuple(custody_refs)}

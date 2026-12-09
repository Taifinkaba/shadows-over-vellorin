"""Sourced handling reviews and atomic links to canonical owner files."""
from dataclasses import dataclass
from hashlib import sha256
import json

if __package__:
    from .agency import tick
    from .inventory import apply, measured
    from .reconcile_events import verify_batch
    from .shared_events import validate_ledger
    from .validate import require
else:
    from agency import tick
    from inventory import apply, measured
    from reconcile_events import verify_batch
    from shared_events import validate_ledger
    from validate import require


@dataclass(frozen=True)
class ManifestLine:
    item_id: str
    owner: str | None
    unit: str
    loaded: int | None
    delivered: int | None
    lost: int | None
    custody: str | None


def manifest_status(lines, item_refs):
    """Summarize cargo without changing title or treating unknowns as delivered."""
    require(lines and len({line.item_id for line in lines}) == len(lines), "empty or duplicate manifest")
    result = {}
    for line in lines:
        require(line.item_id in item_refs and line.unit == item_refs[line.item_id].unit
                and line.owner == item_refs[line.item_id].owner, "manifest disagrees with cargo owner or unit")
        amounts = (line.loaded, line.delivered, line.lost)
        require(all(q is None or measured(q) for q in amounts), "invalid manifest quantity")
        if line.loaded is None:
            result[line.item_id] = None
            continue
        known_out = sum(q for q in amounts[1:] if q is not None)
        require(known_out <= line.loaded, "manifest dispatch exceeds loaded cargo")
        result[line.item_id] = None if None in amounts else line.loaded - known_out
    return result


def preservation_review(acquired, as_of, *, source_rule=None, threshold_minutes=None,
                        verified_rules=(), verified_environment=False):
    """Return an evaluation prompt. Spoilage requires an actual resolved condition event."""
    start, now = tick(acquired), tick(as_of)
    if start is None or now is None:
        return "elapsed-time-unknown"
    require(now >= start, "preservation review precedes acquisition")
    if source_rule is None or source_rule not in verified_rules or not verified_environment:
        return "conditions-unverified"
    require(type(threshold_minutes) is int and threshold_minutes > 0, "unverified preservation interval")
    return "review-due" if now - start >= threshold_minutes else "review-pending"


def succession_review(*, death_ref, evidence_status, custody_evidence):
    require(evidence_status == "confirmed-dead" and death_ref, "custody review requires confirmed mortality")
    return {"death_ref": death_ref, "custody_evidence": tuple(custody_evidence)}


def reconcile_inventory(root, inventory, receipt, candidate, *, previous, old_file, allow_calendar=False):
    validate_ledger(root, candidate, private=True)
    verify_batch(previous, candidate, old_file, lambda path: (root / path).read_bytes(),
                 allow_calendar=allow_calendar)
    matching = [event for event in candidate["events"] if event["event_id"] == receipt.event_id]
    require(len(matching) == 1, "inventory receipt requires a unique shared event")
    event = matching[0]
    stamp = tuple(event[key] for key in ("campaign_year", "campaign_day", "campaign_time"))
    require(event["reconciliation_status"] in {"staged", "reconciled"}
            and event["chronological_sequence"] == receipt.sequence and stamp == receipt.timestamp
            and event["visibility"] != "public" and set(receipt.evidence) <= set(event["source_refs"]),
            "shared event disagrees with inventory receipt")
    require(set(receipt.financial_ids) == {ref["id"] for ref in event["financial_transaction_refs"]},
            "inventory payment links disagree with shared event")
    changes = (*event["state_changes"], *event["resource_changes"])
    if receipt.financial_ids:
        require(all(any(c["domain"] == "finance" and c["owner_path"] == ref["path"] for c in changes)
                    for ref in event["financial_transaction_refs"]), "missing matching finance owner changes")
    for ref in event["financial_transaction_refs"]:
        previous_finance = json.loads(old_file(ref["path"]))
        require(all(row.get("id") != ref["id"] for group in previous_finance.values() if isinstance(group, list)
                    for row in group if isinstance(row, dict)), "payment previously applied")
    refs = event["inventory_transaction_refs"]
    require([ref["id"] for ref in refs].count(receipt.inventory_id) == 1, "inventory owner receipt missing")
    for ref in refs:
        path = ref["path"]
        opening = old_file(path)
        anchor = f'<!-- inventory-transaction: {ref["id"]} -->'.encode()
        closing = (root / path).read_bytes()
        require(opening is not None and anchor not in opening and closing.splitlines().count(anchor) == 1
                and any(c["domain"] == "inventory" and c["owner_path"] == path
                        and c["after_sha256"] == sha256(closing).hexdigest() for c in changes),
                "inventory owner has missing, duplicated or previously reconciled receipt")
    return apply(inventory, receipt)

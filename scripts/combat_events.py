"""Link combat receipts to PR 1 staged events before committing owner changes."""
from dataclasses import asdict

if __package__:
    from .combat_resolution import apply_receipt
    from .shared_events import validate_ledger
    from .validate import require
else:
    from combat_resolution import apply_receipt
    from shared_events import validate_ledger
    from validate import require


def reconcile_receipt(root, encounter, receipt, ledger, *, private=False):
    """Validate a complete session ledger and return the next snapshot and durable event link."""
    validate_ledger(root, ledger, private=private)
    events = [e for e in ledger["events"] if e["event_id"] == receipt.event_id]
    require(len(events) == 1, "combat receipt requires a unique shared event")
    event = events[0]
    require(event["originating_system"] == "combat" and event["confirmation_status"] == "confirmed"
            and event["reconciliation_status"] in {"staged", "reconciled"}
            and event["chronological_sequence"] == receipt.sequence
            and receipt.actor_id in event["actor_ids"] and receipt.target_id in event["affected_entity_ids"]
            and set(receipt.rule_refs) <= set(event["source_refs"]), "receipt disagrees with shared combat event")
    require(event["event_type"] in {"combat", "injury", "death"}, "unexpected shared combat event type")
    owners = (*event["state_changes"], *event["resource_changes"])
    require(any(change["domain"] == "combat" for change in owners), "receipt lacks a combat owner change")
    require(event["visibility"] != "public" or (receipt.before.hp is None and receipt.after.hp is None
            and not receipt.pools_before and not receipt.pools_after and not receipt.after.injuries),
            "detailed combat receipt requires restricted visibility")
    snapshot = apply_receipt(encounter, receipt)
    link = asdict(receipt)
    return snapshot, {**link, "schema_version": 1, "encounter_id": encounter.encounter_id,
                      "shared_event_ref": event["event_id"], "visibility": event["visibility"],
                      "campaign_timestamp": {k: event[k] for k in ("campaign_year", "campaign_day", "campaign_time")}}

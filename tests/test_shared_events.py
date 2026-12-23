"""Shared event contracts and preservation at the campaign boundary."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.session_bridge import finance_checkpoint
from scripts.migrate_shared_events import export, historical_event, historical_references
from scripts.reconcile_events import CHECKPOINT, verify_batch
from scripts.shared_events import REGISTRY, public_context, validate_ledger
from scripts.validate import read_json

ROOT = Path(__file__).resolve().parents[1]
QUEST = "entities/quests/bg-ct-862-105-001.md"
ITEM = "entities/mechanics/seven-bells-inventory.md"
SOURCE = "changes/chronicles/year862-days062-117-mind-behind-the-mask.md"


def ledger(*events):
    return {"schema_version": 1, "events": list(events)}


def event(ident="example", **overrides):
    row = historical_event(ident, "quest-progression", "quest", SOURCE, year=862, day=277, time="16:30")
    row.update(visibility="public", **overrides)
    return row


def live(ident, claim, *, owner=QUEST, domain="quest", seq=1):
    return event(ident, reconciliation_status="reconciled", chronological_sequence=seq, session_id="session-fixture",
                 state_changes=[{"domain": domain, "claim_id": claim, "owner_path": owner,
                                 "before_sha256": sha256(b"before").hexdigest(), "after_sha256": sha256(b"after").hexdigest()}])


class SharedEventTests(unittest.TestCase):
    def test_checkpoint_reference_preserves_authoritative_time(self):
        registry = validate_ledger(ROOT, committed=True)
        checkpoint = read_json(ROOT / CHECKPOINT)
        self.assertEqual(finance_checkpoint(ROOT, checkpoint)["date"],
                         read_json(ROOT / "state/finance-ledger.json")["as_of"]["date"])
        row = registry["events"][0]
        self.assertEqual(row["reconciliation_status"], "historical-reference")
        self.assertEqual((row["campaign_year"], row["campaign_day"], row["campaign_time"]), (862, 117, "21:00"))
        self.assertEqual(row["resource_changes"], [])

    def test_duplicate_id_and_reference_integrity(self):
        with self.assertRaisesRegex(ValueError, "duplicate event ID"):
            validate_ledger(ROOT, ledger(event(), event()))
        for overrides in ({"actor_ids": ["missing-owner"]}, {"related_event_ids": ["missing-event"]},
                          {"quest_refs": ["caelthorne"]}, {"location_id": "garrun-flintbeard"}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                validate_ledger(ROOT, ledger(event(**overrides)))

    def test_simultaneous_and_unknown_time_and_bad_order(self):
        rows = [event(f"ev-{i}", chronological_sequence=i, session_id="session-fixture") for i in (1, 2)]
        self.assertEqual(validate_ledger(ROOT, ledger(*rows))["events"], rows)
        rows[1]["campaign_time"] = None
        self.assertIsNone(validate_ledger(ROOT, ledger(*rows))["events"][1]["campaign_time"])
        rows[1]["campaign_time"] = "15:00"
        with self.assertRaisesRegex(ValueError, "backward"):
            validate_ledger(ROOT, ledger(*rows))
        rows[1]["chronological_sequence"] = 1
        with self.assertRaisesRegex(ValueError, "sequence"):
            validate_ledger(ROOT, ledger(*rows))

    def test_history_and_corrections_cannot_apply_effects(self):
        row = live("old", "single-reward")
        row["reconciliation_status"] = "historical-reference"
        with self.assertRaisesRegex(ValueError, "cannot apply effects"):
            validate_ledger(ROOT, ledger(row))
        original = event("original")
        corrected = event("correction", event_type="administrative-correction",
                          correction_of="original", correction_note="Clarified the recorded reference.")
        validate_ledger(ROOT, ledger(original, corrected))
        corrected["campaign_time"] = "16:31"
        with self.assertRaisesRegex(ValueError, "correction"):
            validate_ledger(ROOT, ledger(original, corrected))

    def test_replay_rewards_and_inventory_claims_rejected(self):
        for domain, owner in (("quest", QUEST), ("inventory", ITEM), ("combat", CHECKPOINT)):
            a = live("first", "one-application", domain=domain, owner=owner)
            b = live("retry", "one-application", domain=domain, owner=owner, seq=2)
            with self.subTest(domain=domain), self.assertRaisesRegex(ValueError, "duplicate transaction or effect"):
                validate_ledger(ROOT, ledger(a, b))
        staged = live("draft", "reward")
        staged["reconciliation_status"] = "staged"
        with self.assertRaisesRegex(ValueError, "cannot ship"):
            validate_ledger(ROOT, ledger(staged), committed=True)

    def test_private_persona_and_observer_filtering(self):
        event_row = event("private-sensitive-identity", public_persona_id="duskiel")
        event_row.update(visibility="identity-restricted", actor_ids=["theron-ashvale"],
                         audience=[{"observer_id": "garrun-flintbeard", "persona_id": "duskiel", "source_ref": SOURCE}])
        with self.assertRaisesRegex(ValueError, "private store"):
            validate_ledger(ROOT, ledger(event_row))
        parsed = validate_ledger(ROOT, ledger(event_row), private=True)
        self.assertEqual(public_context(parsed, observer="garrun-flintbeard", persona="venom"), [])
        self.assertEqual(public_context(parsed, observer="elira-dawnpetal", persona="duskiel"), [])
        visible = public_context(parsed, observer="garrun-flintbeard", persona="duskiel")
        self.assertEqual(len(visible), 1)
        self.assertNotIn("theron-ashvale", str(visible))
        self.assertNotIn("private-sensitive-identity", str(visible))
        event_row.update(visibility="public", audience=[])
        with self.assertRaisesRegex(ValueError, "private store"):
            validate_ledger(ROOT, ledger(event_row), private=True)

    def test_migration_resolves_owners_and_preserves_postings_and_transfers(self):
        finance = ROOT / "state/finance-ledger.json"
        before = finance.read_bytes()
        actual = json.loads(before)
        self.assertEqual(actual["currency"], {"unit": "cp", "cp_per_gp": 100, "cp_per_sp": 10})
        self.assertTrue(actual["year860_internal_transfers"])
        migrated = historical_references(ROOT)
        self.assertEqual(len(migrated["events"]), 85)
        self.assertEqual(sum(len(e["relationship_event_refs"]) for e in migrated["events"]), 29)
        self.assertEqual(sum(e["confirmation_status"] == "reported" for e in migrated["events"]), 17)
        self.assertTrue(any(e["campaign_day"] is None for e in migrated["events"]))
        self.assertFalse(any(e["resource_changes"] or e["state_changes"] for e in migrated["events"]))
        financial = next(e for e in migrated["events"] if e["financial_transaction_refs"])
        duplicate = deepcopy(financial)
        duplicate["event_id"] = "retry"
        with self.assertRaisesRegex(ValueError, "duplicate transaction"):
            validate_ledger(ROOT, ledger(financial, duplicate), private=True)
        duplicate["financial_transaction_refs"][0]["id"] = "unknown-id"
        with self.assertRaisesRegex(ValueError, "unknown transaction"):
            validate_ledger(ROOT, ledger(duplicate), private=True)
        with TemporaryDirectory() as working:
            path = Path(working) / "private.json"
            self.assertEqual(export(ROOT, path), 85)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(FileExistsError):
                export(ROOT, path)
        with self.assertRaises(ValueError):
            export(ROOT, ROOT / REGISTRY)
        self.assertEqual(finance.read_bytes(), before)

    def test_atomic_verification_and_checkpoint_guard(self):
        row = live("atomic", "reward")
        second = live("parallel", "independent-asset", owner=ITEM, domain="inventory", seq=2)
        checkpoint = (ROOT / CHECKPOINT).read_bytes()
        snapshot = json.loads(checkpoint)
        day = int(snapshot["date"].rsplit(" ", 1)[1])
        for fixture_event in (row, second):
            fixture_event.update(campaign_day=day, campaign_time=snapshot["time"])
        base = {QUEST: b"before", ITEM: b"before", CHECKPOINT: checkpoint}
        complete = {QUEST: b"after", ITEM: b"after", CHECKPOINT: checkpoint}
        self.assertEqual(verify_batch(ledger(), ledger(row, second), base.get, complete.get), 2)
        prior_play = deepcopy(row)
        prior_play["campaign_day"] = 116
        with self.assertRaisesRegex(ValueError, "historical gameplay"):
            verify_batch(ledger(), ledger(prior_play), base.get, complete.get)
        complete[ITEM] = b"before"
        with self.assertRaisesRegex(ValueError, "partially applied"):
            verify_batch(ledger(), ledger(row, second), base.get, complete.get)
        with self.assertRaisesRegex(ValueError, "immutable"):
            verify_batch(ledger(row), ledger(second), base.get, complete.get)
        hour, minute = map(int, snapshot["time"].split(":"))
        minute_after = hour * 60 + minute + 1
        later = f"{minute_after // 60:02d}:{minute_after % 60:02d}"
        snapshot["time"] = later
        complete[CHECKPOINT] = json.dumps(snapshot).encode()
        with self.assertRaisesRegex(ValueError, "unauthorized"):
            verify_batch(ledger(), ledger(row), base.get, complete.get)
        future = live("future", "forward")
        future.update(campaign_day=day, campaign_time=later)
        with self.assertRaisesRegex(ValueError, "later than"):
            validate_ledger(ROOT, ledger(future))

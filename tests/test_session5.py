"""The reported close must not turn missing Session V receipts into current values."""
from pathlib import Path
import unittest

from scripts.living_world_context import continuation_sheet, domain_context, essential_context
from scripts.session5 import OPENING, validate_checkpoint
from scripts.shared_events import validate_ledger
from scripts.validate import read_json, validate_finance_ledger

ROOT = Path(__file__).resolve().parents[1]


class SessionVTests(unittest.TestCase):
    def test_close_adopts_supported_readings_with_no_recovery(self):
        checkpoint = read_json(ROOT / "state/checkpoint.json")
        validate_checkpoint(ROOT, checkpoint)
        self.assertEqual((checkpoint["date"], checkpoint["time"], checkpoint["status"]),
                         ("Year 862 Day 302", "15:45", "ENDED"))
        self.assertEqual([checkpoint["theron"][key] for key in ("level", "int", "unspent_attributes")],
                         [17, 35, 0])
        self.assertIsNone(checkpoint["theron"]["mp"])
        self.assertEqual(checkpoint["theron"]["mp_max"], 7206)

        player = essential_context(ROOT, scope="player")
        self.assertEqual(player["calendar"]["date_label"], "Harvestfall 29, Year 862")
        self.assertEqual(player["calendar"]["weekday"], "Monday")
        self.assertIsNone(player["character"]["mp"])
        self.assertIn("MP unknown/7,206", continuation_sheet(ROOT))
        self.assertNotIn("Charcoal burner", str(essential_context(ROOT, scope="public")))

    def test_unreconciled_postings_stay_with_the_prior_ledger(self):
        checkpoint = read_json(ROOT / "state/checkpoint.json")
        ledger = read_json(ROOT / "state/finance-ledger.json")
        opening = read_json(ROOT / OPENING)
        validate_finance_ledger(ROOT, checkpoint)
        self.assertEqual(ledger["as_of"]["date"], opening["date"])
        view = domain_context(ROOT, "finances", scope="gm")["value"]
        self.assertIsNone(view["earned_purse_cp"])
        self.assertIsNone(view["emergency_reserve_cp"])
        self.assertEqual(view["accounts_as_of"], opening["date"])
        events = validate_ledger(ROOT, committed=True)["events"]
        [close] = [event for event in events if event["session_id"] == "session-5"]
        self.assertEqual(close["event_type"], "calendar-progression")
        self.assertEqual((close["campaign_day"], close["campaign_time"]), (302, "15:45"))
        self.assertEqual(close["financial_transaction_refs"], [])
        self.assertEqual(close["inventory_transaction_refs"], [])
        self.assertEqual(close["resource_changes"], [])
        self.assertEqual(close["actor_ids"], [])

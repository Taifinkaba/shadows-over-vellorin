"""The reported close must not turn missing Session V receipts into current values."""
from pathlib import Path
import unittest

from scripts.campaign_calendar import checkpoint_view
from scripts.session5 import OPENING, validate_historical_close_readings
from scripts.session6 import historical_finance_view
from scripts.shared_events import validate_ledger
from scripts.validate import read_json, validate_finance_ledger_at_session4

ROOT = Path(__file__).resolve().parents[1]


class SessionVTests(unittest.TestCase):
    def test_close_adopts_supported_readings_with_no_recovery(self):
        checkpoint = read_json(ROOT / "archive/checkpoints/year862-day302.json")
        validate_historical_close_readings(ROOT, checkpoint)
        self.assertEqual((checkpoint["date"], checkpoint["time"], checkpoint["status"]),
                         ("Year 862 Day 302", "15:45", "ENDED"))
        self.assertEqual([checkpoint["theron"][key] for key in ("level", "int", "unspent_attributes")],
                         [17, 35, 0])
        self.assertIsNone(checkpoint["theron"]["mp"])
        self.assertEqual(checkpoint["theron"]["mp_max"], 7206)

        calendar = checkpoint_view(checkpoint)
        self.assertEqual(calendar["date_label"], "Harvestfall 29, Year 862")
        self.assertEqual(calendar["weekday"], "Monday")

    def test_unreconciled_postings_stay_with_the_prior_ledger(self):
        ledger = historical_finance_view(read_json(ROOT / "state/finance-ledger.json"))
        opening = read_json(ROOT / OPENING)
        validate_finance_ledger_at_session4(ROOT, opening, ledger)
        self.assertEqual(ledger["as_of"]["date"], opening["date"])
        bard = read_json(ROOT / "archive/checkpoints/year862-day302.json")["provenance"]["wandering_bard"]
        self.assertIsNone(bard["earned_purse_cp"])
        self.assertIsNone(bard["emergency_reserve_cp"])
        events = validate_ledger(ROOT, committed=True)["events"]
        [close] = [event for event in events if event["session_id"] == "session-5"]
        self.assertEqual(close["event_type"], "calendar-progression")
        self.assertEqual((close["campaign_day"], close["campaign_time"]), (302, "15:45"))
        self.assertEqual(close["financial_transaction_refs"], [])
        self.assertEqual(close["inventory_transaction_refs"], [])
        self.assertEqual(close["resource_changes"], [])
        self.assertEqual(close["actor_ids"], [])

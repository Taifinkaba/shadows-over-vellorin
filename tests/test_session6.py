"""Check the Session VI ending through the current campaign and finance readers."""
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.living_world_context import continuation_sheet, domain_context, essential_context
from scripts.session6 import validate_checkpoint
from scripts.shared_events import validate_ledger
from scripts.validate import read_json, validate_finance_ledger

ROOT = Path(__file__).resolve().parents[1]


class SessionVITests(unittest.TestCase):
    def test_player_view_keeps_the_played_endpoint_and_pending_operation(self):
        checkpoint = read_json(ROOT / "archive/checkpoints/year862-day318.json")
        validate_checkpoint(ROOT, checkpoint)
        with patch("scripts.living_world_context.CHECKPOINT", "archive/checkpoints/year862-day318.json"):
            player = essential_context(ROOT, scope="player")
            sheet = continuation_sheet(ROOT)
        self.assertEqual(player["persona"], "Venom")
        self.assertEqual(player["character"]["mp"], 7026)
        self.assertEqual(player["character"]["equipped_defense"], 78)
        self.assertEqual(player["scene"]["time"], "17:00")
        self.assertEqual(player["choices"], [])
        self.assertIn("Session VII continuation", sheet)
        self.assertIn("Operation Forbidden Ascension", sheet)
        self.assertEqual(essential_context(ROOT, scope="public"), {"scope": "public"})

    def test_cash_advance_and_receivable_stay_separate(self):
        checkpoint = read_json(ROOT / "archive/checkpoints/year862-day318.json")
        validate_finance_ledger(ROOT, checkpoint)
        with patch("scripts.living_world_context.CHECKPOINT", "archive/checkpoints/year862-day318.json"):
            finance = domain_context(ROOT, "finances", scope="player")["value"]
        self.assertIsNone(finance["opening_cp"])
        self.assertIsNone(finance["closing_cp"])
        self.assertEqual(finance["provisional_net_excluding_advance_cp"], 19670)
        self.assertEqual(finance["conditional_advance_cp"], 50000)
        self.assertEqual(finance["intact_delivery_receivable_cp"], 125000)
        events = validate_ledger(ROOT, committed=True)["events"]
        [close] = [row for row in events if row["session_id"] == "session-6"]
        self.assertEqual(close["event_type"], "calendar-progression")
        self.assertEqual((close["campaign_day"], close["campaign_time"]), (318, "17:00"))
        self.assertEqual(close["financial_transaction_refs"], [])

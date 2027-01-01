"""Guard the year-end boundary across the checkpoint, journal and equipment readers."""
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.living_world_context import continuation_sheet, domain_context, essential_context
from scripts.quest_context import references
from scripts.validate import read_json

ROOT = Path(__file__).resolve().parents[1]


class SessionVIIEndTests(unittest.TestCase):
    @patch("scripts.living_world_context.CHECKPOINT", "archive/checkpoints/year862-day365.json")
    def test_next_session_starts_before_the_first_freight_deadline(self):
        sheet = continuation_sheet(ROOT)
        self.assertIn("Session VIII continuation", sheet)
        self.assertIn("06:00 pottery freight", sheet)
        view = essential_context(ROOT, scope="player")
        self.assertEqual((view["persona"], view["scene"]["date"], view["scene"]["time"]),
                         ("Duskiel", "Year 862 Day 365", "23:00"))
        equipment = view["equipment_context"]
        self.assertEqual(equipment["defense"]["reported_equipped"], 90)
        self.assertIsNone(equipment["defense"]["derived_equipped"])
        self.assertEqual(equipment["worn"], [])
        record = next(row for row in equipment["last_recorded"] if row["id"] == "last-encore")
        self.assertEqual(record["condition"]["integrity"], 100)
        self.assertEqual(essential_context(ROOT, scope="public"), {"scope": "public"})

    def test_settled_commission_and_future_freight_remain_distinct(self):
        [relic] = references(ROOT, "forbidden-relic")
        self.assertEqual(relic.status, "Closed")
        accounts = read_json(ROOT / "state/finance-ledger.json")
        settlement = accounts["session7_settlements"]["forbidden_relic"]
        self.assertEqual(settlement["outstanding_cp"], 0)
        self.assertEqual(settlement["total_paid_cp"] - settlement["delivery_cp"], 50000)
        close = read_json(ROOT / "state/checkpoint.json")["provenance"]["session7"]
        self.assertEqual([(job["year"], job["day"], job["time"]) for job in close["next_freight"]],
                         [(863, 1, "06:00"), (863, 2, "08:00")])
        self.assertFalse(close["rest_completed"])
        self.assertIn("private", domain_context(ROOT, "finances", scope="player")["value"]["settlement"])

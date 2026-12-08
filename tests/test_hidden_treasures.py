"""Check the account and species boundaries introduced by the Day 61 adoption."""

from pathlib import Path
import json
import re
import unittest

from scripts.session_hidden_treasures import validate_finances
from scripts.validate import ValidationError, read_json


ROOT = Path(__file__).resolve().parents[1]


class HiddenTreasuresTests(unittest.TestCase):
    def test_personal_receipt_cannot_be_posted_to_domestic_cash(self):
        state = read_json(ROOT / "archive/checkpoints/year862-day61.json")
        ledger = read_json(ROOT / "archive/checkpoints/year862-day61-finance-ledger.json")
        event = next(row for row in ledger["transactions"] if row["id"] == "y862-wg-ct-862-058-001-share")
        event["account_id"] = "ashvale-domestic"
        with self.assertRaisesRegex(ValidationError, "purse transaction scope"):
            validate_finances(ROOT, state, ledger)

    def test_confirmed_ancestry_can_have_unassessed_abilities(self):
        path = ROOT / "entities/mechanics/species-and-lineage-registry.md"
        payload = re.search(r"```json\n(.*?)\n```", path.read_text(), re.S)
        lineages = {row["id"]: row for row in json.loads(payload[1])["lineages"]}
        firbolg = lineages["firbolg"]
        self.assertEqual(firbolg["canon_existence"], "confirmed")
        self.assertEqual(firbolg["anatomy_completeness"], "partial")
        self.assertEqual(firbolg["ability_completeness"], "unknown")
        self.assertEqual(firbolg["mechanics_certification"], "not-certified")
        self.assertIn("elira-dawnpetal", firbolg["character_refs"])
        self.assertEqual(lineages["aarakocra"]["canon_existence"], "proposed")
        self.assertIsNone(lineages["aarakocra"]["innate_traits"])

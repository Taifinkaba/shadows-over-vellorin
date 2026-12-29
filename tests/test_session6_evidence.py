"""The recovery adopts historical evidence without replaying the campaign."""
from hashlib import sha256
from pathlib import Path
import re
import unittest

from scripts.character_context import read_sheet
from scripts.culinary_system import culinary_context
from scripts.session6 import EVIDENCE
from scripts.validate import read_json, validate_finance_ledger

ROOT = Path(__file__).resolve().parents[1]


class SessionVIEvidenceTests(unittest.TestCase):
    def test_frozen_checkpoint_and_shared_history_match_merged_close(self):
        revisions = read_json(ROOT / "tests/fixtures/session6-revisions.json")["revisions"]
        snapshots = {"state/checkpoint.json": "archive/checkpoints/year862-day318.json",
                     "state/events/registry.json": "archive/checkpoints/year862-day318-events.json"}
        for ref in snapshots:
            with self.subTest(ref=ref):
                self.assertEqual(sha256((ROOT / snapshots[ref]).read_bytes()).hexdigest(), revisions[ref]["after_sha256"])
        close = read_json(ROOT / "state/checkpoint.json")["provenance"]["session6"]
        self.assertIsNone(close["individual_xp_postings"])
        self.assertFalse(close["relic_recovered"])
        self.assertFalse(close["shadow_legion_deployed"])

    def test_recovered_expenses_reconcile_without_reposting_receipts_or_creating_balances(self):
        ledger = read_json(ROOT / "state/finance-ledger.json")
        validate_finance_ledger(ROOT, read_json(ROOT / "state/checkpoint.json"))
        account = ledger["session6_venom"]
        posted = [row for row in ledger["transactions"] if row["id"] in account["transaction_ids"]]
        self.assertEqual(len(posted), 37)
        self.assertEqual(sum(row["cash_effect_cp"] for row in posted), 69670)
        self.assertEqual(sum(row["amount_cp"] for row in posted if row["status"] == "paid"), 2330)
        self.assertEqual(len([row for row in posted if row["kind"] == "conditional-advance"]), 1)
        self.assertEqual(account["unitemized_net_difference_cp"], 0)
        self.assertEqual(account["intact_delivery_receivable_cp"], 125000)
        duskiel = ledger["session6_duskiel"]
        self.assertTrue(set(duskiel["transaction_ids"]).isdisjoint(account["transaction_ids"]))
        self.assertEqual((duskiel["itemized_inflows_cp"], duskiel["itemized_outflows_cp"]), (96, 5210))
        self.assertIsNone(duskiel["closing_cp"])

    def test_culinary_and_talent_evidence_remains_scoped(self):
        view = culinary_context(ROOT, "duskiel", gm=True, section="historical-references")
        recipes = {row["id"]: row for row in view["records"]}
        self.assertIn("Eight reported", recipes["s6-wandering-hearth"]["summary"])
        self.assertIn("third lesson missed", recipes["s6-second-culinary-lesson"]["summary"])
        self.assertIn("14 CP", recipes["s6-ingredient-variance"]["summary"])
        self.assertFalse(culinary_context(ROOT, "venom", gm=True, section="historical-references",
                                          subject="s6-wandering-hearth")["records"])
        guide = read_sheet(ROOT / "entities/characters/maelric-fenward.md")
        self.assertEqual((guide["role"], guide["age"], guide["rank"]), ("Regional guide and driver", 41, None))
        officer = read_sheet(ROOT / "entities/characters/orraven-caskmere.md")
        self.assertEqual(officer["aliases"], [])

    def test_mechanics_and_reported_dice_preserve_limits_and_order(self):
        text = (ROOT / EVIDENCE).read_text()
        dice = re.findall(r"^\| (\d+) \| ([\d, ]+) \|$", text, re.M)
        self.assertEqual([int(section) for section, _ in dice], [18, *range(31, 52)])
        self.assertEqual(dice[-3:], [
            ("49", "3, 15, 8, 1, 17, 10, 11"),
            ("50", "14, 2, 15, 12, 7, 1, 5, 5"),
            ("51", "13, 5, 14, 15, 18, 9, 10, 11"),
        ])
        self.assertIn("tool envelopes were unavailable", text)
        mind = (ROOT / "entities/mechanics/eternal-mind.md").read_text()
        self.assertIn("Recognize mastered principles routinely", mind)
        self.assertIn("before activation", mind)
        acceleration = (ROOT / "entities/mechanics/sovereign-thought-acceleration.md").read_text()
        self.assertIn("90 effective personal MP", acceleration)
        self.assertIn("Sustained and mobile 48× remain experimental", acceleration)
        self.assertIn("120 personal MP", (ROOT / "entities/mechanics/chronos-eye.md").read_text())

    def test_artifacts_and_recovered_music_stay_in_the_existing_owners(self):
        location = (ROOT / "entities/locations/unidentified-ancient-installation.md").read_text()
        salvage = (ROOT / "entities/items/silent-observatory-salvage.md").read_text()
        music = (ROOT / "entities/mechanics/duskiel-music-registry.md").read_text()
        self.assertIn("Seventeen documented objects remain on site", location)
        self.assertEqual(salvage.count("inventory-transaction:"), 1)
        self.assertIn("fourteen already transferred objects", salvage)
        self.assertIn("Two tangled hearts beneath the moon,", music)
        self.assertIn("Your chair stands empty by the flame,", music)
        self.assertIn("I carved a ship from fallen pine,", music)
        self.assertIn("None of the seven new drafts was reported performed", music)

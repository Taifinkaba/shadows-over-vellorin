"""Regression boundaries for the Day 117 adoption."""
from pathlib import Path
import unittest

from scripts.campaign_context import build_context, permits_ability, read_capabilities
from scripts.identity_review import collision_warnings, validate_reviews
from scripts.session_mind_behind_mask import validate_checkpoint, validate_finances
from scripts.validate import ValidationError, read_json
from scripts.validate_relationships import load_store

ROOT = Path(__file__).resolve().parents[1]


class MindBehindMaskTests(unittest.TestCase):
    def test_checkpoint_and_noninterference(self):
        state = read_json(ROOT / "archive/checkpoints/year862-day117.json")
        validate_checkpoint(ROOT, state)
        self.assertEqual((state["date"], state["time"], state["location"], state["status"]),
                         ("Year 862 Day 117", "21:00", "Hollow Exchange, Caelthorne", "ENDED"))
        state["time"] = "21:01"
        with self.assertRaisesRegex(ValidationError, "played Day"):
            validate_checkpoint(ROOT, state)
        legion = (ROOT / "entities/mechanics/shadow-legion.md").read_text()
        self.assertIn("No routine quest combat", legion)
        company = (ROOT / "entities/factions/crossroads-company.md").read_text()
        self.assertIn("Garrun commands independently", company)

    def test_purse_boundaries_and_duplicate_royalty(self):
        state = read_json(ROOT / "archive/checkpoints/year862-day117.json")
        ledger = read_json(ROOT / "archive/checkpoints/year862-day117-finance-ledger.json")
        validate_finances(ROOT, state, ledger)
        purse = ledger["wandering_accounts"]["earned-personal-purse"]
        self.assertEqual(purse["balance_cp"], 165647)
        periods = purse["day117_reconciliation"]["periods"]
        self.assertEqual(sum(p["unitemized_difference_cp"] for p in periods), 81826)
        duplicate = next(row for row in ledger["transactions"] if row["id"] == "y862-d117-copperwheel-duskiel-royalty")
        ledger["transactions"].append(dict(duplicate))
        with self.assertRaisesRegex(ValidationError, "duplicate"):
            validate_finances(ROOT, state, ledger)

    def test_non_cash_cannot_be_posted_to_the_purse(self):
        state = read_json(ROOT / "archive/checkpoints/year862-day117.json")
        ledger = read_json(ROOT / "archive/checkpoints/year862-day117-finance-ledger.json")
        receipt = next(row for row in ledger["transactions"] if row["id"] == "y862-d117-gilded-vault-currency")
        receipt["account_id"] = "appraised-noncash"
        with self.assertRaisesRegex(ValidationError, "improperly scoped"):
            validate_finances(ROOT, state, ledger)

    def test_venom_permissions_and_training_context(self):
        data, _ = read_capabilities(ROOT)
        policy = data["venom_policy"]
        self.assertTrue(permits_ability(policy, "whisperfang-i"))
        self.assertTrue(permits_ability(policy, "resonant-veil-i"))
        self.assertFalse(permits_ability(policy, "direct-personal-spellcasting"))
        self.assertFalse(permits_ability(policy, "legion-quest-combat"))
        self.assertIsNone(permits_ability(policy, "unreviewed"))
        view = build_context(ROOT, "venom", ["mental", "engineering", "skills"], participants=["mavena-voss"])
        text = str(view["capabilities"])
        training = next(entry for entry in view["capabilities"] if entry["id"] == "mental-training")
        self.assertIn("Historical 6× uses 40 MP", training["summary"])
        self.assertIn("effective 90 personal MP", training["summary"])
        self.assertIn("certified 24×", training["summary"])
        self.assertIn("Controlled 48× activation and cancellation demonstrated", training["summary"])
        self.assertIn("sustained and mobile operation experimental", training["summary"])
        self.assertIn("entities/mechanics/sovereign-thought-acceleration.md", training["owner_refs"])
        self.assertIn("entities/mechanics/chronos-eye.md", training["owner_refs"])
        self.assertIn("Reuse established construction", text)
        self.assertIn("Locksmithing 2/5 practical", text)
        self.assertNotIn("Duskiel / Mavena", str(view["relationships"]))

    def test_namesake_warning_and_witness_scope(self):
        reviews = validate_reviews(ROOT)["reviews"]
        self.assertIn(["lady-vespara", "vespera-amberveil"], [row["entity_ids"] for row in reviews])
        warning = collision_warnings(ROOT)
        self.assertIn("kaedric-voss", warning["shared_name_component"]["voss"])
        warden = (ROOT / "entities/quests/forgotten-custodian.md").read_text()
        self.assertIn("non-disruptive", warden)
        self.assertIn("could not confirm", warden)
        self.assertIn("remains sealed", warden)

    def test_relationship_baselines_do_not_assign_player_emotions(self):
        _, _, records, events, groups = load_store(ROOT)
        venom = records["rel-mavena-voss--venom"]
        a, b = venom["directions"]
        self.assertEqual(a["attributes"]["fear"], 13)
        self.assertIsNone(b["attributes"]["friendship"])
        self.assertEqual(groups["crossroads-company"]["attributes"]["leadership_confidence"], 91)
        self.assertEqual(len(groups["crossroads-company"]["assessed_members"]), 9)
        self.assertEqual(len(events), len(set(events)))

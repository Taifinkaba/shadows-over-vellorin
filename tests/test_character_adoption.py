"""Regression coverage for Phase IV authority and publication boundaries."""
from pathlib import Path
import unittest

from scripts.character_context import active_social, directory, local_context, read_sheet
from scripts.validate import read_json
from scripts.validate_characters import validate_vlcs
from scripts.validate_relationships import load_store


ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "state/characters"


class CharacterAdoptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = {row["id"]: row for row in read_json(ROOT / "index.json")["entries"]}
        cls.public = {row["id"]: row for row in directory(ROOT)["people"]}
        cls.adopted = read_json(STORE / "phase-iv-references.json")["profiles"]
        cls.decisions = read_json(STORE / "phase-iv-decisions.json")["owners"]
        cls.techniques = read_json(STORE / "phase-iv-techniques.json")["techniques"]

    def test_review_is_field_level_and_preserves_player_agency(self):
        self.assertEqual(len(self.decisions), 133)
        self.assertIn("appearance.muzzle", self.decisions["rhovan-ashfang"]["adopted"])
        self.assertEqual(self.public["rhovan-ashfang"]["sections"]["appearance"]["muzzle"]["value"], "Angular gnoll muzzle")
        self.assertIn("phase-ii.spotted_coat", self.decisions["tazari-moonstep"]["rejected"])
        self.assertNotIn("theron-ashvale", active_social(ROOT))
        self.assertEqual(set(self.adopted["theron-ashvale"]["sections"]), {"appearance"})
        self.assertNotIn("height", self.adopted["theron-ashvale"]["sections"]["appearance"])
        self.assertIn("proposed_social", self.decisions["theron-ashvale"]["deferred"])

    def test_prospective_defense_balances_without_rewriting_owners(self):
        for ident, total in (("rhovan-ashfang", 19), ("morga-ironroot", 31), ("sylvara-emberveil", 15)):
            with self.subTest(ident=ident):
                reference = local_context(ROOT, ident, "combat")
                assessment = reference["combat_assessment"]
                self.assertEqual(assessment["scope"], "design-reference")
                values = assessment["value"]
                self.assertEqual(values["natural_defense"] + values["equipment_total"], total)
                self.assertIsNone(reference["combat"]["defense"])
                self.assertEqual(reference["combat"]["equipped_defense"], total)

    def test_dragon_techniques_and_forms_do_not_grant_certification(self):
        self.assertEqual(len(self.techniques), 170)
        for ident in ("sylvara-emberveil--cinder-trace", "sylvara-emberveil--heat-sink-seal"):
            technique = self.techniques[ident]
            self.assertEqual(technique["definition_status"], "approved-design")
            self.assertEqual(technique["functional_certification"], "uncertified")
            self.assertNotIn("damage", technique["effect_limits"])
        self.assertEqual(self.techniques["tharosyn--driving-palm"]["effect_limits"]["damage"]["roll"], "3d10")
        self.assertEqual(self.techniques["sylmerath--vine-citadel"]["effect_limits"]["protection_hp"], 250)
        self.assertEqual(self.techniques["vaeltharion--sovereign-frost-dominion"]["definition_status"], "existing-authority")
        self.assertTrue(all(t["discovery"] == "unreviewed" for t in self.techniques.values()))
        forms = self.adopted["rhavoryx"]["sections"]["species_details"]
        self.assertTrue(forms["person_form_reference"]["value"]["permission"].startswith("Illustration only"))
        self.assertNotIn("person_form_reference", self.public["rhavoryx"]["sections"]["species_details"])
        self.assertEqual(self.public["astraea"]["kind"], "wyvern")
        self.assertNotIn("Cinder Trace", str(self.public))

    def test_minor_artwork_and_social_authorities(self):
        validate_vlcs(ROOT, self.index)
        _, profiles, relationships, events, _ = load_store(ROOT)
        self.assertEqual(profiles["mira-thorne"]["romantic_eligibility"], "ineligible")
        self.assertFalse(self.adopted["mira-thorne"]["sections"]["appearance"].keys() & {"height", "bust", "underbust", "bra_size"})
        self.assertEqual(len(relationships), 55)
        self.assertEqual(len(events), 29)
        original = read_json(STORE / "artwork.json")["records"]
        self.assertEqual(sum(bool(row["file"]) for row in original if not row["id"].startswith("phase-vi-")), 42)
        self.assertTrue(all((ROOT / row["file"]).is_file() for row in original if row["file"]))
        queue = read_json(STORE / "phase-iv-artwork.json")["items"]
        self.assertEqual(queue["veyla-thornroot"]["asset_status"], "awaiting-original-bytes-and-review")

    def test_checkpoint_and_existing_pools(self):
        checkpoint = read_json(ROOT / "state/checkpoint.json")
        self.assertEqual((checkpoint["date"], checkpoint["time"], checkpoint["location"], checkpoint["status"]),
                         ("Year 862 Day 241", "22:30", "Roadhouse Mk II, Stonebridge Stables, Thornbridge", "ENDED"))
        sheet = read_sheet(ROOT / self.index["theron-ashvale"]["path"])
        self.assertEqual(sheet["physical_details"]["weight_lb"], 400)
        self.assertEqual(local_context(ROOT, "theron-ashvale", "combat")["separate_resources"], checkpoint["resources"])

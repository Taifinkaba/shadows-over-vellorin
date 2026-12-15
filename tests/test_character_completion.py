from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import character_designs
from scripts.character_context import directory, get_context, local_context, read_sheet
from scripts.validate import ValidationError, read_json


ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "state/characters"


class CharacterCompletionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_json(STORE / "phase-iii-designs.json")
        cls.designs = cls.data["proposals"]
        cls.catalog = {row["id"]: row for row in directory(ROOT)["people"]}
        cls.index = {e["id"]: e for e in read_json(ROOT / "index.json")["entries"]}
        cls.carried = read_json(STORE / "design-queue.json")["proposals"]

    def mutate_design(self, change):
        modified = deepcopy(self.data)
        change(modified["proposals"])
        original = character_designs.read_json
        with patch.object(character_designs, "read_json", side_effect=lambda path:
                          modified if path.name == "phase-iii-designs.json" else original(path)):
            character_designs.validate_completion(ROOT, self.index, self.carried)

    def test_rejects_inconsistent_dimensions_and_minor_apparel(self):
        for values in ({"height": {"value": 62, "unit": "in"}, "inseam": {"value": 70, "unit": "in"}},
                       {"height": {"value": 50, "unit": "stone"}},
                       {"underbust": {"value": 34, "unit": "in"}, "bust": {"value": 32, "unit": "in"}}):
            with self.subTest(values=values), self.assertRaises(ValidationError):
                character_designs.validate_measurements(values, "example")
        with self.assertRaises(ValidationError):
            self.mutate_design(lambda p: p["mira-thorne"]["physical_design"]["measurements"].update(
                {"bust": {"value": 30, "unit": "in"}}))

    def test_species_appropriate_variation_and_known_details(self):
        self.assertEqual(self.catalog["astraea"]["kind"], "wyvern")
        self.assertEqual(self.catalog["glaciera"]["kind"], "wyvern")
        self.assertEqual(self.designs["vaelkorath"]["form_record_status"], "ancestral-tradition")
        self.assertEqual(self.designs["seyrath"]["form_record_status"], "historical-lead")
        self.assertNotIn("proposed_person_form", self.designs["vaelzoryn"])
        self.assertEqual(self.designs["rhovan-ashfang"]["physical_design"]["anatomy"], "gnoll")
        self.assertFalse(self.designs["odran-mossback"]["physical_design"]["measurements"])
        self.assertNotIn("width", self.catalog["rhovan-ashfang"]["sections"]["appearance"])
        looks = [d["physical_design"]["visual"] for d in self.designs.values() if "physical_design" in d]
        for descriptor in ("pear", "heavyset", "rectangular", "wiry", "inverted-triangle", "petite"):
            self.assertTrue(any(descriptor in look.casefold() for look in looks))

    def test_proposal_access_via_explicit_review_only(self):
        review = local_context(ROOT, "sylvara-emberveil", "design-review")
        self.assertEqual(review["pending_design"]["approval"], "pending-player-review")
        self.assertEqual(len(review["pending_design"]["proposed_abilities"]), 2)
        self.assertTrue(review["pending_artwork"]["views"]["three_quarter"])
        self.assertNotIn("pending_design", local_context(ROOT, "sylvara-emberveil", "combat"))
        self.assertNotIn("Cinder Trace", str(self.catalog))
        self.assertNotIn("Cinder Trace", str(get_context(ROOT, "sylvara-emberveil", "full")))
        with self.assertRaises(ValueError):
            get_context(ROOT, "sylvara-emberveil", "design-review")

    def test_ability_rejects_duplicate_and_incorrect_owner(self):
        for change in (
            lambda a: a.append(deepcopy(a[0])),
            lambda a: a[0].update(owner="theron-ashvale"),
            lambda a: a[0].update(name="Flame Lance"),
        ):
            with self.assertRaises(ValidationError):
                self.mutate_design(lambda p: change(p["sylvara-emberveil"]["proposed_abilities"]))

    def test_approved_readings_leave_ownership_and_current_stats_to_owners(self):
        asm = local_context(ROOT, "astraea", "combat")
        self.assertEqual(asm["historical_combat"]["equipped_defense"]["value"], 125)
        self.assertIsNone(asm["combat"]["equipped_defense"])
        self.assertEqual(self.catalog["astraea"]["sections"]["combat"], {})
        self.assertNotIn("pending_design", get_context(ROOT, "astraea", "full"))
        theron = read_sheet(ROOT / self.index["theron-ashvale"]["path"])
        self.assertEqual(theron["living_profile"]["sections"]["appearance"]["height"]["value"],
                         {"value": 65, "unit": "in"})
        checkpoint = read_json(ROOT / "state/checkpoint.json")
        self.assertEqual((checkpoint["date"], checkpoint["time"], checkpoint["location"], checkpoint["status"]),
                         ("Year 862 Day 241", "22:30", "Roadhouse Mk II, Stonebridge Stables, Thornbridge", "ENDED"))
        self.assertEqual(local_context(ROOT, "theron-ashvale", "combat")["separate_resources"],
                         checkpoint["resources"])

    def test_source_supported_academy_study_not_a_combat_promotion(self):
        public = get_context(ROOT, "elowen-briar", "professional")
        self.assertEqual(public["skills"]["training"]["value"], "Defensive magic theory")
        self.assertNotIn("combat", public)
        self.assertEqual(self.designs["kaela"]["academy_assessment"]["domain"], "Dragon Slayer")


if __name__ == "__main__":
    unittest.main()

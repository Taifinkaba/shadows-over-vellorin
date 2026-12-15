"""Phase V reference coverage, chronology, and disclosure regressions."""
from pathlib import Path
import unittest

from scripts.character_context import active_social, directory, get_context, local_context
from scripts.character_population import validate_population
from scripts.validate import read_json
from scripts.validate_relationships import load_store

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "state/characters"


class CharacterPopulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.coverage = read_json(STORE / "phase-v-coverage.json")["owners"]
        cls.references = read_json(STORE / "phase-v-references.json")["profiles"]
        cls.public = {row["id"]: row for row in directory(ROOT)["people"]}

    def test_all_indexed_owners_have_a_disposition(self):
        validate_population(ROOT)
        known = {r["id"] for r in read_json(ROOT / "index.json")["entries"]
                 if r["type"] in {"characters", "creatures"} and r["visibility"] != "gm-secret"}
        self.assertEqual(self.coverage.keys(), known)
        self.assertEqual(self.coverage["hounds-tomas"]["status"], "exempt-source-bound")
        self.assertEqual(self.coverage["edrin-mosswell"]["status"], "exempt-source-bound")
        self.assertNotIn("edrin-mosswell", self.references)

    def test_individuality_and_approved_measurements(self):
        tamsin = get_context(ROOT, "tamsin-reed", "full")
        self.assertEqual(tamsin["appearance"]["height"]["value"], {"value": 66, "unit": "in"})
        self.assertEqual(tamsin["appearance"]["weight"]["value"], {"value": 174, "unit": "lb"})
        self.assertEqual(tamsin["appearance"]["height"]["evidence"], "established-played")
        self.assertEqual(tamsin["identity_reference"]["pronouns"]["value"], "she/her")
        self.assertIn("cut", tamsin["skills"]["professional_reference"]["value"])
        self.assertIn("joint", tamsin["social"]["portrayal_reference"])
        self.assertNotIn("pepper broth", str(tamsin["social"]))
        self.assertNotEqual(self.public["tamsin-reed"]["sections"]["appearance"]["visual_reference"],
                            self.public["osric-paperwell"]["sections"]["appearance"]["visual_reference"])
        builds = {profile["sections"]["appearance"]["build"]["value"] for profile in self.references.values()
                  if "build" in profile["sections"].get("appearance", {})}
        self.assertTrue({"pear-shaped", "apple-shaped", "wiry", "lanky", "stocky"} <= builds)

    def test_minor_and_nonhumanoid_anatomy_gates(self):
        for ident in ("mira-lodge-helper", "elsi", "joren", "corin", "flint-crossroads", "aurelion", "frost"):
            appearance = self.references[ident]["sections"].get("appearance", {})
            self.assertFalse(appearance.keys() & {"bust", "underbust", "bra_size", "waist", "inseam"})
        self.assertEqual(self.public["flint-crossroads"]["kind"], "animal")
        self.assertEqual(self.public["astraea"]["kind"], "wyvern")

    def test_historical_and_prospective_do_not_restore_combat_pools(self):
        readings = get_context(ROOT, "rhea-ironvale", "combat")
        self.assertEqual(readings["historical_combat"]["hp"]["value"], 82)
        self.assertNotIn("combat", readings)
        draft = local_context(ROOT, "darric-voss", "combat")
        self.assertEqual(draft["combat_assessment"]["scope"], "design-reference")
        self.assertIsNone(draft["combat"]["hp"])
        self.assertIsNone(draft["combat"]["mp"])
        self.assertEqual(draft["combat"]["rank"], "C")

    def test_definition_approval_and_player_privacy(self):
        records = local_context(ROOT, "ilyssara", "combat")["technique_definition_review"]
        self.assertTrue(all(r["definition_status"] == "approved-design" and
                            r["functional_certification"] == "uncertified" for r in records))
        self.assertTrue(all(r["definition_status"] == "deferred-definition"
                            for r in local_context(ROOT, "seyrath", "combat")["technique_definition_review"]))
        self.assertNotIn("theron-ashvale", active_social(ROOT))
        self.assertNotIn("theron-ashvale", self.public)
        self.assertNotIn("seyrath", self.public)
        self.assertNotIn("Edrin Mossvale", str(self.public))
        self.assertIn("duskiel", self.public)

    def test_artwork_relationships_and_checkpoint_remain_anchored(self):
        _, _, relationships, events, _ = load_store(ROOT)
        self.assertEqual((len(relationships), len(events)), (55, 29))
        art = read_json(STORE / "artwork.json")["records"]
        self.assertEqual(sum(bool(row["file"]) for row in art if not row["id"].startswith("phase-vi-")), 42)
        self.assertTrue(all((ROOT / row["file"]).is_file() for row in art if row["file"]))
        self.assertIn("Borin Stringwright", local_context(ROOT, "borin-stringwright", "artwork")["image_prompt"])
        checkpoint = read_json(ROOT / "state/checkpoint.json")
        self.assertEqual((checkpoint["date"], checkpoint["time"], checkpoint["location"], checkpoint["status"]),
                         ("Year 862 Day 241", "22:30", "Roadhouse Mk II, Stonebridge Stables, Thornbridge", "ENDED"))
        self.assertEqual(local_context(ROOT, "theron-ashvale", "combat")["separate_resources"], checkpoint["resources"])

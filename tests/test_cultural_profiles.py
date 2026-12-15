"""VLCuS source gates, authoring schemas and campaign preservation."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.casting_audit import audit_cast, repeated
from scripts.character_context import cultural_claims, get_context
from scripts.culture_context import regional_context, topic_context
from scripts.shared_events import validate_ledger
from scripts.validate import read_json
from scripts.validate_cultures import validate_cultures, validate_individual_field
from scripts.validate_names import validate_naming
from scripts.validate_relationships import load_store

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "state/cultures"


def evidence(value, *, visibility="player_known", status="established-played"):
    return {"value": value, "visibility": visibility, "evidence": status, "scope": "reference",
            "source_refs": ["docs/cultural-system.md"]}


class CulturalProfileTests(unittest.TestCase):
    def test_valid_sources_regions_and_many_to_many_mapping(self):
        self.assertEqual(validate_cultures(ROOT), (6, 11, 1))
        normal = regional_context(ROOT, "Caelthorne")
        design = regional_context(ROOT, "caelthorne", design=True)
        self.assertEqual(normal["cultures"], [])
        proposals = design["prospective_design"]["cultures"]
        self.assertEqual(len(proposals), 2)
        self.assertTrue(any(len(row["associated_regions"]) > 1 for row in proposals))
        self.assertNotIn("prospective_design", normal)
        self.assertIsNone(normal["population_description"])
        self.assertIsNone(normal["migration_history"])
        self.assertEqual(regional_context(ROOT, "Valedorn")["observations"][0]["verification_status"], "approved-geography")
        self.assertEqual(len(design["prospective_design"]["naming_research_packs"]), 22)
        self.assertEqual(len(topic_context(ROOT, "festivals")["references"]), 1)
        self.assertNotIn("design_framework", topic_context(ROOT, "inspiration-studies"))
        self.assertEqual(len(topic_context(ROOT, "inspiration-studies", design=True)["design_framework"]["studies"]), 16)
        with self.assertRaisesRegex(ValueError, "no reviewed cultural reference"):
            regional_context(ROOT, "synthetic-private-region")

    def test_culture_and_region_id_errors(self):
        data = read_json(STORE / "registry.json")
        for mutation, message in (
            (lambda d: d["cultures"].append({**d["cultures"][0], "cultural_name": "Synthetic duplicate"}), "duplicate culture"),
            (lambda d: d["regions"]["caelthorne"].update(naming_region_ref="velshore"), "invalid regional owner"),
            (lambda d: d["regions"]["caelthorne"].update(culture_refs=["missing-culture"]), "membership references differ"),
            (lambda d: d["cultures"][2].update(visibility="reviewed-reference"), "proposal must stay"),
        ):
            edited = deepcopy(data)
            mutation(edited)
            with self.subTest(message=message), patch("scripts.validate_cultures.read_json",
                    side_effect=lambda path: edited if path == STORE / "registry.json" else read_json(path)):
                with self.assertRaisesRegex(ValueError, message):
                    validate_cultures(ROOT)

    def test_individual_claims_preserve_distinctions_and_preference(self):
        sheet = {"living_profile": {"sections": {
            "identity": {"species": evidence("Synthetic species"), "birthplace": evidence("region-a"),
                         "citizenship": evidence("region-b"), "languages": evidence(["Explicit reference"])},
            "culture": {"ethnic_heritage": evidence("Synthetic heritage"), "mixed_heritage": evidence(True),
                        "ancestral_backgrounds": evidence(["one", "two"]),
                        "current_residence": evidence("region-c"),
                        "family_traditions": evidence(["private"], visibility="gm_reference"),
                        "cultural_upbringing": evidence("tentative", status="proposed-design"),
                        "personal_preferences": evidence(["Declines a suggested custom"])}
        }}}
        claims = cultural_claims(sheet)
        self.assertNotIn("species", claims)
        self.assertNotIn("family_traditions", claims)
        self.assertNotIn("cultural_upbringing", claims)
        self.assertNotEqual(claims["birthplace"]["value"], claims["current_residence"]["value"])
        self.assertEqual(claims["ancestral_backgrounds"]["value"], ["one", "two"])
        self.assertTrue(claims["mixed_heritage"]["value"])
        self.assertEqual(claims["personal_preferences"]["value"], ["Declines a suggested custom"])

    def test_language_and_observance_remain_individual(self):
        for status in ("none", "unknown"):
            validate_individual_field("fixture", "religious_observance", {"status": status})
        with self.assertRaisesRegex(ValueError, "cannot grant affiliations"):
            validate_individual_field("fixture", "religious_observance", {"status": "none", "traditions": ["fictional"]})
        validate_individual_field("fixture", "language_references",
                                  [{"language_id": "synthetic-language", "proficiency": None, "literacy": None}])
        with self.assertRaisesRegex(ValueError, "invalid language"):
            validate_individual_field("fixture", "language_references",
                                      [{"language_id": "synthetic-language", "proficiency": "automatic", "literacy": "literate"}])
        self.assertEqual(read_json(STORE / "registry.json")["domains"]["language_references"]["entries"], [])

    def test_wardrobe_reference_cannot_grant_equipment(self):
        data = read_json(STORE / "wardrobe.json")
        self.assertFalse(data["outfits"][0]["ownership_refs"])
        mock = deepcopy(data)
        mock["outfits"][0].update(verification_status="prospective-design", visibility="design-only")
        with patch("scripts.validate_cultures.read_json",
                   side_effect=lambda path: mock if path == STORE / "wardrobe.json" else read_json(path)):
            with self.assertRaisesRegex(ValueError, "claims ownership or equipment"):
                validate_cultures(ROOT)

    def test_context_uses_appearance_and_safe_approved_artwork(self):
        row = get_context(ROOT, "Veyla Thornroot", "culture")
        self.assertEqual(row["individual"]["species"], "Half-orc")
        self.assertIsNone(row["individual"]["ethnic_heritage"])
        self.assertIsNone(row["individual"]["birthplace"])
        self.assertEqual(row["appearance"]["height"]["value"]["value"], 73)
        self.assertEqual(row["appearance"]["weight"]["value"]["value"], 209)
        self.assertTrue(row["wardrobe_references"])
        self.assertTrue(all((ROOT / ref["file"]).is_file() for ref in row["approved_artwork"]))
        self.assertNotIn("ownership_refs", row["wardrobe_references"][0])
        bard = get_context(ROOT, "duskiel", "culture")
        self.assertNotIn("theron-ashvale", str(bard))
        self.assertNotIn("Blackscale", str(bard))
        self.assertIsNone(bard["individual"]["religious_observance"])
        with self.assertRaisesRegex(ValueError, "reviewed player context"):
            get_context(ROOT, "theron-ashvale", "culture")

    def test_audit_is_reproducible_and_unknowns_are_separate(self):
        report = read_json(STORE / "diversity-audit.json")
        self.assertEqual(audit_cast(ROOT), report)
        count = report["indexed_characters"] - report["sealed_skipped"]
        self.assertTrue(all(sum(row.values()) == count for row in report["coverage"].values()))
        self.assertEqual(report["coverage"]["ancestral_background"]["documented"], 0)
        self.assertGreater(report["coverage"]["skin_tone"]["documented"], 0)
        self.assertEqual(report["human_reference"]["owners"], report["species_groups"]["human"])
        self.assertGreater(report["human_reference"]["distinct_skin_tone_labels"], 1)
        self.assertEqual(repeated(["same", "same", "same", "different"]), {"same": 3})

    def test_existing_systems_and_campaign_checkpoint(self):
        self.assertEqual(validate_naming(ROOT), 247)
        self.assertEqual(len(load_store(ROOT)[2]), 55)
        self.assertEqual(len(validate_ledger(ROOT, committed=True)["events"]), 2)
        state = read_json(ROOT / "state/checkpoint.json")
        self.assertEqual((state["date"], state["time"], state["location"], state["status"]),
                         ("Year 862 Day 241", "22:30", "Roadhouse Mk II, Stonebridge Stables, Thornbridge", "ENDED"))
        self.assertEqual(read_json(ROOT / "state/finance-ledger.json")["endpoint"]["total_cp"], 55818800)
        arts = read_json(ROOT / "state/characters/artwork.json")["records"]
        self.assertEqual(sum(row["approval"] == "approved-reference" for row in arts), 216)

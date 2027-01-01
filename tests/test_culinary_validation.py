"""Test committed registry validation, visibility, and the preserved campaign authority boundary."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from scripts.campaign_context import build_context
from scripts.culinary_system import DIRECTORY, RecipeDiscovery, culinary_context, load_catalog, validate_recipe
from scripts.living_world_context import continuation_sheet, essential_context
from scripts.session_bridge import END, close_review
from scripts.validate import read_json
from test_culinary_system import fixture, requirement, substitute

ROOT = Path(__file__).resolve().parents[1]


class CulinaryRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog(ROOT)

    def copy_registry(self, root):
        shutil.copytree(ROOT / DIRECTORY, root / DIRECTORY)
        needed = {"index.json"}
        for row in (*self.catalog.recipes.values(), *self.catalog.references.values()):
            needed.update(row["source_refs"])
        for path in needed:
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, target)

    def change_catalog(self, root, file, change):
        path = root / DIRECTORY / f"{file}.json"
        content = read_json(path)
        change(content)
        path.write_text(json.dumps(content), encoding="utf-8")

    def test_dimension_vocabulary_and_once_only_smoking(self):
        catalog = self.catalog.classifications
        self.assertEqual(len(catalog["dining_classes"]), 6)
        self.assertEqual(len(catalog["ingredient_rarities"]), 7)
        self.assertEqual(len(catalog["dish_qualities"]), 6)
        smoking = [row for row in catalog["techniques"] if row["id"] == "smoking"]
        self.assertEqual([row["disciplines"] for row in smoking], [["fire-cooking", "preservation"]])
        self.assertEqual(len(catalog["culinary_rank_refs"]), 10)
        expensive = fixture(self.catalog)
        expensive.update(dining_class="royal", ingredient_rarity="common", quality_outcomes=["ruined"],
                         ordinary_meal_effect_refs=["comfort"])
        validate_recipe(expensive, self.catalog, allow_synthetic=True)

    def test_invalid_duplicate_unknown_and_active_synthetic_records_are_rejected(self):
        def duplicate(data, key):
            data[key].append({**data[key][0], "label": "different", "id": data[key][0]["id"]})

        for file, edit in (
            ("recipes", lambda data: data["recipes"].append({**data["recipes"][0], "name": "Different"})),
            ("recipes", lambda data: data["recipes"].__setitem__(0, fixture(self.catalog))),
            ("recipes", lambda data: data["recipes"][0].update(source_refs=["no/such/source.md"])),
            ("recipes", lambda data: data["recipes"][0].update(dining_class="mythical")),
            ("recipes", lambda data: data["recipes"][0].update(magical_certification_refs=["../private.json"])),
            ("recipes", lambda data: data["recipes"][0].update(visibility="public")),
            ("classifications", lambda data: duplicate(data, "dish_qualities")),
            ("classifications", lambda data: data["techniques"].append({**data["techniques"][0], "label": "Other"})),
            ("classifications", lambda data: data["techniques"][-1].update(status="reference")),
            ("references", lambda data: data["references"][0].update(owner_ids=["fake-owner"])),
        ):
            with self.subTest(file=file, edit=edit), TemporaryDirectory() as directory:
                root = Path(directory)
                self.copy_registry(root)
                self.change_catalog(root, file, edit)
                with self.assertRaises(ValueError):
                    load_catalog(root)

    def test_invalid_recipe_quantities_units_duration_capacity_and_substitutions(self):
        for fields in (
            {"servings": 0}, {"preparation_minutes": -1}, {"resting_minutes": 1.5},
            {"ingredients": [requirement("tubers", "synthetic-tuber", -1)]},
            {"ingredients": [requirement("tubers", "synthetic-tuber", "0.0")]},
            {"ingredients": [requirement("tubers", "synthetic-tuber", 1, unit={"kind": "conversion", "id": "cup"})]},
            {"ingredients": [requirement("tubers", "synthetic-tuber", 1,
                                         substitutions=[substitute("synthetic-tuber")])]},
            {"ingredients": [requirement("tubers", "synthetic-tuber", 1,
                                         substitutions=[{**substitute("synthetic-root"), "culinary_function": "acid"}])]},
            {"ingredients": [requirement("tubers", "synthetic-tuber", 1)],
             "fuel": [requirement("tubers", "synthetic-wood", 1)]},
            {"optional_equipment": ["boiling-vessel"]},
            {"capacity": {"allow_scaling": True, "allow_partial": False,
                          "min_partial_servings": 2, "max_batches": 1}},
        ):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                validate_recipe({**fixture(self.catalog), **fields}, self.catalog, allow_synthetic=True)
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.copy_registry(root)
            self.change_catalog(root, "recipes", lambda data: data["recipes"][0].update(ingredients=[
                requirement("tubers", None, None, substitutions=[
                    {**substitute("missing-owner"), "source_refs": ["docs/culinary-system.md"]}]),
            ]))
            with self.assertRaisesRegex(ValueError, "unknown, restricted or unsourced"):
                load_catalog(root)

    def test_targeted_player_and_gm_context(self):
        subject = "rustic-hearth-bread"
        hidden = build_context(ROOT, "duskiel", ("culinary",), culinary_query={"section": "recipes", "subject": subject})
        self.assertEqual(hidden, {"culinary": {"status": "unknown"}})
        self.assertEqual(culinary_context(ROOT, "duskiel", section="recipes", subject="missing"), hidden["culinary"])
        self.assertEqual(culinary_context(ROOT, "duskiel", section="references"), {"status": "unknown"})
        gm = culinary_context(ROOT, "duskiel", section="recipes", subject=subject, gm=True)
        self.assertEqual(gm["status"], "prospective")
        self.assertIsNone(gm["recipe"]["ingredients"])
        equipment = culinary_context(ROOT, "duskiel", section="equipment", subject="boiling-vessel")
        self.assertEqual([row["id"] for row in equipment["equipment_capabilities"]], ["boiling-vessel"])
        gm_audit = culinary_context(ROOT, "duskiel", section="references", subject="session-v-cookware", gm=True)
        self.assertEqual(len(gm_audit["references"]), 1)
        self.assertEqual(gm_audit["references"][0]["status"], "reported-pending")

    def test_discovery_is_exact_persona_and_distinguishes_instructions_from_title(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.copy_registry(root)
            self.change_catalog(root, "recipes", lambda data: data["recipes"][0].update(
                status="established", provenance="historical", visibility="discovered", discovery_ref="fixture-recognition"))
            subject = self.catalog.recipes["ash-baked-tubers"]["id"]
            title = RecipeDiscovery("duskiel", subject, "fixture-recognition", "known-recipe-title", "fixture-proof")
            instructions = RecipeDiscovery("duskiel", subject, "fixture-recognition", "accessible-recipe-instructions",
                                           "fixture-proof-two")
            query = dict(section="recipes", subject=subject)
            self.assertEqual(culinary_context(root, "venom", discoveries=(instructions,), **query), {"status": "unknown"})
            self.assertNotIn("recipe", culinary_context(root, "duskiel", discoveries=(title,), **query))
            player = culinary_context(root, "duskiel", discoveries=(title, instructions), **query)
            self.assertEqual(player["status"], "player-discovered")
            self.assertNotIn("source_refs", player["recipe"])
            self.assertNotIn("discovery_ref", player["recipe"])
            self.change_catalog(root, "recipes", lambda data: data["recipes"][0].update(
                visibility="public", discovery_ref=None))
            self.assertEqual(culinary_context(root, "venom", **query)["status"], "public-knowledge")


class CulinaryPreservationTests(unittest.TestCase):
    def test_existing_canonical_records_hold_reviewed_baseline_bytes(self):
        manifest = read_json(ROOT / "tests/fixtures/culinary-01-preservation.json")
        fixtures = ROOT / "tests/fixtures"
        revision_history = [read_json(fixtures / name)["revisions"]
                            for name in ("session6-revisions.json", "session6-recovery-revisions.json",
                                         "identity-equipment-revisions.json", "session7-revisions.json", "session8-revisions.json")]
        for path, expected in manifest["baseline_sha256"].items():
            with self.subTest(path=path):
                for revisions in revision_history:
                    if path in revisions:
                        self.assertEqual(revisions[path]["before_sha256"], expected)
                        expected = revisions[path]["after_sha256"]
                self.assertEqual(sha256((ROOT / path).read_bytes()).hexdigest(), expected)

    def test_culinary_context_is_opt_in_at_existing_session_boundaries(self):
        self.assertNotIn("culinary", essential_context(ROOT, scope="player"))
        handoff = continuation_sheet(ROOT)
        self.assertNotIn("rustic-hearth-bread", handoff)
        self.assertIn(f'Day {read_json(ROOT / "state/checkpoint.json")["calendar"]["annual_day"]}', handoff)
        report = {key: "Unchanged in this check" for key in END}
        checkpoint = read_json(ROOT / "state/checkpoint.json")
        report["checkpoint"] = checkpoint
        self.assertIsInstance(close_review(report, checkpoint, stopped=True), tuple)

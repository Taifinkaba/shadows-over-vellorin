"""Synthetic recipes exercise the read-only planner and existing d20 workflow."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from random import Random
import unittest

from scripts.culinary_system import (
    CookingRule, Evidence, IngredientLot, Preparation, Station, load_catalog, plan_preparation, resolve_cooking,
)

ROOT = Path(__file__).resolve().parents[1]
YES = Evidence(True, ("synthetic review",))
NO = Evidence(False, ("synthetic refusal",))
COUNT = ("count", "piece")
RULE = "fixture ruling"
RECIPE = "synthetic-broth"


def requirement(ident, material, quantity, **overrides):
    return {
        "id": ident, "material_ref": material, "quantity": quantity, "unit": {"kind": "count", "id": "piece"},
        "preparation_state": "cut", "condition": "sound", "culinary_function": "bulk", "substitutions": [],
        "substitution_restrictions": [], "dietary_tags": [], **overrides,
    }


def substitute(material):
    return {"material_ref": material, "culinary_function": "bulk", "source_refs": ["synthetic compatibility"],
            "required_properties": ["firm"], "restrictions": ["no-brine"], "dietary_tags": ["suitable"]}


def lot(ident="lot-tubers", material="synthetic-tuber", quantity=12, **overrides):
    return IngredientLot(**{
        "id": ident, "material_ref": material, "quantity": quantity, "unit": COUNT, "access": YES,
        "preparation_state": "cut", "condition": "sound", "measurements_ref": "fixture lot inspection",
        **overrides,
    })


def station(ident="station-a", **overrides):
    return Station(**{
        "id": ident, "capabilities": frozenset({"boiling-vessel", "controlled-heat-source"}), "access": YES,
        "serving_capacity": 6, "capability_ref": "fixture station inspection", "category": "camp-equipment",
        "resources": frozenset({f"{ident}-cook", f"{ident}-vessel"}), **overrides,
    })


def fixture(catalog):
    base = deepcopy(catalog.recipes["travelers-onion-and-barley-broth"])
    return {
        **base, "id": RECIPE, "name": "Synthetic broth", "status": "synthetic", "provenance": "synthetic",
        "ingredients": [requirement("tubers", "synthetic-tuber", 4)], "optional_ingredients": [],
        "required_equipment": ["boiling-vessel", "controlled-heat-source"],
        "minimum_rank_ref": "culinary-rank-2", "specialized_prerequisites": ["clean-cut"],
        "preparation_minutes": 10, "cooking_minutes": 15, "resting_minutes": 2, "servings": 6,
        "capacity": {"allow_scaling": True, "allow_partial": False, "min_partial_servings": None, "max_batches": 8},
        "fuel": [], "water": [], "environmental_restrictions": [], "other_prerequisites": [],
        "ordinary_meal_effect_refs": ["warmth", "nourishment"],
        "quality_outcomes": ["good", "poor"], "difficulty_ref": RULE,
    }


def prep(**overrides):
    return Preparation(**{
        "actor": "fixture-cook", "persona": "fixture-persona", "location": "fixture-kitchen",
        "servings": 18, "available_minutes": 81, "interval_ref": "synthetic interval",
        "location_access": YES, "authorized": YES, "environment": YES, "inventory_reviewed": YES,
        "equipment_reviewed": YES, "ingredients": (lot(),), "equipment": (station(),),
        "competence": {"simmering": YES, "culinary-rank-2": YES, "clean-cut": YES}, **overrides,
    })


class CulinaryPlanningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog(ROOT)

    def plan(self, scene=None, recipe=None):
        return plan_preparation(self.catalog, RECIPE, scene or prep(), fixture_recipe=recipe or fixture(self.catalog))

    def test_exact_batch_scaling_and_sequential_time(self):
        plan = self.plan()
        self.assertEqual((plan["eligibility"], plan["proposed_batch_count"], plan["planned_batch_yield"]),
                         ("eligible", 3, "18"))
        self.assertEqual(plan["ingredient_requirements"][0]["quantity"], "12")
        self.assertEqual(plan["ingredient_requirements"][0]["unit"], COUNT)
        self.assertEqual(tuple(plan[step] for step in ("preparation_minutes", "cooking_minutes", "resting_minutes")),
                         (30, 45, 6))
        self.assertIsNone(plan["actual_servings"])
        self.assertIsNone(plan["wasted_or_unusable_servings"])
        self.assertIn("insufficient time for the verified station schedule",
                      self.plan(prep(available_minutes=80))["blocked"])

    def test_partial_permission_exact_fraction_and_surplus(self):
        recipe = fixture(self.catalog)
        plan = self.plan(prep(servings=7), recipe)
        self.assertEqual((plan["partial_batch_servings"], plan["planned_batch_yield"]), (0, "12"))
        recipe["capacity"].update(allow_partial=True, min_partial_servings=1)
        plan = self.plan(prep(servings=7), recipe)
        self.assertEqual((plan["partial_batch_servings"], plan["planned_batch_yield"]), (1, "7"))
        self.assertEqual(plan["ingredient_requirements"][0]["quantity"], "14/3")
        recipe["capacity"]["max_batches"] = 1
        self.assertIn("recipe batch capacity", self.plan(prep(servings=7), recipe)["blocked"])
        recipe["capacity"].update(allow_partial=None, min_partial_servings=None)
        self.assertEqual(self.plan(prep(servings=7), recipe)["eligibility"], "unresolved")
        recipe["capacity"]["allow_scaling"] = False
        self.assertIn("batch scaling", self.plan(prep(servings=7), recipe)["blocked"])

    def test_no_double_counting_when_flexible_slot_precedes_inflexible_slot(self):
        recipe = fixture(self.catalog)
        recipe["ingredients"] = [
            requirement("flexible", "synthetic-tuber", 4, substitutions=[substitute("synthetic-root")]),
            requirement("strict", "synthetic-tuber", 4),
        ]
        root = lot("root", "synthetic-root", 4, properties=frozenset({"firm"}),
                   substitution_clearances=frozenset({"flexible", "no-brine"}), dietary_clearances=frozenset({"suitable"}))
        tuber = lot(quantity=4)
        scene = prep(servings=6, ingredients=(tuber, root))
        plan = self.plan(scene, recipe)
        self.assertEqual(plan["eligibility"], "eligible")
        self.assertEqual({(row["lot"], row["requirement"]) for row in plan["proposed_allocation"]},
                         {("root", "flexible"), ("lot-tubers", "strict")})
        self.assertTrue(self.plan(replace(scene, ingredients=(tuber,)), recipe)["missing_ingredients"])
        doubtful = replace(root, substitution_clearances=frozenset())
        self.assertEqual(self.plan(replace(scene, ingredients=(tuber, doubtful)), recipe)["eligibility"], "unresolved")

    def test_optional_unknown_and_incompatible_ingredients(self):
        recipe = fixture(self.catalog)
        recipe["optional_ingredients"] = [requirement("garnish", None, None)]
        self.assertEqual(self.plan(recipe=recipe)["eligibility"], "eligible")
        for change in ({"unit": ("mass", "gram")}, {"preparation_state": "whole"}, {"condition": "spoiled"},
                       {"quantity": "11.99"}, {"access": NO}):
            with self.subTest(change=change):
                self.assertEqual(self.plan(prep(ingredients=(lot(**change),)))["missing_ingredients"], ("tubers",))
        for change in ({"quantity": None}, {"access": Evidence()}, {"condition": None}):
            with self.subTest(change=change):
                self.assertEqual(self.plan(prep(ingredients=(lot(**change),)))["unverified_ingredients"], ("tubers",))
        recipe["ingredients"][0]["quantity"] = None
        plan = self.plan(recipe=recipe)
        self.assertIsNone(plan["ingredient_requirements"][0]["quantity"])
        self.assertEqual(plan["eligibility"], "unresolved")

    def test_station_category_is_independent_and_parallel_has_limits(self):
        self.assertEqual(self.plan(prep(equipment=(station(serving_capacity=5),)))["eligibility"], "ineligible")
        unsuitable = station(category="runic-kitchen", capabilities=frozenset({"magical-isolation"}))
        self.assertIn("boiling-vessel", self.plan(prep(equipment=(unsuitable,)))["missing_equipment"])
        unsure = station(access=Evidence())
        self.assertIn("boiling-vessel", self.plan(prep(equipment=(unsure,)))["unverified_equipment"])
        stations = (station(), station("station-b"))
        self.assertEqual(self.plan(prep(equipment=stations))["total_minutes"], 81)
        short = self.plan(prep(equipment=stations, available_minutes=54))
        self.assertEqual(short["eligibility"], "unresolved")
        self.assertIn("parallel station capacity and authorization", short["uncertainties"])
        self.assertEqual(self.plan(prep(equipment=stations, parallel_stations=YES))["total_minutes"], 54)
        with self.assertRaisesRegex(ValueError, "share equipment or staff"):
            self.plan(prep(equipment=(stations[0], replace(stations[1], resources=stations[0].resources)),
                           parallel_stations=YES))

    def test_permissions_environment_and_competence_have_distinct_evidence(self):
        scene = prep(authorized=NO, location_access=NO, environment=NO, competence={})
        plan = self.plan(scene)
        self.assertIn("actor, role and owner authorization", plan["blocked"])
        self.assertIn("location and workspace access", plan["blocked"])
        self.assertIn("environmental suitability", plan["blocked"])
        self.assertIn("competence: culinary-rank-2", plan["uncertainties"])
        self.assertEqual(self.plan(prep(competence={}))["eligibility"], "unresolved")
        recipe = fixture(self.catalog)
        recipe["environmental_restrictions"] = ["enclosed-hearth"]
        self.assertEqual(self.plan(recipe=recipe)["eligibility"], "unresolved")
        self.assertEqual(self.plan(prep(prerequisites={"enclosed-hearth": YES}), recipe)["eligibility"], "eligible")
        self.assertIn("dietary compatibility", self.plan(prep(dietary_restrictions=frozenset({"allergy"}),
                                                               dietary_review=NO))["blocked"])

    def test_proposals_and_magical_techniques_are_inactive(self):
        plan = plan_preparation(self.catalog, "rustic-hearth-bread", prep())
        self.assertIn("prospective recipe", plan["blocked"])
        recipe = fixture(self.catalog)
        recipe["techniques"] = ["mana-infusion"]
        self.assertIn("special effects and magical preparation are outside this release",
                      self.plan(recipe=recipe)["blocked"])


class CulinaryResolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog(ROOT)

    def resolve(self, rule, *, mode="uncertain-preparation", previous_ids=(), scene=None, seed=0, **extensions):
        recipe = fixture(self.catalog)
        plan = plan_preparation(self.catalog, RECIPE, scene or prep(), fixture_recipe=recipe)
        context = {
            "active_persona": "fixture-persona", "authorized_play": True, "prerequisites_met": True,
            "positioning_verified": True, "action_available": True, "authorized_actors": ["fixture-cook"],
            "verified_targets": [RECIPE], "verified_rules": [RULE, "fixture seasoning", "fixture mastery",
                                                              "fixture interruption", "fixture quality"],
            **extensions,
        }
        return resolve_cooking(self.catalog, plan, check_id="fixture-check", technique="simmering", mode=mode,
                               rule=rule, context=context, rng=Random(seed), previous_ids=previous_ids, fixture_recipe=recipe)

    def test_sourced_threshold_and_check_receipt_with_no_effects(self):
        rule = CookingRule(RULE, threshold=15, tie_succeeds=True, modifiers={"seasoning": 2},
                           modifier_refs={"seasoning": "fixture seasoning"}, quality_by_result={"succeeded": "good"})
        before = deepcopy(rule)
        receipt = self.resolve(rule, quality_ruling_ref="fixture quality",
                               operation_id="synthetic-operation", claim_id="synthetic-cooking-claim")
        self.assertEqual((receipt["operation_id"], receipt["claim_id"]),
                         ("synthetic-operation", "synthetic-cooking-claim"))
        self.assertEqual((receipt["check"]["roll"], receipt["check"]["total"], receipt["check"]["threshold"]),
                         (13, 15, 15))
        self.assertEqual((receipt["outcome"], receipt["quality"]), ("succeeded", "good"))
        self.assertEqual(receipt["check"]["source"], "supplied-roller")
        self.assertEqual(rule, before)
        forbidden = {"hp", "mp", "xp", "rank", "relationship", "financial_transaction_refs", "damage",
                     "inventory_transaction_refs", "campaign_time", "condition", "consumed", "effects"}
        self.assertFalse(forbidden & receipt.keys())
        self.assertIsNone(receipt["actual_servings"])
        self.assertIsNone(receipt["wasted_or_unusable_servings"])

    def test_missing_rules_modifiers_wrong_persona_and_replay_are_rejected(self):
        rule = CookingRule(RULE, threshold=12, tie_succeeds=True, modifiers={"seasoning": 2})
        with self.assertRaisesRegex(ValueError, "modifiers need verified sources"):
            self.resolve(rule)
        with self.assertRaisesRegex(ValueError, "persona mismatch"):
            self.resolve(rule, active_persona="someone-else")
        with self.assertRaisesRegex(ValueError, "already resolved"):
            self.resolve(rule, previous_ids=("fixture-check",))
        with self.assertRaisesRegex(ValueError, "governing rule"):
            self.resolve(replace(rule, ruling_ref="unknown rule"))
        with self.assertRaisesRegex(ValueError, "own reviewed ruling"):
            self.resolve(replace(rule, quality_by_result={"succeeded": "good"}))

    def test_no_automatic_critical_or_failure_effects(self):
        seed = next(value for value in range(100) if Random(value).randint(1, 20) == 20)
        receipt = self.resolve(CookingRule(RULE, threshold=21, tie_succeeds=True), seed=seed)
        self.assertEqual((receipt["check"]["roll"], receipt["outcome"], receipt["quality"]), (20, "failed", None))
        seed = next(value for value in range(100) if Random(value).randint(1, 20) == 1)
        receipt = self.resolve(CookingRule(RULE, threshold=1, tie_succeeds=True), seed=seed)
        self.assertEqual((receipt["check"]["roll"], receipt["outcome"]), (1, "succeeded"))
        self.assertIsNone(receipt["wasted_or_unusable_servings"])

    def test_routine_interruption_and_blocked_work_require_no_roll(self):
        rule = CookingRule(RULE)
        routine = self.resolve(rule, mode="routine-proven-work", routine_proof_ref="fixture mastery")
        self.assertEqual((routine["outcome"], routine["check"]), ("routine", None))
        with self.assertRaisesRegex(ValueError, "demonstrated competence"):
            self.resolve(rule, mode="routine-proven-work")
        interrupted = self.resolve(rule, mode="interrupted-preparation", interruption_ref="fixture interruption")
        self.assertEqual((interrupted["outcome"], interrupted["check"]), ("interrupted", None))
        refused = self.resolve(rule, mode="insufficient-prerequisites", scene=prep(authorized=NO))
        self.assertEqual((refused["outcome"], refused["check"]), ("ineligible", None))

"""Applied culinary reviews use disposable scene evidence and the original owners."""
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction
import json
from pathlib import Path
from shutil import copyfile, copytree
from tempfile import TemporaryDirectory
import unittest

from scripts.campaign_calendar import CampaignMoment
from scripts.culinary_education import (LearningEvidence, competence_evidence, qualification_review,
                                        recipe_familiarity, review_book, review_learning, review_rank)
from scripts.culinary_equipment import Kitchen, KitchenStation, Reservation, review_stations
from scripts.culinary_ingredients import ingredient_lot, review_sourcing, stage_gathered_lot, stage_harvest
from scripts.culinary_meals import (Batch, Consumption, batch_view, meal_experience, review_meal_relationship,
                                   stage_consumption, stage_cooked_batch)
from scripts.culinary_practice import Disclosure, load_practice, prepare_scene, review_owner_changes
from scripts.culinary_preferences import MenuIngredient, Preference, Profile, menu_compatibility, preference_context
from scripts.culinary_preservation import Processing, Storage, StorageRule, review_storage, stage_preservation
from scripts.culinary_system import CookingRule, culinary_context, load_catalog, resolve_cooking
from scripts.ecology import Outcome
from scripts.inventory import Inventory, Item, apply
from scripts.magic_education import ReadingGrant
from scripts.relationships import calculate_relationship_delta
from test_culinary_system import COUNT, NO, RECIPE, ROOT, RULE, YES, fixture, prep, requirement

NOW = CampaignMoment(862, 302, 15, 45)
LATER = NOW.add(minutes=27)
COOK = "fixture-cook"
DUSK = "fixture-persona"
REF = YES.refs[0]
GRAIN = Item("grain", "barley", "piece", 9, COOK, condition="fresh", living=False)
STORAGE = Storage(condition="sound", source_ref=REF, temperature="cool", moisture="dry",
                  container_condition="sound", processing_state="cooked")


def inventory_context(*, items, new=(), actor=COOK, persona=DUSK):
    return {"authorized_play": True, "resolved": True, "verified_evidence": [REF],
            "authorized_items": [*items, *new], "reachable_items": items,
            "verified_work": True, "verified_acquisitions": new, "authorized_operators": [actor],
            "active_persona": persona, "authorized_diners": [actor], "verified_checks": ["cooking-check"]}


def station():
    return KitchenStation("hearth", frozenset({"boiling-vessel", "controlled-heat-source"}), 6, 1,
                          YES, YES, REF, frozenset({"cauldron"}), YES, YES, YES, YES, YES)


def reserve(ident="slot", workers=None, **fields):
    return Reservation(id=ident, workers=workers or frozenset({COOK}), **{
        "station": "hearth", "start": NOW, "end": LATER, "resources": frozenset(), "authorized": YES, **fields,
    })


class PracticeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = load_catalog(ROOT)
        cls.data = load_practice(ROOT, cls.original)
        definition = fixture(cls.original)
        definition.update(status="established", provenance="historical", visibility="public",
                          ingredients=[requirement("grain", "barley", 4, condition="fresh")])
        # The established example exists only in this disposable projection.
        cls.catalog = replace(cls.original, recipes={**cls.original.recipes, RECIPE: definition})

    def test_education_books_rank_and_independent_techniques(self):
        education = self.data["education"]
        self.assertEqual(education["ranks"][9]["title"], "Grandmaster Chef")
        self.assertEqual(len(self.data["books"]), 20)
        book_id = "fire-salt-and-the-hearth"
        copy = Item("copy", book_id, "book", 1, "library")
        grant = ReadingGrant(COOK, DUSK, "copy", "on-site", REF, True, True, True, True)
        self.assertIsNone(review_book(self.data, book_id, actor=COOK, persona=DUSK, copy=copy,
                                      grant=None)["study_ready"])
        with self.assertRaises(ValueError):
            review_book(self.data, book_id, actor=COOK, persona="another", copy=copy,
                        grant=grant, verified_sources=(REF,))
        read = review_book(self.data, book_id, actor=COOK, persona=DUSK, copy=copy, grant=grant, verified_sources=(REF,))
        lesson = LearningEvidence("lesson", COOK, DUSK, "textbook-reading", NOW, LATER, YES,
                                  recipe=RECIPE, outcome="completed", study_points=3, reading=read)
        practice = replace(lesson, id="practice", method="practice", outcome="demonstrated", equipment=YES,
                           assessed_stage="competent", feedback_ref=REF, technique="simmering", quality="good")
        args = {"actor": COOK, "persona": DUSK, "authorized": True, "verified_sources": (REF,)}
        theory = review_learning(self.catalog, education, lesson, **args)
        self.assertEqual(theory["channel"], "theory")
        self.assertEqual(review_learning(self.catalog, education, replace(lesson, reading=None), **args)["status"],
                         "unresolved")
        hands_on = review_learning(self.catalog, education, practice, **args)
        with self.assertRaises(ValueError):
            review_learning(self.catalog, education, practice, previous_ids=("practice",), **args)
        args = {"actor": COOK, "persona": DUSK, "current_rank": None, "proposed_rank": "culinary-rank-2",
                "claim_id": "promotion", "reviews": (theory, hands_on)}
        self.assertIsNone(review_rank(education, **args)["current_rank"])
        self.assertEqual(review_rank(education, **args, assessment=YES,
                                     threshold={"points": 1, "source_ref": REF, "approved": False})["status"],
                         "unresolved")
        self.assertEqual(review_rank(education, **args, assessment=YES)["status"], "reviewable")
        with self.assertRaises(ValueError):
            review_rank(education, **args, previous_ids=("promotion",), assessment=YES)
        ranked = competence_evidence(self.catalog, education, rank_review=("culinary-rank-8", YES),
                                     techniques=(("simmering", "competent", YES), ("roasting", "theoretical", YES),
                                                 ("mana-infusion", "mastered", YES)))
        self.assertEqual(set(ranked) & self.catalog.ids("techniques"), {"simmering"})
        self.assertEqual(qualification_review(activity="kitchen", jurisdiction="town", permission=None,
                                              at=NOW.stamp()), "unverified")
        experience = recipe_familiarity(self.catalog, RECIPE, actor=COOK, persona=DUSK,
                                       reviews=(theory, hands_on), practice=YES)
        self.assertTrue(experience["theoretical"] and experience["practiced"])
        self.assertFalse(experience["mastered"] or experience["instructions_accessible"])
        signature = recipe_familiarity(self.catalog, RECIPE, actor=COOK, persona=DUSK,
                                      reviews=(hands_on, {**hands_on, "id": "second"}), mastery=YES, signature=YES)
        self.assertTrue(signature["mastered"] and signature["signature"])

    def test_ingredients_harvest_title_and_source_quantities(self):
        ingredient = self.data["ingredient-catalog"]["barley"]
        self.assertIsNone(ingredient["rarity"])
        self.assertIsNone(ingredient_lot(ingredient, GRAIN, access=YES, unit=COUNT, measurement_ref=REF).access.value)
        with self.assertRaises(ValueError):
            ingredient_lot(ingredient, replace(GRAIN, owner=None), access=YES, unit=COUNT, measurement_ref=REF)
        spoiled = ingredient_lot(ingredient, replace(GRAIN, condition="spoiled"), access=YES, unit=COUNT,
                                  edibility=YES, measurement_ref=REF)
        self.assertFalse(spoiled.access.value)
        facts = dict.fromkeys(("legal", "specimen", "usable", "tools", "competence", "processing", "storage",
                               "owner_permission", "yield_evidence"), YES)
        registry = self.data["ingredients"]
        self.assertEqual(review_sourcing(registry, "hunting", **facts, authorized=True)["status"], "unresolved")
        self.assertEqual(review_sourcing(registry, "hunting", **facts, authorized=True, true_dragon=True)["status"],
                         "ineligible")
        verified = review_sourcing(registry, "hunting", **facts, authorized=True, unit="piece", quantity=2)
        receipt = Outcome("harvest", "claim-a", "harvest", "wildlife", COOK, "owner.md", (REF,), 1,
                          (862, 302, "16:12"), "material", "piece", 2, "specimen-a")
        target = {"sapience": "non-sapient", "record_kind": "individual"}
        self.assertEqual(stage_harvest(verified, receipt, target=target, supported_yield=3, elapsed=27,
                                       verified_evidence=(REF,)), receipt)
        with self.assertRaises(ValueError):
            stage_harvest(verified, replace(receipt, event_id="again", claim_id="claim-b", sequence=2),
                          target=target, supported_yield=3, elapsed=27, verified_evidence=(REF,), previous=(receipt,))

    def test_gathered_lot_needs_yield_and_separate_title(self):
        registry = self.data["ingredients"]
        facts = dict.fromkeys(("legal", "specimen", "usable", "tools", "competence", "processing", "storage",
                               "owner_permission", "yield_evidence"), YES)
        reviewed = review_sourcing(registry, "gardening", **facts, authorized=True, unit="piece", quantity="3/2")
        output = replace(GRAIN, quantity=reviewed["quantity"])
        context = inventory_context(items=(), new=("grain",))
        options = {"inventory_id": "garden", "event_id": "garden-event", "sequence": 1, "at": NOW,
                   "evidence": (REF,)}
        with self.assertRaises(ValueError):
            stage_gathered_lot(reviewed, self.data["ingredient-catalog"]["barley"], Inventory(()),
                               output, context=context, **options)
        stock = Inventory(())
        receipt = stage_gathered_lot(reviewed, self.data["ingredient-catalog"]["barley"], stock,
                                     replace(output, quantity=Fraction(output.quantity)),
                                     context={**context, "verified_harvest_title": ["grain"]}, **options)
        self.assertEqual(receipt.after[0].quantity, Fraction(3, 2))
        self.assertFalse(stock.items)

    def test_kitchen_capacity_staff_tools_and_runic_gates(self):
        kitchen = Kitchen("site", "operational", "camp-equipment", YES, (station(),))
        registry = self.data["equipment"]
        result = review_stations(self.catalog, registry, kitchen, (reserve(),))
        self.assertEqual(result["stations"][0].serving_capacity, 6)
        for invalid in (replace(kitchen, state="planned"), replace(kitchen, access=NO),
                        replace(kitchen, category="runic-kitchen")):
            self.assertFalse(review_stations(self.catalog, registry, invalid, (reserve(),))["stations"])
        self.assertFalse(review_stations(self.catalog, registry, kitchen,
                                         (reserve(workers=frozenset({"one", "two"})),))["stations"])
        shared = reserve("other-slot", station="other-hearth", resources=frozenset({"cauldron"}),
                         workers=frozenset({"other-cook"}))
        self.assertEqual(review_stations(self.catalog, registry, kitchen, (reserve(),), existing=(shared,))[
            "restrictions"]["slot"]["conflicts"], ("other-slot",))
        later = replace(shared, start=LATER, end=LATER.add(minutes=15))
        self.assertTrue(review_stations(self.catalog, registry, kitchen, (reserve(),), existing=(later,))["stations"])

    def test_preservation_conservation_storage_and_replay(self):
        definition = {**self.data["ingredient-catalog"]["barley"], "preservation": ["drying"]}
        registry = self.data["preservation"]
        stock = Inventory((GRAIN,))
        output = replace(GRAIN, item_id="dried", condition="dried", quantity=3)
        process = Processing("drying", NOW, LATER, COOK, YES, YES, YES, YES,
                             replace(STORAGE, method="drying"), GRAIN.item_id, 4, 1, output)
        args = {"inventory_id": "process", "event_id": "drying-event", "sequence": 1, "evidence": (REF,),
                "context": inventory_context(items=("grain",), new=("dried",))}
        receipt = stage_preservation(registry, definition, stock, process, **args)
        self.assertEqual({i.item_id: i.quantity for i in receipt.after}, {"grain": 5, "dried": 3})
        with self.assertRaises(ValueError):
            stage_preservation(registry, definition, stock, replace(process, amount=5), **args)
        with self.assertRaises(ValueError):
            stage_preservation(registry, definition, apply(stock, receipt), process, **args)
        rule = StorageRule(30, "cool", "dry", "sound", "cooked", "fresh", None, REF)
        parameters = {"stored_at": NOW, "as_of": LATER, "verified_sources": (REF,)}
        self.assertEqual(review_storage(registry, definition, GRAIN, STORAGE, rule=rule, **parameters)["status"],
                         "unresolved")
        self.assertEqual(review_storage(registry, definition, GRAIN, STORAGE, authorized=True, **parameters)["status"],
                         "unresolved")
        self.assertEqual(review_storage(registry, definition, GRAIN, STORAGE, authorized=True, rule=rule,
                                        **parameters)["status"], "within-reviewed-period")
        self.assertFalse(review_storage(registry, definition, GRAIN, STORAGE, authorized=True, rule=rule,
                                        **{**parameters, "as_of": LATER.add(minutes=5)})["loss_recorded"])

    def test_individual_claims_dietary_compatibility_and_scoped_context(self):
        diagnosed = Preference("allergy", COOK, "allergy", "nuts", "established-restriction", REF, frozenset({DUSK}))
        choice = Preference("choice", COOK, "favorite-dish", "soup", "observed-choice", REF, frozenset({DUSK}))
        profile = Profile(COOK, "character-owner.md", (diagnosed, choice))
        self.assertEqual(preference_context(profile, "another", verified_sources=(REF,))["status"], "unknown")
        self.assertEqual(preference_context(profile, DUSK, verified_sources=(REF,))["preferences"][1]["status"],
                         "observation")
        options = (MenuIngredient("bread", frozenset({"nuts"})),)
        self.assertEqual(menu_compatibility(profile, DUSK, options, verified_sources=(REF,))["status"], "incompatible")
        alternate = (MenuIngredient("fruit", frozenset(), "bread", YES),)
        self.assertEqual(menu_compatibility(profile, DUSK, alternate)["status"], "unresolved")
        self.assertEqual(menu_compatibility(profile, DUSK, alternate, coverage=YES, verified_sources=(REF,))["status"],
                         "compatible")
        snap = Disclosure(DUSK, COOK, "rank", YES, {"rank": "culinary-rank-3", "private_notes": "locked"})
        args = {"section": "rank", "subject": COOK, "disclosures": (snap,), "verified_sources": (REF,)}
        self.assertEqual(culinary_context(ROOT, "another", **args)["status"], "unknown")
        self.assertEqual(culinary_context(ROOT, DUSK, **args)["records"], [{"rank": "culinary-rank-3"}])
        self.assertEqual(culinary_context(ROOT, DUSK, section="books")["status"], "unknown")

    def test_invalid_catalog_data_is_rejected_in_a_disposable_copy(self):
        with TemporaryDirectory() as directory:
            temporary = Path(directory)
            copytree(ROOT / "state/culinary", temporary / "state/culinary")
            copyfile(ROOT / "index.json", temporary / "index.json")
            paths = {"docs/culinary-system.md", "docs/seasonal-life.md", "docs/inventory-system.md"}
            for key in ("ingredient-catalog", "practice-references"):
                for row in self.data[key].values():
                    paths.update(row["source_refs"])
            for path in paths:
                target = temporary / path
                target.parent.mkdir(parents=True, exist_ok=True)
                copyfile(ROOT / path, target)
            equipment = temporary / "state/culinary/equipment.json"
            content = json.loads(equipment.read_text())
            for change in (
                {"capabilities": ["unapproved-capability"]},
                {"owner_refs": ["some-owner"]},
                {"id": content["equipment"][1]["id"]},
            ):
                invalid = deepcopy(content)
                invalid["equipment"][0].update(change)
                equipment.write_text(json.dumps(invalid))
                with self.subTest(change=change), self.assertRaises(ValueError):
                    load_practice(temporary, self.original)

    def test_complete_scene_and_independent_diner_experiences(self):
        kitchen = Kitchen("site", "operational", "camp-equipment", YES, (station(),))
        possible = ingredient_lot(self.data["ingredient-catalog"]["barley"], GRAIN, access=YES, unit=COUNT,
                                  measurement_ref=REF, edibility=YES, processing_state="cut")
        scene = prep(servings=6, ingredients=(possible,), equipment=(), available_minutes=27,
                     competence={"clean-cut": YES})
        plan = prepare_scene(self.catalog, self.data, RECIPE, scene, start=NOW, end=LATER, kitchen=kitchen,
                             reservations=(reserve(),), rank_review=("culinary-rank-2", YES),
                             techniques=(("simmering", "competent", YES),))
        self.assertEqual(plan["eligibility"], "eligible")
        check = resolve_cooking(self.catalog, plan, check_id="cooking-check", technique="simmering",
                                mode="routine-proven-work", rule=CookingRule(RULE, quality_by_result={"routine":"good"}),
                                context={
                                    "active_persona": DUSK, "authorized_play": True, "prerequisites_met": True,
                                    "positioning_verified": True, "action_available": True,
                                    "authorized_actors": [COOK], "verified_targets": [RECIPE],
                                    "verified_rules": [RULE], "quality_ruling_ref": RULE, "routine_proof_ref": RULE,
                                    "operation_id": "cook-event", "claim_id": "cook-claim",
                                })
        stock = Inventory((GRAIN,))
        batch = Batch("broth", RECIPE, COOK, LATER, "good", ("grain",), 6, "cook-event", STORAGE)
        output = Item("broth", RECIPE, "serving", 6, COOK, condition="fresh", living=False)
        receipt = stage_cooked_batch(self.catalog, plan, check, stock, batch, output, {"grain": 4},
                                     started_at=NOW, outcome=YES, inventory_id="cook", sequence=1,
                                     evidence=(REF,), context=inventory_context(items=("grain",), new=("broth",)))
        self.assertEqual(stock.items, (GRAIN,))
        stock = apply(stock, receipt)
        self.assertEqual(batch_view(stock, batch)["remaining_servings"], 6)
        rule = StorageRule(10, "cool", "dry", "sound", "cooked", "fresh", None, REF)
        for sequence, (diner, response) in enumerate(((COOK, "delighted"), ("guest", "disappointed")), 2):
            serving = Consumption(f"meal-{diner}", "broth", diner, DUSK, 1, LATER.add(minutes=sequence), YES)
            safety = review_storage(self.data["preservation"], {}, output, STORAGE, stored_at=LATER,
                                    as_of=serving.at, rule=rule, authorized=True, verified_sources=(REF,))
            args = {"diet": {"status": "compatible"}, "storage_review": safety, "inventory_id": f"serve-{diner}",
                    "sequence": sequence, "evidence": (REF,), "context": inventory_context(items=("broth",), actor=diner)}
            consumed = stage_consumption(stock, batch, serving, **args)
            stock = apply(stock, consumed.inventory_receipt)
            with self.assertRaises(ValueError):
                stage_consumption(stock, batch, serving, **args)
            experience = meal_experience(self.catalog, batch, consumed, stock, occasion="campfire-meal",
                                         descriptors={response: YES}, factors={"freshness": YES}, verified_sources=(REF,))
            self.assertEqual((experience["quality"], experience["descriptors"]), ("good", (response,)))
            self.assertNotIn("hp", experience)
        self.assertEqual(batch_view(stock, batch)["remaining_servings"], 4)
        self.assertEqual(next(i.quantity for i in stock.items if i.item_id == "grain"), 5)

    def test_relationship_scope_repetition_and_shared_claim_gate(self):
        experience = {"id": "meal-guest", "diner": "guest", "at": LATER.stamp()}
        record = {"relationship_id": "pair", "participants": ["guest", COOK], "event_refs": [],
                  "directions": [{"perception_id": "perception", "source_id": "guest", "player_controlled": False,
                                  "non_applicable_attributes": [], "attributes": {"trust": 10}, "sentiments": []}]}
        event = {"event_id": "social-review", "relationship_id": "pair", "event_type": "shared-activity",
                 "direction_ref": "perception", "source_refs": [REF], "occurred_at": LATER.stamp(),
                 "classification": "live", "visibility": "private"}
        event["attribute_changes"] = [{"attribute": "trust", "before": 10, "base_delta": 2, "repetition": 3,
                                       **calculate_relationship_delta("trust", 10, 2, repetition=3)}]
        original = deepcopy(record)
        review = review_meal_relationship(record, event, experience, effect_claim_id="meal-meal-guest-perception",
                                          reviewed=YES, verified_sources=(REF,))
        self.assertEqual(review["preview"]["directions"][0]["attributes"]["trust"], 10)
        self.assertEqual(record, original)
        with self.assertRaises(ValueError):
            review_meal_relationship(record, event, experience, effect_claim_id="meal-meal-guest-perception", reviewed=YES,
                                     verified_sources=(REF,), previous_claims=("meal-meal-guest-perception",))
        with self.assertRaises(ValueError):
            review_owner_changes(ROOT, {}, {}, {}, (), event_id="meal", claim_id="missing")

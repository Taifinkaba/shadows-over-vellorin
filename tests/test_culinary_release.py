"""Final culinary release, using disposable evidence and original in-memory owners."""
from copy import deepcopy
from dataclasses import replace
import unittest

from scripts.culinary_catering import Service, competition_review, festival_reference, investment_shares, plan_catering, vendor_review
from scripts.culinary_commerce import (Business, Menu, MenuEntry, Price, SupplierStep, forecast, realized_report,
                                      review_menu, review_supply, stage_food_trade)
from scripts.culinary_context import ClosureClaim, closure_review, load_release, workspace_panel
from scripts.culinary_culture import local_cuisine, recipe_acquisition
from scripts.culinary_magic import Certificate, Mana, medicinal_review, monster_material, resolve_effect, review_infusion
from scripts.culinary_migration import historical_records
from scripts.culinary_meals import Batch, Consumption, stage_consumption, stage_cooked_batch
from scripts.culinary_professions import Employment, Shift, expedition_meal_review, review_employment, review_shifts
from scripts.culinary_system import CookingRule, Evidence, culinary_context, load_catalog, plan_preparation, resolve_cooking
from scripts.economy_reconciliation import Account, Book, apply as post
from scripts.inventory import Change, Inventory, Item, apply, stage
from scripts.seasonal_ecology import local_season
from scripts.living_world_play import review_close
from scripts.session_bridge import END, startup
from scripts.validate import read_json
from test_culinary_practice import COOK, DUSK, GRAIN, LATER, NOW, REF, STORAGE, inventory_context
from test_culinary_system import RECIPE, ROOT, RULE, YES, fixture, lot, prep, requirement

DOMAIN = "duskiel"


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog(ROOT)
        cls.data = load_release(ROOT, cls.catalog)

    def test_sale_stages_exact_copper_and_title_with_distinct_owners(self):
        business = Business("stall", REF, "street-food-stall", "operational", legal_owner="vendor")
        entry = MenuEntry("service", "Bread", None, ("bread",), quote=Price(7, "agreed", REF, "guest"),
                          history=(Price(5, "historical", "old-menu"),))
        menu = Menu("listing", "stall", (entry,))
        args = {"at": NOW, "opening": YES, "stock": YES, "portions": 2, "verified": (REF,), "buyer": "guest"}
        reviewed = review_menu(self.catalog, self.data, business, menu, entry.id, available_portions=2, **args)
        self.assertEqual(reviewed["total_quote_cp"], 14)
        self.assertEqual(review_menu(self.catalog, self.data, business, menu, entry.id,
                                     available_portions=None, **args)["status"], "unresolved")
        self.assertEqual(reviewed["historical_prices_cp"], (5,))
        stocked = Item("food", "bread", "serving", 2, "vendor", living=False)
        inv_context = {**inventory_context(items=("food",)), "title_authority": ["food"],
                       "verified_financial_ids": ["trade"]}
        transfer = stage(Inventory((stocked,)), inventory_id="title", event_id="shared-sale", sequence=1,
                         at=NOW.stamp(), changes=[Change("sale", "food", replace(stocked, owner="guest"))],
                         evidence=(REF,), context=inv_context, financial_ids=("trade",))
        book = Book((Account("purse", "guest", "CP", 20, 0), Account("vendor-cash", "vendor", "CP", 2, 0)))
        ledger_context = {"authorized_play": True, "completed": True, "counterparties": ["vendor"],
                          "evidence": [REF], "access": [("purse", -1), ("vendor-cash", 1)],
                          "verified_owners": {"purse": "guest", "vendor-cash": "vendor"}, "sale_verified": True}
        sale_args = {"lot_id": "food", "buyer_account": "purse", "seller_account": "vendor-cash",
                     "transaction_id": "trade", "event_id": "shared-sale", "sequence": 1, "at": NOW,
                     "proof": YES, "context": ledger_context}
        receipt = stage_food_trade(book, reviewed, transfer, **sale_args)
        self.assertEqual([row.balance for row in book.accounts], [20, 2])
        updated = post(book, receipt)
        self.assertEqual([row.balance for row in updated.accounts], [6, 16])
        self.assertEqual(realized_report(updated, account_id="vendor-cash", sale_ids=("trade",),
                                         expense_ids=())["realized_net_cp"], 14)
        with self.assertRaises(ValueError):
            stage_food_trade(updated, reviewed, transfer, **sale_args)
        with self.assertRaises(ValueError):
            realized_report(updated, account_id="purse", sale_ids=("trade",), expense_ids=())

    def test_forecast_and_supplier_partial_delivery(self):
        scenario = forecast(batches=2, servings_per_batch=6, expected_sold=8, quoted_price=9,
                            batch_costs={"ingredients": 19, "fuel": 2}, overhead={"rent": 5},
                            variable_sale_cp=1, waste=1)
        self.assertEqual((scenario["unit_cost_cp"], scenario["gross_revenue_cp"], scenario["net_forecast_cp"],
                          scenario["break_even_sales"], scenario["unsold_portions"]), ("7/2", 72, 17, 6, 3))
        steps = []
        for number, status in enumerate(("planned", "request-sent", "response-received", "agreed", "dispatched", "partial")):
            terms = {"quantity": 6, "confirmed_price_cp": 12, "payment_terms": "on receipt",
                     "delivery_site": "stall", "due": LATER} if status == "agreed" else {}
            if status == "partial":
                terms = {"quantity": 4, "delivery_site": "stall"}
            steps.append(SupplierStep(str(number), "order", "vendor", "buyer", "barley", "sack",
                                      status, NOW.add(minutes=number), YES, **terms))
        self.assertEqual(review_supply(steps, verified=(REF,))["outstanding"], 2)
        self.assertFalse(review_supply(steps, verified=(REF,))["delivery_confirmed"])
        delivered = replace(steps[-1], id="complete", status="delivered", quantity=2, at=LATER)
        self.assertTrue(review_supply([*steps, delivered], verified=(REF,))["delivery_confirmed"])
        with self.assertRaises(ValueError):
            review_supply([*steps, replace(delivered, quantity=3)], verified=(REF,))

    def test_workforce_and_catering_resource_conflicts(self):
        job = Employment("job", "vendor", COOK, "line-cook", "festival", ("cooking",), "active", YES, YES, YES,
                         qualifications=("knife-check",), agreed_compensation_cp=20, schedule_ref=REF)
        self.assertEqual(review_employment(self.data, job, verified=(REF,))["status"], "unresolved")
        accepted = review_employment(self.data, job, verified=(REF,), qualifications=("knife-check",))
        self.assertIsNone(accepted["recognized_rank"])
        shift = Shift("shift", COOK, "job", "manager", "hearth", "event", NOW, LATER, frozenset({"pot"}), YES, YES, YES)
        review_args = {"jobs": {"job": accepted}, "verified": (REF,), "station_capacity": {"hearth": 1}}
        with self.assertRaises(ValueError):
            review_shifts((shift, replace(shift, id="overlapping")), **review_args)
        valid = review_shifts((shift,), **review_args)
        self.assertEqual(valid["shifts"], (shift,))
        self.assertFalse(review_shifts((replace(shift, company="crossroads-company"),), **review_args)["shifts"])
        plan = {"recipe": "broth", "eligibility": "eligible", "intended_servings": 6, "total_minutes": 20,
                "proposed_batch_count": 1, "proposed_allocation": [{"lot":"barley","quantity":"4"}]}
        service = Service("service", "broth", "stew", "stall", 6, plan, NOW, LATER, frozenset({"hearth","pot"}),
                          ("supplier",), ("shift",))
        args = {"event": "test-event", "start": NOW, "end": LATER, "attendance": 6, "inventory_quantities": {"barley":3}}
        result = plan_catering(services=(service,), shifts={"shift": shift}, **args)
        self.assertIn("stock:barley", result["missing"])
        self.assertIn("service:delivery:supplier", result["unresolved"])
        self.assertEqual(result["production"]["service"]["batches"], 1)
        overlaps = plan_catering(services=(service, replace(service, id="other")), **args)
        self.assertEqual(overlaps["production"], {})
        elsewhere = replace(service, id="separate-stall", station_resources=frozenset({"other-hearth"}),
                            staff_refs=("other-shift",))
        concurrent = plan_catering(services=(service, elsewhere), shifts={"shift": shift,
                                   "other-shift": replace(shift, id="other-shift", station="other-hearth")}, **args)
        self.assertIn("separate-stall:overlapping-resources", concurrent["missing"])
        self.assertFalse(competition_review(self.data, kind="breadmaking", criteria=("flavor",))["scheduled"])
        vendor = vendor_review(organizer="event", vendor="seller", application="request", action="rent", space="plot",
                               status="rental", proof=YES, verified=(REF,))
        self.assertEqual(vendor["sales_owner"], "seller")
        self.assertFalse(vendor["committed"])
        self.assertEqual(investment_shares((("a","one", 3),("b","two",9)),
                         verified=(("a","one","event"),("b","two","event")), expected_owner="event"),
                         {"a":"1/4", "b":"3/4"})

    def test_provenance_context_and_festival_privacy(self):
        self.assertGreater(len(self.catalog.recipes), 30)
        local = local_cuisine(self.data["regional"], location="rivermere-league", season="spring")
        self.assertEqual(local[0]["status"], "prospective")
        self.assertIsNone(local[0]["available_stock"])
        self.assertEqual(culinary_context(ROOT, DOMAIN, section="regional-cuisine")["status"], "unknown")
        self.assertIsNone(self.catalog.recipes["grilled-river-trout"]["region_refs"])
        card = workspace_panel(ROOT, "recipe-catalog", gm=True, persona=None, subject="grilled-river-trout")
        self.assertEqual(card["cards"][0]["knowledge_status"], "prospective")
        self.assertEqual(card["cards"][0]["certified_effects"], ())
        with self.assertRaises(ValueError):
            workspace_panel(ROOT, "recipe-catalog", gm=False, persona=None)
        dusk, venom = [festival_reference(ROOT, p, gm=True) for p in ("duskiel", "venom")]
        self.assertEqual((dusk["proposed_delivery_day"]["day"], dusk["opening_day"]["day"], dusk["closing_day"]["day"]),
                         (359, 361, 365))
        self.assertEqual(dusk["status"], "completed")
        dusk, venom = dusk["original_plan"], venom["original_plan"]
        self.assertEqual((dusk["proposed_staff"], dusk["base_budget_cp"], dusk["contingency_cp"],
                          dusk["maximum_budget_cp"], dusk["recorded_aggregate_transfers_cp"]),
                         (95, 758000, 92000, 850000, 0))
        self.assertEqual((dusk["own_proposed_contribution_cp"], venom["own_proposed_contribution_cp"]), (100000, 750000))
        self.assertEqual(dusk["historical_correspondence_expense_cp"], 560)
        self.assertNotIn("own_proposed_contribution_cp", festival_reference(ROOT, DOMAIN))
        historic = culinary_context(ROOT, DOMAIN, section="historical-references", gm=True)
        self.assertEqual(historic["owner_updates"], ())
        self.assertEqual(culinary_context(ROOT, "venom", section="historical-references", subject="day276-dinner",
                                          gm=True)["records"], [])
        self.assertNotIn("culinary", startup(ROOT))
        self.assertIn("culinary", startup(ROOT, culinary_query={"section":"known-recipes"}))
        c = ClosureClaim("event", "claim", "inventory", "owner.md", NOW)
        self.assertEqual(closure_review((c,), at=NOW, verified_events=("event",)), (("event","inventory","claim","owner.md"),))
        with self.assertRaises(ValueError):
            closure_review((c, c), at=NOW, verified_events=("event",))
        with self.assertRaises(ValueError):
            closure_review((replace(c, at=LATER),), at=NOW, verified_events=("event",))
        checkpoint = read_json(ROOT / "state/checkpoint.json")
        report = {**dict.fromkeys(END, "Reviewed for this fixture"), "checkpoint": checkpoint}
        close = review_close(ROOT, report, checkpoint, stopped=True, authorized_play=True, culinary_claims=(c,), culinary_events=("event",))
        self.assertEqual(close["private_candidates"]["culinary"], (("event","inventory","claim","owner.md"),))
        self.assertEqual(close["checkpoint"], checkpoint)
        with self.assertRaisesRegex(ValueError, "missing verified culinary effects"):
            review_close(ROOT, report, checkpoint, stopped=True, authorized_play=True, culinary_claims=(c,), culinary_events=("event",),
                         candidate_review={"expected":()})
        with self.assertRaises(ValueError):
            recipe_acquisition(self.catalog, actor=COOK, persona=DUSK, recipe_id="grilled-river-trout",
                               method="instruction", event_id="learning", access=YES, proof=YES, verified=(REF,))

    def test_constrained_expedition_and_duplicate_historical_source(self):
        row = prep(servings=6, location="camp")
        scene = local_season(NOW, location_id="camp")
        plan = {"actor":COOK,"persona":DUSK,"eligibility":"eligible","total_minutes":20}
        with self.assertRaises(ValueError):
            expedition_meal_review(ROOT, scene, replace(row, location="elsewhere"), plan, scope="camp", elapsed_end=LATER)
        evidence = {"route_access":YES,"workspace":YES,"verified_provisions":YES,"verified":(REF,)}
        result = expedition_meal_review(ROOT, scene, row, plan, scope="camp", elapsed_end=LATER, **evidence)
        self.assertEqual(result["status"], "reviewable")
        self.assertIsNone(result["supplies_consumed"])
        self.assertIsNone(result["departure"])
        guard = {"activity_id":"guard","current_status":"scheduled","planned_start":NOW.stamp(),
                 "estimated_duration":10,"actor_ids":[COOK],"exclusive":True,"location_id":"camp"}
        with self.assertRaises(ValueError):
            expedition_meal_review(ROOT, scene, row, plan, scope="camp", elapsed_end=LATER,
                                   actor_commitments=(guard,), **evidence)
        data = read_json(ROOT / "state/culinary/historical-references.json")
        duplicate = deepcopy(data["references"][0])
        duplicate["id"] = "duplicate-history"
        data["references"].append(duplicate)
        index = {row["id"]:row for row in read_json(ROOT / "index.json")["entries"]}
        with self.assertRaisesRegex(ValueError, "duplicated"):
            historical_records(ROOT,data,index)

    def test_certified_fixture_requires_finite_mana_and_exact_consumption(self):
        cert = Certificate("cert", RULE, RECIPE, "mana-infusion", "barley", "piece", 4,
                           "hearth", "mp-restoration", 8, 0, 3, 6, "vessel", "on-consumption",
                           frozenset({"human"}), frozenset({"restricted"}), "meal-mp", NOW, None, "engineering", "material")
        recipe = fixture(self.catalog)
        recipe.update(status="established", provenance="historical", visibility="public",
                      ingredients=[requirement("grain","barley",4,condition="fresh")],
                      techniques=["mana-infusion"], culinary_properties=["enchanted"], magical_certification_refs=["cert"])
        catalog = replace(self.catalog, recipes={**self.catalog.recipes, RECIPE:recipe})
        prepared = prep(servings=6, ingredients=(lot(ident="grain", material="barley", quantity=9, condition="fresh"),),
                        competence={"mana-infusion":YES,"culinary-rank-2":YES,"clean-cut":YES})
        self.assertEqual(plan_preparation(catalog, RECIPE, prepared)["eligibility"], "ineligible")
        refs = (REF, RULE, "cert", "engineering", "material")
        args = dict(actor=COOK, persona=DUSK, practitioner=YES, equipment=YES, maintenance=YES, ingredient=YES,
                    lot_id="grain", material="barley", unit="piece", quantity=4, edibility=YES,
                    mana=Mana("vendor", "vessel-1", "vessel", 5, 10), access=YES, batches=1, servings=6,
                    at=LATER, equipment_id="hearth", production_event="magic-cook", operation_ref=RULE,
                    verified=refs, authorized=True)
        infusion = review_infusion(cert, **args)
        for overrides in ({"edibility":Evidence()}, {"mana":replace(infusion.before,current=2)}, {"verified":(REF,RULE)}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                review_infusion(cert, **{**args, **overrides})
        self.assertEqual((infusion.before.current, infusion.after.current), (5, 2))
        plan = plan_preparation(catalog, RECIPE, prepared, infusion=infusion)
        self.assertEqual(plan["eligibility"], "eligible")
        check = resolve_cooking(catalog, plan, check_id="cooking-check", technique="mana-infusion",
                                mode="routine-proven-work", rule=CookingRule(RULE, quality_by_result={"routine":"good"}),
                                context={"active_persona":DUSK,"authorized_play":True,"prerequisites_met":True,
                                         "positioning_verified":True,"action_available":True,
                                         "authorized_actors":[COOK],"verified_targets":[RECIPE],"verified_rules":refs,
                                         "quality_ruling_ref":RULE,"routine_proof_ref":RULE,"operation_id":"magic-cook",
                                         "claim_id":"cooking-effect"}, infusion=infusion)
        self.assertEqual(check["quality"], "good")
        stock = Inventory((GRAIN,))
        batch = Batch("meal", RECIPE, COOK, LATER, "good", ("grain",), 6, "magic-cook", STORAGE)
        output = Item("meal", RECIPE, "serving", 6, COOK, condition="fresh", living=False)
        receipt = stage_cooked_batch(catalog, plan, check, stock, batch, output, {"grain":4},
                                     started_at=NOW, outcome=YES, inventory_id="cook", sequence=1,
                                     evidence=(REF,), context=inventory_context(items=("grain",),new=("meal",)))
        stock = apply(stock, receipt)
        diner = Consumption("eat", "meal", COOK, DUSK, 1, LATER, YES)
        consumed = stage_consumption(stock, batch, diner, diet={"status":"compatible"},
                                     storage_review={"status":"unresolved"}, inventory_id="serving", sequence=2,
                                     evidence=(REF,), context=inventory_context(items=("meal",)), freshness=YES)
        stock = apply(stock, consumed.inventory_receipt)
        args = {"recipient_type":"human","traits":(), "activation":"on-consumption","authorized":True,"at":LATER,
                "effect_claim":"culinary-effect-eat-cert","mana_receipts":(("magic-cook",infusion.before,infusion.after),),
                "verified":refs,"recipient_clearance":YES,"original_resource":(COOK,"mp",9,10)}
        effect = resolve_effect(infusion, batch, consumed, stock, **args)
        self.assertEqual((effect["resource"], effect["proposed_after"]), ("mp",10))
        for overrides in ({"mana_receipts":()}, {"applied_claims":("culinary-effect-eat-cert",)},
                          {"active_effects":((COOK,"meal-mp",None),)}, {"traits":("restricted",)},
                          {"original_resource":(COOK,"mp",None,10)}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                resolve_effect(infusion, batch, consumed, stock, **{**args, **overrides})
        self.assertEqual(monster_material(eligible=True, target={"true_dragon":True},
                         legal=YES, edibility=YES, research=YES, verified=refs)["status"], "prohibited")
        self.assertIsNone(medicinal_review(documented="suspected-illness", exposure=Evidence(), illness=Evidence())["mechanical_change"])

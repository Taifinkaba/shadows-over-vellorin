"""Fixtures for equipment, environmental progression and private session boundaries."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.campaign_calendar import CampaignMoment
from scripts.campaign_context import build_context
from scripts.combat_resolution import Combatant, Encounter, apply_receipt
from scripts.clothing import ClothingCatalog, DIRECTORY, ROOT, maintenance_request, wardrobe_context, wetness_label
from scripts.environmental_exposure import Exposure, OUTDOORS, shielding, stage_clothing_service
from scripts.inventory import Container, Inventory, Item, apply
from scripts.living_travel import Trip, clothing_inputs
from scripts.validate import read_json

AT = CampaignMoment(8, 95, 10)
ACTOR = "field-scout"
EVIDENCE = ("synthetic-play", "profile-source", "measured-fit", OUTDOORS["source_ref"],
            "tent-observed", "tested-charm", "warmth", "armor-layout")
FIT = {"fit": "custom-fitted", "source_ref": "measured-fit"}
BODY = dict(species="winged-person", features=["wings"], regions={"torso": 0.65, "wings": 0.35},
            measurements_cm={"height": 165, "chest": 90}, mass_kg=66, proportions=None,
            source_ref="synthetic private owner")
PHYSIOLOGY = dict(comfort_low_c=17, comfort_high_c=26, health_offset_c=0, heat_resistance_c=0,
                  cold_resistance_c=0, native_insulation_clo=0.1, stress_degree_hours=8, danger_degree_hours=22,
                  recovery_degree_hours_per_hour=9, source_ref="profile-source", status="approved-simulation")
TENT = dict(kind="tent", rain_block=1, wind_block=0.75, shade=1,
            temperature_offset_c=0.5, ventilation=0.4, source_ref="tent-observed")


def garment(ident, slot, layer, insulation, *, coverage=None, waterproof=0.05, breathability=0.75):
    return dict(definition_id=ident, name=ident.title(), description="Synthetic garment", category="travel",
                slot=slot, layer=layer, coverage=coverage or {"torso": 1}, materials=["linen"],
                color=None, style=None, size_label="tailored", size_system="test-convention",
                measurements_cm={"chest": [82, 101]}, species=["winged-person"],
                required_features=[], blocked_features=[], source_ref="synthetic source",
                verification="verified", enchantments=["charm"], repair_requirements=["cloth-patch"],
                properties=dict(insulation_clo=insulation, breathability=breathability,
                                water_resistance=waterproof, wind_resistance=waterproof,
                                moisture_absorption=0.6, drying_rate=0.7, mobility=0.9))


def weather(at=AT, *, temperature=19, wind=1, rain=0, humidity=45, solar=0.1):
    return dict(id="test-weather", time=at.stamp(), expected_end=at.add(hours=1).absolute_minute,
                temperature_c=temperature, apparent_temperature_c=temperature,
                atmosphere="simulated", warnings=(), ground_conditions=(),
                air=dict(precipitation_type="rain" if rain else "none", precipitation_mm_h=rain,
                         wind_m_s=wind, gust_m_s=wind, humidity_percent=humidity, cloud_percent=10,
                         visibility_km=20),
                ground=dict(moisture_mm=1, standing_water_mm=0, snow_mm=0, ice_mm=0),
                illumination=dict(astronomical_light="daylight", astronomical_score=solar))


def item(ident, definition=None, **kwargs):
    return Item(ident, definition or ident, "item", 1, ACTOR, custodian=ACTOR, **kwargs)


class ClothingExposureTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = read_json(ROOT / DIRECTORY / "schema.json")

    def setUp(self):
        self.definitions = [
            garment("vest", "torso-base", "base", 0.9),
            garment("coat", "torso-shell", "outer", 2, coverage={"torso": 1, "wings": 0.7}, waterproof=0.85),
            garment("robe", "torso-shell", "outer", 1, breathability=0.3),
            garment("shawl", "shawl", "outer", 0.5),
        ]
        self.catalog = ClothingCatalog(dict(schema_version=1, garments=self.definitions, tailoring=[]), self.schema)
        self.model = Exposure(self.catalog)
        self.inventory = Inventory((item("vest", equipped=True, condition="sound"),
                                    item("coat", weight_each=4), item("robe"), item("shawl"),
                                    replace(item("loan"), owner="guide")))
        self.state = self.model.record_wetness(self.model.empty(), self.inventory, ACTOR, "vest",
                                                AT, 0, source_ref="synthetic-play", context=self.context)
        self.state = self.model.record_wetness(self.state, self.inventory, ACTOR, "coat",
                                                AT, 0, source_ref="synthetic-play", context=self.context)

    @property
    def context(self):
        available = {"vest", "coat", "robe", "shawl", "loan"}
        return dict(actor=ACTOR, authorized_play=True, resolved=True, verified_evidence=EVIDENCE,
                    reachable_items=available, authorized_items=available, permitted_equipment=available,
                    reachable_containers=(), reachable_locations=(), verified_immersion=True)

    def outfit(self, ids=("vest", "coat"), *, ident="winter-kit", actor=ACTOR):
        return dict(id=ident, owner_id=actor, name="Winter kit", category="winter", item_ids=list(ids),
                    authorization_ref="synthetic-play", seasons=["winter"], occasions=["travel"],
                    preferred=True)

    def assess(self, *, state=None, inventory=None, forecast=None, **kwargs):
        return self.model.assess(state or self.state, inventory or self.inventory, ACTOR, BODY,
                                 projection=forecast, shelter=kwargs.pop("shelter", OUTDOORS),
                                 physiology=kwargs.pop("physiology", PHYSIOLOGY), at=AT,
                                 verified_evidence=kwargs.pop("verified_evidence", EVIDENCE), **kwargs)

    def advance(self, state=None, at=AT, *, forecast=None, inventory=None, ident="exposure-1", **kwargs):
        return self.model.advance(state or self.state, inventory or self.inventory, ACTOR, BODY, at,
                                  at.add(hours=1), event_id=ident, evidence=("synthetic-play",),
                                  context=kwargs.pop("context", self.context),
                                  projection=forecast, shelter=kwargs.pop("shelter", OUTDOORS),
                                  physiology=kwargs.pop("physiology", PHYSIOLOGY), **kwargs)

    def test_production_catalog_and_sourced_tailoring(self):
        model = Exposure.load()
        self.assertEqual(model.restore(ROOT / DIRECTORY / "state.json"), Exposure.empty())
        source, = model.catalog.tailoring("caelthorne")
        self.assertIn("commissioned-tailoring", source["services"])
        self.assertIsNone(source["prices"])
        self.assertIsNone(source["stock"])

    def test_clothing_schema_ranges_and_finite_properties(self):
        for value in (1.1, -0.5, float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                row = deepcopy(self.definitions[0])
                row["properties"]["wind_resistance"] = value
                self.catalog.validate("garment", row)
        row = deepcopy(self.definitions[0])
        row["measurements_cm"]["chest"] = [105, 90]
        with self.assertRaisesRegex(ValueError, "reversed"):
            ClothingCatalog(dict(schema_version=1, garments=[row], tailoring=[]), self.schema)

    def test_species_fit_and_anatomical_clearance(self):
        coat = deepcopy(self.definitions[1])
        self.assertEqual(self.catalog.fit(coat, BODY), "comfortable")
        self.assertEqual(self.catalog.fit(coat, dict(BODY, species="human")), "incompatible")
        coat["blocked_features"] = ["wings"]
        self.assertEqual(self.catalog.fit(coat, BODY, review=FIT), "incompatible")
        coat["blocked_features"] = []
        self.assertEqual(self.catalog.fit(coat, dict(BODY, regions={"torso": 1})), "incompatible")

    def test_unknown_measurements_not_inferred_from_height_or_mass(self):
        body = dict(BODY, measurements_cm={"height": 165})
        vest = self.definitions[0]
        self.assertEqual(self.catalog.fit(vest, body), "unknown")
        self.assertEqual(self.catalog.fit(vest, body, review=FIT), "custom-fitted")
        self.assertEqual(self.catalog.fit(vest, dict(BODY, measurements_cm={"chest": 108})), "incompatible")

    def test_close_fit_changes_insulation_and_restricted_fit_rejected(self):
        roomy = self.catalog.inspect(self.inventory, ACTOR, ["vest"], BODY, wetness={"vest": 0})
        tight_body = dict(BODY, measurements_cm={"chest": 100})
        tight = self.catalog.inspect(self.inventory, ACTOR, ["vest"], tight_body, wetness={"vest": 0})
        self.assertLess(tight["protection"]["insulation_clo"], roomy["protection"]["insulation_clo"])
        blocked = self.catalog.inspect(self.inventory, ACTOR, ["vest"], BODY,
                                       fit_reviews={"vest": dict(FIT, fit="restrictive")})
        self.assertFalse(blocked["compatible"])

    def test_layers_compress_and_cover_species_specific_regions(self):
        view = self.catalog.inspect(self.inventory, ACTOR, ["vest", "coat"], BODY,
                                    wetness={"vest": 0, "coat": 0})
        self.assertTrue(view["compatible"])
        self.assertAlmostEqual(view["protection"]["coverage"], 0.895)
        self.assertAlmostEqual(view["protection"]["regional"]["torso"]["insulation_clo"], 0.9 + 2 * 0.72)
        self.assertLess(view["protection"]["insulation_clo"], 2.9)

    def test_wet_layer_reduces_insulation_without_creating_defense(self):
        dry = self.catalog.inspect(self.inventory, ACTOR, ["vest"], BODY, wetness={"vest": 0})
        wet = self.catalog.inspect(self.inventory, ACTOR, ["vest"], BODY, wetness={"vest": 1})
        self.assertLess(wet["protection"]["insulation_clo"], dry["protection"]["insulation_clo"])
        self.assertNotIn("defense", wet["protection"])
        self.assertNotIn("hp", wet)

    def test_same_slot_and_layer_overlap_conflicts(self):
        self.assertIn(("robe", "slot-conflict"),
                      self.catalog.inspect(self.inventory, ACTOR, ["coat", "robe"], BODY)["issues"])
        self.assertIn(("shawl", "layer-conflict:torso"),
                      self.catalog.inspect(self.inventory, ACTOR, ["coat", "shawl"], BODY)["issues"])
        with self.assertRaises(ValueError):
            self.catalog.inspect(self.inventory, ACTOR, ["vest", "vest"], BODY)

    def test_occupied_armor_slot_is_respected(self):
        armor = dict(slot="torso-shell", layer="specialized", coverage={"torso": 1}, source_ref="armor-layout")
        self.assertIn(("coat", "slot-conflict"),
                      self.catalog.inspect(self.inventory, ACTOR, ["vest", "coat"], BODY, occupied=[armor])["issues"])

    def test_outfits_reference_owned_instances_and_do_not_duplicate_inventory(self):
        outfit = self.outfit()
        state = self.catalog.save_outfit(self.state, self.inventory, outfit, actor=ACTOR,
                                         authorization_ref="synthetic-play")
        self.assertEqual(state["outfits"][outfit["id"]]["item_ids"], ["vest", "coat"])
        self.assertFalse(self.inventory.items[1].equipped)
        self.assertFalse(self.state["outfits"])
        for ids in (("vest", "vest"), ("missing",), ("loan",)):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                self.catalog.save_outfit(state, self.inventory, self.outfit(ids), actor=ACTOR,
                                         authorization_ref="synthetic-play")

    def test_outfit_equips_via_existing_inventory_receipt(self):
        stored = replace(self.inventory.items[1], container="clothes-box")
        inv = replace(self.inventory, items=(self.inventory.items[0], stored, *self.inventory.items[2:]),
                      containers=(Container("clothes-box"),))
        receipt = self.catalog.stage_outfit(inv, self.outfit(), BODY,
                                           inventory_id="inventory-1", event_id="event-1", sequence=1,
                                           at=AT.stamp(), evidence=("synthetic-play",), context=self.context)
        updated = apply(inv, receipt)
        self.assertFalse(inv.items[1].equipped)
        self.assertTrue(updated.items[1].equipped)
        self.assertIsNone(updated.items[1].container)
        self.assertEqual(updated.items[1].owner, ACTOR)
        self.assertEqual(updated.items[1].weight_each, 4)

    def test_unauthorized_outfit_or_unavailable_persona_rejected(self):
        for revision in (dict(authorized_play=False), dict(actor="someone"), dict(permitted_equipment={"vest"})):
            with self.subTest(revision=revision), self.assertRaises(ValueError):
                self.catalog.stage_outfit(self.inventory, self.outfit(), BODY, inventory_id="inventory-1",
                                          event_id="event-1", sequence=1, at=AT.stamp(),
                                          evidence=("synthetic-play",), context=self.context | revision)

    def test_read_only_wardrobe_and_recommendations_stop_at_owner_permissions(self):
        state = self.catalog.save_outfit(self.state, self.inventory, self.outfit(("vest",)),
                                         actor=ACTOR, authorization_ref="synthetic-play")
        before = deepcopy(state)
        wardrobe = self.catalog.wardrobe(state, self.inventory, ACTOR, BODY, observer=ACTOR,
                                         season="winter", occasion="travel")
        self.assertTrue(wardrobe["outfits"][0]["seasonal_match"])
        self.assertNotIn("measurements_cm", wardrobe["equipped"]["items"][0])
        self.assertEqual(self.catalog.wardrobe(state, self.inventory, ACTOR, BODY,
                                               observer="unknown")["status"], "restricted")
        recs = self.model.recommend(state, self.inventory, ACTOR, BODY, occasion="travel", season="winter",
                                    projection=weather(), shelter=OUTDOORS, physiology=PHYSIOLOGY,
                                    verified_evidence=EVIDENCE)
        self.assertEqual(recs[0]["id"], "winter-kit")
        self.assertEqual(before, state)

    def test_wind_and_shelter_use_verified_coverage_once(self):
        raw_wind = self.assess(forecast=weather(wind=20))
        tent = self.assess(forecast=weather(wind=20, rain=8), shelter=TENT)
        self.assertEqual(tent["environment"]["wind_m_s"], 5)
        self.assertEqual(tent["environment"]["precipitation_mm_h"], 0)
        self.assertGreater(tent["thermal_index_c"], raw_wind["thermal_index_c"])
        self.assertIsNone(shielding(self.catalog, TENT)["rain_block"])

    def test_wetness_persists_after_rain_and_drains_gradually(self):
        wet = self.advance(forecast=weather(rain=12, humidity=95, temperature=14))
        value = wet["garments"]["vest"]["wetness"]
        self.assertGreater(value, 0.3)
        after = AT.add(hours=1)
        dry = self.advance(wet, after, forecast=weather(after, rain=0, humidity=30, temperature=19),
                           ident="exposure-2")
        self.assertLess(dry["garments"]["vest"]["wetness"], value)
        self.assertGreater(dry["garments"]["vest"]["wetness"], 0)
        self.assertEqual(self.inventory.items[0].condition, "sound")

    def test_water_resistant_outer_layer_reduces_inner_wetness(self):
        equipped = replace(self.inventory, items=(self.inventory.items[0], replace(self.inventory.items[1], equipped=True),
                                                   *self.inventory.items[2:]))
        rain = weather(rain=8, temperature=14)
        layered = self.advance(inventory=equipped, forecast=rain)
        plain = self.advance(forecast=rain)
        self.assertLess(layered["garments"]["vest"]["wetness"], plain["garments"]["vest"]["wetness"])
        self.assertGreater(layered["garments"]["coat"]["wetness"], 0)

    def test_explicit_immersion_and_wetness_classes(self):
        air = weather()
        soaked = self.advance(forecast=air, immersion=True)
        dry = self.advance(forecast=air)
        self.assertGreater(soaked["garments"]["vest"]["wetness"], dry["garments"]["vest"]["wetness"])
        self.assertEqual([wetness_label(x) for x in (0, 0.12, 0.35, 0.57, 0.94)],
                         ["dry", "slightly-damp", "damp", "wet", "saturated"])
        with self.assertRaisesRegex(ValueError, "immersion"):
            self.advance(forecast=air, immersion=True, context=self.context | {"verified_immersion": False})

    def test_storage_drying_progresses_without_instant_reset_or_repair(self):
        baseline = self.model.record_wetness(self.state, self.inventory, ACTOR, "coat", AT.add(minutes=10), 1,
                                             source_ref="synthetic-play", context=self.context)
        start = AT.add(minutes=10)
        updated = self.model.dry_garment(baseline, self.inventory, ACTOR, "coat", start, start.add(minutes=20),
                                         projection=weather(start), shelter=OUTDOORS,
                                         event_id="drying", evidence=EVIDENCE, context=self.context)
        wet = updated["garments"]["coat"]["wetness"]
        self.assertGreater(wet, 0.5)
        self.assertLess(wet, 1)
        self.assertIsNone(self.inventory.items[1].condition)

    def test_heat_activity_humidity_and_armor(self):
        still = self.assess(forecast=weather(temperature=31, humidity=75), activity="rest")
        strenuous = self.assess(forecast=weather(temperature=31, humidity=75), activity="strenuous")
        dry = self.assess(forecast=weather(temperature=31, humidity=10), activity="strenuous")
        self.assertGreater(strenuous["thermal_index_c"], still["thermal_index_c"])
        self.assertGreater(strenuous["thermal_index_c"], dry["thermal_index_c"])
        armor_item = replace(item("armor"), equipped=True)
        armored = replace(self.inventory, items=(*self.inventory.items, armor_item))
        self.assertEqual(self.assess(inventory=armored, forecast=weather())["comfort"], "uncertain")
        armor = dict(slot="armor", layer="specialized", coverage={"torso": 1}, source_ref="armor-layout",
                    thermal=dict(wetness=0, condition="sound", properties=dict(
                        insulation_clo=1.3, wind_resistance=0.3, water_resistance=0.3, breathability=0.2, mobility=0.6)))
        baseline = self.assess(forecast=weather(temperature=31))
        geared = self.assess(inventory=armored, forecast=weather(temperature=31), occupied=[armor])
        self.assertGreater(geared["thermal_index_c"], baseline["thermal_index_c"])

    def test_cold_stress_accumulates_without_automatic_damage(self):
        mild = self.advance(forecast=weather(temperature=13, wind=1))
        self.assertIn(mild["actors"][ACTOR]["severity"], ("slightly-cool", "comfortable"))
        cold = self.advance(forecast=weather(temperature=-10, wind=12))
        self.assertEqual(cold["actors"][ACTOR]["severity"], "dangerous-exposure")
        self.assertIn("hypothermia-risk", cold["records"][-1]["risks"])
        self.assertNotIn("damage", cold["records"][-1])
        self.assertEqual(cold["records"][-1]["end"], AT.add(hours=1).absolute_minute)

    def test_severe_conditions_require_separate_verified_health_resolution(self):
        encounter = Encounter("field-test", (Combatant(ACTOR, 20, 20),))
        state = self.advance(forecast=weather(temperature=-15, wind=12))
        context = dict(authorized_play=True, prerequisites_met=True, positioning_verified=True,
                       action_available=True, authorized_actors={ACTOR}, verified_targets={ACTOR},
                       verified_rules={"exposure-rule"}, verified_condition_origins={"exposure-1"})
        options = dict(exposure_id="exposure-1", actor=ACTOR, target=ACTOR,
                       event_id="health-event", sequence=1, action_ref="resolved-check",
                       rule_ref="exposure-rule", function="impaired")
        with self.assertRaisesRegex(ValueError, "verified resolved origin"):
            self.model.stage_severe_condition(state, encounter, **options,
                                              context=context | {"verified_condition_origins": set()})
        result = self.model.stage_severe_condition(state, encounter, **options, context=context)
        self.assertEqual(result.after.functional_status, "impaired")
        self.assertEqual(result.after.hp, 20)
        self.assertFalse(encounter.receipts)
        resolved = apply_receipt(encounter, result)
        with self.assertRaisesRegex(ValueError, "already resolved"):
            self.model.stage_severe_condition(state, resolved, **(options | {"event_id": "again"}), context=context)

    def test_heat_stress_recovery_uses_elapsed_time(self):
        hot = self.advance(forecast=weather(temperature=40, humidity=55), activity="strenuous")
        self.assertIn("heat-exhaustion-risk", hot["records"][-1]["risks"])
        now = AT.add(hours=1)
        next_state = self.advance(hot, now, forecast=weather(now, temperature=19), ident="recovery")
        self.assertLess(next_state["actors"][ACTOR]["heat_degree_hours"], hot["actors"][ACTOR]["heat_degree_hours"])

    def test_species_physiology_is_explicit_and_independent(self):
        base = self.assess(forecast=weather(temperature=4))
        warm = self.assess(forecast=weather(temperature=4), physiology=PHYSIOLOGY | {
                           "native_insulation_clo": 2, "cold_resistance_c": 5})
        self.assertGreater(warm["thermal_index_c"], base["thermal_index_c"])
        self.assertEqual(self.assess(forecast=weather(), physiology=PHYSIOLOGY | {
                         "source_ref": "unreviewed"})["comfort"], "uncertain")

    def test_only_verified_active_magic_helps_and_research_cannot_grant_effects(self):
        blessing = dict(id="warmth", actor_id=ACTOR, item_id="vest", start=AT.absolute_minute,
                        end=AT.add(hours=2).absolute_minute, enchantment="charm",
                        source_ref="tested-charm", category="thermal-regulation", effects={"thermal_c": 5})
        normal = self.assess(forecast=weather())
        warm = self.assess(forecast=weather(), magic=[blessing])
        distant = self.assess(forecast=weather(), magic=[dict(blessing, actor_id="someone")])
        self.assertAlmostEqual(warm["thermal_index_c"] - normal["thermal_index_c"], 5)
        self.assertEqual(distant["applied_magic"], ())
        self.assertEqual(self.assess(forecast=weather(), magic=[dict(blessing, source_ref="prototype")])
                         ["thermal_index_c"], normal["thermal_index_c"])
        with self.assertRaisesRegex(ValueError, "certified scope"):
            self.assess(forecast=weather(), magic=[dict(blessing, category="environmental-monitoring")])

    def test_missing_weather_or_gaps_remain_uncertain(self):
        view = self.assess()
        self.assertEqual(view["comfort"], "uncertain")
        out = self.advance()
        self.assertIsNone(out["garments"]["vest"]["wetness"])
        self.assertEqual(out["actors"][ACTOR]["uncertain_minutes"], 60)
        later = AT.add(hours=3)
        out = self.advance(out, later, forecast=weather(later), ident="after-gap")
        self.assertGreaterEqual(out["actors"][ACTOR]["uncertain_minutes"], 180)

    def test_weather_time_and_exposure_authorization_avoid_duplicate_penalties(self):
        state = self.advance(forecast=weather())
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.advance(state, forecast=weather())
        with self.assertRaisesRegex(ValueError, "overlapping"):
            self.advance(state, forecast=weather(), ident="new-record")
        with self.assertRaisesRegex(ValueError, "cover"):
            self.advance(forecast=weather(AT.add(minutes=10)))
        with self.assertRaisesRegex(ValueError, "authorized"):
            self.advance(forecast=weather(), context=self.context | {"authorized_play": False})
        projection = clothing_inputs(self.assess(forecast=weather()))
        self.assertFalse({"speed_multiplier", "damage", "resources", "defense"} & projection.keys())
        self.assertEqual(Trip("fixture", "from", "to", (ACTOR,), ACTOR).records, ())

    def test_service_links_existing_receipt_without_inventing_prices_or_money(self):
        request = maintenance_request(self.catalog, self.inventory, ACTOR, "vest", "repair")
        self.assertIsNone(request["price"])
        self.assertIsNone(request["materials"])
        with self.assertRaises(ValueError):
            stage_clothing_service(self.catalog, self.inventory, ACTOR, "vest", "repair",
                                   {"condition": "sound"}, inventory_id="repair-1", event_id="work-1",
                                   sequence=1, at=AT.stamp(), evidence=("synthetic-play",), context=self.context)
        receipt = stage_clothing_service(self.catalog, self.inventory, ACTOR, "vest", "clean",
                                         {"condition": "clean"}, inventory_id="repair-1", event_id="work-1",
                                         sequence=1, at=AT.stamp(), evidence=("synthetic-play",),
                                         context=self.context | {"verified_work": True, "verified_condition": {"vest"}})
        self.assertEqual(apply(self.inventory, receipt).items[0].condition, "clean")
        self.assertFalse(receipt.financial_ids)

    def test_restore_and_close_preserve_actual_played_instant(self):
        current = self.advance(forecast=weather())
        with self.assertRaisesRegex(ValueError, "past"):
            self.model.review_close(current, AT)
        end = AT.add(hours=1)
        data = self.model.review_close(current, end)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "private-clothing.json"
            path.write_bytes(data)
            self.assertEqual(self.model.restore(path), current)
            self.assertEqual(self.model.review_close(current, end), data)

    def test_canon_context_does_not_equip_or_publish_private_measurements(self):
        path = ROOT / "state/checkpoint.json"
        before = path.read_bytes()
        current = build_context(ROOT, "duskiel", ("clothing",))
        self.assertEqual(current["clothing"]["status"], "unestablished")
        self.assertIsNone(current["clothing"]["equipped"])
        ref = wardrobe_context(ROOT, "veyla-thornroot")
        self.assertIsNone(ref["equipped"])
        self.assertEqual(ref["references"][0]["outfit_category"], "combat")
        self.assertEqual(path.read_bytes(), before)

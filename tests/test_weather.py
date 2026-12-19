"""Synthetic scenarios exercising weather without changing campaign canon."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from jsonschema import Draft202012Validator

from scripts.campaign_calendar import CampaignMoment
from scripts.campaign_context import build_context
from scripts.celestial_cycles import Geography, solar_day
from scripts.living_travel import Trip, weather_inputs
from scripts.regional_climate import ClimateRegistry
from scripts.validate import read_json
from scripts.weather import DIRECTORY, FRONTAL, ROOT, WeatherModel, display_units, environment_inputs, startup_weather
from scripts import weather_rules as rules

DAY = CampaignMoment(8, 182, 12)
PLAY = "synthetic authorized campaign interval"
ALL_ZERO = dict.fromkeys(rules.UNKNOWN_GROUND, 0)


class WeatherTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = read_json(ROOT / DIRECTORY / "schema.json")
        cls.base_settings = read_json(ROOT / DIRECTORY / "settings.json")
        cls.climate_data = read_json(ROOT / "state/climate/registry.json")
        cls.climate_schema = read_json(ROOT / "state/climate/registry.schema.json")

    def setUp(self):
        self.settings = deepcopy(self.base_settings)
        data = deepcopy(self.climate_data)
        template = data["profiles"][0]
        data["profiles"] = []
        for region, latitude, elevation, climate, terrain, drainage in (
            ("north", 48, 0, "temperate-oceanic", "clay", 0.25),
            ("south", -48, 0, "temperate-oceanic", "loam", 1),
            ("desert", 26, 100, "desert", "sand", 3),
            ("alpine", 48, 2500, "highland-alpine", "stone", 1.8),
            ("tropic", 8, 0, "tropical-seasonal", "loam", 1),
            ("polar", 80, 0, "polar", "stone", 0.25),
            ("unmapped", None, None, None, None, None),
        ):
            item = deepcopy(template)
            item.update(id=f"climate-{region}", region_id=region, classification=climate, season_cycle="temperate")
            geo = item["geography"]
            geo.update(latitude_degrees=latitude, elevation_m=elevation,
                       hemisphere="south" if latitude is not None and latitude < 0 else
                                  "north" if latitude is not None else None)
            item["normals"] = {
                name: {"temperature_c": temp, "precipitation_mm_per_day": rain}
                for name, temp, rain in (
                    ("spring", [5, 15], [3, 7]), ("summer", [14, 25], [4, 9]),
                    ("autumn", [6, 16], [2, 8]), ("winter", [-11, 1], [3, 8]),
                )
            }
            if region == "desert":
                item["season_cycle"] = "year-round"
                item["normals"] = {"year-round": {"temperature_c": [20, 39], "precipitation_mm_per_day": [0, 0.05]}}
            if region == "alpine":
                geo["forest"] = False
                item["normal_reference"] = {"latitude_degrees": 48, "elevation_m": 0}
            if region == "tropic":
                item["season_cycle"] = "moisture"
                item["moisture_cycle"] = [{"season": "wet", "start_day": 80},
                                          {"season": "dry", "start_day": 265}]
                item["normals"] = {
                    "wet": {"temperature_c": [21, 30], "precipitation_mm_per_day": [10, 16]},
                    "dry": {"temperature_c": [18, 32], "precipitation_mm_per_day": [0, 0.5]},
                }
            if region == "unmapped":
                item["normals"] = {}
            data["profiles"].append(item)
            self.settings["regions"].append(dict(
                region_id=region, coverage=f"Synthetic coverage for {region}", terrain=terrain,
                longitude_degrees=0 if latitude is not None else None, drainage_mm_h=drainage,
                generic_profile=None, source_ref="synthetic geography",
            ))
        self.climate = ClimateRegistry(data, self.climate_schema)
        self.model = self.new_model()

    def new_model(self):
        return WeatherModel(self.climate, self.settings, self.schema)

    def start(self, at=DAY, *, regions=("north",), seed="weather-test", ground=None):
        return self.model.initialize(self.model.empty(), at, seed=seed, regions=regions,
                                     ground=ground, authorization_ref=PLAY)

    def go(self, state, end, *, start=DAY):
        return self.model.advance(state, start, end, authorization_ref=PLAY)

    def test_valid_state_and_public_owner(self):
        owner = WeatherModel.load()
        self.assertEqual(owner.restore(ROOT / DIRECTORY / "state.json"), WeatherModel.empty())
        state = self.start()
        self.model.validate_state(state)
        condition = state["regions"]["north"]["condition"]
        self.assertEqual((condition["region_id"], condition["coverage"]),
                         ("north", "Synthetic coverage for north"))
        self.assertTrue(condition["id"].startswith("weather-north-"))
        projection = json.loads(json.dumps(self.model.snapshot(state, "north", DAY)))
        Draft202012Validator({"$ref": "#/$defs/currentProjection", "$defs": self.schema["$defs"]}).validate(projection)

    def test_invalid_weather_type_and_precipitation(self):
        state = self.start()
        for field, value in (("pattern", "super-rain"), ("precipitation_type", "magma"),
                             ("precipitation_mm_h", -1), ("precipitation_mm_h", 200)):
            with self.subTest(field=field):
                bad = deepcopy(state)
                condition = bad["regions"]["north"]["condition"]
                target = condition if field == "pattern" else condition["air"]
                target[field] = value
                with self.assertRaises(ValueError):
                    self.model.validate_state(bad)

    def test_invalid_atmospheric_values(self):
        state = self.start()
        for field, value in (
            ("temperature_c", 100), ("humidity_percent", -1), ("humidity_percent", 101),
            ("cloud_percent", 101), ("wind_m_s", -1), ("wind_direction_degrees", 360),
            ("gust_m_s", 501), ("visibility_km", -1), ("pressure_hpa", 8),
            ("temperature_c", float("nan")),
        ):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                self.model.observe(state, "north", DAY, observer="scout", source_ref=PLAY,
                                   measurements={field: value})
        with self.assertRaisesRegex(ValueError, "gust below"):
            self.model.observe(state, "north", DAY, observer="scout", source_ref=PLAY,
                               measurements={"wind_m_s": 20, "gust_m_s": 10})

    def test_missing_sources_remain_unknown(self):
        state = self.start(regions=("unmapped",))
        current = self.model.snapshot(state, "unmapped", DAY)
        self.assertEqual(current["status"], "unresolved")
        self.assertIsNone(current["temperature_c"])
        self.assertIsNone(current["air"]["wind_m_s"])
        self.assertEqual(current["ground"], rules.UNKNOWN_GROUND)
        self.assertIn("temperature normals", current["uncertainty"])
        self.assertIn("missing longitude", current["uncertainty"])
        self.assertIsNone(weather_inputs(current)["animal_care"]["water_requirements_review"])

    def test_generic_assumption_is_explicit_and_does_not_assign_classification(self):
        self.settings["generic_profiles"] = [dict(
            id="generic-mild", classification="temperate-oceanic", verification="approved-simulation",
            temperature_c=[8, 21], precipitation_mm_per_day=[1, 4], source_ref="synthetic approval",
        )]
        self.settings["regions"][-1]["generic_profile"] = "generic-mild"
        self.model = self.new_model()
        current = self.model.snapshot(self.start(regions=("unmapped",)), "unmapped", DAY)
        self.assertEqual(current["status"], "modeled")
        self.assertEqual(current["provenance"]["generic_profile"], "generic-mild")
        self.assertEqual(current["provenance"]["assumed_fields"], ["temperature_c", "precipitation_mm_per_day"])
        self.assertIsNone(current["temperature_c"])
        self.assertIsNone(self.climate.regional_climate("unmapped")["classification"])

    def test_repeated_queries_never_select_a_pattern(self):
        state = self.start()
        before = self.model.serialize(state)
        with patch.object(rules, "select_pattern", side_effect=AssertionError("query rerolled weather")):
            first = self.model.snapshot(state, "north", DAY)
            self.assertEqual(first, self.model.snapshot(state, "north", DAY))
            first["air"]["humidity_percent"] = -1
            self.assertNotEqual(first, self.model.snapshot(state, "north", DAY))
            self.assertEqual(self.model.snapshot(state, "north", DAY.add(hours=1))["status"], "unestablished")
        self.assertEqual(before, self.model.serialize(state))

    def test_session_restore_preserves_state_and_next_transitions(self):
        return_at = DAY.add(days=2)
        state = self.go(self.start(ground={"north": ALL_ZERO}), return_at)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "state.json"
            path.write_bytes(self.model.serialize(state))
            model = self.new_model()
            restored = model.restore(path)
            self.assertEqual(state, restored)
            self.assertEqual(self.model.snapshot(state, "north", return_at),
                             model.snapshot(restored, "north", return_at))
            self.assertEqual(self.go(state, return_at.add(hours=8), start=return_at),
                             model.advance(restored, return_at, return_at.add(hours=8), authorization_ref=PLAY))
        self.assertEqual(state["through"], return_at.absolute_minute)

    def test_authorized_regions_can_be_added_without_rerolling(self):
        state = self.start()
        added = self.model.establish_regions(state, DAY, ["south"], authorization_ref=PLAY)
        self.assertEqual(state["regions"]["north"], added["regions"]["north"])
        self.assertIn("south", added["regions"])
        self.assertNotIn("south", state["regions"])
        with self.assertRaises(ValueError):
            self.model.establish_regions(added, DAY, ["north"], authorization_ref=PLAY)

    def test_deterministic_and_independent_of_action_chunking(self):
        start = DAY.add(minutes=17)
        state = self.start(start, ground={"north": ALL_ZERO})
        self.assertEqual(state, self.start(start, ground={"north": ALL_ZERO}))
        end = start.add(days=4, minutes=18)
        middle = start.add(hours=9, minutes=19)
        direct = self.go(state, end, start=start)
        split = self.go(self.go(state, middle, start=start), end, start=middle)
        self.assertEqual(direct, split)
        self.assertGreater(len(direct["records"]), 2)

    def test_multi_hour_persistence_and_expiry(self):
        state = self.start()
        first = state["regions"]["north"]["condition"]
        before = CampaignMoment.from_minutes(first["expected_end"] - 1)
        old = self.go(state, before)
        self.assertEqual(old["regions"]["north"]["condition"]["id"], first["id"])
        new = self.go(old, before.add(minutes=1), start=before)
        self.assertNotEqual(new["regions"]["north"]["condition"]["id"], first["id"])
        self.assertEqual(len(new["records"]), 2)

    def test_pattern_duration_can_be_configured(self):
        choices = rules.PATTERNS.keys()
        self.settings["duration_hours"] = {pattern: [9, 9] for pattern in choices}
        self.model = self.new_model()
        condition = self.start()["regions"]["north"]["condition"]
        self.assertEqual(condition["expected_end"] - condition["start"], 9 * rules.HOUR)
        self.settings["duration_hours"]["clear"] = [10, 3]
        with self.assertRaisesRegex(ValueError, "duration rule"):
            self.new_model()

    def test_year_boundary_and_bounded_processing(self):
        start = CampaignMoment(7, 365, 22, 5)
        end = start.add(days=4)
        state = self.start(start, ground={"north": ALL_ZERO})
        with patch.object(rules, "ground_step", wraps=rules.ground_step) as ground:
            result = self.go(state, end, start=start)
        self.assertEqual(ground.call_count, 96)
        self.assertEqual(result["through"], end.absolute_minute)
        self.assertEqual(end.year, 8)
        with self.assertRaisesRegex(ValueError, "bounded"):
            self.go(state, start.add(days=40), start=start)
        with self.assertRaisesRegex(ValueError, "interval start"):
            self.go(state, end, start=start.add(hours=1))
        with self.assertRaisesRegex(ValueError, "authorization"):
            self.model.advance(state, start, end, authorization_ref="")

    def test_climate_variation_hemispheres_and_elevation(self):
        north = self.model._inputs("north", DAY)
        south = self.model._inputs("south", DAY)
        alpine = self.model._inputs("alpine", DAY)
        self.assertEqual(north["season"], "summer")
        self.assertEqual(south["season"], "winter")
        self.assertGreater(north["temperature_c"][0], south["temperature_c"][0])
        self.assertAlmostEqual(north["temperature_c"][0] - alpine["temperature_c"][0], 16.25)
        self.assertEqual(alpine["elevation_m"], 2500)
        winter = self.model._inputs("north", CampaignMoment(8, 30))
        self.assertLess(winter["temperature_c"][0], north["temperature_c"][0])

    def test_wet_dry_and_desert_probabilities(self):
        wet = self.model._inputs("tropic", DAY)
        dry = self.model._inputs("tropic", CampaignMoment(8, 348))
        desert = self.model._inputs("desert", DAY)
        self.assertEqual((wet["moisture_season"], dry["moisture_season"]), ("wet", "dry"))
        self.assertGreater(rules.precipitation_chance(wet), rules.precipitation_chance(dry))
        self.assertLess(rules.precipitation_chance(desert), rules.precipitation_chance(wet))

    def test_climate_temperatures_change_gradually_at_season_boundary(self):
        boundary = CampaignMoment.from_month(8, "Suncrest", 1)
        before = self.model._inputs("north", boundary.add(minutes=-1))
        after = self.model._inputs("north", boundary)
        self.assertNotEqual(before["season"], after["season"])
        for left, right in zip(before["temperature_c"], after["temperature_c"]):
            self.assertAlmostEqual(left, right, places=3)

    def test_daytime_warming_clouds_and_cooling(self):
        def thermal(at, pattern):
            inputs = self.model._inputs("north", at)
            record = dict(pattern=pattern, air=rules.atmosphere(pattern), start=0,
                          previous_pattern=None, blend_minutes=180)
            return rules.temperature_at(at, inputs, record)
        midnight = CampaignMoment(DAY.year, DAY.annual_day)
        afternoon = midnight.add(hours=14)
        warm, sunny = thermal(afternoon, "clear")
        cool, _ = thermal(midnight, "clear")
        _, overcast = thermal(afternoon, "overcast")
        self.assertGreater(warm, cool)
        self.assertGreater(sunny[1] - sunny[0], overcast[1] - overcast[0])
        self.assertGreater(solar_day(afternoon, Geography(48, 0)).daylight_minutes,
                           solar_day(CampaignMoment(8, 10), Geography(48, 0)).daylight_minutes)

    def test_cloud_preserves_lunar_phase_and_reduces_visibility(self):
        geo = Geography(48, 0)
        clear = rules.light_view(DAY, geo, rules.atmosphere("clear"))
        heavy = rules.light_view(DAY, geo, rules.atmosphere("heavy-rain"))
        self.assertEqual(clear["moon_phase"], heavy["moon_phase"])
        self.assertEqual(clear["moon_illumination_percent"], heavy["moon_illumination_percent"])
        self.assertEqual(clear["astronomical_score"], heavy["astronomical_score"])
        self.assertTrue(heavy["moon_obscured"])
        self.assertGreater(clear["modeled_unlit_visibility_km"], heavy["modeled_unlit_visibility_km"])

    def test_polar_day_night_and_unknown_solar_geography(self):
        season_days = (CampaignMoment(8, 172, 12), CampaignMoment(8, 355, 12))
        self.assertEqual([solar_day(day, Geography(80, 0)).daylight.status for day in season_days],
                         ["always_above", "always_below"])
        for day in season_days:
            state = self.start(day, regions=("polar",))
            self.assertIsNotNone(self.model.snapshot(state, "polar", day)["temperature_c"])
        self.settings["regions"][0]["longitude_degrees"] = None
        self.model = self.new_model()
        current = self.model.snapshot(self.start(), "north", DAY)
        self.assertIsNone(current["temperature_c"])
        self.assertIsNotNone(current["air"]["visibility_km"])
        self.assertIsNone(current["illumination"]["modeled_unlit_visibility_km"])

    def test_front_correlation_requires_a_sourced_link(self):
        seed = next(str(index) for index in range(100)
                    if self.start(seed=str(index))["regions"]["north"]["condition"]["pattern"] in FRONTAL)
        day = DAY.add(hours=1)
        initial = self.go(self.start(seed=seed), day)
        self.settings["links"] = [dict(regions=["north", "tropic"], source_ref="synthetic shared basin")]
        model = self.new_model()
        linked = model.establish_regions(initial, day, ["tropic"], authorization_ref=PLAY)
        unrelated = self.model.establish_regions(initial, day, ["tropic"], authorization_ref=PLAY)
        current = model.snapshot(linked, "tropic", day)
        self.assertEqual(current["systems"][0]["affected_regions"], ["north", "tropic"])
        self.assertEqual(current["provenance"]["link_ref"], "synthetic shared basin")
        self.assertNotEqual(linked["regions"]["tropic"]["condition"]["system_id"],
                            unrelated["regions"]["tropic"]["condition"]["system_id"])

    def test_severe_weather_is_rare_and_geographically_conditioned(self):
        day = DAY
        inputs = self.model._inputs("desert", day)
        generated = [rules.select_pattern(str(index), "desert", day, inputs, None, self.settings)[0]
                     for index in range(1000)]
        severe = [kind for kind in generated if kind in rules.SEVERE]
        self.assertGreater(len(severe), 0)
        self.assertLess(len(severe), 60)
        self.assertLessEqual(set(severe), {"heat-wave", "dust-storm", "sandstorm", "prolonged-drought"})

    def test_rain_mud_and_terrain_dependent_drying(self):
        rain, clear = rules.atmosphere("heavy-rain"), rules.atmosphere("clear")
        clay, sand = ALL_ZERO, ALL_ZERO
        for _ in range(3):
            clay = rules.ground_step(clay, rain, 14, 0.3)
            sand = rules.ground_step(sand, rain, 14, 4)
        self.assertIn("wet", rules.ground_labels(clay, "clay"))
        self.assertIn("mud", rules.ground_labels(clay, "clay"))
        self.assertLess(sand["moisture_mm"], clay["moisture_mm"])
        clay = rules.ground_step(clay, clear, 15, 0.3)
        self.assertIn("mud", rules.ground_labels(clay, "clay"))
        for _ in range(48):
            clay = rules.ground_step(clay, clear, 16, 0.3)
        self.assertEqual(rules.ground_labels(clay, "clay"), ("dry",))

    def test_progression_actually_updates_saved_ground(self):
        seed = next(str(index) for index in range(200)
                    if self.start(seed=str(index))["regions"]["north"]["condition"]["pattern"] == "moderate-rain")
        state = self.start(seed=seed, ground={"north": ALL_ZERO})
        updated = self.go(state, DAY.add(hours=2))
        self.assertGreater(updated["regions"]["north"]["ground"]["moisture_mm"], 0)
        self.assertEqual(state["regions"]["north"]["ground"], ALL_ZERO)

    def test_snowmelt_and_freezing_thaw_and_ice_persistence(self):
        snow = rules.atmosphere("heavy-snow")
        loaded = rules.ground_step(ALL_ZERO, snow, -4, 0.4, 3)
        self.assertIn("snow-covered", rules.ground_labels(loaded, "clay"))
        self.assertEqual(loaded["snow_mm"], 12)
        clear = rules.atmosphere("clear")
        thawed = rules.ground_step(loaded, clear, 6, 0.4)
        self.assertLess(thawed["snow_mm"], loaded["snow_mm"])
        self.assertGreater(thawed["moisture_mm"], 0)
        wet = dict(thawed, standing_water_mm=10)
        iced = rules.ground_step(wet, rules.atmosphere("freezing-rain"), -6, 0.4, 4)
        self.assertIn("ice", rules.ground_labels(iced, "clay"))
        self.assertIn("frozen-ground", rules.ground_labels(iced, "clay"))
        new = rules.ground_step(iced, clear, 4, 0.4)
        self.assertGreater(new["ice_mm"], 0)
        self.assertLess(new["ice_mm"], iced["ice_mm"])
        self.assertLess(new["frozen_hours"], iced["frozen_hours"])

    def test_forecasts_are_bounded_uncertain_and_do_not_look_ahead(self):
        state = self.start()
        before = self.model.serialize(state)
        other = dict(state, seed="different hidden seed")
        with patch.object(rules, "select_pattern", side_effect=AssertionError("forecast generated weather")):
            forecasts = [self.model.forecast(state, "north", DAY, hours) for hours in (3, 24, 72, 168)]
            self.assertEqual(forecasts[-1], self.model.forecast(other, "north", DAY, 168))
        self.assertEqual(before, self.model.serialize(state))
        self.assertEqual([row["confidence"] for row in forecasts],
                         sorted((row["confidence"] for row in forecasts), reverse=True))
        for row in forecasts:
            self.assertTrue(0 <= row["precipitation_probability"] <= 1)
            self.assertTrue(0 <= row["storm_probability"] <= row["precipitation_probability"])
            self.assertEqual(row["kind"], "forecast")
            self.assertNotIn("expected_end", row)
        self.assertIsNone(forecasts[-1]["expected_conditions"])
        self.assertGreater(forecasts[-1]["valid_until"], forecasts[0]["valid_until"])
        with self.assertRaises(ValueError):
            self.model.forecast(state, "north", DAY, 169)

    def test_observations_and_local_prediction_have_distinct_audiences(self):
        state = self.start()
        self.assertIsNone(self.model.public_view(state, "north", DAY, "scout")["observation"])
        measured = self.model.observe(state, "north", DAY, observer="scout", share_with=("guide",),
                                      source_ref=PLAY, verification="verified",
                                      measurements={"temperature_c": 16, "cloud_percent": 75})
        shown = self.model.public_view(measured, "north", DAY, "guide")
        self.assertEqual(shown["observation"]["kind"], "observation")
        self.assertEqual(shown["temperature_c"], 16)
        self.assertIsNone(shown["observation"]["air"]["visibility_km"])
        self.assertIsNone(self.model.public_view(measured, "north", DAY, "stranger")["observation"])
        with self.assertRaises(ValueError):
            self.model.share_forecast(measured, "north", DAY, hours=24, recipient="stranger",
                                      method="local-observation", source_ref=PLAY)
        disclosed = self.model.share_forecast(measured, "north", DAY, hours=24, recipient="guide",
                                              method="local-observation", source_ref=PLAY)
        later = self.model.public_view(disclosed, "north", DAY.add(hours=2), "guide")
        self.assertIsNone(later["observation"])
        self.assertEqual(later["forecast"]["kind"], "forecast")
        self.assertNotIn("precipitation_probability", later["forecast"])
        self.assertNotIn("expected_conditions", later["forecast"])

    def test_travel_receives_weather_once_without_effects(self):
        trip = Trip("training-trip", "start", "end", ("leader",), "leader")
        state = self.start(ground={"north": dict(ALL_ZERO, moisture_mm=15, ice_mm=1)})
        current = self.model.snapshot(state, "north", DAY)
        context = weather_inputs(current)
        self.assertEqual(len(dict(context["conditions"])), len(context["conditions"]))
        self.assertEqual(context["wagon_traction"], "at risk")
        self.assertIn("hazardous-road-conditions", current["warnings"])
        self.assertIsNotNone(context["atmospheric_visibility_km"])
        self.assertIn("temperature_c", context["animal_care"])
        self.assertIsNone(context["shelter_availability"])
        self.assertEqual(trip.records, ())
        self.assertEqual(trip.status, "Proposed")
        self.assertEqual(state["through"], DAY.absolute_minute)
        self.assertFalse({"damage", "xp", "transactions", "speed_multiplier", "expenses"} & context.keys())

    def test_environment_and_shelter_inputs_do_not_grant_access(self):
        current = self.model.snapshot(self.start(), "north", DAY)
        view = environment_inputs(current)
        self.assertEqual(view["temperature_c"], current["temperature_c"])
        self.assertEqual(view["precipitation_mm_h"], current["air"]["precipitation_mm_h"])
        self.assertIsNone(view["available_shelter"])
        self.assertIsNone(view["actual_water_availability"])
        self.assertFalse({"crop_growth", "animal_population", "npc_action"} & view.keys())

    def test_startup_restore_and_exact_final_weather_boundary(self):
        state = self.start()
        checkpoint = {"time": "12:00"}
        calendar = {"year": DAY.year, "annual_day": DAY.annual_day}
        with TemporaryDirectory() as folder:
            path = Path(folder) / "private-weather.json"
            path.write_bytes(self.model.close(state, DAY))
            before = path.read_bytes()
            with patch.object(rules, "select_pattern", side_effect=AssertionError("startup generated weather")):
                info = startup_weather(ROOT, checkpoint, calendar, path=path, region="north")
            self.assertEqual((info["status"], info["regions"]), ("restored", ("north",)))
            self.assertEqual(info["current"]["id"], state["regions"]["north"]["condition"]["id"])
            self.assertEqual(path.read_bytes(), before)
            shifted = startup_weather(ROOT, {"time": "13:00"}, calendar, path=path, region="north")
            self.assertEqual(shifted["status"], "review-clock")
            self.assertEqual(shifted["current"]["status"], "unestablished")
        with self.assertRaisesRegex(ValueError, "final played instant"):
            self.model.close(state, DAY.add(hours=1))

    def test_units_and_incomplete_measurements(self):
        view = dict(temperature_c=20, apparent_temperature_c=19,
                    air=dict(wind_m_s=10, visibility_km=5, precipitation_mm_h=25.4),
                    ground=dict(snow_mm=50.8))
        units = display_units(view, imperial=True)
        self.assertEqual((units["temperature"], units["apparent_temperature"]), (68, 66.2))
        self.assertEqual((units["wind"], units["visibility"], units["precipitation"], units["snow"]),
                         (22.37, 3.11, 1, 2))
        self.assertIsNone(units["ice"])

    def test_checkpoint_context_is_repeatable_and_read_only(self):
        path = ROOT / "state/checkpoint.json"
        before = path.read_bytes()
        with patch.object(rules, "select_pattern", side_effect=AssertionError("context generated weather")):
            first = build_context(ROOT, "duskiel", ("weather",))
            self.assertEqual(first, build_context(ROOT, "duskiel", ("weather",)))
        self.assertEqual(first["weather"]["status"], "unestablished")
        self.assertIsNone(first["weather"]["temperature_c"])
        self.assertEqual(first["scene"]["status"], read_json(path)["status"])
        self.assertEqual(before, path.read_bytes())

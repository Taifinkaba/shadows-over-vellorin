from copy import deepcopy
import unittest

from scripts.campaign_calendar import CampaignMoment
from scripts.regional_climate import ClimateRegistry, DIRECTORY, ROOT, reference_season
from scripts.validate import read_json


class RegionalClimateTests(unittest.TestCase):
    def setUp(self):
        self.schema = read_json(ROOT / DIRECTORY / "registry.schema.json")
        self.data = read_json(ROOT / DIRECTORY / "registry.json")
        template = self.data["profiles"][0]
        self.profile = deepcopy(template)
        self.profile.update(id="climate-testland", region_id="testland",
                            classification="temperate-oceanic", season_cycle="temperate")
        self.profile["geography"] = dict.fromkeys(template["geography"])
        self.profile["geography"].update(hemisphere="north", terrain=[], terrain_refs=[], biome_refs=[])
        self.profile["normals"] = {
            "spring": {"temperature_c": [4, 12], "precipitation_mm_per_day": [4, 6]},
            "summer": {"temperature_c": [15, 23], "precipitation_mm_per_day": [1, 3]},
            "autumn": {"temperature_c": [7, 15], "precipitation_mm_per_day": [3, 5]},
            "winter": {"temperature_c": [-8, 0], "precipitation_mm_per_day": [2, 4]},
        }
        self.data["profiles"] = [self.profile]

    def query(self, moment):
        return ClimateRegistry(self.data, self.schema).query("testland", moment)

    def test_all_northern_boundaries_and_winter_rollover(self):
        for month, day, name, duration in (
            ("Thawrise", 60, "spring", 92), ("Suncrest", 152, "summer", 92),
            ("Goldleaf", 244, "autumn", 91), ("Winterveil", 335, "winter", 90),
        ):
            with self.subTest(month=month):
                moment = CampaignMoment.from_month(8, month, 1)
                self.assertEqual(moment.annual_day, day)
                current = reference_season(moment)
                self.assertEqual((current.name, current.day_within, current.duration_days,
                                  current.progress_percent, current.stage, current.days_until_next),
                                 (name, 1, duration, 0, "early", duration))
                before = reference_season(moment.add(days=-1))
                self.assertEqual((before.next_name, before.days_until_next, before.next_start),
                                 (name, 1, moment))
                self.assertEqual(before.day_within, before.duration_days)
        last = reference_season(CampaignMoment(8, 365))
        first = reference_season(CampaignMoment(9, 1))
        self.assertEqual((last.name, first.name, last.day_within, first.day_within),
                         ("winter", "winter", 31, 32))
        self.assertEqual(last.next_start, first.next_start)
        self.assertEqual(first.next_start, CampaignMoment(9, 60))

    def test_reference_example_is_early_and_stages_progress(self):
        moment = CampaignMoment.from_month(8, "Harvestfall", 4, 16, 30)
        season = reference_season(moment)
        self.assertEqual((moment.annual_day, season.name, season.day_within, season.stage),
                         (277, "autumn", 34, "early"))
        self.assertEqual(reference_season(moment.add(days=4)).stage, "middle")
        self.assertEqual(reference_season(moment.add(days=31)).stage, "late")
        self.assertEqual(season.next_start, CampaignMoment.from_month(8, "Winterveil", 1))

    def test_southern_reversal_and_unknown_hemisphere(self):
        for day, name in ((60, "autumn"), (152, "winter"), (244, "spring"), (335, "summer")):
            with self.subTest(day=day):
                moment = CampaignMoment(8, day)
                self.assertEqual(reference_season(moment, "south").name, name)
                self.profile["geography"]["hemisphere"] = "south"
                self.assertEqual(self.query(moment)["season"].name, name)
        self.assertIsNone(reference_season(CampaignMoment(8, 60), "equatorial"))
        self.profile["geography"]["hemisphere"] = None
        self.profile["normals"] = {}
        self.assertIsNone(self.query(CampaignMoment(8, 60))["season"])

    def test_tropical_wet_dry_and_independent_moisture_cycle(self):
        self.profile["classification"] = "tropical-seasonal"
        self.profile["geography"]["hemisphere"] = "equatorial"
        cycle = [{"season": "dry", "start_day": 280}, {"season": "wet", "start_day": 90}]
        self.profile.update(season_cycle="moisture", moisture_cycle=cycle, normals={
            "wet": {"precipitation_mm_per_day": [6, 12]},
            "dry": {"precipitation_mm_per_day": [0, 2]},
        })
        self.assertEqual(self.query(CampaignMoment(8, 89))["season"].name, "dry")
        start = self.query(CampaignMoment(8, 90))
        self.assertEqual(start["season"], start["moisture_season"])
        self.assertEqual((start["season"].name, start["season"].days_until_next), ("wet", 190))
        self.assertEqual(start["season"].next_start, CampaignMoment(8, 280))
        self.assertTrue(start["environmental_tendencies"])
        self.assertEqual(self.query(CampaignMoment(8, 185))["precipitation_mm_per_day"], (6, 12))
        self.profile.update(season_cycle=cycle, moisture_cycle=None)
        self.assertIsNone(self.query(CampaignMoment(8, 90))["moisture_season"])
        self.profile.update(season_cycle=None, moisture_cycle=cycle, normals={})
        self.assertEqual(self.query(CampaignMoment(9, 3))["moisture_season"].name, "dry")

    def test_year_round_normals_have_no_transition(self):
        self.profile.update(classification="tropical-rainforest", season_cycle="year-round",
                            normals={"year-round": {"temperature_c": [20, 29]}})
        start = self.query(CampaignMoment(8, 1))
        end = self.query(CampaignMoment(8, 365, 23, 59))
        self.assertEqual(start, end)
        self.assertEqual(start["season"].name, "year-round")
        self.assertIsNone(start["season"].next_start)
        self.assertIsNone(start["season"].progress_percent)
        self.assertEqual(start["temperature_c"], (20, 29))

    def test_calculate_normals_at_anchors_and_interpolate_across_boundaries(self):
        anchor = self.query(CampaignMoment(8, 198))
        self.assertEqual(anchor["temperature_c"], (15, 23))
        self.assertEqual(anchor["precipitation_mm_per_day"], (1, 3))
        between = self.query(CampaignMoment(8, 152))
        self.assertEqual(between["temperature_c"], (9.5, 17.5))
        self.assertEqual(between["precipitation_mm_per_day"], (2.5, 4.5))
        for moment in (CampaignMoment(8, 152), CampaignMoment(8, 335), CampaignMoment(9, 1)):
            with self.subTest(moment=moment):
                before = self.query(moment.add(minutes=-1))
                after = self.query(moment)
                for key in ("temperature_c", "precipitation_mm_per_day"):
                    self.assertNotEqual(before[key], after[key])
                    for low, high in zip(before[key], after[key]):
                        self.assertAlmostEqual(low, high, places=3)
        del self.profile["normals"]["summer"]["precipitation_mm_per_day"]
        self.assertIsNone(self.query(CampaignMoment(8, 152))["precipitation_mm_per_day"])
        self.assertEqual(self.query(CampaignMoment(8, 106))["precipitation_mm_per_day"], (4, 6))

    def test_latitude_elevation_and_model_opt_in(self):
        moment = CampaignMoment(8, 198)
        self.profile["geography"].update(latitude_degrees=45, elevation_m=1500)
        self.assertEqual(self.query(moment)["temperature_c"], (15, 23))
        self.profile["normal_reference"] = {"latitude_degrees": 35, "elevation_m": 500}
        result = self.query(moment)
        self.assertEqual(result["temperature_c"], (4, 12))
        self.assertEqual(result["applied_geography"], ("latitude", "elevation"))
        self.assertEqual(result["precipitation_mm_per_day"], (1, 3))

    def test_coastal_continental_and_configurable_landscape_effects(self):
        moment = CampaignMoment(8, 198)
        self.profile["normal_reference"] = {"latitude_degrees": None, "elevation_m": None}
        geography = self.profile["geography"]
        geography.update(major_water_kind="ocean", distance_to_major_water_km=0, mountains=True,
                         rain_shadow=True, wetlands=True, major_river=True)
        self.data["geography_model"]["landscape"]["wetlands"]["temperature_c"] = -1
        self.data["geography_model"]["landscape"]["major_river"]["precipitation_multiplier"] = 1.1
        coastal = self.query(moment)
        self.assertEqual(coastal["applied_geography"],
                         ("coastal_proximity", "mountains", "rain_shadow", "wetlands", "major_river"))
        self.assertAlmostEqual(coastal["precipitation_mm_per_day"][0], 1.15 * 0.6 * 1.1)
        geography.update(major_water_kind="river", continental_influence="continental")
        inland = self.query(moment)
        self.assertIn("continental_interior", inland["applied_geography"])
        self.assertNotIn("coastal_proximity", inland["applied_geography"])
        self.assertLess(coastal["temperature_c"][0], inland["temperature_c"][0])

    def test_missing_geography_does_not_infer_values_from_bands(self):
        moment = CampaignMoment(8, 198)
        geography = self.profile["geography"]
        geography.update(latitude_band=[30, 40], elevation_band=[1800, 2300], forest=None)
        self.profile["normal_reference"] = {"latitude_degrees": 25, "elevation_m": 0}
        result = self.query(moment)
        self.assertEqual(result["temperature_c"], (15, 23))
        self.assertEqual(result["applied_geography"], ())
        self.assertIn("latitude_degrees", result["geographical_uncertainty"])
        self.assertNotIn("latitude_band", result["geographical_uncertainty"])
        unknown = ClimateRegistry(self.data, self.schema).query("unsourced-road", moment)
        self.assertIsNone(unknown["profile"])
        self.assertIsNone(unknown["season"])
        self.assertIsNone(unknown["temperature_c"])
        self.assertTrue(unknown["geographical_uncertainty"])

    def test_invalid_profiles(self):
        original = deepcopy(self.data)
        for field, value in (
            ("classification", "temperate"),
            ("season_cycle", [{"season": "wet", "start_day": 20}, {"season": "dry", "start_day": 20}]),
            ("moisture_cycle", [{"season": "wet", "start_day": 20}, {"season": "wet", "start_day": 40}]),
            ("normals", {"winter": {"temperature_c": [4, 0]}}),
            ("normals", {"winter": {"temperature_c": [0, float("inf")]}}),
            ("normals", {"winter": {"precipitation_mm_per_day": [-1, 0]}}),
            ("normals", {"wet": {"temperature_c": [0, 5]}}),
        ):
            with self.subTest(field=field, value=value):
                data = deepcopy(original)
                data["profiles"][0][field] = value
                with self.assertRaises(ValueError):
                    ClimateRegistry(data, self.schema)
        self.profile["geography"]["latitude_band"] = [40, 20]
        with self.assertRaisesRegex(ValueError, "reversed latitude_band"):
            ClimateRegistry(self.data, self.schema)
        self.profile["geography"].update(latitude_band=[-40, -20], latitude_degrees=-30)
        with self.assertRaisesRegex(ValueError, "contradicts hemisphere"):
            ClimateRegistry(self.data, self.schema)

    def test_public_registry_provenance_and_read_only_queries(self):
        registry = ClimateRegistry.load()
        self.assertEqual(len(registry.classifications), 14)
        self.assertIsNone(registry.regional_climate("frostmarch")["classification"])
        self.assertEqual(registry.regional_climate("ironhollow-holds")["classification"], "highland-alpine")
        moment = CampaignMoment(8, 82, 11, 15)
        original = deepcopy(self.data)
        registry = ClimateRegistry(self.data, self.schema)
        result = registry.query("testland", moment)
        self.assertEqual(result, registry.query("testland", moment))
        result["profile"]["geography"]["terrain"].append("mutated")
        self.assertNotEqual(result, registry.query("testland", moment))
        self.assertEqual(self.data, original)
        self.assertEqual(moment.stamp(), {"year": 8, "day": 82, "time": "11:15"})
        self.assertFalse({"weather", "observations", "events"} & result.keys())


if __name__ == "__main__":
    unittest.main()

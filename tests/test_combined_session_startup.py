"""Regression coverage for the clothing, weather, and seasonal START SESSION readers."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import session_bridge
from scripts.calendar_recurrence import DateRule
from scripts.campaign_calendar import CampaignMoment
from scripts.campaign_context import build_context, unified
from scripts.cultural_calendar import Audience, Schedule, ScheduledEvent
from scripts.environmental_exposure import Exposure
from scripts.validate import read_json
from scripts.weather import WeatherModel

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_TIME = CampaignMoment(8, 120, 16, 30)
REGION = "elyndor"


class CombinedStartupTests(TestCase):
    def setUp(self):
        self.path = ROOT / "state/checkpoint.json"
        self.checkpoint = read_json(self.path)
        self.actor = self.checkpoint["provenance"]["wandering_bard"]["active_persona"].casefold()

    def test_default_gm_context_keeps_both_unestablished_inputs(self):
        direct = session_bridge.startup(ROOT, scene=True)
        gm = unified(ROOT, 2, gm=True)
        for result in (direct, gm):
            self.assertEqual(result["weather"]["status"], "unestablished")
            self.assertIsNone(result["weather"]["current"])
            self.assertEqual(result["clothing"]["status"], "unestablished")
            self.assertEqual(result["seasonal_life"]["weather_status"], "unestablished")
            self.assertEqual(result["seasonal_life"]["local_records_status"], "unresolved-location")
            self.assertIsNone(result["seasonal_life"]["scope"]["region_id"])
            self.assertEqual(result["checkpoint"]["time"], self.checkpoint["time"])
            self.assertEqual(result["stats"], self.checkpoint["theron"])
        player = build_context(ROOT, self.actor, ("clothing",))
        self.assertIsNone(player["clothing"]["equipped"])

    def test_restore_and_forward_both_private_saves_and_the_optional_scope(self):
        saved_weather = WeatherModel.load(ROOT)
        saved_clothing = Exposure.load(ROOT)
        weather = saved_weather.initialize(saved_weather.empty(), FIXTURE_TIME, regions=(REGION,),
                                           seed="combined-startup-fixture",
                                           authorization_ref="synthetic-fixture")
        clothing = saved_clothing.empty()
        clothing["garments"]["fixture-tunic"] = {
            "wetness": 0.5, "last_at": FIXTURE_TIME.absolute_minute, "source_ref": "synthetic-fixture",
        }
        checkpoint = self.checkpoint | {
            "date": f"Year {FIXTURE_TIME.year} Day {FIXTURE_TIME.annual_day}",
            "time": FIXTURE_TIME.stamp()["time"],
        }

        def private_checkpoint(path):
            return checkpoint if path == self.path else read_json(path)

        meeting = ScheduledEvent("fixture-meeting", "Fixture meeting", "community-activity",
                                 Schedule(DateRule("once", FIXTURE_TIME.add(days=1)), duration_minutes=30),
                                 self.actor, ("synthetic-fixture",), audience=Audience("private"))
        with TemporaryDirectory() as directory:
            weather_path = Path(directory) / "weather.json"
            clothing_path = Path(directory) / "clothing.json"
            weather_path.write_bytes(saved_weather.serialize(weather))
            clothing_path.write_bytes(saved_clothing.review_close(clothing, FIXTURE_TIME))
            files = (weather_path, clothing_path, self.path, ROOT / "state/finance-ledger.json",
                     ROOT / "state/events/registry.json", ROOT / "state/agency/registry.json")
            before = {path: path.read_bytes() for path in files}
            options = dict(weather_path=weather_path, weather_region=REGION, clothing_path=clothing_path,
                           seasonal_location=REGION, seasonal_scope=None, personal_appointments=(meeting,),
                           scene=True, participants=(self.actor,))
            with patch.object(session_bridge, "read_json", side_effect=private_checkpoint), \
                    patch.object(Exposure, "advance", side_effect=AssertionError("startup advanced exposure")), \
                    patch.object(WeatherModel, "advance", side_effect=AssertionError("startup advanced weather")):
                view = session_bridge.startup(ROOT, **options)
                self.assertEqual(session_bridge.startup(ROOT, **options), view)
                summary = session_bridge.handoff(ROOT, **options)
            self.assertEqual(view["weather"]["status"], "restored")
            self.assertEqual(view["weather"]["stored_at"], FIXTURE_TIME.stamp())
            self.assertEqual(view["weather"]["current"]["region_id"], REGION)
            self.assertEqual(view["seasonal_life"]["weather_status"], view["weather"]["current"]["status"])
            self.assertEqual(view["clothing"]["status"], "restored")
            self.assertEqual(view["seasonal_life"]["scope"], {"region_id": REGION, "location_id": REGION})
            self.assertEqual(view["seasonal_life"]["local_records_status"], "scope-provided")
            self.assertEqual(len(view["seasonal_life"]["personal_commitments"]), 1)
            self.assertIn("personal commitments 1", summary)
            self.assertIn("clothing and exposure · restored", summary)
            self.assertIn("resources", view)
            self.assertIn("progression", view)
            self.assertIn("relationships", view)
            if self.checkpoint["provenance"]["session"] == 4:
                self.assertIn("session4", view)
            self.assertEqual(view["stats"], self.checkpoint["theron"])
            self.assertEqual({path: path.read_bytes() for path in files}, before)

    def test_future_private_timestamps_require_review_at_startup(self):
        weather_model = WeatherModel.load(ROOT)
        clothing_model = Exposure.load(ROOT)
        year, day = map(int, self.checkpoint["date"].split()[1::2])
        now = CampaignMoment.from_stamp({"year": year, "day": day, "time": self.checkpoint["time"]})
        future = now.add(hours=1)
        # The private weather fixture uses an unrelated synthetic year so no test
        # generates weather for the actual road or a future campaign scene.
        weather = weather_model.initialize(weather_model.empty(), FIXTURE_TIME, regions=(REGION,),
                                           seed="stale-startup-fixture",
                                           authorization_ref="synthetic-fixture")
        clothing = clothing_model.empty()
        clothing["garments"]["fixture-tunic"] = {
            "wetness": None, "last_at": future.absolute_minute, "source_ref": "synthetic-fixture",
        }
        with TemporaryDirectory() as directory:
            weather_path = Path(directory) / "old-weather.json"
            clothing_path = Path(directory) / "future-clothing.json"
            weather_path.write_bytes(weather_model.serialize(weather))
            clothing_path.write_bytes(clothing_model.review_close(clothing, future))
            view = session_bridge.startup(ROOT, weather_path=weather_path, weather_region=REGION,
                                          clothing_path=clothing_path)
        self.assertEqual(view["weather"]["status"], "review-clock")
        self.assertEqual(view["weather"]["current"]["status"], "unestablished")
        self.assertEqual(view["clothing"]["status"], "review-clock")
        self.assertEqual(view["seasonal_life"]["weather_status"], "unestablished")
        self.assertIsNone(view["weather"]["current"]["temperature_c"])

    def test_documentation_and_revision_order_cover_both_systems(self):
        for relative in ("README.md", "docs/living-world-sessions.md"):
            source = (ROOT / relative).read_text(encoding="utf-8")
            with self.subTest(relative=relative):
                self.assertIn("clothing-and-exposure.md", source)
                self.assertIn("seasonal-life.md", source)
        order = json.loads((ROOT / "tests/fixtures/revision-order.json").read_text(encoding="utf-8"))
        seasonal = order.index("seasonal-life-revisions.json")
        self.assertEqual(order[seasonal:seasonal + 3], [
            "seasonal-life-revisions.json", "clothing-exposure-revisions.json",
            "living-world-final-integration-revisions.json",
        ])

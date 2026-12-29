"""Synthetic final-wave scenarios spanning the existing world authorities."""
from copy import deepcopy
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import test_clothing_exposure as clothing_fixture
import test_seasonal_life as seasonal_fixture
import test_weather as weather_fixture

from scripts.campaign_calendar import CampaignMoment
from scripts.campaign_context import build_context
from scripts.celestial_cycles import Geography
from scripts.cultural_calendar import Audience, event_occurrences
from scripts.everyday_life import ActivityBooking, DowntimeSlot, npc_availability, progression_review
from scripts.living_world_context import (
    context_changes, continuation_sheet, domain_context, environmental_context, essential_context, scene_choices,
)
from scripts.living_world_play import WornExposure, market_context, resolve_check, resolve_interval, review_close
from scripts.seasonal_commerce import BusinessSlot, MarketInfluence, business_schedule, festival_plan
from scripts.session_bridge import END
from scripts.validate import read_json
from scripts.weather import WeatherModel, rules

ROOT = Path(__file__).resolve().parents[1]
AT = clothing_fixture.AT
ACTOR = clothing_fixture.ACTOR
SOURCE = "synthetic review"


class LivingWorldIntegrationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        weather_fixture.WeatherTests.setUpClass()
        clothing_fixture.ClothingExposureTests.setUpClass()

    def setUp(self):
        self.weather = weather_fixture.WeatherTests()
        self.weather.setUp()
        self.clothing = clothing_fixture.ClothingExposureTests()
        self.clothing.setUp()
        self.cp = read_json(ROOT / "state/checkpoint.json")

    def start_rain(self):
        with patch.object(rules, "select_pattern", return_value=("moderate-rain", 3)):
            return self.weather.start(AT, ground={"north": weather_fixture.ALL_ZERO})

    def wearer(self, *, shelter=clothing_fixture.OUTDOORS, activity="light"):
        return WornExposure(ACTOR, self.clothing.inventory, clothing_fixture.BODY,
                            self.clothing.context, ("synthetic-play",),
                            {"physiology": clothing_fixture.PHYSIOLOGY,
                             "shelter": shelter, "activity": activity})

    def interval(self, start, end, weather, exposure, *, row=None, name="ordinary-road"):
        slot = DowntimeSlot(name, (ACTOR, "crossroads-company"), "synthetic-road", start, end, SOURCE)
        return resolve_interval(start, end, now=start, slots=[slot], authority_ref=name,
                                authorized_play=True, actor_permissions=(ACTOR, "crossroads-company"),
                                company_authority="garrun-flintbeard",
                                weather_model=self.weather.model, weather_state=weather, region="north",
                                exposure_model=self.clothing.model, exposure_state=exposure,
                                wearers=(row or self.wearer(),))

    def test_ordinary_travel_uses_one_clock_and_separate_weather_inputs(self):
        weather = self.start_rain()
        end = AT.add(hours=2)
        review = self.interval(AT, end, weather, self.clothing.state)
        initial = self.weather.model.snapshot(weather, "north", AT)
        later = self.weather.model.snapshot(review["weather"], "north", end)
        self.assertEqual(initial["id"], later["id"])
        self.assertEqual((review["elapsed_minutes"], review["as_of"]), (120, end.stamp()))
        self.assertEqual(review["exposure"]["actors"][ACTOR]["last_at"], end.absolute_minute)
        self.assertEqual(review["route_conditions"][0]["conditions"]["exposure"]["wetness"], "rain")
        self.assertNotIn("speed_multiplier", review["route_conditions"][0]["conditions"])
        self.assertNotIn("damage", review["wearer_review"][ACTOR]["input"])
        a = environmental_context(ROOT, AT, region="north", geography=Geography(48, 0), current=initial, gm=True)
        b = environmental_context(ROOT, end, region="north", geography=Geography(48, 0), current=later, gm=True)
        self.assertEqual(a["weather_status"], "authorized-simulation")
        self.assertGreater(a["remaining_daylight_minutes"], b["remaining_daylight_minutes"])
        self.assertEqual(weather["through"], AT.absolute_minute)
        self.assertEqual(self.clothing.state["garments"]["vest"]["wetness"], 0)

    def test_rain_then_verified_shelter_gradually_dries_without_injury(self):
        start = self.start_rain()
        rest = AT.add(hours=2)
        traveled = self.interval(AT, rest, start, self.clothing.state)
        protected = self.interval(rest, rest.add(hours=1), traveled["weather"], traveled["exposure"],
                                  row=self.wearer(shelter=clothing_fixture.TENT, activity="rest"), name="rest")
        prior = traveled["exposure"]["garments"]["vest"]["wetness"]
        after = protected["exposure"]["garments"]["vest"]["wetness"]
        self.assertGreater(prior, 0.2)
        self.assertLess(after, prior)
        self.assertGreater(after, 0)
        self.assertNotIn("injury", protected["wearer_review"][ACTOR]["result"])
        self.assertEqual(self.clothing.inventory.items[0].condition, "sound")

    def test_seasonal_market_estimate_never_creates_a_quote_or_purchase(self):
        ledger = ROOT / "state/finance-ledger.json"
        before = ledger.read_bytes()
        local = seasonal_fixture.local()
        signals = (MarketInfluence("harvest", "supply-up", "food", seasonal_fixture.LOC,
                                   "fixture-crop", 700, windows=({"seasons": ["summer"]},)),)
        result = market_context(ROOT, "duskiel", local, "food", influences=signals,
                                reference={"source_ref": SOURCE, "amount_cp": 100},
                                availability={"status": "special-order", "source_ref": "merchant-question"})
        self.assertEqual(result["estimated_outlook"]["estimated_price_cp"], 93)
        self.assertIsNone(result["merchant_quote"])
        self.assertIsNone(result["transaction"])
        self.assertIsNone(result["agreed_price"])
        self.assertEqual(before, ledger.read_bytes())
        with self.assertRaisesRegex(ValueError, "cannot be inferred"):
            market_context(ROOT, "duskiel", local, "food", quoted_amount=93)

    def test_peaceful_downtime_does_not_award_xp_or_consume_npc_agency(self):
        end = AT.add(hours=3)
        early = [DowntimeSlot(name, (ACTOR,), "fixture-home", AT.add(minutes=index * 30),
                              AT.add(minutes=(index + 1) * 30), SOURCE)
                 for index, name in enumerate(("reading", "cooking", "music", "rest"))]
        result = resolve_interval(AT, end, now=AT, slots=early, authorized_play=True,
                                  authority_ref="ordinary-downtime", actor_permissions=(ACTOR,))
        self.assertEqual(result["elapsed_minutes"], 180)
        self.assertEqual(len(result["schedule"].slots), 4)
        self.assertNotIn("encounter", result)
        actor = "garrun-flintbeard"
        rest = seasonal_fixture.event(ident="own-rest", organizer=actor, at=AT.add(hours=1))
        availability = npc_availability(ROOT, actor, AT, end, viewer_id="duskiel", appointments=(rest,))
        self.assertEqual(availability["status"], "busy")
        reading = ActivityBooking(seasonal_fixture.event(ident="reading"), ("duskiel",), "fixture-home")
        self.assertIsNone(progression_review(reading))

    def test_festival_scoped_reminder_is_distinct_from_supplier_commitment(self):
        pipeline = ROOT / "state/finance-ledger.json"
        prior = pipeline.read_bytes()
        self.assertEqual(festival_plan(ROOT, self.cp, persona="duskiel")["proposed_delivery_day"]["day"], 359)
        archived = read_json(ROOT / "archive/checkpoints/year862-day318.json")
        self.assertFalse(festival_plan(ROOT, archived, persona="duskiel")["supplier_delivery_confirmed"])
        self.assertTrue(festival_plan(ROOT, self.cp, persona="duskiel")["supplier_delivery_confirmed"])
        active = self.cp["provenance"]["wandering_bard"]["active_persona"].casefold()
        view = domain_context(ROOT, "festival", scope="player", persona=active)
        self.assertEqual(view["value"]["opening_day"]["day"], 361)
        self.assertEqual(view["value"]["closing_day"]["day"], 365)
        vendor = BusinessSlot("fixture-business", "supplier",
                              seasonal_fixture.event(ident="fixture-supplier", audience=Audience("private")))
        begin = seasonal_fixture.AT
        self.assertEqual(len(business_schedule((vendor,), "fixture-business", begin, begin.add(days=1),
                                               persona="duskiel")), 1)
        self.assertEqual(business_schedule((vendor,), "fixture-business", begin, begin.add(days=1),
                                           persona="venom"), ())
        self.assertEqual(prior, pipeline.read_bytes())

    def test_concurrency_capacity_company_and_legion_authority(self):
        finish = AT.add(hours=2)
        slots = [DowntimeSlot("ride", (ACTOR, "crossroads-company"), "fixture-road", AT, finish, SOURCE,
                              concurrency_ref=None),
                 DowntimeSlot("research", ("party-researcher",), "fixture-road", AT, finish, SOURCE)]
        base = dict(now=AT, authorized_play=True, authority_ref="fixture-joint-interval",
                    actor_permissions=(ACTOR, "crossroads-company", "party-researcher", "shadow-legion"))
        with self.assertRaisesRegex(ValueError, "authority"):
            resolve_interval(AT, finish, slots=slots, **base)
        approved = dict(base, company_authority="garrun-flintbeard")
        self.assertEqual(resolve_interval(AT, finish, slots=slots, **approved)["elapsed_minutes"], 120)
        legion = DowntimeSlot("legion", ("shadow-legion",), "fixture-road", AT, finish, SOURCE)
        with self.assertRaisesRegex(ValueError, "authority"):
            resolve_interval(AT, finish, slots=[*slots, legion], **approved)
        overlap = DowntimeSlot("overlap", (ACTOR,), "fixture-road", AT, finish, SOURCE)
        with self.assertRaises(ValueError):
            resolve_interval(AT, finish, slots=[*slots, overlap], **approved)

    def test_authorized_dice_are_single_use_and_test_rollers_explicit(self):
        context = dict(authorized_play=True, prerequisites_met=True, positioning_verified=True,
                       action_available=True, authorized_actors={ACTOR}, verified_targets={ACTOR},
                       verified_rules={"fixture-check"})
        options = dict(check_id="fixture-d20", modifiers={"ability": 3}, context=context,
                       actor=ACTOR, target=ACTOR, rule_ref="fixture-check", tie_succeeds=True, threshold=12)
        supplied = resolve_check(**options, rng=Random(3))
        self.assertEqual(supplied["source"], "supplied-roller")
        self.assertEqual(supplied["total"], supplied["roll"] + 3)
        actual = resolve_check(**options)
        self.assertEqual(actual["source"], "system-random")
        self.assertTrue(1 <= actual["roll"] <= 20)
        with self.assertRaisesRegex(ValueError, "already resolved"):
            resolve_check(**options, previous_ids={"fixture-d20"})

    def test_private_close_restores_weather_clothing_and_appointment_without_replay(self):
        end = AT.add(hours=1)
        played = self.interval(AT, end, self.start_rain(), self.clothing.state)
        final = {"date": f"Year {end.year} Day {end.annual_day}", "time": end.stamp()["time"],
                 "status": "ENDED", "location": "Synthetic road"}
        booked_event = seasonal_fixture.event(ident="pending-appointment", at=end.add(days=1))
        pending = ActivityBooking(booked_event, ("duskiel",), "fixture-road")
        completed = ActivityBooking(seasonal_fixture.event(ident="played-activity", at=end), ("duskiel",),
                                    "fixture-road", status="completed", outcome_ref="evidenced", played_at=end)
        report = {key: "reviewed" for key in END if not key.endswith("_handoff")}
        report["checkpoint"] = final
        options = dict(stopped=True, weather_model=self.weather.model, weather_state=played["weather"],
                       exposure_model=self.clothing.model, exposure_state=played["exposure"],
                       activities=(pending, completed), authorized_play=True, resolved_activity_refs=("evidenced",))
        packet = review_close(ROOT, report, final, **options)
        self.assertNotEqual(packet["codex_handoff"], packet["gpt_handoff"])
        self.assertEqual(packet["private_candidates"]["activities"], (completed,))
        with TemporaryDirectory() as folder:
            weather_path = Path(folder) / "weather.json"
            clothing_path = Path(folder) / "clothing.json"
            weather_path.write_bytes(packet["private_candidates"]["weather"])
            clothing_path.write_bytes(packet["private_candidates"]["clothing"])
            self.assertEqual(self.weather.model.restore(weather_path), played["weather"])
            self.assertEqual(self.clothing.model.restore(clothing_path), played["exposure"])
        self.assertEqual(len(event_occurrences((pending.event,), end, end.add(days=3), viewer_id="duskiel")), 1)
        with self.assertRaisesRegex(ValueError, "duplicated"):
            review_close(ROOT, report, final, **options, previously_used=("evidenced",))

    def test_identity_scope_staleness_and_read_only_context(self):
        path = ROOT / "state/checkpoint.json"
        before = path.read_bytes()
        self.assertEqual(essential_context(ROOT), {"scope": "public"})
        with self.assertRaises(ValueError):
            domain_context(ROOT, "finances", scope="public")
        active = self.cp["provenance"]["wandering_bard"]["active_persona"].casefold()
        inactive = "venom" if active == "duskiel" else "duskiel"
        with self.assertRaises(ValueError):
            essential_context(ROOT, scope="player", persona=inactive)
        view = essential_context(ROOT, scope="player", persona=active)
        self.assertNotIn("research", view["sections"])
        self.assertNotIn("true_rank", view["character"])
        self.assertNotIn("S+", continuation_sheet(ROOT))
        gm = domain_context(ROOT, "character", scope="gm", checkpoint_id=view["checkpoint_id"])
        self.assertEqual(gm["value"]["true_rank"], "S+")
        with self.assertRaisesRegex(ValueError, "refresh"):
            domain_context(ROOT, "quests", scope="gm", checkpoint_id="stale")
        clone = deepcopy(view)
        self.assertEqual(context_changes(view, clone)["changed"], {})
        clone["character"]["hp"] -= 1
        self.assertEqual(set(context_changes(view, clone)["changed"]), {"character"})
        self.assertEqual(scene_choices()[-1]["id"], "custom")
        candidate = deepcopy(self.cp)
        candidate["theron"]["hp"] -= 1
        live = essential_context(ROOT, scope="player", persona=active, reviewed_scene=candidate)
        self.assertEqual(context_changes(view, live)["changed"]["character"]["hp"],
                         candidate["theron"]["hp"])
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(build_context(ROOT, "duskiel", ("weather",))["weather"]["status"], "unestablished")

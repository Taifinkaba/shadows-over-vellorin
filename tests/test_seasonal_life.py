from copy import deepcopy
import json
from pathlib import Path
import unittest

from scripts.calendar_recurrence import DateRule
from scripts.campaign_calendar import CampaignMoment
from scripts.character_progression import progression_view
from scripts.cultural_calendar import Audience, EventChange, Invitation, Schedule, ScheduledEvent
from scripts.economy_context import build_economy_context
from scripts.everyday_life import (
    ActivityBooking, DowntimeSlot, activity_opportunities, close_activity_review, npc_availability,
    plan_downtime, progression_review, restore_downtime,
)
from scripts.regional_climate import ClimateRegistry, reference_season
from scripts.seasonal_commerce import (
    BusinessSlot, EmploymentOpportunity, MarketInfluence, business_opening, business_schedule,
    communities, employment_opportunities, festival_plan, market_outlook, market_references,
    preservation_review,
)
from scripts.seasonal_ecology import (
    animal_care, botanical_availability, crop_suitability, local_season, seasonal_window, wildlife_activity,
)
from scripts.seasonal_life import load_catalog, seasonal_projection
from scripts.session_bridge import startup
from scripts.weather import WeatherModel
from scripts.weather_rules import UNKNOWN_GROUND, atmosphere


ROOT = Path(__file__).resolve().parents[1]
AT = CampaignMoment(862, 172, 11)
LOC = "test-hamlet"
REGION = "test-region"
SOURCE = ("synthetic-review",)


class TemperateFixture:
    def __init__(self, hemisphere):
        self.hemisphere = hemisphere

    def query(self, region, moment):
        return dict(profile={"id": region}, season=reference_season(moment, self.hemisphere), moisture_season=None)


def local(*, at=AT, hemisphere="north", weather=None, location=LOC, region=REGION):
    return local_season(at, location_id=location, region_id=region, climate=TemperateFixture(hemisphere),
                        weather=weather)


def weather_snapshot(at=AT, *, temp=14, pattern="heavy-rain", warnings=("flood-risk",), region=REGION):
    return dict(region_id=region, time=at.stamp(), status="modeled", pattern=pattern, temperature_c=temp,
                ground={**UNKNOWN_GROUND, "moisture_mm": 16, "standing_water_mm": 8},
                air=atmosphere(pattern), ground_conditions=("mud", "standing-water"), warnings=warnings)


def profile(**fields):
    return dict(id="test-species", verification_status="approved-design", source_refs=SOURCE,
                regions=[REGION], **fields)


def event(*, ident="activity", at=AT, duration=60, organizer="duskiel", audience=None, invitations=(), changes=()):
    return ScheduledEvent(ident, ident.title(), "community-activity",
                          Schedule(DateRule("once", at), duration_minutes=duration),
                          organizer, SOURCE, audience=audience or Audience("public"),
                          invitations=invitations, changes=changes)


class EcologyTests(unittest.TestCase):
    def test_seasonal_crop_windows_respect_hemisphere(self):
        crop = profile(stage_windows={"planting": [{"seasons": ["summer"]}],
                                      "harvest": [{"days": [250, 265]}]})
        north = crop_suitability(crop, local())
        south = crop_suitability(crop, local(hemisphere="south"))
        self.assertEqual((north["planting"], south["planting"]), ("potential", "unsuitable"))
        self.assertEqual(north["harvest"], "unsuitable")
        self.assertEqual(crop_suitability(crop, local(at=AT.add(days=80)))["harvest"], "potential")

    def test_cross_year_calendar_windows_and_unknown_season(self):
        windows = [{"days": [358, 9]}]
        self.assertTrue(seasonal_window(windows, local(at=CampaignMoment(862, 365))))
        self.assertTrue(seasonal_window(windows, local(at=CampaignMoment(863, 2))))
        self.assertIsNone(seasonal_window([{"seasons": ["summer"]}], local_season(AT)))
        self.assertIsNone(crop_suitability(profile(), local())["expected_yield_range"])

    def test_weather_and_site_constraints_are_distinct(self):
        crop = profile(requirements={"temperature_c": [10, 22], "frost_tolerance": False,
                                     "soil": ["loam"], "rainfall_mm": [20, 100], "irrigation": True})
        cold = crop_suitability(crop, local(weather=weather_snapshot(temp=-2)), site={"soil": "loam"})
        self.assertEqual(cold["status"], "unsuitable")
        self.assertTrue(cold["weather"]["frost"])
        self.assertIn("flood-risk", cold["weather"]["warnings"])
        warm = crop_suitability(crop, local(weather=weather_snapshot()),
                                site={"soil": "loam", "rainfall_mm": 35, "irrigation": True})
        self.assertEqual(warm["status"], "potential")
        self.assertIsNone(crop_suitability(crop, local(weather=weather_snapshot()))["checks"]["rainfall_mm"])

    def test_existing_weather_model_and_climate_queries_do_not_advance(self):
        weather = WeatherModel.load(ROOT)
        state = weather.initialize(weather.empty(), AT, seed="synthetic-life-test",
                                  regions=["valedorn"], authorization_ref="synthetic-fixture")
        before = weather.serialize(state)
        snapshot = weather.snapshot(state, "valedorn", AT)
        conditions = local_season(AT, region_id="valedorn", climate=ClimateRegistry.load(ROOT), weather=snapshot)
        self.assertEqual(conditions.weather_status, "unresolved")
        self.assertEqual(conditions.climate_status, "unresolved")
        self.assertEqual(conditions.environment["temperature_c"], snapshot["temperature_c"])
        stale = local_season(AT.add(hours=1), region_id="valedorn",
                             weather=weather.snapshot(state, "valedorn", AT.add(hours=1)))
        self.assertEqual(stale.weather_status, "unestablished")
        self.assertEqual(weather.serialize(state), before)
        with self.assertRaisesRegex(ValueError, "must match"):
            local_season(AT.add(days=1), region_id="valedorn", weather=snapshot)

    def test_botanical_scope_habitat_maturity_and_authority(self):
        plant = profile(habitats=["riparian"], parts={"leaves": [{"seasons": ["summer"]}]})
        available = botanical_availability(plant, local(), habitat="riparian", mature_parts=("leaves",),
                                           accessible=True, permission=False, expertise=True)
        self.assertEqual(available["parts"]["leaves"], "potential")
        self.assertFalse(available["collection_ready"])
        self.assertIsNone(available["inventory"])
        self.assertIsNone(available["discovered"])
        foreign = botanical_availability(plant, local(region="foreign"), habitat="forest", accessible=True)
        self.assertEqual(foreign["parts"]["leaves"], "unsuitable")

    def test_wildlife_migration_dormancy_and_unknown_biology(self):
        species = profile(habitats=["woodland"], active_hours=[19, 5], behaviors=["curious"],
                          tendencies={"activity": [{"seasons": ["summer"]}], "migration": [{"days": [140, 175]}],
                                      "dormancy": [{"seasons": ["winter"]}]})
        daytime = wildlife_activity(species, local(), habitat="woodland")
        self.assertEqual(daytime["tendencies"]["activity"], "unsuitable")
        night = wildlife_activity(species, local(at=AT.add(hours=10)), habitat="woodland")
        self.assertEqual(night["tendencies"]["activity"], "potential")
        self.assertEqual(night["tendencies"]["migration"], "potential")
        self.assertEqual(night["tendencies"]["dormancy"], "unsuitable")
        self.assertEqual(night["tendencies"]["nesting"], "unresolved")
        self.assertIsNone(night["characteristics"]["population_ref"])

    def test_care_uses_existing_authority(self):
        care = animal_care(ROOT, "duskiel", local(weather=weather_snapshot()), "luna", viewer="gm")
        self.assertEqual(care["session_reference"]["id"], "luna")
        self.assertIsNone(animal_care(ROOT, "venom", local(), "luna")["session_reference"])
        self.assertIn("stable", care["review"])
        self.assertIn("wetness", care["weather"])


class CommerceTests(unittest.TestCase):
    def test_supply_and_demand_adjustments_are_bounded_estimates(self):
        signals = (
            MarketInfluence("harvest", "supply-up", "food", LOC, "crop-source", 700,
                            windows=({"seasons": ["summer"]},)),
            MarketInfluence("storage", "demand-up", "food", LOC, "storage-note", 2900),
        )
        reference = {"source_ref": "price-record", "amount_cp": 100}
        result = market_outlook(local(), "food", influences=signals, reference=reference, limit_bps=1500)
        self.assertEqual((result["supply_direction"], result["demand_direction"]), ("up", "up"))
        self.assertEqual(result["estimated_price_cp"], 115)
        self.assertEqual(result["reference_price"]["amount_cp"], 100)
        self.assertNotIn("transaction", result)
        self.assertIsNone(market_outlook(local(location="different"), "food", influences=signals,
                                        reference=reference)["estimated_price_cp"])

    def test_commercial_availability_requires_evidence(self):
        self.assertEqual(market_outlook(local(), "grain")["availability"], {"status": "unknown"})
        evidence = {"status": "special-order", "source_ref": "merchant-inquiry"}
        self.assertEqual(market_outlook(local(), "grain", availability=evidence)["availability"], evidence)
        with self.assertRaisesRegex(ValueError, "class and evidence"):
            market_outlook(local(), "grain", availability={"status": "common", "source_ref": ""})

    def test_holiday_demands_require_sourced_local_adoption(self):
        at = CampaignMoment(862, 361, 12)
        scope = {"business": {"therons-commercial-estate"}}
        signal = MarketInfluence("holiday", "demand-up", "festival-stock", LOC, "supplier-reference", 800,
                                 holiday_id="grand-festival-of-dragons")
        local_festival = communities(ROOT, at, at.add(days=1), scope=scope, preparation=True)
        self.assertEqual(len(local_festival), 1)
        self.assertEqual(market_outlook(local(at=at), "festival-stock", holidays=local_festival,
                                        influences=[signal])["demand_direction"], "up")
        self.assertIsNone(market_outlook(local(at=at), "festival-stock", influences=[signal])["demand_direction"])

    def test_business_closure_overrides_opening_and_supplier_is_private(self):
        slots = [
            BusinessSlot("guild-inn", "opening", event(ident="open")),
            BusinessSlot("guild-inn", "closure", event(ident="close", at=AT.add(minutes=15), duration=15)),
            BusinessSlot("guild-inn", "supplier", event(ident="supplier", audience=Audience("private"))),
        ]
        self.assertEqual(business_opening(slots, "guild-inn", AT), "scheduled-open")
        self.assertEqual(business_opening(slots, "guild-inn", AT.add(minutes=16)), "scheduled-closed")
        self.assertEqual(business_opening(slots, "guild-inn", AT.add(hours=2)), "unknown")
        self.assertEqual(len(business_schedule(slots, "guild-inn", AT, AT.add(days=1), persona="venom")), 2)
        self.assertEqual(len(business_schedule(slots, "guild-inn", AT, AT.add(days=1), persona="duskiel")), 3)

    def test_employment_skill_and_compensation_are_separate(self):
        offer = EmploymentOpportunity("job", "guild-inn", LOC, "cook", "part-time", event(),
                                      skills=("baking",), compensation_ref="negotiated-terms")
        [row] = employment_opportunities([offer], local(), AT.add(days=1), skills={"baking"})
        self.assertTrue(row["eligibility"])
        self.assertEqual(row["compensation_ref"], "negotiated-terms")
        self.assertEqual(employment_opportunities([offer], local(location="remote"), AT.add(days=1)), ())

    def test_preservation_requires_properties_conditions_elapsed_and_authority(self):
        item = {"preservation": ["drying", "validated-magic"], "spoilage": "perishable", "storage": "dry rack"}
        storage = {"method": "drying", "condition": "verified dry", "source_ref": "observed"}
        self.assertEqual(preservation_review(item, storage, elapsed_minutes=45)["spoilage_review"], "unresolved")
        self.assertEqual(preservation_review(item, storage, elapsed_minutes=45,
                                             authorized_play=True)["spoilage_review"], "owner-review")
        missing_spell = preservation_review(item, {**storage, "method": "validated-magic"},
                                            elapsed_minutes=45, authorized_play=True)
        self.assertFalse(missing_spell["method_supported"])
        self.assertEqual(missing_spell["spoilage_review"], "unresolved")

    def test_finance_authority_stays_read_only_and_access_scoped(self):
        path = ROOT / "state/finance-ledger.json"
        before = path.read_bytes()
        market = market_references(ROOT, "duskiel", market_id="caelthorne", price_ids=("chandler-house-deed",))
        self.assertEqual(market["price_references"][0]["kind"], "historical-transaction")
        self.assertEqual(build_economy_context(ROOT, "venom", observer="player")["accounts"], [])
        self.assertEqual(path.read_bytes(), before)


class ActivityTests(unittest.TestCase):
    def test_activity_filters_permission_duration_weather_and_season(self):
        activity = dict(id="walk", category="recreation", description="Walk", source_refs=SOURCE,
                        permissions=["access"], duration_minutes=[15, 75], avoid_weather=["flood-risk"],
                        windows=[{"seasons": ["summer"]}])
        [view] = activity_opportunities([activity], local(weather=weather_snapshot()), location_verified=True,
                                         permissions={"access"})
        self.assertEqual(view["status"], "unsuitable")
        self.assertEqual(view["duration_minutes"], [15, 75])
        self.assertIsNone(view["expected_cost_cp"])
        clear = local(weather=weather_snapshot(pattern="clear", warnings=()))
        for permission, status in ((None, "unresolved"), ({"access"}, "available")):
            [view] = activity_opportunities([activity], clear, location_verified=True, permissions=permission)
            self.assertEqual(view["status"], status)
        winter = local(hemisphere="south", weather=weather_snapshot(pattern="clear", warnings=()))
        [view] = activity_opportunities([activity], winter, location_verified=True, permissions={"access"})
        self.assertEqual(view["status"], "unsuitable")

    def test_private_activities_keep_exact_persona(self):
        activity = dict(id="private", category="social", description="Private", source_refs=SOURCE,
                        visibility="private", reader_ids=("theron-ashvale",))
        self.assertEqual(activity_opportunities([activity], local(), viewer_id="duskiel"), ())
        self.assertEqual(len(activity_opportunities([activity], local(), viewer_id="theron-ashvale")), 1)

    def test_optional_participation_and_decline(self):
        activity = event(invitations=(Invitation("garrun-flintbeard", "declined"),))
        with self.assertRaisesRegex(ValueError, "participants"):
            ActivityBooking(activity, ("duskiel", "garrun-flintbeard"), LOC)
        self.assertEqual(ActivityBooking(activity, ("duskiel",), LOC).status, "scheduled")

    def test_independent_work_and_family_schedules_respect_privacy(self):
        actor = "garrun-flintbeard"
        rest = event(organizer=actor, ident="family-rest", audience=Audience("private", ("duskiel",)))
        work = event(organizer=actor, ident="work", at=AT.add(hours=3), duration=45)
        view = npc_availability(ROOT, actor, AT, AT.add(hours=6), viewer_id="duskiel", appointments=(rest, work))
        self.assertEqual(view["status"], "busy")
        self.assertEqual([item.entry_id for item in view["appointments"]], ["family-rest", "work"])
        other = npc_availability(ROOT, actor, AT, AT.add(hours=6), viewer_id="venom", appointments=(rest, work))
        self.assertEqual([item.entry_id for item in other["appointments"]], ["work"])
        self.assertTrue(view["ambitions"])

    def test_availability_does_not_establish_location_health_or_consent(self):
        actor = "garrun-flintbeard"
        declined = event(invitations=(Invitation(actor, "declined"),))
        options = dict(root=ROOT, actor=actor, start=AT, end=AT.add(hours=1),
                       viewer_id="duskiel", appointments=(declined,))
        result = npc_availability(**options)
        self.assertEqual(result["appointments"], ())
        self.assertEqual(result["status"], "unresolved")
        self.assertEqual(npc_availability(**options, health_allows=False)["status"], "unavailable")
        self.assertEqual(npc_availability(**options, health_allows=True, location_confirmed=True,
                                          capacity_confirmed=True)["status"], "available-for-invitation")

    def test_end_review_and_progression_route_require_actual_evidence(self):
        pending = ActivityBooking(event(), ("duskiel",), LOC)
        played = ActivityBooking(event(), ("duskiel",), LOC, "completed", "played-event", AT.add(hours=1))
        before = deepcopy(progression_view(ROOT, "duskiel", gm=True))
        self.assertIsNone(progression_review(pending, qualifying_basis="training"))
        self.assertIsNone(progression_review(played))
        self.assertEqual(progression_review(played, qualifying_basis="training"), "character-progression")
        self.assertEqual(progression_view(ROOT, "duskiel", gm=True), before)
        options = dict(authorized_play=True, resolved_refs={"played-event"})
        self.assertEqual(close_activity_review([pending, played], AT.add(hours=2), **options), (played,))
        with self.assertRaisesRegex(ValueError, "duplicated"):
            close_activity_review([played, played], AT.add(hours=2), **options)
        with self.assertRaisesRegex(ValueError, "played time"):
            close_activity_review([played], AT, **options)


class DowntimeTests(unittest.TestCase):
    def setUp(self):
        self.auth = dict(now=AT, authorized_play=True, authority_ref="player-authority",
                         actor_permissions={"duskiel", "garrun-flintbeard", "crossroads-company", "shadow-legion"})

    def slot(self, activity="slot", actor="duskiel", cap=None):
        return DowntimeSlot(activity, (actor,), LOC, AT, AT.add(hours=3), "receipt", cap)

    def test_parallel_independent_tasks_count_one_interval_and_restore(self):
        slots = (self.slot(), self.slot("other", "garrun-flintbeard"))
        plan = plan_downtime(AT, AT.add(days=14), slots, **self.auth)
        self.assertEqual(plan.elapsed_minutes, 14 * 1440)
        snapshot = json.loads(json.dumps(plan.snapshot()))
        auth = self.auth.copy()
        auth.pop("authority_ref")
        self.assertEqual(restore_downtime(snapshot, **auth), plan)
        with self.assertRaisesRegex(ValueError, "authorized"):
            restore_downtime(snapshot, **(auth | {"authorized_play": False}))

    def test_requires_calendar_progress_authorization_and_bound(self):
        for start, end, auth in (
            (AT, AT.add(hours=1), self.auth | {"authorized_play": False}),
            (AT.add(hours=1), AT.add(hours=2), self.auth),
            (AT, AT.add(days=91), self.auth),
        ):
            with self.subTest(start=start, end=end):
                with self.assertRaisesRegex(ValueError, "authorized play"):
                    plan_downtime(start, end, [], **auth)

    def test_overlapping_physical_work_and_repeat_ids_rejected(self):
        with self.assertRaisesRegex(ValueError, "simultaneous"):
            plan_downtime(AT, AT.add(days=1), (self.slot(), self.slot("another")), **self.auth)
        with self.assertRaisesRegex(ValueError, "distinct"):
            plan_downtime(AT, AT.add(days=1), (self.slot(), self.slot()), **self.auth)
        slots = (self.slot(cap="known-capability"), self.slot("another", cap="known-capability"))
        with self.assertRaisesRegex(ValueError, "authority"):
            plan_downtime(AT, AT.add(days=1), slots, **self.auth)
        plan = plan_downtime(AT, AT.add(days=1), slots, concurrency_limits={("duskiel", "known-capability"): 2}, **self.auth)
        self.assertEqual(plan.elapsed_minutes, 1440)
        third = self.slot("third", cap="known-capability")
        with self.assertRaisesRegex(ValueError, "capacity"):
            plan_downtime(AT, AT.add(days=1), (*slots, third),
                          concurrency_limits={("duskiel", "known-capability"): 2}, **self.auth)

    def test_captain_and_legion_authority_are_distinct(self):
        company = self.slot(actor="crossroads-company")
        legion = self.slot(activity="legion-work", actor="shadow-legion")
        with self.assertRaisesRegex(ValueError, "authority"):
            plan_downtime(AT, AT.add(days=1), (company,), company_authority="duskiel", **self.auth)
        with self.assertRaisesRegex(ValueError, "authority"):
            plan_downtime(AT, AT.add(days=1), (company, legion), company_authority="garrun-flintbeard", **self.auth)
        result = plan_downtime(AT, AT.add(days=1), (company,), company_authority="garrun-flintbeard", **self.auth)
        self.assertEqual(len(result.slots), 1)


class IntegrationTests(unittest.TestCase):
    def test_profile_sources_and_scoped_projection(self):
        data = load_catalog(ROOT)
        self.assertTrue(data["wildlife"])
        conditions = local(location="silverbrook-outlying-hive-gardens")
        profile_key = "brambleback-habitat-reference"
        self.assertEqual(seasonal_projection(ROOT, conditions, subject=profile_key,
                                             persona="duskiel")["wildlife_activity"], ())
        [row] = seasonal_projection(ROOT, conditions, subject=profile_key, habitat="cultivated-hives",
                                    persona="duskiel", grants={("duskiel", profile_key)})["wildlife_activity"]
        self.assertEqual(row["status"], "potential")
        self.assertEqual(row["evidence"], "documented-reference")
        self.assertIsNone(row["characteristics"]["population_ref"])

    def test_current_checkpoint_festival_and_startup_preserved(self):
        protected = ("state/checkpoint.json", "state/session4.json", "state/events/registry.json",
                     "state/weather/state.json", "state/finance-ledger.json", "entities/characters/elira-dawnpetal.md")
        before = {path: (ROOT / path).read_bytes() for path in protected}
        checkpoint = json.loads(before["state/checkpoint.json"])
        self.assertEqual(checkpoint["status"], "ENDED")
        report = startup(ROOT)
        self.assertEqual(report["checkpoint"]["date"], checkpoint["date"])
        self.assertEqual(report["calendar"]["annual_day"], checkpoint["calendar"]["annual_day"])
        self.assertEqual(report["seasonal_life"]["local_records_status"], "unresolved-location")
        festival = report["seasonal_life"]["festival_plan"]
        self.assertEqual([festival[key]["day"] for key in ("proposed_delivery_day", "opening_day", "closing_day")],
                         [359, 361, 365])
        self.assertEqual(festival["status"], "completed")
        self.assertTrue(festival["supplier_delivery_confirmed"])
        self.assertIsNone(festival_plan(ROOT, checkpoint, persona="theron-ashvale"))
        self.assertEqual({path: (ROOT / path).read_bytes() for path in protected}, before)

    def test_rescheduled_private_commitment_in_startup(self):
        checkpoint = json.loads((ROOT / "state/checkpoint.json").read_text())
        year, day = map(int, checkpoint["date"].split()[1::2])
        now = CampaignMoment.from_stamp(dict(year=year, day=day, time=checkpoint["time"]))
        at = now.add(days=1)
        active = checkpoint["provenance"]["wandering_bard"]["active_persona"].casefold()
        appointment = event(ident="booked", at=at, organizer=active, audience=Audience("private"),
                            changes=(EventChange(at, SOURCE, new_start=at.add(days=1)),))
        view = startup(ROOT, personal_appointments=(appointment,))["seasonal_life"]
        self.assertEqual(view["personal_commitments"][0]["window"]["start"]["annual_day"], at.add(days=1).annual_day)
        self.assertEqual(view["climate_status"], "unresolved")
        self.assertEqual(view["weather_status"], "unestablished")


if __name__ == "__main__":
    unittest.main()

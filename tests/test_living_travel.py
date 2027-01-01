"""Synthetic projections only. Never roll against or write campaign data."""
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import unittest

from html import escape
from snapshot_helpers import current_event_stamp, current_scene

from scripts import living_travel as t, travel_context as ui, travel_encounters as road
from scripts import travel_transportation as fleet
from scripts.agency import tick, INTENSITY
from scripts.campaign_context import build_context
from scripts.validate import read_json

ROOT = Path(__file__).resolve().parents[1]
START = dict(year=1, day=365, time="23:55")
EDGE = dict(route="fixture", origin="start", destination="finish", confirmed=True)
OK = {"choice", "leadership", "transport", "conditions", "access"}
ASSET = dict(id="cart", owner="owner", custodian="driver", location="start", permissions=["guest"],
             source="receipt", terrain=["forest"], available=True, fit=True, rental=False)
ARGS = ("guest", "start", "forest")


def at(n):
    return t.stamp(tick(START)+n)


def advance(trip, state, minutes, point="ford", **options):
    return t.step(trip, state, ref=str(len(trip.records)), source="scene", at=at(minutes),
                  position=point, authorized_play=True, **options)


def depart():
    trip = t.Trip("sample", "start", "finish", ("garrun-flintbeard", "duskiel"), "garrun-flintbeard", True)
    plan = t.step(trip, "Planning", ref="plan", source="choice")
    ready = t.step(plan, "Ready", ref="ready", source="review", edge=EDGE, approvals=OK)
    return advance(ready, "Departed", 0, "start", edge=EDGE, approvals=OK)


class LivingTravel(unittest.TestCase):
    def test_references_and_direction(self):
        ui.validate_travel(ROOT)
        edges = list(t.routes(ROOT))
        self.assertEqual(len({e["route"] for e in edges}), 20)
        self.assertEqual(sum(e["confirmed"] for e in edges), 4)
        self.assertFalse(any(e["confirmed"] for e in edges if e["reverse"]))
        self.assertTrue(all(e["distance"] is None for e in edges))
        self.assertFalse(next(t.routes(ROOT, "ashvale-estate", "eastrun", "walking"))["estimates"])
        self.assertTrue(next(t.routes(ROOT, "eastrun", "briarfall-crossing", "walking"))["estimates"])
        self.assertFalse(next(t.routes(ROOT, "eastrun", "briarfall-crossing", "wagon"))["estimates"])

    def test_atlas_planning(self):
        comparison = t.atlas("eastrun", "briarfall-crossing", "walking")
        self.assertEqual(comparison["planning_only"]["status"], "incomplete")
        self.assertNotEqual(comparison["straight_line"], comparison["planning_only"])

    def test_plan_is_not_departure(self):
        plan = t.step(t.Trip("j", "start", "finish", ("a",), "a"), "Planning", ref="1", source="proposal")
        self.assertIsNone(plan.departure)
        self.assertIsNone(plan.actual)
        for changes in (dict(edge=EDGE | dict(confirmed=False)), dict(approvals=OK-{"access"}), dict(at=START)):
            with self.assertRaises(ValueError):
                t.step(plan, "Ready", ref="2", source="review", **(dict(edge=EDGE, approvals=OK) | changes))
        with self.assertRaises(ValueError):
            advance(plan, "Arrived", 10, "finish")
        with self.assertRaises(ValueError):
            advance(replace(depart(), leader="duskiel"), "Traveling", 3)

    def test_rollover_mountain_delay_ford_and_arrival(self):
        self.assertEqual(t.estimate(START, [("walk", 5, "source")]), dict(year=2, day=1, time="00:00"))
        self.assertIsNone(t.estimate(START, [("river crossing", None, "unknown")]))
        observations = t.conditions(terrain=("mountain", "survey"), season=("winter", "local"),
                                    weather=("snow", "observed"), road=("pass", "map"))
        with self.assertRaises(ValueError):
            t.conditions(modifier=(2, "fiction"))
        trip = advance(depart(), "Traveling", 5, observations=observations)
        delayed = advance(trip, "Delayed", 25, deadlines=[("job", at(15))])
        self.assertEqual(delayed.records[-1][-1], ("job",))
        stopped = advance(delayed, "Interrupted", 26)
        self.assertEqual(stopped.point, "ford")
        self.assertIsNone(stopped.arrival)
        with self.assertRaises(ValueError):
            advance(stopped, "Traveling", 10)
        with self.assertRaises(ValueError):
            advance(stopped, "Arrived", 30, "elsewhere", approvals={"arrival"})
        done = advance(stopped, "Arrived", 32, "finish", approvals={"arrival"})
        self.assertEqual(done.arrival-done.departure, 32)
        with self.assertRaises(ValueError):
            advance(done, "Arrived", 40)

    def test_inn_camp_and_recovery(self):
        site = dict(source="quote", owner="inn", permission=True, available=True, services=["beds"],
                    vacancies=2, quoted_cp=10)
        self.assertEqual(fleet.lodging(site, 2), 10)
        with self.assertRaises(ValueError):
            fleet.lodging(site, 3)
        with self.assertRaises(ValueError):
            advance(depart(), "Camping", 25)
        camp = advance(advance(depart(), "Traveling", 25), "Camping", 25, approvals={"site"})
        rest = advance(camp, "Resting", 65, approvals={"site"})
        self.assertEqual(rest.through-camp.through, 40)
        self.assertFalse(hasattr(rest, "hp"))

    def test_parallel_independent_work(self):
        activity = dict(actual_start=START, actual_end=None, estimated_duration=5, actor_ids=["reader"],
                        current_status="active", exclusive=True, location_id="wagon", travel_authority="consent",
                        committed_resources=[dict(owner_ref="a", resource_id="book", unit="copy", amount=1)])
        capacity = {("a", "book", "copy"): 1}
        self.assertEqual(advance(depart(), "Traveling", 10, activities=[activity],
                                 capacity=capacity).through, tick(at(10)))
        for other in [activity, activity | dict(actor_ids=["b"]), activity | dict(organization="shadow-legion"),
                      activity | dict(estimated_duration=11)]:
            with self.assertRaises(ValueError):
                advance(depart(), "Traveling", 10, activities=[activity, other] if not other.get("organization")
                        else [other], capacity=capacity)

    def test_subjective_only(self):
        self.assertEqual(t.thought(START, at(1), 40, duration_authority="fixture"),
                         dict(subjective_minutes=6, personal_mp=0))
        for mp, previous in ((39, None), (50, START)):
            with self.assertRaises(ValueError):
                t.thought(START, at(1), mp, previous_end=previous, duration_authority="fixture")

    def test_mount_and_rental(self):
        fleet.carry(ASSET | dict(carry_lb=100), *ARGS, 80, 20)
        for changes in [dict(owner=None), dict(custodian=None), dict(fit=False), dict(rental=True),
                        dict(location="remote"), dict(terrain=["mountain"]), dict(permissions=[])]:
            with self.assertRaises(ValueError):
                fleet.available(ASSET | changes, *ARGS)
        with self.assertRaises(ValueError):
            fleet.carry(ASSET | dict(id="barrow"), *ARGS, 400, 0)

    def test_freight(self):
        wagon = ASSET | dict(grams=5000, litres=3, seats=0, tare=1000, team=["ox"],
                             harness_verified=True, manifest_verified=True)
        ox = ASSET | dict(id="ox", share=6000, haul=6000)
        load = dict(grams=5000, litres=3, seats=0)
        self.assertEqual(fleet.manifest(wagon, {"ox": ox}, {"box": load}, *ARGS), load)
        for v, a in [({"grams": 4999}, {}), ({"litres": 2}, {}), ({"litres": None}, {}),
                     ({}, {"haul": 5999}), ({"harness_verified": False}, {}), ({}, {"share": 5000})]:
            with self.assertRaises(ValueError):
                fleet.manifest(wagon | v, {"ox": ox | a}, {"box": load}, *ARGS)

    def test_stock_and_company_money(self):
        stock = {("company", "purse", "CP"): 10, ("a", "food", "unit"): 2, ("a", "water", "ml"): 50}
        rows = [dict(key=k, transaction="receipt", delta=-1, source="use", authorized_owner=k[0]) for k in stock]
        after, used = fleet.account(stock, rows, elapsed=True)
        self.assertEqual(list(after.values()), [9, 1, 49])
        for change in (dict(used=used), dict(elapsed=False), dict(balances={}), dict(changes=rows+rows),
                       dict(changes=[rows[0] | dict(authorized_owner="a")])):
            with self.assertRaises(ValueError):
                fleet.account(**(dict(balances=stock, changes=rows, elapsed=True) | change))

    def test_magic(self):
        permit = dict.fromkeys("access learned equipment range destination capacity environment authorized".split(), True)
        permit.update(cost=9, source="spell", pool="personal", method="spatial-step", persona="duskiel",
                      tariff_source="tariff")
        self.assertEqual(fleet.magic("duskiel", "spatial-step", permit, 15, exceptional=True), 6)
        for persona, changes, exceptional in [("venom", {}, True), ("duskiel", {}, False),
                                              ("duskiel", {"access": False}, True), ("duskiel", {"cost": 1}, True)]:
            with self.assertRaises(ValueError):
                fleet.magic(persona, "spatial-step", permit | changes | dict(persona=persona), 15, exceptional=exceptional)
        permit.update(method="residential-anchor", persona="theron-ashvale", seconds=60, prepared=True, cost=120)
        self.assertEqual(fleet.magic("theron-ashvale", "residential-anchor", permit, 120, pounds=200, living=False), 0)
        for load, living in [(201, False), (10, True)]:
            with self.assertRaises(ValueError):
                fleet.magic("theron-ashvale", "residential-anchor", permit, 120, pounds=load, living=living)
        with self.assertRaises(ValueError):
            fleet.storage({}, "a", "passenger", living=True, occupied=0, amount=1)

    def test_comparison_only(self):
        counts = Counter(road.classify(i, comparison=True)[1] for i in range(1, 21))
        self.assertEqual(counts, dict(uneventful=5, social=3, commercial=2, **{"wildlife-or-discovery": 2},
                                     environment=2, assistance=2, suspicious=1, hostile=2, exceptional=1))
        self.assertEqual(sum(counts.values())*5, 100)
        for bad in (0, 21, True, 1.5, "4"):
            with self.assertRaises(ValueError):
                road.classify(bad, comparison=True)

    def test_approved_integrity(self):
        self.assertEqual(INTENSITY["Road danger"], 3)
        self.assertEqual(road.classify(6, "woodland-unpatrolled"), (4, "criminal"))
        self.assertEqual(road.classify(1, "lawless-contested"), (1, "severe-hostile"))
        self.assertEqual(road.classify(20, "protected"), (20, "rare-opportunity"))
        log = {}
        def check(meaningful):
            return road.check("segment", "countryside", "evidence", log, lambda: 16,
                              meaningful=meaningful, authorized_play=True)
        with self.assertRaises(ValueError):
            check(False)
        self.assertEqual(check(True).category, "uneventful")
        with self.assertRaises(ValueError):
            check(True)
        self.assertEqual(log["segment"].raw, 16)

    def test_eligible_options_only(self):
        candidate = dict(ref="observe", geography="habitat", mechanics="species", availability="present", source="cue")
        for category in ("wildlife-or-discovery", "travelers", "social", "commercial", "assistance", "environment",
                         "suspicious", "hostile"):
            self.assertEqual(road.eligible(category, [candidate | dict(category=category)]), ("observe",))
        for category in ("exceptional", "uneventful", "severe-hostile"):
            self.assertFalse(road.eligible(category, [candidate | dict(category=category)]))

    def test_context_and_panels(self):
        owner = "entities/creatures/barrow.md"
        card = ui.Disclosure("animal", "barrow", "Carrier <sample>", owner, sha256((ROOT/owner).read_bytes()).hexdigest())
        query = dict(section="animal", subject="barrow", grants=[("duskiel", card)])
        self.assertEqual(build_context(ROOT, "venom", ["travel"], travel_query=query), {"travel": []})
        self.assertFalse(ui.context(ROOT, "duskiel", **(query | dict(grants=[("duskiel", replace(card, digest="x"))]))))
        panel = ui.render(ROOT, "duskiel", [("animal", "barrow")], query["grants"])
        self.assertIn("&lt;sample&gt;", panel)
        self.assertEqual(panel.count("</details>"), 1)
        checkpoint = read_json(ROOT / "state/checkpoint.json")
        active = checkpoint["provenance"]["wandering_bard"]["active_persona"].casefold()
        inactive = "venom" if active == "duskiel" else "duskiel"
        location = ui.render(ROOT, active, [("location", "current")], query["grants"])
        self.assertEqual(location.count("</details>"), 1)
        self.assertNotIn("Hollow Exchange", location)
        self.assertIn(escape(current_scene(ROOT)["location"]), location)
        self.assertFalse(ui.context(ROOT, inactive, section="location", subject="current"))
        self.assertFalse(ui.context(ROOT, "venom", section="pin", subject="secret"))
    def test_shared_owner_and_replay(self):
        quest = "travel-routes"
        owner = f"entities/mechanics/{quest}.md"
        old = b"synthetic earlier snapshot"
        change = dict(owner_path=owner, domain="travel", claim_id=t.claim("travel", "segment"),
                      before_sha256=sha256(old).hexdigest(), after_sha256=sha256((ROOT/owner).read_bytes()).hexdigest())
        event = read_json(ROOT/"state/events/registry.json")["events"][0] | dict(**current_event_stamp(ROOT),
            event_id="fixture-progress", event_type="travel-encounter", originating_system="travel",
            actor_ids=["duskiel"], affected_entity_ids=[quest], quest_refs=[], public_persona_id="duskiel",
            visibility="gm-restricted", reconciliation_status="staged", chronological_sequence=1,
            session_id="fixture", source_refs=[owner], state_changes=[change])
        def check(events, snapshot=old):
            t.reconcile(ROOT, dict(schema_version=1, events=[]), dict(schema_version=1, events=events),
                            lambda path: snapshot if path == owner else (ROOT/path).read_bytes(),
                            authorized_play=True, event_id="fixture-progress", domain="travel",
                            basis="segment", persona="duskiel", owner=owner, evidence=[owner])
        check([event])
        with self.assertRaises(ValueError):
            check([event], b"stale")
        with self.assertRaises(ValueError):
            check([event | current_event_stamp(ROOT, minutes=-1)])
        with self.assertRaises(ValueError):
            check([event, event | dict(event_id="retry", chronological_sequence=2)])

    def test_withdrawal_and_return(self):
        trip = advance(depart(), "Interrupted", 6)
        with self.assertRaises(ValueError):
            advance(trip, "Cancelled", 7)
        withdrawn = advance(trip, "Cancelled", 7, approvals={"withdrawal"})
        self.assertIsNone(withdrawn.actual)
        self.assertEqual(withdrawn.through-trip.departure, 7)
        back = advance(trip, "Returning", 7, edge=EDGE | dict(origin="ford", destination="start"), approvals=OK)
        self.assertEqual(advance(back, "Arrived", 20, "start", approvals={"arrival"}).actual, "start")

    def test_owner_audit(self):
        for ident, phrase in [("creatures/barrow", "400 lb"), ("creatures/bruno-thornroot", "Thornroot household"),
                              ("items/sovereign-expedition-wagon", "60 MP"), ("items/vanguard-wagon", "120 MP"),
                              ("items/ashvale-wagon", "80/80"), ("items/sovereign-celestial-ark", "emergency return"),
                              ("items/modular-utility-wagon-system", "each own half"),
                              ("items/salvage-freight-wagon-i", "1,000 CP receivable"),
                              ("items/crossroads-expedition-wagon", "1,500 kg"),
                              ("items/sovereign-infinite-vault-i", "Living-creature storage prohibited"),
                              ("mechanics/theron-spells", "Ward Sense: 5 MP")]:
            self.assertIn(phrase, (ROOT/"entities"/(ident+".md")).read_text())
        self.assertEqual(list(INTENSITY.values()), [3, 4, 3, 5, 3, 3, 4])

    def test_flight_uses_owner_tariffs(self):
        permit = dict.fromkeys("access learned equipment range destination capacity environment authorized atmosphere control".split(), True)
        permit.update(cost=68, source="spell", pool="personal", method="wind-flight", persona="theron-ashvale",
                      tariff_source="registry", minutes=2, burst_seconds=10)
        def fly(**changes):
            return fleet.magic("theron-ashvale", "wind-flight", permit | changes, 70)
        self.assertEqual(fly(), 2)
        for change in [dict(cost=25), dict(burst_seconds=11), dict(atmosphere=False), dict(control=False),
                       dict(pool="wagon"), dict(minutes=3, cost=72)]:
            with self.assertRaises(ValueError):
                fly(**change)

    def test_itinerary_never_infers_a_missing_road(self):
        stops = ["ashvale-estate", "eastrun", "briarfall-crossing", "worldroot"]
        review = dict(source="fixture", access=True, passable=True, transport=True, jurisdiction=True)
        key = ("route-ashvale-eastrun", *stops[:2], "walking")
        legs = t.itinerary(ROOT, stops, "walking", reviews={key: review})
        self.assertTrue(legs[0]["choices"][0]["verified_for_mode"])
        self.assertFalse(legs[1]["choices"][0]["verified_for_mode"])
        self.assertEqual(legs[2]["choices"], [])
        self.assertFalse(t.itinerary(ROOT, stops, "wagon", reviews={key: review})[0]["choices"][0]["verified_for_mode"])

    def test_tampered_history_and_proposal_rejected(self):
        from unittest.mock import patch
        for name, key, value in [("history-audit", "supported_distance", 1), ("encounter-review", "comparison_only", False)]:
            def altered(path):
                data = read_json(path)
                if path.stem == name:
                    (data[0] if isinstance(data, list) else data)[key] = value
                return data
            with patch.object(ui, "read_json", altered), self.assertRaises(ValueError):
                ui.validate_travel(ROOT)

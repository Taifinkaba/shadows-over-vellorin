"""Synthetic A–L release paths. No fixture writes into the campaign tree."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import unittest

import test_quests as jobs
import test_living_travel as road
import test_living_inventory as stock
import test_living_combat as battle
import test_magic_engineering as lab
import test_relationships as social
import test_shared_events as events
from scripts import campaign_library as library, session_bridge as bridge, factions
from scripts.campaign_context import unified
from scripts.living_guilds import eligible
from scripts.validate import read_json

ROOT = Path(__file__).resolve().parents[1]


def cash(owner, balance, delta, transaction="receipt"):
    key = (owner, "cash", "CP")
    amount, used = road.fleet.account({key: balance}, [dict(key=key, delta=delta, transaction=transaction,
                                        source="synthetic", authorized_owner=owner)], elapsed=True)
    return amount[key], used


class Integration(unittest.TestCase):
    def test_a_contract_to_closed(self):
        self.assertTrue(eligible(terms_ref="terms", verified=jobs.EVIDENCE, available=True,
                                 required={"reviewed"}, satisfied={"reviewed"}))
        terms = replace(jobs.TERMS, gross_cp=1000, commission_basis_cp=1000, submission=True, verification=True)
        offer = replace(jobs.NEED, category="Guild contracts", guild=jobs.WAYFARERS, offer=terms)
        details = dict(contract=jobs.row("contract", contract_id="fixture", status="Offered contract",
                                         issuer_ref="client", employer_ref="client", administrator_ref="assessor"),
                       branch=jobs.row("branch", regional_jurisdiction="town", operating_status="active",
                                       staff_refs=["assessor"], contract_board_refs=["local"]),
                       review=jobs.review("offer"), board_ref="local", available_boards={"local"},
                       authorized_issuers={("client","client","fixture")})
        active = jobs.act(jobs.accept(jobs.generate(offer, guild_reviews={"fixture":details})[0]), "Active")
        arrival = road.advance(road.depart(), "Arrived", 30, "finish", approvals={"arrival"})
        work = jobs.resolve(active, minute=active.minute+arrival.arrival-arrival.departure)
        for step in ("Objectives resolved", "Submitted", "Verified", "Payment authorized"):
            work = jobs.act(work, step)
        bill = jobs.money.account(ROOT, work, verified=jobs.EVIDENCE, receipts=[("receipt",900)])
        paid = jobs.act(work, "Paid", payment=bill)
        self.assertEqual((cash("worker",10,bill.net_after_costs)[0], bill.commission), (910,100))
        self.assertEqual(jobs.act(paid,"Closed",outstanding=()).status, "Closed")
        with self.assertRaises(ValueError):
            jobs.act(paid, "Paid", payment=bill)

    def test_b_independent(self):
        terms = replace(jobs.TERMS,gross_cp=120,objectives=(replace(jobs.PRIMARY,work_minutes=45),))
        work = jobs.active(terms)
        with self.assertRaises(ValueError):
            jobs.resolve(work, minute=work.minute+10, worked_minutes=45)
        done = jobs.resolve(work, minute=work.minute+45, worked_minutes=45)
        authorized = jobs.act(jobs.act(done,"Objectives resolved"), "Payment authorized")
        bill = jobs.money.account(ROOT, authorized, verified=jobs.EVIDENCE, receipts=[("receipt",120)])
        self.assertEqual((bill.commission,cash("artisan",5,bill.payable)[0]),(0,125))

    def test_c_condition_and_objective(self):
        fixture = battle.CombatTests()
        fixture.setUp()
        hit = fixture.attack(activation=(fixture.a,"staff",6), raw_damage=50)
        result = battle.apply_receipt(fixture.encounter, hit)
        self.assertEqual([p.points for p in result.pools][:2],[12,35])
        injury = battle.Injury("bruise",fixture.b,hit.event_id,"bruise","leg","serious",(battle.RULE,))
        status = battle.stage_condition(result, **(fixture.common | dict(event_id="injury",sequence=2,
            origin_ref=hit.event_id,action_ref="assessment",injuries=(injury,),consciousness="conscious",
            function="impaired",mortality="dying")))
        self.assertTrue(status.after.injuries)
        objective = replace(jobs.PRIMARY, solutions={"document"}, proof={"proof"})
        task = jobs.active(replace(jobs.TERMS,objectives=(objective,)))
        reported = jobs.resolve(task, "document", event=status.event_id)
        self.assertIsNone(reported.payment)

    def test_d_trade(self):
        fixture = stock.InventoryTests()
        fixture.setUp()
        balance, used = cash("buyer",80,-30,"sale")
        buyer = replace(fixture.item, owner="buyer", custodian="buyer")
        change = stock.Change("purchase","wood",buyer)
        receipt = fixture.staged(change, financial_ids=("sale",),context=fixture.context | dict(
            title_authority={"wood"}, verified_financial_ids={ref for ref,key in used}))
        after = stock.apply(fixture.inventory,receipt)
        self.assertEqual((balance, after.items[0].owner, after.items[0].quantity),(50,"buyer",5))
        with self.assertRaises(ValueError):
            stock.apply(after,receipt)

    def test_e_rental(self):
        asset = road.ASSET | dict(rental=True, terms="seven days", rental_valid=True)
        balance, _ = cash("guest", 80, -20)
        road.fleet.available(asset,*road.ARGS)
        self.assertEqual((asset["owner"], asset["custodian"], balance),("owner","driver",60))
        with self.assertRaises(ValueError):
            road.fleet.available(asset | dict(rental_valid=False),*road.ARGS)

    def test_f_research(self):
        trial = lab.EngineeringTests()
        trial.setUp()
        experiment = trial.stage(outcome="failed")
        self.assertFalse(experiment.scope)
        for fault in (dict(resources_verified=False),dict(prerequisites_met=False)):
            with self.assertRaises(ValueError):
                trial.stage(context=trial.context | fault)
        with self.assertRaises(ValueError):
            trial.stage(outcome="certified")

    def test_g_road_to_arrival(self):
        wagon = road.ASSET | dict(grams=10,litres=5,seats=0,tare=10,team=["ox"],harness_verified=True,manifest_verified=True)
        team = {"ox":road.ASSET | dict(id="ox", share=15,haul=18)}
        road.fleet.manifest(wagon,team,{"bag":dict(grams=5,litres=2,seats=0)},*road.ARGS)
        trip = road.depart()
        receipt = road.road.check(trip.route,"countryside","fixture",{},lambda:15,authorized_play=True,meaningful=True)
        arrived = road.advance(trip,"Arrived",10,"finish",approvals={"arrival"})
        key = ("guest","food","unit")
        remaining,_ = road.fleet.account({key:3}, [dict(key=key,delta=-1,transaction="meal",source="fixture",
                                                         authorized_owner="guest")], elapsed=arrived.arrival>trip.departure)
        self.assertEqual((receipt.category,remaining[key],cash("guest",5,-3)[0]),("uneventful",2,2))

    def test_h_parallel(self):
        def task(name):
            return dict(actual_start=road.START,actual_end=None,estimated_duration=10,actor_ids=[name],
                        current_status="active",exclusive=True,location_id="start",travel_authority="permission",
                        committed_resources=[dict(owner_ref="team",resource_id="tools",unit="kit",amount=1)])
        rows = [task("researcher"),task("delegate") | dict(organization="shadow-legion",directive="prior",
                members=["delegate"],range_evidence="local",resource_evidence="kit",permission="authority",outcome="observed")]
        def run(count):
            return road.advance(road.depart(),"Traveling",10,activities=rows,capacity={("team","tools","kit"):count})
        trip = run(2)
        self.assertEqual(trip.through-trip.departure,10)
        with self.assertRaises(ValueError):
            run(1)

    def test_i_directed_relationship(self):
        records = {"synthetic":social.scenario()}
        event = social.event()
        applied = social.replay_relationship_events(records,[event],public=False)["synthetic"]
        self.assertEqual(applied["directions"][0]["attributes"]["trust"],99)
        self.assertIsNone(applied["directions"][1]["attributes"]["trust"])
        with self.assertRaises(ValueError):
            social.replay_relationship_events(records,[event,event],public=False)

    def test_j_limited_agreement(self):
        parties = {"left","right"}
        for party in parties:
            grant = factions.Delegation(party,party+"-rep","approve","town","proof")
            self.assertTrue(factions.permits_action(grant,faction=party,actor=party+"-rep",action="approve",
                                                   jurisdiction="town",verified_sources={"proof"},available=True))
        pact = factions.Agreement(frozenset(parties),"trade",frozenset({"access"}),"consent",1,5)
        def applies(scope):
            return factions.treaty_applies(pact,party="left",counterparty="right",scope=scope,
                                           obligation="access",minute=3,verified_sources={"consent"})
        self.assertTrue(applies("trade"))
        self.assertFalse(applies("alliance"))

    def test_k_persona(self):
        views = bridge.personas(ROOT)
        self.assertEqual(views["duskiel"]["rank"],"E")
        self.assertEqual(views["blackscale"]["rank"],"S+")
        self.assertIsNone(views["venom"]["rank"])
        self.assertIn("direct-personal-spellcasting",views["venom"]["restricted"])
        self.assertFalse(unified(ROOT,1).get("stats"))

    def test_l_complete_or_nothing(self):
        row = events.live("test-session","objective")
        checkpoint = read_json(ROOT / events.CHECKPOINT)
        day = int(checkpoint["date"].rsplit(" ", 1)[1])
        row.update(visibility="gm-restricted", actor_ids=["duskiel"], public_persona_id="duskiel",
                   campaign_year=int(checkpoint["date"].split()[1]), campaign_day=day, campaign_time=checkpoint["time"])
        paths = [events.QUEST,events.ITEM,"state/finance-ledger.json","state/relationships/records/rel-aeloryn--theron-ashvale.json"]
        domains = ["quest","inventory","finance","relationship"]
        row["state_changes"] = [dict(owner_path=path,domain=domain,claim_id="test-"+domain,
            before_sha256=sha256(b"before").hexdigest(),after_sha256=sha256((ROOT/path).read_bytes()).hexdigest())
            for domain,path in zip(domains,paths)]
        prior = {p:b"before" for p in paths} | {events.CHECKPOINT:(ROOT/events.CHECKPOINT).read_bytes()}
        expected = [(row["event_id"],d,"test-"+d,p) for d,p in zip(domains,paths)]
        def verify(snapshot,claims):
            return bridge.reviewed_batch(ROOT,events.ledger(),events.ledger(row),snapshot,claims)
        approved = verify(prior,expected)
        for original, manifest in [(prior|{paths[-1]:b"stale"},expected),(prior,expected[:-1])]:
            with self.assertRaises(ValueError):
                verify(original,manifest)
        self.assertEqual(dict(approved),{path:(ROOT/path).read_bytes() for path in paths})
        self.assertEqual(prior[paths[0]],b"before")


class ReleaseViews(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gm = library.Library(ROOT,gm=True)
        cls.public = library.Library(ROOT)

    def context(self, level, **options):
        return unified(ROOT,level,gm=True,library=self.gm,**options)

    def test_visibility_first(self):
        entries = read_json(ROOT/"index.json")["entries"]
        secret = {i["id"] for i in entries if i["visibility"] == "gm-secret"}
        self.assertFalse(secret.intersection(self.gm.rows))
        self.assertFalse(secret.intersection(self.public.rows))
        for term in ("Blackscale","theron-ashvale","earned_purse_cp","Vespara meeting"):
            self.assertEqual(self.public.search(query=term)["total"],0)
        for key in ["source:checkpoint","source:accounts","persona:venom","source:handoff"]:
            with self.assertRaises(ValueError):
                self.public.dossier(key)
        with self.assertRaises(ValueError):
            unified(ROOT,5,library=self.gm)
        self.assertTrue(all(r["visibility"]=="player-reviewed" for r in self.public.rows.values()))

    def test_references_and_alias(self):
        for path in {r["owner"] for r in self.gm.rows.values()}:
            self.assertTrue((ROOT/path).is_file(),path)
        entries = read_json(ROOT/"index.json")["entries"]
        self.assertTrue({r["id"] for r in entries if r["visibility"]=="gm-reference"} <= self.gm.rows.keys())
        self.assertEqual(self.context(4,subject="Blackscale")["id"],"theron-ashvale")
        self.assertEqual(self.context(4,subject="Ward Sense")["id"],"spells:ward-sense")
        self.assertEqual(self.context(4,subject="G-215")["content"]["payment_status"],"historically-paid")
        self.assertTrue(self.context(4,subject="Chandler's House")["owner"].endswith("chandlers-house.md"))
        self.assertIn("source_record",self.context(4,subject="barrow")["content"])

    def test_ambiguous_and_deterministic(self):
        lib = library.Library(ROOT)
        for n in (2,1):
            lib.add("fixture-"+str(n),"Similar",["characters"],"fixture","fixture",{},aliases=["Twin"])
        for name in ("Similar","Twin"):
            matches=unified(ROOT,4,library=lib,subject=name)
            self.assertEqual([r["id"] for r in matches["results"]],["fixture-1","fixture-2"])
        page=self.context(5,section="proposals")
        self.assertEqual(page["total"],332)
        self.assertTrue(all(r["status"]=="inactive" for r in page["results"]))
        self.assertFalse({r["id"] for r in page["results"]} &
                         {r["id"] for r in self.context(5,section="proposals",offset=30)["results"]})

    def test_system_and_owner_separation(self):
        self.assertEqual(len(library.GUIDES),27)
        for group, name in library.GUIDES.items():
            self.assertIn("docs/"+name+".md", self.context(3,section=group)["guidance"]["owner"])
        self.assertEqual(self.context(5,section="businesses")["total"],46)
        self.assertEqual(self.context(5,section="properties")["total"],12)
        self.assertEqual(self.context(4,subject="brackenford:willow-lantern")["content"]["service"]["operator_id"],
                         "mara-fenwick")
        self.assertEqual(self.context(5,section="characters",filters={"organization":"crossroads-company"})["total"],9)
        self.assertFalse(self.public.search(section="finances")["results"])
        active_quests = self.context(5, section="quests", filters={"quest": "Active"})["results"]
        active_ids = {row["id"] for row in active_quests}
        self.assertIn("forgotten-custodian", active_ids)
        self.assertNotIn("forbidden-relic", active_ids)
        closed_quests = self.context(5, section="quests", filters={"quest": "Closed"})["results"]
        self.assertIn("forbidden-relic", {row["id"] for row in closed_quests})

    def test_thornbridge_index(self):
        self.assertEqual(self.gm.search(query="Brassbutton")["results"][0]["title"], "Copperleaf Artificers")
        self.assertEqual(self.gm.dossier("s3:contract")["content"]["paid"], False)
        self.assertFalse(self.public.search(query="Liora Fernwhisper")["results"])

    def test_start_and_end(self):
        bridge.release_check(ROOT)
        one=self.context(1)
        cp = read_json(ROOT / "state/checkpoint.json")
        self.assertEqual(one["checkpoint"]["status"], cp["status"])
        self.assertEqual(one["persona"], cp["provenance"]["wandering_bard"]["active_persona"])
        self.assertNotIn("capability_routes",one)
        self.assertEqual(self.context(2)["resources"]["equipped_defense"],cp["resources"]["equipped_defense"])
        text=bridge.handoff(ROOT)
        amounts = (one["wandering"]["earned_purse_cp"], one["wandering"]["emergency_reserve_cp"])
        expected_finances = (tuple(f"{amount:,}" for amount in amounts) if all(x is not None for x in amounts)
                             else ("Closing purse and reserve unverified",))
        if one.get("settlement"):
            expected_finances = (one["settlement"],)
        for word in (one["checkpoint"]["date"], one["checkpoint"]["time"], "START SESSION", "END SESSION",
                     *expected_finances):
            self.assertIn(word,text)
        self.assertLess(len(text),3200)
        packet=dict.fromkeys(bridge.END,"verified unchanged")
        packet["checkpoint"]=one["checkpoint"]
        self.assertEqual(len(bridge.close_review(packet,one["checkpoint"],stopped=True)),2)
        for field in bridge.END:
            with self.assertRaises(ValueError):
                bridge.close_review(packet|{field:None},one["checkpoint"],stopped=True)
        with self.assertRaises(ValueError):
            bridge.close_review(packet,one["checkpoint"]|dict(time="21:01"),stopped=True)

    def test_property_and_business_filters(self):
        self.assertEqual(self.context(5,section="properties",filters={"status":"Unpurchased offer"})["total"],3)
        self.assertEqual(self.context(5,section="properties",filters={"owner":"Duskiel"})["results"][0]["id"],
                         "chandlers-house")
        self.assertEqual(self.context(5,section="businesses",filters={"owner":"Elira"})["results"][0]["id"],
                         "the-gentle-bloom")

    def test_no_undiscovered_atlas_rows(self):
        for row in self.public.search("locations",limit=100)["results"]:
            self.assertNotIn("unverified",row["facets"]["discovery"])
        self.assertEqual(self.gm.dossier("caelthorne")["content"]["atlas"]["mapId"],"vellorin")

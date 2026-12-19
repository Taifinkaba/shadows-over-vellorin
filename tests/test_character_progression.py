"""Synthetic progression cases. No live activities or awards."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil

from scripts.migrate_shared_events import historical_event
from dataclasses import replace
import unittest

from scripts import advancement as a, character_progression as p, inventory as inv, economy_reconciliation as eco
from scripts.campaign_library import Library
from scripts.session_bridge import startup

SHEET = dict(xp=0, level=1, attributes=[10]*6, rank="D", hp=2, mp=None, hp_max=12,
             mp_max=8, defense=None, equipped_defense=14)
PROFILE = dict(kind="ordinary", progression="ordinary", control="npc", legion=False)
ALLOC = [0, 0, 2, 0, 0, 0]
TRACK = dict(name="Masonry", owner="mundane", xp=40, mastery=0)
STAMP = dict(year=862, day=2, time="14:00")


def work(n, actor="worker"):
    ref = f"event-{n}"
    start = dict(STAMP, time=f"1{n}:00")
    old = dict(activity_id=ref, actor_ids=[actor], current_status="active", actual_start=start,
               actual_end=None, estimated_duration=30, completion_conditions=["finished"],
               related_event_refs=[], objective_ref="workshop", originating_system="faction",
               required_resources=[], prerequisites=[], interruption_conditions=[])
    done = dict(old, current_status="completed", actual_end=dict(start, time=f"1{n}:30"),
                actual_outcome="finished", related_event_refs=[ref])
    event = dict(event_id=ref, character_id=actor, activity=[old, done], minutes=30,
                 satisfied=["finished"], verified=True, legion=False, willing=True, rested=True,
                 fit=True, available=True, resources_verified=True, equipment=["tool"], accessible=["tool"],
                 tuition=[], materials=[], contribution=ref, evidence=[ref], assessment="observed",
                 repeat_key="workshop", participation="direct", difficulty="standard", category="training")
    request = dict(event_id=ref, character_id=actor, receipt_id=actor+ref, allocation=[])
    return event, request


def batch(*pairs, profile=PROFILE, **kwargs):
    args = dict(cutoff=STAMP, authorized_play=True, sheets={"worker": SHEET}, profiles={"worker": profile},
                verified={(e["character_id"], e["event_id"]): e for e, _ in pairs},
                requests=[r for _, r in pairs])
    return a.stage_batch(**{**args, **kwargs})


class Progression(unittest.TestCase):
    def test_thresholds_and_growth(self):
        self.assertEqual([p.threshold(i) for i in range(1, 6)], [0, 200, 600, 1200, 2000])
        for i in [0, -1, True, 1.5]:
            self.assertRaises(ValueError, p.threshold, i)
        self.assertEqual(a.advance(SHEET, 199, [], PROFILE)["level"], 1)
        self.assertEqual(a.advance(SHEET, 200, [ALLOC], PROFILE)["level"], 2)
        result = a.advance(SHEET, 600, [ALLOC, ALLOC], PROFILE)
        self.assertEqual((result["level"], result["hp_max"], result["mp_max"]), (3, 23, 18))
        for key in ("rank", "hp", "mp", "defense", "equipped_defense"):
            self.assertEqual(result[key], SHEET[key])
        for alloc in [[], [[1]*6], [[-1, 3, 0, 0, 0, 0]], [ALLOC, ALLOC]]:
            self.assertRaises(ValueError, a.advance, SHEET, 200, alloc, PROFILE)
        self.assertRaises(ValueError, a.advance, dict(SHEET, xp=None), 50, [], PROFILE)

    def test_governing_growth(self):
        for kind in ("unique", "creature"):
            profile = dict(PROFILE, kind=kind, species_growth={"hp_max": 12}, class_growth={"mp_max": 1})
            self.assertRaises(ValueError, a.advance, SHEET, 200, [ALLOC], profile)
            result = a.advance(SHEET, 200, [ALLOC], dict(profile, compatibility_ref="owner"))
            self.assertEqual((result["hp_max"], result["mp_max"]), (24, 9))

    def test_practical_proof(self):
        self.assertEqual(p.RULES["skill_thresholds"], [0, 50, 150, 350, 700, 1250])
        self.assertEqual(a.develop(TRACK, 10, {"theory": "text"})["mastery"], 0)
        proof = dict(promote=True, learned="lesson", demonstration="wall", passed=True,
                     authority="guild", certification="dry wall", tested_scope=["dry wall"])
        kw = dict(authorities=["guild"])
        for bad in [dict(proof, demonstration=None), dict(proof, authority="self"), dict(proof, learned=None)]:
            self.assertRaises(ValueError, a.develop, TRACK, 10, bad, **kw)
        self.assertRaises(ValueError, a.develop, TRACK, 9, proof, **kw)
        self.assertEqual(a.develop(TRACK, 10, proof, **kw)["mastery"], 1)
        master = dict(TRACK, mastery=5, xp=1250)
        self.assertRaises(ValueError, a.develop, master, 100, proof, **kw)
        self.assertEqual(a.develop(master, 0, dict(proof, promote=False, specialization="arch"),
                                  **kw)["mastery"], 5)
        alternate = dict(TRACK, scale="local", mastery=2)
        self.assertEqual(a.develop(alternate, 0, proof, scales={("Masonry", "local"): [0, 5, 10, 40]},
                                   **kw)["mastery"], 3)

    def test_independent_credit(self):
        first, second = work(0), work(1)
        first[0].update(participation="support", difficulty="hard")
        rows = batch(first, second)
        self.assertEqual([r["proposed"]["xp"] for r in rows], [6, 16])
        self.assertEqual(SHEET["xp"], 0)
        self.assertRaises(ValueError, batch, first, second, work(2))
        self.assertRaises(ValueError, batch, first, first)
        second[0].update(category="contract-D", evidence=first[0]["evidence"])
        self.assertRaises(ValueError, batch, first, second)
        self.assertRaises(ValueError, batch, first, history=rows)

    def test_private_reconciliation(self):
        actor = "garrun-flintbeard"
        path = f"entities/characters/{actor}.md"
        source = "changes/chronicles/year862-days062-117-mind-behind-the-mask.md"
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for f in ("index.json", "state/events/schema.json", "state/relationships/registry.json",
                      "state/characters/access.json", source):
                (root / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(p.ROOT / f, root / f)
            cp = json.dumps(dict(date="Year 862 Day 278", time="10:30")).encode()
            (root / "state/checkpoint.json").write_bytes(cp)
            (root / path).parent.mkdir(parents=True)
            old = (p.ROOT / path).read_bytes()
            new = old.replace(b"xp: 2000", b"xp: 2010")
            (root / path).write_bytes(old)
            sheets = {actor: p.snapshot(p.read_sheet(root / path))}
            (root / path).write_bytes(new)
            e, r = work(0, actor)
            e["evidence"] = [source]
            args = dict(profiles={actor: PROFILE}, sheets=sheets, cutoff=dict(STAMP, day=278))
            self.assertRaises(ValueError, batch, (e, r), **args)
            args["history"] = p.read_json(p.ROOT / p.STORE / "day277-migration.json")
            self.assertRaises(ValueError, batch, (e, r), **args)
            for activity in e["activity"]:
                activity["actual_start"]["day"] = 278
            e["activity"][1]["actual_end"]["day"] = 278
            e["absorbed_in_migration"] = True
            self.assertRaises(ValueError, batch, (e, r), **args)
            e["absorbed_in_migration"] = False
            rows = batch((e, r), **args)
            event = historical_event(e["event_id"], "faction-operation", "agency", source,
                                     year=862, day=278, time="10:30")
            event.update(affected_entity_ids=[actor], reconciliation_status="reconciled",
                         chronological_sequence=1, session_id="session-fixture",
                         state_changes=[dict(domain="character", owner_path=path, claim_id=r["receipt_id"],
                                             before_sha256=sha256(old).hexdigest(), after_sha256=sha256(new).hexdigest())])
            args = dict(previous={"events": []}, ledger=dict(schema_version=1, events=[event]),
                        old_file={path: old, "state/checkpoint.json": cp}.__getitem__)
            applied = a.confirm_batch(root, rows, **args)
            self.assertEqual(applied[0]["state"], "applied")
            self.assertEqual(rows[0]["state"], "pending")
            self.assertRaises(ValueError, a.confirm_batch, root, rows, history=applied, **args)
            rows[0]["proposed"]["hp"] = 0
            self.assertRaises(ValueError, a.confirm_batch, root, rows, **args)

    def test_calendar_and_separation(self):
        for field in ("fit", "rested", "available", "willing", "verified", "resources_verified"):
            e, r = work(0)
            self.assertRaises(ValueError, batch, (dict(e, **{field: False}), r))
        e, r = work(0)
        for args in (dict(legion=True), dict(participation="present"), dict(accessible=[])):
            self.assertRaises(ValueError, batch, (dict(e, **args), r))
        for kwargs in (dict(authorized_play=False), dict(cutoff=dict(STAMP, time="10:29")),
                       dict(profile=dict(PROFILE, legion=True)),
                       dict(duties=[dict(e["activity"][0], exclusive=True)])):
            self.assertRaises(ValueError, batch, (e, r), **kwargs)
        for name in ("theron-ashvale", "duskiel", "venom"):
            self.assertRaises(ValueError, batch, work(0, name), profiles={name: PROFILE}, sheets={name: SHEET})

    def test_costs_and_skill(self):
        e, r = work(0)
        e.update(tuition=[["fee", "wallet", "teacher", "CP", 2]], materials=[["use", "brick", 1]],
                 skill="Masonry", skill_xp=10, proof=dict(theory="lesson"))
        sheets = {"worker": dict(SHEET, skill_progress={"Masonry": TRACK})}
        item = inv.Item("brick", "stone", "unit", 2, "worker")
        new = replace(item, quantity=1)
        receipt = inv.Receipt("use", e["event_id"], 1, (862, 2, "10:30"), (), (), (),
                              (inv.Change("consume", "brick", new),), (item,), (new,))
        inventory = inv.Inventory((new,), (), (receipt,))
        leg = eco.Movement("wallet", "teacher", "CP", 2, "service-fee")
        book = eco.Book((), (eco.Receipt("fee", e["event_id"], 1, (862, 2, "10:30"), (),
                                         "teacher", (leg,), (), ()),))
        self.assertRaises(ValueError, batch, (e, r), book=book, sheets=sheets)
        row, = batch((e, r), book=book, inventory=inventory, sheets=sheets)
        self.assertEqual(row["proposed"]["skill_progress"]["Masonry"]["xp"], 50)
        self.assertEqual(row["inventory"], ["use"])
        self.assertEqual(inventory.items[0].quantity, 1)
        e["materials"][0][-1] = 2
        self.assertRaises(ValueError, batch, (e, r), book=book, inventory=inventory, sheets=sheets)

    def test_idempotent_assessments(self):
        path = p.ROOT / p.STORE / "assessments.json"
        cp = p.ROOT / "state/checkpoint.json"
        original = path.read_bytes(), cp.read_bytes()
        for _ in range(2):
            p.validate_progression(p.ROOT)
        self.assertEqual(original, (path.read_bytes(), cp.read_bytes()))
        rows = p.read_json(path)
        for index, award in [(0, "Dungeon Exploration 4/5"), (2, "Mechanisms 3/5"),
                             (3, "Mana Efficiency 3/5"), (4, "Dungeon Exploration 2/5")]:
            self.assertEqual(rows[index]["proposed"]["skills"].count(award), 1)
        self.assertEqual([r["proposed"]["hp_max"] for r in rows], [78, 66, 37, 44, 58, 62, 88, 41])
        self.assertEqual([r["proposed"]["mp_max"] for r in rows], [56, 48, 49, 113, 118, 56, 44, 146])
        self.assertIsNone(rows[-1]["proposed"]["hp"])

    def test_context_boundaries(self):
        key = "garrun-flintbeard"
        self.assertEqual(p.progression_view(p.ROOT, key, audit=True), {})
        self.assertNotIn("progression", Library(p.ROOT).dossier(key)["content"])
        view = Library(p.ROOT, gm=True).dossier(key)["content"]["progression"]
        sheet = p.read_sheet(p.ROOT / "entities/characters" / (key + ".md"))
        self.assertEqual(view["current_sheet"], p.snapshot(sheet))
        self.assertIn(view["migration"]["receipt_id"], sheet["progression_refs"])
        self.assertEqual(view["proposed_training"]["completed"], [])
        scene = startup(p.ROOT, scene=True, participants=[key])
        self.assertEqual(scene["progression"], {key: {"pending_skills_and_techniques": "review-"+key, "recent": ["s4-migration-"+key]}})

    def test_same_event_separate_workers(self):
        first, second = work(0), work(0, "apprentice")
        for event, _ in (first, second):
            event.update(faction="academy", instructor="teacher")
            for activity in event["activity"]:
                activity["actor_ids"] = ["worker", "apprentice", "teacher"]
        self.assertRaises(ValueError, batch, first)
        profile = dict(PROFILE, factions=["academy"])
        second[0]["participation"] = "support"
        rows = batch(first, second, profiles={"worker": profile, "apprentice": profile},
                     sheets={"worker": SHEET, "apprentice": SHEET})
        self.assertEqual([r["xp"] for r in rows], [10, 5])
        self.assertEqual(len(p.progression_view(p.ROOT, "worker", gm=True, recent=rows)["recent"]), 1)
        first[0]["instructor"] = "absent"
        self.assertRaises(ValueError, batch, first, profile=profile)

    def test_contract_requires_separate_evidence(self):
        one, two = work(0), work(1)
        one[0]["category"] = "combat"
        two[0]["category"] = "contract-C"
        two[0]["contribution"] = one[0]["contribution"]
        self.assertRaises(ValueError, batch, one, two)
        two[0]["contribution"] = "delivery"
        self.assertEqual(batch(one, two)[1]["proposed"]["xp"], 170)
        two[1]["receipt_id"] = one[1]["receipt_id"]
        self.assertRaises(ValueError, batch, one, two)

    def test_mastery_and_certification_on_sheet(self):
        event, request = work(0)
        proof = dict(promote=True, learned="lesson", demonstration="practice", passed=True,
                     authority="guild", certification="dry wall", tested_scope=["dry wall"])
        event.update(skill="Masonry", skill_xp=10, proof=proof)
        sheet = dict(SHEET, skills=["Masonry 0/5"], skill_progress={"Masonry": TRACK})
        args = dict(sheets={"worker": sheet}, profile=dict(PROFILE, authorities=["guild"]))
        row, = batch((event, request), **args)
        self.assertEqual(row["proposed"]["skills"], ["Masonry 1/5"])
        self.assertEqual(row["certification"], "dry wall")
        self.assertEqual(sheet["skills"], ["Masonry 0/5"])
        proof["certification"] = "bridge"
        self.assertRaises(ValueError, batch, (event, request), **args)

    def test_rules_and_checkpoint(self):
        self.assertEqual([p.RULES["base"]["contract-"+k] for k in ("E","D","C","B","A","S","S+")],
                         [25, 60, 120, 250, 500, 1000, 2000])
        checkpoint = p.read_json(p.ROOT / "tests/fixtures/session4-close.json")["checkpoint"]
        self.assertEqual((checkpoint["date"], checkpoint["time"]), ("Year 862 Day 277", "16:30"))
        self.assertEqual((checkpoint["theron"]["level"], checkpoint["theron"]["rank"]), (16, "S+"))
        self.assertEqual(p.read_json(p.ROOT / p.STORE / "session4.json")["paused"],
                         dict(year=862, day=272, time="17:25"))

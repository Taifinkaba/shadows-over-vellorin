"""Identity, equipment evidence and tournament safety regressions."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.campaign_context import build_context
from scripts.equipment import (
    configuration_key, derive_defense, eligible_function, equipment_context, load_equipment,
    public_declarations, tournament_status, validate_equipment,
)
from scripts.living_world_context import domain_context, essential_context
from scripts.session_bridge import startup
from scripts.validate import ValidationError, read_json

ROOT = Path(__file__).resolve().parents[1]


class EquipmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_equipment(ROOT)
        cls.items = {r["id"]: r for r in cls.data["equipment"]}
        cls.checkpoint = read_json(ROOT / "state/checkpoint.json")
        cls.index = {r["id"]: r for r in read_json(ROOT / "index.json")["entries"]}

    def test_equipment_authority_and_components(self):
        validate_equipment(ROOT, self.index)
        self.assertEqual(len(self.data["equipment"]), len(self.items))
        axe = self.items["last-encore-axe"]
        self.assertEqual(axe["parent"], "last-encore")
        self.assertNotIn("legal_owner", axe)
        self.assertNotIn("damage", axe)
        self.assertEqual(self.items["venom-bag-access"]["kind"], "access")
        self.assertNotIn("legal_owner", self.items["venom-bag-access"])
        for fault in ("duplicate", "component-owner", "slot"):
            registry = deepcopy(self.data)
            items = {i["id"]: i for i in registry["equipment"]}
            if fault == "duplicate":
                registry["equipment"].append(deepcopy(items["last-encore"]))
            elif fault == "component-owner":
                items["last-encore-axe"]["legal_owner"] = "duskiel"
            else:
                for key in ("last-encore", "duskiel-ordinary-sword"):
                    items[key].update(wearing_status="worn", wearing_as_of="Year 862 Day 318 17:00")
            with self.subTest(fault=fault), patch("scripts.equipment.load_equipment", return_value=registry):
                with self.assertRaises(ValidationError):
                    validate_equipment(ROOT, self.index)

    def test_defense_uses_only_verified_wear_or_an_independent_kit_reading(self):
        self.assertEqual(derive_defense(72, self.items, "duskiel", ["whisperweave-chainmail"], complete=True), 90)
        self.assertEqual(derive_defense(72, self.items, "duskiel", [], complete=True), 72)
        self.assertIsNone(derive_defense(72, self.items, "venom", ["venom-black-leather"], complete=True))
        kit = next(k for k in self.data["historical_defense"] if k["persona"] == "venom")
        self.assertEqual(derive_defense(72, self.items, "venom", [], complete=False, reviewed_kit=kit), 78)
        self.assertEqual(derive_defense(72, self.items, "theron", ["frostguard-bracers"], complete=True), 77)
        faults = (
            (self.items, "duskiel", ["frostguard-bracers"]),
            (self.items, "theron", ["blackscale-sovereign-regalia", "frostguard-bracers"]),
            (self.items | {"frostguard-bracers": self.items["frostguard-bracers"] | {"wearing_status": "stored"}},
             "theron", ["frostguard-bracers"]),
        )
        for records, actor, worn in faults:
            with self.subTest(actor=actor, worn=worn), self.assertRaises(ValidationError):
                derive_defense(72, records, actor, worn, complete=True)

    def test_local_views_enforce_persona_boundaries_and_preserve_unknowns(self):
        self.assertEqual(essential_context(ROOT), {"scope": "public"})
        view = essential_context(ROOT, scope="player")
        self.assertEqual(view["equipment_context"]["worn"], [])
        self.assertEqual(view["equipment_context"]["defense"]["reported_equipped"], 90)
        self.assertIsNone(view["equipment_context"]["defense"]["derived_equipped"])
        self.assertEqual(startup(ROOT)["equipment_context"]["identity"], "duskiel")
        expanded = domain_context(ROOT, "inventory", scope="gm")["value"]["equipment-context"]
        self.assertEqual(expanded["identity"], "duskiel")
        self.assertIn("last-encore", {row["id"] for row in expanded["equipment"]})
        expanded = equipment_context(ROOT, "venom", observer="gm", expanded=True)
        names = {r["id"] for r in expanded["equipment"]}
        self.assertIn("blacksteel-throwing-knives", names)
        self.assertTrue(names.isdisjoint({"last-encore", "sovereign-eclipse", "phantomtip-gloves"}))
        gear = {r["id"]: r for r in expanded["equipment"]}
        self.assertIsNone(gear["blacksteel-throwing-knives"]["quantity"])
        self.assertEqual(gear["blacksteel-throwing-knives"]["historical_quantity"], 8)
        self.assertIsNone(gear["venom-crossbow-bolts"]["quantity"])
        self.assertEqual(gear["venom-crossbow-bolts"]["historical_quantity"], 20)
        self.assertIsNone(self.items["phantomtip-gloves"]["assigned_identity"])
        theron = build_context(ROOT, "theron-ashvale", ["equipment"], observer="gm")["equipment"]
        self.assertEqual(theron["identity"], "theron")
        for ident in ("sovereign-eclipse", "sovereign-nexus", "black-runeblade", "white-runeblade"):
            self.assertIsNone(self.items[ident]["pool"]["current"])
        self.assertIsNone(theron["defense"]["natural"])
        self.assertNotIn("pool", self.items["eclipse-sovereigns-project"])
        self.assertEqual(equipment_context(ROOT, "theron", observer="npc", expanded=True), {})
        self.assertNotIn("equipment", build_context(ROOT, "theron-ashvale", ["equipment"]))
        for topic in ("combat-scene", "magic-engineering"):
            with self.subTest(topic=topic):
                self.assertNotIn("equipment", build_context(ROOT, "venom", [topic], observer="npc"))
                self.assertEqual(build_context(ROOT, "venom", [topic], observer="gm")["equipment"]["identity"], "venom")

    def test_certification_and_tournament_gates(self):
        encore = self.items["last-encore"]
        terms = eligible_function(encore, "reinforced-strike", "duskiel", available={"last-encore"})
        self.assertEqual((terms["personal_mp"], terms["duration_seconds"]), (12, 60))
        for name, actor, available in (("structural-restoration", "duskiel", {"last-encore"}),
                                       ("reinforced-strike", "venom", {"last-encore"}),
                                       ("reinforced-strike", "duskiel", set())):
            self.assertIsNone(eligible_function(encore, name, actor, available=available))
        self.assertIsNone(eligible_function(self.items["whisperfang-ii"], "forearm", "venom", available={"whisperfang-ii"}))
        veil = self.items["resonant-veil-i"]
        self.assertEqual(eligible_function(veil, "alter-voice", "venom", available={"obsidian-visage"})["duration_seconds"],
                         3600)
        self.assertIsNone(eligible_function(veil, "alter-voice", "venom", available={"resonant-veil-i"}))
        self.assertEqual(public_declarations(ROOT, "duskiel", "session-vii-tournament-application"), [])
        declaration = next(r for r in self.data["declarations"] if r["equipment_id"] == "last-encore")
        self.assertEqual(tournament_status(declaration, encore), "declared")
        approved = declaration | dict(
            evidence_status="adopted", visibility="public", category="fixture-category", inspection="completed",
            authorization="approved", authority="fixture-inspector", inspected_configuration=configuration_key(encore),
        )
        with patch("scripts.equipment.load_equipment", return_value=self.data | {"declarations": [approved]}):
            validate_equipment(ROOT, self.index)
            self.assertEqual(public_declarations(ROOT, "duskiel", declaration["tournament"])[0]["authorization"], "approved")
            self.assertFalse(public_declarations(ROOT, "venom", declaration["tournament"]))
        installed = encore | {"modifications": [
            {"id": "new-fitting", "revision": 1, "status": "installed", "certification": "unverified"}
        ]}
        self.assertEqual(tournament_status(approved, installed), "requires-reinspection")
        visor = self.items["obsidian-visage"]
        veil_entry = approved | dict(
            equipment_id=veil["id"], competitor="venom", target="function", component="alter-voice",
            inspected_configuration=configuration_key(veil, visor),
        )
        with patch("scripts.equipment.load_equipment", return_value=self.data | {"declarations": [veil_entry]}):
            validate_equipment(ROOT, self.index)
        self.assertEqual(tournament_status(veil_entry, veil, visor | {"revision": 1}), "requires-reinspection")
        for invalid in (approved | {"target": "function", "component": "lullaby"},
                        approved | {"equipment_id": "sovereign-bracer-mk-i",
                                    "inspected_configuration": configuration_key(self.items["sovereign-bracer-mk-i"])},
                        approved | {"equipment_id": "sovereign-eclipse", "competitor": "theron"}):
            with patch("scripts.equipment.load_equipment", return_value=self.data | {"declarations": [invalid]}):
                with self.assertRaises(ValidationError):
                    validate_equipment(ROOT, self.index)

    def test_original_intake_and_adopted_close(self):
        revisions = read_json(ROOT / "tests/fixtures/session6-revisions.json")["revisions"]
        for path in ("state/checkpoint.json", "archive/checkpoints/year862-day302.json"):
            self.assertEqual(sha256((ROOT / ("archive/checkpoints/year862-day318.json" if path == "state/checkpoint.json" else path)).read_bytes()).hexdigest(), revisions[path]["after_sha256"])
        archive = "archive/checkpoints/year862-day277.json"
        prior = read_json(ROOT / "tests/fixtures/session5-revisions.json")["revisions"][archive]
        self.assertEqual(sha256((ROOT / archive).read_bytes()).hexdigest(), prior["after_sha256"])
        revisions = read_json(ROOT / "tests/fixtures/session6-recovery-revisions.json")["revisions"]
        ledger = read_json(ROOT / "state/finance-ledger.json")
        ledger.pop("session7_settlements")
        ledger.pop("session8_preparation")
        prior_bytes = (json.dumps(ledger, ensure_ascii=False, indent=2) + "\n").encode()
        self.assertEqual(sha256(prior_bytes).hexdigest(),
                         revisions["state/finance-ledger.json"]["after_sha256"])
        staged = self.data["staged_sessions"][0]
        self.assertEqual(staged["status"], "staged")
        self.assertEqual(staged["bracer"]["reported_deposit_cp"], 500)
        self.assertEqual(self.items["sovereign-bracer-mk-i"]["construction"], "mechanically-completed")
        self.assertNotEqual(staged["date"], self.checkpoint["date"])

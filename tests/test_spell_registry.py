"""Validate source-linked references and proposal isolation."""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import unittest

from scripts.campaign_context import build_context
from scripts.spell_registry import (VerifiedUse, candidate_cost, load_catalog, quoted_costs,
                                    spell_context, validate_spells, verify_proposal)
from scripts.validate import ValidationError, read_json

ROOT = Path(__file__).resolve().parents[1]


class SpellRegistryTests(unittest.TestCase):
    def setUp(self):
        self.catalog = load_catalog(ROOT)
        self.rows = {row["spell_id"]: row for row in self.catalog["definitions"]}

    def test_coverage_sourcebook_names_and_approval(self):
        validate_spells(ROOT)
        proposed = read_json(ROOT / "state/magic/proposal-catalog.json")
        self.assertEqual(len(proposed["books"]), 57)
        self.assertEqual(len(proposed["candidates"]), 247)
        self.assertEqual(Counter(r["disposition"] for r in proposed["candidates"]),
                         {"deferred": 233, "revision-recommended": 13, "rejected": 1})
        second = next(r for r in proposed["candidates"] if r["candidate_id"] == "second-pulse")
        self.assertEqual((second["adoption_status"], second["certification_status"]), ("rejected", "uncertified"))

    def test_rejects_altered_names_and_invented_costs(self):
        proposed = read_json(ROOT / "state/magic/proposal-catalog.json")
        candidate = proposed["candidates"][0]
        candidate["original"]["base_mp"] = 10
        disciplines = {row["discipline_id"] for row in read_json(ROOT / "state/magic/discipline-registry.json")["disciplines"]}
        with self.assertRaisesRegex(ValidationError, "unsupported proposal"):
            verify_proposal(ROOT, proposed, self.rows, disciplines)
        candidate["original"]["base_mp"] = None
        candidate["name"] = "Different Spell"
        with self.assertRaisesRegex(ValidationError, "names differ"):
            verify_proposal(ROOT, proposed, self.rows, disciplines)

    def test_preserved_tariffs_and_aeromancy(self):
        air = [r for r in self.rows.values() if r["source_locator"] == "air-magic-spells"]
        self.assertEqual(Counter(r["tier"] for r in air), {"basic": 9, "intermediate": 11, "advanced": 11})
        for ident, expected in (("spatial-step", {"mp": 9}), ("mental-probe", {"mp": 13}),
                                ("gust", {"effective_mp": 6}),
                                ("wind-flight", {"effective_mp": 25, "activation_mp": 25, "sustained_mp_per_minute": 4}), ("caelrix-staff-frost-lance", {"mp": 5}),
                                ("frost-lance", {"mp": 6})):
            self.assertEqual(quoted_costs(ROOT, self.rows[ident]), expected)
        self.assertEqual([candidate_cost(n, eligible=True) for n in (10, 20, 30, 50, 7)], [6, 12, 18, 30, None])
        self.assertEqual(candidate_cost(7, eligible=False), 7)

    def test_capability_reviews_stay_separate(self):
        self.assertEqual(len(self.catalog["technique_links"]), 206)
        self.assertEqual(len({row["technique_id"] for row in self.catalog["technique_links"]}), 170)
        for ident in ("deep-mend", "greater-healing", "vital-continuity"):
            self.assertNotEqual(self.rows[ident]["adoption_status"], "established")
        self.assertEqual(self.catalog["components"]["sovereign-threefold-ambush"], ["spatial-step", "umbral-bolt"])

    def test_available_checks_exact_persona_actor_and_scene(self):
        use = VerifiedUse("owner", "duskiel", "spatial-step", "spatial-step", True, True, True, True, True)
        for patch in ({"actor_id": "other"}, {"learned": False}, {"certified": False}, {"resources_ready": False},
                      {"equipment_ready": False}, {"conditions_ready": False}, {"persona": "venom"}):
            view = spell_context(ROOT, "duskiel", observer="player", available=True, actor="owner",
                                 verified_uses=(replace(use, **patch),))
            self.assertEqual(view["spell_references"], [])
        self.assertEqual(spell_context(ROOT, "duskiel", observer="player", available=True, actor="owner",
                                      verified_uses=(use,))["spell_references"][0]["spell_id"], "spatial-step")
        for action in ("spatial-step", "enchanted-weapons"):
            self.assertEqual(spell_context(ROOT, "venom", observer="player", available=True, actor="owner",
                verified_uses=(replace(use, persona="venom", policy_action=action),))["spell_references"], [])
        gear = replace(use, persona="venom", spell_id="whisperfang-i", policy_action="whisperfang-i")
        self.assertTrue(spell_context(ROOT, "venom", observer="player", available=True, actor="owner",
                                     verified_uses=(gear,))["spell_references"])
        observed = replace(gear, observed_by=frozenset({"witness"}))
        for bystander in ("bystander", None):
            self.assertFalse(spell_context(ROOT, "venom", observer=bystander, available=True, actor="owner",
                                          verified_uses=(observed,))["spell_references"])
        self.assertTrue(spell_context(ROOT, "venom", observer="witness", available=True, actor="owner",
                                     verified_uses=(observed,))["spell_references"])

    def test_review_privacy_and_checkpoint(self):
        for observer, review in (("gm", False), ("player", True), ("bystander", True)):
            result = spell_context(ROOT, "venom", observer=observer, review=review, book="Field Triage of the Salt Roads")
            self.assertEqual(result, {"spell_references": []})
        scene = build_context(ROOT, "venom", ("spell-registry",), observer="gm",
                              spell_query={"review": True, "book": "Field Triage of the Salt Roads"})
        self.assertEqual(len(scene["candidate_references"]), 5)
        self.assertEqual(scene["scene"], {"date":"Year 862 Day 241","time":"22:30",
                        "location":"Roadhouse Mk II, Stonebridge Stables, Thornbridge","status":"ENDED"})

"""Validate the reference layer without learning, casting or applying campaign events."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import unittest
from snapshot_helpers import current_scene

from scripts.campaign_context import build_context
from scripts.combat_resolution import effective_mana_cost
from scripts.magic_context import build_magic_context
from scripts.magic_registry import registry, technique_audit, validate_discipline_graph, validate_magic
from scripts.validate import ValidationError, read_json

ROOT = Path(__file__).resolve().parents[1]


class MagicTaxonomyTests(unittest.TestCase):
    def test_covers_candidates_and_classifies_mixed_authority(self):
        validate_magic(ROOT)
        rows = {r["discipline_id"]: r for r in registry(ROOT)}
        self.assertEqual(Counter(r["current_status"] for r in rows.values()),
                         {"established": 52, "unresolved": 3, "prospective": 1, "experimental": 1})
        hybrid = rows["celestial-runecrafting"]
        self.assertEqual(hybrid["classification"], "hybrid")
        self.assertEqual(set(hybrid["parent_discipline_refs"]), {"celestial-magic", "runecrafting"})
        self.assertFalse(hybrid["prerequisite_discipline_refs"])
        self.assertEqual(rows["magical-flight"]["classification"], "application")
        self.assertEqual(rows["gravitational-engineering"]["classification"], "engineering")
        self.assertEqual(rows["distributed-consciousness"]["classification"], "research-field")
        self.assertEqual(rows["geomancy"]["current_status"], "prospective")
        edges = read_json(ROOT / "state/magic/authority-references.json")["relationship_references"]
        self.assertEqual(sum(edge["kind"] == "hybrid" for edge in edges), 2)

    def test_cycles_duplicate_ids_and_missing_references(self):
        rows = registry(ROOT)
        with self.assertRaisesRegex(ValidationError, "duplicate"):
            validate_discipline_graph([*rows, rows[0]])
        cycle = deepcopy(rows)
        by_id = {row["discipline_id"]: row for row in cycle}
        by_id["runecrafting"]["prerequisite_discipline_refs"] = ["celestial-runecrafting"]
        with self.assertRaisesRegex(ValidationError, "circular"):
            validate_discipline_graph(cycle)
        by_id["runecrafting"]["prerequisite_discipline_refs"] = ["unknown"]
        with self.assertRaisesRegex(ValidationError, "invalid magical relationship"):
            validate_discipline_graph(cycle)

    def test_tiers_forms_and_vlcs_decisions_remain_independent(self):
        data = read_json(ROOT / "state/magic/authority-references.json")
        self.assertEqual(data["tiers"], ["Basic", "Intermediate", "Advanced", "Signature", "Ultimate", "Supreme"])
        self.assertEqual(data["forms"][-1]["candidate_tiers"], ["Ultimate", "Supreme"])
        self.assertTrue({"spell-tier", "spell-mastery", "functional-certification"} <= set(data["progression_tracks"]))
        totals = {r["definition_status"]: (r["count"], r["functional_certification"])
                  for r in technique_audit(ROOT, data["technique_sources"])}
        self.assertEqual(totals, {"approved-design": (117, "uncertified"),
                                  "existing-authority": (23, "see-existing-owner"),
                                  "deferred-definition": (66, "uncertified")})
        skills = (ROOT / "entities/mechanics/theron-skills.md").read_text()
        self.assertIn("Independent Dual-Mind 3/3", skills)
        self.assertIn("Mental Magic 5/5", skills)

    def test_mana_costs_and_resource_sources(self):
        self.assertEqual(effective_mana_cost(10, quoted="base", ordinary_personal=True), 6)
        self.assertEqual(effective_mana_cost(6, ordinary_personal=True), 6)
        state = read_json(ROOT / "state/checkpoint.json")
        for resource in ("hp", "mp"):
            reading = state["theron"][resource]
            if reading is None:
                self.assertEqual((resource, state["provenance"]["session"]), ("mp", 5))
                continue
            self.assertLessEqual(reading, state["theron"][resource + "_max"])
            self.assertGreaterEqual(reading, 0)
        authority = read_json(ROOT / "state/magic/authority-references.json")
        self.assertEqual(authority["historical_pool_refs"][0]["as_of"], "Year 860 Day 365")
        self.assertNotIn("current_balance", authority["historical_pool_refs"][0])

    def test_public_filter_and_persona_policy(self):
        public = build_context(ROOT, "venom", ("magic-taxonomy",), magic_query={"discipline": "Runecraft"})
        self.assertEqual(public["discipline_references"][0]["discipline_id"], "runecrafting")
        self.assertNotIn("source_refs", public["discipline_references"][0])
        self.assertEqual(build_magic_context(ROOT, "duskiel", discipline="celestial-runecrafting"),
                         {"discipline_references": []})
        reviewed = build_magic_context(ROOT, "venom", observer="gm", character="theron-ashvale",
                                      certification="certified", persona_action="direct-personal-spellcasting")
        self.assertFalse(reviewed["persona_policy_decision"])
        self.assertTrue(reviewed["review_references"])
        self.assertNotIn("review_references", build_magic_context(ROOT, "venom", observer="merchant",
                        character="theron-ashvale", certification="certified"))
        self.assertEqual(public["scene"], current_scene(ROOT))

    def test_dragon_research_and_spell_intake_remain_distinct(self):
        dragons = build_magic_context(ROOT, "duskiel", observer="gm", species="true-dragon")
        self.assertEqual([r["discipline_id"] for r in dragons["discipline_references"]], ["true-dragon-magic"])
        self.assertEqual(build_magic_context(ROOT, "duskiel", observer="gm", institution="dragon-slayer-academy")
                         ["discipline_references"][0]["discipline_id"], "dragon-slayer-magic")
        vital = build_magic_context(ROOT, "venom", observer="gm", discipline="vital-magic")["discipline_references"][0]
        self.assertEqual((vital["current_status"], vital["spell_refs"]), ("experimental", []))
        intake = read_json(ROOT / "state/magic/proposal-intake.json")
        self.assertEqual(intake["claimed_candidate_count"], 247)
        self.assertEqual(intake["source_status"], "names-and-titles-only")
        self.assertEqual(len(intake["recovered_individual_candidates"]), 247)

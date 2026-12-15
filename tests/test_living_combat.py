import unittest
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from random import Random

from scripts.campaign_context import build_context, read_capabilities
from scripts.combat_conditions import Deterioration, Injury, evaluate_deterioration, stage_condition, stage_injury_treatment, synthetic_threshold
from scripts.combat_context import Observation, public_combat_view
from scripts.combat_events import reconcile_receipt
from scripts.combat_resolution import (Combatant, DamageStep, Encounter, Pool, apply_receipt, attack_roll, d20,
                                       effective_mana_cost, sourced_check, stage_agency_action, stage_attack, stage_recovery)
from scripts.validate import ValidationError, read_json
from scripts.validate_combat import validate_combat, validate_encounter

ROOT = Path(__file__).resolve().parents[1]
RULE = "entities/rules/combat-consequences.md"


class CombatTests(unittest.TestCase):
    def setUp(self):
        self.encounter = Encounter("fixture", (Combatant("garrun-flintbeard", 54, 54), Combatant("bruno-thornroot", 48, 48)),
                                   (Pool("garrun-flintbeard", "staff", 18), Pool("garrun-flintbeard", "personal", 35),
                                    Pool("bruno-thornroot", "ward", 5)))
        self.a, self.b = (p.actor_id for p in self.encounter.participants)
        self.context = dict(authorized_play=True, prerequisites_met=True, positioning_verified=True,
                            action_available=True, authorized_actors={self.a, self.b}, verified_targets={self.b},
                            verified_rules={RULE}, available_pools={(self.a, "staff")})
        self.common = dict(event_id="test-event", sequence=1, action_ref="first", actor=self.a, target=self.b,
                           rule_ref=RULE, context=self.context)

    def attack(self, **overrides):
        return stage_attack(self.encounter, **(self.common | dict(intent="nonlethal", damage_type="blunt",
                            raw_damage=25, roll=12, modifiers={"skill": 2}, threshold=14, tie_hits=True) | overrides))

    def test_defense_miss_source_critical_and_seed(self):
        self.assertEqual(attack_roll(12, {"gear": 2}, 14, tie_hits=False), (14, "miss"))
        self.assertEqual(attack_roll(20, {}, 5, tie_hits=True), (20, "hit"))
        self.assertEqual(attack_roll(20, {}, 5, tie_hits=True, critical_faces=(20,)), (20, "critical"))
        self.assertEqual(self.attack(roll=10).after.hp, 48)
        with self.assertRaises(ValidationError):
            self.attack(tie_hits=None)
        a, b = Random(87), Random(87)
        self.assertEqual([d20(a) for _ in range(40)], [d20(b) for _ in range(40)])

    def test_sourced_opposed_check(self):
        row = sourced_check(8, {"terrain": 2}, tie_succeeds=False, context=self.context, actor=self.a,
                            target=self.b, rule_ref=RULE, opposing_roll=11, opposing_modifiers={"cover": -1})
        self.assertFalse(row["succeeded"])
        self.assertEqual(row["opponent"]["total"], 10)
        self.assertEqual(row["modifiers"], {"terrain": 2})
        with self.assertRaises(ValidationError):
            sourced_check(8, {}, tie_succeeds=True, context=self.context, actor=self.a, target=self.b, rule_ref=RULE)

    def test_resistance_barrier_and_single_payment(self):
        ward = DamageStep("shield", "barrier", 20, RULE, pool_id="ward")
        steps = (DamageStep("resist", "resistance", 16, RULE), ward)
        receipt = self.attack(steps=steps, activation=(self.a, "staff", 6))
        self.assertEqual(receipt.after.hp, 32)
        self.assertEqual([p.points for p in receipt.pools_after], [12, 35, 0])
        self.assertEqual(receipt.detail[-3], (("resist", "resistance", 4), ("shield", "barrier", 5)))
        with self.assertRaisesRegex(ValidationError, "duplicate"):
            self.attack(steps=(ward, replace(ward, step_id="other")))
        with self.assertRaisesRegex(ValidationError, "rounding"):
            self.attack(steps=steps, raw_damage=24)
        with self.assertRaisesRegex(ValidationError, "inaccessible"):
            self.attack(activation=(self.a, "personal", 6))

    def test_automatic_trigger_before_roll(self):
        receipt = self.attack(preempted=True, reaction_rule=RULE, roll=None)
        self.assertEqual((receipt.outcome, receipt.before, receipt.detail[-2]),
                         ("interposed", receipt.after, 0))
        with self.assertRaises(ValidationError):
            self.attack(preempted=True)

    def test_mana_quoted_and_rounding(self):
        self.assertEqual(effective_mana_cost(10, quoted="base", ordinary_personal=True), 6)
        self.assertEqual(effective_mana_cost(6, ordinary_personal=True), 6)
        self.assertEqual(effective_mana_cost(10, quoted="full-cost", ordinary_personal=True), 10)
        with self.assertRaises(ValidationError):
            effective_mana_cost(9, quoted="base", ordinary_personal=True)

    def test_replay_partial_state_and_zero_hp(self):
        receipt = self.attack(raw_damage=80)
        self.assertEqual((receipt.after.hp, receipt.after.mortality, receipt.detail[-1]), (0, "alive", 32))
        self.assertEqual(self.attack(raw_damage=80, intent="lethal").after, receipt.after)
        latest = apply_receipt(self.encounter, receipt)
        with self.assertRaises(ValidationError):
            apply_receipt(latest, replace(receipt, event_id="different"))
        with self.assertRaisesRegex(ValidationError, "stale"):
            apply_receipt(replace(self.encounter, pools=()), receipt)
        self.assertEqual(self.encounter.participants[1].hp, 48)

    def test_conditions_and_stabilization(self):
        hit = self.attack(raw_damage=50)
        latest = apply_receipt(self.encounter, hit)
        injuries = tuple(Injury(name, self.b, hit.event_id, name, "leg", "serious", (RULE,)) for name in ("bruise", "cut"))
        args = self.common | dict(event_id="conditions", sequence=2, action_ref="wounds", origin_ref=hit.event_id,
                                  injuries=injuries, consciousness="conscious", function="impaired", mortality="dying")
        staged = stage_condition(latest, **args)
        self.assertEqual(len(staged.after.injuries), 2)
        self.assertEqual((staged.after.hp, staged.after.consciousness, staged.after.mortality), (0, "conscious", "dying"))
        with self.assertRaises(ValidationError):
            stage_condition(latest, **(args | {"origin_ref": "unsupported"}))
        latest = apply_receipt(latest, staged)
        treatment = self.common | dict(event_id="medical", sequence=3, action_ref="treatment", hp_restored=0, stabilize=True)
        with self.assertRaises(ValidationError):
            stage_recovery(latest, **treatment, interrupted=True)
        result = stage_recovery(latest, **treatment)
        self.assertEqual((result.after.hp, result.after.mortality, result.after.functional_status),
                         (0, "stabilized", "impaired"))
        wound = stage_injury_treatment(latest, **(self.common | dict(event_id="wound-care", sequence=3,
                                      action_ref="dress-wound", injury_id="cut", stabilize=True)))
        self.assertEqual([i.stabilization_status for i in wound.after.injuries], ["untreated", "stabilized"])
        self.assertEqual(wound.after.hp, wound.before.hp)
        with self.assertRaisesRegex(ValidationError, "confirmed death"):
            stage_condition(latest, **(args | dict(injuries=(), mortality="confirmed-dead")))

    def test_confirmed_death_permanent_and_no_custody_effect(self):
        hit = self.attack(raw_damage=80)
        latest = apply_receipt(self.encounter, hit)
        receipt = stage_condition(latest, **(self.common | dict(event_id="fatal", sequence=2, action_ref="mortality",
            mortality="confirmed-dead", origin_ref=hit.event_id, confirmation_ref="witness",
            context=self.context | {"verified_death_evidence": {"witness"}})))
        latest = apply_receipt(latest, receipt)
        self.assertEqual(latest.pools, self.encounter.pools)
        with self.assertRaisesRegex(ValidationError, "resurrect"):
            stage_recovery(latest, **self.common, hp_restored=5, stabilize=False)

    def test_elapsed_offscreen_and_candidate_isolation(self):
        day = {"year": 862, "day": 117}
        condition = Deterioration("d", "wound", day | {"time": "20:55"}, rule_ref=RULE, progression_interval=6)
        self.assertEqual(evaluate_deterioration(condition, day | {"time": "21:00"}, verified_rules=(RULE,)),
                         ("pending-time", 5))
        self.assertEqual(evaluate_deterioration(condition, day | {"time": "21:05"}, verified_rules=(RULE,)),
                         ("pending-adjudication", 10))
        self.assertEqual(evaluate_deterioration(condition, day | {"time": "21:05"}), ("timing-unresolved", 10))
        self.assertEqual(evaluate_deterioration(replace(condition, treatment_status="stabilized"),
                                               day | {"time": "21:05"})[0], "inactive")
        self.assertIsNone(synthetic_threshold(5451, 10000))
        self.assertFalse(synthetic_threshold(5451, 2725, threshold=Fraction(1, 2)))
        self.assertTrue(synthetic_threshold(5451, 2726, threshold=Fraction(1, 2)))

    def test_persona_and_npc_agency(self):
        policy = read_capabilities(ROOT)[0]["venom_policy"]
        for action in ("direct-personal-spellcasting", "legion-quest-combat", "unsupported"):
            with self.assertRaises(ValidationError):
                self.attack(context=self.context | {"persona_policy": policy, "persona_action": action})
        for intent, choice in (("withdrawal", "retreat"), ("surrender", "surrender")):
            decision = dict(request_id="danger", choice=choice, reason_refs=["observed"], outcome=None,
                            protected_boundary=False, capability_ref=None)
            authority = dict(player_controlled={"theron-ashvale"}, authorized_play=True, available=True, known={"observed"})
            receipt = stage_agency_action(self.encounter, **self.common, intent=intent, decision=decision,
                                          agency_context=authority)
            self.assertEqual((receipt.actor_id, receipt.before, receipt.outcome), (self.a, receipt.after, intent))

    def test_view_grant_and_checkpoint_privacy(self):
        resolved = apply_receipt(self.encounter, self.attack())
        grant = Observation("observer", "duskiel", {self.a: "Captain", self.b: "Ox"}, {self.b: "standing"},
                            outcomes=frozenset({"test-event"}), visible_rolls=frozenset({"test-event"}))
        view = public_combat_view(resolved, grant, observer="observer", persona="duskiel")
        self.assertEqual(view["active_encounter"]["outcomes"][0]["roll"], 12)
        self.assertEqual(build_context(ROOT, "duskiel", ("combat-scene",), combat_encounter=resolved,
            combat_observation=grant, observer="observer")["active_encounter"], view["active_encounter"])
        self.assertNotIn("hp", str(view))
        self.assertIsNone(public_combat_view(resolved, grant, observer="observer", persona="venom")["active_encounter"])
        for persona in ("duskiel", "venom"):
            self.assertEqual(build_context(ROOT, persona, topics=("combat-scene",))["scene"],
                {"date": "Year 862 Day 241", "time": "22:30", "location": "Roadhouse Mk II, Stonebridge Stables, Thornbridge", "status": "ENDED"})

    def test_restricted_shared_event_and_history_isolation(self):
        registry = read_json(ROOT / "state/events/registry.json")
        receipt = self.attack()
        with self.assertRaises(ValidationError):
            reconcile_receipt(ROOT, self.encounter, receipt, registry)
        event = registry["events"][0] | {
            "event_id": receipt.event_id, "event_type": "combat", "originating_system": "combat",
            "session_id": "test-session", "chronological_sequence": 1, "actor_ids": [self.a],
            "affected_entity_ids": [self.b], "reconciliation_status": "staged", "source_refs": [RULE],
            "visibility": "gm-restricted", "resource_changes": [{"domain": "combat",
                "claim_id": "fixture-hp", "owner_path": "entities/creatures/bruno-thornroot.md",
                "before_sha256": "0" * 64, "after_sha256": "1" * 64}]}
        fixture = {"schema_version": 1, "events": [event]}
        updated, link = reconcile_receipt(ROOT, self.encounter, receipt, fixture, private=True)
        self.assertEqual((updated.participants[1].hp, link["shared_event_ref"]), (23, receipt.event_id))
        with self.assertRaises(ValidationError):
            reconcile_receipt(ROOT, updated, receipt, fixture, private=True)
        validate_combat(ROOT)
        history = read_json(ROOT / "state/combat/historical-deaths.json")
        self.assertEqual(sum(row["evidence_status"] == "confirmed-dead" for row in history["records"]), 7)
        self.assertEqual([row["death_event_id"] for row in history["records"] if row["evidence_status"] == "death-unconfirmed"],
                         ["nerissa-hale-assistant-report"])

    def test_encounter_participant_validation(self):
        schema = read_json(ROOT / "state/combat/schema.json")["$defs"]["participant"]
        p = {key: [] if spec.get("type") == "array" else None for key, spec in schema["properties"].items()}
        p.update(actor_id=self.b, encounter_id="test", participant_type="mount", current_hp=23, maximum_hp=48,
                 source_refs=["entities/creatures/bruno-thornroot.md"])
        draft = dict(schema_version=1, encounter_id="test", mode="escort", location_id=None, participants=[p],
                     environment=None, objectives=[], restrictions=[], action_order=[self.b], source_refs=[RULE])
        validate_encounter(ROOT, draft)
        with self.assertRaises(ValidationError):
            validate_encounter(ROOT, draft | {"participants": [p | {"actor_id": "unknown"}]})

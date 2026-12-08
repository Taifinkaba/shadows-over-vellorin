"""Synthetic scenarios for VLRS mechanics and the public historical migration."""
from copy import deepcopy
import hashlib
from pathlib import Path
import unittest

from scripts.migrate_relationships import baseline, direction, migrate
from scripts.relationship_context import build_relationship_context, render_relationship_panels
from scripts.relationship_events import apply_relationship_event, replay_relationship_events, validate_detail
from scripts.relationships import (
    add_campaign_minutes, assess_group, calculate_compatibility, calculate_relationship_delta,
    campaign_minutes, derive_relationship_labels, describe_attribute, evaluate_attraction,
    evaluate_sentiment_expiration, relationship_review,
)
from scripts.validate_relationships import audit_public, load_store, validate_direction

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "docs/relationship-system-guide.md"
STAMP = {"year": 862, "day": 360, "time": "21:15"}


def scenario():
    record = baseline("synthetic", ["npc-a", "npc-b"])
    record["directions"] = [direction("npc-a", "npc-b"), direction("npc-b", "npc-a")]
    return record


def event(ident="synthetic-1", kind="baseline-assessment"):
    return {"event_id": ident, "relationship_id": "synthetic", "event_type": kind,
            "classification": "synthetic", "direction_ref": "perception-npc-a--npc-b",
            "source_refs": [SOURCE], "visibility": "player_known", "occurred_at": STAMP,
            "assessment_reason": "Synthetic example only",
            "attribute_changes": [{"attribute": "trust", "before": None, "after": 99, "applied_delta": None}]}


class RelationshipMathTests(unittest.TestCase):
    def test_bounds_labels_null_and_neutral(self):
        self.assertEqual(describe_attribute("friendship", -100), "Hatred")
        self.assertEqual(describe_attribute("friendship", -80), "Hatred")
        self.assertEqual(describe_attribute("trust", -79), "Deep distrust")
        self.assertEqual(describe_attribute("trust", 100), "Exceptional trust")
        self.assertEqual(describe_attribute("fear", 0), "No fear")
        self.assertEqual(describe_attribute("romance", None), "Unknown")
        for attribute, invalid in [("fear", -1), ("trust", True), ("attraction", 101), ("friendship", -101)]:
            with self.subTest(attribute=attribute, invalid=invalid), self.assertRaises(ValueError):
                describe_attribute(attribute, invalid)

    def test_rounding_repetition_clamp_and_unknown_baseline(self):
        delta = calculate_relationship_delta("trust", 99, 4, "good")
        self.assertEqual((delta["after"], delta["applied_delta"]), (100, 1))
        self.assertEqual(calculate_relationship_delta("respect", 0, 2, None, 2)["after"], 1)
        self.assertEqual(calculate_relationship_delta("trust", 0, -2, "awful")["after"], -3)
        self.assertEqual(calculate_relationship_delta("trust", 0, 10, "amazing", 3)["after"], 0)
        self.assertEqual(calculate_relationship_delta("trust", -99, -10, "awful", 3, True)["after"], -100)
        self.assertTrue(calculate_relationship_delta("fear", 0, 4)["unknown_compatibility_fallback"])
        with self.assertRaisesRegex(ValueError, "baseline"):
            calculate_relationship_delta("trust", None, 5)

    def test_compatibility_and_attraction_are_directional_and_eligible(self):
        a = {"compatibility_preferences": {"social": {"welcomes": ["plain speaking"]}}}
        b = {"compatibility_traits": {"social": ["plain speaking"]}}
        self.assertEqual(calculate_compatibility(a, b, "social")["tier"], "good")
        self.assertIsNone(calculate_compatibility(b, a, "social")["tier"])
        self.assertFalse(calculate_compatibility(a, b, "romantic")["available"])
        self.assertFalse(evaluate_attraction(a, b, ["plain speaking"])["available"])
        adults = {"romantic_eligibility": "verified-adult-sapient", "eligibility_source_refs": [SOURCE]}
        assessment = evaluate_attraction(adults | {"romantic_preferences": {"preferred_traits": ["humor"]}},
                                         adults, ["humor"])
        self.assertEqual(assessment["matches"], ["humor"])
        self.assertIsNone(assessment["assessment"])

    def test_calendar_same_day_rollover_unknown_and_review_only(self):
        later = add_campaign_minutes(STAMP, 10 * 1440)
        self.assertEqual(later, {"year": 863, "day": 5, "time": "21:15"})
        self.assertIsNone(campaign_minutes(STAMP | {"time": None}))
        for invalid in (STAMP | {"day": 366}, STAMP | {"time": "24:00"}, STAMP | {"day": False}):
            with self.assertRaises(ValueError):
                campaign_minutes(invalid)
        memory = {"id": "s", "status": "active", "persistence": "temporary", "expires_at": add_campaign_minutes(STAMP, 60)}
        self.assertEqual(evaluate_sentiment_expiration(memory, STAMP), "active")
        self.assertEqual(evaluate_sentiment_expiration(memory, later), "expired")
        self.assertEqual(evaluate_sentiment_expiration(memory | {"persistence": "persistent"}, later), "active")
        promise = {"id": "p", "status": "pending", "deadline": memory["expires_at"]}
        result = relationship_review(direction("npc-a", "npc-b"), [promise], [memory], later)
        self.assertEqual(result["due_commitment_reviews"], ["p"])
        self.assertEqual(promise["status"], "pending")


class RelationshipEventTests(unittest.TestCase):
    def test_baseline_atomicity_asymmetry_and_player_control(self):
        original = scenario()
        invalid = event()
        invalid["attribute_changes"].append({"attribute": "fear", "before": 3, "after": 4})
        with self.assertRaisesRegex(ValueError, "before"):
            apply_relationship_event(original, invalid, public=False)
        self.assertIsNone(original["directions"][0]["attributes"]["trust"])
        applied = apply_relationship_event(original, event(), public=False)
        self.assertEqual(applied["directions"][0]["attributes"]["trust"], 99)
        self.assertIsNone(applied["directions"][0]["attributes"]["romance"])
        self.assertIsNone(applied["directions"][1]["attributes"]["trust"])
        self.assertNotIn("Sworn ally", derive_relationship_labels(applied["directions"][0]))
        original["directions"][0]["player_controlled"] = True
        with self.assertRaisesRegex(ValueError, "explicit authorization"):
            apply_relationship_event(original, event(), public=False)
        with self.assertRaisesRegex(ValueError, "synthetic"):
            apply_relationship_event(scenario(), event())

    def test_replay_duplicate_correction_and_evidence(self):
        initial = event()
        correction = event("corrected", "correction")
        correction["supersedes_event_id"] = initial["event_id"]
        result = calculate_relationship_delta("trust", 99, -9)
        correction["attribute_changes"] = [{"attribute": "trust", "before": 99, "base_delta": -9, **result}]
        records = {"synthetic": scenario()}
        replayed = replay_relationship_events(records, [initial, correction], public=False)["synthetic"]
        self.assertEqual(replayed["directions"][0]["attributes"]["trust"], 90)
        self.assertEqual(replayed["event_refs"], ["synthetic-1", "corrected"])
        self.assertEqual(replayed, replay_relationship_events(records, [initial, correction], public=False)["synthetic"])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            replay_relationship_events(records, [initial, initial], public=False)
        reveal = event("reveal", "identity-revelation") | {"attribute_changes": []}
        with self.assertRaisesRegex(ValueError, "discovery"):
            apply_relationship_event(scenario(), reveal, public=False)
        with self.assertRaisesRegex(ValueError, "source evidence"):
            apply_relationship_event(scenario(), initial | {"source_refs": []}, public=False)

    def test_live_ledger_rejects_out_of_order_events(self):
        one = event() | {"classification": "live"}
        two = event("earlier", "conversation") | {"classification": "live", "attribute_changes": [],
                                                  "occurred_at": STAMP | {"time": "20:15"}}
        with self.assertRaisesRegex(ValueError, "out of order"):
            replay_relationship_events({"synthetic": scenario()}, [one, two])

    def test_multiple_sentiments_resolution_and_duplicate_prevention(self):
        memory = {"id": "memory-a", "type": "grateful", "owner_id": "npc-a", "target_ref": "npc-b",
                  "cause_event_id": "synthetic-1", "source_refs": [SOURCE], "status": "active",
                  "persistence": "event-bound", "created_at": STAMP, "expires_at": None, "intensity": 3}
        addition = event(kind="shared-activity") | {"attribute_changes": [], "sentiments_added": [
            memory, memory | {"id": "memory-b", "type": "worried"}]}
        active = apply_relationship_event(scenario(), addition, public=False)
        resolved = apply_relationship_event(active, event("review", "reconciliation") | {
            "attribute_changes": [], "sentiments_resolved": ["memory-a"]}, public=False)
        self.assertEqual([s["status"] for s in resolved["directions"][0]["sentiments"]], ["resolved", "active"])
        addition["sentiments_added"].append(memory | {"id": "memory-c"})
        with self.assertRaisesRegex(ValueError, "duplicate sentiment"):
            apply_relationship_event(scenario(), addition, public=False)

    def test_agreements_favors_gifts_and_formal_status(self):
        detail = {"id": "p", "participants": ["npc-a", "npc-b"], "source_refs": [SOURCE],
                  "terms": "Discussed intentions", "status": "intentions-discussed"}
        validate_detail(detail, "agreements", detail["participants"])
        for collection, changes, message in [
            ("agreements", {"status": "accepted"}, "acceptance"),
            ("formal_statuses", {"requires_mutual_acceptance": True}, "mutual"),
            ("promises", {"status": "broken"}, "evidence"),
            ("gifts", {"item_ref": "gift-a"}, "transfer"),
        ]:
            with self.subTest(collection=collection), self.assertRaisesRegex(ValueError, message):
                validate_detail(detail | changes, collection, detail["participants"])

    def test_animals_and_unassessed_adults_cannot_receive_romance_scores(self):
        row = direction("duskiel", "barrow")
        registry = {"player_controlled_refs": ["duskiel"], "animal_refs": ["barrow"]}
        validate_direction(row, ["duskiel", "barrow"], {}, registry)
        row["attributes"]["romance"] = 12
        with self.assertRaises(ValueError):
            validate_direction(row, ["duskiel", "barrow"], {}, registry)


class RelationshipRepositoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry, cls.profiles, cls.records, cls.events, cls.groups = load_store(ROOT)

    def test_historical_scope_and_migration_idempotency(self):
        data = migrate(ROOT)
        self.assertEqual(data, migrate(ROOT))
        self.assertIn("rel-aric-ashvale--theron-ashvale", self.records)
        self.assertIn("rel-barrow--duskiel", self.records)
        self.assertIn("rel-caelrix--theron-ashvale", self.records)
        _, _, historical, _, _ = load_store(ROOT, as_of={"year": 862, "day": 61, "time": "20:45"})
        elira = historical["rel-duskiel--elira-dawnpetal"]
        self.assertNotIn("elira-dawnfield", elira["participants"])
        self.assertEqual(elira["agreements"][0]["status"], "intentions-discussed")
        self.assertTrue(all(value is None for d in elira["directions"] for value in d["attributes"].values()))
        self.assertTrue(all(row["classification"] == "historical" for row in self.events.values()))

    def test_context_privacy_and_ui_are_filtered_before_rendering(self):
        context = build_relationship_context(ROOT, "duskiel", ["elira-dawnpetal"], "player", STAMP)
        panels = render_relationship_panels(context["panels"])
        self.assertIn("Day 89", panels)
        self.assertIn("<details>", panels)
        self.assertNotIn("<details open", panels)
        self.assertNotIn("Theron Ashvale", str(context))
        self.assertNotIn("Dawnfield", str(context))
        self.assertIn("&lt;script&gt;", render_relationship_panels({"Personal relationships": ["<script>"]}))
        with self.assertRaisesRegex(ValueError, "unavailable"):
            build_relationship_context(ROOT, "duskiel", ["elira-dawnpetal"], "authorized-gm", STAMP)
        for value in ({"visibility": "hidden"}, {"public": {"canonical_identity": "synthetic"}}):
            with self.assertRaisesRegex(ValueError, "hidden|private"):
                audit_public(value, ROOT)

    def test_later_ledger_effects_are_excluded_from_earlier_context(self):
        first_meeting = {"year": 861, "day": 88, "time": "12:00"}
        context = build_relationship_context(ROOT, "duskiel", ["elira-dawnpetal"], "player", first_meeting)
        self.assertFalse(context["panels"]["Agreements and promises"])
        self.assertFalse(context["panels"]["Relationship history"])

    def test_group_field_evidence_and_departures(self):
        group = self.groups["crossroads-company"]
        original = deepcopy(group)
        self.assertEqual(group["assessed_members"][0], "garrun-flintbeard")
        self.assertEqual(group["attributes"]["leadership_confidence"], 91)
        observations = [{"attribute": "leadership_confidence", "value": 62, "source_refs": [SOURCE]}]
        updated = assess_group(group, group["assessed_members"], observations, STAMP)
        self.assertEqual(updated["attributes"]["leadership_confidence"], 62)
        self.assertEqual(updated["attributes"]["social_cohesion"], group["attributes"]["social_cohesion"])
        self.assertEqual(group, original)
        with self.assertRaisesRegex(ValueError, "departed"):
            assess_group(group, group["assessed_members"][1:], observations, STAMP)

    def test_checkpoint_and_finance_are_unchanged(self):
        expected = {
            "checkpoint.json": "ce0a30d3f571d3910cd8b4bb9fc5c1a245c08f1de841c4c12da6dc17ed8d0c39",
            "finance-ledger.json": "363a1692ac89c4b146aa6da43434f79dcd4c53a5d46ea73e6cdef45d7c4738c2",
        }
        for file, digest in expected.items():
            archive = "year862-day61.json" if file == "checkpoint.json" else "year862-day61-finance-ledger.json"
            self.assertEqual(hashlib.sha256((ROOT / "archive/checkpoints" / archive).read_bytes()).hexdigest(), digest)

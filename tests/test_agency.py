"""Synthetic agency scenarios with no campaign writes."""
from copy import deepcopy
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator

from scripts.agency import (INTENSITY, commitments, schedule_conflicts, transition, validate_agency,
                            validate_decision, validate_receipts, witness_knowledge)
from scripts.agency_context import agency_context
from scripts.campaign_context import build_context
from scripts.character_context import get_context
from scripts.culture_context import regional_context
from scripts.name_registry import derive_registry
from scripts.shared_events import validate_ledger
from scripts.validate import read_json

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "entities/characters/lady-vespara.md"
EVENT = "synthetic-event"
STAMP = {"year": 862, "day": 118, "time": "09:00"}
POOL = {"owner_ref": "entities/characters/fenn-quickwhistle.md", "resource_id": "supplies", "amount": 2,
        "unit": "units"}


def activity(**changes):
    return {
        "activity_id": "fixture", "actor_ids": ["garrun-flintbeard"], "objective_ref": SOURCE,
        "originating_system": "guild", "location_id": "caelthorne", "planned_start": STAMP,
        "actual_start": None, "actual_end": None, "estimated_duration": 60, "schedule_kind": "one-time",
        "recurrence_reference": None, "exclusive": True, "prerequisites": ["permission"],
        "required_resources": [], "committed_resources": [], "progress": None, "current_status": "scheduled",
        "interruption_conditions": ["storm"], "completion_conditions": ["delivery"],
        "expected_outcomes": [], "actual_outcome": None, "related_event_refs": [],
        "visibility": "reviewed-reference", "source_refs": [SOURCE],
    } | changes


class AgencyTests(unittest.TestCase):
    def test_sourced_objectives_offer_and_integration(self):
        data = validate_agency(ROOT)
        self.assertEqual(len(data["profiles"]), 9)
        garrun = get_context(ROOT, "garrun-flintbeard", "agency")
        self.assertIn("forge", str(garrun["source_reference"]["long_term_ambitions"]))
        self.assertIn("contract and tactical leadership", str(garrun["source_reference"]["responsibilities"]))
        self.assertIsNone(garrun["source_reference"]["immediate_objectives"])
        notes = deepcopy(garrun["source_reference"])
        notes["long_term_ambitions"].append({"source_ref": SOURCE, "quote": "synthetic second objective"})
        notes.update(private_personality=None, hidden_agendas=None, personal_secrets=None)
        schema = read_json(ROOT / "state/agency/schema.json")["$defs"]
        Draft202012Validator(schema["profile"]).validate(notes)
        self.assertEqual(len(notes["long_term_ambitions"]), 2)
        offer = agency_context(ROOT, "lady-vespara")["activities"][0]
        self.assertEqual(offer["current_status"], "proposed")
        self.assertIsNone(offer["planned_start"]["time"])
        self.assertIsNone(offer["actual_outcome"])
        self.assertEqual(len(derive_registry(ROOT)), 247)
        self.assertEqual(regional_context(ROOT, "caelthorne")["region_id"], "caelthorne")

    def test_compassion_payment_independence_refusal_and_boundaries(self):
        prepare = dict(request_id="fixture", reason_refs=["kindness"], outcome=None, protected_boundary=False,
                       capability_ref=None)
        identity = dict(actor="garrun-flintbeard", player_controlled={"duskiel", "venom"}, authorized_play=True,
                        known={"kindness", "safer-terms"}, available=True)
        for choice in ("assist", "honor-payment", "select-contract", "retreat", "protect", "deceive"):
            validate_decision(prepare | {"choice": choice}, **identity)
        validate_decision(prepare | {"choice": "attempt-restraint", "capability_ref": "documented", "intent": "nonlethal"},
                          **identity, capabilities={"documented"})
        refusal = prepare | {"choice": "refuse", "protected_boundary": True}
        validate_decision(refusal, **identity)
        with self.assertRaisesRegex(ValueError, "boundary"):
            validate_decision(refusal | {"choice": "cooperate"}, **identity)
        with self.assertRaisesRegex(ValueError, "repeated request"):
            validate_decision(prepare | {"choice": "cooperate"}, previous=refusal, **identity)
        validate_decision(prepare | {"choice": "cooperate", "reason_refs": ["safer-terms"]}, previous=refusal, **identity)
        for change, message in (({"available": False}, "unavailable"), ({"authorized_play": False}, "authority"),
                                ({"actor": "duskiel"}, "authority"), ({"known": set()}, "undisclosed")):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, message):
                validate_decision(prepare | {"choice": "assist"}, **(identity | change))
        for change, message in (({"choice": "fight"}, "existing capability"),
                                ({"choice": "assist", "outcome": "guaranteed-hit"}, "cannot guarantee")):
            with self.assertRaisesRegex(ValueError, message):
                validate_decision(prepare | change, **identity)

    def test_directions_only_for_the_recognized_persona(self):
        duskiel = agency_context(ROOT, "veyla-thornroot", persona="duskiel")
        venom = agency_context(ROOT, "veyla-thornroot", persona="venom")
        self.assertTrue(duskiel["perception"]["observed_direction"])
        self.assertFalse(venom["perception"]["observed_direction"])
        self.assertNotIn("theron-ashvale", str(duskiel))
        self.assertIsNone(duskiel["available_resources"])
        companion = build_context(ROOT, "duskiel", topics=["agency"], participants=["veyla-thornroot"])
        self.assertEqual(companion["public_persona"], "duskiel")
        self.assertNotIn("stats", companion)
        self.assertNotIn("theron-ashvale", str(companion))
        self.assertEqual(companion["agency"][0]["actor_id"], "veyla-thornroot")
        with self.assertRaisesRegex(ValueError, "reviewed NPC"):
            agency_context(ROOT, "duskiel")

    def test_concurrent_schedules_and_independent_pools(self):
        row = activity(current_status="active", actual_start=STAMP, exclusive=False, committed_resources=[POOL])
        overlapping = activity(activity_id="fixture-two", current_status="active", actual_start=STAMP,
                               exclusive=False, committed_resources=[POOL])
        capacity = {(POOL["owner_ref"], POOL["resource_id"], POOL["unit"]): 4}
        commitments([row, overlapping], capacity)
        with self.assertRaisesRegex(ValueError, "incompatible simultaneous"):
            commitments([row, overlapping | {"location_id": "rivermere"}], capacity)
        with self.assertRaisesRegex(ValueError, "verified resources"):
            commitments([row, overlapping | {"actor_ids": ["veyla-thornroot"]}],
                        {(POOL["owner_ref"], POOL["resource_id"], POOL["unit"]): 3})
        with self.assertRaisesRegex(ValueError, "incompatible simultaneous"):
            schedule_conflicts([activity(), activity(activity_id="new")])

    def test_schedule_progress_interruption_and_replay(self):
        before = activity(required_resources=[POOL])
        after = activity(required_resources=[POOL], committed_resources=[POOL], current_status="active",
                         actual_start=STAMP, related_event_refs=[EVENT])
        authority = dict(authorized_play=True, verified_events=[EVENT], elapsed_until=STAMP,
                         satisfied=["permission"], capacity={(POOL["owner_ref"], POOL["resource_id"], POOL["unit"]): 2})
        transition(before, after, **authority)
        with self.assertRaisesRegex(ValueError, "fresh resolved"):
            transition(before, after, used_events=[EVENT], **authority)
        with self.assertRaisesRegex(ValueError, "require authorized"):
            transition(before, after)
        with self.assertRaisesRegex(ValueError, "resources"):
            transition(before, after | {"committed_resources": []}, **authority)
        interruption = after | {"current_status": "interrupted", "related_event_refs": [EVENT, "weather"]}
        transition(after, interruption, authorized_play=True, verified_events=["weather"], elapsed_until=STAMP,
                   satisfied=["storm"])
        with self.assertRaisesRegex(ValueError, "interruption evidence"):
            transition(after, interruption, authorized_play=True, verified_events=["weather"], elapsed_until=STAMP)
        done = after | {"current_status": "completed", "actual_outcome": "synthetic delivery",
                        "actual_end": STAMP | {"time": "10:00"}, "related_event_refs": [EVENT, "delivery"]}
        completed = dict(authorized_play=True, verified_events=["delivery"], elapsed_until=done["actual_end"],
                         satisfied=["delivery"])
        with self.assertRaisesRegex(ValueError, "sufficient played time"):
            transition(after, done, worked_minutes=10, **completed)
        transition(after, done, worked_minutes=60, **completed)
        with self.assertRaisesRegex(ValueError, "transition"):
            transition(before, done, worked_minutes=60, **completed)

    def test_witness_reports_do_not_spread_and_private_agendas_are_optional(self):
        row = {"witness_id": "veyla-thornroot", "observed_event_id": EVENT, "observed_actor": "duskiel",
               "recognized_identity": "duskiel", "observed_information": "direct synthetic observation",
               "interpretation": None, "confidence": "tentative", "observation_conditions": "daylight",
               "observation_time": STAMP, "observation_location": "caelthorne",
               "reported_information": "synthetic testimony", "report_recipient": "fenn-quickwhistle",
               "report_time": STAMP | {"time": "10:00"}, "corroboration_status": "direct",
               "visibility": "reviewed-reference", "source_refs": [SOURCE]}
        validate_receipts(ROOT, witnesses=[row], event_ids=[EVENT])
        self.assertFalse(witness_knowledge([row], "fenn-quickwhistle", as_of=STAMP))
        sent = witness_knowledge([row], "fenn-quickwhistle", as_of=row["report_time"])
        self.assertEqual(sent[0]["standing"], "testimony")
        self.assertIsNone(sent[0]["recognized_identity"])
        self.assertFalse(witness_knowledge([row], "garrun-flintbeard", as_of=row["report_time"]))
        with self.assertRaisesRegex(ValueError, "cannot connect"):
            validate_receipts(ROOT, witnesses=[row | {"recognized_identity": "venom"}], event_ids=[EVENT])
        with self.assertRaisesRegex(ValueError, "private storage"):
            validate_receipts(ROOT, agendas=[{}])
        validate_receipts(ROOT, agendas=[])
        agenda = {"agenda_id": "synthetic-private", "actor_id": "garrun-flintbeard", "objective": "fixture objective",
                  "motivation": None, "involved_participants": [], "required_resources": [],
                  "required_opportunities": [], "current_progress": None, "observable_indicators": [],
                  "exposure_risk": None, "possible_consequences": [], "abandonment_conditions": [],
                  "discovery_status": "undiscovered", "source_refs": [SOURCE], "visibility": "gm-restricted"}
        validate_receipts(ROOT, agendas=[agenda], private=True)

    def test_authorities_and_checkpoint_unchanged(self):
        self.assertEqual(INTENSITY["NPC independence"], 5)
        cp = read_json(ROOT / "state/checkpoint.json")
        self.assertEqual((cp["date"], cp["time"], cp["location"], cp["status"]),
                         ("Year 862 Day 241", "22:30", "Roadhouse Mk II, Stonebridge Stables, Thornbridge", "ENDED"))
        self.assertEqual(len(validate_ledger(ROOT, committed=True)["events"]), 2)
        self.assertEqual(read_json(ROOT / "state/finance-ledger.json")["endpoint"]["total_cp"], 55818800)

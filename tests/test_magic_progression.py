from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from scripts.campaign_context import build_context
from scripts.magic_progression import (Assessment, Track, Training, reconcile_advancement,
                                       stage_advancement, training_times, validate_progression)
from scripts.validate import ValidationError, read_json

ROOT = Path(__file__).resolve().parents[1]
START = {"year": 862, "day": 117, "time": "20:55"}
END = START | {"time": "21:00"}


class ProgressionTests(unittest.TestCase):
    def setUp(self):
        self.track = Track("theron-ashvale", "aeromancy", "discipline-mastery", 3, 5)
        self.training = Training("routine", self.track.owner, "aeromancy", START, END, "ordinary",
                                 physical_minutes=5, subjective_minutes=5, completed=True)
        self.assessment = Assessment("assessment", self.track.owner, "aeromancy", "demonstrated", "mentor",
                                     ("controlled",), ("controlled",), ("trial",))
        self.context = dict(authorized_play=True, approved_outcome=True, prerequisites_met=True, resources_verified=True,
                            access_verified=True, valid_authorities={"mentor"}, verified_evidence={"trial"},
                            scoped_practical_evidence=True, verified_scales=set())

    def stage(self, track=None, activity=None, assessment=None, **kwargs):
        args = dict(event_id="event", sequence=1, context=self.context)
        return stage_advancement(track or self.track, activity or self.training, assessment or self.assessment,
                                 **(args | kwargs))

    def test_only_one_dimension_and_no_duplicate(self):
        receipt = self.stage()
        self.assertEqual(receipt.after, replace(self.track, level=4))
        self.assertEqual(self.track.level, 3)
        debit = replace(self.training, mana_expenditure=(("staff", 40),))
        with self.assertRaisesRegex(ValidationError, "independent mana"):
            self.stage(activity=debit, context=self.context | {"available_mana_by_pool": {"personal": 100}})
        self.stage(activity=debit, context=self.context | {"available_mana_by_pool": {"staff": 40}})
        with self.assertRaisesRegex(ValidationError, "duplicate"):
            self.stage(event_id="other", sequence=2, previous=(receipt,))

    def test_failed_interrupted_unverified_and_theory_only(self):
        for activity, assessment, context in (
            (replace(self.training, interrupted=True), self.assessment, self.context),
            (self.training, replace(self.assessment, outcome="failed"), self.context),
            (self.training, self.assessment, self.context | {"authorized_play": False}),
            (self.training, self.assessment, self.context | {"resources_verified": False}),
            (self.training, self.assessment, self.context | {"scoped_practical_evidence": False}),
        ):
            with self.assertRaises(ValidationError):
                self.stage(activity=activity, assessment=assessment, context=context)

    def test_subjective_time_kept_separate(self):
        accelerated = replace(self.training, method="certified-thought", subjective_minutes=30, physical_minutes=0,
                              source_ref="entities/mechanics/sovereign-thought-acceleration.md")
        self.assertEqual(training_times(accelerated, verified_methods={"certified-thought": 30}),
                         {"external": 5, "physical": 0, "subjective": 30})
        with self.assertRaises(ValidationError):
            training_times(accelerated, verified_methods={})
        with self.assertRaisesRegex(ValidationError, "physical practice"):
            training_times(replace(accelerated, physical_minutes=30), verified_methods={"certified-thought": 30})

    def test_standard_and_specialized_denominators(self):
        with self.assertRaisesRegex(ValidationError, "capped at five"):
            self.stage(track=replace(self.track, maximum=6))
        special = replace(self.track, dimension="specialized-mastery", level=2, maximum=3, scale="specialist")
        available = {("aeromancy", "specialized-mastery", "specialist", 3)}
        self.assertEqual(self.stage(track=special, context=self.context | {"verified_scales": available}).after.level, 3)
        with self.assertRaises(ValidationError):
            self.stage(track=special)

    def test_certification_scope_and_availability(self):
        track = replace(self.track, dimension="certification", level=0, maximum=1, scale="functional")
        context = self.context | {"verified_scales": {("aeromancy", "certification", "functional", 1)}}
        with self.assertRaisesRegex(ValidationError, "exceeds demonstrated"):
            self.stage(track=track, context=context, assessment=replace(self.assessment, approved_scope=("unlimited",)))
        self.assertEqual(self.stage(track=track, context=context).approved_scope, ("controlled",))

    def test_sources_privacy_and_checkpoint(self):
        validate_progression(ROOT)
        result = build_context(ROOT, "venom", ("magic-progression",), observer="player",
                               progression_subject="theron-ashvale")
        self.assertFalse(result["progression_references"])
        self.assertEqual(result["scene"]["status"], "ENDED")
        gm = build_context(ROOT, "duskiel", ("magic-progression",), observer="gm",
                           progression_subject="independent-dual-mind")
        self.assertEqual(gm["progression_references"][0]["denominator"], 3)
        self.assertEqual(gm["progression_references"][0]["unambiguous_source_level"], 3)
        state = read_json(ROOT / "tests/fixtures/session4-close.json")["checkpoint"]
        self.assertEqual(state["theron"]["level"], 16)
        self.assertIn("Level 13 and 16 attribute claims settled in CHA. HP and MP claims unresolved", str(state["context"]))


    def test_reconcile_matches_owner_and_rejects_stale_track(self):
        receipt = self.stage()
        base = read_json(ROOT / "state/events/registry.json")["events"][0]
        path = "entities/characters/theron-ashvale.md"
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for ref in ("index.json", "state/checkpoint.json", "state/events/schema.json",
                        "state/relationships/registry.json", "state/characters/access.json"):
                (root / ref).parent.mkdir(exist_ok=True, parents=True)
                copyfile(ROOT / ("archive/checkpoints/year862-day117.json" if ref == "state/checkpoint.json" else ref), root / ref)
            (root / path).parent.mkdir(parents=True)
            opening, closing = b"original evidence", b"simulated approved result"
            (root / path).write_bytes(closing)
            (root / "trial").write_text("fixture")
            event = base | dict(event_id=receipt.event_id, event_type="magical-training", originating_system="magic",
                affected_entity_ids=["theron-ashvale"], chronological_sequence=1, session_id="fixture",
                source_refs=["trial"], visibility="gm-restricted", reconciliation_status="staged",
                state_changes=[{"owner_path": path, "domain": "magic", "claim_id": "advancement-assessment",
                                "before_sha256": sha256(opening).hexdigest(), "after_sha256": sha256(closing).hexdigest()}])
            previous = {"schema_version": 1, "events": []}
            ledger = {"schema_version": 1, "events": [event]}
            old = lambda ref: opening if ref == path else (root / ref).read_bytes()
            self.assertEqual(reconcile_advancement(root, self.track, receipt, ledger,
                                                  previous=previous, old_file=old), receipt.after)
            with self.assertRaisesRegex(ValidationError, "stale"):
                reconcile_advancement(root, receipt.after, receipt, ledger, previous=previous, old_file=old)

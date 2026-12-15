from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from scripts.campaign_context import build_context
from scripts.magic_engineering import (Reservoir, engineering_context, preview_transfer, reconcile_engineering,
                                       stage_engineering, validate_engineering)
from scripts.validate import ValidationError, read_json

ROOT = Path(__file__).resolve().parents[1]
STAMP = {"year": 862, "day": 117, "time": "21:00"}
OWNER = "entities/mechanics/sovereign-godforge.md"


class EngineeringTests(unittest.TestCase):
    def setUp(self):
        self.context = dict(authorized_play=True, resolved_outcome=True, authorized_owners={("theron-ashvale", OWNER)},
                            prerequisites_met=True, resources_verified=True, access_verified=True,
                            verified_evidence={"trial"})

    def stage(self, **overrides):
        args = dict(event_id="engineering-fixture", operation_id="trial", kind="experiment", actor="theron-ashvale",
                    owner_path=OWNER, sequence=1, start=STAMP | {"time": "20:55"}, end=STAMP,
                    outcome="observed", evidence=("trial",), context=self.context)
        return stage_engineering(**(args | overrides))

    def test_finite_independent_pools(self):
        a, b = Reservoir("a", 20, 40), Reservoir("b", 5, 10)
        kwargs = dict(route_ref="verified", approved_routes={("a", "b", "verified")})
        self.assertEqual(preview_transfer(a, b, 6, 5, **kwargs), (Reservoir("a", 14, 40), Reservoir("b", 10, 10)))
        for source, target, draw, delivery in ((a,b,4,5), (a,b,7,6), (a,b,21,0), (a,a,2,2)):
            with self.assertRaises(ValidationError):
                preview_transfer(source,target,draw,delivery,**kwargs)
        self.assertEqual((a.stored, b.stored), (20, 5))
        with self.assertRaises(ValidationError):
            self.stage(kind="energy-transfer", outcome="transferred")
        debit = self.stage(kind="energy-transfer", outcome="transferred", transfer=(a,b,6,5,"verified"),
                           context=self.context | {"approved_routes":kwargs["approved_routes"]})
        self.assertEqual(debit.reservoirs_before, (a, b))
        self.assertEqual([r.stored for r in debit.reservoirs_after], [14, 10])

    def test_experiment_and_certification_distinct(self):
        receipt = self.stage(outcome="failed")
        self.assertEqual((receipt.outcome, receipt.scope), ("failed", ()))
        with self.assertRaises(ValidationError):
            self.stage(outcome="certified")
        with self.assertRaises(ValidationError):
            self.stage(kind="certification", outcome="certified", scope=("unbounded",))
        authority = self.context | {"tested_scope":{"bounded"}, "competent_authority":True}
        self.assertEqual(self.stage(kind="certification", outcome="certified", scope=("bounded",),
                                    context=authority).scope, ("bounded",))

    def test_checked_production_capacity_and_upgrade_version(self):
        kwargs = dict(kind="manufacturing", outcome="manufactured", inventory_ids=("stock",))
        with self.assertRaises(ValidationError):
            self.stage(**kwargs)
        approved = self.context | {"verified_compatibility":True, "supported_capacity":True,
                                   "inventory_ids":{"stock"}, "produced_units":2, "verified_production_capacity":2}
        self.assertEqual(self.stage(**kwargs, context=approved).inventories, ("stock",))
        with self.assertRaises(ValidationError):
            self.stage(**kwargs, context=approved | {"produced_units":3})
        with self.assertRaises(ValidationError):
            self.stage(kind="upgrade", outcome="upgraded", inventory_ids=("stock",),
                       context=approved | {"version_transition":("instance", "I", "I")})

    def test_review_candidates_and_privacy(self):
        validate_engineering(ROOT)
        data = read_json(ROOT / "state/magic/engineering-references.json")
        self.assertEqual(len(data["authorities"]), 32)
        self.assertEqual(len(data["candidate_reviews"]), 44)
        self.assertTrue(all(r["certification_status"] == "uncertified" for r in data["candidate_reviews"]))
        public = engineering_context(ROOT, "venom", observer="merchant", subject="vault", review=True)
        self.assertEqual(public["engineering_references"], [])
        view = build_context(ROOT, "duskiel", ("magic-engineering",), observer="gm",
                             engineering_query=dict(subject="enchantment", review=True))
        self.assertEqual(len(view["candidate_reviews"]), 4)
        self.assertEqual(view["scene"]["status"], "ENDED")

    def test_evidence_duration_and_replay(self):
        self.assertEqual(self.stage().outcome, "observed")
        for overrides in ({"evidence":("missing",)}, {"context":self.context | {"authorized_play":False}},
                          {"start":STAMP | {"time":"21:05"}}):
            with self.assertRaises(ValidationError):
                self.stage(**overrides)
        with self.assertRaises(ValidationError):
            self.stage(previous=(self.stage(),), event_id="different", sequence=2)

    def test_shared_event_requires_new_change_at_authority(self):
        receipt = self.stage()
        base = read_json(ROOT / "state/events/registry.json")["events"][0]
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in ("index.json", "state/checkpoint.json", "state/events/schema.json",
                         "state/relationships/registry.json", "state/characters/access.json"):
                (root / path).parent.mkdir(exist_ok=True, parents=True)
                copyfile(ROOT / ("archive/checkpoints/year862-day117.json" if path == "state/checkpoint.json" else path), root / path)
            (root / OWNER).parent.mkdir(parents=True)
            (root / OWNER).write_bytes(b"after")
            (root / "trial").write_text("fixture")
            event = base | dict(event_id=receipt.event_id, event_type="research-development", originating_system="research",
                actor_ids=["theron-ashvale"], chronological_sequence=1, session_id="fixture",
                source_refs=["trial"], visibility="gm-restricted", reconciliation_status="staged",
                state_changes=[{"owner_path":OWNER,"domain":"research","claim_id":"engineering-trial",
                  "before_sha256":sha256(b"before").hexdigest(),"after_sha256":sha256(b"after").hexdigest()}])
            registry = {"schema_version":1,"events":[event]}
            baseline = {"schema_version":1,"events":[]}
            old = lambda path: b"before" if path == OWNER else (root / path).read_bytes()
            self.assertEqual(reconcile_engineering(root, receipt, registry, previous=baseline, old_file=old), receipt)
            with self.assertRaisesRegex(ValidationError, "new shared event"):
                reconcile_engineering(root, receipt, registry, previous=registry, old_file=old)

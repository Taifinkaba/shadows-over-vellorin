from dataclasses import replace
from pathlib import Path
import unittest

from scripts.campaign_context import build_context
from scripts.ecology import (Outcome, Population, apply_population, assess_encounter,
                             assess_hunt, assess_load, ecology_context, ecology_file,
                             stage_outcome, validate_ecology)
from scripts.validate import ValidationError

ROOT = Path(__file__).resolve().parents[1]
BRUNO = "entities/creatures/bruno-thornroot.md"


class EcologyTests(unittest.TestCase):
    def test_catalog_owner_identity_and_stats(self):
        validate_ecology(ROOT)
        data = ecology_file(ROOT, "bestiary")
        rows = {r["creature_id"]: r for r in data["creatures"]}
        self.assertEqual(len(rows), len(list((ROOT / "entities/creatures").glob("*.md"))))
        self.assertEqual(rows["frostmoon"]["identity_owner"], "ember")
        self.assertIsNone(rows["frost"]["identity_owner"])
        self.assertEqual(rows["bruno-thornroot"]["species_ref"], "ox")
        self.assertEqual(rows["astraea"]["species_ref"], "astral-wyvern")
        self.assertEqual(rows["vaelzoryn"]["sapience"], "sapient")
        self.assertFalse(rows["bramble-crossroads"]["named_companion"])
        self.assertTrue(all(r["population_evidence"] == "unknown" for r in data["species_evidence"]))
        stats = {r["creature_id"]: r for r in data["stat_audit"]}
        self.assertEqual((stats["bruno-thornroot"]["rank"], stats["bruno-thornroot"]["hp"]), (None, 48))
        self.assertEqual((stats["deepstone-burrower"]["rank"], stats["deepstone-burrower"]["defense"]), ("A", 30))

    def test_disclosure_and_proposals(self):
        site, subject = "thornroot-family-farm", "bruno-thornroot"
        query = dict(subject=subject, location=site)
        self.assertEqual(build_context(ROOT, "duskiel", ("ecology",), ecology_query=query)["creatures"], [])
        self.assertEqual(ecology_context(ROOT, "duskiel", viewer="player", grants=(("duskiel", subject),),
                                         **query)["observations"], [])
        grants = (("duskiel", f"observation:{site}:{subject}"),)
        known = ecology_context(ROOT, "duskiel", viewer="player", grants=grants, **query)
        self.assertEqual(len(known["observations"]), 1)
        self.assertNotIn("source_ref", known["creatures"][0])
        self.assertEqual(ecology_context(ROOT, "venom", viewer="player", grants=grants, **query)["creatures"], [])
        design = ecology_context(ROOT, "duskiel", viewer="gm", subject="slag-drake", review=True)
        self.assertIsNone(design["proposals"][0]["mp"])
        self.assertEqual(design["creatures"], [])

    def test_population_count_needs_elapsed_time_and_evidence(self):
        exact = Population("local", "exact", count=1)
        unknown = Population("local", "unknown")
        estimate = Population("local", "estimated", lower=6, upper=10)
        receipt = Outcome("pop", "delta", "population", "local", "duskiel", BRUNO, (BRUNO,), 1, (862, 117, "21:00"))
        args = dict(receipt=receipt, elapsed=1, source=BRUNO, reason="mortality")
        self.assertEqual(apply_population(unknown, -1, **args), unknown)
        self.assertEqual(apply_population(exact, -1, **args).count, 0)
        for census, delta, elapsed in ((estimate, -1, 1), (exact, -2, 1), (exact, -1, 0)):
            with self.assertRaises(ValidationError):
                apply_population(census, delta, **(args | {"elapsed": elapsed}))

    def test_observation_hunting_and_load(self):
        self.assertEqual(assess_encounter(supported_presence=True, observed_behavior="defensive", eligible=True,
                                          actual_scene=True), "observation")
        wild = {"record_kind": "individual", "domestic": False, "sapience": "non-sapient"}
        self.assertTrue(assess_hunt(wild, present=True, access="lawful", authorized_play=True))
        for target in (wild | {"sapience": "sapient"}, wild | {"sapience": "unknown"}, wild | {"domestic": True}):
            self.assertFalse(assess_hunt(target, present=True, access="lawful", authorized_play=True))
        self.assertFalse(assess_hunt(wild, present=True, access="unknown", authorized_play=True))
        self.assertEqual(assess_load(weight=400, capacity=None, fit=True, condition=True, terrain=True), "unassessed")

    def test_harvest_conservation_and_replay(self):
        batch = Outcome("one", "batch-1", "harvest", "bruno-thornroot", "duskiel", BRUNO, (BRUNO,), 1,
                        (862, 117, "21:00"), "synthetic-material", "pieces", 2, "specimen")
        args = dict(authorized_play=True, resolved=True, verified_evidence=(BRUNO,),
                    target={"record_kind": "individual", "sapience": "non-sapient"}, harvest_access="granted",
                    remains_condition="usable", supported_yield=3, tools_ready=True, elapsed=1)
        self.assertEqual(stage_outcome(batch, **args), batch)
        new = replace(batch, event_id="two", claim_id="batch-2", sequence=2)
        with self.assertRaisesRegex(ValidationError, "remaining verified"):
            stage_outcome(new, previous=(batch,), **args)
        with self.assertRaises(ValidationError):
            stage_outcome(batch, **(args | {"authorized_play": False}))
        death = replace(batch, kind="mortality", material=None, unit=None, quantity=None)
        with self.assertRaisesRegex(ValidationError, "previous death"):
            stage_outcome(replace(death, event_id="two", claim_id="death-2", sequence=2), previous=(death,), **args)

    def test_shared_event_rejects_stale_owner_snapshot(self):
        from hashlib import sha256
        from shutil import copyfile
        from tempfile import TemporaryDirectory

        from scripts.ecology import reconcile_outcome
        from scripts.validate import read_json

        receipt = Outcome("ecology-fixture", "care-fixture", "treatment", "bruno-thornroot", "duskiel",
                          BRUNO, (BRUNO,), 1, (862, 117, "21:00"))
        base = read_json(ROOT / "state/events/registry.json")["events"][0]
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for path in ("index.json", "state/checkpoint.json", "state/events/schema.json",
                         "state/relationships/registry.json", "state/characters/access.json", BRUNO):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                copyfile(ROOT / ("archive/checkpoints/year862-day117.json" if path == "state/checkpoint.json" else path), root / path)
            after = (root / BRUNO).read_bytes()
            event = base | dict(event_id=receipt.event_id, event_type="ecological-development",
                                originating_system="ecology", actor_ids=["duskiel"], affected_entity_ids=["bruno-thornroot"],
                                chronological_sequence=1, session_id="fixture", source_refs=[BRUNO],
                                visibility="gm-restricted", reconciliation_status="staged",
                                state_changes=[{"owner_path":BRUNO, "domain":"ecology", "claim_id":receipt.claim_id,
                                  "before_sha256":sha256(b"synthetic previous owner").hexdigest(),
                                  "after_sha256":sha256(after).hexdigest()}])
            registry = {"schema_version": 1, "events": [event]}
            baseline = {"schema_version": 1, "events": []}

            def old(path):
                return b"synthetic previous owner" if path == BRUNO else (root / path).read_bytes()

            self.assertEqual(reconcile_outcome(root, receipt, registry, previous=baseline, old_file=old), receipt)
            with self.assertRaisesRegex(ValidationError, "stale"):
                reconcile_outcome(root, receipt, registry, previous=baseline,
                                  old_file=lambda path: (root / path).read_bytes())
            with self.assertRaisesRegex(ValidationError, "new shared event"):
                reconcile_outcome(root, receipt, registry, previous=registry, old_file=old)

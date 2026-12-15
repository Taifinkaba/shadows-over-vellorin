from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from scripts.campaign_context import build_context
from scripts.religion import (AbilityProof, Activity, Practice, divine_ability_available,
                             reconcile_activity, religion_context, religion_file,
                             service_available, stage_activity, validate_religion)
from scripts.validate import ValidationError, read_json

ROOT = Path(__file__).resolve().parents[1]
OWNER = "entities/quests/first-hour-restoration.md"


class ReligionTests(unittest.TestCase):
    def test_owner_scope_and_prospective_traditions(self):
        validate_religion(ROOT)
        refs = religion_file(ROOT, "references")
        self.assertEqual(len(refs["routes"]), 18)
        self.assertEqual(len(refs["sites"]), 8)
        self.assertTrue(all(r["divine_origin"] == "unverified" for r in refs["routes"]))
        self.assertTrue(all(r["religious_status"] == "unassessed" for r in refs["sites"]))
        proposals = religion_file(ROOT, "proposals")["traditions"]
        self.assertEqual({r["id"] for r in proposals},
                         {"hearth-measure","midwifes-thread","first-hour-keep","scale-litany","quiet-ledger"})

    def test_independent_practice_and_ability_requirements(self):
        profile = Practice(affiliation=True, belief=True, devotion=True, knowledge=True, qualification=True)
        args = dict(willing=True, jurisdiction=True, resources=True, institution_available=True)
        self.assertFalse(service_available(profile, **args))
        confirmed = replace(profile, standing=True)
        self.assertTrue(service_available(confirmed, **args))
        self.assertFalse(service_available(confirmed, **(args | {"resources":False})))
        proof = AbilityProof("example","duskiel","example-ability",OWNER,"specific-effect",True,True)
        params = dict(actor="example", persona="duskiel", ability="example-ability", scope="specific-effect",
                      verified_authorities={OWNER}, accessible=True, costs_supported=True, limitations_met=True)
        self.assertFalse(divine_ability_available(None, **params))
        self.assertTrue(divine_ability_available(proof, **params))
        for invalid in ({"persona":"venom"},{"scope":"broader-effect"},{"costs_supported":False}):
            self.assertFalse(divine_ability_available(proof, **(params | invalid)))
        self.assertFalse(divine_ability_available(replace(proof, demonstrated=False), **params))

    def test_context_disclosure_and_proposal_isolation(self):
        selector = dict(subject="first-hour-oath")
        self.assertFalse(build_context(ROOT,"duskiel",("religion",),religion_query=selector)["references"])
        grant = (("duskiel","first-hour-oath"),)
        projected = religion_context(ROOT,"duskiel",viewer="player",grants=grant,**selector)["references"]
        self.assertEqual([r["id"] for r in projected], ["first-hour-oath"])
        self.assertNotIn("source_ref", projected[0])
        self.assertFalse(religion_context(ROOT,"venom",viewer="player",grants=grant,**selector)["references"])
        self.assertFalse(religion_context(ROOT,"duskiel",subject="first-hour-keep",review=True)["proposals"])
        self.assertEqual(len(religion_context(ROOT,"duskiel",viewer="gm",subject="first-hour-keep",
                                              review=True)["proposals"]), 1)

    def test_staging_checks_consent_effect_and_replay(self):
        receipt = self.activity()
        args = dict(authorized_play=True,resolved=True,willing=True,permissions=True,
                    verified_sources=(OWNER,),prerequisites_met=True)
        self.assertEqual(stage_activity(receipt, **args), receipt)
        for invalid in ({"willing":False},{"verified_sources":()},{"prerequisites_met":False}):
            with self.assertRaises(ValidationError):
                stage_activity(receipt, **(args | invalid))
        with self.assertRaisesRegex(ValidationError,"ceremonial or observed"):
            stage_activity(replace(receipt,kind="blessing"), **args)
        with self.assertRaisesRegex(ValidationError,"duplicate"):
            stage_activity(replace(receipt,event_id="new",sequence=2), previous=(receipt,), **args)

    def activity(self):
        return Activity("religion-fixture","religion-fixture-claim","ritual","duskiel","duskiel",
                        "first-hour-restoration",OWNER,(OWNER,),1,(862,117,"21:00"))

    def test_reconciliation_requires_current_complete_owner_update(self):
        receipt = self.activity()
        base = read_json(ROOT / "state/events/registry.json")["events"][0]
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("index.json","state/checkpoint.json","state/events/schema.json",
                         "state/relationships/registry.json","state/characters/access.json",OWNER):
                (root/name).parent.mkdir(parents=True,exist_ok=True)
                copyfile(ROOT / ("archive/checkpoints/year862-day117.json" if name == "state/checkpoint.json" else name), root / name)
            change = dict(owner_path=OWNER,domain="quest",claim_id=receipt.claim_id,
                          before_sha256=sha256(b"previous fixture").hexdigest(),
                          after_sha256=sha256((root/OWNER).read_bytes()).hexdigest())
            event = base | dict(event_id=receipt.event_id,event_type="religious-activity",originating_system="religion",
                                actor_ids=["duskiel"],affected_entity_ids=["first-hour-restoration"],
                                public_persona_id="duskiel",visibility="gm-restricted",reconciliation_status="staged",
                                chronological_sequence=1,session_id="fixture",source_refs=[OWNER],state_changes=[change])

            def old(path):
                return b"previous fixture" if path == OWNER else (root/path).read_bytes()

            baseline = {"schema_version":1,"events":[]}
            registry = {"schema_version":1,"events":[event]}
            self.assertEqual(reconcile_activity(root,receipt,registry,previous=baseline,old_file=old),receipt)
            with self.assertRaisesRegex(ValidationError,"stale"):
                reconcile_activity(root,receipt,registry,previous=baseline,old_file=lambda p:(root/p).read_bytes())
            with self.assertRaisesRegex(ValidationError,"one new"):
                reconcile_activity(root,receipt,registry,previous=registry,old_file=old)
            donation = registry | {"events":[event | {"event_type":"financial-transaction"}]}
            with self.assertRaisesRegex(ValidationError,"actual VLEcS transaction"):
                reconcile_activity(root,replace(receipt,kind="donation"),donation,previous=baseline,old_file=old)

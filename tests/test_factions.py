from collections import Counter
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from scripts.campaign_context import build_context
from scripts.factions import (Agreement, Delegation, FactionReceipt, faction_context, faction_file,
                             reconcile_faction, stage_receipt, treaty_applies, validate_factions, verify_operation)
from scripts.validate import ValidationError, read_json
from test_agency import POOL, STAMP, activity

ROOT = Path(__file__).resolve().parents[1]
OWNER = "entities/factions/crossroads-company.md"


class FactionTests(unittest.TestCase):
    def test_directory_operating_status_and_original_owners(self):
        validate_factions(ROOT)
        data = faction_file(ROOT,"references")
        self.assertEqual(Counter(r["operating_status"] for r in data["organizations"]),
                         {"active":13,"proposed":15,"historical":2,"unresolved":5})
        sources = {r["id"]:r["source_ref"] for r in data["authorities"]}
        self.assertEqual(sources["crossroads-command"], OWNER)
        self.assertEqual(sources["legion-command"], "entities/mechanics/shadow-legion.md")
        self.assertEqual(sources["estate-governance"], "entities/locations/ashvale-estate.md")

    def test_restricted_grants_and_prospective_designs(self):
        subject = "crossroads-company"
        self.assertFalse(build_context(ROOT,"duskiel",("factions",),faction_query={"subject":subject})["organizations"])
        grants = (("duskiel",subject),)
        authorized = faction_context(ROOT,"duskiel",subject=subject,viewer="player",grants=grants)
        self.assertEqual(authorized["organizations"][0]["id"], subject)
        self.assertFalse(authorized["authorities"])
        self.assertFalse(faction_context(ROOT,"venom",subject=subject,viewer="player",grants=grants)["organizations"])
        self.assertFalse(faction_context(ROOT,"duskiel",subject="gilded-hand",viewer="gm")["organizations"])
        self.assertEqual(faction_context(ROOT,"duskiel",subject="gilded-hand",viewer="gm",
                                         review=True)["organizations"][0]["operating_status"], "proposed")

    def test_treaty_exact_parties_terms_and_expiry(self):
        agreement = Agreement(frozenset({"left","right"}),"local-trade",frozenset({"inspection"}),OWNER,5,10)
        args = dict(party="left",counterparty="right",scope="local-trade",obligation="inspection",
                    minute=8,verified_sources={OWNER})
        self.assertTrue(treaty_applies(agreement, **args))
        for fault in ({"party":"other"},{"scope":"other"},{"minute":11},{"obligation":"military-support"}):
            self.assertFalse(treaty_applies(agreement, **(args | fault)))

    def test_faction_operations_use_existing_clock_and_capacity(self):
        delegation = Delegation("crossroads-company","garrun-flintbeard","operation","caelthorne",OWNER)
        before = activity(required_resources=[POOL],exclusive=False,originating_system="faction")
        after = before | dict(current_status="active",actual_start=STAMP,committed_resources=[POOL],
                              related_event_refs=["fixture-start"])
        concurrent = after | dict(activity_id="other",actor_ids=["veyla-thornroot"])
        resource = (POOL["owner_ref"],POOL["resource_id"],POOL["unit"])
        args = dict(delegation=delegation,faction="crossroads-company",jurisdiction="caelthorne",action="operation",
                    authorized_play=True,available=True,verified_sources={OWNER},elapsed_until=STAMP,
                    satisfied={"permission"},verified_events={"fixture-start"},concurrent=(concurrent,),capacity={resource:4})
        verify_operation(before,after,**args)
        with self.assertRaisesRegex(ValidationError,"verified resources"):
            verify_operation(before,after,**(args | {"capacity":{resource:3}}))
        with self.assertRaisesRegex(ValidationError,"authorized gameplay"):
            verify_operation(before,after,**(args | {"authorized_play":False}))
        with self.assertRaisesRegex(ValidationError,"fresh resolved"):
            verify_operation(before,after,**(args | {"used_events":{"fixture-start"}}))

    def test_receipt_actual_authority_and_stale_reconciliation(self):
        receipt = FactionReceipt("faction-fixture","fixture-claim","crossroads-company","duskiel","duskiel",
                                 OWNER,"operation",(OWNER,),1,(862,117,"21:00"))
        grant = Delegation("crossroads-company","duskiel","operation","fixture-jurisdiction",OWNER)
        staging = dict(delegation=grant,jurisdiction="fixture-jurisdiction",authorized_play=True,resolved=True,
                       available=True,verified_sources={OWNER})
        self.assertEqual(stage_receipt(receipt,**staging),receipt)
        with self.assertRaisesRegex(ValidationError,"duplicate"):
            stage_receipt(replace(receipt,event_id="other",sequence=2),previous=(receipt,),**staging)
        with self.assertRaisesRegex(ValidationError,"participants"):
            stage_receipt(replace(receipt,kind="agreement"),
                          **(staging | {"delegation":replace(grant,action="agreement")}))
        base = read_json(ROOT / "state/events/registry.json")["events"][0]
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("index.json","state/checkpoint.json","state/events/schema.json",
                         "state/relationships/registry.json","state/characters/access.json",OWNER):
                (root/name).parent.mkdir(parents=True,exist_ok=True)
                copyfile(ROOT / ("archive/checkpoints/year862-day117.json" if name == "state/checkpoint.json" else name), root / name)
            change = dict(owner_path=OWNER,domain="faction",claim_id=receipt.claim_id,
                          before_sha256=sha256(b"fixture former owner state").hexdigest(),
                          after_sha256=sha256((root/OWNER).read_bytes()).hexdigest())
            event = base | dict(event_id=receipt.event_id,event_type="faction-operation",originating_system="faction",
                                actor_ids=["duskiel"],affected_entity_ids=["crossroads-company"],
                                faction_refs=["crossroads-company"],public_persona_id="duskiel",
                                visibility="gm-restricted",reconciliation_status="staged",
                                chronological_sequence=1,session_id="fixture",source_refs=[OWNER],state_changes=[change])
            baseline = {"schema_version":1,"events":[]}
            registry = {"schema_version":1,"events":[event]}

            def old(path):
                return b"fixture former owner state" if path == OWNER else (root/path).read_bytes()

            self.assertEqual(reconcile_faction(root,receipt,registry,previous=baseline,old_file=old),receipt)
            with self.assertRaisesRegex(ValidationError,"stale"):
                reconcile_faction(root,receipt,registry,previous=baseline,old_file=lambda p:(root/p).read_bytes())
            with self.assertRaisesRegex(ValidationError,"one new"):
                reconcile_faction(root,receipt,registry,previous=registry,old_file=old)

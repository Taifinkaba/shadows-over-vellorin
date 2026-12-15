from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from scripts.advanced_magic import (CHECKS, Pool, Tariff, UseGrant, advanced_context, availability,
                                    preview_expenditure, reconcile_advanced, simultaneous_use, stage_advanced,
                                    validate_advanced)
from scripts.campaign_context import build_context
from scripts.validate import ValidationError, read_json

ROOT = Path(__file__).resolve().parents[1]
STAMP = {"year": 862, "day": 117, "time": "21:00"}


class AdvancedMagicTests(unittest.TestCase):
    def setUp(self):
        rows = read_json(ROOT / "state/magic/spell-registry.json")["definitions"]
        self.spells = {r["spell_id"]: r for r in rows}
        self.spell = self.spells["spatial-step"]
        self.owner = self.spell["source_ref"]
        self.grant = UseGrant("theron-ashvale", "duskiel", "spatial-step", CHECKS,
                              frozenset({self.owner}), "spatial-step")
        self.policy = read_json(ROOT / "state/theron-capabilities.json")["venom_policy"]
        self.pools = (Pool("personal","theron-ashvale",30,40), Pool("staff","caelrix",10,20))
        self.channels = {("personal","activation"), ("staff","sustained")}
        self.tariffs = (Tariff("personal","theron-ashvale",10,"activation","base",True),
                        Tariff("staff","caelrix",5,"sustained"))
        self.context = dict(authorized_play=True,outcome_verified=True,
                            outcome_evidence=(self.owner,), verified_tariffs=self.tariffs,
                            authorized_channels=self.channels)

    def stage(self, **changes):
        arguments = dict(event_id="advanced-fixture",claim_id="specific-effect",at=STAMP,sequence=1,
                         actor="theron-ashvale",persona="duskiel",pools=self.pools,tariffs=self.tariffs,context=self.context)
        return stage_advanced(self.spell,self.grant,**(arguments | changes))

    def test_original_owners_dragon_boundaries_and_crosswalks(self):
        validate_advanced(ROOT)
        data = read_json(ROOT / "state/magic/advanced-references.json")
        dragons = {row["dragon_id"]: row for row in data["dragons"]}
        self.assertEqual(len(dragons), 28)
        self.assertEqual(dragons["veyrathion"]["affinity"], "Guardian Frost")
        self.assertEqual(dragons["iskalyth"]["affinity"], "Reflection Frost")
        self.assertEqual(dragons["ilyssara"]["status"], "independent-established-dragon")
        self.assertEqual(dragons["aethren"]["status"], "historical-lead")
        self.assertEqual((len(data["candidate_ids"]), len(data["draconic_reviews"]), len(data["combination_ids"])),
                         (247,20,16))
        self.assertTrue(all(row["certification_status"] == "uncertified" for row in data["draconic_reviews"]))

    def test_separate_tariffs_and_pools(self):
        result = preview_expenditure(self.pools,self.tariffs,authorized_channels=self.channels)
        self.assertEqual([p.stored_mp for p in result], [24,5])
        self.assertEqual([p.stored_mp for p in self.pools], [30,10])
        for bad in (replace(self.tariffs[1],quoted_mp=11), replace(self.tariffs[1],owner="theron-ashvale"),
                    replace(self.tariffs[1],ordinary_personal=True)):
            with self.assertRaises(ValidationError):
                preview_expenditure(self.pools,(self.tariffs[0],bad),authorized_channels=self.channels)
        with self.assertRaisesRegex(ValidationError, "duplicate"):
            preview_expenditure(self.pools,(self.tariffs[0],self.tariffs[0]),authorized_channels=self.channels)
        with self.assertRaisesRegex(ValidationError, "mismatched owner tariff"):
            self.stage(tariffs=(replace(self.tariffs[0],quoted_mp=0),self.tariffs[1]))
        quoted = replace(self.tariffs[0],kind="effective")
        self.assertEqual(preview_expenditure(self.pools,(quoted,),authorized_channels=self.channels)[0].stored_mp,20)

    def test_availability_and_venom_boundaries(self):
        args = dict(actor="theron-ashvale",persona="duskiel",venom_policy=self.policy)
        self.assertTrue(availability(self.spell,self.grant,**args))
        for check in ("form","consent","certification","environment","timing"):
            self.assertFalse(availability(self.spell,replace(self.grant,covered_checks=CHECKS-{check}),**args))
        self.assertFalse(availability(self.spell | {"adoption_status":"experimental"},self.grant,**args))
        venom = args | {"persona":"venom"}
        self.assertFalse(availability(self.spell,replace(self.grant,persona="venom"),**venom))
        gear = self.spells["whisperfang-i"]
        self.assertTrue(availability(gear,replace(self.grant,persona="venom",spell_id="whisperfang-i",
                                                  persona_action="whisperfang-i",
                                                  verified_sources=frozenset({gear["source_ref"]})),**venom))

    def test_compatibility_needs_pair_conditions_and_source(self):
        pair = ("spatial-step","other-effect")
        rule = dict(abilities=pair,classification="conditional",conditions=("verified",),source_ref=self.owner)
        args = dict(satisfied={"verified"},verified_sources={self.owner})
        self.assertTrue(simultaneous_use(pair,rule,**args))
        self.assertFalse(simultaneous_use(pair,rule | {"classification":"independent"},**args))
        with self.assertRaisesRegex(ValidationError,"compatibility"):
            self.stage(context=self.context | {"overlapping_effects":("other-effect",)})
        receipt = self.stage(context=self.context | {"overlapping_effects":("other-effect",),
                              "compatibility":{"other-effect":rule},"satisfied_compatibility_conditions":{"verified"}})
        self.assertEqual(receipt.after[0].stored_mp,24)
        with self.assertRaisesRegex(ValidationError,"duplicate"):
            self.stage(context=self.context | {"previous":(receipt,)})

    def test_privacy_and_checkpoint(self):
        public = advanced_context(ROOT,"venom",observer="merchant",subject="caelrix",review=True)
        self.assertFalse(public["advanced_references"])
        view = build_context(ROOT,"duskiel",("advanced-magic",),observer="gm",
                             advanced_query={"subject":"aurelith","review":True})
        self.assertEqual(view["dragon_references"][0]["dragon_id"],"aurelith")
        self.assertEqual(view["scene"],{"date":"Year 862 Day 241","time":"22:30",
                                        "location":"Roadhouse Mk II, Stonebridge Stables, Thornbridge","status":"ENDED"})

    def test_shared_event_requires_actual_reconciled_resource_delta(self):
        receipt = self.stage()
        base = read_json(ROOT / "state/events/registry.json")["events"][0]
        owner = "entities/characters/theron-ashvale.md"
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in ("index.json","state/checkpoint.json","state/events/schema.json",
                         "state/relationships/registry.json","state/characters/access.json",self.owner):
                (root/path).parent.mkdir(parents=True,exist_ok=True)
                copyfile(ROOT / ("archive/checkpoints/year862-day117.json" if path == "state/checkpoint.json" else path), root/path)
            (root/owner).parent.mkdir(parents=True)
            (root/owner).write_bytes(b"after")
            event = base | dict(event_id=receipt.event_id,event_type="magical-training",originating_system="magic",
                actor_ids=["theron-ashvale"],chronological_sequence=1,session_id="fixture",source_refs=[self.owner],
                visibility="gm-restricted",reconciliation_status="staged",
                resource_changes=[{"owner_path":owner,"domain":"magic","claim_id":"specific-effect",
                  "before_sha256":sha256(b"before").hexdigest(),"after_sha256":sha256(b"after").hexdigest()}])
            registry = {"schema_version":1,"events":[event]}
            baseline = {"schema_version":1,"events":[]}
            old = lambda path: b"before" if path == owner else (root/path).read_bytes()
            self.assertEqual(reconcile_advanced(root,receipt,registry,previous=baseline,old_file=old),receipt)
            with self.assertRaisesRegex(ValidationError,"new shared event"):
                reconcile_advanced(root,receipt,registry,previous=registry,old_file=old)

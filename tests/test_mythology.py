from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from scripts.campaign_context import build_context
from scripts.mythology import (Discovery, Evidence, assess_claim, myth_file, mythology_context,
                               reconcile_discovery, stage_discovery, validate_mythology)
from scripts.validate import ValidationError, read_json

ROOT = Path(__file__).resolve().parents[1]
OWNER = "entities/quests/ancient-dragon-temple.md"
CLAIM = "temple-inquiry:site-equivalence"


class MythologyTests(unittest.TestCase):
    def test_original_owners_and_design_isolation(self):
        validate_mythology(ROOT)
        data = myth_file(ROOT, "references")
        refs = {row["id"]:row for row in data["claims"]}
        self.assertEqual(refs[CLAIM]["verification"], "unresolved")
        self.assertEqual(refs["first-hour:restoration"]["verification"], "confirmed")
        self.assertEqual(refs["first-hour:custody"]["verification"], "unresolved")
        self.assertEqual(refs["broken-spire-inquiry:archives"]["verification"], "unresolved")
        self.assertTrue(all(row["origin_period"] is None for row in data["records"]))
        designs = myth_file(ROOT, "proposals")
        self.assertEqual([len(designs[g]) for g in ("creatures","locations","folklore","symbolism")], [6,6,4,9])
        self.assertTrue(all(row["hp"] is row["mp"] is None for row in designs["creatures"]))
        atlas_ids = set(read_json(ROOT / "maps/catalog.json")["features"])
        self.assertFalse(atlas_ids & {row["id"] for row in designs["locations"]})

    def test_claim_provenance_direction_and_scope(self):
        first = Evidence("creature", "record", "first-teller", "record", "supports")
        copied = replace(first, source="second-copy")
        rival = replace(first, source="second-interview", origin="second-teller", kind="testimony")
        other = Evidence("location", "verified-site", "observer", "verified-observation", "supports")
        self.assertEqual(assess_claim("creature", [first, copied, other]), "attested")
        self.assertEqual(assess_claim("creature", [first, rival]), "independent-accounts")
        self.assertEqual(assess_claim("creature", [first, replace(rival, direction="contradicts")]), "unresolved")
        self.assertEqual(assess_claim("location", [first, other]), "confirmed")
        self.assertEqual(assess_claim("prophecy-fulfillment", [first, other]), "unverified")

    def test_persona_disclosure_uses_exact_claim_grant(self):
        claim = "first-hour:restoration"
        self.assertFalse(build_context(ROOT, "duskiel", ("mythology",),
                                       mythology_query={"subject":"first-hour"})["myths"])
        projection = mythology_context(ROOT, "duskiel", viewer="player", subject="first-hour",
                                        grants=(("duskiel", claim),))
        claims = projection["myths"][0]["claims"]
        self.assertEqual([row["id"] for row in claims], [claim])
        self.assertNotIn("source_refs", claims[0])
        self.assertFalse(mythology_context(ROOT, "venom", viewer="player", subject="first-hour",
                                            grants=(("duskiel", claim),))["myths"])
        self.assertFalse(mythology_context(ROOT, "duskiel", subject="oar-bride", review=True)["designs"])
        gm = mythology_context(ROOT, "duskiel", viewer="gm", subject="oar-bride", review=True)
        self.assertEqual(gm["designs"][0]["status"], "prospective")

    def test_actual_play_and_duplicate_discovery(self):
        receipt = self.receipt()
        settings = dict(authorized_play=True, observed=True, known_claim=True,
                        verified_claim=CLAIM, verified_sources=(OWNER,))
        self.assertEqual(stage_discovery(receipt, **settings), receipt)
        for fault in ({"authorized_play":False}, {"verified_claim":"other"}, {"verified_sources":()}):
            with self.assertRaises(ValidationError):
                stage_discovery(receipt, **(settings | fault))
        with self.assertRaisesRegex(ValidationError, "duplicate"):
            stage_discovery(replace(receipt,event_id="another",change_id="other",sequence=2),
                            previous=(receipt,), **settings)

    def receipt(self):
        return Discovery("myth-claim-fixture", CLAIM, "ancient-dragon-temple", "duskiel",
                         "duskiel", OWNER, "myth-fixture-delta", (OWNER,), "gm-restricted", (862,117,"21:00"), 1)

    def test_shared_event_snapshot_replay_and_disclosure(self):
        receipt = self.receipt()
        base = read_json(ROOT / "state/events/registry.json")["events"][0]
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("index.json","state/checkpoint.json","state/events/schema.json",
                         "state/relationships/registry.json","state/characters/access.json",OWNER):
                (root/name).parent.mkdir(parents=True,exist_ok=True)
                copyfile(ROOT / ("archive/checkpoints/year862-day117.json" if name == "state/checkpoint.json" else name), root / name)
            change = dict(owner_path=OWNER,domain="discovery",claim_id=receipt.change_id,
                          before_sha256=sha256(b"previous fixture").hexdigest(),
                          after_sha256=sha256((root/OWNER).read_bytes()).hexdigest())
            event = base | dict(event_id=receipt.event_id,event_type="discovery",originating_system="discovery",
                                actor_ids=["duskiel"],affected_entity_ids=["ancient-dragon-temple"],
                                public_persona_id="duskiel",visibility="gm-restricted",reconciliation_status="staged",
                                chronological_sequence=1,session_id="fixture",source_refs=[OWNER],state_changes=[change])

            def old(path):
                return b"previous fixture" if path == OWNER else (root/path).read_bytes()

            baseline = {"schema_version":1,"events":[]}
            registry = {"schema_version":1,"events":[event]}
            self.assertEqual(reconcile_discovery(root,receipt,registry,previous=baseline,old_file=old), receipt)
            with self.assertRaisesRegex(ValidationError, "stale"):
                reconcile_discovery(root,receipt,registry,previous=baseline,old_file=lambda p:(root/p).read_bytes())
            with self.assertRaisesRegex(ValidationError, "one new"):
                reconcile_discovery(root,receipt,registry,previous=registry,old_file=old)
            earlier = registry | {"events":[event | {"campaign_day":116}]}
            with self.assertRaisesRegex(ValidationError, "historical gameplay"):
                reconcile_discovery(root,receipt,earlier,previous=baseline,old_file=old)

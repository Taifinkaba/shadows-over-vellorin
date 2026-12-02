"""V2.1 acceptance tests for evidence, attachment, privacy and revision integrity."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import worldforge as wf
from scripts.export_chat_map import export_view
from scripts.validate_worldforge_v21 import validate_v21

V21=wf.ACTIVE_EDITION


class WorldforgeV21Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(wf,"approved",return_value={}):
            cls.draft=wf.load_atlas(True,edition=V21)
        cls.effective=wf.load_atlas(edition=V21)

    def test_preserve_geometry_and_completeness(self):
        self.assertEqual(validate_v21(wf.load_atlas(True,edition=V21)),{"detailed":3,"partial":27,"schematic":18,"unplaced":3})
        for ident in ("ashvale-estate","briarstone-cottage","aetherion-grand-transit-city"):
            self.assertEqual(self.draft["maps"][ident]["placedFeatureCount"],0)
        city=export_view(self.draft,"aetherion-grand-transit-city")
        self.assertEqual(len(city["features"]),7)
        self.assertTrue(all(not f["geometry"] for f in city["features"]))
        self.assertEqual(self.draft["maps"]["dsi-academy"]["relationshipType"],"physical-containment")
        self.assertEqual(self.draft["maps"]["worldroot"]["relationshipType"],"independent-realm")
        self.assertEqual(self.draft["maps"]["tiravel"]["relationshipType"],"calibrated-physical-attachment")
        self.assertEqual(sum(f["geometry"] is not None for f in self.effective["features"].values()),342)
        for key in ("features","routes"):
            self.assertEqual({i:r["geometry"] for i,r in self.draft[key].items()},
                             {i:r["geometry"] for i,r in self.effective[key].items()})

    def test_evidence_and_visit_distinctions(self):
        features=self.draft["features"]
        def props(ident):
            return features[ident]["properties"]
        self.assertEqual(props("first-citadel")["visitStatus"],"historically-visited")
        self.assertEqual(props("tiravel")["visitStatus"],"historically-visited")
        self.assertEqual(props("verdant-refuge")["visitStatus"],"known-remotely")
        self.assertEqual(props("ivory-expanse")["discoveryStatus"],"partially-explored")
        self.assertEqual(props("sevenfold-haven")["visitStatus"],"never-visited")
        self.assertEqual(props("dunmere")["existenceStatus"],"historical-design")
        self.assertEqual(props("dunmere")["discoveryStatus"],"unverified")
        self.assertEqual(props("ashvale-grand-arena")["visitStatus"],"currently-occupied")
        self.assertEqual(props("first-citadel")["placementStatus"],"proposed")
        for ident in ("tiravel","first-citadel","eastrun","dunmere"):
            self.assertTrue(props(ident)["discoveryEvidence"])

    def test_partial_attachment_approvals(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"approvals").mkdir()
            (root/"catalog.json").write_bytes((wf.MAPS/"catalog.json").read_bytes())
            stamp={k:self.draft["checkpoint"][k] for k in ("date","time","location","status")}
            record=dict(proposalId=V21,revision=self.draft["revision"],status="approved",
                        groups=["regional","holdings","worldroot","realms","celestial"],
                        approvalRef="Temporary test decision",checkpoint=stamp)
            path=root/"approvals/fixture.json"
            with patch.object(wf,"MAPS",root):
                path.write_text(json.dumps(record))
                local=wf.load_atlas(edition=V21)
                self.assertEqual(local["maps"]["tiravel"]["geographyApprovalStatus"],"approved-design")
                self.assertEqual(local["maps"]["tiravel"]["parentAttachmentStatus"],"unapproved")
                self.assertNotIn("anchor",local["maps"]["tiravel"])
                self.assertIsNone(local["features"]["tiravel"]["geometry"])
                self.assertEqual(local["maps"]["therons-commercial-estate"]["parentAttachmentStatus"],"unmeasured")
                self.assertIsNone(local["maps"]["worldroot"]["scale"])
                self.assertIsNone(local["maps"]["eternal-barrier"]["scale"])
                for group in ("borders","transport","terrain","settlements"):
                    altered=dict(record,groups=[*record["groups"],group])
                    path.write_text(json.dumps(altered))
                    with self.assertRaisesRegex(ValueError,"requires approval"):
                        wf.load_atlas(edition=V21)
                record["groups"].append("landmass")
                path.write_text(json.dumps(record))
                attached=wf.load_atlas(edition=V21)
                tiravel=attached["maps"]["tiravel"]
                self.assertEqual(tiravel["parentAttachmentStatus"],"approved-design")
                ring=attached["features"]["tiravel-local-coast"]["geometry"]["coordinates"][0]
                self.assertEqual([wf.transform(xy,tiravel["anchor"]) for xy in ring],
                                 attached["features"]["tiravel-island"]["geometry"]["coordinates"][0])

    def test_binding_and_planning_are_enforced(self):
        original=wf.revision
        with patch.object(wf,"revision",side_effect=lambda path=wf.PROPOSAL:
                          "0"*64 if str(path).endswith("/maps/catalog.json") else original(path)):
            with self.assertRaisesRegex(ValueError,"approval inputs changed"):
                wf.load_atlas(edition=V21)
        estimate=wf.journey(self.draft,"eastrun","briarfall-crossing")
        self.assertTrue(estimate["planningOnly"])
        self.assertEqual(estimate["routeIds"],["route-eastrun-briarfall"])
        self.assertAlmostEqual(estimate["meters"],12719,places=0)
        self.assertAlmostEqual(estimate["movementSeconds"],11447,places=0)
        self.assertEqual(estimate["legs"][0]["evidence"]["durations"][0]["minimum"],180)
        self.assertFalse(estimate["legs"][0]["accessVerified"])
        current=deepcopy(self.draft)
        current["draft"]=False
        current["maps"]["vellorin"]["scale"]["status"]="approved-design"
        current["routes"]["route-eastrun-briarfall"]["placementStatus"]="approved-design"
        self.assertEqual(wf.journey(current,"eastrun","briarfall-crossing")["status"],"unavailable")
        plan=wf.journey(current,"eastrun","briarfall-crossing",planning=True)
        self.assertEqual(plan["status"],"incomplete")
        self.assertIsNone(plan["seconds"])
        self.assertFalse(plan["legs"][0]["accessVerified"])

    def test_private_and_undiscovered_records_excluded(self):
        data=deepcopy(self.draft)
        hidden="sealed-gm-marker"
        secret_source="private/schematic-ownership.md"
        data["maps"]["private-gm-frame"]={**data["maps"]["vellorin"],"id":"private-gm-frame","visibility":"gm","entityRef":secret_source}
        for ident,visibility,discovery in [(hidden,"gm","unverified"),("undiscovered-patrol","player","undiscovered")]:
            f=deepcopy(data["features"]["eastrun"])
            f["id"]=ident
            f["properties"].update(visibility=visibility,discoveryStatus=discovery,sources=[secret_source],name=ident)
            data["features"][ident]=f
        data["features"]["eastrun"]["properties"]["gmNotes"]="invisible narrative"
        data["features"]["eastrun"]["properties"]["sources"].append(secret_source)
        data["features"]["eastrun"]["properties"]["relatedFeature"]=hidden
        data["features"]["eastrun"]["properties"]["note"]="Editorial mention of sealed-gm-marker"
        data["gateways"]["restricted-gateway-fixture"]={**data["gateways"]["aetherion--elaris"],
            "id":"restricted-gateway-fixture","status":"restricted"}
        serialized=json.dumps(wf.player_export(data))
        for text in (hidden,secret_source,"private-gm-frame","undiscovered-patrol","restricted-gateway-fixture","invisible narrative"):
            self.assertNotIn(text,serialized)
        self.assertIn('"dunmere"',serialized)
        self.assertIn('"eternal-barrier"',serialized)

    def test_focused_exports_have_current_revision_and_status(self):
        view=export_view(wf.player_export(self.draft),"estate-ownership")
        self.assertEqual(view["revision"],self.draft["revision"])
        self.assertEqual(view["map"]["completenessStatus"],"detailed")
        self.assertEqual(view["checkpoint"]["featureId"],"ashvale-grand-arena")
        effective=export_view(wf.player_export(self.effective),"vellorin-transport")
        self.assertTrue(any(row["geometry"] is not None for row in effective["routes"]))
        self.assertTrue(all(row.get("placementStatus")!="proposed" for row in effective["routes"]))

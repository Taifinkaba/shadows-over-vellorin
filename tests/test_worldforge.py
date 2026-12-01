"""Regression checks for Cartesian maps and read-only travel."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import worldforge as wf


class WorldforgeTests(unittest.TestCase):
    def setUp(self):
        self.data=wf.load_atlas(True)

    def test_cartesian_measurement(self):
        self.assertEqual(wf.distance([0,0],[3,4]),5)
        self.assertEqual(wf.distance([0,0,0],[2,3,6]),7)
        self.assertEqual(wf.route_units({"coordinates":[[0,0],[3,4],[3,10]]}),11)
        self.assertAlmostEqual(wf.straight_line(self.data,"ashvale-estate","eastrun")["miles"],3.97871694,places=3)
        self.assertEqual(wf.leaflet([0,0],850),[850,0])
        self.assertEqual(wf.leaflet([1200,850],850),[0,1200])
        self.assertEqual(wf.transform([5,6],{"parentPoint":[20,30],"localPoint":[1,2],"ratio":2}),[28,38])

    def test_draft_gate_and_direction(self):
        base=wf.load_atlas()
        self.assertIsNone(base["features"]["eastrun"]["geometry"])
        self.assertEqual(wf.journey(base,"ashvale-estate","eastrun")["status"],"unavailable")
        row=wf.journey(self.data,"ashvale-estate","eastrun")
        self.assertGreater(row["meters"],0)
        directional=deepcopy(self.data)
        directional["routes"]={row["legs"][0]["id"]:row["legs"][0]}
        self.assertEqual(wf.journey(directional,"eastrun","ashvale-estate")["status"],"unavailable")
        self.assertIsNone(wf.straight_line(self.data,"aetherion","elaris")["meters"])
        self.assertIsNone(wf.straight_line(self.data,"aethoria","elaris")["meters"])

    def test_gateway_unknown_cost_and_mixed_itinerary(self):
        base=wf.load_atlas()
        result=wf.journey(base,"elaris","aetherion",optimize="mana")
        self.assertEqual(result["status"],"incomplete")
        self.assertIsNone(result["seconds"])
        self.assertIsNone(result["mana"])
        self.assertEqual(wf.journey(base,"worldroot","hollow-veil-boundary")["status"],"unavailable")
        data=deepcopy(self.data)
        data["gateways"]["fictional-test-link"]={**data["gateways"]["aetherion--elaris"],
            "id":"fictional-test-link","origin":"eastrun","destination":"aetherion"}
        result=wf.journey(data,"ashvale-estate","elaris")
        self.assertEqual(len(result["legs"]),3)
        self.assertFalse(result["legs"][0]["transition"])
        self.assertIsNone(result["meters"])

    def test_fastest_differs_from_shortest(self):
        data=deepcopy(self.data)
        short="route-ashvale-eastrun"
        original=data["routes"][short]
        original["terrainMultiplier"]=4
        alternative=deepcopy(original)
        alternative.update(id="alternate",terrainMultiplier=1)
        alternative["geometry"]["coordinates"].insert(1,[615,416])
        data["routes"]["alternate"]=alternative
        self.assertEqual(wf.journey(data,"ashvale-estate","eastrun")["legs"][0]["id"],short)
        self.assertEqual(wf.journey(data,"ashvale-estate","eastrun",optimize="time")["legs"][0]["id"],"alternate")
        original["status"]="locked"
        self.assertEqual(wf.journey(data,"ashvale-estate","eastrun")["legs"][0]["id"],"alternate")
        self.assertEqual(wf.journey(data,"ashvale-estate","eastrun",mode="wyvern")["status"],"unavailable")
        data["profiles"]["walking"]["draftSpeedKph"]=None
        self.assertIsNone(wf.journey(data,"ashvale-estate","eastrun")["seconds"])
        data["maps"]["vellorin"]["scale"]=None
        self.assertIsNone(wf.journey(data,"ashvale-estate","eastrun")["meters"])

    def test_export_physically_excludes_restricted_network(self):
        data=deepcopy(self.data)
        hidden=deepcopy(data["features"]["aetherion"])
        hidden.update(id="test-secret")
        hidden["properties"].update(name="Restricted test marker",visibility="gm")
        data["features"][hidden["id"]]=hidden
        data["gateways"]["restricted"]={**data["gateways"]["aetherion--elaris"],"destination":hidden["id"]}
        raw=json.dumps(wf.player_export(data))
        self.assertNotIn("test-secret",raw)
        self.assertNotIn("Restricted test marker",raw)
        self.assertNotIn('"restricted"',raw)

    def test_revision_bound_approval(self):
        catalog=wf.read(wf.MAPS/"catalog.json")
        proposal=wf.read(wf.PROPOSAL)
        row={"status":"approved","proposalId":proposal["id"],"revision":"0"*64,"groups":["landmass"],
             "approvalRef":"Test decision","checkpoint":{key:"test" for key in ("date","time","location","status")}}
        with TemporaryDirectory() as temporary:
            maps=Path(temporary); (maps/"approvals").mkdir()
            path=maps/"approvals/test.json"
            path.write_text(json.dumps(row))
            with patch.object(wf,"MAPS",maps):
                with self.assertRaisesRegex(ValueError,"stale"):
                    wf.approved(catalog,proposal)
                row["revision"]=wf.revision()
                path.write_text(json.dumps(row))
                self.assertEqual(wf.approved(catalog,proposal),{"landmass":"Test decision"})

    def test_geometry_and_render_layers(self):
        from xml.etree import ElementTree as ET
        from scripts.render_maps import LAYERS, render
        from scripts.validate_maps import geometry
        meta=self.data["maps"]["vellorin"]
        for geom in (
            {"type":"Point","coordinates":[-1,100]},
            {"type":"Point","coordinates":[1,100,4]},
            {"type":"Polygon","coordinates":[[[0,0],[4,4],[0,4],[4,0],[0,0]]]},
            {"type":"Polygon","coordinates":[[[0,0],[4,0],[4,4],[0,4]]]},
        ):
            with self.subTest(geometry=geom),self.assertRaises(ValueError):
                geometry(geom,meta)
        text=render(self.data,"vellorin")
        self.assertEqual(text,render(self.data,"vellorin"))
        tree=ET.fromstring(text)
        ids={node.get("id"):node for node in tree.iter()}
        self.assertTrue(set(LAYERS)<=ids.keys())
        self.assertIn("f-caelthorne",ids)
        self.assertIn("route-route-ashvale-eastrun",ids)
        self.assertEqual(ids["route-route-ashvale-eastrun"].get("stroke-dasharray"),"5 4")
        marker=list(ids["f-caelthorne"])[1]
        self.assertEqual((marker.get("cx"),marker.get("cy")),("524","401"))
        self.assertNotIn("f-caelthorne",render(wf.load_atlas(),"vellorin"))

    def test_validation_rejects_bad_owners_endpoints_and_cycles(self):
        from scripts import validate_maps
        source=wf.MAPS/"catalog.json"

        def check(mutate, message):
            damaged=deepcopy(wf.read(source))
            mutate(damaged)
            original=wf.read

            def read(path):
                return deepcopy(damaged) if path==source else original(path)

            with patch.object(wf,"read",read),patch.object(validate_maps,"read",read):
                with self.assertRaisesRegex(ValueError,message):
                    validate_maps.validate()

        check(lambda d:d["maps"]["vellorin"].update(parent="valedorn"),"hierarchy cycle")
        check(lambda d:d["features"]["caelthorne"]["properties"].update(entityRef="invalid.md"),"entity link")
        check(lambda d:d["gateways"]["aetherion--elaris"].update(destination="absent"),"Missing endpoint")

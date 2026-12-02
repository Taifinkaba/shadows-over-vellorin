from itertools import combinations
import json
import re
import unittest
from xml.etree import ElementTree as ET

from jsonschema import Draft202012Validator

from scripts.cartography import MAPS, OUTPUT, SPEC, THEMES, atlas, chat_presentation, label_layout, scene, svg


def luminance(color):
    values = [int(color[i:i+2],16)/255 for i in (1,3,5)]
    linear = [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values]
    return sum(a*b for a,b in zip(linear,(.2126,.7152,.0722)))


class CartographyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=atlas()

    def test_spec_and_dark_theme_contrast(self):
        schema=json.loads((MAPS/"cartography/design-system.schema.json").read_text())
        Draft202012Validator(schema).validate(SPEC)
        self.assertEqual(SPEC["defaultTheme"],"royal")
        self.assertEqual(len(set(SPEC["kingdoms"].values())),7)
        self.assertEqual(SPEC["layers"][-2:],["labels","checkpoint"])
        self.assertTrue(SPEC["symbolByFeature"].keys()<=self.data["features"].keys())
        self.assertTrue(set(SPEC["symbolByFeature"].values())<=SPEC["symbols"].keys())
        self.assertTrue(SPEC["terrainByFeature"].keys()<=self.data["features"].keys())
        for theme in THEMES.values():
            pair=sorted(luminance(theme[k]) for k in ("ink","paper"))
            self.assertGreaterEqual((pair[1]+.05)/(pair[0]+.05),4.5)

    def test_scene_preserves_every_public_anchor_and_route(self):
        for mid in self.data["maps"]:
            plate=scene(self.data,mid)
            expected={f["id"]:f["geometry"] for f in self.data["features"].values()
                      if f["geometry"] and f["properties"]["mapId"]==mid}
            self.assertEqual(expected,{r["id"]:r["geometry"] for r in plate["features"]})
            for route in plate["routes"]:
                self.assertEqual(route,self.data["routes"][route["id"]])
            self.assertTrue(all(f["style"]["symbol"] in SPEC["symbols"] for f in plate["features"]))
        self.assertFalse(scene(self.data,"aetherion-grand-transit-city")["features"])

    def test_labels_fit_and_ashvale_destinations_are_distinct(self):
        expected={"caelthorne","eastrun","briarfall-crossing","greyhaven-mill"}
        for width in (360,600,1024,1920):
            for crop in (None,SPEC["crop"]):
                plate=scene(self.data,"vellorin",width=width,crop=crop)
                rows=plate["labels"]
                for item in rows:
                    x,y,r,b=item["box"]
                    self.assertTrue(0<=x<r<=width and 0<=y<b<=plate["height"])
                    self.assertGreaterEqual(item["size"],12)
                for a,b in combinations((i["box"] for i in rows),2):
                    self.assertFalse(a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3])
                if crop:
                    ids={row["id"] for row in rows}
                    self.assertTrue(expected<=ids)
                    if width>=1024:
                        self.assertTrue({"therons-commercial-estate","ashvale-lodge","ashvale-estate","greyhaven-valley"}<=ids)

    def test_selected_priority_fallback_and_kingdom(self):
        picked=scene(self.data,"vellorin",width=360,crop=SPEC["crop"],selected="eastrun")
        self.assertEqual(picked["labels"][0]["id"],"eastrun")
        edge=label_layout([{"id":"edge","text":"Long location name here","anchor":[195,12],"priority":100}],200,130)
        self.assertEqual(edge[0]["id"],"edge")
        self.assertGreater(len(edge[0]["lines"]),1)
        sovereign=scene(self.data,"vellorin","sovereign")
        self.assertTrue({"valedorn","rivermere-league"}<={row["id"] for row in sovereign["labels"]})
        natural=scene(self.data,"vellorin","natural",1920)
        self.assertTrue(any(0<abs(row["angle"])<=24 for row in natural["labels"]))

    def test_svg_chat_and_generated_symbols_agree(self):
        a=scene(self.data,"vellorin",width=600)
        export=chat_presentation(self.data,"vellorin",width=600)
        self.assertEqual(a["labels"],export["labels"])
        self.assertEqual(a["theme"],export["theme"])
        self.assertEqual(a["revision"],export["geographyRevision"])
        self.assertEqual(a,scene(self.data,"vellorin",width=600))
        body=svg(self.data,a)
        root=ET.fromstring(body)
        ids=[node.attrib["id"] for node in root.iter() if "id" in node.attrib]
        self.assertEqual(len(ids),len(set(ids)))
        for reference in re.findall(r'(?:href="#|url\(#)([^"\)]+)',body):
            self.assertIn(reference,ids)
        self.assertIn("Uncalibrated",svg(self.data,scene(self.data,"worldroot")))

    def test_generated_map_assets_exist_and_match_manifest(self):
        entries=json.loads((OUTPUT/"asset-index.json").read_text())
        self.assertEqual({item["mapId"] for item in entries},set(self.data["maps"]))
        for entry in entries:
            root=ET.parse(OUTPUT/entry["svg"]).getroot()
            self.assertEqual(int(root.attrib["width"]),entry["width"])
            self.assertEqual(int(root.attrib["height"]),entry["height"])
            with (OUTPUT/entry["png"]).open("rb") as stream:
                self.assertEqual(stream.read(8),b"\x89PNG\r\n\x1a\n")

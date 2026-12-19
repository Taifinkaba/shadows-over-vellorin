"""Initial v2 review guardrails alongside the preserved v1 tests."""
from collections import Counter
from pathlib import Path
import unittest
from snapshot_helpers import current_scene
from xml.etree import ElementTree as ET

from shapely.geometry import shape

from scripts import worldforge as wf
from scripts.export_chat_map import map_export
from scripts.reconcile_worldforge import ACRE, build
from scripts.render_maps import suite
from scripts.validate_maps import validate

V2="year860-worldforge-v2"


class WorldforgeV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.draft=wf.load_atlas(True,edition=V2)
        cls.baseline=wf.load_atlas(True)
        cls.safe=wf.player_export(cls.draft)

    def geometry(self,ident):
        return self.draft["features"][ident]["geometry"]

    def test_full_validation_and_deterministic_proposal(self):
        self.assertIn("51 map frames",validate(V2))
        self.assertEqual(build(),wf.read(wf.V2))
        svg=suite(V2)["compare-vellorin"]
        self.assertEqual(svg,suite(V2)["compare-vellorin"])
        ids=Counter(el.get("id") for el in ET.fromstring(svg).iter() if el.get("id"))
        self.assertEqual(max(ids.values()),1)

    def test_island_scale_and_ownership(self):
        self.assertTrue(shape(self.geometry("tiravel")).disjoint(shape(self.geometry("vellorin"))))
        self.assertEqual(self.draft["maps"]["vellorin"]["knownRegionBounds"],[1200,850])
        self.assertEqual(self.draft["maps"]["vellorin"]["scale"]["metersPerUnit"],1000)
        self.assertAlmostEqual(shape(self.geometry("commercial-estate-boundary")).area/ACRE,280)
        self.assertGreater(shape(self.geometry("estate-expansion")).area,0)
        self.assertEqual(self.draft["features"]["estate-expansion"]["properties"]["ownershipStatus"],"proposed-acquisition")
        self.assertAlmostEqual(wf.route_units(self.geometry("evergreen-trail")),2400,places=1)

    def test_historical_and_design_travel_separation(self):
        r=self.draft["routes"]["route-eastrun-briarfall"]
        self.assertEqual(r["evidence"]["durations"][0]["minimum"],180)
        self.assertFalse(r["bidirectional"])
        journey=wf.journey(self.draft,"eastrun","briarfall-crossing")
        self.assertAlmostEqual(journey["meters"],12719,places=0)
        self.assertNotIn("draft-caelthorne-blackthorn",self.draft["routes"])
        stable=wf.load_atlas(edition=V2)
        self.assertEqual(wf.journey(stable,"eastrun","briarfall-crossing")["status"],"unavailable")
        passage=wf.journey(stable,"aetherion","elaris")
        self.assertIsNone(passage["seconds"])
        self.assertTrue(passage["requirements"])
        self.assertEqual(wf.journey(stable,"worldroot","hollow-veil-boundary")["status"],"unavailable")

    def test_independent_insets_and_schematic_engineering(self):
        self.assertEqual(self.draft["maps"]["dsi-academy"]["parent"],"greyhaven-valley")
        self.assertEqual(self.draft["maps"]["dragon-friendship-retreat"]["parent"],"therons-commercial-estate")
        self.assertIsNone(wf.straight_line(self.draft,"worldroot","upper-currents")["meters"])
        self.assertGreater(self.geometry("vertical-upper-currents")["coordinates"][2],800)
        barrier=map_export(self.safe,"eternal-barrier")
        counts=Counter(f["engineeringGroup"] for f in barrier["features"] if "engineeringGroup" in f)
        self.assertEqual(counts,{"primary":6,"secondary":12,"outer":24})
        self.assertNotIn("dawnforge",{f["id"] for f in barrier["features"]})
        self.assertIn("silent-convergence",{r["origin"] for r in barrier["connections"]})
        arena=map_export(self.safe,"ashvale-grand-arena")
        self.assertEqual(sum(f.get("engineeringGroup")=="phase-vi-test" for f in arena["features"]),2)

    def test_revisions_dependencies_and_chat_exports(self):
        _,proposal=wf.edition_inputs(V2)
        with self.assertRaisesRegex(ValueError,"requires approval"):
            wf.check_dependencies(proposal,{"transport","landmass"})
        wf.check_dependencies(proposal,{"transport","settlements","landmass","celestial"})
        self.assertNotEqual(self.draft["revision"],self.baseline["revision"])
        estate=map_export(self.safe,"therons-commercial-estate")
        file=Path(wf.MAPS/"exports/chat"/V2/"therons-commercial-estate-draft.json")
        historical = wf.read(file)
        self.assertEqual(historical.pop("checkpoint")["featureId"], "ashvale-grand-arena")
        self.assertIsNone(estate.pop("checkpoint"))
        self.assertEqual(historical, estate)
        self.assertEqual(self.draft["checkpoint"]["time"], current_scene(wf.ROOT)["time"])
        self.assertEqual(self.draft["checkpoint"]["location"], current_scene(wf.ROOT)["location"])
        feature = self.draft["checkpoint"]["featureId"]
        if feature is not None:
            self.assertIn(feature, self.draft["features"])
        self.assertNotIn("unmaking-presence",{f["id"] for f in map_export(self.safe,"celestial-frontier")["features"]})

"""Profile, source precedence and player-publication regressions."""
from copy import deepcopy
from pathlib import Path
import json
import unittest

from scripts.character_context import ROOT, STORE, art_manifest, directory, get_context, local_context, read_sheet
from scripts.character_audit import audit
from scripts.validate import ValidationError, read_json
from scripts.validate_characters import validate_profile, validate_vlcs
from scripts.campaign_context import permits_ability, read_capabilities

STAMP = ("Year 862 Day 117", "21:00", "Hollow Exchange, Caelthorne", "ENDED")


class LivingCharacterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = directory(ROOT)
        cls.people = {p["id"]:p for p in cls.data["people"]}
        cls.index = {i["id"]:i for i in read_json(ROOT/"index.json")["entries"]}
        cls.schema = read_json(ROOT/STORE/"profile.schema.json")

    def sheet(self, ident):
        return read_sheet(ROOT/self.index[ident]["path"])

    def test_crossroads_language_equipment_and_abilities(self):
        fenn=self.sheet("fenn-quickwhistle")
        self.assertEqual(fenn["sex"],"male")
        self.assertEqual(fenn["living_profile"]["sections"]["identity"]["pronouns"]["value"],"he/him")
        veyla=self.sheet("veyla-thornroot")
        self.assertIn("Longsword 1d8+3",veyla["equipment"])
        self.assertTrue(veyla["abilities"])
        iselle=self.sheet("iselle-moonbrook")
        names=[x["id"] for x in iselle["living_profile"]["sections"]["magic"]["abilities"]["value"]]
        self.assertEqual(names,["water-bolt","water-bind","ripple-shield","water-purification"])
        self.assertIn("Exclusive owner",self.people["elira-dawnpetal"]["sections"]["economics"][0])

    def test_provisional_profiles_do_not_override_owner_stats(self):
        for ident in ("rhovan-ashfang","morga-ironroot","sylvara-emberveil"):
            s=self.sheet(ident)
            self.assertIsNone(s["defense"])
            self.assertIsNone(s["str"])
            self.assertGreater(s["equipped_defense"],0)
            claims=s["living_profile"]["sections"]
            self.assertEqual(claims["combat"]["str"]["evidence"],"session-reference")
            self.assertTrue(all(ability["certification"]=="unverified" for ability in claims["magic"]["abilities"]["value"]))

    def test_private_identity_and_profile_fields_are_not_serialized(self):
        payload=json.dumps(self.data)
        for restricted in ("theron-ashvale","historical-blackscale","bra_size","underbust","personal_cash","pending-veyla-thornroot"):
            self.assertNotIn(restricted,payload)
        with self.assertRaises(ValueError):
            get_context(ROOT,"theron-ashvale")
        self.assertNotIn("vespera-amberveil",self.people)
        self.assertIn("lady-vespara",self.people)
        self.assertEqual(len([p for p in self.people.values() if "copper-serpents" in p["factions"]]),5)

    def test_vlrs_registry_and_temporary_company_roles(self):
        self.assertIn("ambitions",self.people["elira-dawnpetal"]["sections"]["social"])
        self.assertNotIn("social_profile_ref",self.sheet("elira-dawnpetal"))
        for ident in ("tazari-moonstep","odran-mossback"):
            self.assertNotIn("crossroads-company",self.people[ident]["factions"])

    def test_forms_art_and_proposals_keep_distinct_authority(self):
        forms=read_json(ROOT/STORE/"forms.json")["profiles"]
        self.assertIn("true_form",forms["vaeltharion"]["sections"]["species_details"])
        self.assertEqual(forms["aurelith"]["sections"]["species_details"]["humanoid_form"]["evidence"],"historical")
        self.assertNotIn("humanoid_form",self.people["aurelith"]["sections"]["species_details"])
        self.assertEqual(sum(bool(row["file"]) for row in art_manifest(ROOT)["records"]),42)
        drafts=read_json(ROOT/STORE/"design-queue.json")["proposals"]
        self.assertTrue(all(row["status"]=="proposed-design" for row in drafts))
        validate_vlcs(ROOT,self.index)

    def test_profile_validator_rejects_conflict_and_bad_units(self):
        sheet=self.sheet("veyla-thornroot")
        profile=deepcopy(sheet["living_profile"])
        profile["sections"]["appearance"]["height"]["value"]["unit"]="stone"
        with self.assertRaisesRegex(ValidationError,"invalid height"):
            validate_profile(profile,sheet,"veyla-thornroot",lambda _:None,self.schema)
        profile=deepcopy(sheet["living_profile"])
        with self.assertRaisesRegex(ValidationError,"eligibility"):
            validate_profile(profile,dict(sheet,age=12),"synthetic-minor",lambda _:None,self.schema)
        profile=deepcopy(sheet["living_profile"])
        profile["sections"]["magic"]["abilities"]["value"][0]["activation_cost"]=True
        with self.assertRaisesRegex(ValidationError,"tariff"):
            validate_profile(profile,sheet,"veyla-thornroot",lambda _:None,self.schema)

    def test_checkpoint_control_and_equipment_rules(self):
        state=read_json(ROOT/"state/checkpoint.json")
        self.assertEqual(tuple(state[k] for k in ("date","time","location","status")),STAMP)
        context=local_context(ROOT,"theron-ashvale","combat")
        self.assertEqual(context["combat"]["mp"],7180)
        self.assertNotEqual(context["separate_resources"]["staff_mp"],7180)
        data,_=read_capabilities(ROOT)
        self.assertTrue(permits_ability(data["venom_policy"],"whisperfang-i"))
        self.assertFalse(permits_ability(data["venom_policy"],"direct-personal-spellcasting"))

    def test_audit_is_reproducible_and_ids_unique(self):
        expected=read_json(ROOT/STORE/"completeness.json")
        self.assertEqual(audit(ROOT),expected)
        owners=expected["owners"]
        self.assertEqual(len({row["id"] for row in owners}),len(owners))
        self.assertEqual(expected["summary"]["count_by_type"]["characters"],
                         sum(row["type"]=="characters" for row in self.index.values()))

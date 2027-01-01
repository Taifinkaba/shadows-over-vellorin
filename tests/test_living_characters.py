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

    def test_adopted_profiles_keep_unverified_stats_unknown(self):
        reviews = read_json(ROOT / STORE / "phase-v-combat-review.json")["owners"]
        receipts = read_json(ROOT / "state/progression/day277-migration.json")
        for ident in ("rhovan-ashfang", "morga-ironroot", "sylvara-emberveil"):
            row = next(r for r in receipts if r["character_id"] == ident)
            for field in ("hp", "mp", "defense"):
                self.assertIn(field, reviews[ident]["remaining_unsupported_current_fields"])
                self.assertIsNone(row["proposed"][field])
            self.assertEqual(row["proposed"]["attributes"][0],
                             row["previous"]["attributes"][0] + row["allocation"][0])

    def test_historical_and_estimated_combat_gates(self):
        temp = self.people["tazari-moonstep"]["sections"]
        self.assertIsNone(temp["combat"]["hp_max"]["value"])
        self.assertEqual(temp["historical_combat"]["hp_max"]["value"], 42)
        self.assertEqual(temp["historical_combat"]["reported_defense"]["value"], 17)
        copper = self.people["nyssara-duskveil"]
        self.assertIsNone(copper["rank"])
        self.assertFalse(copper["sections"]["historical_combat"])
        reference = local_context(ROOT, "nyssara-duskveil", "combat")["profile_evidence"]["combat"]
        self.assertEqual(reference["mp_max"]["value"], 155)
        self.assertEqual(reference["rank"]["evidence"], "provisional")

    def test_phase_two_review_and_identity_conflict_remain_qualified(self):
        review = read_json(ROOT / STORE / "phase-ii-design-review.json")
        self.assertEqual(len(review["comparisons"]), 18)
        decisions = {row["entity_id"]: row for row in review["comparisons"]}
        self.assertIn("Reject spotted", decisions["tazari-moonstep"]["disposition"])
        self.assertIsNone(decisions["tazari-moonstep"]["pending_addition"])
        self.assertIn("remain", decisions["lady-vespara"]["disposition"])
        self.assertIn("Charcoal with pale markings",
                      self.people["tazari-moonstep"]["sections"]["appearance"]["fur"]["value"])
        self.assertNotIn("edrin-mossvale", self.index)
        self.assertIn("edrin-mosswell", self.index)
        self.assertIn("harlan-wheatmere", self.index)
        self.assertIn("harlan-wicks", self.index)

    def test_in_mines_mastery_changes_keep_review_provenance(self):
        for ident, key, value in [
            ("garrun-flintbeard", "dungeon exploration", 4), ("fenn-quickwhistle", "mechanisms", 3),
            ("iselle-moonbrook", "mana efficiency", 3), ("elira-dawnpetal", "dungeon exploration", 2),
        ]:
            skills = self.sheet(ident)["living_profile"]["sections"]["skills"]
            self.assertEqual(skills["mastery"]["value"][key], value)
            self.assertEqual(skills["previous_mastery"]["scope"], "historical")
            self.assertIn("changes/chronicles/vlcs-population-enrichment.md", skills["mastery"]["source_refs"])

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

    def test_population_coverage_and_graph_do_not_rewrite_relationships(self):
        metrics = read_json(ROOT / STORE / "phase-ii-metrics.json")
        audit_data = read_json(ROOT / STORE / "completeness.json")
        completion = read_json(ROOT / STORE / "phase-iii-metrics.json")
        self.assertEqual(metrics["after"], completion["before"])
        adoption = read_json(ROOT / STORE / "phase-iv-metrics.json")
        self.assertEqual(completion["after"], adoption["before"])
        population = read_json(ROOT / STORE / "phase-v-metrics.json")
        self.assertEqual(adoption["after"], population["before"])
        current = dict(audit_data["summary"])
        original_art = [row for row in art_manifest(ROOT)["records"]
                        if not row["id"].startswith("phase-vi-") and row["file"]]
        current["shipped_artwork_files"] = len(original_art)
        current["approved_artwork"] = len({row["entity_id"] for row in original_art
                                           if row["approval"] == "approved-reference"})
        owners = {row["id"]: row for row in audit_data["owners"]}
        expected = deepcopy(population["after"])
        if self.sheet("theron-ashvale")["mp"] is None:
            self.assertEqual(owners["theron-ashvale"]["missing"]["combat"], ["mp"])
            self.assertIn("mp", owners["theron-ashvale"]["intentional_unknowns"])
            self.assertFalse(owners["theron-ashvale"]["complete_combat"])
            expected["missing_by_category"]["combat"] += 1
            expected["complete_combat"] -= 1
        for entry in read_json(ROOT / "index.json")["entries"]:
            if entry["type"] != "characters" or "session-vi" not in entry.get("tags", []):
                continue
            owner = owners[entry["id"]]
            self.assertTrue(owner["restricted_fields"])
            self.assertFalse(owner["complete_physical"])
            self.assertFalse(owner["complete_combat"])
            expected["count_by_type"]["characters"] += 1
            expected["count_by_kind"][owner["kind"]] += 1
            for category, gaps in owner["missing"].items():
                expected["missing_by_category"][category] += len(gaps)
        # These five previously complete sheets have unmeasured closing pools at Bellmere.
        for ident in ("garrun-flintbeard", "veyla-thornroot", "fenn-quickwhistle",
                      "iselle-moonbrook", "elira-dawnpetal"):
            self.assertEqual(owners[ident]["missing"]["combat"], ["hp", "mp"])
            self.assertFalse(owners[ident]["complete_combat"])
            expected["missing_by_category"]["combat"] += 2
            expected["complete_combat"] -= 1
        self.assertEqual(expected, current)
        self.assertGreater(metrics["after"]["complete_physical"], metrics["before"]["complete_physical"])
        self.assertIn("current combat assessment not required", owners["harlan-wheatmere"]["not_applicable"])
        self.assertIn("current combat assessment not required", owners["tazari-moonstep"]["not_applicable"])
        self.assertTrue(any(edge["source"] == "borren-thornroot" and edge["target"] == "veyla-thornroot"
                            for edge in self.data["connections"]))
        context = local_context(ROOT, "torran-thornroot", "professional")
        income = context["profile_evidence"]["economics"]["income"]["value"]
        self.assertEqual(income["amount"], 340)
        self.assertIsNone(income["current_balance"])

    def test_forms_art_and_proposals_keep_distinct_authority(self):
        forms=read_json(ROOT/STORE/"forms.json")["profiles"]
        self.assertIn("true_form",forms["vaeltharion"]["sections"]["species_details"])
        self.assertEqual(forms["aurelith"]["sections"]["species_details"]["humanoid_form"]["evidence"],"historical")
        self.assertNotIn("humanoid_form",self.people["aurelith"]["sections"]["species_details"])
        self.assertEqual(sum(bool(row["file"]) for row in art_manifest(ROOT)["records"] if not row["id"].startswith("phase-vi-")),42)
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
        context=local_context(ROOT,"theron-ashvale","combat")
        self.assertEqual(context["combat"]["mp"],state["theron"]["mp"])
        self.assertEqual(context["separate_resources"]["staff_mp"],state["resources"]["staff_mp"])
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

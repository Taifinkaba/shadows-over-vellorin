"""VNIR name derivation, publishing boundaries and synthetic proposals."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.session_bridge import finance_checkpoint
from scripts.character_context import directory, get_context
from scripts.name_registry import (
    apply_exceptions, audit, audit_summary, candidate_names, compare_name, config,
    derive_registry, find_name, index_entries, lexical_frequencies, naming_context,
    naming_row, reviewed_exceptions, scene_ids,
)
from scripts.shared_events import validate_ledger
from scripts.validate import read_json
from scripts.validate_names import validate_naming

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "state/naming"


def example(ident, name, **fields):
    row = naming_row(ident, name, "characters", "fixture", "index.json")
    return row | fields


class NamingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public = derive_registry(ROOT)
        cls.by_id = {r["entity_id"]: r for r in cls.public}
        cls.resources = config(ROOT)
        cls.thresholds = cls.resources["thresholds"]

    def test_registry_derives_stable_ids_and_noncharacter_coverage(self):
        rows = derive_registry(ROOT, public=False)
        index = index_entries(ROOT)
        self.assertEqual({r["entity_id"] for r in rows}, index.keys())
        self.assertEqual(len(rows), len(index))
        for ident in ("ashvale-wagon", "bg-ct-862-105-001", "last-encore", "caelthorne", "crossroads-company"):
            self.assertTrue(next(row["canonical_name"] for row in rows if row["entity_id"] == ident))
        self.assertEqual(len(self.public), validate_naming(ROOT))
        self.assertIsNone(self.by_id["caelthorne"]["given_name"])
        self.assertIsNone(self.by_id["veyla-thornroot"]["cultural_origin_id"])

    def test_duplicate_stable_ids_rejected(self):
        with TemporaryDirectory() as directory:
            fake = Path(directory)
            (fake / "index.json").write_text(json.dumps({"entries": [{"id": "taken"}, {"id": "taken"}]}))
            with self.assertRaisesRegex(ValueError, "duplicate stable entity ID"):
                index_entries(fake)

    def test_alias_exact_similarity_and_pronunciation(self):
        rows = [example("demo-first", "Aérlen Mossbrook", aliases=["Hush"], pronunciation="aɜr"),
                example("demo-other", "Aérlin Mossbrooke")]
        self.assertEqual(find_name(rows, "hush")[0]["entity_id"], "demo-first")
        self.assertEqual(compare_name("Hush", rows, self.thresholds)[0]["severity"], "error")
        findings = compare_name("Aerlen Mossbrook", rows, self.thresholds)
        self.assertTrue(any(row["category"] == "similar" for row in findings))
        phonetic = compare_name("Othername", rows, self.thresholds, pronunciation="aɜr")
        self.assertEqual(phonetic[0]["category"], "pronunciation")
        rows[1]["aliases"] = ["Hush"]
        self.assertEqual(audit(rows, self.thresholds)["alias_collisions"]["hush"], ["demo-first", "demo-other"])
        self.assertEqual(len(find_name(self.public, "Flint")), 2)

    def test_scene_and_repeated_name_signals(self):
        a = example("a", "Arel Tovesh")
        b = example("b", "Arel Toveth")
        findings = compare_name(a["canonical_name"], [b], self.thresholds, local={"b"})
        self.assertEqual(findings[0]["severity"], "strong-warning")
        remote = compare_name("Verrin Árel", [b], self.thresholds, given_name="Árel")
        self.assertEqual([(hit["category"], hit["severity"]) for hit in remote],
                         [("shared-given-name", "warning")])
        self.assertEqual(compare_name("Arel Toveth", [b], self.thresholds, excluding="b"), [])
        frequencies = lexical_frequencies([a, b], self.thresholds)
        self.assertEqual(frequencies["given_name_proxies"]["arel"], 2)
        self.assertEqual(frequencies["prefixes"]["tove"], 2)
        self.assertEqual(frequencies["suffixes"]["veth"], 1)
        catalog = directory(ROOT)
        self.assertIn("garrun-flintbeard", scene_ids(catalog, party="crossroads-company"))
        self.assertIn("veyla-thornroot", scene_ids(catalog, recent=["veyla-thornroot"]))
        self.assertTrue(scene_ids(catalog, location="Caelthorne"))

    def test_observer_safe_projection_and_existing_persona_owners(self):
        encoded = json.dumps(self.public)
        self.assertNotIn("theron-ashvale", encoded)
        self.assertNotIn("Blackscale", encoded)
        for persona in ("duskiel", "venom"):
            row = get_context(ROOT, persona, "naming")
            self.assertEqual(row["entity_id"], persona)
            self.assertEqual(row["aliases"], [])
            self.assertEqual(row["confirmed_family_refs"], [])
        self.assertEqual(get_context(ROOT, "Veyla Thornroot", "compact")["id"], "veyla-thornroot")
        self.assertTrue(naming_context(ROOT, faction="crossroads-company")["scene_names"])
        self.assertEqual(compare_name("Duskiel", self.public, self.thresholds)[0]["category"], "persona-collision")

    def test_kinship_is_evidence_and_distinctions_are_scoped(self):
        self.assertIn("borren-thornroot", self.by_id["veyla-thornroot"]["confirmed_family_refs"])
        self.assertNotIn("elyrian-voss", self.by_id["darric-voss"]["confirmed_family_refs"])
        exceptions = reviewed_exceptions(ROOT, self.public)
        self.assertTrue(any(e["entity_ids"] == ["bramble", "bramble-crossroads"] for e in exceptions))
        hits = [{"entity_id": "elira-dawnfield", "severity": "warning"},
                {"entity_id": "example", "severity": "warning"}]
        apply_exceptions(hits, exceptions, "elira-dawnpetal")
        self.assertEqual([h["severity"] for h in hits], ["approved-exception", "warning"])
        legacy = read_json(ROOT / "state/identity-reviews.json")["reviews"]
        self.assertTrue(any(r["status"] == "candidate-unverified" and "edrin-mosswell" in r["entity_ids"] for r in legacy))
        self.assertTrue(any(set(r["entity_ids"]) == {"lady-vespara", "vespera-amberveil"}
                            and r["status"] == "distinct-records" for r in legacy))

    def test_vetted_resources_and_repeatable_candidate_output(self):
        self.assertEqual(len(self.resources["packs"]), 22)
        before = (ROOT / "index.json").read_bytes()
        a = candidate_names(self.public, self.resources, seed=42, count=4, structure="place-name", entity_type="locations")
        b = candidate_names(self.public, self.resources, seed=42, count=4, structure="place-name", entity_type="locations")
        self.assertEqual(a, b)
        self.assertEqual(len(a), 4)
        self.assertEqual(len({item["name"] for item in a}), 4)
        self.assertEqual((ROOT / "index.json").read_bytes(), before)
        with self.assertRaisesRegex(ValueError, "reviewed, same-tradition"):
            candidate_names(self.public, self.resources, pack="east-asian", structure="family-given")
        supplied = candidate_names([], self.resources, count=1, pack="east-asian", structure="family-given",
                                   vetted_given=["Syntheticgiven"], vetted_family=["Syntheticfamily"], seed=2)
        self.assertEqual(supplied[0]["name"], "Syntheticfamily Syntheticgiven")

    def test_full_audit_reproducible_and_no_gameplay_effects(self):
        published = read_json(STORE / "frequency-audit.json")
        self.assertEqual(audit_summary(ROOT, published["reviewed_base_revision"]), published)
        self.assertEqual(published["unresolved_identity_reviews"], 3)
        self.assertEqual(validate_ledger(ROOT, committed=True)["events"][0]["reconciliation_status"], "historical-reference")
        state = read_json(ROOT / "state/checkpoint.json")
        self.assertEqual(finance_checkpoint(ROOT, state)["date"],
                         read_json(ROOT / "state/finance-ledger.json")["as_of"]["date"])
        self.assertGreaterEqual(read_json(ROOT / "state/finance-ledger.json")["endpoint"]["total_cp"], 0)
        artwork = read_json(ROOT / "state/characters/artwork.json")["records"]
        self.assertEqual(sum(row["approval"] == "approved-reference" for row in artwork), 216)

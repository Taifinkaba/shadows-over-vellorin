"""Artwork review, authoritative adoption and public identity boundaries."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from scripts.character_artwork import CANDIDATE, validate_artwork_adoption
from scripts.character_context import art_manifest, directory, get_context
from scripts.validate import read_json, repository_file, require
from scripts.validate_characters import validate_vlcs

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "state/characters"


class ArtworkCandidateTests(unittest.TestCase):
    def test_review_ledger_and_image_metadata(self):
        records = {r["id"]: r for r in read_json(ROOT / "index.json")["entries"]}
        validate_vlcs(ROOT, records)
        production = read_json(STORE / "phase-vi-production.json")
        ledger = read_json(STORE / "phase-vii-artwork-review.json")
        manifest = {row["id"]: row for row in art_manifest(ROOT)["records"]}
        self.assertEqual(len(ledger["reviews"]), production["summary"]["accepted_candidates"])
        self.assertEqual(len(ledger["restricted"]), production["summary"]["queue_dispositions"]["publication-restricted"])
        bruno = manifest["phase-vi-bruno-thornroot-primary"]
        self.assertIn("working ox", bruno["notes"])
        self.assertIn("working ox", (ROOT / records["bruno-thornroot"]["path"]).read_text())
        self.assertEqual(bruno["approval"], "approved-reference")
        self.assertEqual(manifest["phase-vi-aurelith-true-form"]["form"], "true-form")
        self.assertIn("aurelith", ledger["dragon_person_forms"])
        self.assertFalse(any(row["form"] == "humanoid-form" and row["public"] for row in manifest.values()))

    def test_missing_review_or_unchanged_correction_cannot_be_approved(self):
        production = read_json(STORE / "phase-vi-production.json")
        ledger = read_json(STORE / "phase-vii-artwork-review.json")
        manifest = art_manifest(ROOT)["records"]
        veyla = "phase-vi-veyla-thornroot-primary"
        invalid = deepcopy(ledger)
        invalid["reviews"].pop(veyla)
        with self.assertRaisesRegex(ValueError, "each original candidate"):
            validate_artwork_adoption(ROOT, manifest, production, invalid, repository_file, require)
        invalid = deepcopy(ledger)
        review = invalid["reviews"][veyla]
        review["correction"]["prior_sha256"] = review["reviewed_sha256"]
        with self.assertRaisesRegex(ValueError, "replacement image"):
            validate_artwork_adoption(ROOT, manifest, production, invalid, repository_file, require)

    def test_original_approved_artwork_is_preserved(self):
        fixture = read_json(ROOT / "tests/fixtures/vlcs-finalization-authority-revisions.json")
        self.assertEqual(len(fixture["approved_artwork_sha256"]), 27)
        for file, digest in fixture["approved_artwork_sha256"].items():
            self.assertEqual(sha256((ROOT / file).read_bytes()).hexdigest(), digest, file)

    def test_separate_review_view_preserves_default_and_private_context(self):
        public = {row["id"]: row for row in directory(ROOT)["people"]}
        catalog = directory(ROOT, include_candidates=True)
        review = {row["id"]: row for row in catalog["people"]}
        veyla = "veyla-thornroot"
        pending = "seraphyra-eternal-question"
        self.assertEqual(public[veyla]["artwork"][0]["approval"], "approved-reference")
        self.assertTrue(review[veyla]["artwork"][0]["corrected"])
        self.assertEqual(public[pending]["artwork"], [])
        self.assertEqual(review[pending]["artwork"][0]["approval"], CANDIDATE)
        self.assertTrue(any(row["status"] == "duplicate" for row in catalog["closed_artwork_reviews"]))
        self.assertNotIn("theron-ashvale", review)
        self.assertEqual([item["id"] for item in public["duskiel"]["artwork"]], ["phase-vi-duskiel-bard"])
        self.assertEqual(public["duskiel"]["artwork"][0]["approval"], "approved-reference")
        approved = get_context(ROOT, veyla, "artwork")["approved_artwork_files"]
        self.assertEqual(approved[0]["id"], public[veyla]["artwork"][0]["id"])
        self.assertTrue((ROOT / approved[0]["file"]).is_file())

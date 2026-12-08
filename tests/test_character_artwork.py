"""Artwork candidates are decoded and explicitly opt-in."""
from pathlib import Path
import unittest

from scripts.character_artwork import CANDIDATE
from scripts.character_context import art_manifest, directory, get_context
from scripts.validate import read_json
from scripts.validate_characters import validate_vlcs

ROOT = Path(__file__).resolve().parents[1]


class ArtworkCandidateTests(unittest.TestCase):
    def test_review_ledger_and_image_metadata(self):
        records = {r["id"]: r for r in read_json(ROOT / "index.json")["entries"]}
        validate_vlcs(ROOT, records)
        ledger = read_json(ROOT / "state/characters/phase-vi-production.json")
        manifest = art_manifest(ROOT)["records"]
        candidates = [r for r in manifest if r["approval"] == CANDIDATE]
        self.assertGreater(len(candidates), 0)
        self.assertEqual(len(candidates), ledger["summary"]["accepted_candidates"])
        self.assertEqual(sum(r["approval"] == "approved-reference" for r in manifest), 26)
        for row in candidates:
            self.assertEqual(ledger["owners"][row["entity_id"]]["candidate_artwork"], row["id"])
            self.assertEqual(ledger["owners"][row["entity_id"]]["approval_status"], "awaiting-player-approval")

    def test_separate_review_view_preserves_default_and_private_context(self):
        public = {row["id"]: row for row in directory(ROOT)["people"]}
        review = {row["id"]: row for row in directory(ROOT, include_candidates=True)["people"]}
        veyla = "veyla-thornroot"
        self.assertEqual(public[veyla]["artwork"], [])
        self.assertEqual(review[veyla]["artwork"][0]["approval"], CANDIDATE)
        self.assertNotIn("theron-ashvale", review)
        self.assertEqual(get_context(ROOT, veyla, "artwork")["approved_artwork_files"], [])
        bren = get_context(ROOT, "bren", "artwork")["approved_artwork_files"]
        self.assertTrue(bren)
        self.assertTrue(all((ROOT / item["file"]).is_file() for item in bren))

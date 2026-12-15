from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from scripts.campaign_context import build_context
from scripts.magic_education import (ReadingGrant, education_context, historical_grimoires, license_review,
                                     reading_review, reconcile_education, stage_education, validate_education)
from scripts.validate import ValidationError, read_json

ROOT = Path(__file__).resolve().parents[1]
STAMP = {"year": 862, "day": 117, "time": "21:00"}


class EducationTests(unittest.TestCase):
    def setUp(self):
        self.context = dict(authorized_play=True, outcome_verified=True, authorized_actors={"theron-ashvale"},
                           evidence={"trial"}, prerequisites_verified=True, access_verified=True)

    def stage(self, **overrides):
        args = dict(event_id="education-fixture", actor="theron-ashvale", kind="study", outcome_ref="study",
                    evidence_refs=("trial",), sequence=1, at=STAMP, context=self.context)
        return stage_education(**(args | overrides))

    def test_sources_institute_holdings_and_preservation(self):
        validate_education(ROOT)
        data = read_json(ROOT / "state/magic/education-references.json")
        self.assertEqual((len(data["institutions"]), len(data["books"])), (12, 17))
        books = historical_grimoires(ROOT)
        self.assertEqual((len(books), sum(books.values())), (9, 835000))
        self.assertTrue(all(r["available_copy"] is None and r["current_price_cp"] is None for r in data["books"]))
        self.assertEqual(read_json(ROOT / "state/checkpoint.json")["status"], "ENDED")

    def test_reading_requires_persona_permission_and_language(self):
        grant = ReadingGrant("learner", "duskiel", "book", "loan", "source", True, True, True, True)
        opts = dict(actor="learner", persona="duskiel", book="book", verified_sources={"source"})
        self.assertTrue(reading_review(grant, **opts)["study_ready"])
        self.assertFalse(reading_review(replace(grant, language_supported=False), **opts)["study_ready"])
        self.assertFalse(reading_review(replace(grant, content_verified=False), **opts)["study_ready"])
        for changed in ({"persona": "venom"}, {"verified_sources": set()}, {"actor":"other"}):
            with self.assertRaises(ValidationError):
                reading_review(grant, **(opts | changed))

    def test_scope_and_expiration_separate_from_practice(self):
        permit = dict(status="active", activity="commercial-healing", jurisdiction="one-city",
                      issued=STAMP | {"time": "20:00"}, expires=STAMP | {"time": "22:00"}, source_ref="ordinance")
        args = dict(actual_activity="commercial-healing", actual_jurisdiction="one-city", permission=permit,
                    as_of=STAMP, verified_sources={"ordinance"})
        self.assertEqual(license_review(**args), "within-scope")
        self.assertEqual(license_review(**(args | {"actual_jurisdiction":"other-city"})), "outside-scope")
        self.assertEqual(license_review(**(args | {"as_of": STAMP | {"time":"22:00"}})), "expired")
        self.assertEqual(license_review(**(args | {"permission": permit | {"expires":None}})), "unverified")

    def test_staging_needs_actual_consent_authority_and_owner_receipts(self):
        for kind in ("admission", "enrollment", "scholarship", "qualification", "license", "book-acquisition"):
            with self.assertRaises(ValidationError):
                self.stage(kind=kind)
        with self.assertRaises(ValidationError):
            self.stage(financial_ids=("missing",))
        self.assertEqual(self.stage().kind, "study")
        allowed = self.context | {"capacity_verified":True, "consent_verified":True}
        self.assertEqual(self.stage(kind="enrollment", context=allowed).kind, "enrollment")

    def test_scoped_public_and_review_projections(self):
        book = "foundations-of-aeromancy"
        self.assertFalse(education_context(ROOT, "duskiel", observer="npc", book=book)["book_references"])
        granted = education_context(ROOT, "duskiel", observer="player", book=book, verified_access={("duskiel", book)})
        self.assertNotIn("source_ref", granted["book_references"][0])
        self.assertFalse(education_context(ROOT, "venom", observer="player", book=book,
                                           verified_access={("duskiel", book)})["book_references"])
        review = build_context(ROOT, "duskiel", ("magic-education",), observer="gm",
                               education_query={"book":"Primer of Five Weights", "review":True})
        self.assertEqual(review["proposed_sourcebooks"][0]["adoption_status"], "proposed-title")
        self.assertFalse(review["book_references"])
        library = education_context(ROOT, "duskiel", observer="gm", book=book, review=True)
        self.assertEqual(library["book_references"][0]["historical_acquisition_cp"], 35000)
        form = education_context(ROOT, "venom", form="Grandmaster")
        self.assertEqual(form["proposed_forms"][0]["status"], "prospective")
        institute = education_context(ROOT, "duskiel", observer="gm", institution="dragon-slayer-academy", review=True)
        self.assertTrue(any(r["role"] == "independent-dragon-mentor" for r in institute["role_evidence"]))
        self.assertEqual(review["scene"]["status"], "ENDED")

    def test_reconciliation_requires_new_evidenced_owner_change(self):
        receipt = self.stage()
        checkpoint = read_json(ROOT / "state/events/registry.json")["events"][0]
        owner = "entities/characters/theron-ashvale.md"
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for path in ("index.json", "state/checkpoint.json", "state/events/schema.json",
                         "state/relationships/registry.json", "state/characters/access.json"):
                (root / path).parent.mkdir(exist_ok=True, parents=True)
                copyfile(ROOT / ("archive/checkpoints/year862-day117.json" if path == "state/checkpoint.json" else path), root / path)
            (root / owner).parent.mkdir(parents=True)
            (root / owner).write_bytes(b"after")
            (root / "trial").write_text("fixture")
            event = checkpoint | dict(event_id=receipt.event_id, event_type="magical-training", originating_system="magic",
                affected_entity_ids=["theron-ashvale"], chronological_sequence=1, session_id="fixture",
                source_refs=["trial"], visibility="gm-restricted", reconciliation_status="staged",
                state_changes=[{"owner_path":owner,"domain":"magic","claim_id":"education-study",
                  "before_sha256":sha256(b"before").hexdigest(),"after_sha256":sha256(b"after").hexdigest()}])
            registry = {"schema_version":1,"events":[event]}
            baseline = {"schema_version":1,"events":[]}
            old = lambda path: b"before" if path == owner else (root / path).read_bytes()
            self.assertEqual(reconcile_education(root, receipt, registry, previous=baseline, old_file=old), receipt)
            with self.assertRaisesRegex(ValidationError, "new shared event"):
                reconcile_education(root, receipt, registry, previous=registry, old_file=old)

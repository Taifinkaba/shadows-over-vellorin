"""Transient examples only. No synthetic event is committed to the campaign."""
from hashlib import sha256
from pathlib import Path
import unittest

from scripts import underworld as u
from snapshot_helpers import current_event_stamp

from scripts.campaign_context import build_context
from scripts.factions import Delegation
from scripts.validate import ValidationError, read_json
from test_agency import POOL, STAMP, activity

ROOT = Path(__file__).resolve().parents[1]
PROOF = ["observation", "decision", "second-source"]


def record(kind, **values):
    fields = u.load(ROOT, "schema")["fields"][kind]
    return dict.fromkeys(fields) | {fields[0]: "fixture", "source_refs": PROOF,
                                   "visibility": "restricted"} | values


class UnderworldTests(unittest.TestCase):
    def check(self, kind, row, **kwargs):
        u.check_record(ROOT, kind, row, verified=PROOF, **kwargs)

    def test_observer_suspicion_never_confirms(self):
        row = record("recognition", observing_actor_ref="witness", observed_persona_ref="guest",
                     recognition_status="suspected", suspicion=5, observation_time="evening",
                     observation_ref="observation", supporting_evidence=["observation"])
        self.check("recognition", row)
        row.update(recognition_status="confirmed", candidate_identity_ref="visitor", prior_familiarity="met")
        with self.assertRaises(ValidationError):
            self.check("recognition", row)
        self.check("recognition", row | dict(confirmation_ref="decision"))

    def test_attention_allegation_and_local_decision(self):
        scope = dict(responsible_authority_ref="court", jurisdiction_ref="town")
        heat = record("heat", subject_ref="guest", level=5, attention_refs=["observation"], **scope)
        self.check("heat", heat)
        self.assertIsNone(heat["warrants"])
        self.assertIsNone(heat["reputation"])
        row = record("legal", subject_persona_ref="guest", alleged_offense="dispute", stage="accusation", **scope)
        self.check("legal", row)
        with self.assertRaises(ValidationError):
            self.check("legal", row | dict(confirmed_offense="dispute"))
        row.update(stage="finding", deciding_actor_ref="judge", evidence_refs=["observation"], decision_ref="decision",
                   confirmed_offense="dispute", outcome_refs=["decision"])
        grant = Delegation("court", "judge", "finding", "town", "decision")
        self.check("legal", row, delegation=grant, available=True)
        with self.assertRaises(ValidationError):
            self.check("legal", row | dict(jurisdiction_ref="other"), delegation=grant, available=True)

    def test_persona_grants_do_not_cross_or_include_private_fields(self):
        row = next(r for r in u.load(ROOT, "references") if r["kind"] == "reputation")
        query = dict(subject=row["subject"], kind="reputation")
        def view(actor):
            return build_context(ROOT, actor, ("underworld",), underworld_query=query)
        self.assertEqual(view("venom"), {"underworld": []})
        query["grants"] = [("venom", row["subject"], "reputation", row["summary"])]
        self.assertEqual(set(view("venom")["underworld"][0]), {"subject", "kind", "summary"})
        self.assertEqual(view("duskiel"), {"underworld": []})
        for persona, trust in (("guest", "high"), ("visitor", "unknown")):
            self.check("reputation", record("reputation", observer_ref="clerk", persona_ref=persona, trust=trust))

    def test_only_exact_disclosures_reach_the_matching_persona(self):
        for kind in u.KINDS:
            row = dict(kind=kind, subject="fixture", persona="venom", summary="reviewed")
            query = dict(kind=kind, subject="fixture", grants=[("venom", "fixture", kind, "reviewed")],
                         disclosures=[row, row | dict(private_objective="secret"), row | dict(summary="changed")])
            self.assertEqual(u.context(ROOT, "venom", **query),
                             [dict(kind=kind, subject="fixture", summary="reviewed")])
            self.assertEqual(u.context(ROOT, "duskiel", **query), [])

    def test_property_title_and_receipts(self):
        row = record("commerce", participants=["merchant", "guest"], owner_ref="guest",
                     custody="merchant", item_ref="cloak", provenance="lawful", transfer_ref="decision")
        def review(*rows):
            u.review_commerce(ROOT, rows, verified=PROOF, title_authority=["cloak"])
        review(row)
        with self.assertRaises(ValidationError):
            review(row | dict(provenance="disputed"))
        with self.assertRaisesRegex(ValidationError, "title"):
            review(row, row | dict(transaction_id="other", transfer_ref="second-source"))
        with self.assertRaisesRegex(ValidationError, "duplicate"):
            review(row, row)
        appraisal = record("appraisal", ownership="guest", item_ref="cloak", market_evidence="comparison",
                           condition="used", estimate=12)
        self.check("appraisal", appraisal)
        self.assertNotIn("payment_ref", appraisal)
        with self.assertRaises(ValidationError):
            self.check("auction", record("auction", item_ref="cloak", provenance="lawful",
                                         seller_authority="owner", accepted_offer="estimate"))

    def test_completion_without_payment_and_conflicting_reports(self):
        row = record("contract", current_status="completed", difficulty="unknown", employer_ref="client",
                     accepted_terms="terms", outcome_refs=["decision"])
        self.check("contract", row)
        with self.assertRaises(ValidationError):
            self.check("contract", row | dict(current_status="paid"))
        report = record("intelligence", originating_source="clerk", subject_ref="claim", receiving_actor="guest",
                        receiving_persona="visitor", reliability="unresolved", access_permissions="personal",
                        information_category="report", contradictory_evidence=["second-source"])
        self.check("intelligence", report)
        with self.assertRaises(ValidationError):
            self.check("intelligence", report | dict(reliability="verified"))

    def test_negotiation_capacity_and_maintenance(self):
        before = activity(objective_ref="decision", completion_conditions=["agreement"], required_resources=[POOL], exclusive=False, originating_system="faction")
        after = before | dict(current_status="active", actual_start=STAMP, committed_resources=[POOL],
                              related_event_refs=["talks"])
        key = (POOL["owner_ref"], POOL["resource_id"], POOL["unit"])
        args = dict(delegation=Delegation("copper-serpents", after["actor_ids"][0], "talks", "port", "decision"),
                    faction="copper-serpents", jurisdiction="port", action="talks", available=True, elapsed_until=STAMP,
                    verified_sources=PROOF, authorized_play=True, satisfied={"permission"}, verified_events={"talks"},
                    capacity={key: POOL["amount"]})
        u.review_operation(ROOT, before, after, **args)
        with self.assertRaisesRegex(ValidationError, "active organization"):
            u.review_operation(ROOT, before, after, **(args | dict(faction="gilded-hand")))
        end = STAMP | dict(time="10:00")
        resolved = after | dict(current_status="completed", actual_end=end, actual_outcome="peaceful agreement",
                                related_event_refs=["talks", "agreement"])
        u.review_operation(ROOT, after, resolved, **(args | dict(worked_minutes=60, elapsed_until=end,
                           verified_events={"agreement"}, satisfied={"agreement"})))
        for change in [dict(capacity={key: 0}), dict(authorized_play=False),
                       dict(concurrent=[after | dict(activity_id="other", actor_ids=["other"])])]:
            with self.assertRaises(ValidationError):
                u.review_operation(ROOT, before, after, **(args | change))

    def test_peaceful_settlement_once(self):
        owner = "entities/factions/crossroads-company.md"
        old = b"synthetic disagreement"
        change = dict(owner_path=owner, domain="faction", claim_id="peaceful-settlement",
                      before_sha256=sha256(old).hexdigest(), after_sha256=sha256((ROOT/owner).read_bytes()).hexdigest())
        event = read_json(ROOT/"state/events/registry.json")["events"][0] | dict(**current_event_stamp(ROOT),
            event_id="fixture-talks", event_type="faction-operation", originating_system="faction",
            actor_ids=["venom"], affected_entity_ids=["crossroads-company"], faction_refs=["crossroads-company"],
            public_persona_id="venom", visibility="gm-restricted", reconciliation_status="staged",
            chronological_sequence=1, session_id="fixture", source_refs=[owner], state_changes=[change])
        baseline = dict(schema_version=1, events=[])
        def run(events, snapshot=old):
            u.reconcile(ROOT, baseline, dict(schema_version=1, events=events),
                        lambda path: snapshot if path == owner else (ROOT/path).read_bytes(),
                        authorized_play=True, event_id="fixture-talks", kind="development", persona="venom",
                        claim_id="peaceful-settlement", owner_path=owner, evidence=[owner])
        run([event])
        with self.assertRaises(ValidationError):
            run([event], b"stale")
        with self.assertRaises(ValidationError):
            run([event, event])
        with self.assertRaises(ValidationError):
            run([event | current_event_stamp(ROOT, minutes=-1)])

    def test_reference_coverage_and_permanent_boundaries(self):
        u.validate_underworld(ROOT)
        refs = u.load(ROOT, "references")
        self.assertEqual(sum(r["kind"] == "contact" for r in refs), 5)
        self.assertEqual(sum(r["kind"] == "affiliation" for r in refs), 5)
        self.assertEqual(sum("Reported opportunity" in r["summary"] for r in refs), 4)
        for file, terms in {
            "entities/rules/black-guild-classification.md": ["umbrella term", "Avoid collective guilt"],
            "entities/mechanics/venom-persona.md": ["Direct personal spellcasting", "Resonant Veil I",
                                                  "Whisperfang I", "Never carries Last Encore"],
            "entities/mechanics/shady-salvage.md": ["Day 61", "contested ownership"],
            "archive/checkpoints/year862-day117.json": ["Duskiel, E Rank", '"venom_public_rank": null', "Day 118 evening"],
            "changes/chronicles/year862-days062-117-mind-behind-the-mask.md":
                ["Current roster89", "Freight Wagon I outstanding rental receivable10GP", "entirely his"],
            "entities/quests/year860-continuing-investigations.md": ["remain unresolved"],
        }.items():
            for term in terms:
                self.assertIn(term, (ROOT/file).read_text())

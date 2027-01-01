"""Private synthetic quests. Nothing is written to the campaign or played."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import unittest

from scripts import quests as q, quest_context as ui, quest_rewards as money
from snapshot_helpers import current_event_stamp

from scripts.campaign_context import build_context
from scripts.guild_context import history, WAYFARERS
from scripts.validate import ValidationError, read_json
from test_agency import activity, STAMP, POOL
from test_living_guilds import row, review

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = frozenset({"need", "terms", "changed", "proof", "receipt", "expense", "advance", "approval"})
PRIMARY = q.Objective("task", frozenset({"peace", "refute"}), proof=frozenset({"proof"}))
TERMS = q.Terms("terms", (PRIMARY,))
NEED = q.Need("fixture", "A disputed count", "Independent employment", "employer", "valley", "mill", 10,
              "need", frozenset({"terms", "need"}), TERMS)


def generate(need=NEED, **changes):
    args = dict(place="mill", region="valley", minute=10, available={"fixture"},
                verified=EVIDENCE, authorized_play=True)
    return q.opportunities(ROOT, [need], **(args | changes))


def act(quest, action, *, actor="worker", minute=None, evidence=EVIDENCE, event=None, fn=q.advance, **kwargs):
    step = q.Step(event or str(len(quest.receipts)), action, actor,
                  quest.minute + 1 if minute is None else minute, evidence)
    return fn(quest, step, authorized_play=True, verified=EVIDENCE,
              decisions={step.event: (quest.need.key, step)}, **kwargs)


def accept(quest, **changes):
    args = dict(terms=quest.need.offer, participants=("worker",), available=True, agreement=True)
    return act(quest, "Accepted", **(args | changes))


def active(terms=TERMS, need=NEED):
    return act(accept(generate(replace(need, offer=terms))[0]), "Active")


def resolve(quest, solution="peace", key="task", **changes):
    return act(quest, f"resolve:{key}:{solution}", fn=q.resolve, key=key, solution=solution, **changes)


class QuestTests(unittest.TestCase):
    def test_authorities_and_preservation(self):
        routes = ui.validate_quests(ROOT)
        indexed = read_json(ROOT / "index.json")["entries"]
        for record in indexed:
            if record["type"] == "quests":
                self.assertEqual(routes[record["id"]], record["path"])
        self.assertTrue(history(ROOT).keys() <= routes.keys())
        for key, term in [("forgotten-custodian", "Active investigation"), ("running-jackal", "Active tracking"),
                          ("wg-sb-861-101-001", "unverified"), ("wg-ct-862-110-001", "completed-paid"),
                          ("bg-ct-862-105-001", "15,000 CP"), ("inc-wb-862-005-001", "Verdict")]:
            self.assertIn(term, (ROOT / routes[key]).read_text())
        self.assertIn("Level 13 and 16 attribute claims settled in CHA. HP and MP claims unresolved", (ROOT / "tests/fixtures/session4-close.json").read_text())
        self.assertIn("criminal association alone", (ROOT / "entities/mechanics/shady-salvage.md").read_text())

    def test_private_record_boundaries(self):
        schema = read_json(ROOT / "state/quests/schema.json")
        quest = dict.fromkeys(schema["quest"]) | dict(quest_id="fixture", canonical_title="Request",
                quest_category="Personal requests", quest_status="Active", visibility="gm-only",
                primary_objective_refs=["p"], hidden_objective_refs=["h"], assigned_participant_refs=["helper"],
                source_refs=["proof"])
        q.check_record(ROOT, "quest", quest, verified=EVIDENCE)
        for change in [dict(visibility="public"), dict(visibility="personal"), dict(secondary_objective_refs=["p"]),
                       dict(quest_status="Paid"), dict(quest_status="Proposed template")]:
            with self.assertRaises(ValidationError):
                q.check_record(ROOT, "quest", quest | change, verified=EVIDENCE)
        obj = dict.fromkeys(schema["objective"]) | dict(quest_ref="fixture", objective_id="p", visibility="personal",
                objective_category="Resolve a dispute", objective_description="Mediate", source_refs=["proof"])
        q.check_record(ROOT, "objective", obj, verified=EVIDENCE)

    def test_all_templates_inert(self):
        proposals = read_json(ROOT / "state/quests/proposals.json")
        self.assertEqual([p["compensation_cp"] for p in proposals[:18]],
                         [350, 600, 720, 1200, 1400, 1500, 2400, 2800, 3200, 90, 140, 200, 180, 250, 300, 400, None, 500])
        self.assertEqual([p["refundable_surety_cp"] for p in proposals if p["refundable_surety_cp"]], [100])
        self.assertEqual(proposals[16]["other_compensation"], "30% of supported net proceeds")
        self.assertEqual(proposals[0]["timing"], "deadline")
        for design in proposals:
            with self.assertRaises(ValidationError):
                generate(replace(NEED, key=design["proposal_id"]))
            with self.assertRaises(ValidationError):
                generate(replace(NEED, title=design["title"]))

    def test_generation_and_followups(self):
        for args in [dict(authorized_play=False), dict(verified={"terms"})]:
            with self.assertRaises(ValidationError):
                generate(**args)
        for args in [dict(region="other"), dict(minute=9), dict(available=set())]:
            self.assertFalse(generate(**args))
        follow = replace(NEED, predecessor="earlier")
        self.assertFalse(generate(follow))
        self.assertIsNone(generate(follow, resolved={"earlier"})[0].terms)
        for key in ["G-215", "running-jackal", "WG-853-W01"]:
            with self.assertRaises(ValidationError):
                generate(replace(NEED, key=key))

    def test_simple_favor_optional_and_peaceful(self):
        optional = q.Objective("cargo", frozenset({"recover"}), optional=True)
        need = replace(NEED, category="Personal requests", offer=replace(TERMS, objectives=(PRIMARY, optional)))
        seen = act(generate(need)[0], "Discovered")
        self.assertIsNone(seen.accepted_at)
        accepted = accept(seen)
        self.assertIsNone(accepted.started_at)
        with self.assertRaises(ValidationError):
            resolve(accepted)
        work = act(accepted, "Active")
        with self.assertRaises(ValidationError):
            act(work, "Objectives resolved")
        done = act(resolve(work), "Objectives resolved")
        self.assertIsNone(done.payment)
        self.assertEqual(act(done, "Closed", outstanding=()).status, "Closed")
        with self.assertRaises(ValidationError):
            act(done, "Closed", outstanding=("return property",))
        with self.assertRaises(ValidationError):
            replace(TERMS, objectives=(replace(PRIMARY, prerequisites={"cargo"}), optional)).check()

    def test_refutation_evidence_and_duplicate_objective(self):
        work = active(need=replace(NEED, category="Historical investigation"))
        observation = act(work, "progress:task", fn=q.progress, key="task", observation="proof")
        self.assertFalse(observation.outcomes)
        with self.assertRaises(ValidationError):
            resolve(observation, "refute", evidence=frozenset({"need"}))
        done = resolve(observation, "refute")
        self.assertEqual(done.outcomes[0][1], "refute")
        for bad in (lambda: resolve(done), lambda: resolve(work, "invented"),
                    lambda: resolve(observation, event="0"), lambda: resolve(observation, minute=1)):
            with self.assertRaises(ValidationError):
                bad()

    def test_research_prerequisites_and_elapsed_time(self):
        study = q.Objective("study", frozenset({"examine"}), prerequisites={"task"}, work_minutes=45,
                            proof={"approval", "proof"}, quantity=3)
        work = active(replace(TERMS, objectives=(PRIMARY, study)), replace(NEED, category="Research"))
        for state, count, minutes in [(work, 3, 45), (resolve(work), 2, 45), (resolve(work), 3, 10)]:
            with self.assertRaises(ValidationError):
                resolve(state, "examine", "study", minute=70, worked_minutes=minutes, quantity=count)
        done = resolve(resolve(work), "examine", "study", minute=70, worked_minutes=45, quantity=3)
        self.assertEqual(len(done.outcomes), 2)

    def test_party_eligibility_decline_and_legion(self):
        offer = generate(replace(NEED, rank="B", difficulty="Moderate",
                                 offer=replace(TERMS, requirements=frozenset({"qualified party"}))))[0]
        self.assertEqual(act(act(offer, "Discovered", actor="specialist"), "Declined", actor="specialist").status, "Declined")
        with self.assertRaises(ValidationError):
            accept(offer, satisfied={"S+"})
        for party in ["crossroads-company", "shadow-legion"]:
            with self.assertRaises(ValidationError):
                accept(offer, actor="duskiel", party=party, satisfied={"qualified party"})
        accepted = accept(offer, actor="garrun-flintbeard", party="crossroads-company",
                          participants=("duskiel", "garrun-flintbeard"), satisfied={"qualified party"})
        with self.assertRaises(ValidationError):
            act(accepted, "Active", actor="duskiel")
        self.assertEqual(act(accepted, "Active", actor="garrun-flintbeard").need.rank, "B")

    def test_negotiation_deadline_and_withdrawal(self):
        original = replace(TERMS, gross_cp=100, deadline="Fixed deadlines", due=25)
        negotiation = act(act(generate(replace(NEED, offer=original))[0], "Discovered"), "Negotiating")
        accepted = accept(negotiation, terms=replace(original, ref="changed", gross_cp=140, withdrawal=True))
        self.assertEqual(accepted.need.offer.gross_cp, 100)
        self.assertEqual(accepted.terms.gross_cp, 140)
        extension = replace(accepted.terms, due=40, ref="approval")
        extended = act(accepted, "amend", fn=q.amend, terms=extension, agreement=True)
        with self.assertRaises(ValidationError):
            act(extended, "Expired", minute=26)
        self.assertEqual(act(extended, "Withdrawn", minute=26).status, "Withdrawn")
        self.assertEqual(act(extended, "Expired", minute=41).status, "Expired")
        for terms in [TERMS, replace(TERMS, deadline="Estimated completion windows", due=12)]:
            with self.assertRaises(ValidationError):
                act(active(terms), "Expired", minute=60)

    def test_partial_agreement(self):
        terms = replace(TERMS, gross_cp=500, partial_cp=150,
                        objectives=(PRIMARY, q.Objective("more", frozenset({"deliver"}))))
        work = resolve(active(terms))
        with self.assertRaises(ValidationError):
            act(work, "Partially completed")
        partial = act(work, "Partially completed", agreement=True)
        self.assertEqual(act(partial, "Payment authorized").approved_cp, 150)

    def test_guild_verification_settlement_and_student_share(self):
        terms = replace(TERMS, gross_cp=1000, submission=True, verification=True, commission_basis_cp=1000)
        offer = replace(NEED, category="Guild contracts", guild=WAYFARERS, offer=terms)
        with self.assertRaises(ValidationError):
            generate(offer)
        contract = row("contract", contract_id="fixture", status="Offered contract", issuer_ref="client",
                       employer_ref="client", administrator_ref="assessor")
        branch = row("branch", regional_jurisdiction="town", operating_status="active", staff_refs=["assessor"],
                     contract_board_refs=["local"])
        details = dict(contract=contract, branch=branch, review=review("offer"), board_ref="local",
                       authorized_issuers={("client", "client", "fixture")}, available_boards={"local"})
        start = generate(offer, guild_reviews={"fixture": details})[0]
        done = act(resolve(act(accept(start), "Active")), "Objectives resolved")
        for state in ("Payment authorized", "Verified", "Paid"):
            with self.assertRaises(ValidationError):
                act(done, state)
        verified = act(act(done, "Submitted"), "Verified")
        self.assertIsNone(verified.payment)
        authorized = act(verified, "Payment authorized")
        bill = money.account(ROOT, authorized, verified=EVIDENCE, receipts=[("receipt", 900)],
                             student_net_cp=400, student_eligibility_ref="proof")
        self.assertEqual((bill.commission, bill.student_tithe, bill.net_after_costs), (100, 100, 800))
        with self.assertRaises(ValidationError):
            money.account(ROOT, authorized, verified=EVIDENCE, prior={("fixture", "commission")})
        paid = act(authorized, "Paid", payment=bill)
        self.assertEqual(paid.status, "Paid")
        with self.assertRaises(ValidationError):
            act(paid, "Paid", payment=bill)
        self.assertEqual(act(paid, "Closed", outstanding=()).status, "Closed")

    def test_independent_costs_and_distribution(self):
        terms = replace(TERMS, gross_cp=500, reimbursable={"materials"})
        authorized = act(act(resolve(active(terms)), "Objectives resolved"), "Payment authorized")
        costs = [("expense", "materials", 80, 50)]
        def bill(**changes):
            return money.account(ROOT, authorized, **(dict(verified=EVIDENCE, costs=costs,
                                 receipts=[("advance", 100), ("receipt", 450)]) | changes))
        result = bill(allocations=[("artisan", 400, "terms"), ("assistant", 70, "terms")])
        self.assertEqual((result.payable, result.commission, result.net_after_costs), (550, 0, 470))
        outstanding = bill(receipts=[("advance", 100)])
        self.assertEqual(outstanding.outstanding, 450)
        with self.assertRaises(ValidationError):
            act(authorized, "Paid", payment=outstanding)
        for bad in [dict(costs=costs*2), dict(costs=[("expense", "food", 10, 10)]),
                    dict(receipts=[("receipt", 10)]*2), dict(allocations=[("leader", 550, "terms")]),
                    dict(student_net_cp=40, student_eligibility_ref="proof")]:
            with self.assertRaises(ValidationError):
                bill(**bad)
        with self.assertRaises(ValueError):
            bill(receipts=[("receipt", 5.5)])

    def test_effects_and_ownership(self):
        xp = money.Effect("xp", "encounter", "artisan", "proof", 20)
        item = money.Effect("salvage", "lot", "artisan", "proof", title="lawful")
        reputation = money.Effect("reputation", "service", "duskiel", "proof", observer="client")
        award = money.Effect("benefit", "lesson-access", "artisan", "proof")
        effects = (xp, item, reputation, award)
        used = money.check_effects(effects, verified=EVIDENCE, awards=effects)
        for bad in (xp, replace(item, kind="material"), replace(item, basis="other", title="disputed"),
                    replace(reputation, observer=None), replace(award, kind="mastery")):
            with self.assertRaises(ValidationError):
                money.check_effects([bad], verified=EVIDENCE, awards=[bad], previous=used)

    def test_competition_and_independent_time(self):
        offer = generate(replace(NEED, exclusive=True))[0]
        rival = accept(offer, actor="rival", participants=("rival",))
        with self.assertRaises(ValidationError):
            accept(rival)
        before = activity(objective_ref=offer.need.key, actor_ids=["rival"], required_resources=[POOL])
        after = before | dict(current_status="active", actual_start=STAMP, committed_resources=[POOL],
                              related_event_refs=["start"])
        key = (POOL["owner_ref"], POOL["resource_id"], POOL["unit"])
        args = dict(expertise=True, opportunity=True, authorized_play=True,
                    elapsed_until=STAMP, satisfied={"permission"}, verified_events={"start"}, capacity={key: 2})
        q.independent(rival, before, after, **args)
        for invalid in (dict(capacity={}), dict(authorized_play=False), dict(elapsed_until=STAMP | dict(day=117))):
            with self.assertRaises(ValidationError):
                q.independent(rival, before, after, **(args | invalid))
        shared = generate(replace(NEED, exclusive=False))[0]
        with self.assertRaises(ValidationError):
            act(shared, "Completed by another party", actor="rival", participants=("rival",))
        self.assertEqual(act(offer, "Completed by another party", actor="rival", participants=("rival",)).status,
                         "Completed by another party")

    def test_public_board_and_private_journal(self):
        public = ui.Card("notice", "Available", "board", "local", (("title", "Farm <visit>"),), "notice")
        hidden = replace(public, fields=public.fields + (("hidden_objective", "private"),))
        board = dict(section="board", region="local")
        cards = [public, hidden, replace(public, status="Accepted"), replace(public, region="other"),
                 replace(public, key="proposal-x"), replace(public, key="G-215"), replace(public, fields=(("title", "Missing Harness"),))]
        self.assertEqual(len(ui.context(ROOT, "visitor", cards=cards, public=cards, **board)), 1)
        panel = ui.render(ROOT, "visitor", [board], cards=cards, public=cards)
        self.assertIn("&lt;visit&gt;", panel)
        self.assertNotIn("private", panel)
        self.assertEqual(panel.count("<details>"), panel.count("</details>"))
        card = next(ui.references(ROOT, "wg-ct-862-110-001"))
        options = dict(section="history", subject=card.key, grants=[("duskiel", card)])
        def query(persona):
            return build_context(ROOT, persona, ("quests",), quest_query=options)
        self.assertEqual(query("venom"), {"quests": []})
        self.assertIn("Broken Spire", str(query("duskiel")))
        options["grants"] = [("duskiel", replace(card, status="Active"))]
        self.assertFalse(query("duskiel")["quests"])
        personal = ui.Card("visit", "Active", "personal", "valley",
                           (("title", "Visit"), ("reputation", "Local opinion"), ("terms", "Return book")), "note", "guest")
        options = dict(section="reputation", subject="visit", cards=[personal], grants=[("guest", personal)])
        self.assertEqual(query("guest")["quests"][0]["reputation"], "Local opinion")
        self.assertNotIn("terms", query("guest")["quests"][0])
        self.assertFalse(query("other")["quests"])
        self.assertEqual(ui.context(ROOT, "visitor", section="journal", cards=cards), [])

    def test_shared_owner_and_replay(self):
        quest = "forgotten-custodian"
        owner = f"entities/quests/{quest}.md"
        old = b"synthetic earlier snapshot"
        change = dict(owner_path=owner, domain="quest", claim_id=money.claim(quest, "objective", "task"),
                      before_sha256=sha256(old).hexdigest(), after_sha256=sha256((ROOT/owner).read_bytes()).hexdigest())
        event = read_json(ROOT/"state/events/registry.json")["events"][0] | dict(**current_event_stamp(ROOT),
            event_id="fixture-progress", event_type="quest-progression", originating_system="quest",
            actor_ids=["duskiel"], affected_entity_ids=[quest], quest_refs=[quest], public_persona_id="duskiel",
            visibility="gm-restricted", reconciliation_status="staged", chronological_sequence=1,
            session_id="fixture", source_refs=[owner], state_changes=[change])
        def check(events, snapshot=old):
            money.reconcile(ROOT, dict(schema_version=1, events=[]), dict(schema_version=1, events=events),
                            lambda path: snapshot if path == owner else (ROOT/path).read_bytes(),
                            authorized_play=True, event_id="fixture-progress", kind="objective", quest=quest,
                            basis="task", persona="duskiel", owner_path=owner, evidence=[owner])
        check([event])
        with self.assertRaises(ValidationError):
            check([event], b"stale")
        with self.assertRaises(ValidationError):
            check([event | current_event_stamp(ROOT, minutes=-1)])
        with self.assertRaises(ValidationError):
            check([event, event | dict(event_id="retry", chronological_sequence=2)])

"""Synthetic VLGS comparisons and source checks. No writes or simulated campaign turns."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import unittest

from scripts import guild_context as gc, living_guilds as g
from snapshot_helpers import current_event_stamp

from scripts.campaign_context import build_context
from scripts.factions import Agreement, Delegation
from scripts.validate import ValidationError, read_json
from test_agency import activity, POOL, STAMP

ROOT = Path(__file__).resolve().parents[1]
WAY = gc.WAYFARERS
HQ = WAY + ":caelthorne-hq"
SOURCES = frozenset(["terms", "appointment", "proof", "payment", "local", "approval", "commission"])
SCHEMA = gc.load(ROOT, "schema")


def row(kind, **values):
    fields = SCHEMA["fields"][kind]
    record = dict.fromkeys(fields) | {fields[0]: "example", "visibility": "personal", "source_refs": sorted(SOURCES)}
    if "registered_persona_ref" in fields:
        record["registered_persona_ref"] = "visitor"
    if "guild_ref" in fields:
        record["guild_ref"] = WAY
    return record | values


def review(action, institution=WAY):
    return g.Review(institution, "assessor", "town",
                    Delegation(institution, "assessor", action, "town", "appointment"), SOURCES, True)


class GuildTests(unittest.TestCase):
    def test_existing_network_and_designs(self):
        gc.validate_living_guilds(ROOT)
        public = gc.directory(ROOT)
        self.assertNotIn("designs", public)
        self.assertEqual(public["operating"], [WAY])
        self.assertEqual(public["categories"]["attested_modifiers"], ["B+", "A+"])
        self.assertEqual(public["branches"][0]["settlement_id"], "caelthorne")
        self.assertEqual(public["branches"][1]["settlement_id"], None)
        design = gc.directory(ROOT, review=True)
        self.assertEqual(set(design["branch_candidates"]), {"eastrun", "briarfall-crossing", "rivermere"})
        self.assertEqual(design["charter"], gc.CONCORD)
        self.assertEqual(design["annual_references_cp"], dict(apprentice=100, journeyman=300,
                                                              master=800, **{"traveling-member": 200}))
        self.assertNotIn("staff_refs", str(public["branches"]))

    def test_private_grants_and_map(self):
        for ref in gc.load(ROOT, "references"):
            persona = ref["persona"] or "duskiel"
            query = dict(kind=ref["kind"], subject=ref["subject"])
            def view(actor):
                return build_context(ROOT, actor, ("guilds",), guild_query=query)
            self.assertEqual(view(persona), {"guilds": []})
            query["grants"] = [(persona, ref["kind"], ref["subject"], ref["summary"])]
            self.assertEqual(view(persona)["guilds"][0]["summary"], ref["summary"])
            self.assertEqual(view("venom"), {"guilds": []})
            self.assertNotIn("owner", view(persona)["guilds"][0])
        for kind in gc.KINDS - {"map"}:
            example = dict(kind=kind, subject="visit", persona="visitor", owner="local", summary="authorized")
            result = gc.context(ROOT, "visitor", kind=kind, subject="visit",
                                disclosures=[example, example | dict(secret="private"), example | dict(summary="other")],
                                grants=[("visitor", kind, "visit", "authorized")])
            self.assertEqual(result, [{"kind": kind, "subject": "visit", "summary": "authorized"}])
        self.assertFalse(gc.context(ROOT, "duskiel", kind="map", subject=HQ))
        self.assertEqual(gc.atlas_link(ROOT, "dragon-slayer-academy:greyhaven-site")["settlement"], "greyhaven-valley")
        self.assertIsNone(gc.atlas_link(ROOT, "branch-proposal:wayfarers-eastrun"))
        feature = gc.context(ROOT, "duskiel", kind="map", subject=HQ,
                             grants=[("duskiel", "map", HQ, "settlement")])[0]
        self.assertEqual(feature, dict(settlement="caelthorne", placement="unknown", discovery="unverified"))

    def test_owner_boundaries(self):
        cp = read_json(ROOT / "state/checkpoint.json")
        self.assertEqual(cp["theron"]["rank"], "S+")
        for file, facts in {
            "tests/fixtures/session4-close.json": ['"public_rank": "E"', '"venom_public_rank": null', "The Ashen Mile"],
            "entities/characters/theron-ashvale.md": ["Alias: Blackscale", "Guild rank: S+"],
            "entities/factions/wayfarers-guild.md": ["WG-BH-861-048-017", "50 CP", "Day 76", "S+ credential"],
            "entities/factions/crossroads-company.md": ["Garrun commands independently", "Nine permanent members",
                                                       "Duskiel is a member", "individual finances and property"],
            "entities/factions/iron-vultures.md": ["Darric Voss", "Brugan Stonejaw", "Selka Veyne", "Neris Blackthread",
                                                  "No confirmed criminal affiliation"],
            "entities/creatures/barrow.md": ["Personally owned riding horse"],
            "changes/chronicles/year862-days062-117-mind-behind-the-mask.md":
                ["Bruno belongs to Thornroot household", "Temporary Tazari and Odran agreements conclude"],
        }.items():
            for fact in facts:
                self.assertIn(fact, (ROOT / file).read_text())

    def test_registration_and_promotion(self):
        registration = row("registration", jurisdiction_ref="town", accepted_terms="terms", eligibility_refs=["proof"])
        g.decision(ROOT, "registration", registration, review("registration"), consent=True)
        for invalid in [replace(review("registration"), jurisdiction="elsewhere"), review("service")]:
            with self.assertRaises(ValidationError):
                g.decision(ROOT, "registration", registration, invalid, consent=True)
        promotion = row("promotion", previous_rank="F", proposed_rank="E", decision="approved",
                        effective_date="test", evaluating_authority="assessor", assessment_refs=["proof"])
        for persona, result in (("visitor", "failed"), ("other", "passed"), ("visitor", "passed")):
            def apply():
                g.decision(ROOT, "promotion", promotion, review("promotion"), current_rank="F",
                           assessments={(WAY, persona, "F", "E", "proof", result)})
            if persona == "visitor" and result == "passed":
                apply()
            else:
                with self.assertRaises(ValidationError):
                    apply()
        with self.assertRaises(ValidationError):
            g.decision(ROOT, "promotion", promotion, review("promotion"), current_rank="E")

    def test_rank_is_not_skill_or_party_role(self):
        people = [("F", "applicant"), ("E", "veteran"), ("D", "specialist"), ("C", "captain"),
                  ("S", "independent"), ("E", "master"), ("S+", "private")]
        for rank, role in people:
            member = row("membership", registered_rank=rank, registered_persona_ref=role,
                         membership_type="Prospective applicant" if role == "applicant" else "Registered member")
            g.check_record(ROOT, "membership", member, verified=SOURCES)
            self.assertFalse(member["qualification_refs"])
            self.assertNotIn("combat_power", member)
            self.assertNotIn("level", member)
        terms = dict(terms_ref="terms", verified=SOURCES, available=True, required={"qualified party", "support"},
                     satisfied={"qualified party", "support"})
        self.assertTrue(g.eligible(**terms))
        self.assertFalse(g.eligible(**(terms | dict(satisfied={"S+"}))))
        self.assertFalse(g.eligible(**(terms | dict(available=False))))
        qualification = row("qualification", holder_ref="artisan", issuing_authority="workshop",
                            profession="Craftsmanship", approved_scope="joinery")
        g.decision(ROOT, "qualification", qualification, review("qualification", "workshop"))
        self.assertNotIn("guild_ref", qualification)
        with self.assertRaises(ValidationError):
            g.decision(ROOT, "license", row("license", holder_ref="artisan", issuing_authority="workshop",
                       jurisdiction_ref="foreign", authorized_scope="joinery"), review("license", "workshop"))

    def test_lost_card_and_external_recognition(self):
        card = row("credential", holder_ref="guest", issuing_guild_ref="issuer", authorized_scope=["survey"],
                   issued_rank="D", credential_status="Valid")
        terms = Agreement(frozenset(["issuer", "receiver"]), "town", frozenset(["survey"]), "terms", 1, 5)
        args = dict(persona="visitor", scope="survey", agreement=terms, minute=3, decision_ref="approval")
        def accept(c, **changes):
            g.recognize(ROOT, c, review("recognition", "receiver"), **(args | changes))
        accept(card)
        for status in ("Lost", "Suspended", "Revoked", "Disputed", "Historical", "Replaced", "Expired"):
            with self.assertRaises(ValidationError):
                accept(card | dict(credential_status=status))
        self.assertNotIn("membership_status", card)
        for invalid in (dict(persona="other"), dict(scope="teach"), dict(minute=9), dict(local_assessment_required=True)):
            with self.assertRaises(ValidationError):
                accept(card, **invalid)

    def test_branch_capacity_and_benefits(self):
        branch = row("branch", operating_status="active", regional_jurisdiction="town",
                     available_services=["maps"], staff_refs=["assessor"])
        args = dict(facilities=True, resources=True, staff={"assessor"}, eligible=True, scheduled=True)
        def offers(b, **changes):
            return g.service_available(ROOT, b, "maps", review("maps"), **(args | changes))
        self.assertTrue(offers(branch))
        self.assertFalse(offers(branch | dict(available_services=[])))
        self.assertFalse(offers(branch | dict(operating_status="proposed")))
        self.assertFalse(offers(branch, resources=False))
        self.assertFalse(offers(branch, benefit="discount"))
        self.assertFalse(offers(branch, staff=set()))

    def test_fee_scope_and_certification(self):
        fee = row("fee", applicable_service="maps", currency="CP", fee_amount=15, branch_ref="office",
                  eligible_member_category="visitor", effective_date="example", calculation_basis="per visit")
        terms = dict(institution=WAY, branch="office", service="maps", category="visitor", exempt=False,
                     verified=SOURCES, effective_schedules={(WAY, "example", "example")})
        self.assertTrue(g.fee_applies(ROOT, fee, **terms))
        for alteration in [dict(exempt=True), dict(branch="other"), dict(effective_schedules=set())]:
            self.assertFalse(g.fee_applies(ROOT, fee, **(terms | alteration)))
        certificate = row("certification", holder_ref="guest", issuing_authority=WAY,
                          certification_category="Cartography", approved_scope="field sketch",
                          demonstrated_capabilities=["survey"], certification_status="issued", issued_date="test")
        g.decision(ROOT, "certification", certificate, review("certification"))
        with self.assertRaises(ValidationError):
            g.decision(ROOT, "certification", certificate, review("registration"))
        self.assertNotIn("registered_rank", certificate)

    def test_history(self):
        history = gc.history(ROOT)
        for cid, amount in zip(("G-215", "G-216", "B-83"), (2600, 3200, 4000)):
            self.assertEqual(history[cid]["historical_payment_cp"], amount)
            self.assertEqual(history[cid]["payment_status"], "historically-paid")
        ledger = read_json(ROOT / "state/finance-ledger.json")["transactions"]
        for n in range(1, 12):
            cid = f"WG-853-W{n:02}"
            self.assertEqual(history[cid]["payment_status"], "session-paid")
            tx = {r["id"]: r["amount_cp"] for r in ledger if r.get("contract_id") == cid}
            self.assertEqual(tx[cid+"-commission"] * 10, tx[cid+"-reward"])
        self.assertIn("WG-LH-861-079-001", history)
        self.assertNotIn("payment_status", history["WG-SB-861-101-001"])
        self.assertEqual(history["WG-CT-862-110-001"]["net_cp"], 38700)
        self.assertEqual(gc.payload(ROOT, "quests/wg-ct-862-069-001")["remainder_cp"], 8)

    def test_scoped_commission_and_independent_tithe(self):
        args = dict(contract_id="future", institution=WAY, registered=True, gross_cp=10000, commission_basis_cp=10000,
                    expenses_cp=1000, reimbursement_cp=200, terms_ref="terms", verified=SOURCES)
        regular = g.settlement(ROOT, **args)
        self.assertEqual((regular["commission_cp"], regular["retained_cp"]), (1000, 8200))
        self.assertNotIn("share_cp", regular)
        student = g.settlement(ROOT, **args, student_net_cp=4000, student_eligibility_ref="proof")
        self.assertEqual(student["post_payment_tithe_cp"], 1000)
        for bad in (dict(contract_id="G-215"), dict(registered=False), dict(institution="merchant"),
                    dict(prior={("future", "commission")}), dict(student_net_cp=3000), dict(commission_basis_cp=1)):
            with self.assertRaises(ValidationError):
                g.settlement(ROOT, **(args | bad))
        private = g.settlement(ROOT, **(args | dict(registered=False, commission_basis_cp=None)))
        self.assertEqual(private["commission_cp"], 0)

    def test_board_requires_actual_offer(self):
        branch = row("branch", operating_status="active", regional_jurisdiction="town",
                     staff_refs=["assessor"], contract_board_refs=["local"])
        offer = row("contract", status="Offered contract", issuer_ref="client", employer_ref="client",
                    administrator_ref="assessor")
        def submit(candidate, boards=("local",)):
            g.review_offer(ROOT, candidate, branch, review("offer"), board_ref="local",
                           authorized_issuers={("client", "client", "example")}, available_boards=boards)
        submit(offer)
        with self.assertRaises(ValidationError):
            submit(offer, ())
        with self.assertRaises(ValidationError):
            submit(offer | dict(issuer_ref="other"))
        with self.assertRaisesRegex(ValidationError, "historical"):
            submit(offer | dict(contract_id="WG-853-W01"))

    def test_completion_is_not_payment(self):
        contract = row("contract", status="Verified completion", party_ref="team", evidence_refs=["proof"], funding_ref="proof",
                       accepted_terms="terms", beneficiary_ref="team")
        g.check_record(ROOT, "contract", contract, verified=SOURCES)
        def pay(c, prior=()):
            g.verify_payment(ROOT, c, review("payment"), transactions={"payment": ("example", "payment", "team")},
                             prior=prior)
        with self.assertRaises(ValidationError):
            pay(contract)
        paid = contract | dict(status="Actual payment", payment_refs=["payment"], authorization_ref="approval")
        pay(paid)
        with self.assertRaises(ValidationError):
            pay(paid, {"payment"})
        commission = paid | dict(commission_refs=["commission"], registered_contract_ref="proof",
                                 commission_terms_ref="terms")
        transactions = {"payment": ("example", "payment", "team"), "commission": ("example", "commission", WAY)}
        g.verify_payment(ROOT, commission, review("payment"), transactions=transactions)
        with self.assertRaises(ValidationError):
            g.verify_payment(ROOT, commission, review("payment"), transactions=transactions,
                             prior={("example", "commission")})

    def test_voluntary_temporary_recruitment(self):
        trial = row("recruitment", company_ref="party", candidate_ref="guest", role="bard", engagement_type="trial",
                    consent_ref="proof", authority_ref="approval", availability_ref="proof", terms_ref="terms",
                    skills_ref="proof", vacancy_ref="proof")
        with self.assertRaises(ValidationError):
            g.decision(ROOT, "recruitment", trial, review("recruitment", "party"))
        g.decision(ROOT, "recruitment", trial, review("recruitment", "party"), consent=True)
        self.assertEqual(trial["engagement_type"], "trial")

    def test_allegation_appeal_and_reinstatement(self):
        case = row("discipline", allegation="disputed work")
        g.check_record(ROOT, "discipline", case, verified=SOURCES)
        with self.assertRaises(ValidationError):
            g.check_record(ROOT, "discipline", case | dict(sanction_where_established="fine"), verified=SOURCES)
        appeal = row("appeal", review_authority="assessor", disciplinary_record_ref="proof",
                     decision="reviewed", evidence_refs=["proof"])
        with self.assertRaises(ValidationError):
            g.decision(ROOT, "appeal", appeal, review("service"))
        g.decision(ROOT, "appeal", appeal, review("appeal"))
        with self.assertRaises(ValidationError):
            g.decision(ROOT, "reinstatement", appeal, review("reinstatement"))
        g.decision(ROOT, "reinstatement", appeal | dict(reinstatement_ref="approval", effective_date="test"),
                   review("reinstatement"))

    def test_animals_and_operation(self):
        animal = row("animal", animal_ref="mount", species="horse", permission_refs=["proof"])
        g.register_animal(ROOT, animal, verified=SOURCES, sapient=False, true_dragon=False, consent=True)
        for sapient, dragon in [(True, False), (None, False), (True, True)]:
            with self.assertRaises(ValidationError):
                g.register_animal(ROOT, animal, verified=SOURCES, sapient=sapient, true_dragon=dragon, consent=True)
        before = activity(objective_ref="proof", required_resources=[POOL])
        after = before | dict(current_status="active", actual_start=STAMP, committed_resources=[POOL],
                              related_event_refs=["start"])
        key = (POOL["owner_ref"], POOL["resource_id"], POOL["unit"])
        args = dict(faction=WAY, delegation=Delegation(WAY, after["actor_ids"][0], "review", "town", "appointment"),
                    jurisdiction="town", action="review", authorized_play=True, verified_sources=SOURCES,
                    available=True, elapsed_until=STAMP, satisfied={"permission"}, verified_events={"start"},
                    capacity={key: 2})
        g.operation(ROOT, before, after, **args)
        for invalid in (dict(capacity={}), dict(authorized_play=False), dict(elapsed_until=STAMP | dict(day=117))):
            with self.assertRaises(ValidationError):
                g.operation(ROOT, before, after, **(args | invalid))

    def test_stable_effects_and_historical_card(self):
        for kind in ("credential", "commission", "payment"):
            self.assertEqual(g.claim(kind, WAY, "Id-1"), g.claim(kind, WAY, "ID-1"))
        with self.assertRaisesRegex(ValidationError, "historical credential"):
            g.reconcile(ROOT, {}, {}, None, authorized_play=True, event_id="retry", kind="credential",
                        institution=WAY, record_id="WG-BH-861-048-017", owner_path="unused",
                        persona="duskiel", evidence=["proof"])

    def test_private_events_and_replay(self):
        owner = "entities/factions/wayfarers-guild.md"
        old = b"prior synthetic state"
        for kind in ("credential", "registration", "promotion"):
            change = dict(owner_path=owner, domain="guild", claim_id=g.claim(kind, WAY, "record"),
                          before_sha256=sha256(old).hexdigest(), after_sha256=sha256((ROOT/owner).read_bytes()).hexdigest())
            event = read_json(ROOT/"state/events/registry.json")["events"][0] | dict(**current_event_stamp(ROOT),
                event_id="fixture-event", event_type="guild-activity", originating_system="guild",
                actor_ids=["duskiel"], affected_entity_ids=[WAY], faction_refs=[WAY], public_persona_id="duskiel",
                visibility="gm-restricted", reconciliation_status="staged", chronological_sequence=1,
                session_id="fixture", source_refs=[owner], state_changes=[change])
            def check(events, snapshot=old):
                g.reconcile(ROOT, dict(schema_version=1, events=[]), dict(schema_version=1, events=events),
                            lambda path: snapshot if path == owner else (ROOT/path).read_bytes(),
                            authorized_play=True, event_id="fixture-event", kind=kind, institution=WAY,
                            record_id="record", persona="duskiel", owner_path=owner, evidence=[owner])
            check([event])
            with self.assertRaises(ValidationError):
                check([event], b"stale")
            with self.assertRaises(ValidationError):
                check([event | current_event_stamp(ROOT, minutes=-1)])
            with self.assertRaises(ValidationError):
                check([event, event | dict(event_id="retry", chronological_sequence=2)])

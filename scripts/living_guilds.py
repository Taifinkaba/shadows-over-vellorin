"""Private decision checks for VLGS. Never mutate a card, account, roster or clock."""
import json
from dataclasses import dataclass
from hashlib import sha256

if __package__:
    from .economy import cp
    from .factions import Delegation, permits_action, treaty_applies, verify_operation
    from .guild_context import WAYFARERS, directory, history, load
    from .reconcile_events import verify_batch
    from .shared_events import validate_ledger
    from .validate import require
else:
    from economy import cp
    from factions import Delegation, permits_action, treaty_applies, verify_operation
    from guild_context import WAYFARERS, directory, history, load
    from reconcile_events import verify_batch
    from shared_events import validate_ledger
    from validate import require


@dataclass(frozen=True)
class Review:
    """The caller verifies actual evidence, appointments and availability against owners."""
    institution: str
    officer: str
    jurisdiction: str
    delegation: Delegation
    sources: frozenset[str]
    available: bool

    def authorize(self, action, institution, evidence):
        require(self.institution == institution and self.jurisdiction and self.officer
                and evidence and set(evidence) <= self.sources and permits_action(
                    self.delegation, faction=institution, actor=self.officer, action=action,
                    jurisdiction=self.jurisdiction, verified_sources=self.sources, available=self.available),
                "missing local authority, availability or evidence")


def check_record(root, kind, row, *, verified):
    """Check a temporary record before evaluating decisions. Null denotes unknown."""
    schema = load(root, "schema")
    require(kind in schema["fields"], "unknown Guild record")
    fields = schema["fields"][kind]
    require(set(row) == set(fields) and isinstance(row[fields[0]], str) and row[fields[0]].strip()
            and row["visibility"] in {"public", "personal", "institutional", "gm-only"},
            "invalid Guild record or visibility")
    refs = row["source_refs"]
    require(isinstance(refs, list) and refs and all(isinstance(ref, str) and ref in verified for ref in refs),
            "missing verified Guild sources")
    for key in ("registered_persona_ref", "guild_ref", "holder_ref", "observer_ref"):
        if key in row:
            require(row[key], f"missing {key}")
    for key in ("evidence_refs", "assessment_refs", "practical_assessment_refs", "payment_refs",
                "commission_refs", "acceptance_refs"):
        if row.get(key):
            require(isinstance(row[key], list) and set(row[key]) <= set(refs), f"unsupported {key}")
    if kind in {"credential", "license", "membership"} and row["visibility"] == "public":
        require(not row.get("character_ref") and not row.get("holder_ref"),
                "personal owner links require restricted records")
    if kind == "membership":
        require(row["membership_type"] in schema["vocabulary"]["memberships"], "unrecognized membership")
    elif kind == "credential":
        require(row["issuing_guild_ref"] and row["credential_status"] in schema["vocabulary"]["credentials"],
                "unknown issuer or credential status")
    elif kind == "fee":
        require(row["fee_amount"] is None or (row["calculation_basis"] and row["currency"]
                                              and row["applicable_service"]), "missing fee terms")
    elif kind == "discipline":
        require(not row["sanction_where_established"] or row["decision"] and row["findings"]
                and row["applicable_rule_ref"] and row["evidence_refs"] and row["deciding_authority"],
                "an allegation cannot support a sanction")
    elif kind == "contract":
        require(row["status"] in schema["vocabulary"]["contract_stages"], "unknown contract stage")
        if row["status"] in {"Submitted evidence", "Verified completion", "Payment authorization", "Actual payment"}:
            require(row["evidence_refs"], "missing contract evidence")
        if row["status"] in {"Accepted contract", "Active contract", "Actual objective completion",
                             "Verified completion", "Payment authorization", "Actual payment"}:
            require(row["accepted_terms"] and (row["contractor_ref"] or row["party_ref"]),
                    "assignment needs terms and a contractor")
        if row["status"] in {"Payment authorization", "Actual payment"}:
            require(row["authorization_ref"] in refs, "missing payment authority")
        if row["status"] == "Actual payment":
            require(row["authorization_ref"] in refs and row["payment_refs"], "missing payment evidence")
    elif kind == "animal":
        require(row["animal_ref"] and row["species"] and row["permission_refs"]
                and set(row["permission_refs"]) <= set(refs), "missing animal identity or permissions")


def decision(root, kind, row, review, *, assessments=(), current_rank=None, consent=False):
    """Validate a resolved institutional decision without inferring any additional effect."""
    check_record(root, kind, row, verified=review.sources)
    issuer = {"credential": "issuing_guild_ref", "certification": "issuing_authority",
              "license": "issuing_authority", "qualification": "issuing_authority",
              "recruitment": "company_ref"}.get(kind, "guild_ref")
    require(kind in {"registration", "membership", "credential", "assessment", "promotion", "qualification",
                     "certification", "license", "recruitment", "discipline", "appeal", "reinstatement"},
            "unsupported Guild decision")
    institution = row[issuer]
    index = directory(root, review=True)
    require(institution not in index["designs"] + [index["charter"]], "design has no issuing authority")
    if kind not in {"recruitment", "qualification", "certification", "license"}:
        require(institution in index["operating"], "no operating Guild")
    review.authorize(kind, institution, row["source_refs"])
    if kind in {"registration", "recruitment"}:
        require(consent is True, "participation must be voluntary")
    if kind == "registration":
        require(row["jurisdiction_ref"] == review.jurisdiction and row["accepted_terms"]
                and row["eligibility_refs"] and set(row["eligibility_refs"]) <= review.sources,
                "unverified registration")
    elif kind == "membership":
        require(row["membership_status"] and row["character_ref"], "unknown membership status or subject")
    elif kind == "credential":
        require(row["credential_type"] and row["authorized_scope"] and row["issue_date"]
                and row["credential_status"] == "Valid",
                "missing actual credential scope or issue date")
    elif kind == "recruitment":
        require(row["candidate_ref"] and row["role"] and row["engagement_type"]
                and all(row[k] in review.sources for k in
                        ("consent_ref", "authority_ref", "availability_ref", "terms_ref", "skills_ref", "vacancy_ref")),
                "missing recruitment evidence")
    elif kind in {"assessment", "promotion"}:
        require(row["evaluating_authority"] == review.officer, "wrong evaluator")
        if kind == "assessment":
            require(row["outcome"] and row["evidence_refs"], "missing assessment result")
        else:
            ranks = load(root, "schema")["vocabulary"]
            scale = ranks["ranks"] + ranks["attested_modifiers"]
            if current_rank in ranks["ranks"] and row["proposed_rank"] in ranks["ranks"]:
                require(ranks["ranks"].index(current_rank) < ranks["ranks"].index(row["proposed_rank"]),
                        "a demotion is not a promotion")
            require(row["decision"] == "approved" and row["effective_date"] and current_rank in scale
                    and row["previous_rank"] == current_rank and row["proposed_rank"] in scale
                    and current_rank != row["proposed_rank"], "missing or stale promotion decision")
            scope = (institution, row["registered_persona_ref"], current_rank, row["proposed_rank"])
            require(any((*scope, ref, "passed") in assessments for ref in row["assessment_refs"] or []),
                    "no passed assessment for this persona and rank change")
    elif kind in {"qualification", "license", "certification"}:
        scope = row.get("authorized_scope") if kind == "license" else row["approved_scope"]
        if kind == "certification":
            require(row["certification_status"] and row["issued_date"] and row["demonstrated_capabilities"]
                    and row["certification_category"], "missing certification evidence")
        if kind == "qualification":
            require(row["profession"], "missing professional field")
        require(scope and row.get("jurisdiction_ref", review.jurisdiction) == review.jurisdiction,
                "missing or foreign professional scope")
    elif kind == "discipline":
        require(row["deciding_authority"] == review.officer and row["decision"] and row["findings"]
                and row["applicable_rule_ref"] in review.sources and row["evidence_refs"], "unproven misconduct")
    elif kind in {"appeal", "reinstatement"}:
        require(row["review_authority"] == review.officer and row["disciplinary_record_ref"] in review.sources
                and row["evidence_refs"] and row["decision"], "unsupported review")
        if kind == "reinstatement":
            require(row["reinstatement_ref"] in review.sources and row["effective_date"],
                    "review alone cannot restore privileges")


def recognize(root, card, review, *, persona, scope, agreement, minute, decision_ref,
              local_assessment_required=False, assessment_ref=None):
    check_record(root, "credential", card, verified=review.sources)
    review.authorize("recognition", review.institution, [decision_ref])
    index = directory(root, review=True)
    require(not {review.institution, card["issuing_guild_ref"]}.intersection(index["designs"] + [index["charter"]]),
            "proposed institution cannot recognize credentials")
    require(card["credential_status"] == "Valid" and card["registered_persona_ref"] == persona
            and isinstance(card["authorized_scope"], list) and scope in card["authorized_scope"]
            and (not local_assessment_required or assessment_ref in review.sources)
            and treaty_applies(agreement, party=card["issuing_guild_ref"], counterparty=review.institution,
                               scope=review.jurisdiction, obligation=scope, minute=minute,
                               verified_sources=review.sources), "unrecognized credential or scope")


def service_available(root, branch, service, review, *, facilities, resources, staff, eligible,
                      scheduled, benefit=None, established_benefits=()):
    """Check one branch, never infer a benefit from rank or membership."""
    check_record(root, "branch", branch, verified=review.sources)
    return (branch["guild_ref"] == review.institution and branch["guild_ref"] in directory(root)["operating"]
            and branch["operating_status"] == "active"
            and branch["regional_jurisdiction"] == review.jurisdiction and eligible is True and scheduled is True
            and service in (branch["available_services"] or []) and review.officer in (branch["staff_refs"] or [])
            and review.officer in staff and facilities is True and resources is True
            and (benefit is None or (branch["branch_id"], service, benefit) in established_benefits)
            and permits_action(review.delegation, faction=branch["guild_ref"], actor=review.officer,
                               action=service, jurisdiction=review.jurisdiction,
                               verified_sources=review.sources, available=review.available))


def fee_applies(root, fee, *, institution, branch, service, category, verified, effective_schedules,
                exempt):
    """An approved design amount or a historic receipt cannot activate a schedule."""
    check_record(root, "fee", fee, verified=verified)
    return (fee["guild_ref"] == institution and institution in directory(root)["operating"]
            and fee["branch_ref"] in (None, branch) and fee["applicable_service"] == service
            and fee["eligible_member_category"] in (None, category) and exempt is False
            and fee["fee_amount"] is not None and fee["effective_date"] is not None
            and (institution, fee["fee_schedule_id"], fee["effective_date"]) in effective_schedules)


def review_offer(root, contract, branch, review, *, authorized_issuers, available_boards, board_ref):
    """Verify a particular live offer without asserting a guarantee or generating work."""
    check_record(root, "contract", contract, verified=review.sources)
    check_record(root, "branch", branch, verified=review.sources)
    fresh_contract(root, contract["contract_id"])
    review.authorize("offer", contract["guild_ref"], contract["source_refs"])
    require(contract["status"] == "Offered contract" and not contract["payment_refs"]
            and not contract["commission_refs"] and not contract["accepted_terms"]
            and contract["guild_ref"] == branch["guild_ref"] in directory(root)["operating"]
            and branch["regional_jurisdiction"] == review.jurisdiction and branch["operating_status"] == "active"
            and review.officer in (branch["staff_refs"] or [])
            and board_ref in (branch["contract_board_refs"] or []) and board_ref in available_boards
            and contract["administrator_ref"] == review.officer and contract["issuer_ref"]
            and (contract["issuer_ref"], contract["employer_ref"], contract["contract_id"]) in authorized_issuers,
            "offer requires an available local board and authorized issuer")


def eligible(*, terms_ref, required, satisfied, verified, available, exceptions=None):
    """Predicates come from accepted terms, including any individual or party rank rule."""
    return (available is True and terms_ref in verified and required is not None
            and all(item in satisfied or (exceptions or {}).get(item) in verified for item in required))


def register_animal(root, row, *, verified, sapient, true_dragon, consent):
    check_record(root, "animal", row, verified=verified)
    require(sapient is False and true_dragon is False and consent is True, "ineligible or uncertain animal")


def operation(root, before, after, *, faction, **authority):
    require(faction in directory(root)["operating"] and before["objective_ref"] in authority["verified_sources"]
            and before["originating_system"] == "guild", "missing Guild objective or operating institution")
    verify_operation(before, after, faction=faction, **authority)


def fresh_contract(root, identifier):
    require(isinstance(identifier, str) and identifier.strip() == identifier and identifier
            and identifier.casefold() not in {cid.casefold() for cid in history(root)},
            "historical or missing contract identifier")


def settlement(root, *, contract_id, institution, gross_cp, registered, commission_basis_cp,
               expenses_cp=0, reimbursement_cp=0, student_net_cp=0, terms_ref, verified,
               student_eligibility_ref=None, prior=()):
    """Check one future final settlement in integer CP. Never post or split a payment.

    Null commission basis means no applicable deduction. The caller must establish
    the covered reward and eligible student share from separate, verified terms.
    """
    fresh_contract(root, contract_id)
    require(terms_ref in verified, "missing settlement terms")
    for key in ("payment", "commission", "tithe"):
        require((contract_id, key) not in prior, "previous settlement effect requires reconciliation")
    gross, expenses = cp(gross_cp), cp(expenses_cp)
    reimbursement, student = cp(reimbursement_cp), cp(student_net_cp)
    commission = 0
    if commission_basis_cp is not None:
        require(institution == WAYFARERS and registered is True and cp(commission_basis_cp) <= gross,
                "outside registered Wayfarers commission scope")
        numerator = commission_basis_cp * directory(root)["registered_commission_percent"]
        require(numerator % 100 == 0, "fractional copper needs explicit policy")
        commission = numerator // 100
    net = gross - commission - expenses
    require(0 <= student <= net and (not student or (student_eligibility_ref in verified
            and student_eligibility_ref and registered is True and student % 4 == 0)),
            "invalid eligible student net, expense or rounding")
    return dict(gross_cp=gross, commission_cp=commission, expenses_cp=expenses,
                reimbursement_cp=reimbursement, mission_net_cp=net, eligible_student_cp=student,
                post_payment_tithe_cp=student // 4, retained_cp=net + reimbursement - student // 4)


def verify_payment(root, contract, review, *, transactions, prior=()):
    """Require actual posted evidence for a paid status. Completion alone has no effect."""
    check_record(root, "contract", contract, verified=review.sources)
    cid = contract["contract_id"]
    fresh_contract(root, cid)
    require(contract["guild_ref"] in directory(root)["operating"] and contract["status"] == "Actual payment"
            and contract["accepted_terms"] and contract["beneficiary_ref"]
            and contract["funding_ref"] in review.sources, "not an authorized future payment")
    review.authorize("payment", contract["guild_ref"], [contract["authorization_ref"]])
    if contract["commission_refs"]:
        require(contract["guild_ref"] == WAYFARERS and contract["registered_contract_ref"] in review.sources
                and contract["commission_terms_ref"] in review.sources, "missing registered commission terms")
    seen = set(prior)
    for key, kind in (("payment_refs", "payment"), ("commission_refs", "commission")):
        refs = contract[key] or []
        if refs:
            require((cid, kind) not in seen, "duplicate contract effect")
        for ref in refs:
            recipient = contract["beneficiary_ref"] if kind == "payment" else contract["guild_ref"]
            require(ref not in seen and transactions.get(ref) == (cid, kind, recipient),
                    "duplicate or unrelated financial entry")
            seen.add(ref)


GUILD_EVENTS = set("registration membership credential replacement assessment promotion qualification "
                   "certification acceptance completion verification formation recruitment departure "
                   "reputation discipline appeal reinstatement agreement".split())
FINANCIAL_EVENTS = {"payment", "commission", "tithe"}


def claim(kind, institution, record_id):
    """Use original business identifiers, never a submission or retry ID."""
    require(kind in GUILD_EVENTS | FINANCIAL_EVENTS and institution and isinstance(record_id, str)
            and record_id and record_id == record_id.strip(), "invalid Guild effect")
    if kind in FINANCIAL_EVENTS or kind in {"verification", "acceptance", "completion", "credential", "replacement"}:
        record_id = record_id.casefold()
    raw = json.dumps([institution, record_id], separators=(",", ":")).encode()
    return f"guild-{kind}-{sha256(raw).hexdigest()}"


def reconcile(root, previous, current, old_file, *, authorized_play, event_id, kind, institution,
              record_id, owner_path, persona, evidence, transaction_id=None, allow_calendar=False):
    """Verify privately staged owner changes against the shared ledger and actual snapshots."""
    require(authorized_play is True and evidence, "no maintenance events")
    identity = claim(kind, institution, record_id)
    if kind in {"credential", "registration", "replacement"}:
        owner = (root / "entities/factions/wayfarers-guild.md").read_text()
        require(institution != WAYFARERS or f"`{record_id.casefold()}`" not in owner.casefold(),
                "existing historical credential")
    if kind in FINANCIAL_EVENTS | {"acceptance", "completion", "verification"}:
        fresh_contract(root, record_id)
    validate_ledger(root, current, private=True)
    verify_batch(previous, current, old_file, lambda p: (root / p).read_bytes(), allow_calendar=allow_calendar)
    fresh = [e for e in current["events"][len(previous["events"]):] if e["event_id"] == event_id]
    require(len(fresh) == 1, "expected a fresh Guild event")
    event = fresh[0]
    financial = kind in FINANCIAL_EVENTS
    changes = event["resource_changes"] + event["state_changes"]
    matches = [c for c in changes if c["claim_id"] == identity]
    require(event["event_type"] == ("financial-transaction" if financial else "guild-activity")
            and event["confirmation_status"] == "confirmed" and event["visibility"] == "gm-restricted"
            and event["reconciliation_status"] in {"staged", "reconciled"}
            and event["public_persona_id"] == persona and institution in event["faction_refs"]
            and set(evidence) <= set(event["source_refs"]) and len(matches) == 1
            and matches[0]["owner_path"] == owner_path and (matches[0]["domain"] == "finance") == financial,
            "mismatched institution, receipt, evidence or authority")
    if financial:
        require(transaction_id and {"path": owner_path, "id": transaction_id} in
                event["financial_transaction_refs"], "missing original transaction")
    for e in current["events"]:
        if e["event_id"] != event_id:
            require(all(c["claim_id"] != identity for c in e["state_changes"] + e["resource_changes"]),
                    "duplicate Guild effect")

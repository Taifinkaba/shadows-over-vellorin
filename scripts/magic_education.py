"""Review source-scoped education, reading access and staged outcomes."""
from dataclasses import dataclass
from pathlib import Path
import re
import json

from jsonschema import Draft202012Validator

if __package__:
    from .agency import tick, transition
    from .reconcile_events import verify_batch
    from .shared_events import validate_ledger
    from .validate import read_json, repository_file, require
else:
    from agency import tick, transition
    from reconcile_events import verify_batch
    from shared_events import validate_ledger
    from validate import read_json, repository_file, require

REF = Path("state/magic/education-references.json")
FORM_STAGES = ("Foundation", "Practitioner", "Specialization", "Expert", "Master", "Grandmaster")
EDUCATIONAL_OUTCOMES = {"application", "admission", "enrollment", "attendance", "examination",
                        "course-completion", "graduation", "qualification", "license", "scholarship",
                        "instructor-agreement", "book-access", "book-acquisition", "study"}
ACCESS_MODES = {"on-site", "loan", "copy", "translation", "private-study", "supervised"}


@dataclass(frozen=True)
class ReadingGrant:
    actor: str
    persona: str
    book: str
    mode: str
    source_ref: str
    custodian_approved: bool
    content_verified: bool
    language_supported: bool
    prerequisites_met: bool


def reading_review(grant, *, actor, persona, book, verified_sources):
    """Review a particular reading opportunity without acquiring a book or spell."""
    require((actor, persona, book) == (grant.actor, grant.persona, grant.book),
            "reading grant belongs to another context")
    require(grant.mode in ACCESS_MODES and grant.source_ref in verified_sources and grant.custodian_approved,
            "book access needs a verified permission")
    ready = grant.content_verified and grant.language_supported and grant.prerequisites_met
    return {"mode": grant.mode, "study_ready": ready, "source_ref": grant.source_ref}


def license_review(*, actual_activity, actual_jurisdiction, permission, as_of, verified_sources):
    """Evaluate only a recognized, authentic permission for its exact professional scope."""
    if not permission or permission["status"] != "active":
        return "unverified"
    if (permission["activity"], permission["jurisdiction"]) != (actual_activity, actual_jurisdiction):
        return "outside-scope"
    if permission["source_ref"] not in verified_sources:
        return "unverified"
    moment = tick(as_of)
    issued = tick(permission["issued"])
    expiry = tick(permission["expires"])
    if moment is None or issued is None or moment < issued:
        return "unverified"
    if expiry is None and permission.get("duration_verified") is not True:
        return "unverified"
    if expiry is not None and moment >= expiry:
        return "expired"
    return "within-scope"


@dataclass(frozen=True)
class EducationReceipt:
    event_id: str
    actor: str
    kind: str
    outcome_ref: str
    evidence_refs: tuple[str, ...]
    sequence: int
    timestamp: tuple[int, int, str]
    financial_ids: tuple[str, ...]
    inventory_ids: tuple[str, ...]


def stage_education(*, event_id, actor, kind, outcome_ref, evidence_refs, sequence, at, context,
                    financial_ids=(), inventory_ids=()):
    require(context["authorized_play"] is True and context["outcome_verified"] is True,
            "education requires an actual authorized outcome")
    require(kind in EDUCATIONAL_OUTCOMES and actor in context["authorized_actors"] and event_id and outcome_ref
            and type(sequence) is int and sequence > 0 and tick(at) is not None, "invalid education identity or timestamp")
    require(evidence_refs and set(evidence_refs) <= set(context["evidence"]), "education evidence is unresolved")
    require(context["prerequisites_verified"] and context["access_verified"], "education access or prerequisites missing")
    if kind in {"admission", "enrollment", "instructor-agreement"}:
        require(context.get("capacity_verified") is True and context.get("consent_verified") is True,
                "actual agreement and availability required")
    if kind in {"qualification", "license", "graduation", "scholarship"}:
        require(outcome_ref in context.get("authority_outcomes", ()), "outcome lacks a competent authority")
    require(len(financial_ids) == len(set(financial_ids)) and set(financial_ids) <= set(context.get("payments", ())),
            "unverified or duplicate payment")
    require(len(inventory_ids) == len(set(inventory_ids)) and set(inventory_ids) <= set(context.get("inventory", ())),
            "unverified or duplicate inventory movement")
    if kind == "book-acquisition":
        require(inventory_ids, "acquisition requires the actual physical or established inventory owner")
    return EducationReceipt(event_id, actor, kind, outcome_ref, tuple(evidence_refs), sequence,
                            (at["year"], at["day"], at["time"]), tuple(financial_ids), tuple(inventory_ids))


def reconcile_education(root, receipt, ledger, *, previous, old_file, allow_calendar=False):
    validate_ledger(root, ledger, private=True)
    verify_batch(previous, ledger, old_file, lambda path: (root / path).read_bytes(),
                 allow_calendar=allow_calendar)
    matches = [e for e in ledger["events"][len(previous["events"]):] if e["event_id"] == receipt.event_id]
    require(len(matches) == 1, "education receipt requires a new shared event")
    e = matches[0]
    stamp = tuple(e[k] for k in ("campaign_year", "campaign_day", "campaign_time"))
    changes = (*e["state_changes"], *e["resource_changes"])
    require(e["reconciliation_status"] in {"staged", "reconciled"} and e["visibility"] != "public"
            and stamp == receipt.timestamp and e["chronological_sequence"] == receipt.sequence
            and receipt.actor in e["affected_entity_ids"]
            and set(receipt.evidence_refs) <= set(e["source_refs"])
            and any(c["claim_id"] == f"education-{receipt.outcome_ref}"
                    and c["domain"] in {"magic", "character", "faction", "guild", "finance", "inventory", "research"}
                    for c in changes),
            "shared event disagrees with education receipt")
    require(set(receipt.financial_ids) == {r["id"] for r in e["financial_transaction_refs"]}
            and set(receipt.inventory_ids) == {r["id"] for r in e["inventory_transaction_refs"]},
            "education receipt and owner transactions disagree")
    for refs, domain in (("financial_transaction_refs", "finance"), ("inventory_transaction_refs", "inventory")):
        require(all(any(c["domain"] == domain and c["owner_path"] == ref["path"] for c in changes)
                    for ref in e[refs]), "linked educational effect lacks its owner change")
    return receipt


def independent_instruction(before, after, *, agency_inputs, instructor_available, materials_available):
    require(instructor_available and materials_available, "instruction requires available instructor and resources")
    return transition(before, after, **agency_inputs)


def education_context(root, persona, *, observer=None, institution=None, book=None,
                      review=False, verified_access=(), form=None):
    root = Path(root)
    data = read_json(root / REF)
    trusted = observer == "gm" and review
    institutions = [r for r in data["institutions"] if institution == r["institution_id"]]
    result = {"institutions": institutions if trusted else [], "book_references": []}
    if trusted and institution:
        result["role_evidence"] = [r for r in data["role_evidence"] if r["institution_id"] == institution]
    if form:
        authority = read_json(root / "state/magic/authority-references.json")
        result["proposed_forms"] = [r | {"status": "prospective"} for r in authority["forms"]
                                    if form.casefold() in {r["form"].casefold(), r["title"].casefold()}]
    if not book:
        return result
    for row in data["books"]:
        if book.casefold() not in {row["book_id"], row["title"].casefold()}:
            continue
        if trusted:
            historical = historical_grimoires(root).get(row["title"]) if row["collection"] == "institute-aeromancy" else None
            result["book_references"].append(row | {"historical_acquisition_cp": historical})
        elif (observer == "player" and (persona, row["book_id"]) in verified_access):
            result["book_references"].append({key: row[key] for key in ("book_id", "title", "record_status")})
    if trusted:
        proposals = read_json(root / "state/magic/proposal-catalog.json")["books"]
        result["proposed_sourcebooks"] = [{k: r[k] for k in ("sourcebook_id", "title", "discipline_id", "adoption_status")}
             for r in proposals if book.casefold() in {r["sourcebook_id"], r["title"].casefold()}]
    return result


def historical_grimoires(root):
    path = repository_file(root, "entities/factions/sovereign-research-consortium.md", "grimoire acquisition owner")
    block = re.search(r"```aeromancy-library-acquisitions\n(.*?)\n```", path.read_text(), re.S)
    require(block is not None, "missing grimoire acquisition scope")
    return json.loads(block[1])


def validate_education(root):
    if not (root / REF).is_file():
        return
    data = read_json(root / REF)
    schema = read_json(root / "state/magic/education-schema.json")
    Draft202012Validator.check_schema(schema)
    error = next(Draft202012Validator(schema).iter_errors(data), None)
    require(error is None, error.message if error else "")
    index = {r["id"]: r for r in read_json(root / "index.json")["entries"]}
    for key, field in (("institutions", "institution_id"), ("books", "book_id")):
        ids = [row[field] for row in data[key]]
        require(len(set(ids)) == len(ids), "duplicate educational reference")
        for row in data[key]:
            owner = index.get(row["authority_id"])
            require(owner and owner["path"] == row["source_ref"] and owner["visibility"] != "gm-secret",
                    "invalid educational owner or publication scope")
            source = repository_file(root, row["source_ref"], "educational evidence")
            require(row["source_quote"] in source.read_text(), "educational evidence text missing")
    institutions = {r["institution_id"]: r for r in data["institutions"]}
    keys = set()
    for role in data["role_evidence"]:
        subject = index.get(role["subject_id"])
        institution = institutions.get(role["institution_id"])
        key = (role["institution_id"], role["subject_id"], role["role"])
        require(key not in keys and subject and subject["visibility"] != "gm-secret" and institution
                and role["source_ref"] in {subject["path"], institution["source_ref"]},
                "invalid or duplicate student or instructor evidence")
        keys.add(key)
        repository_file(root, role["source_ref"], "educational role evidence")
    titles = {row["title"] for row in data["books"] if row["collection"] == "institute-aeromancy"}
    require(titles == historical_grimoires(root).keys() and len(titles) == 9, "inaccurate Institute grimoire references")
    forms = read_json(root / "state/magic/authority-references.json")["forms"]
    require(tuple(row["title"] for row in forms) == FORM_STAGES, "education forms differ from their authority")
    for ref in data["integration_refs"]:
        repository_file(root, ref, "education workflow reference")

    comparisons = read_json(root / "state/magic/education-balancing.json")
    require(comparisons["active_campaign_rules"] is False and comparisons["currency"] == "cp",
            "synthetic costs cannot be payable")
    for row in comparisons["examples"]:
        keys = ("direct", "materials", "travel", "support", "learner_net")
        require(all(type(row[k]) is int and row[k] >= 0 for k in keys)
                and row["direct"] + row["materials"] + row["travel"] - row["support"] == row["learner_net"],
                "invalid synthetic educational comparison")

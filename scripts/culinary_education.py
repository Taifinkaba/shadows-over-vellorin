"""Review individual teaching, practice and assessed culinary advancement."""
from dataclasses import dataclass, field

if __package__:
    from .campaign_calendar import CampaignMoment
    from .culinary_system import Evidence
    from .magic_education import reading_review, license_review, stage_education
    from .validate import require
else:
    from campaign_calendar import CampaignMoment
    from culinary_system import Evidence
    from magic_education import reading_review, license_review, stage_education
    from validate import require

PRACTICAL = {"apprenticeship", "guided-instruction", "practice", "kitchen-work", "examination",
             "competition", "experimentation", "recipe-development"}
INSTRUCTED = {"observation", "apprenticeship", "guided-instruction"}
READING = {"textbook-reading", "recipe-study"}
COMPETENT = {"competent", "advanced", "mastered"}


@dataclass(frozen=True)
class LearningEvidence:
    id: str
    actor: str
    persona: str
    method: str
    start: CampaignMoment | None
    end: CampaignMoment | None
    proof: Evidence
    technique: str | None = None
    recipe: str | None = None
    outcome: str | None = None
    quality: str | None = None
    feedback_ref: str | None = None
    reading: dict | None = None
    instructor: Evidence = Evidence()
    equipment: Evidence = Evidence()
    assessed_stage: str | None = None
    study_points: int | None = None


def review_learning(catalog, education, evidence, *, actor, persona, authorized, previous_ids=(),
                    verified_sources=()):
    require(evidence.id and evidence.id not in previous_ids and (actor, persona) == (evidence.actor, evidence.persona),
            "duplicate or mismatched learning evidence")
    require(evidence.method in education["methods"], "unknown culinary learning method")
    require(evidence.technique is None or evidence.technique in catalog.ids("techniques"), "unknown technique")
    require(evidence.quality is None or evidence.quality in catalog.ids("dish_qualities"), "unknown dish quality")
    require(evidence.outcome in (None, "demonstrated", "failed", "observed", "completed"), "unknown training outcome")
    require(evidence.assessed_stage is None or evidence.assessed_stage in education["technique_stages"],
            "unknown technique stage")
    require(evidence.study_points is None or type(evidence.study_points) is int and evidence.study_points >= 0,
            "invalid reviewed study points")
    require(evidence.recipe is None or catalog.recipes.get(evidence.recipe, {}).get("status") == "established",
            "practice requires an established recipe reference")
    practical = evidence.method in PRACTICAL
    magical = any(t["id"] == evidence.technique and t["status"] == "research-only"
                  for t in catalog.classifications["techniques"])
    ready = (authorized is True and evidence.proof.value is True
             and set(evidence.proof.refs) <= set(verified_sources)
             and isinstance(evidence.start, CampaignMoment) and isinstance(evidence.end, CampaignMoment)
             and evidence.end > evidence.start
             and (evidence.method not in INSTRUCTED or evidence.instructor.value is True)
             and (not practical or evidence.equipment.value is True and not magical)
             and evidence.outcome is not None)
    if evidence.method in READING:
        reading = evidence.reading
        ready = bool(ready and reading and reading.get("study_ready") is True
                     and (reading.get("actor"), reading.get("persona")) == (actor, persona)
                     and reading.get("source_ref") in verified_sources)
    if evidence.assessed_stage in COMPETENT:
        ready = ready and practical and evidence.outcome == "demonstrated" and bool(evidence.feedback_ref)
    return {"status": "reviewable" if ready else "unresolved", "id": evidence.id, "actor": actor,
            "persona": persona, "channel": "practice" if practical else "theory", "recipe": evidence.recipe,
            "technique": evidence.technique, "outcome": evidence.outcome if ready else None,
            "quality": evidence.quality if ready else None, "feedback_ref": evidence.feedback_ref if ready else None,
            "assessed_stage": evidence.assessed_stage if ready else None,
            "study_points": evidence.study_points if ready else None,
            "source_refs": evidence.proof.refs if ready else ()}


def review_book(catalogs, book_id, *, actor, persona, copy, grant, verified_sources=()):
    book = catalogs["books"].get(book_id)
    if book is None or copy is None or copy.definition_id != book_id or not copy.owner or grant is None:
        return {"status": "unresolved", "study_ready": None}
    # The original reading workflow binds permission to a particular copy.
    check = reading_review(grant, actor=actor, persona=persona, book=copy.item_id,
                           verified_sources=verified_sources)
    return {"status": "accessible", "book": book_id, "actor": actor, "persona": persona, **check}


def review_rank(education, *, actor, persona, current_rank, proposed_rank, claim_id, reviews=(),
                assessment=Evidence(), threshold=None, previous_ids=(), verified_sources=()):
    ranks = [row["id"] for row in education["ranks"]]
    require(current_rank is None or current_rank in ranks, "unknown current rank reference")
    require(proposed_rank in ranks and claim_id and claim_id not in previous_ids, "invalid or repeated rank claim")
    require((current_rank is None or ranks.index(proposed_rank) == ranks.index(current_rank) + 1),
            "rank advancement requires the next recorded rank")
    qualifying = tuple(r for r in reviews if r["status"] == "reviewable" and (r["actor"], r["persona"]) == (actor, persona))
    require(len({r["id"] for r in qualifying}) == len(qualifying)
            and not {r["id"] for r in qualifying} & set(previous_ids), "duplicate assessment evidence")
    points = sum(r.get("study_points") or 0 for r in qualifying)
    if threshold is not None:
        require(type(threshold["points"]) is int and threshold["points"] >= 0 and threshold.get("source_ref")
                and type(threshold.get("approved")) is bool, "invalid sourced study threshold")
    # An unsanctioned numerical threshold can be compared in design review only.
    threshold_met = None if threshold is None else points >= threshold["points"]
    approved_threshold_met = (threshold is None or threshold["approved"] and threshold_met
                              and threshold["source_ref"] in verified_sources)
    evidence_complete = (assessment.value is True and approved_threshold_met
                         and any(r["channel"] == "practice" and r["outcome"] == "demonstrated" for r in qualifying))
    return {"status": "reviewable" if evidence_complete else "unresolved", "claim_id": claim_id,
            "actor": actor, "persona": persona, "current_rank": current_rank, "proposed_rank": proposed_rank,
            "points_under_review": points, "threshold_met": threshold_met, "source_refs": assessment.refs,
            "evidence_ids": tuple(r["id"] for r in qualifying)}


def recipe_familiarity(catalog, recipe, *, actor, persona, discoveries=(), reviews=(), practice=Evidence(),
                       mastery=Evidence(), signature=Evidence()):
    definition = catalog.recipes.get(recipe)
    require(definition is not None and definition["status"] == "established", "recipe familiarity needs an established recipe")
    knowledge = {d.knowledge for d in discoveries if d.persona == persona and d.recipe_id == recipe
                 and d.discovery_ref == definition["discovery_ref"] and d.evidence_ref
                 and d.knowledge in catalog.ids("recipe_knowledge")}
    rows = [r for r in reviews if r["status"] == "reviewable" and
            (r["actor"], r["persona"], r["recipe"]) == (actor, persona, recipe)]
    require(len({r["id"] for r in rows}) == len(rows), "duplicate recipe evidence")
    attempts = [r for r in rows if r["channel"] == "practice"]
    successes = [r for r in attempts if r["outcome"] == "demonstrated"]
    mastered = bool(mastery.value is True and successes)
    return {"recipe": recipe, "known": bool(knowledge - {"unknown-recipe"}) or bool(rows),
            "instructions_accessible": "accessible-recipe-instructions" in knowledge,
            "theoretical": "theoretical-understanding" in knowledge or any(r["channel"] == "theory" for r in rows),
            "attempts": len(attempts), "demonstrations": len(successes),
            "failed_attempts": sum(r["outcome"] == "failed" for r in attempts),
            "quality": tuple(r["quality"] for r in attempts if r["quality"] is not None),
            "techniques": tuple(dict.fromkeys(r["technique"] for r in rows if r["technique"])),
            "feedback_refs": tuple(r["feedback_ref"] for r in attempts if r["feedback_ref"]),
            "practiced": practice.value is True and bool(attempts), "mastered": mastered,
            "signature": mastered and len(successes) > 1 and signature.value is True}


def competence_evidence(catalog, education, *, rank_review=None, techniques=()):
    """Adapt reviewed findings into PR #111's individual preparation prerequisites."""
    ranks = [r["id"] for r in education["ranks"]]
    evidence = {}
    if rank_review is not None:
        rank, rated = rank_review
        require(rank in ranks and rated.value is True, "rank requires affirmative evidence")
        evidence.update(dict.fromkeys(ranks[:ranks.index(rank) + 1], rated))
    by_id = {r["id"]: r for r in catalog.classifications["techniques"]}
    for technique, stage, rated in techniques:
        require(technique in by_id and stage in education["technique_stages"], "invalid technique assessment")
        if by_id[technique]["status"] != "research-only" and stage in COMPETENT and rated.value is True:
            evidence[technique] = rated
    return evidence


def qualification_review(*, activity, jurisdiction, permission, at, verified_sources=()):
    """Review a professional or instructor permission with the existing scope and expiry rules."""
    return license_review(actual_activity=activity, actual_jurisdiction=jurisdiction, permission=permission,
                          as_of=at, verified_sources=verified_sources)


def stage_culinary_assessment(review, *, event_id, kind, sequence, at, context, previous_ids=()):
    """Adapt an independently authorized assessment to the existing owner receipt format."""
    ident = review.get("claim_id") or review["id"]
    require(review["status"] == "reviewable" and event_id not in previous_ids and ident not in previous_ids
            and review["persona"] == context.get("active_persona")
            and kind in {"study", "examination", "qualification", "license", "instructor-agreement"},
            "culinary assessment requires checked evidence, an authorized persona and a fresh claim")
    return stage_education(event_id=event_id, actor=review["actor"], kind=kind, outcome_ref=ident,
                           evidence_refs=review["source_refs"], sequence=sequence, at=at.stamp(), context=context)

"""Review evidence and stage one advancement dimension without posting gameplay."""
from dataclasses import dataclass, replace
from pathlib import Path
import re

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

REF = Path("state/magic/progression-references.json")
DIMENSIONS = {"discipline-mastery", "specialized-mastery", "spell-proficiency", "combination-proficiency",
              "theory", "learned", "certification"}
PRACTICAL = DIMENSIONS - {"theory"}


@dataclass(frozen=True)
class Track:
    owner: str
    subject: str
    dimension: str
    level: int
    maximum: int
    scale: str = "standard"


@dataclass(frozen=True)
class Training:
    activity_id: str
    actor: str
    subject: str
    start: dict
    end: dict
    method: str
    physical_minutes: int = 0
    subjective_minutes: int = 0
    source_ref: str | None = None
    mana_expenditure: tuple = ()
    equipment_refs: tuple = ()
    material_refs: tuple = ()
    completed: bool = False
    interrupted: bool = False


@dataclass(frozen=True)
class Assessment:
    assessment_id: str
    actor: str
    subject: str
    outcome: str
    authority: str
    tested_scope: tuple
    approved_scope: tuple
    evidence_refs: tuple


@dataclass(frozen=True)
class Receipt:
    event_id: str
    assessment_id: str
    sequence: int
    before: Track
    after: Track
    activity_id: str
    timestamp: tuple
    evidence_refs: tuple
    approved_scope: tuple


def training_times(activity, *, verified_methods):
    start, end = tick(activity.start), tick(activity.end)
    require(start is not None and end is not None and end >= start, "training requires actual campaign minutes")
    external = end - start
    for minutes in (activity.physical_minutes, activity.subjective_minutes):
        require(type(minutes) is int and minutes >= 0, "invalid training duration")
    require(activity.physical_minutes <= external, "physical practice exceeds elapsed campaign time")
    if activity.method == "ordinary":
        require(activity.subjective_minutes <= external, "unverified accelerated cognition")
    else:
        require(activity.method in verified_methods and activity.source_ref, "unverified training method")
        # The excerpt supplied by the caller is the supported ceiling for the actual use.
        allowed_minutes = verified_methods[activity.method]
        require(type(allowed_minutes) is int and activity.subjective_minutes <= allowed_minutes,
                "subjective training exceeds supported conditions")
    return {"external": external, "physical": activity.physical_minutes, "subjective": activity.subjective_minutes}


def stage_advancement(track, activity, assessment, *, event_id, sequence, context, previous=()):
    require(context["authorized_play"] is True and context["approved_outcome"] is True, "advancement requires authorized played outcome")
    require(event_id and type(sequence) is int and sequence > 0 and assessment.assessment_id and activity.activity_id,
            "missing advancement identity")
    require(track.dimension in DIMENSIONS and type(track.maximum) is int and type(track.level) is int
            and 0 <= track.level < track.maximum, "invalid or completed advancement track")
    if track.scale == "standard":
        require(track.maximum == 5 and track.dimension in {"discipline-mastery", "spell-proficiency", "combination-proficiency"},
                "standard mastery is capped at five")
    else:
        require((track.subject, track.dimension, track.scale, track.maximum) in context["verified_scales"],
                "unsupported specialized scale")
    require((track.owner, track.subject) == (activity.actor, activity.subject) == (assessment.actor, assessment.subject),
            "training or assessment targets a different owner or track")
    times = training_times(activity, verified_methods=context.get("verified_methods", {}))
    require(activity.completed and not activity.interrupted and assessment.outcome == "demonstrated",
            "training did not demonstrate advancement")
    require(context["prerequisites_met"] and context["resources_verified"] and context["access_verified"],
            "training prerequisites, access or resource evidence missing")
    require(assessment.authority in context["valid_authorities"] and assessment.evidence_refs
            and set(assessment.evidence_refs) <= set(context["verified_evidence"]), "unsupported assessment authority or evidence")
    expenditures = dict(activity.mana_expenditure)
    require(len(expenditures) == len(activity.mana_expenditure), "duplicate training resource pool")
    for pool, debit in expenditures.items():
        limit = context.get("available_mana_by_pool", {}).get(pool)
        require(type(limit) is int and type(debit) is int and 0 <= debit <= limit,
                "training exceeds an available independent mana pool")
    if track.dimension in PRACTICAL:
        require(context["scoped_practical_evidence"], "theory alone does not support practical progression")
    if track.dimension == "certification":
        require(assessment.approved_scope and set(assessment.approved_scope) <= set(assessment.tested_scope),
                "certification exceeds demonstrated effects")
    require(times["external"] > 0 or context.get("instantaneous_evidence"), "no verified duration or instantaneous demonstration")
    require(all(p.event_id != event_id and p.assessment_id != assessment.assessment_id
                and (p.activity_id != activity.activity_id or p.before.dimension != track.dimension)
                and p.sequence < sequence for p in previous), "duplicate or out-of-order advancement")
    return Receipt(event_id, assessment.assessment_id, sequence, track, replace(track, level=track.level + 1),
                   activity.activity_id, tuple(activity.end[k] for k in ("year", "day", "time")),
                   assessment.evidence_refs, assessment.approved_scope)


def reconcile_advancement(root, track, receipt, ledger, *, previous, old_file, allow_calendar=False):
    require(track == receipt.before, "stale advancement track")
    validate_ledger(root, ledger, private=True)
    verify_batch(previous, ledger, old_file, lambda path: (root / path).read_bytes(), allow_calendar=allow_calendar)
    existing = {e["event_id"] for e in previous["events"]}
    records = [e for e in ledger["events"] if e["event_id"] == receipt.event_id and e["event_id"] not in existing]
    require(len(records) == 1, "advancement needs one new shared event")
    event = records[0]
    owner_path = next((r["path"] for r in read_json(root / "index.json")["entries"]
                       if r["id"] == receipt.before.owner), None)
    require(event["event_type"] == "magical-training" and event["reconciliation_status"] in {"staged", "reconciled"} and event["visibility"] != "public"
            and event["chronological_sequence"] == receipt.sequence
            and tuple(event[k] for k in ("campaign_year", "campaign_day", "campaign_time")) == receipt.timestamp
            and receipt.before.owner in event["affected_entity_ids"]
            and set(receipt.evidence_refs) <= set(event["source_refs"])
            and any(c["domain"] == "magic"
                    and c["owner_path"] in {owner_path, "state/theron-capabilities.json", *receipt.evidence_refs}
                    and c["claim_id"] == f"advancement-{receipt.assessment_id}"
                    for c in (*event["state_changes"], *event["resource_changes"])),
            "advancement receipt disagrees with reconciled magical owner")
    return receipt.after


def independent_training(before, after, *, agency_inputs, instruction, resources):
    require(instruction and resources, "independent training requires opportunity and resources")
    return transition(before, after, **agency_inputs)


def progression_context(root, *, observer=None, subject=None):
    if observer != "gm" or not subject:
        return {"progression_references": []}
    root = Path(root)
    data = read_json(root / REF)
    rows = []
    for row in [r for r in data["tracks"] if subject in (r["track_id"], r["owner_id"])][:12]:
        source = repository_file(root, row["source_ref"], "progression source").read_text()
        readings = re.findall(rf"{re.escape(row['label'])} *(?:\| *)?([1-9][0-9]*)/{row['denominator']}", source)
        levels = {int(value) for value in readings if int(value) <= row["denominator"]}
        rows.append(row | {"unambiguous_source_level": next(iter(levels)) if len(levels) == 1 else None})
    return {"progression_references": rows,
            "certification_references": [row for row in data["certifications"] if subject == row["subject"]][:12]}


def validate_progression(root):
    if not (root / REF).is_file():
        return
    from jsonschema import Draft202012Validator

    data = read_json(root / REF)
    schema = read_json(root / "state/magic/progression-schema.json")
    Draft202012Validator.check_schema(schema)
    error = next(Draft202012Validator(schema).iter_errors(data), None)
    require(error is None, error.message if error else "")
    index = {r["id"]: r for r in read_json(root / "index.json")["entries"]}
    keys = set()
    for row in data["tracks"]:
        require(row["track_id"] not in keys and row["owner_id"] in index, "duplicate or unknown progression track")
        keys.add(row["track_id"])
        require(row["denominator"] in (3, 5), "unknown referenced mastery scale")
        repository_file(root, row["source_ref"], "mastery source")
    for row in data["certifications"]:
        repository_file(root, row["source_ref"], "certification source")
    for ref in data["integrations"]:
        repository_file(root, ref, "progression integration")

    scenarios = read_json(root / "state/magic/progression-balancing.json")
    require(scenarios["active_campaign_rules"] is False and scenarios["schema_version"] == 1,
            "synthetic comparisons must stay inactive")
    require(all(0 <= r["physical"] <= r["external"] and r["subjective"] >= 0 for r in scenarios["examples"]),
            "invalid synthetic time comparison")

"""Stage injuries and time-based evaluations from resolved evidence."""
from dataclasses import dataclass, replace
from fractions import Fraction

if __package__:
    from .agency import tick
    from .combat_resolution import Receipt, _actor, authorize
    from .validate import require
else:
    from agency import tick
    from combat_resolution import Receipt, _actor, authorize
    from validate import require

MORTALITY = {"alive", "critically-injured", "dying", "stabilized", "recovering", "confirmed-dead"}
EVIDENCE = {"missing", "presumed-dead", "death-unconfirmed", "confirmed-dead"}


@dataclass(frozen=True)
class Injury:
    injury_id: str
    actor_id: str
    originating_event_id: str
    injury_type: str
    affected_region: str | None
    severity: str
    source_refs: tuple[str, ...]
    functional_effects: tuple[str, ...] = ()
    deterioration_conditions: tuple[str, ...] = ()
    treatment_refs: tuple[str, ...] = ()
    stabilization_status: str = "untreated"
    recovery_progress: str | None = None
    lasting_effects: tuple[str, ...] = ()


@dataclass(frozen=True)
class Deterioration:
    deterioration_id: str
    originating_injury_id: str
    start_time: dict
    rule_ref: str | None = None
    progression_interval: int | None = None
    remaining_survival_duration: int | None = None
    stabilization_conditions: tuple[str, ...] = ()
    applicable_resistances: tuple[str, ...] = ()
    treatment_status: str = "untreated"
    last_resolved_event: str | None = None
    next_evaluation: dict | None = None


def stage_condition(encounter, *, event_id, sequence, action_ref, actor, target, rule_ref, context,
                    origin_ref=None, environment_events=(), injuries=(), consciousness=None,
                    function=None, mortality=None, confirmation_ref=None):
    authorize(context, actor, target, (rule_ref,))
    _actor(encounter, actor)
    before = _actor(encounter, target)
    require(before.mortality != "confirmed-dead", "confirmed deaths are permanent")
    require(consciousness in {None, "conscious", "unconscious", "magical-sleep"}, "invalid consciousness")
    require(function in {None, "alert", "impaired", "restrained", "incapacitated", "recovering"}, "invalid function")
    require(mortality is None or mortality in MORTALITY, "uncertainty belongs to evidence, not physiology")
    supported = any(r.event_id == origin_ref and r.target_id == target
                    and r.outcome in {"hit", "critical"} and r.detail[-2] > 0 for r in encounter.receipts)
    supported |= any(event["event_id"] == origin_ref and target in event["affected_entity_ids"]
                     and event["event_type"] in {"combat", "injury", "ecological-development", "travel-encounter"}
                     and event["confirmation_status"] == "confirmed"
                     and event["reconciliation_status"] in {"staged", "reconciled"}
                     for event in environment_events)
    if injuries or consciousness or function or mortality:
        require(supported or origin_ref in context.get("verified_condition_origins", ()),
                "condition lacks target-specific resolved evidence")
    if mortality == "confirmed-dead":
        require(confirmation_ref and confirmation_ref in context.get("verified_death_evidence", ()),
                "confirmed death requires mechanical adjudication or established evidence")
    injury_ids = {i.injury_id for i in injuries}
    require(len(injury_ids) == len(injuries) and not injury_ids & {i.injury_id for i in before.injuries},
            "duplicate injury")
    require(all(i.actor_id == target and i.originating_event_id == origin_ref and i.injury_id
                and i.source_refs and set(i.source_refs) <= set(context["verified_rules"]) for i in injuries),
            "invalid injury provenance")
    after = replace(before, consciousness=consciousness or before.consciousness,
                    functional_status=function or before.functional_status,
                    mortality=mortality or before.mortality, injuries=(*before.injuries, *injuries))
    return Receipt(event_id, sequence, action_ref, actor, target, (rule_ref,), "condition", before, after,
                   encounter.pools, encounter.pools, (origin_ref, confirmation_ref))


def evaluate_deterioration(condition, as_of, *, verified_rules=()):
    """Report when an injury needs adjudication. Actual effects require a new receipt."""
    start, end = tick(condition.start_time), tick(as_of)
    if start is None or end is None:
        return "timing-unresolved", None
    elapsed = end - start
    require(elapsed >= 0, "evaluation precedes injury")
    if condition.treatment_status in {"stabilized", "resolved"}:
        return "inactive", elapsed
    if not condition.rule_ref or condition.rule_ref not in verified_rules:
        return "timing-unresolved", elapsed
    if condition.next_evaluation is not None:
        due_at = tick(condition.next_evaluation)
        if due_at is None:
            return "timing-unresolved", elapsed
        due = due_at - start
    else:
        due = condition.progression_interval
    require(type(due) is int and due > 0, "verified positive progression interval required")
    return ("pending-adjudication" if elapsed >= due else "pending-time"), elapsed


def synthetic_threshold(max_hp, overflow, *, threshold=None):
    """Compare an optional candidate threshold in isolated balancing fixtures."""
    require(type(max_hp) is int and max_hp > 0 and type(overflow) is int and overflow >= 0,
            "candidate requires verified maximum HP and nonnegative overflow")
    require(threshold is None or isinstance(threshold, Fraction) and threshold > 0, "invalid candidate threshold")
    return None if threshold is None else overflow >= max_hp * threshold


def stage_injury_treatment(encounter, *, event_id, sequence, action_ref, actor, target, injury_id,
                           rule_ref, context, recovery_progress=None, stabilize=False, interrupted=False):
    """Record a completed injury-specific treatment, independent of HP restoration."""
    authorize(context, actor, target, (rule_ref,))
    require(not interrupted and type(stabilize) is bool, "treatment was interrupted or unverified")
    require(_actor(encounter, actor).mortality != "confirmed-dead", "deceased actor cannot treat")
    before = _actor(encounter, target)
    require(before.mortality != "confirmed-dead", "treatment cannot resurrect")
    require(sum(i.injury_id == injury_id for i in before.injuries) == 1, "injury is missing or duplicated")
    require(stabilize or recovery_progress, "treatment has no verified effect")
    injuries = tuple(replace(i, treatment_refs=(*i.treatment_refs, event_id),
                             stabilization_status="stabilized" if stabilize else i.stabilization_status,
                             recovery_progress=recovery_progress or i.recovery_progress)
                     if i.injury_id == injury_id else i for i in before.injuries)
    return Receipt(event_id, sequence, action_ref, actor, target, (rule_ref,), "injury-treated", before,
                   replace(before, injuries=injuries), encounter.pools, encounter.pools, (injury_id,))

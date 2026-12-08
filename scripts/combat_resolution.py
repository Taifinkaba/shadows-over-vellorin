"""Stage sourced tabletop combat receipts. This module never writes campaign files."""
from dataclasses import dataclass, replace
from fractions import Fraction
from math import ceil, floor
from random import Random

if __package__:
    from .magic_combat import spend_preview
    from .campaign_context import permits_ability
    from .validate import require
else:
    from magic_combat import spend_preview
    from campaign_context import permits_ability
    from validate import require

DAMAGE_TYPES = set("slashing piercing blunt fire frost lightning earth water wind poison acid radiant shadow arcane mental spiritual soul gravity spatial celestial void primordial environmental".split())
INTENTS = set("lethal nonlethal restraint disarming defensive suppression repelling capture protection withdrawal surrender".split())


@dataclass(frozen=True)
class Combatant:
    actor_id: str
    hp: int | None
    maximum_hp: int | None
    conditions: tuple[str, ...] = ()
    mortality: str = "alive"
    consciousness: str | None = None
    functional_status: str | None = None
    injuries: tuple = ()


@dataclass(frozen=True)
class Pool:
    owner: str
    pool_id: str
    points: int


@dataclass(frozen=True)
class DamageStep:
    step_id: str
    kind: str
    amount: int
    rule_ref: str
    rounding: str | None = None
    pool_id: str | None = None


@dataclass(frozen=True)
class Receipt:
    event_id: str
    sequence: int
    action_ref: str
    actor_id: str
    target_id: str
    rule_refs: tuple[str, ...]
    outcome: str
    before: Combatant
    after: Combatant
    pools_before: tuple[Pool, ...]
    pools_after: tuple[Pool, ...]
    detail: tuple


@dataclass(frozen=True)
class Encounter:
    encounter_id: str
    participants: tuple[Combatant, ...]
    pools: tuple[Pool, ...] = ()
    receipts: tuple[Receipt, ...] = ()


def d20(rng: Random):
    """Use a session roller or a supplied seeded Random instance for fixtures."""
    return rng.randint(1, 20)


def authorize(context, actor, target, rule_refs):
    require(context["authorized_play"], "combat resolution requires authorized gameplay")
    require(context["prerequisites_met"] and context["positioning_verified"] and context["action_available"],
            "combat prerequisites, positioning and action availability must be verified")
    require(actor in context["authorized_actors"] and target in context["verified_targets"],
            "actor authorization or target verification is missing")
    require(rule_refs and set(rule_refs) <= set(context["verified_rules"]), "unverified combat rule")
    if context.get("persona_policy") is not None:
        require(permits_ability(context["persona_policy"], context.get("persona_action")) is True,
                "persona action is restricted or unverified")


def attack_roll(roll, modifiers, defense, *, tie_hits, critical_faces=(), miss_faces=()):
    """Score against an adjudicated threshold, not against an inferred DEF conversion."""
    require(type(roll) is int and 1 <= roll <= 20, "invalid d20 result")
    require(all(type(v) is int for v in modifiers.values()), "invalid attack modifier")
    require(type(defense) is int and type(tie_hits) is bool, "unresolved defense threshold or tie rule")
    require(all(type(face) is int and 1 <= face <= 20 for face in (*critical_faces, *miss_faces))
            and not set(critical_faces) & set(miss_faces), "invalid critical or forced-miss rule")
    total = roll + sum(modifiers.values())
    hit = roll not in miss_faces and (total >= defense if tie_hits else total > defense)
    return total, "critical" if hit and roll in critical_faces else "hit" if hit else "miss"



def sourced_check(roll, modifiers, *, tie_succeeds, context, actor, target, rule_ref,
                  threshold=None, opposing_roll=None, opposing_modifiers=None):
    """Resolve a verified defense, ability check, saving throw or opposed roll."""
    authorize(context, actor, target, (rule_ref,))
    require((threshold is None) != (opposing_roll is None), "check needs exactly one defense basis")
    opponent = None
    if opposing_roll is not None:
        require(opposing_modifiers is not None and type(opposing_roll) is int and 1 <= opposing_roll <= 20
                and all(type(value) is int for value in opposing_modifiers.values()), "invalid opposing roll or modifiers")
        threshold = opposing_roll + sum(opposing_modifiers.values())
        opponent = {"roll": opposing_roll, "modifiers": dict(opposing_modifiers), "total": threshold}
    total, result = attack_roll(roll, modifiers, threshold, tie_hits=tie_succeeds)
    return {"rule_ref": rule_ref, "roll": roll, "modifiers": dict(modifiers), "total": total,
            "threshold": threshold, "opponent": opponent, "succeeded": result == "hit"}

def paid(pools, owner, pool_id, points):
    require(sum(p.owner == owner and p.pool_id == pool_id for p in pools) == 1, "unverified or duplicated finite pool")
    return tuple(replace(p, points=spend_preview(p.points, points)) if p.owner == owner and p.pool_id == pool_id else p
                 for p in pools)


def effective_mana_cost(points, *, quoted="effective", ordinary_personal=False, rounding=None):
    require(type(points) is int and points >= 0, "invalid MP tariff")
    require(quoted in {"effective", "full-cost", "base"}, "unverified MP tariff kind")
    if quoted != "base" or not ordinary_personal:
        return points
    value = Fraction(points * 3, 5)
    return rounded(value, rounding)


def rounded(value, rounding):
    if value.denominator == 1:
        return int(value)
    require(rounding in {"down", "up"}, "fractional outcome needs an approved rounding rule")
    return floor(value) if rounding == "down" else ceil(value)


def _actor(encounter, ident):
    participants = [p for p in encounter.participants if p.actor_id == ident]
    require(len(participants) == 1, "participant is missing or duplicated")
    return participants[0]


def _damage(points, pools, target, steps):
    require(type(points) is int and points >= 0, "invalid raw damage")
    require(len({s.step_id for s in steps}) == len(steps), "duplicate mitigation")
    require(sum(s.kind == "resistance" for s in steps) <= 1, "resistance stacking needs separate adjudication")
    barriers = [s.pool_id for s in steps if s.kind == "barrier"]
    require(len(set(barriers)) == len(barriers), "duplicate barrier use")
    log = []
    for step in steps:
        before = points
        require(type(step.amount) is int and step.amount >= 0, "invalid mitigation amount")
        if step.kind == "resistance":
            require(step.amount <= 100, "invalid resistance percentage")
            points = rounded(Fraction(points * (100 - step.amount), 100), step.rounding)
        elif step.kind == "barrier":
            barrier = [p for p in pools if p.owner == target and p.pool_id == step.pool_id]
            require(len(barrier) == 1, "unverified barrier")
            absorbed = min(points, barrier[0].points, step.amount)
            pools = paid(pools, target, step.pool_id, absorbed)
            points -= absorbed
        else:
            require(step.kind == "reduction", "unsupported mitigation")
            points = max(0, points - step.amount)
        log.append((step.step_id, step.kind, before - points))
    return points, pools, tuple(log)


def stage_attack(encounter, *, event_id, sequence, action_ref, actor, target, intent, damage_type, raw_damage,
                 roll, modifiers, threshold, tie_hits, rule_ref, context, steps=(), critical_faces=(),
                 miss_faces=(), preempted=False, reaction_rule=None, activation=None):
    """Apply only the explicitly supplied, verified trigger order to a prospective receipt."""
    require(intent in INTENTS and damage_type in DAMAGE_TYPES, "unknown intent or damage classification")
    require(not preempted or reaction_rule, "a verified automatic trigger is required")
    steps = tuple(steps)
    sources = (rule_ref, *(step.rule_ref for step in steps), *((reaction_rule,) if reaction_rule else ()))
    authorize(context, actor, target, sources)
    require(not (actor == target and preempted), "invalid pre-hit redirect")
    attacker = _actor(encounter, actor)
    defender = _actor(encounter, target)
    require(attacker.mortality != "confirmed-dead" and defender.mortality != "confirmed-dead",
            "confirmed death is permanent")
    require(type(raw_damage) is int and raw_damage >= 0, "invalid raw damage")
    require(type(preempted) is bool, "invalid reaction outcome")
    pools = encounter.pools
    if activation is not None:
        owner, pool_id, cost = activation
        require(type(cost) is int and cost >= 0, "invalid activation cost")
        require((owner, pool_id) in context.get("available_pools", ()), "inaccessible activation pool")
        pools = paid(pools, owner, pool_id, cost)
    if preempted:
        outcome, total = "interposed", None
    else:
        total, outcome = attack_roll(roll, modifiers, threshold, tie_hits=tie_hits,
                                     critical_faces=critical_faces, miss_faces=miss_faces)
    damage, mitigation = 0, ()
    changed = defender
    if outcome in {"hit", "critical"}:
        require(type(defender.hp) is int and defender.hp >= 0, "current HP is unverified")
        damage, pools, mitigation = _damage(raw_damage, pools, target, steps)
        changed = replace(defender, hp=max(0, defender.hp - damage))
    # Intent and zero HP never manufacture unconsciousness, an injury, or death.
    overflow = max(0, damage - defender.hp) if damage else 0
    return Receipt(event_id, sequence, action_ref, actor, target, sources, outcome, defender, changed,
                   encounter.pools, pools, (intent, damage_type, roll if not preempted else None,
                                            tuple(sorted(modifiers.items())), threshold, total,
                                            raw_damage if outcome in {"hit", "critical"} else 0,
                                            mitigation, damage, overflow))


def stage_recovery(encounter, *, event_id, sequence, action_ref, actor, target, hp_restored, stabilize,
                   rule_ref, context, activation=None, interrupted=False):
    authorize(context, actor, target, (rule_ref,))
    require(not interrupted, "interrupted treatment has no completed treatment effect")
    require(_actor(encounter, actor).mortality != "confirmed-dead", "deceased actor cannot treat")
    before = _actor(encounter, target)
    require(before.mortality != "confirmed-dead", "treatment cannot resurrect")
    require(type(hp_restored) is int and hp_restored >= 0 and type(stabilize) is bool, "invalid treatment")
    pools = encounter.pools
    if activation is not None:
        owner, pool_id, cost = activation
        require(type(cost) is int and cost >= 0, "invalid activation cost")
        require((owner, pool_id) in context.get("available_pools", ()), "inaccessible treatment pool")
        pools = paid(pools, owner, pool_id, cost)
    hp = before.hp
    if hp_restored:
        require(type(hp) is int and type(before.maximum_hp) is int and 0 <= hp <= before.maximum_hp,
                "HP recovery needs verified current and maximum HP")
        hp = min(before.maximum_hp, hp + hp_restored)
    if stabilize:
        require(before.mortality in {"dying", "critically-injured"}, "stabilization requires an adjudicated condition")
    after = replace(before, hp=hp, mortality="stabilized" if stabilize else before.mortality)
    return Receipt(event_id, sequence, action_ref, actor, target, (rule_ref,), "treated", before, after,
                   encounter.pools, pools, (hp_restored, stabilize))


def apply_receipt(encounter, receipt):
    """Apply once to an in-memory encounter; Git reconciliation still owns persistence."""
    require(receipt.event_id and receipt.action_ref and type(receipt.sequence) is int and receipt.sequence > 0,
            "invalid combat receipt identity")
    require(all(old.event_id != receipt.event_id and old.action_ref != receipt.action_ref for old in encounter.receipts),
            "duplicate combat effect")
    require(not encounter.receipts or encounter.receipts[-1].sequence < receipt.sequence, "combat sequence moved backward")
    require(_actor(encounter, receipt.target_id) == receipt.before and encounter.pools == receipt.pools_before,
            "combat receipt is stale or partially applied")
    _actor(encounter, receipt.actor_id)
    require(receipt.after.maximum_hp == receipt.before.maximum_hp
            and (receipt.after.hp is None or type(receipt.after.hp) is int and receipt.after.hp >= 0
                 and (receipt.after.maximum_hp is None or receipt.after.hp <= receipt.after.maximum_hp)),
            "invalid receipt HP transition")
    require(receipt.after.actor_id == receipt.target_id and
            (receipt.before.mortality != "confirmed-dead" or receipt.after.mortality == "confirmed-dead"),
            "invalid recipient change or resurrection")
    return replace(encounter, participants=tuple(receipt.after if p.actor_id == receipt.target_id else p
                                                  for p in encounter.participants),
                   pools=receipt.pools_after, receipts=(*encounter.receipts, receipt))


def stage_agency_action(encounter, *, event_id, sequence, action_ref, actor, target, intent,
                        rule_ref, context, decision, agency_context):
    """Record a reviewed NPC decision without generating an attack or forcing compliance."""
    if __package__:
        from .agency import validate_decision
    else:
        from agency import validate_decision
    require(intent in {"withdrawal", "surrender", "negotiation", "defensive", "protection"},
            "agency decision requires a supported non-attack action")
    authorize(context, actor, target, (rule_ref,))
    choices = {"withdrawal": {"withdraw", "retreat"}, "surrender": {"surrender"}, "negotiation": {"negotiate"},
               "defensive": {"defend"}, "protection": {"protect"}}
    require(decision["choice"] in choices[intent], "combat intent disagrees with independent decision")
    validate_decision(decision, actor=actor, **agency_context)
    require(_actor(encounter, actor).mortality != "confirmed-dead", "deceased actor cannot decide")
    before = _actor(encounter, target)
    return Receipt(event_id, sequence, action_ref, actor, target, (rule_ref,), intent, before, before,
                   encounter.pools, encounter.pools, ())

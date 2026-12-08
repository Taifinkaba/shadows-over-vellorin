"""Build the combat view from an explicit, persona-bound observation grant."""
from dataclasses import dataclass
from collections.abc import Mapping


@dataclass(frozen=True)
class Observation:
    observer: str
    persona: str
    labels: Mapping
    conditions: Mapping
    outcomes: frozenset = frozenset()
    visible_rolls: frozenset = frozenset()
    own_actor: str | None = None
    own_pools: frozenset = frozenset()
    actions: tuple = ()
    effects: tuple = ()
    equipment: tuple = ()
    defense: int | None = None
    objectives: tuple = ()
    action_order: tuple = ()


def public_combat_view(encounter, grant, *, observer, persona):
    if encounter is None or grant is None or (observer, persona) != (grant.observer, grant.persona):
        return {"active_encounter": None}
    participants = [dict(label=grant.labels[p.actor_id], condition=grant.conditions.get(p.actor_id))
                    for p in encounter.participants if p.actor_id in grant.labels]
    own = next((p for p in encounter.participants if p.actor_id == grant.own_actor), None)
    outcomes = []
    for receipt in encounter.receipts:
        if receipt.event_id not in grant.outcomes or not {receipt.actor_id, receipt.target_id} <= grant.labels.keys():
            continue
        row = {"actor": grant.labels[receipt.actor_id], "target": grant.labels[receipt.target_id],
               "outcome": receipt.outcome}
        if receipt.event_id in grant.visible_rolls and receipt.outcome in {"hit", "critical", "miss"}:
            row["roll"] = receipt.detail[2]
        outcomes.append(row)
    return {"active_encounter": {"participants": participants, "outcomes": outcomes,
                                 "action_order": [grant.labels[i] for i in grant.action_order if i in grant.labels],
                                 "objectives": grant.objectives,
                                 "player": None if own is None else {"hp": own.hp, "maximum_hp": own.maximum_hp,
                                     "defense": grant.defense, "effects": grant.effects, "actions": grant.actions,
                                     "equipment": grant.equipment,
                                     "pools": {p.pool_id: p.points for p in encounter.pools
                                               if p.owner == own.actor_id and p.pool_id in grant.own_pools}}}}

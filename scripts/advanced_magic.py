"""Review source-specific advanced magic and stage evidenced costs without changing campaign state."""
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path
import json
import re

from jsonschema import Draft202012Validator

if __package__:
    from .agency import tick
    from .campaign_context import permits_ability
    from .combat_resolution import effective_mana_cost
    from .reconcile_events import verify_batch
    from .shared_events import validate_ledger
    from .validate import read_json, repository_file, require
else:
    from agency import tick
    from campaign_context import permits_ability
    from combat_resolution import effective_mana_cost
    from reconcile_events import verify_batch
    from shared_events import validate_ledger
    from validate import read_json, repository_file, require

REF = Path("state/magic/advanced-references.json")
LINEAGES = "entities/mechanics/draconic-lineage-codex.md"
CANDIDATES = Path("state/magic/proposal-catalog.json")
SPELLS = Path("state/magic/spell-registry.json")
CHECKS = frozenset({"definition", "knowledge", "certification", "equipment", "resources",
                    "environment", "form", "timing", "consent", "prerequisites", "combat-order"})


@dataclass(frozen=True)
class UseGrant:
    actor: str
    persona: str
    spell_id: str
    covered_checks: frozenset[str]
    verified_sources: frozenset[str]
    persona_action: str | None
    observed_by: frozenset[str] = frozenset()


def availability(definition, grant, *, actor, persona, venom_policy):
    """An explicit scene grant verifies actual owner capability and availability."""
    if not grant or definition["adoption_status"] != "established":
        return False
    if (grant.actor, grant.persona, grant.spell_id) != (actor, persona, definition["spell_id"]):
        return False
    if not CHECKS <= grant.covered_checks or definition["source_ref"] not in grant.verified_sources:
        return False
    if persona != "venom":
        return True
    kind, ident = definition["ability_type"], definition["spell_id"]
    if not venom_policy or permits_ability(venom_policy, grant.persona_action) is not True:
        return False
    return (
        kind == "equipment-ability" and ident == grant.persona_action
        or kind == "passive" and {
            "empty-presence": "empty-presence",
            "sovereign-harvest": "automatic-harvest",
            "life-steal-and-assimilation": "automatic-life-steal",
            "spirit-mana-assimilation": "passive-mana-assimilation",
            "innate-physical-and-tested-magic-resistance": "natural-resistances",
        }.get(ident) == grant.persona_action
    )


@dataclass(frozen=True)
class Pool:
    pool_id: str
    owner: str
    stored_mp: int | None
    capacity_mp: int | None


@dataclass(frozen=True)
class Tariff:
    pool_id: str
    owner: str
    quoted_mp: int
    phase: str
    kind: str = "effective"
    ordinary_personal: bool = False
    rounding: str | None = None


def preview_expenditure(pools, tariffs, *, authorized_channels):
    """Preview a complete debit or reject it. Independent channels cannot cover one another."""
    balances = {p.pool_id: p for p in pools}
    require(len(balances) == len(pools), "duplicate mana pool")
    claimed = set()
    for tariff in tariffs:
        require(tariff.phase in {"activation", "sustained", "reaction", "procedure"}, "unknown tariff phase")
        claim = (tariff.pool_id, tariff.phase)
        require(claim not in claimed and claim in authorized_channels, "duplicate or unauthorized tariff")
        claimed.add(claim)
        pool = balances.get(tariff.pool_id)
        require(pool and pool.owner == tariff.owner and type(pool.stored_mp) is int and type(pool.capacity_mp) is int
                and 0 <= pool.stored_mp <= pool.capacity_mp, "unavailable independent mana pool")
        require(not tariff.ordinary_personal or tariff.pool_id == "personal", "personal discount on equipment")
        paid = effective_mana_cost(tariff.quoted_mp, quoted=tariff.kind,
                                   ordinary_personal=tariff.ordinary_personal, rounding=tariff.rounding)
        require(paid <= pool.stored_mp, "insufficient independent mana")
        balances[pool.pool_id] = replace(pool, stored_mp=pool.stored_mp - paid)
    return tuple(balances.values())


def simultaneous_use(pair, rule, *, satisfied, verified_sources):
    """An unknown or independent-only relation grants no simultaneous application."""
    return bool(rule and set(pair) == set(rule["abilities"]) and len(set(pair)) == 2
                and rule["source_ref"] in verified_sources
                and rule["classification"] in {"simultaneous", "conditional"}
                and set(rule["conditions"]) <= set(satisfied))


@dataclass(frozen=True)
class AdvancedReceipt:
    event_id: str
    claim_id: str
    actor: str
    spell_id: str
    sequence: int
    timestamp: tuple
    owner_path: str
    evidence: tuple
    before: tuple
    after: tuple


def stage_advanced(definition, grant, *, event_id, claim_id, at, sequence, actor, persona, pools, tariffs, context):
    require(context["authorized_play"] is True and context["outcome_verified"] is True,
            "advanced magic requires resolved authorized gameplay")
    require(availability(definition, grant, actor=actor, persona=persona, venom_policy=context.get("venom_policy", {})),
            "advanced magic unavailable under scene or persona authority")
    require(event_id and claim_id and type(sequence) is int and sequence > 0 and tick(at) is not None,
            "invalid advanced magic receipt identity")
    evidence = tuple(context["outcome_evidence"])
    require(evidence and set(evidence) <= grant.verified_sources, "advanced magic needs sourced outcome evidence")
    tariffs = tuple(tariffs)
    require(context.get("verified_tariffs") == tariffs, "missing or mismatched owner tariff evidence")
    require(all(r.event_id != event_id and r.claim_id != claim_id and r.sequence < sequence
                for r in context.get("previous", ())), "duplicate or out-of-order advanced magic receipt")
    # Supply only effects the intended simultaneous use actually overlaps.
    for active in context.get("overlapping_effects", ()):
        require(simultaneous_use((definition["spell_id"], active), context.get("compatibility", {}).get(active),
                                satisfied=context.get("satisfied_compatibility_conditions", ()),
                                verified_sources=grant.verified_sources), "overlapping effects lack scoped compatibility")
    after = preview_expenditure(pools, tariffs, authorized_channels=context["authorized_channels"])
    return AdvancedReceipt(event_id, claim_id, actor, definition["spell_id"], sequence,
                           tuple(at[k] for k in ("year", "day", "time")), definition["source_ref"], evidence,
                           tuple(pools), after)


def reconcile_advanced(root, receipt, registry, *, previous, old_file, allow_calendar=False):
    validate_ledger(root, registry, private=True)
    verify_batch(previous, registry, old_file, lambda path: (root / path).read_bytes(), allow_calendar=allow_calendar)
    matches = [e for e in registry["events"][len(previous["events"]):] if e["event_id"] == receipt.event_id]
    require(len(matches) == 1, "advanced magic requires a new shared event")
    event = matches[0]
    changes = (*event["state_changes"], *event["resource_changes"])
    require(event["reconciliation_status"] in {"staged", "reconciled"} and event["visibility"] != "public"
            and event["chronological_sequence"] == receipt.sequence
            and tuple(event[k] for k in ("campaign_year", "campaign_day", "campaign_time")) == receipt.timestamp
            and receipt.actor in event["actor_ids"] and {receipt.owner_path, *receipt.evidence} <= set(event["source_refs"])
            and any(c["claim_id"] == receipt.claim_id and c["domain"] in {"magic", "combat", "research"} for c in changes),
            "shared event disagrees with advanced magic receipt")
    require(event["event_type"] in {"combat", "magical-training", "research-development", "discovery"},
            "unexpected advanced magical event class")
    if receipt.before != receipt.after:
        require(any(c["domain"] in {"magic", "combat"} for c in event["resource_changes"]),
                "resource expenditure needs an actual owner delta")
    return receipt


def lineage_register(root):
    source = repository_file(root, LINEAGES, "dragon lineage owner").read_text()
    block = re.search(r"```lineage-register\n(.*?)\n```", source, re.S)
    require(block is not None, "missing authoritative dragon lineage register")
    return json.loads(block[1])


def advanced_context(root, persona, *, observer=None, subject=None, review=False, actor=None, grants=()):
    root = Path(root)
    trusted = observer == "gm" and review
    answer = {"advanced_references": [], "available_abilities": []}
    if not subject:
        return answer
    data = read_json(root / REF)
    if trusted:
        answer["advanced_references"] = [r for r in data["routes"] if r["reference_id"] == subject]
        answer["dragon_references"] = [r for r in data["dragons"] if r["dragon_id"] == subject]
        answer["candidate_references"] = [r for r in data["draconic_reviews"]
                                          if subject in {r["candidate_id"], r["discipline_id"]}]
        answer["compatibility_references"] = [r for r in data["compatibility"] if subject in r["abilities"]]
    if not grants or actor is None:
        return answer
    policy = read_json(root / "state/theron-capabilities.json")["venom_policy"]
    for row in read_json(root / SPELLS)["definitions"]:
        if subject not in (row["spell_id"], row["primary_discipline_id"]):
            continue
        for grant in grants:
            if (trusted or observer == "player" or observer in grant.observed_by) and availability(
                    row, grant, actor=actor, persona=persona, venom_policy=policy):
                answer["available_abilities"].append({"spell_id": row["spell_id"], "name": row["canonical_name"]})
                break
    return answer


def validate_advanced(root):
    if not (root / REF).is_file():
        return
    schema = read_json(root / "state/magic/advanced-schema.json")
    Draft202012Validator.check_schema(schema)
    data = read_json(root / REF)
    error = next(Draft202012Validator(schema).iter_errors(data), None)
    require(error is None, error.message if error else "")
    entries = {r["id"]: r for r in read_json(root / "index.json")["entries"]}
    routes = {r["reference_id"]: r for r in data["routes"]}
    require(len(routes) == len(data["routes"]), "duplicate advanced authority")
    for row in data["routes"]:
        owner = entries.get(row["authority_id"])
        require(owner and owner["path"] == row["source_ref"] and owner["visibility"] != "gm-secret",
                "unverified advanced authority")
        repository_file(root, row["source_ref"], "advanced authority")
    lineage = lineage_register(root)
    friendly = [r for r in data["dragons"] if r["status"] == "friendly-roster-reference"]
    require(len(friendly) == len(lineage) == 22 and {r["dragon_id"] for r in friendly} == lineage.keys(),
            "dragon lineage roster differs")
    require(len({r["dragon_id"] for r in data["dragons"]}) == len(data["dragons"]), "duplicate dragon route")
    for row in data["dragons"]:
        owner = entries.get(row["dragon_id"])
        require(owner and owner["type"] == "creatures" and owner["path"] == row["source_ref"]
                and owner["visibility"] != "gm-secret", "invalid dragon owner")
        repository_file(root, row["source_ref"], "dragon owner")
        if row["status"] == "friendly-roster-reference":
            require(row["affinity"] == lineage[row["dragon_id"]]["reported_affinity"], "dragon affinity differs")
    for ref in data["integration_refs"]:
        repository_file(root, ref, "advanced integration")
    proposals = read_json(root / CANDIDATES)["candidates"]
    require(len(data["candidate_ids"]) == len(proposals) == 247
            and set(data["candidate_ids"]) == {r["candidate_id"] for r in proposals}, "proposal crosswalk differs")
    draconic = {r["candidate_id"]: r for r in proposals if r["group"] == "draconic"}
    require(len(data["draconic_reviews"]) == len(draconic) == 20
            and {r["candidate_id"] for r in data["draconic_reviews"]} == draconic.keys(), "draconic review differs")
    for row in data["draconic_reviews"]:
        old = draconic[row["candidate_id"]]
        require(all(row[key] == old[key] for key in ("discipline_id", "sourcebook_id", "adoption_status", "disposition"))
                and row["certification_status"] == "uncertified", "proposal authority changed")
    spells = {r["spell_id"]: r for r in read_json(root / SPELLS)["definitions"]}
    combos = {ident for ident, row in spells.items() if row["ability_type"] == "combination"}
    require(len(data["combination_ids"]) == len(combos) == 16 and set(data["combination_ids"]) == combos,
            "combination index differs")
    relation_pairs = set()
    for row in data["compatibility"]:
        pair = frozenset(row["abilities"])
        require(len(pair) == 2 and not pair.difference(routes.keys() | spells.keys()) and pair not in relation_pairs,
                "invalid or duplicate compatibility relation")
        relation_pairs.add(pair)
        repository_file(root, row["source_ref"], "compatibility source")
    balance = read_json(root / "state/magic/advanced-balancing.json")
    require(balance["active_campaign_rules"] is False and len(balance["examples"]) == 10,
            "advanced balancing must remain synthetic")
    for row in balance["examples"]:
        cap, cost, remaining = (row[k] for k in ("fixture_pool_mp", "fixture_cost_mp", "fixture_remaining_mp"))
        require(all(type(v) is int and v >= 0 for v in (cap, cost, remaining)) and cap - cost == remaining,
                "inconsistent advanced balance fixture")

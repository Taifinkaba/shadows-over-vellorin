"""Validate routing, YAML metadata, evidence paths and the campaign snapshot."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import sys

import yaml


class ValidationError(ValueError):
    """Invalid repository data, suitable for display without a traceback."""


class UniqueLoader(yaml.SafeLoader):
    """Safe YAML, rejecting duplicate keys instead of silently taking the last."""


def unique_mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str):
            raise ValidationError("YAML mapping keys must be strings")
        if key in result:
            raise ValidationError(f"duplicate YAML key: {key}")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)
TYPES = {"characters", "creatures", "items", "locations", "quests", "factions", "rules", "mechanics"}
STATUSES = {"canon", "last-verified", "gm-secret-locked", "active", "research", "completed", "user-locked"}
VISIBILITIES = {"gm-reference", "gm-secret"}
REQUIRED = {"id", "type", "status", "visibility", "source_refs"}
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MONEY_FIELDS = {"central_gp_sp", "emergency_gp_sp", "reserve_gp_sp", "operating_gp_sp", "development_gp_sp", "total_gp_sp"}
MONEY_FIELDS_V3 = {"total_gp_sp", "blackscale_private_gp_sp", "expedition_gp_sp", "excluded_lyanna_gp_sp", "scene_opening_gp_sp", "scene_recovery_gp_sp", "scene_cost_gp_sp"}
MONEY_FIELDS_V4 = {"total_gp_sp", "provisional_historic_gp_sp", "office_petty_gp_sp"}
RESOURCES = {"equipped_defense", "bracers_defense_bonus", "staff_mp", "staff_mp_max", "wagon_mp", "wagon_mp_max", "chronos_eye_locked", "dragon_slayer_locked"}
STATS = {"hp", "hp_max", "mp", "mp_max", "defense", "rank", "level", "str", "dex", "con", "int", "wis", "cha", "unspent_attributes"}
WORLD = {"vaeltharion_chains_attached", "protective_anchors_retained"}
# Owners of structured snapshot facts; values live in entity frontmatter, not here.
OWNERS = {
    "theron-ashvale": {"date", "time", "location", "status"} | {f"theron.{k}" for k in STATS},
    "vaeltharion": {f"world.{k}" for k in WORLD},
    "party-finances": {f"money.{k}" for k in MONEY_FIELDS},
}


def require(condition, message):
    if not condition:
        raise ValidationError(message)


def mapping(value, label):
    require(isinstance(value, dict), f"{label}: expected a mapping")
    return value


def keys(value, expected, label):
    mapping(value, label)
    require(set(value) == expected, f"{label}: expected keys {sorted(expected)}")


def string(value, label):
    require(isinstance(value, str) and bool(value.strip()), f"{label}: expected a nonempty string")
    return value


def integer(value, label, minimum=0):
    require(type(value) is int and value >= minimum, f"{label}: expected an integer >= {minimum}")


def repository_file(root, value, label):
    """Resolve normalized POSIX paths inside the repository, including symlinks."""
    string(value, label)
    p = PurePosixPath(value)
    require(not p.is_absolute() and "\\" not in value and all(part not in {"", ".", ".."} for part in value.split("/")),
            f"{label}: expected a normalized repository-relative path")
    target = root.joinpath(*p.parts)
    require(target.resolve().is_relative_to(root.resolve()), f"{label}: path escapes repository")
    require(target.is_file(), f"{label}: missing file {value}")
    return target


def unique_json(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_json)
    except (OSError, ValueError) as exc:
        raise ValidationError(f"{path.name}: {exc}") from exc


def frontmatter(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    require(bool(lines) and lines[0] == "---", f"{path.name}: missing YAML frontmatter")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValidationError(f"{path.name}: unterminated YAML frontmatter") from exc
    try:
        data = yaml.load("\n".join(lines[1:end]), Loader=UniqueLoader)
    except (yaml.YAMLError, ValidationError) as exc:
        raise ValidationError(f"{path.name}: invalid YAML: {exc}") from exc
    mapping(data, path.name)
    require(REQUIRED <= data.keys(), f"{path.name}: required frontmatter fields {sorted(REQUIRED)}")
    require(set(data) <= REQUIRED | {"checkpoint_values"}, f"{path.name}: unknown frontmatter fields")
    for field in ("id", "type", "status", "visibility"):
        string(data[field], f"{path.name}.{field}")
    require(ID.fullmatch(data["id"]) is not None, f"{path.name}: invalid entity ID")
    for field, choices in (("type", TYPES), ("status", STATUSES), ("visibility", VISIBILITIES)):
        require(data[field] in choices, f"{path.name}: invalid {field}")
    require(data["status"] != "gm-secret-locked" or data["visibility"] == "gm-secret",
            f"{path.name}: locked GM secret must have gm-secret visibility")
    refs = data["source_refs"]
    require(isinstance(refs, list) and bool(refs), f"{path.name}: source_refs must be a nonempty list")
    for ref in refs:
        string(ref, f"{path.name}.source_refs")
    require(len(refs) == len(set(refs)), f"{path.name}: duplicate source_refs")
    return data


def copper(value, label="currency"):
    """10 cp = 1 sp; 10 sp = 1 gp. No float conversions or partial matches."""
    string(value, label)
    match = re.fullmatch(r"\s*(?:(\d+)\s*gp\s*)?(?:(\d+)\s*sp\s*)?(?:(\d+)\s*cp\s*)?", value)
    require(match is not None and any(x is not None for x in match.groups()), f"{label}: invalid currency")
    gp, sp, cp = (int(x or 0) for x in match.groups())
    return gp * 100 + sp * 10 + cp


VIII_SOURCE = "changes/chronicles/year863-days001-002-silence-of-the-third-bell.md"
VII_SOURCE = "changes/chronicles/year862-days318-365-session-vii.md"
VI_SOURCE = "changes/chronicles/year862-days302-318-session-vi.md"
V_SOURCE = "changes/chronicles/year862-days277-302-session-v.md"
IV_SOURCE = "changes/chronicles/year862-days241-277-ashen-mile.md"
THORN_SOURCE = "changes/chronicles/year862-days117-241-thornbridge.md"
MASK_SOURCE = "changes/chronicles/year862-days062-117-mind-behind-the-mask.md"
HIDDEN_TREASURES_SOURCE = "changes/chronicles/year862-day61-hidden-treasures.md"
WANDERING_BARD_SOURCE = "changes/chronicles/year861-days079-102-wandering-bard.md"
ETERNAL_LEGACY_SOURCE = "changes/chronicles/year860-day365-eternal-legacy.md"
WORLDROOT_SOURCE = "changes/chronicles/year860-day60-worldroot-equilibrium.md"
BEYOND_SOURCE = "changes/chronicles/year859-day74-beyond-the-veil.md"
CONFLUENCE_SOURCE = "changes/chronicles/year857-day173-sovereign-confluence.md"
DAY145_SOURCE = "changes/chronicles/year853-day145-reconciliation.md"
WESTBRIDGE_SOURCE = "changes/chronicles/year853-day52.md"
YEAR853_SOURCE = "changes/chronicles/year853-end-session.md"


def validate_state(state):
    version = state.get("schema_version")
    v6 = type(version) is int and version == 6
    session5 = v6 and state.get("source") == V_SOURCE
    year853 = v6 and state.get("source") == YEAR853_SOURCE
    confluence = v6 and state.get("source") == CONFLUENCE_SOURCE
    late_campaign = v6 and state.get("source") in {ETERNAL_LEGACY_SOURCE, WANDERING_BARD_SOURCE, HIDDEN_TREASURES_SOURCE, MASK_SOURCE, THORN_SOURCE, IV_SOURCE, V_SOURCE, VI_SOURCE, VII_SOURCE, VIII_SOURCE}
    beyond = v6 and state.get("source") in {BEYOND_SOURCE, WORLDROOT_SOURCE, ETERNAL_LEGACY_SOURCE, WANDERING_BARD_SOURCE, HIDDEN_TREASURES_SOURCE, MASK_SOURCE, THORN_SOURCE, IV_SOURCE, V_SOURCE, VI_SOURCE, VII_SOURCE, VIII_SOURCE}
    westbridge = v6 and state.get("source") in {WESTBRIDGE_SOURCE, DAY145_SOURCE, CONFLUENCE_SOURCE, BEYOND_SOURCE, WORLDROOT_SOURCE, ETERNAL_LEGACY_SOURCE, WANDERING_BARD_SOURCE, HIDDEN_TREASURES_SOURCE, MASK_SOURCE, THORN_SOURCE, IV_SOURCE, V_SOURCE, VI_SOURCE, VII_SOURCE, VIII_SOURCE}
    v5 = type(version) is int and version == 5
    v4 = type(version) is int and version == 4
    dated = v4 or v5 or v6
    modern = type(version) is int and version in {3, 4, 5, 6}
    v3 = type(version) is int and version == 3
    keys(state, {"schema_version", "date", "time", "location", "theron", "money", "world", "status", "source", "context"} | ({"resources"} if modern else set()) | ({"calendar", "custody"} if dated else set()) | ({"provenance"} if v6 else set()), "checkpoint")
    require(type(state["schema_version"]) is int and state["schema_version"] in {2, 3, 4, 5, 6}, "checkpoint: unsupported schema_version")
    for field in ("date", "location", "status", "source"):
        string(state[field], f"checkpoint.{field}")
    require(state["date"] == "Year 853" if year853 else re.fullmatch(r"Year \d+ Day \d+", state["date"]) is not None, "checkpoint: invalid date")
    if not (v6 and state["time"] is None):
        string(state["time"], "checkpoint.time")
        require(re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", state["time"]) is not None, "checkpoint: invalid time")
    require((state["status"] in {"UNKNOWN","PAUSED","ENDED"} if v6 else state["status"] == ("ENDED" if v3 or v5 else "PAUSED")), "checkpoint: invalid session status")
    stats = state["theron"]
    keys(stats, STATS, "checkpoint.theron")
    if year853:
        require(stats["hp"] is None and stats["mp"] is None, "checkpoint: closing HP and MP unverified")
    optional_stats = {"rank", "hp", "mp"} if year853 else {"rank", "mp"} if session5 else {"rank"}
    for field in STATS - optional_stats:
        integer(stats[field], f"checkpoint.theron.{field}", 1 if field in {"hp_max", "mp_max"} else 0)
    string(stats["rank"], "checkpoint.theron.rank")
    if not year853:
        require(stats["hp"] <= stats["hp_max"], "checkpoint: HP exceeds maximum")
        if not session5 or stats["mp"] is not None:
            integer(stats["mp"], "checkpoint.theron.mp")
            require(stats["mp"] <= stats["mp_max"], "checkpoint: MP exceeds maximum")
    money_fields = MONEY_FIELDS_V4 if dated else MONEY_FIELDS_V3 if v3 else MONEY_FIELDS
    keys(state["money"], money_fields | ({"allocation_status"} if modern else set()) | ({"provisional_status", "office_status"} if dated else set()), "checkpoint.money")
    balances = {k: copper(state["money"][k], f"checkpoint.money.{k}") for k in money_fields}
    if modern:
        string(state["money"]["allocation_status"], "money.allocation_status")
        require(v5 or v6 or state["money"]["allocation_status"].startswith("unverified"), "money: allocation must remain explicitly unverified")
        if v3:
            require(balances["blackscale_private_gp_sp"] + balances["expedition_gp_sp"] <= balances["total_gp_sp"],
                    "checkpoint: verified components exceed controlled cash")
            require(balances["scene_opening_gp_sp"] + balances["scene_recovery_gp_sp"] - balances["scene_cost_gp_sp"] == balances["total_gp_sp"],
                    "checkpoint: currency total differs from final scene reconciliation")
        else:
            for field in ("provisional_status", "office_status"):
                string(state["money"][field], f"money.{field}")
        resources = state["resources"]
        has_refits = v6 and "refitted_wagon_mana" in resources
        keys(resources, RESOURCES | ({"refitted_wagon_mana"} if has_refits else set())
             | ({"aux_mana", "equipped_defense_contributions"} if confluence or beyond else set()), "checkpoint.resources")
        if has_refits:
            refits = resources["refitted_wagon_mana"]
            keys(refits, {"vanguard-wagon", "ashvale-wagon"}, "independent refitted wagon reservoirs")
            for ident, capacity in (("vanguard-wagon", 120), ("ashvale-wagon", 80)):
                pool = refits[ident]
                keys(pool, {"current", "max"}, f"{ident} mana")
                if year853 or westbridge:
                    require(pool["current"] is None, f"{ident}: closing reservoir unverified")
                else:
                    integer(pool["current"], f"{ident} current mana")
                integer(pool["max"], f"{ident} maximum mana")
                require(pool["max"] == capacity and (year853 or westbridge or pool["current"] <= pool["max"]), f"{ident}: independent reservoir capacity")
        unknown_pools = {"staff_mp", "wagon_mp"} if year853 or session5 or state["source"] in (VI_SOURCE, VII_SOURCE, VIII_SOURCE) else {"wagon_mp"} if westbridge else set()
        unknown_defense = {"bracers_defense_bonus"} if beyond else set()
        for field in RESOURCES - {"chronos_eye_locked", "dragon_slayer_locked"} - unknown_pools - unknown_defense:
            integer(resources[field], f"resources.{field}", 1 if field.endswith("_max") else 0)
        for pool in ("staff", "wagon"):
            if f"{pool}_mp" in unknown_pools:
                require(resources[f"{pool}_mp"] is None, f"resources: {pool} closing charge unverified")
            else:
                require(resources[f"{pool}_mp"] <= resources[f"{pool}_mp_max"], f"resources: {pool} mana exceeds maximum")
        if beyond:
            require(resources["equipped_defense"] >= stats["defense"],
                    "resources: equipped Defense cannot be below permanent base")
        else:
            bonus = sum(resources["equipped_defense_contributions"].values()) if confluence else resources["bracers_defense_bonus"]
            require(resources["equipped_defense"] == stats["defense"] + bonus,
                    "resources: equipped Defense must equal permanent base plus equipment bonus")
        for field in ("chronos_eye_locked", "dragon_slayer_locked"):
            require(resources[field] is (not late_campaign or field == "dragon_slayer_locked"),
                    f"resources: {field} differs from the adopted ruling" if late_campaign
                    else f"resources: {field} must remain locked by player ruling")
    else:
        require(sum(v for k, v in balances.items() if k != "total_gp_sp") == balances["total_gp_sp"],
                "checkpoint: currency total differs from consolidated account balances")
    keys(state["world"], WORLD, "checkpoint.world")
    for field, value in state["world"].items():
        integer(value, f"checkpoint.world.{field}")
    # Chains and anchors are separate facts, compared with the entity below.
    context = state["context"]
    keys(context, {"safety", "companions_present", "party_roles", "projects", "academy", "outstanding_clues", "recent_mp_costs", "mp_before_recent_casts"} | ({"recent_mp_recovery"} if v4 else set()), "checkpoint.context")
    string(context["safety"], "context.safety")
    for field in ("companions_present", "outstanding_clues"):
        require(isinstance(context[field], list) and (v6 or bool(context[field])), f"context.{field}: expected a nonempty list")
        for value in context[field]:
            string(value, f"context.{field}")
    for field in ("party_roles", "projects"):
        mapping(context[field], f"context.{field}")
        require(v6 or bool(context[field]), f"context.{field}: expected entries")
        for key, value in context[field].items():
            string(key, field); string(value, field)
    academy = context["academy"]
    keys(academy, {"entity", "latest_reported_cash_gp_sp", "refundable_lease_deposit_gp_sp", "balance_date", "included_in_party_total"}, "context.academy")
    for key in ("entity", "balance_date"):
        string(academy[key], f"academy.{key}")
    for key in ("latest_reported_cash_gp_sp", "refundable_lease_deposit_gp_sp"):
        copper(academy[key], f"academy.{key}")
    require(academy["included_in_party_total"] is False, "academy funds must remain separate")
    if dated:
        calendar = state["calendar"]
        if year853:
            keys(calendar, {"year", "annual_day", "latest_numbered_day", "season", "part_of_day"}, "checkpoint.calendar")
            integer(calendar["latest_numbered_day"], "calendar.latest_numbered_day", 1)
            require(calendar["latest_numbered_day"] <= 365, "checkpoint: annual day exceeds 365")
            require(calendar == dict(year=853, annual_day=None, latest_numbered_day=28, season=None,
                                     part_of_day="Evening"), "checkpoint: Year 853 closing date remains unverified")
        elif v6 and "annual_day" in calendar:
            keys(calendar, {"season", "annual_day", "historical_label"}, "checkpoint.calendar")
            integer(calendar["annual_day"], "calendar.annual_day", 1)
            require(calendar["annual_day"] <= 365 and state["date"].endswith(f" Day {calendar['annual_day']}"),
                    "checkpoint: annual day differs from date or exceeds 365")
            require(calendar["season"] is None, "checkpoint: annual season remains unverified")
            string(calendar["historical_label"], "calendar.historical_label")
        else:
            keys(calendar, {"season", "day_of_season"}, "checkpoint.calendar")
            string(calendar["season"], "calendar.season")
            integer(calendar["day_of_season"], "calendar.day_of_season", 1)
        if v5 or v6:
            custody = state["custody"]
            keys(custody, {"reviewed", "released", "retained", "medically_transferred", "hearing_pending", "identities_status", "halden_status"}, "checkpoint.custody")
            for field in ("reviewed", "released", "retained", "medically_transferred"):
                integer(custody[field], f"custody.{field}")
            require(custody["reviewed"] == sum(custody[k] for k in ("released", "retained", "medically_transferred")), "custody: review counts do not sum")
            require(type(custody["hearing_pending"]) is bool, "custody: hearing_pending must be boolean")
            for field in ("identities_status", "halden_status"):
                string(custody[field], f"custody.{field}")
        else:
            custody = state["custody"]
            keys(custody, {"detainees", "guard", "free_people", "fatalities", "party_injuries"}, "checkpoint.custody")
            for field in ("detainees", "free_people"):
                require(isinstance(custody[field], list) and bool(custody[field]), f"custody.{field}: expected entries")
                for ident in custody[field]:
                    string(ident, f"custody.{field}")
                require(len(custody[field]) == len(set(custody[field])), f"custody.{field}: duplicate person")
            string(custody["guard"], "custody.guard")
            require(not set(custody["detainees"]) & set(custody["free_people"]), "custody: free people cannot be detainees")
            for field in ("fatalities", "party_injuries"):
                integer(custody[field], f"custody.{field}")
    costs = mapping(context["recent_mp_costs"], "context.recent_mp_costs")
    if v3 or v5 or v6:
        require(not costs and context["mp_before_recent_casts"] is None,
                "context: final-scene individual mana costs and starting MP remain unverified")
        return
    require(bool(costs), "context.recent_mp_costs: expected entries")
    for spell, cost in costs.items():
        string(spell, "spell name"); integer(cost, f"spell cost: {spell}")
    integer(context["mp_before_recent_casts"], "context.mp_before_recent_casts")
    require(context["mp_before_recent_casts"] <= stats["mp_max"], "recent starting MP exceeds maximum")
    recovery_amount = 0
    if v4:
        recovery = context["recent_mp_recovery"]
        keys(recovery, {"ability", "amount", "uninterrupted_minutes", "ambient_source_usable", "personal_only"}, "context.recent_mp_recovery")
        require(recovery["ability"] == "Spirit Mana Assimilation II", "recovery: unverified ability")
        integer(recovery["amount"], "recovery.amount")
        integer(recovery["uninterrupted_minutes"], "recovery.uninterrupted_minutes", 10)
        require(recovery["uninterrupted_minutes"] % 10 == 0, "recovery: incomplete uninterrupted interval")
        require(recovery["ambient_source_usable"] is True and recovery["personal_only"] is True,
                "recovery: usable ambient source and personal-only restoration required")
        require(recovery["amount"] == 24 * (recovery["uninterrupted_minutes"] // 10), "recovery: incorrect Assimilation II rate")
        recovery_amount = recovery["amount"]
    after_costs = context["mp_before_recent_casts"] - sum(costs.values())
    require(after_costs >= 0, "recent MP expenditure exceeds starting pool")
    require(min(stats["mp_max"], after_costs + recovery_amount) == stats["mp"], "recent MP expenditure/recovery does not match checkpoint")


def validate_finance_ledger_at_session4(root, state, ledger):
    if __package__: from .session4 import validate_finances
    else: from session4 import validate_finances
    return validate_finances(root, state, ledger)


def validate_finance_ledger(root, state):
    """Validate the separately authoritative current cash ledger, without floats."""
    ledger = read_json(root / "state/finance-ledger.json")
    if state["source"] == VIII_SOURCE:
        if __package__: from .session8 import validate_preparation
        else: from session8 import validate_preparation
        validate_preparation(ledger)
    if state["source"] in (VII_SOURCE, VIII_SOURCE):
        if __package__: from .session7 import validate_settlements
        else: from session7 import validate_settlements
        return validate_settlements(root, ledger)
    if state["source"] == VI_SOURCE:
        if __package__: from .session6 import validate_finances
        else: from session6 import validate_finances
        return validate_finances(root, state, ledger)
    if state["source"] == V_SOURCE:
        if __package__: from .session5 import OPENING
        else: from session5 import OPENING
        return validate_finance_ledger_at_session4(root, read_json(root / OPENING), ledger)
    if state["source"] == IV_SOURCE:
        return validate_finance_ledger_at_session4(root, state, ledger)
    if state["source"] == THORN_SOURCE:
        if __package__: from .thornbridge import validate_finances
        else: from thornbridge import validate_finances
        return validate_finances(root, state, ledger)
    if state["source"] == MASK_SOURCE:
        if __package__:
            from .session_mind_behind_mask import validate_finances
        else:
            from session_mind_behind_mask import validate_finances
        return validate_finances(root, state, ledger)
    if state["source"] == HIDDEN_TREASURES_SOURCE:
        if __package__:
            from .session_hidden_treasures import validate_finances
        else:
            from session_hidden_treasures import validate_finances
        return validate_finances(root, state, ledger)
    if state['source'] == WANDERING_BARD_SOURCE:
        if __package__:
            from .session_wandering_bard import validate_finances
        else:
            from session_wandering_bard import validate_finances
        return validate_finances(root, state, ledger)
    if state['source'] == ETERNAL_LEGACY_SOURCE:
        if __package__:
            from .session_eternal_legacy import validate_finances
        else:
            from session_eternal_legacy import validate_finances
        return validate_finances(root, state, ledger)
    if state['source'] == WORLDROOT_SOURCE:
        if __package__:
            from .session_worldroot import validate_finances
        else:
            from session_worldroot import validate_finances
        return validate_finances(root, state, ledger)
    if state['source'] == BEYOND_SOURCE:
        if __package__:
            from .session_beyond import validate_finances
        else:
            from session_beyond import validate_finances
        return validate_finances(root, state, ledger)
    if state['source'] == CONFLUENCE_SOURCE:
        if __package__:
            from .session_confluence import validate_finances
        else:
            from session_confluence import validate_finances
        return validate_finances(root, state, ledger)
    if state['source'] == DAY145_SOURCE:
        if __package__:
            from .session_day145 import validate_finances
        else:
            from session_day145 import validate_finances
        return validate_finances(root, state, ledger)
    if state['source'] == WESTBRIDGE_SOURCE:
        if __package__:
            from .session_westbridge import validate_finances
        else:
            from session_westbridge import validate_finances
        return validate_finances(root, state, ledger)
    if ledger.get('schema_version') == 8:
        if __package__:
            from .finance_year853 import validate_year853
        else:
            from finance_year853 import validate_year853
        return validate_year853(root, state, ledger)
    if ledger.get('schema_version') == 7:
        require(state['schema_version'] == 6, 'finance7 requires checkpoint6')
        if __package__:
            from .finance_festival import YEAR_END_SOURCE, validate_festival, validate_year_end
        else:
            from finance_festival import YEAR_END_SOURCE, validate_festival, validate_year_end
        if __package__:
            from .finance_expedition import SOURCE as EXPEDITION_SOURCE, validate_expedition
        else:
            from finance_expedition import SOURCE as EXPEDITION_SOURCE, validate_expedition
        if state['source'] == EXPEDITION_SOURCE:
            return validate_expedition(root, state, ledger)
        if state['source'] == YEAR_END_SOURCE:
            return validate_year_end(root, state, ledger)
        return validate_festival(root, state, ledger)
    if ledger.get('schema_version') == 6:
        require(state['schema_version'] == 6, 'finance6 requires checkpoint6')
        if __package__:
            from .finance_endpoint import validate_endpoint
        else:
            from finance_endpoint import validate_endpoint
        return validate_endpoint(root, state, ledger)
    if state['schema_version'] == 6:
        require(type(ledger.get('schema_version')) is int and ledger['schema_version'] in (3,4,5), 'checkpoint6 requires finance schema3, 4 or 5')
    if ledger.get('schema_version') in (3,4,5):
        require(state['schema_version'] == 6, 'finance schema3–5 requires checkpoint6')
    if type(ledger.get("schema_version")) is int and ledger["schema_version"] in (3,4,5):
        if __package__: from .finance_v3 import validate_finance_v3
        else: from finance_v3 import validate_finance_v3
        return validate_finance_v3(root, state, ledger)
    if type(ledger.get("schema_version")) is int and ledger["schema_version"] == 2:
        return validate_finance_ledger_v2(root, state, ledger)
    keys(ledger, {"schema_version", "as_of", "source", "qualification", "currency", "controlled_cash", "operating_reconstruction", "distributions", "expense_history", "excluded_property", "assets_deposits_liabilities", "historical_discrepancies"}, "ledger")
    require(type(ledger["schema_version"]) is int and ledger["schema_version"] == 1, "ledger: unsupported schema_version")
    repository_file(root, ledger["source"], "ledger.source")
    require(ledger["source"] == state["source"], "ledger: source differs from checkpoint")
    require(ledger["as_of"] == dict(date=state["date"], season=state["calendar"]["season"], day_of_season=state["calendar"]["day_of_season"], time=state["time"], location=state["location"], session_status=state["status"]), "ledger: checkpoint date/status mismatch")
    require(ledger["currency"] == dict(unit="cp", cp_per_gp=100, cp_per_sp=10), "ledger: currency units differ")
    require("continuity reconstruction" in ledger["qualification"] and "not independently discovered historical receipts" in ledger["qualification"], "ledger: reconstruction qualification required")
    # All monetary fields must be nonnegative integer copper, including optional estimates.
    def check_amounts(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key.endswith("_cp") or key in {"revenue_cp_per_period", "expenses_cp_per_period"}:
                    if isinstance(item, dict):
                        for amount in item.values(): integer(amount, f"ledger.{key}")
                    elif item is not None:
                        integer(item, f"ledger.{key}", -10**12 if key == "delta_cp" else 0)
                check_amounts(item)
        elif isinstance(value, list):
            for item in value: check_amounts(item)
    check_amounts(ledger)
    cash = ledger["controlled_cash"]
    keys(cash, {"baseline_cp", "baseline_personal_purse_cp", "baseline_legacy_secured_cp", "total_cp", "accounts"}, "ledger.controlled_cash")
    accounts = cash["accounts"]
    require(isinstance(accounts, list) and bool(accounts), "ledger: accounts required")
    by_id = {}
    for account in accounts:
        keys(account, {"id", "owner", "balance_cp", "basis"}, "ledger.account")
        for field in ("id", "owner", "basis"): string(account[field], f"account.{field}")
        require(account["id"] not in by_id, "ledger: duplicate cash account")
        by_id[account["id"]] = account["balance_cp"]
    require(sum(by_id.values()) == cash["total_cp"] == copper(state["money"]["total_gp_sp"]), "ledger: account total differs from checkpoint")
    require(cash["baseline_personal_purse_cp"] + cash["baseline_legacy_secured_cp"] == cash["baseline_cp"], "ledger: baseline counted twice")
    model = ledger["operating_reconstruction"]
    keys(model, {"periods", "automatic_future_awards", "future_authorization", "merchant_eligible_gross_cp_per_period", "commission_percent", "revenue_cp_per_period", "expenses_cp_per_period", "estate_receipts_cp_per_period", "expenses_total_cp_per_period", "surplus_cp_per_period", "gross_estate_receipts_cp", "operating_expenses_cp", "net_distributable_surplus_cp"}, "ledger.operating_reconstruction")
    integer(model["periods"], "ledger.periods", 1)
    integer(model["commission_percent"], "ledger.commission_percent")
    require(model["automatic_future_awards"] is False, "ledger: automatic future awards forbidden")
    string(model["future_authorization"], "ledger.future_authorization")
    require(set(model["revenue_cp_per_period"]) == {"merchant_commissions", "lodge_rooms_and_meals", "rental_cottages", "merchant_storage_bays", "forge_and_repairs", "bakery", "caravan_and_stables", "healing_springs"}, "ledger: revenue categories differ")
    require(set(model["expenses_cp_per_period"]) == {"staff_wages", "supplies_and_materials", "maintenance", "fodder_and_fuel", "guards_and_security", "taxes_and_transport"}, "ledger: expense categories differ")
    require(model["merchant_eligible_gross_cp_per_period"] * model["commission_percent"] == model["revenue_cp_per_period"]["merchant_commissions"] * 100, "ledger: merchant commission differs")
    require(sum(model["revenue_cp_per_period"].values()) == model["estate_receipts_cp_per_period"], "ledger: revenue sum differs")
    require(sum(model["expenses_cp_per_period"].values()) == model["expenses_total_cp_per_period"], "ledger: expense sum differs")
    require(model["estate_receipts_cp_per_period"] - model["expenses_total_cp_per_period"] == model["surplus_cp_per_period"], "ledger: period surplus differs")
    for period, total in (("estate_receipts_cp_per_period", "gross_estate_receipts_cp"), ("expenses_total_cp_per_period", "operating_expenses_cp"), ("surplus_cp_per_period", "net_distributable_surplus_cp")):
        require(model[period] * model["periods"] == model[total], "ledger: eight-period totals differ")
    net = model["net_distributable_surplus_cp"]
    require(model["gross_estate_receipts_cp"] - model["operating_expenses_cp"] == net, "ledger: net surplus differs")
    dist = ledger["distributions"]
    keys(dist, {"application_count", "base", "allocations"}, "ledger.distributions")
    require(isinstance(dist["allocations"], list), "ledger: allocations must be a list")
    for allocation in dist["allocations"]:
        keys(allocation, {"account", "percent", "amount_cp"}, "ledger.allocation")
    require(type(dist["application_count"]) is int and dist["application_count"] == 1, "ledger: distribution must apply once")
    require(dist["base"] == "net_distributable_surplus_cp", "ledger: distribute net surplus only")
    allocations = dist["allocations"]
    allocation_ids = [a["account"] for a in allocations]
    require(len(allocation_ids) == len(set(allocation_ids)) and set(allocation_ids) == set(by_id) - {"legacy_secured"}, "ledger: allocation accounts differ")
    for a in allocations:
        integer(a["percent"], "ledger.allocation.percent")
        require(a["amount_cp"] * 100 == net * a["percent"], "ledger: allocation amount differs")
        opening = cash["baseline_personal_purse_cp"] if a["account"] == "personal_purse" else 0
        require(by_id[a["account"]] == opening + a["amount_cp"], "ledger: duplicate or missing allocation")
    require(sum(a["percent"] for a in allocations) == 100 and sum(a["amount_cp"] for a in allocations) == net, "ledger: distributions must sum to 100 percent and net")
    require(by_id["legacy_secured"] == cash["baseline_legacy_secured_cp"] and cash["baseline_cp"] + net == cash["total_cp"], "ledger: baseline or surplus double counted")
    history = ledger["expense_history"]
    keys(history, {"earlier_checkpoint_cp", "events", "private_expenses_already_deducted"}, "ledger.expense_history")
    require(isinstance(history["events"], list) and len(history["events"]) == 4, "ledger: repeated expense or surplus")
    require(history["private_expenses_already_deducted"] is True, "ledger: private expenses already deducted")
    running = history["earlier_checkpoint_cp"]
    for event in history["events"]:
        running += event["delta_cp"]
        require(running == event["balance_cp"], "ledger: expense history differs")
    require(running == cash["total_cp"], "ledger: expense history final total differs")
    require([e["delta_cp"] for e in history["events"]] == [-1200, -1900, 0, net], "ledger: repeated expense or surplus")
    require(history["events"][2]["transfer_cp"] == 1900 and history["events"][1]["balance_cp"] == cash["baseline_cp"], "ledger: internal transfer changes baseline")
    excluded = {e["id"]: e for e in ledger["excluded_property"]}
    require(len(excluded) == len(ledger["excluded_property"]) and set(excluded) == {"provisional_historic_coinage", "office_petty_cash", "lyanna_personal", "academy_cash", "academy_refundable_deposit", "seized_custody_funds", "merchant_property", "unreconciled_salvage", "estate_property"}, "ledger: excluded property coverage differs")
    for item in excluded.values():
        require(item["included_in_controlled_cash"] is False, "ledger: excluded property cannot enter controlled cash")
        string(item["status"], "ledger.excluded.status")
    for ident, field in (("provisional_historic_coinage", "provisional_historic_gp_sp"), ("office_petty_cash", "office_petty_gp_sp")):
        require(excluded[ident]["amount_cp"] == copper(state["money"][field]), "ledger: excluded holdings differ from checkpoint")
    for ident, field in (("academy_cash", "latest_reported_cash_gp_sp"), ("academy_refundable_deposit", "refundable_lease_deposit_gp_sp")):
        require(excluded[ident]["amount_cp"] == copper(state["context"]["academy"][field]), "ledger: academy holdings differ")
    assets = ledger["assets_deposits_liabilities"]
    require(assets["land_purchase"]["already_paid"] is True and assets["land_purchase"]["current_deduction_cp"] == 0, "ledger: land purchase already paid")
    require(assets["proposed_expansion"]["spent_cp"] == 0 and assets["proposed_expansion"]["payable"] is False and assets["night_sovereign"]["current_payable"] is False, "ledger: proposed estimates are not payables")
    require(len(ledger["historical_discrepancies"]) == 1, "ledger: historical discrepancy required")
    gap = ledger["historical_discrepancies"][0]
    require(gap["earlier_cp"] == 67390 and gap["later_cp"] == 54590 and gap["earlier_cp"] - gap["later_cp"] == gap["difference_cp"] == 12800, "ledger: historical discrepancy differs")
    require(gap["status"].startswith("OPEN") and gap["current_cash_adjustment_cp"] == 0, "ledger: historical discrepancy must stay open without adjustment")


def validate_finance_ledger_v2(root, state, ledger):
    """Day156 player-approved accounts; historical schema1 remains supported."""
    keys(ledger, {"schema_version", "as_of", "source", "qualification", "currency", "controlled_cash", "arc_reconciliation", "restitution", "commitments", "excluded_property", "historical_reconstruction", "historical_discrepancies"}, "ledger")
    def amounts(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key.endswith("_cp") and item is not None:
                    if isinstance(item, dict):
                        for amount in item.values(): integer(amount, "ledger copper")
                    else: integer(item, "ledger copper", -10**12 if key == "delta_cp" else 0)
                amounts(item)
        elif isinstance(value, list):
            for item in value: amounts(item)
    amounts(ledger)
    repository_file(root, ledger["source"], "ledger.source")
    require(ledger["source"] == state["source"], "ledger: source differs")
    require(ledger["as_of"] == dict(date=state["date"], season=state["calendar"]["season"], day_of_season=state["calendar"]["day_of_season"], time=state["time"], location=state["location"], session_status=state["status"]), "ledger: checkpoint date/status mismatch")
    require(ledger["currency"] == dict(unit="cp", cp_per_gp=100, cp_per_sp=10), "ledger: currency units differ")
    require("not independently discovered historical receipts" in ledger["qualification"], "ledger: provenance qualification required")
    cash=ledger["controlled_cash"]
    keys(cash, {"total_cp", "accounts"}, "ledger.controlled_cash")
    accounts={}
    for a in cash["accounts"]:
        keys(a, {"id", "owner", "balance_cp", "basis"}, "ledger.account")
        for field in ("id", "owner", "basis"): string(a[field], "ledger.account."+field)
        require(a["id"] not in accounts, "ledger: duplicate cash account")
        accounts[a["id"]]=a["balance_cp"]
    require(set(accounts) == {"personal_purse", "legacy_secured", "general_treasury", "emergency_reserve", "operating_reserve", "savings", "expedition_reserve", "development", "research", "blackscale_private", "ashvale_restitution"}, "ledger: account coverage differs")
    require(sum(accounts.values()) == cash["total_cp"] == copper(state["money"]["total_gp_sp"]), "ledger: account total differs")
    arc=ledger["arc_reconciliation"]
    keys(arc, {"opening_cp", "events", "closing_cp", "automatic_future_income", "day137_bridge"}, "ledger.arc")
    require(arc["automatic_future_income"] is False, "ledger: automatic future income forbidden")
    string(arc["day137_bridge"], "ledger.day137_bridge")
    expected={"night_sovereign":-51500,"vanguard_remaining":-9400,"new_operating_surplus":6900,"provisions":-200,"sorn_cash_restitution":15400}
    require(len(arc["events"]) == len(expected), "ledger: duplicate or missing arc event")
    seen=set()
    for event in arc["events"]:
        keys(event, {"id", "delta_cp", "application_count"}, "ledger.event")
        require(event["id"] in expected and event["id"] not in seen, "ledger: duplicate or unknown arc event")
        seen.add(event["id"])
        require(type(event["application_count"]) is int and event["application_count"] == 1, "ledger: event must apply once")
        require(event["delta_cp"] == expected[event["id"]], "ledger: arc event amount differs")
    require(arc["opening_cp"] + sum(e["delta_cp"] for e in arc["events"]) == arc["closing_cp"] == cash["total_cp"], "ledger: arc reconciliation differs")
    rest=ledger["restitution"]
    keys(rest, {"cash_components_cp", "cash_cp", "noncash_appraisal_cp", "combined_cp", "noncash_entity", "liens_recorded", "personal_transferable_holdings_exhausted", "future_legal_review_possible", "crown_and_third_party_property_excluded"}, "ledger.restitution")
    require(rest["cash_components_cp"] == dict(strongbox=6340,private_savings=4760,horse_and_tack_sale=2200,furniture=1200,jewelry=900), "ledger: restitution components differ")
    require(sum(rest["cash_components_cp"].values()) == rest["cash_cp"] == accounts["ashvale_restitution"] == 15400, "ledger: restitution cash differs")
    require(rest["noncash_appraisal_cp"] == 5500 and rest["combined_cp"] == rest["cash_cp"]+rest["noncash_appraisal_cp"], "ledger: restitution noncash separation differs")
    require(rest["noncash_entity"] == "briarstone-cottage" and rest["liens_recorded"] is False, "ledger: property identity/liens differ")
    for field in ("personal_transferable_holdings_exhausted", "future_legal_review_possible", "crown_and_third_party_property_excluded"):
        require(rest[field] is True, "ledger: settlement limits differ")
    commit=ledger["commitments"]
    keys(commit, {"expansion_committed_cp", "expansion_paid_cp", "uncommitted_cp", "construction_started"}, "ledger.commitments")
    require(commit["expansion_committed_cp"] == 31700 and commit["expansion_paid_cp"] == 0 and commit["construction_started"] is False, "ledger: expansion must remain unpaid/unbuilt")
    require(cash["total_cp"]-commit["expansion_committed_cp"] == commit["uncommitted_cp"], "ledger: uncommitted cash differs")
    excluded={a["id"]:a for a in ledger["excluded_property"]}
    require(len(excluded)==len(ledger["excluded_property"]) and set(excluded)=={"provisional_historic_coinage","office_petty_cash","lyanna_personal","academy_cash","academy_refundable_deposit","seized_custody_funds","merchant_property","unreconciled_salvage","estate_property","briarstone_cottage"}, "ledger: exclusions coverage differs")
    for a in excluded.values():
        require(a["included_in_controlled_cash"] is False, "ledger: excluded property cannot enter cash")
        string(a["status"], "ledger.excluded.status")
    require(excluded["briarstone_cottage"]["amount_cp"] == rest["noncash_appraisal_cp"], "ledger: cottage appraisal differs")
    for ident, amount in (("provisional_historic_coinage", copper(state["money"]["provisional_historic_gp_sp"])), ("office_petty_cash", copper(state["money"]["office_petty_gp_sp"])), ("academy_cash", copper(state["context"]["academy"]["latest_reported_cash_gp_sp"])), ("academy_refundable_deposit", copper(state["context"]["academy"]["refundable_lease_deposit_gp_sp"]))):
        require(excluded[ident]["amount_cp"] == amount, "ledger: excluded holdings differ")
    historical=ledger["historical_reconstruction"]
    keys(historical, {"ledger", "surplus_cp", "application_count"}, "ledger.historical_reconstruction")
    repository_file(root,historical["ledger"],"ledger.historical_reconstruction")
    require(historical["surplus_cp"] == 52000 and type(historical["application_count"]) is int and historical["application_count"] == 1, "ledger: historical distribution must apply once")
    require(len(ledger["historical_discrepancies"]) == 1, "ledger: historical ruling required")
    gap=ledger["historical_discrepancies"][0]
    keys(gap, {"id", "difference_cp", "status", "discovered_receipts", "current_cash_adjustment_cp"}, "ledger.discrepancy")
    require(gap["id"] == "day472-to-day124" and gap["difference_cp"] == 12800 and gap["status"] == "RESOLVED BY PLAYER-APPROVED RULING" and gap["discovered_receipts"] is False and gap["current_cash_adjustment_cp"] == 0, "ledger: discrepancy requires player ruling without invented receipts/adjustment")


def validate(root):
    root = Path(root).resolve()
    idx = read_json(root / "index.json")
    keys(idx, {"schema_version", "project", "authoritative_root", "entries", "archive_index"}, "index")
    require(type(idx["schema_version"]) is int and idx["schema_version"] == 2, "index: unsupported schema_version")
    string(idx["project"], "index.project")
    require(idx["authoritative_root"] == "entities/", "index: authoritative_root must be entities/")
    entries = idx["entries"]
    require(isinstance(entries, list) and bool(entries), "index.entries must be a nonempty list")
    if __package__:
        from .character_sheets import validate_sheet
    else:
        from character_sheets import validate_sheet
    ids, paths, records = set(), set(), {}
    for entry in entries:
        keys(entry, {"id", "type", "title", "path", "status", "visibility", "tags"}, "index entry")
        for field in ("id", "type", "title", "path", "status", "visibility"):
            string(entry[field], f"index entry.{field}")
        require(entry["id"] not in ids, f"duplicate entity ID: {entry['id']}")
        require(entry["path"] not in paths, f"duplicate entity path: {entry['path']}")
        ids.add(entry["id"])
        paths.add(entry["path"])
        require(isinstance(entry["tags"], list) and all(isinstance(t, str) and t.strip() for t in entry["tags"]),
                f"{entry['id']}: tags must be a list of nonempty strings")
        path = repository_file(root, entry["path"], "index entry.path")
        data = frontmatter(path)
        require(entry["path"] == f"entities/{data['type']}/{data['id']}.md", f"{entry['id']}: ID/type/path mismatch")
        for field in ("id", "type", "status", "visibility"):
            require(data[field] == entry[field], f"{entry['path']}: metadata mismatch {field}")
        for ref in data["source_refs"]:
            repository_file(root, ref, f"{entry['path']}.source_refs")
        if data["type"] == "characters":
            validate_sheet(root, path, data["id"], require, repository_file,
                           lambda text: yaml.load(text, Loader=UniqueLoader))
        records[entry["id"]] = data
    actual = {p.relative_to(root).as_posix() for p in (root / "entities").rglob("*") if p.is_file()}
    require(actual == paths, f"entity/index coverage mismatch: unindexed={sorted(actual - paths)}, missing={sorted(paths - actual)}")

    if "species-and-lineage-registry" in records:
        if __package__:
            from .species_registry import validate_species
        else:
            from species_registry import validate_species
        validate_species(root, records, require, repository_file, unique_json)

    if "relationship-registry" in records:
        if __package__:
            from .validate_relationships import load_store
        else:
            from validate_relationships import load_store
        try:
            load_store(root)
        except (ValueError, KeyError, TypeError) as exc:
            raise ValidationError(f"VLRS: {exc}") from exc

    if "theron-capability-registry" in records:
        if __package__:
            from .campaign_context import read_capabilities
            from .identity_review import validate_reviews
        else:
            from campaign_context import read_capabilities
            from identity_review import validate_reviews
        read_capabilities(root)
        validate_reviews(root)

    if "living-character-system" in records:
        if __package__:
            from .validate_characters import validate_vlcs
        else:
            from validate_characters import validate_vlcs
        validate_vlcs(root, records, verify_artwork=False)

    if (root / "state/agency/registry.json").is_file():
        if __package__:
            from .agency import validate_agency
        else:
            from agency import validate_agency
        validate_agency(root)

    if (root / "state/cultures/registry.json").is_file():
        if __package__:
            from .validate_cultures import validate_cultures
        else:
            from validate_cultures import validate_cultures
        validate_cultures(root, deep=False)

    if (root / "state/naming/publication.json").is_file():
        if __package__:
            from .validate_names import validate_naming
        else:
            from validate_names import validate_naming
        validate_naming(root, deep=False)

    if (root / "state/events/registry.json").is_file():
        if __package__:
            from .shared_events import validate_ledger
        else:
            from shared_events import validate_ledger
        validate_ledger(root, committed=True)

    archive_path = repository_file(root, idx["archive_index"], "index.archive_index")
    legacy = read_json(archive_path)
    keys(legacy, {"schema_version", "modules"}, "archive index")
    require(type(legacy["schema_version"]) is int and legacy["schema_version"] == 1, "archive: unsupported schema_version")
    require(isinstance(legacy["modules"], list), "archive.modules must be a list")
    archive_paths = set()
    for module in legacy["modules"]:
        keys(module, {"path", "title", "source", "authority"}, "archive module")
        path = repository_file(root, module["path"], "archive module.path")
        require(module["path"].startswith("archive/legacy-modules/") and path.suffix == ".md", "archive: invalid module path")
        require(module["path"] not in archive_paths, "archive: duplicate module path")
        archive_paths.add(module["path"])
        string(module["title"], "archive module.title")
        require(module["authority"] == "archival-only", "archive: invalid authority")
        source = string(module["source"], "archive module.source")
        require("/" not in source and "\\" not in source, "archive source must be a basename relative to archive/")
        repository_file(root, f"archive/{source}", "archive module.source")
    actual_archive = {p.relative_to(root).as_posix() for p in (root / "archive/legacy-modules").rglob("*.md")}
    require(archive_paths == actual_archive, "archive/index coverage mismatch")

    state = read_json(root / "state/checkpoint.json")
    validate_state(state)
    repository_file(root, state["source"], "checkpoint.source")
    for ident in state["context"]["companions_present"] + list(state["context"]["party_roles"]):
        require(ident in records, f"context: unknown companion/role entity {ident}")
    require(state["context"]["academy"]["entity"] in records, "context: missing academy entity")
    if state["schema_version"] == 4:
        custody = state["custody"]
        for ident in custody["detainees"] + custody["free_people"] + [custody["guard"]]:
            require(ident in records and records[ident]["type"] == "characters", f"custody: unknown character {ident}")
    if state["schema_version"] == 6:
        if __package__: from .finance_v3 import validate_checkpoint6
        else: from finance_v3 import validate_checkpoint6
        validate_checkpoint6(root, state)
    if state["schema_version"] in {5, 6}:
        validate_finance_ledger(root, state)
    flat = {}
    for key, value in state.items():
        if isinstance(value, dict):
            flat.update({f"{key}.{k}": v for k, v in value.items()})
        elif key != "source":
            flat[key] = value
    owners = {k: set(v) for k, v in OWNERS.items()}
    if state["schema_version"] in {3, 4, 5, 6}:
        money_fields = MONEY_FIELDS_V4 if state["schema_version"] in {4, 5, 6} else MONEY_FIELDS_V3
        owners["party-finances"] = {f"money.{k}" for k in money_fields}
        owners["theron-ashvale"] |= {f"resources.{k}" for k in RESOURCES}
    for entity_id, expected in owners.items():
        require(entity_id in records, f"missing authoritative snapshot entity: {entity_id}")
        values = records[entity_id].get("checkpoint_values")
        keys(values, expected, f"{entity_id}.checkpoint_values")
        for key, value in values.items():
            if key.startswith("money."):
                equal = copper(value, f"{entity_id}.{key}") == copper(flat[key], key)
            else:
                equal = type(value) is type(flat[key]) and value == flat[key]
            require(equal, f"checkpoint/entity mismatch: {entity_id} {key}")
    for entity_id, data in records.items():
        require(entity_id in OWNERS or "checkpoint_values" not in data,
                f"{entity_id}: unexpected checkpoint_values (declare ownership in validator)")
    if __package__:
        from .travel import validate_geography
    else:
        from travel import validate_geography
    validate_geography(root, records, require, repository_file, unique_json)
    if __package__:
        from .settlements import validate_settlements
    else:
        from settlements import validate_settlements
    validate_settlements(root, records, require, repository_file, unique_json)
    if __package__:
        from .settlement_expansion import validate_settlement_expansion
    else:
        from settlement_expansion import validate_settlement_expansion
    validate_settlement_expansion(root, records, require, repository_file, unique_json)
    if __package__:
        from .justice import validate_justice
    else:
        from justice import validate_justice
    validate_justice(root, records, require, repository_file, unique_json)
    if __package__:
        from .governments import validate_governments
    else:
        from governments import validate_governments
    validate_governments(root, records, require, repository_file, unique_json)
    if __package__:
        from .guilds import validate_guilds
    else:
        from guilds import validate_guilds
    validate_guilds(root, records, require, repository_file, unique_json)
    if __package__:
        from .guild_underworld import validate_guild_underworld
    else:
        from guild_underworld import validate_guild_underworld
    validate_guild_underworld(root, records, require, repository_file, unique_json)
    if __package__:
        from .dungeons import validate_dungeons
    else:
        from dungeons import validate_dungeons
    validate_dungeons(root, records, require, repository_file, unique_json)
    if __package__:
        from .dungeon_designs import validate_dungeon_designs
    else:
        from dungeon_designs import validate_dungeon_designs
    validate_dungeon_designs(root, records, require, repository_file, unique_json)
    if __package__:
        from .magic_combat import validate_magic_combat
    else:
        from magic_combat import validate_magic_combat
    validate_magic_combat(root, records, require, repository_file, unique_json)
    if __package__:
        from .economy import validate_economy
    else:
        from economy import validate_economy
    try:
        validate_economy(root, records, require, repository_file, unique_json)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    if __package__:
        from .autonomy import validate_autonomy
    else:
        from autonomy import validate_autonomy
    try:
        validate_autonomy(root, records, require, repository_file, unique_json)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    if __package__:
        from .quest_framework import validate_quest_framework
    else:
        from quest_framework import validate_quest_framework
    try:
        quest_readiness = validate_quest_framework(root, records, require, repository_file, unique_json)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    if __package__:
        from .gm_dashboard import validate_gm_continuity
    else:
        from gm_dashboard import validate_gm_continuity
    try:
        validate_gm_continuity(root, records, require, repository_file, unique_json)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    if __package__:
        from .validate_combat import validate_combat
    else:
        from validate_combat import validate_combat
    validate_combat(root)
    if __package__:
        from .economy_context import validate_references
    else:
        from economy_context import validate_references
    try:
        validate_references(root)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    if __package__:
        from .inventory_context import validate_inventory
    else:
        from inventory_context import validate_inventory
    validate_inventory(root)
    if __package__:
        from .magic_registry import validate_magic
    else:
        from magic_registry import validate_magic
    validate_magic(root)
    if __package__:
        from .spell_registry import validate_spells
    else:
        from spell_registry import validate_spells
    validate_spells(root)
    if __package__:
        from .magic_progression import validate_progression
    else:
        from magic_progression import validate_progression
    validate_progression(root)
    if __package__:
        from .magic_education import validate_education
    else:
        from magic_education import validate_education
    validate_education(root)
    if __package__:
        from .magic_engineering import validate_engineering
    else:
        from magic_engineering import validate_engineering
    validate_engineering(root)
    if __package__:
        from .advanced_magic import validate_advanced
    else:
        from advanced_magic import validate_advanced
    validate_advanced(root)
    if __package__:
        from .ecology import validate_ecology
    else:
        from ecology import validate_ecology
    validate_ecology(root)
    if __package__:
        from .mythology import validate_mythology
    else:
        from mythology import validate_mythology
    validate_mythology(root)
    if __package__:
        from .religion import validate_religion
    else:
        from religion import validate_religion
    validate_religion(root)
    if __package__:
        from .factions import validate_factions
    else:
        from factions import validate_factions
    validate_factions(root)
    if __package__:
        from .underworld import validate_underworld
    else:
        from underworld import validate_underworld
    validate_underworld(root)
    if __package__:
        from .guild_context import validate_living_guilds
    else:
        from guild_context import validate_living_guilds
    validate_living_guilds(root)
    if __package__:
        from .quest_context import validate_quests
    else:
        from quest_context import validate_quests
    validate_quests(root)
    if __package__:
        from .travel_context import validate_travel
    else:
        from travel_context import validate_travel
    validate_travel(root)
    if __package__:
        from .session_bridge import release_check
    else:
        from session_bridge import release_check
    release_check(root)
    if (root / "state/progression").exists():
        if __package__:
            from .character_progression import validate_progression
        else:
            from character_progression import validate_progression
        validate_progression(root)
    if (root / "state/holidays").exists():
        if __package__:
            from .holiday_registry import load_holidays
        else:
            from holiday_registry import load_holidays
        try:
            load_holidays(root)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
    if (root / "state/seasonal-life").exists():
        if __package__:
            from .seasonal_life import load_catalog
        else:
            from seasonal_life import load_catalog
        try:
            load_catalog(root)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
    if (root / "state/culinary").exists() or "living-culinary-system" in records:
        if __package__:
            from .culinary_system import load_catalog as load_culinary_catalog
            from .culinary_practice import load_practice
            from .culinary_context import load_release
        else:
            from culinary_system import load_catalog as load_culinary_catalog
            from culinary_practice import load_practice
            from culinary_context import load_release
        require("living-culinary-system" in records, "culinary registry requires its indexed rules owner")
        culinary = load_culinary_catalog(root)
        load_practice(root, culinary)
        load_release(root, culinary)
    quest_note = (f"; proposed quest plan pending {len(quest_readiness['missing_answer_approvals'])} answer approvals / "
                  f"{len(quest_readiness['unfilled_clue_route_ids'])} clue routes" if quest_readiness else "")
    return f"OK: {len(entries)} entity records, {len(archive_paths)} archived modules, checkpoint valid" + quest_note


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        print(validate(args.root))
    except (ValidationError, OSError, UnicodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

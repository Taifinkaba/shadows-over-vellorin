"""Validate the adopted Caelthorne close against its historical account boundaries."""

import json
import re

if __package__:
    from . import session_wandering_bard
    from .validate import HIDDEN_TREASURES_SOURCE, copper, read_json, require
else:
    import session_wandering_bard
    from validate import HIDDEN_TREASURES_SOURCE, copper, read_json, require


PRIOR = "archive/checkpoints/year861-day102"
DATE = "Year 862 Day 61"
TIME = "20:45"
LOCATION = "Chandler's House, Caelthorne"
CONTRACT_SHARES = {
    "WG-CT-862-025-001": 370,
    "WG-CT-862-040-001": 180,
    "WG-CT-862-051-001": 140,
    "WG-CT-862-058-001": 540,
}


def validate_checkpoint(root, state):
    prior = read_json(root / (PRIOR + ".json"))
    session_wandering_bard.validate_checkpoint(root, prior)
    require((state["date"], state["time"], state["location"], state["status"])
            == (DATE, TIME, LOCATION, "ENDED"), "Hidden Treasures: endpoint differs")
    require(state["theron"] == dict(prior["theron"], hp=5448, hp_max=5448, defense=72)
            and state["world"] == prior["world"] and state["custody"] == prior["custody"],
            "Hidden Treasures: unsupported stat or historical change")
    require(state["resources"] == dict(prior["resources"], equipped_defense=72),
            "Hidden Treasures: unsupported equipment or reservoir change")
    provenance = state["provenance"]
    require(provenance["conditional_defense"] == 90
            and provenance["historical_checkpoint_ref"] == PRIOR + ".json"
            and provenance["adoption_source_ref"] == state["source"],
            "Hidden Treasures: defense or source differs")
    road = provenance["wandering_bard"]
    require(road["public_rank"] == "E" and road["public_identity"] == "Duskiel"
            and road["captain_id"] == "garrun-flintbeard" and road["active_contract"] is None
            and road["internal_mana_armor_active"] is False
            and road["transformation_active"] is False
            and road["legion_total"] == 85 and road["harvest_vitality"] == 23,
            "Hidden Treasures: closing posture, captaincy or Legion differs")


def validate_finances(root, state, ledger):
    prior = read_json(root / (PRIOR + "-finance-ledger.json"))
    session_wandering_bard.validate_finances(root, read_json(root / (PRIOR + ".json")), prior)
    scene = dict(date=DATE, time=TIME, location=LOCATION, annual_day=61,
                 season=None, session_status="ENDED")
    require(ledger["schema_version"] == 16 and ledger["source"] == HIDDEN_TREASURES_SOURCE
            and ledger["previous_ledger_ref"] == PRIOR + "-finance-ledger.json"
            and ledger["as_of"] == ledger["endpoint"]["as_of"] == scene,
            "Hidden Treasures: finance endpoint or provenance differs")
    domestic = prior["controlled_cash"]["total_cp"]
    require(domestic == ledger["controlled_cash"]["total_cp"] == ledger["endpoint"]["total_cp"]
            == copper(state["money"]["total_gp_sp"])
            and ledger["bridge"] == dict(opening_cp=domestic, closing_cp=domestic, net_change_cp=0)
            and ledger["automatic_future_income"] is False,
            "Hidden Treasures: domestic history or automatic income differs")
    accounts = ledger["wandering_accounts"]
    reserve = accounts["original-emergency-reserve"]
    road = state["provenance"]["wandering_bard"]
    require(reserve == prior["wandering_accounts"]["original-emergency-reserve"]
            and reserve["balance_cp"] == road["emergency_reserve_cp"]
            and accounts["independent-holdings"]["dsi"] == prior["wandering_accounts"]["independent-holdings"]["dsi"],
            "Hidden Treasures: reserve or DSI boundary differs")

    rows = ledger["transactions"]
    old_rows = prior["transactions"]
    require(rows[:len(old_rows)] == old_rows and len({row["id"] for row in rows}) == len(rows),
            "Hidden Treasures: changed or duplicated historical postings")
    pending = {row["id"]: row for row in rows[len(old_rows):]}
    require(len(pending) == 43, "Hidden Treasures: itemized posting count differs")
    purse = accounts["earned-personal-purse"]
    bridge = purse["year862_reconciliation"]
    prior_purse = prior["wandering_accounts"]["earned-personal-purse"]
    require(bridge["prior_report_cp"] == prior_purse["balance_cp"]
            and bridge["opening_cp"] == 66365
            and bridge["historical_gap_cp"] == bridge["opening_cp"] - bridge["prior_report_cp"],
            "Hidden Treasures: incorrect unposted historical gap")
    balance = bridge["opening_cp"]
    shares = {}
    share_event_ids = {}
    expected_periods = ["D10–19", "D20–22", "D23–34", "D35–42", "D43–52", "D53–61"]
    require([period["period"] for period in bridge["periods"]] == expected_periods,
            "Hidden Treasures: period coverage differs")
    for period in bridge["periods"]:
        require(period["opening_cp"] == balance, "Hidden Treasures: purse opening differs")
        for ident in period["transaction_ids"]:
            row = pending.pop(ident, None)
            require(row is not None, "Hidden Treasures: missing or duplicate period posting")
            require(row["account_id"] == "earned-personal-purse"
                    and row["period"] == period["period"]
                    and row["source_ref"] == HIDDEN_TREASURES_SOURCE
                    and type(row["amount_cp"]) is int and row["amount_cp"] > 0
                    and type(row["cash_effect_cp"]) is int,
                    "Hidden Treasures: purse transaction scope differs")
            expected = {"inflow": ("received", row["amount_cp"]),
                        "outflow": ("paid", -row["amount_cp"])}
            require((row["status"], row["cash_effect_cp"]) == expected.get(row["direction"]),
                    "Hidden Treasures: purse transaction direction differs")
            if "contract_id" in row:
                cid = row["contract_id"]
                require(cid not in shares and row["kind"] == "contract-share",
                        "Hidden Treasures: duplicate or invalid contract share")
                shares[cid] = row["cash_effect_cp"]
                share_event_ids[cid] = ident
            balance += row["cash_effect_cp"]
        require(balance == period["closing_cp"], "Hidden Treasures: purse closing differs")
    require(not pending and shares == CONTRACT_SHARES
            and balance == purse["balance_cp"] == road["earned_purse_cp"] == 42278,
            "Hidden Treasures: purse balance or contract shares differ")

    for cid, share in shares.items():
        owner = root / "entities/quests" / (cid.lower() + ".md")
        match = re.search(r"```json\n(.*?)\n```", owner.read_text(), re.S) if owner.is_file() else None
        require(match is not None, f"Hidden Treasures: missing settlement owner for {cid}")
        try:
            settlement = json.loads(match[1])
        except ValueError as exc:
            require(False, f"Hidden Treasures: invalid contract settlement {cid}: {exc}")
        require(settlement["contract_id"] == cid and settlement["company_id"] == "crossroads-company"
                and settlement["members"] == 6
                and all(type(settlement[field]) is int and settlement[field] >= 0
                        for field in ("gross_cp", "expenses_cp", "net_cp", "share_cp"))
                and settlement["gross_cp"] - settlement["expenses_cp"] == settlement["net_cp"]
                == share * settlement["members"]
                and settlement["share_cp"] == share
                and settlement["finance_event_id"] == share_event_ids[cid],
                f"Hidden Treasures: contract settlement differs for {cid}")

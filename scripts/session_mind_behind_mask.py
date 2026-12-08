"""Validate adopted Day 117 character, contract and cash evidence."""
import json
import re

if __package__:
    from . import session_hidden_treasures
    from .validate import MASK_SOURCE, copper, read_json, require
else:
    import session_hidden_treasures
    from validate import MASK_SOURCE, copper, read_json, require

PRIOR = "archive/checkpoints/year862-day61"
SCENE = dict(date="Year 862 Day 117", time="21:00", location="Hollow Exchange, Caelthorne")
CONTRACTS = {"069-001": (3488, 9, 8), "086-001": (4200, 2, 0),
             "086-002": (5700, 9, 0), "110-001": (4300, 9, 0)}


def validate_checkpoint(root, state):
    prior = read_json(root / (PRIOR + ".json"))
    session_hidden_treasures.validate_checkpoint(root, prior)
    require(all(state[key] == value for key, value in SCENE.items()) and state["status"] == "ENDED",
            "Mask: checkpoint must end at the played Day 117 scene")
    require(state["theron"] == dict(prior["theron"], hp=5451, hp_max=5451)
            and state["world"] == prior["world"] and state["custody"] == prior["custody"],
            "Mask: historical resources or state changed without basis")
    resources = dict(prior["resources"], equipped_defense=78, equipped_defense_contributions={"venom-loadout": 6})
    require(state["resources"] == resources, "Mask: equipped defense or independent resources differ")
    provenance = state["provenance"]
    require(provenance["adoption_source_ref"] == MASK_SOURCE and provenance["historical_checkpoint_ref"] == PRIOR + ".json",
            "Mask: checkpoint provenance differs")
    road = provenance["wandering_bard"]
    expected = dict(active_persona="Venom", public_rank="E", venom_public_rank=None, active_contract=None,
                    internal_mana_armor_active=False, transformation_active=False, captain_id="garrun-flintbeard",
                    legion_total=89, harvest_vitality=30, innate_physical_resistance_percent=16,
                    tested_direct_magic_resistance_percent=6, earned_purse_cp=165647, emergency_reserve_cp=42420)
    require(all(road[key] == value and type(road[key]) is type(value) for key, value in expected.items()),
            "Mask: persona, party authority, resistance or retained holdings differ")


def validate_finances(root, state, ledger):
    prior = read_json(root / (PRIOR + "-finance-ledger.json"))
    session_hidden_treasures.validate_finances(root, read_json(root / (PRIOR + ".json")), prior)
    as_of = dict(**SCENE, annual_day=117, season=None, session_status="ENDED")
    require(ledger["source"] == MASK_SOURCE and ledger["schema_version"] == 17
            and ledger["previous_ledger_ref"] == PRIOR + "-finance-ledger.json"
            and ledger["as_of"] == ledger["endpoint"]["as_of"] == as_of
            and ledger["automatic_future_income"] is False, "Mask: invalid ledger endpoint")
    domestic = prior["controlled_cash"]["total_cp"]
    require(ledger["controlled_cash"] == prior["controlled_cash"]
            and ledger["bridge"] == prior["bridge"]
            and domestic == ledger["endpoint"]["total_cp"] == copper(state["money"]["total_gp_sp"]),
            "Mask: domestic funds must remain separate")
    accounts = ledger["wandering_accounts"]
    previous_accounts = prior["wandering_accounts"]
    require(accounts["original-emergency-reserve"] == previous_accounts["original-emergency-reserve"]
            and accounts["independent-holdings"]["dsi"] == previous_accounts["independent-holdings"]["dsi"],
            "Mask: reserves or DSI changed without evidence")
    older = prior["transactions"]
    rows = ledger["transactions"]
    require(rows[:len(older)] == older and len({row["id"] for row in rows}) == len(rows), "Mask: historical or duplicate posting")
    pending = {row["id"]: row for row in rows[len(older):]}
    purse = accounts["earned-personal-purse"]
    reconciliation = purse["day117_reconciliation"]
    anchors = reconciliation["date_anchors_cp"]
    balance = previous_accounts["earned-personal-purse"]["balance_cp"]
    day = 61
    for period in reconciliation["periods"]:
        end = period["closing_day"]
        require(day == period["opening_day"] and end > day and period["opening_cp"] == balance == anchors[str(day)],
                "Mask: milestone period opening differs")
        effect = 0
        for ident in period["transaction_ids"]:
            row = pending.pop(ident, None)
            require(row is not None and row["account_id"] == "earned-personal-purse"
                    and row["source_ref"] == MASK_SOURCE and type(row["amount_cp"]) is int and row["amount_cp"] > 0,
                    "Mask: missing, duplicated or improperly scoped receipt")
            signed = row["amount_cp"] if row["direction"] == "inflow" else -row["amount_cp"]
            require(row["direction"] in {"inflow", "outflow"}
                    and signed == row["cash_effect_cp"] and type(row["cash_effect_cp"]) is int,
                    "Mask: cash effect differs")
            effect += signed
        closing = anchors[str(end)]
        require(period["documented_effect_cp"] == effect and closing == period["closing_cp"]
                and period["unitemized_difference_cp"] == closing - balance - effect,
                "Mask: discrepancy must be an unposted comparison")
        day, balance = end, closing
    require(not pending and day == 117 and balance == purse["balance_cp"] == 165647,
            "Mask: incomplete reconciliation")
    new_rows = rows[len(older):]
    receipts = {row["contract_id"]: row["amount_cp"] for row in new_rows if row["kind"] == "contract-share"}
    require(sum(row["kind"] == "contract-share" for row in new_rows) == len(receipts)
            and receipts == {"WG-CT-862-069-001": 3488, "WG-CT-862-086-001": 4200, "WG-CT-862-110-001": 4300},
            "Mask: actual participation and receipt boundaries differ")
    holds = accounts["independent-holdings"]["year862-day117"]
    require(sum(holds["npc_equipment_outflows_cp"].values()) == 34100 and holds["npc_cash_balances_cp"] is None
            and holds["freight_wagon_i_receivable_cp"] == 1000 and holds["fenn_royalty_paid_cp"] == 195,
            "Mask: independent accounts or receivables differ")
    actual = {row["event"]: row["cash_effect_cp"] for row in new_rows}
    require(len(actual) == len(new_rows)
            and all(actual[event] == value for event, value in {
                "ashwood-wagon-rental": 700, "halvek-final": 600, "edran-final": 300,
                "marwen-first-final": 700, "copperwheel-duskiel-royalty": 195,
                "gilded-shipment-payment": 15000, "gilded-vault-currency": 2260,
            }.items()), "Mask: rental, royalty or contract duplicated or changed")
    for suffix, (amount, count, remainder) in CONTRACTS.items():
        ident = f"wg-ct-862-{suffix}"
        owner = (root / "entities/quests" / f"{ident}.md").read_text()
        match = re.search(r"```json\n(.*?)\n```", owner, re.S)
        require(match is not None, f"Mask: missing contract settlement {ident}")
        record = json.loads(match[1])
        members = set(record["participants"])
        require(record["contract_id"] == ident.upper() and amount == record["share_cp"]
                and len(members) == len(record["participants"]) == count and record["remainder_cp"] == remainder
                and record["gross_cp"] - record["expenses_cp"] == record["net_cp"] == amount * count + remainder
                and ("duskiel" in members) == (suffix != "086-002")
                and ("veyla-thornroot" in members) == (suffix != "086-002"),
                f"Mask: contract share or participation differs for {ident}")

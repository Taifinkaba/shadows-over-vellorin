"""Validate the played Year 861 wandering checkpoint and independent cash accounts."""

if __package__:
    from . import session_eternal_legacy
    from .validate import WANDERING_BARD_SOURCE, copper, read_json, require
else:
    import session_eternal_legacy
    from validate import WANDERING_BARD_SOURCE, copper, read_json, require


PRIOR = "archive/checkpoints/year860-day365"
DATE = "Year 861 Day 102"
LOCATION = "Eastern woodland track outside Silverbrook"
DEPARTURE_SOURCE = "changes/chronicles/year861-days001-078-wandering-bard.md"


def validate_checkpoint(root, state):
    prior_ref = PRIOR + ".json"
    prior = read_json(root / prior_ref)
    session_eternal_legacy.validate_checkpoint(root, prior)
    require((state["date"], state["time"], state["location"], state["status"])
            == (DATE, "09:35", LOCATION, "ENDED"), "Wandering Bard: endpoint differs")
    require(state["theron"] == prior["theron"] and state["world"] == prior["world"]
            and state["custody"] == prior["custody"], "Wandering Bard: unsupported progression")
    require(state["resources"] == dict(prior["resources"], equipped_defense=52,
                                      equipped_defense_contributions={}),
            "Wandering Bard: road equipment or independent mana pools differ")
    require(state["provenance"]["historical_checkpoint_ref"] == prior_ref
            and state["provenance"]["adoption_source_ref"] == WANDERING_BARD_SOURCE,
            "Wandering Bard: checkpoint provenance differs")
    require(state["provenance"]["wandering_bard"] == dict(
        public_identity="Duskiel", public_rank="E", active_contract="WG-SB-861-101-001",
        captain_id="garrun-flintbeard", party_id="crossroads-company", combat_started=False,
        mana_suppression_active=True, ashvale_equipment_equipped=False,
        encounter_roll=6, regional_modifier=-2, adjusted_roll=4, offenders=5, demand_cp=1300,
    ), "Wandering Bard: public identity, leadership or unresolved confrontation differs")
    validate_rules(root)


def validate_finances(root, state, ledger):
    prior = read_json(root / (PRIOR + "-finance-ledger.json"))
    session_eternal_legacy.validate_finances(root, read_json(root / (PRIOR + ".json")), prior)
    rows = ledger["transactions"]
    require(ledger["schema_version"] == 15
            and ledger["previous_ledger_ref"] == PRIOR + "-finance-ledger.json"
            and ledger["source"] == WANDERING_BARD_SOURCE
            and len(rows) == len(prior["transactions"]) + 1
            and rows[:-1] == prior["transactions"]
            and len({row["id"] for row in rows}) == len(rows),
            "Wandering Bard: changed or duplicated financial history")
    withdrawal = rows[-1]
    require(withdrawal["id"] == "year861-departure-withdrawal"
            and withdrawal["destination_account_id"] == "original-emergency-reserve"
            and withdrawal["source_ref"] == DEPARTURE_SOURCE
            and withdrawal["amount_cp"] == 50_000 and withdrawal["cash_effect_cp"] == -50_000,
            "Wandering Bard: reserve withdrawal differs")
    opening = prior["controlled_cash"]["total_cp"]
    closing = opening + withdrawal["cash_effect_cp"]
    scene = dict(date=DATE, annual_day=102, season=None, time="09:35", location=LOCATION,
                 session_status="ENDED")
    require(ledger["as_of"] == ledger["endpoint"]["as_of"] == scene
            and closing == ledger["controlled_cash"]["total_cp"] == ledger["endpoint"]["total_cp"]
            == copper(state["money"]["total_gp_sp"])
            and ledger["bridge"] == dict(opening_cp=opening, closing_cp=closing, net_change_cp=-50_000),
            "Wandering Bard: domestic cash reconciliation differs")
    accounts = ledger["wandering_accounts"]
    reserve = accounts["original-emergency-reserve"]
    require(reserve["opening_transfer_cp"] == withdrawal["amount_cp"]
            and reserve["opening_transfer_cp"] - sum(reserve["purchases_cp"].values())
            == reserve["balance_cp"] == 42_420
            and reserve["requires_player_authorization"] is True,
            "Wandering Bard: emergency reserve differs")
    purse = accounts["earned-personal-purse"]
    anchors = purse["period_end_anchors_cp"]
    previous = anchors["78"]
    for period, activity in purse["period_activity"].items():
        closing_day = period.split("–")[1]
        closing_balance = previous + activity["income_cp"] - activity["expenses_cp"]
        require(closing_balance == anchors[closing_day], f"Wandering Bard: purse bridge {period}")
        previous = closing_balance
    detail = purse["day_101_102_detail_cp"]
    latest = purse["period_activity"]["101–102"]
    require(sum(value for value in detail.values() if value > 0) == latest["income_cp"]
            and -sum(value for value in detail.values() if value < 0) == latest["expenses_cp"]
            and previous == purse["balance_cp"] == 11_291,
            "Wandering Bard: earned purse reconciliation differs")
    holdings = accounts["independent-holdings"]
    require(holdings["crossroads-company"] ==
            dict(cash_cp=None, active_sponsor_deposit_cp=800, personal_cash=False)
            and holdings["dsi"]["ledger_ref"] == "state/dsi-finance-ledger.json",
            "Wandering Bard: sponsor deposit and DSI funds must remain independent")


def validate_rules(root):
    rules = root / "entities/rules"
    settings = (rules / "darker-world-simulation.md").read_text()
    for setting, level in (
        ("Road danger", 3), ("Criminal organizations", 4), ("Corruption and betrayal", 3),
        ("NPC independence", 5), ("Combat difficulty", 3), ("Dark subject matter", 3),
        ("Consequences and persistence", 4),
    ):
        require(f"| {setting} | {level}/5 |" in settings, f"Wandering Bard: {setting} differs")
    roads = (rules / "road-encounter-system.md").read_text()
    for band, description in (
        ("1–2", "Severe hostile encounter"),
        ("3–5", "Bandits, hostile adventurers or criminal activity"),
        ("6–8", "Dangerous creatures"),
        ("9–11", "Suspicious travelers or environmental hazards"),
        ("12–14", "Merchants, refugees or ordinary travelers"),
        ("15–17", "Uneventful travel"),
        ("18–19", "Beneficial discovery"),
        ("20", "Rare opportunity or unusual encounter"),
    ):
        require(f"| {band} | {description} |" in roads, f"Wandering Bard: encounter band {band} differs")
    for terrain, modifier in (
        ("Protected city roads", "+4"), ("Regularly patrolled trade roads", "+2"),
        ("Ordinary countryside", "0"), ("Unpatrolled woodland", "−2"),
        ("Known criminal territory", "−4"), ("Lawless or contested territory", "−6"),
    ):
        require(f"| {terrain} | {modifier} |" in roads, f"Wandering Bard: {terrain} modifier differs")
    project = (root / "entities/quests/the-wandering-tankard.md").read_text()
    require("Review date: Year 861 Day 305." in project
            and "Proposed beverage licensing system" in project,
            "Wandering Bard: Tankard review or licensing status differs")

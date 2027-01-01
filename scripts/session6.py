"""Validate Session VI's adopted endpoint and independently scoped receipts."""
if __package__:
    from .validate import VI_SOURCE, read_json, require, validate_finance_ledger_at_session4
else:
    from validate import VI_SOURCE, read_json, require, validate_finance_ledger_at_session4

OPENING = "archive/checkpoints/year862-day302.json"
PLACE = "Unidentified ancient installation, central relic chamber"
EVIDENCE = "changes/chronicles/year862-days302-318-session-vi-evidence.md"
RECEIPTS = {
    "s6-midnight-escort-advance": ("midnight-escort", 1500, "revenue", 307, EVIDENCE),
    "s6-midnight-escort-final": ("midnight-escort", 3000, "revenue", 307, EVIDENCE),
    "s6-silent-observatory-advance": ("silent-observatory-commission", 4000, "revenue", 308, EVIDENCE),
    "s6-silent-observatory-final": ("silent-observatory-commission", 13500, "revenue", 312, EVIDENCE),
    "s6-forbidden-relic-advance": ("forbidden-relic", 50000, "conditional-advance", 315, VI_SOURCE),
}


def validate_checkpoint(root, state):
    opening = read_json(root / OPENING)
    provenance = state["provenance"]
    close = provenance["session6"]
    require((state["date"], state["time"], state["location"], state["status"]) ==
            ("Year 862 Day 318", "17:00", PLACE, "ENDED"), "Session VI closing instant differs")
    require(state["source"] == provenance["adoption_source_ref"] == VI_SOURCE
            and provenance["historical_checkpoint_ref"] == OPENING
            and provenance["session"] == 6 and provenance["chapter"] == "VI",
            "Session VI closing provenance differs")
    require(state["theron"] == dict(opening["theron"], mp=7026)
            and close["individual_xp_postings"] is None, "Unsupported Session VI advancement or resources")
    require(close["day318_personal_mp"] == dict(start=7206, cycle_costs=[90, 90], end=7026,
                                               independent_reservoir_spent=0)
            and state["resources"] == dict(opening["resources"], equipped_defense=78,
                                          equipped_defense_contributions={"reported-kit-total-bonus": 6}),
            "Session VI personal and independent pools differ")
    require(all(state[key] == opening[key] for key in ("money", "world", "custody")),
            "Session VI created an unsupported historical owner change")
    bard = provenance["wandering_bard"]
    require(bard["active_persona"] == "Venom" and bard["active_contract"] is None
            and close["ward_sense_active"] is True and close["shadow_legion_deployed"] is False,
            "Session VI persona or passive state differs")
    require(close["active_quest_id"] == "forbidden-relic"
            and close["pending_operation"] == "Operation Forbidden Ascension"
            and close["relic_recovered"] is False and close["construct_operational_status"] is None,
            "Session VI pending action was changed or resolved")
    require(close["finance_as_of_checkpoint"] == opening["provenance"]["session5"]["finance_as_of_checkpoint"],
            "The prior domestic and Duskiel balance date must remain intact")


def historical_finance_view(ledger):
    """Project the separate domestic ledger before the two Session VI purse scopes."""
    historical = dict(ledger)
    historical.pop("session7_settlements", None)
    historical.pop("session8_preparation", None)
    scopes = [historical.pop(key, {}) for key in ("session6_venom", "session6_duskiel")]
    transaction_ids = {ident for scope in scopes for ident in scope.get("transaction_ids", ())}
    historical["transactions"] = [row for row in ledger["transactions"] if row["id"] not in transaction_ids]
    return historical


def validate_finances(root, state, ledger):
    historical = historical_finance_view(ledger)
    new = ledger["transactions"][len(historical["transactions"]):]
    expected = [
        dict(id=ident, event=quest, amount_cp=amount, cash_effect_cp=amount, direction="inflow",
             kind=kind, status="received", date=f"Year 862 Day {day}", account_id="venom-personal-funds",
             source_ref=source)
        for ident, (quest, amount, kind, day, source) in RECEIPTS.items()
    ]
    count = len(expected)
    require(new[:count] == expected, "Session VI receipts must be itemized, unique and scoped to Venom")
    venom = ledger["session6_venom"]
    duskiel = ledger["session6_duskiel"]
    venom_count = len(venom["transaction_ids"])
    expenses, purse = new[count:venom_count], new[venom_count:]
    require([row["id"] for row in new] == venom["transaction_ids"] + duskiel["transaction_ids"]
            and len({row["id"] for row in new}) == len(new)
            and all(row["id"].startswith("s6-") for row in new), "Session VI posting coverage differs")
    for scope, rows, account in ((venom, expenses, "venom-personal-funds"),
                                 (duskiel, purse, "duskiel-carried-purse")):
        require(scope["account_id"] == account and scope["opening_cp"] is None and scope["closing_cp"] is None,
                "Session VI opening and closing purse balances remain unknown")
        for row in rows:
            incoming = row["direction"] == "inflow"
            require(row["account_id"] == account and row["source_ref"] == EVIDENCE
                    and type(row["amount_cp"]) is int and row["amount_cp"] > 0
                    and (row["direction"], row["kind"], row["status"], row["cash_effect_cp"])
                    == (("inflow", "revenue", "received", row["amount_cp"]) if incoming
                        else ("outflow", "expense", "paid", -row["amount_cp"])),
                    "Unsupported Session VI secondary posting")
    itemized = sum(row["cash_effect_cp"] for row in expected)
    advance = expected[-1]["cash_effect_cp"]
    provisional = 69670
    spent = sum(row["amount_cp"] for row in expenses)
    require(all(row["direction"] == "outflow" for row in expenses)
            and (venom["itemized_receipts_cp"], venom["itemized_expenses_cp"], venom["itemized_net_cp"],
                 venom["conditional_advance_cp"], venom["provisional_net_cp"],
                 venom["provisional_net_excluding_advance_cp"], venom["unitemized_net_difference_cp"])
            == (itemized, spent, itemized - spent, advance, provisional, provisional - advance,
                provisional - itemized + spent)
            and (spent, venom["intact_delivery_receivable_cp"], venom["ordinary_salvage_appraisal_cp"],
                 venom["unsigned_recurring_projection_cp"]) == (2330, 125000, 2100, 68500),
            "Unsupported Venom cash, receivable, appraisal or projection")
    require(duskiel["itemized_inflows_cp"] == sum(r["amount_cp"] for r in purse if r["direction"] == "inflow")
            and duskiel["itemized_outflows_cp"] == sum(r["amount_cp"] for r in purse if r["direction"] == "outflow"),
            "Duskiel receipts are a separate scoped cash movement")
    ledger_checkpoint = state["provenance"]["session6"]["finance_as_of_checkpoint"]
    return validate_finance_ledger_at_session4(root, read_json(root / ledger_checkpoint), historical)

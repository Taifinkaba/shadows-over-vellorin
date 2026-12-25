"""Validate Session VI's adopted endpoint and independently scoped receipts."""
if __package__:
    from .validate import VI_SOURCE, read_json, require, validate_finance_ledger_at_session4
else:
    from validate import VI_SOURCE, read_json, require, validate_finance_ledger_at_session4

OPENING = "archive/checkpoints/year862-day302.json"
PLACE = "Unidentified ancient installation, central relic chamber"
RECEIPTS = {
    "s6-midnight-escort-advance": ("midnight-escort", 1500, "revenue", None),
    "s6-midnight-escort-final": ("midnight-escort", 3000, "revenue", None),
    "s6-silent-observatory-advance": ("silent-observatory-commission", 4000, "revenue", None),
    "s6-silent-observatory-final": ("silent-observatory-commission", 13500, "revenue", None),
    "s6-forbidden-relic-advance": ("forbidden-relic", 50000, "conditional-advance", "Year 862 Day 315"),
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
    """Remove the append-only Session VI receipts for historical ledger validation."""
    if "session6_venom" not in ledger:
        return ledger
    historical = dict(ledger)
    del historical["session6_venom"]
    historical["transactions"] = [row for row in ledger["transactions"] if row["id"] not in RECEIPTS]
    return historical


def validate_finances(root, state, ledger):
    historical = historical_finance_view(ledger)
    new = ledger["transactions"][len(historical["transactions"]):]
    expected = [
        dict(id=ident, event=quest, amount_cp=amount, cash_effect_cp=amount, direction="inflow",
             kind=kind, status="received", date=date, account_id="venom-personal-funds", source_ref=VI_SOURCE)
        for ident, (quest, amount, kind, date) in RECEIPTS.items()
    ]
    require(new == expected, "Session VI receipts must be itemized, unique and scoped to Venom")
    scope = ledger["session6_venom"]
    itemized = sum(row["cash_effect_cp"] for row in new)
    advance = new[-1]["cash_effect_cp"]
    provisional = 69670
    require(scope == dict(source_ref=VI_SOURCE, account_id="venom-personal-funds", opening_cp=None,
                          closing_cp=None, transaction_ids=list(RECEIPTS), provisional_net_cp=provisional,
                          provisional_net_excluding_advance_cp=provisional - advance,
                          itemized_receipts_cp=itemized, conditional_advance_cp=advance,
                          unitemized_net_difference_cp=provisional - itemized,
                          intact_delivery_receivable_cp=125000, ordinary_salvage_appraisal_cp=2100,
                          unsigned_recurring_projection_cp=68500),
            "Unsupported Venom cash, receivable, appraisal or projection")
    ledger_checkpoint = state["provenance"]["session6"]["finance_as_of_checkpoint"]
    return validate_finance_ledger_at_session4(root, read_json(root / ledger_checkpoint), historical)

"""Validate the year-end close against the archived expedition checkpoint."""
if __package__:
    from .validate import VII_SOURCE, read_json, require
else:
    from validate import VII_SOURCE, read_json, require

OPENING = "archive/checkpoints/year862-day318.json"


def validate_checkpoint(root, state):
    opening = read_json(root / OPENING)
    provenance = state["provenance"]
    close = provenance["session7"]
    bard = provenance["wandering_bard"]
    require((state["date"], state["time"], state["status"], state["calendar"]["annual_day"]) ==
            ("Year 862 Day 365", "23:00", "ENDED", 365), "Session VII closing instant differs")
    require((provenance["session"], provenance["chapter"], provenance["historical_checkpoint_ref"],
             provenance["adoption_source_ref"]) == (7, "VII", OPENING, VII_SOURCE)
            and state["location"] == "Sovereign Expedition Caravan, festival caravan grounds at Theron's Commercial Estate",
            "Session VII closing provenance or location differs")
    require(state["theron"] == dict(opening["theron"], mp=7206)
            and state["resources"] == dict(opening["resources"], equipped_defense=90,
                                           equipped_defense_contributions={"reported-kit-total-bonus": 18}),
            "Session VII character or independent pool reading differs")
    require(bard["active_persona"] == "Duskiel" and bard["last_encore_integrity"] == 100
            and not bard["transformation_active"] and not bard["internal_mana_armor_active"]
            and close["sleeping_worn_ids"] is None and close["rest_completed"] is False
            and close["individual_xp_postings"] is None, "Unsupported year-end state")


def validate_settlements(root, ledger):
    if __package__:
        from .session6 import validate_finances
    else:
        from session6 import validate_finances
    settlement = ledger["session7_settlements"]
    relic = settlement["forbidden_relic"]
    housing = settlement["bracer_housing"]
    advances = [tx["cash_effect_cp"] for tx in ledger["transactions"] if tx["id"] == relic["prior_advance_id"]]
    require(settlement["source_ref"] == VII_SOURCE and advances == [50000]
            and relic["delivery_cp"] == 125000 and sum(advances) + relic["delivery_cp"] == relic["total_paid_cp"]
            and relic["outstanding_cp"] == 0, "Intact-delivery settlement differs")
    require([(housing[key]["day"], housing[key]["paid_cp"]) for key in ("deposit", "balance")]
            == [(352, 500), (355, 2000)] and housing["total_paid_cp"] == 2500
            and housing["outstanding_cp"] == 0, "Housing commission settlement differs")
    return validate_finances(root, read_json(root / OPENING), ledger)

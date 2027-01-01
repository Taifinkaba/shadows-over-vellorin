"""Check the Bellmere close and the portion of preparation spending evidenced in public."""
if __package__:
    from . import session7
    from .validate import VIII_SOURCE, read_json, require
else:
    import session7
    from validate import VIII_SOURCE, read_json, require


def validate_checkpoint(root, state):
    archive = "archive/checkpoints/year862-day365.json"
    previous = read_json(root / archive)
    session7.validate_checkpoint(root, previous)
    provenance = state["provenance"]
    require((state["date"], state["time"], state["calendar"]["annual_day"], state["status"],
             state["location"]) == ("Year 863 Day 2", "14:03", 2, "ENDED",
                                    "Sovereign Expedition Caravan at Bellmere Hollow"),
            "Bellmere closing clock or location differs")
    require((provenance["session"], provenance["chapter"], provenance["historical_checkpoint_ref"],
             provenance["adoption_source_ref"]) == (8, "VIII", archive, VIII_SOURCE)
            and state["theron"] == previous["theron"] and state["resources"] == previous["resources"],
            "Bellmere closing provenance or resources differ")
    bard = provenance["wandering_bard"]
    require(bard["active_contract"] == "silence-of-the-third-bell" and bard["last_encore_integrity"] == 100
            and not bard["internal_mana_armor_active"] and bard["legion_total"] is None,
            "Bellmere contract, equipment or disclosure differs")


def validate_preparation(ledger):
    costs = ledger["session8_preparation"]
    purchases = sum(row["quantity"] * row["unit_cp"] for row in costs["purchases"])
    require(costs["source_ref"] == VIII_SOURCE and purchases == 369800
            and costs["gross_cost_cp"] - costs["handler_refund_cp"] == costs["net_cost_cp"] == 411320
            and purchases + costs["unitemized_medical_cp"] + costs["other_unitemized_net_cp"] == costs["net_cost_cp"]
            and costs["freight_credited_cp"] == 0, "Session VIII preparation reconciliation differs")

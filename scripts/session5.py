"""Validate the supported Session V closing readings against the unchanged opening."""
if __package__:
    from .character_progression import ATTRS, growth
    from .session4 import validate_historical_close
    from .validate import V_SOURCE, read_json, require
    from .character_context import read_sheet
else:
    from character_progression import ATTRS, growth
    from session4 import validate_historical_close
    from validate import V_SOURCE, read_json, require
    from character_context import read_sheet

OPENING = "archive/checkpoints/year862-day277.json"
PLACE = "Charcoal burner's clearing, eastern woodland, southern trade road"


def validate_historical_close_readings(root, state):
    opening = read_json(root / OPENING)
    validate_historical_close(root, opening)
    prior = opening["theron"]
    attributes = [prior[name] for name in ATTRS]
    gains = growth(attributes, [0, 0, 0, 2, 0, 0])
    hp_max = prior["hp_max"] + gains["hp_max"]
    expected = dict(prior, level=prior["level"] + 1, int=prior["int"] + 2,
                    hp=hp_max, hp_max=hp_max, mp=None, mp_max=prior["mp_max"] + gains["mp_max"])
    provenance = state["provenance"]
    close = provenance["session5"]
    require((state["date"], state["time"], state["location"], state["status"]) ==
            ("Year 862 Day 302", "15:45", PLACE, "ENDED")
            and state["source"] == provenance["adoption_source_ref"] == V_SOURCE
            and provenance["historical_checkpoint_ref"] == close["finance_as_of_checkpoint"] == OPENING
            and provenance["session"] == 5, "Session V closing endpoint differs")
    require(state["theron"] == expected and close["individual_xp_postings"] is None
            and close["last_reconciled_xp"] == opening["provenance"]["session4"]["migration_xp"],
            "Session V advancement must preserve the supported readings and unposted XP")
    pools = state["resources"]
    previous_pools = opening["resources"]
    require(pools == dict(previous_pools, staff_mp=None, aux_mana={
        key: dict(pool, current=None) for key, pool in previous_pools["aux_mana"].items()
    }), "Session V independent pool readings remain unverified")
    require(all(state[key] == opening[key] for key in ("money", "world", "custody")),
            "Session V created an unsupported owner change")
    bard = provenance["wandering_bard"]
    require(bard["earned_purse_cp"] is None and bard["emergency_reserve_cp"] is None
            and bard["harvest_vitality"] is None
            and close["mana_armor_ii_active"] is bard["internal_mana_armor_active"] is False,
            "Session V created an unsupported closing balance, vitality or armor effect")


def validate_checkpoint(root, state):
    validate_historical_close_readings(root, state)
    expected = state["theron"]
    sheet = read_sheet(root / "entities/characters/theron-ashvale.md")
    require(all(sheet.get(key) == value for key, value in expected.items())
            and sheet["xp"] is None, "Session V character sheet differs from the closing readings")
    require(sheet["resources"] == state["resources"],
            "Session V character sheet differs from the independent pool readings")

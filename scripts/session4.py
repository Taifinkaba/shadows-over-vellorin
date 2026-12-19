"""Day 277 administrative migration and close. No synthetic gameplay or die results."""
from copy import deepcopy
from itertools import combinations_with_replacement
from jsonschema import Draft202012Validator

if __package__:
    from . import thornbridge
    from .character_progression import STORE, growth, threshold, snapshot, read_sheet
    from .validate import read_json, require
else:
    import thornbridge
    from character_progression import STORE, growth, threshold, snapshot, read_sheet
    from validate import read_json, require

SOURCE = "changes/chronicles/year862-days241-277-ashen-mile.md"
OPEN = "archive/checkpoints/year862-day241"
PLACE = "Southern trade road, returning caravan"
MIGRATION = STORE / "day277-migration.json"
MAXIMA = {"garrun-flintbeard": (80, 56), "veyla-thornroot": (68, 48),
          "fenn-quickwhistle": (37, 51), "iselle-moonbrook": (44, 116),
          "elira-dawnpetal": (58, 121), "rhovan-ashfang": (62, 56),
          "morga-ironroot": (89, 44), "sylvara-emberveil": (41, 147)}


def possible_maxima(before, remaining, overrides=()):
    """Enumerate every nonnegative two-point split, without claiming an order was played."""
    outcomes = set()

    def visit(attrs, left, hp, mp):
        if not any(left):
            outcomes.add((hp, mp))
            return
        for i, j in combinations_with_replacement(range(6), 2):
            step = [int(i == k) + int(j == k) for k in range(6)]
            if all(n <= limit for n, limit in zip(step, left)):
                gains = growth(attrs, step, overrides=overrides)
                visit([a+b for a, b in zip(attrs, step)], [a-b for a, b in zip(left, step)],
                      hp + gains["hp_max"], mp + gains["mp_max"])

    visit(before["attributes"], remaining, before["hp_max"], before["mp_max"])
    return sorted(outcomes)


def migration(root, previous=()):
    rows = []
    for review in read_json(root / STORE / "assessments.json"):
        key = review["character_id"]
        before = review["previous"]
        hp, mp = MAXIMA[key]
        possible = possible_maxima(before, review["allocation"])
        require((hp, mp) in possible, "unreachable resource pair")
        level = review["proposed"]["level"]
        after = dict(review["proposed"], hp_max=hp, mp_max=mp, xp=threshold(level))
        rows.append(dict(character_id=key, previous=before, proposed=after, supersedes=review["receipt_id"],
                         resources=dict(hp_max=hp-before["hp_max"], mp_max=mp-before["mp_max"]),
                         allocation=review["allocation"], reported=[60, 121] if key=="elira-dawnpetal" else [hp, mp],
                         possible=[list(x) for x in possible], allocation_order=None,
                         assessment="Provisional maxima. Individual level sequence unknown. No documented growth override."))
        if key == "elira-dawnpetal":
            rows[-1]["revision"] = {
                "previous_maxima": [60, 119],
                "source": "docs/validation-modernization.md",
                "reason": "Player-approved provisional correction for healing development.",
            }
    old = read_json(root / (OPEN+".json"))["theron"]
    old["attributes"] = [old[k] for k in "str dex con int wis cha".split()]
    rows.append(dict(character_id="theron-ashvale", previous=dict(old, xp=None),
                     proposed=dict(old, xp=24000, cha=25, attributes=old["attributes"][:-1]+[25]), allocation=[0, 0, 0, 0, 0, 4],
                     resources=dict(hp_max=0, mp_max=0), supersedes=None, settled={"13": 2, "16": 2},
                     assessment="Player correction to CHA only. HP and MP claims unresolved."))
    for row in rows:
        ref = "s4-migration-" + row["character_id"]
        row.update(receipt_id=ref, event_id="day277-administrative-migration", effective=dict(year=862, day=277),
                   category="administrative-migration", xp=None, evidence=[SOURCE], visibility="gm",
                   state="applied", certification=None, reverses=None, economic=[], inventory=[])
        require(all(r["receipt_id"] != ref and (r["event_id"], r["character_id"]) !=
                    (row["event_id"], row["character_id"]) for r in previous), "duplicate migration")
    return rows


def validate_historical_close(root, state):
    old = read_json(root / (OPEN+".json"))
    thornbridge.validate_checkpoint(root, old)
    p = state["provenance"]
    require((state["date"], state["time"], state["location"], state["status"]) ==
            ("Year 862 Day 277", "16:30", PLACE, "ENDED") and p["session"] == 4 and
            p["historical_checkpoint_ref"] == OPEN+".json" and state["source"] == p["adoption_source_ref"] == SOURCE
            and state["calendar"]["annual_day"] == 277, "Session IV endpoint")
    require(state["theron"] == dict(old["theron"], cha=25) and all(state[k] == old[k] for k in
            ("resources", "world", "custody", "money")) and p["conditional_defense"] == old["provenance"]["conditional_defense"]
            and p["wandering_bard"] == dict(old["provenance"]["wandering_bard"], active_contract="The Ashen Mile",
                legion_total=2619, earned_purse_cp=144887, next_meeting=None), "Session IV identity or resources")
    close = p["session4"]
    require(close["migration_xp"] == threshold(16) and close["next_level_xp"] == threshold(17)
            and close["cha_modifier"] == (state["theron"]["cha"] - 10) // 2
            and close["regen_mp_per_second"] == 54 and close["permanent_members"] == 9
            and close["fleet_report"] == dict(vehicles=7, horses=21), "invalid Session IV totals")
    rows = read_json(root / MIGRATION)
    schema = Draft202012Validator(read_json(root / STORE / "receipt-schema.json"))
    require(rows == migration(root) and all(schema.is_valid(r) for r in rows), "invalid migration")
    data = read_json(root / "state/session4.json")
    records = {r["id"]: r for r in data["register"]}
    require(len(records) == len(data["register"]) and records["the-ashen-mile"]["record"] == data["contract"]
            and records["returning-caravan"]["record"]["horses"] == data["horses"]
            and records["returning-caravan"]["record"]["vehicles"] == data["vehicles"]
            and records["wayfarer-s-cottage-mk-i"]["owner"] == "Duskiel"
            and records["wayfarer-s-cottage-mk-i"]["spent_cp"] == 0
            and records["oswin-senior-wagon-driver"]["paid_cp"] == 0
            and records["grand-festival"]["record"]["actual_transfers_cp"] == 0,
            "inconsistent register or unplayed commitment")
    require(data["contract"]["paid_cp"] == 0 and data["contract"]["pending_cp"] == 28000
            and data["contract"]["restitution"] == 27 and data["roll_provenance"] == "unverified"
            and len(data["horses"]) == 8 and len(data["vehicles"]) == 3, "Session IV custody")


def validate_checkpoint(root, state):
    validate_historical_close(root, state)
    rows = read_json(root / MIGRATION)
    for r in rows:
        sheet = read_sheet(root / "entities/characters" / (r["character_id"]+".md"))
        actual = snapshot(sheet)
        require(r["receipt_id"] in sheet["progression_refs"], "missing migration reference")
        claims = sheet.get("living_profile", {}).get("sections", {}).get("combat", {})
        for key in ("str", "dex", "con", "int", "wis", "cha"):
            if key in claims:
                require(claims[key]["value"] == sheet[key], "profile disagrees with migration")
        if r["character_id"] == "theron-ashvale":
            require(sheet["cha"] == 25 and sheet["level"] == 16 and sheet["xp"] == 24000, "Theron correction")
        else:
            require(actual == r["proposed"], "migration drift "+r["character_id"])


def closing_ledger(root, state, movements):
    base = read_json(root / (OPEN+"-finance-ledger.json"))
    thornbridge.validate_finances(root, read_json(root / (OPEN+".json")), deepcopy(base))
    stamp = dict(date=state["date"], time=state["time"], location=PLACE, annual_day=277,
                 season=None, session_status="ENDED")
    purse = base["wandering_accounts"]["earned-personal-purse"]
    require([m["day"] for m in movements] == [242,243,245,246,246,247,247,247,248,251,262,267,274,275,276]
            and all(m["id"] == f"s4-purse-{i:02}" and type(m["cp"]) is int and m["description"]
                    for i, m in enumerate(movements, 1)), "incorrect posted movement")
    require([m["cp"] for m in movements] == [1300,-30940,-60,-2840,-360,-560,-3500,30,-120,-2200,-80,
            4000,3864,21210,-600] and len({m["id"] for m in movements}) == 15, "unsupported posting")
    opening = purse["balance_cp"]
    closing = opening + sum(m["cp"] for m in movements)
    require(closing == 144887, "incorrect earned purse")
    purse.update(balance_cp=closing, day277_reconciliation=dict(opening_cp=opening, reported_cp=closing,
                 net_change_cp=closing-opening, postings=movements,
                 day242="Reported 1600 CP distribution within net +1300. Difference -300 CP unitemized.",
                 day275="21210 CP clearance once. Cashbox and strongbox split unknown."))
    base.update(as_of=stamp, source=SOURCE, previous_ledger_ref=OPEN+"-finance-ledger.json")
    base["endpoint"].update(as_of=stamp, source_ref=SOURCE)
    return base


def validate_finances(root, state, ledger):
    movements = ledger["wandering_accounts"]["earned-personal-purse"]["day277_reconciliation"]["postings"]
    require(ledger == closing_ledger(root, state, movements), "unsupported Session IV finance change")

"""Read-only VLCS projections and historical review. Never write a sheet or clock."""
from pathlib import Path
import re

from jsonschema import Draft202012Validator

if __package__:
    from .character_context import read_sheet
    from .validate import read_json, require
else:
    from character_context import read_sheet
    from validate import read_json, require

STORE = Path("state/progression")
ROOT = Path(__file__).resolve().parents[1]
ATTRS = "str dex con int wis cha".split()
FIELDS = "level rank hp hp_max mp mp_max defense equipped_defense skills abilities".split()
RULES = read_json(ROOT / STORE / "rules.json")


def threshold(level):
    require(type(level) is int and level >= 1, "invalid level")
    return 100 * level * (level - 1)


def growth(attributes, allocation, steps=1, overrides=()):
    """One transition, or a fixed-baseline historical preview."""
    require(len(attributes) == len(allocation) == 6 and
            all(type(x) is int and x >= 0 for x in attributes + allocation)
            and sum(allocation) == steps * 2 and steps > 0, "invalid attribute budget")
    con, intellect, wisdom = [max(0, (x - 10) // 2) for x in attributes[2:5]]
    gains = dict(hp_max=5 + con, mp_max=5 + intellect + wisdom)
    for override in overrides:
        require(override.keys() <= gains.keys() and
                all(type(x) is int and x >= 0 for x in override.values()), "invalid growth override")
        gains.update(override)
    return {k: v * steps for k, v in gains.items()}


def snapshot(sheet):
    values = {k: sheet.get(k) for k in FIELDS}
    if "skill_progress" in sheet:
        values["skill_progress"] = sheet["skill_progress"]
    return dict(values, attributes=[sheet.get(k) for k in ATTRS], xp=sheet.get("xp"))


def progression_view(root, key, *, gm=False, audit=False, recent=()):
    if gm is not True or not re.fullmatch("[a-z0-9-]+", key):
        return {}
    store = root / STORE
    if not store.is_dir():
        return {}
    row = next((r for r in read_json(store / "assessments.json") if r["character_id"] == key), None)
    changes = [r for r in recent if r["character_id"] == key and r["visibility"] == "gm"]
    result = {}
    if changes:
        result["recent"] = changes if audit else [r["receipt_id"] for r in changes[-3:]]
    if row:
        result["pending_skills_and_techniques"] = row["receipt_id"]
    path = root / "entities/characters" / (key + ".md")
    if not path.is_file():
        path = root / "entities/creatures" / (key + ".md")
    sheet = read_sheet(path)
    if sheet.get("progression_refs") and not changes:
        result["recent"] = sheet["progression_refs"][-3:]
    if audit:
        if (store / "day277-migration.json").exists():
            result["migration"] = next((r for r in read_json(store / "day277-migration.json")
                                        if r["character_id"] == key), None)
        sections = sheet.get("living_profile", {}).get("sections", {})
        abilities = sections.get("magic", {}).get("abilities", {}).get("value")
        result["ability_records"] = abilities
        result["mastery"] = sections.get("skills", {}).get("mastery", {}).get("value")
        result["current_sheet"] = snapshot(sheet)
        result["development"] = {k: sheet.get(k) for k in
                                 ("skill_progress", "learned", "certified", "training_goals")}
        if row:
            result.update(assessment=row, proposed_training=read_json(store / "session4.json"),
                          coordination=read_json(root / "state/relationships/groups/crossroads-company.json"))
    return result


def validate_progression(root):
    store = root / STORE
    rules = read_json(store / "rules.json")
    require(rules["skill_thresholds"] == [0, 50, 150, 350, 700, 1250] and
            type(rules["daily_repeats"]) is int and rules["daily_repeats"] > 0 and
            all(type(x) is int and x > 0 for field in ("base", "participation_percent", "difficulty_percent")
                for x in rules[field].values()), "invalid progression rules")
    rows = read_json(store / "assessments.json")
    schema = Draft202012Validator(read_json(store / "receipt-schema.json"))
    require(len(rows) == 8 and all(len({r[k] for r in rows}) == 8
            for k in ("character_id", "receipt_id", "event_id")), "duplicate or missing review")
    cp = read_json(root / "state/checkpoint.json")
    names = set()
    for r in rows:
        require(schema.is_valid(r), "invalid assessment receipt")
        key = r["character_id"]
        before = r["previous"]
        require(re.fullmatch("[a-z-]+", key) and r["state"] == "pending" and
                r["xp"] is r["certification"] is r["economic"] is r["inventory"] is None,
                "review cannot apply effects")
        path = root / "entities/characters" / (key + ".md")
        require(path.is_file() and r["roll_provenance"] == "unverified" and r["outcome_status"] == "provisional"
                and r["effective"]["year"] == 862 and 1 <= r["effective"]["days"][0] <= r["effective"]["days"][1] <= 241
                and all((root / ref).is_file() for ref in r["evidence"] if not ref.startswith("Session III T")),
                "missing assessment evidence")
        if cp.get("provenance", {}).get("session") == 3:
            require(before == snapshot(read_sheet(path)), "historical baseline mismatch " + key)
        steps = r["proposed"]["level"] - before["level"]
        gains = growth(before["attributes"], r["allocation"], steps)
        expected = dict(before, level=before["level"] + steps,
                        attributes=[a+b for a, b in zip(before["attributes"], r["allocation"])])
        for field, amount in gains.items():
            expected[field] += amount
        require(r["resources"] == gains and r["proposed"] == expected, "incorrect fixed preview")
        for skill, (old, new) in r["skill_targets"].items():
            require(f"{skill} {old}/5" in before["skills"] and old < new <= 5, "invalid mastery review")
        require(len(r["techniques"]) == 3, "missing technique")
        for t in r["techniques"]:
            name = t["name"].casefold()
            require(t["character_id"] == key and name not in names and t["status"] == "proposed"
                    and t["discipline"] and t["sources"] and all(t[k] is None for k in
                    "prerequisites discovery theory training demonstration cost effect range duration restrictions failure certification proficiency".split()),
                    "unverified technique")
            names.add(name)
    live = read_json(store / "session4.json")
    require(live["owner"] == "garrun-flintbeard" and live["faction"] == "crossroads-company"
            and live["contract"] == "The Ashen Mile" and len(set(live["options"])) == 9
            and live["state"] == "registered" and live["paused"] == dict(year=862, day=272, time="17:25")
            and live["start"] == dict(year=862, day=272, time="13:35")
            and not live["completed"] and live["coordination"] is None, "maintenance cannot simulate play")
    rolls = read_json(store / "roll-review.json")
    require(rolls["provenance"] == "unverified" and rolls["outcomes"] == "provisional"
            and {51541, 53035} <= set(rolls["explicit_tool_claims"]) <= set(rolls["claims"]) and 83341 in rolls["claims"], "unverified rolls")


if __name__ == "__main__":
    validate_progression(ROOT)

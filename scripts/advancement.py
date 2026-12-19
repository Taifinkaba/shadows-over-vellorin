"""Private, prospective reconciliation of independently verified VLCS contributions."""
from copy import deepcopy
from jsonschema import Draft202012Validator

from .agency import actual_span, schedule_conflicts, tick, transition
from .character_context import parse_sheet, read_sheet
from .character_progression import ROOT, STORE, RULES, growth, snapshot, threshold
from .reconcile_events import verify_batch
from .session4 import MAXIMA
from .shared_events import timestamp, validate_ledger
from .validate import read_json, require

SCHEMA = Draft202012Validator(read_json(ROOT / STORE / "receipt-schema.json"))


def develop(track, points, proof, *, scales=None, authorities=()):
    """Review one mundane skill. A successful test can unlock at most one tier."""
    result = deepcopy(track)
    tier, xp = track["mastery"], track["xp"]
    scale = track.get("scale", "standard")
    bounds = (RULES["skill_thresholds"] if scale == "standard"
              else (scales or {}).get((track["name"], scale)))
    require(bounds and bounds[0] == 0 and all(type(x) is int for x in bounds)
            and list(bounds) == sorted(set(bounds)) and type(tier) is int and 0 <= tier < len(bounds)
            and type(xp) is int and xp >= bounds[tier] and type(points) is int and points >= 0,
            "unknown scale, balance or invalid mastery")
    result["xp"] += points
    for field in ("theory", "demonstration", "learned"):
        if proof.get(field):
            result[field] = proof[field]
    if proof.get("promote") or proof.get("certification") or proof.get("specialization"):
        require(proof.get("demonstration") and proof.get("authority") in authorities and
                result.get("learned") and proof.get("passed") is True, "practical assessment required")
    if proof.get("promote"):
        require(tier + 1 < len(bounds) and result["xp"] >= bounds[tier+1], "mastery cap or deficit")
        result["mastery"] += 1
    if proof.get("specialization"):
        require(tier == len(bounds)-1, "mastery required")
        result["specialization"] = proof["specialization"]
    if proof.get("certification"):
        require(proof["certification"] in proof.get("tested_scope", []), "scope not demonstrated")
        result["certification"] = proof["certification"]
    return result


def advance(before, points, allocations, profile):
    require(profile["kind"] in ("ordinary", "unique", "creature")
            and profile["progression"] == "ordinary" and
            (profile["kind"] == "ordinary" or profile.get("compatibility_ref")),
            "compatible governing profile required")
    require(type(points) is int and points >= 0 and type(before["xp"]) is int and
            threshold(before["level"]) <= before["xp"] < threshold(before["level"]+1),
            "verified starting XP required")
    result = deepcopy(before)
    result["xp"] += points
    overrides = [profile.get(k, {}) for k in ("species_growth", "class_growth", "personal_growth")]
    for allocation in allocations:
        require(result["xp"] >= threshold(result["level"]+1), "unearned level")
        attrs = result["attributes"]
        gains = growth(attrs, allocation, overrides=overrides)
        for field, gain in gains.items():
            if result[field] is not None:
                result[field] += gain
        result["attributes"] = [a+b for a, b in zip(attrs, allocation)]
        result["level"] += 1
    require(result["xp"] < threshold(result["level"]+1), "missing independent allocation")
    return result


def reconcile_costs(event, book, inventory):
    """Match exact, previously posted VLEcS and VLILS lines without replaying them."""
    economic, stock = [], []
    end = event["activity"][1]["actual_end"]
    cutoff = (end["year"], end["day"], end["time"])
    for fee in event["tuition"]:
        ref, source, teacher, currency, amount = fee
        require(amount > 0 and ref not in economic and book and any(
            r.transaction_id == ref and r.event_id == event["event_id"] and r.timestamp <= cutoff and
            any((m.source, m.destination, m.currency, m.amount) == tuple(fee[1:]) for m in r.movements)
            for r in book.receipts), "unreconciled tuition")
        economic.append(ref)
    for ref, item, amount in event["materials"]:
        require(amount > 0 and inventory and any(
            r.inventory_id == ref and r.event_id == event["event_id"] and r.timestamp <= cutoff and
            any(c.kind in ("consume", "process-input") and c.item_id == item for c in r.changes)
            and next((i.quantity for i in r.before if i.item_id == item), 0)
            == amount + next((i.quantity for i in r.after if i.item_id == item), 0)
            for r in inventory.receipts), "unreconciled material")
        if ref not in stock:
            stock.append(ref)
    require(len({(r, i) for r, i, _ in event["materials"]}) == len(event["materials"]),
            "duplicate consumption")
    return economic, stock


def check_activity(event, actor, cutoff, duties):
    old, done = event["activity"]
    require(old["current_status"] == "active" and done["current_status"] == "completed" and actor in done["actor_ids"] and
            set(done["related_event_refs"]) - set(old["related_event_refs"]) == {event["event_id"]}
            and done["estimated_duration"] > 0, "missing personal activity")
    transition(old, done, authorized_play=True, elapsed_until=cutoff,
               worked_minutes=event["minutes"], satisfied=event["satisfied"],
               verified_events=[event["event_id"]])
    start, end = actual_span(done)
    slot = dict(done, current_status="active", actual_end=None, exclusive=True,
                estimated_duration=end-start, actor_ids=[actor])
    schedule_conflicts([*duties, slot])
    require(all(event[k] is True for k in ("willing", "fit", "rested", "available", "resources_verified"))
            and set(event["equipment"]) <= set(event["accessible"])
            and (not event.get("instructor") or event["instructor"] in done["actor_ids"]),
            "unavailable person, instructor or equipment")
    return dict(start=done["actual_start"], end=done["actual_end"])


def stage_batch(sheets, profiles, requests, *, verified, cutoff, authorized_play=False,
                history=(), duties=(), book=None, inventory=None, rules=RULES):
    """Requests choose receipt, actor, verified event and allocations. Return isolated proposals."""
    require(authorized_play is True and tick(cutoff) is not None, "maintenance or unknown clock")
    current, ledger, pending = deepcopy(sheets), list(history), []
    for request in requests:
        actor, source = request["character_id"], request["event_id"]
        profile = profiles[actor]
        require((actor, source) in verified, "unverified personal contribution")
        event = verified[actor, source]
        require(actor.split("-")[0].casefold() not in {"theron", "duskiel", "venom", "blackscale"}
                and profile["control"] == "npc" and profile["legion"] is False
                and event["legion"] is False and event["verified"] is True
                and (event["character_id"], event["event_id"]) == (actor, source)
                and event["contribution"] and event["evidence"], "separate authority or unsupported work")
        effective = check_activity(event, actor, cutoff, duties)
        migrated = any(r["character_id"] == actor and r["category"] == "administrative-migration" for r in ledger)
        require(actor not in MAXIMA or migrated, "include the approved migration in private history")
        if migrated:
            require(tick(effective["start"]) >= tick(dict(year=862, day=277, time="16:30"))
                    and event.get("absorbed_in_migration") is False, "activity overlaps migration")
        require(event.get("faction") is None or event["faction"] in profile.get("factions", ()),
                "unsupported faction activity")
        personal = [r for r in ledger if r["character_id"] == actor and "contribution" in r]
        require(all(r["receipt_id"] != request["receipt_id"] and
                    (r["character_id"], r["event_id"]) != (actor, source) for r in ledger)
                and all(r["activity_id"] != event["activity"][1]["activity_id"]
                        and r["contribution"] != event["contribution"]
                        and not set(r["evidence"]).intersection(event["evidence"]) for r in personal),
                "duplicate receipt, event or contribution")
        require(all(tick(r["effective"]["end"]) <= tick(effective["start"]) for r in personal),
                "overlapping or out-of-order work")
        day = tick(effective["end"]) // 1440
        topic = event["repeat_key"]
        require(topic and sum(r["repeat_key"] == topic and tick(r["effective"]["end"]) // 1440 == day
                              for r in personal) < rules["daily_repeats"], "repetition limit")
        category = event["category"]
        base = rules["base"].get(category)
        share = rules["participation_percent"].get(event["participation"])
        difficulty = rules["difficulty_percent"].get(event["difficulty"])
        require(all(type(v) is int and v > 0 for v in (base, share, difficulty)), "ineligible award")
        points = base * share * difficulty // 10000
        economic, stock = reconcile_costs(event, book, inventory)
        require(not any(set(economic) & set(r["economic"] or []) or set(stock) & set(r["inventory"] or [])
                        for r in ledger), "reused expense")
        before = current[actor]
        if personal:
            prior = personal[-1]["proposed"]
            require(all(prior.get(k) == before.get(k) for k in ("level", "attributes", "xp", "skill_progress")),
                    "stale progression snapshot")
        after = advance(before, points, request["allocation"], profile)
        certification = None
        if event.get("skill"):
            skill = event["skill"]
            track = before["skill_progress"][skill]
            require(track["name"] == skill and track["owner"] == "mundane"
                    and type(event["skill_xp"]) is int and 0 <= event["skill_xp"] <= points,
                    "invalid skill credit or use magic progression owner")
            after["skill_progress"][skill] = develop(
                track, event["skill_xp"], event["proof"], scales=profile.get("scales"),
                authorities=profile.get("authorities", ()))
            certification = event["proof"].get("certification")
            if "skills" in before and after["skill_progress"][skill]["mastery"] != track["mastery"]:
                maximum = 5 if track.get("scale", "standard") == "standard" else len(profile["scales"][skill, track["scale"]])-1
                old = f"{skill} {track['mastery']}/{maximum}"
                require(before["skills"].count(old) == 1, "mastery disagrees with sheet")
                after["skills"][before["skills"].index(old)] = f"{skill} {track['mastery']+1}/{maximum}"
        resources = {k: None if before[k] is None else after[k]-before[k] for k in ("hp_max", "mp_max")}
        row = dict(receipt_id=request["receipt_id"], character_id=actor, event_id=source,
                   allocation=request["allocation"], contribution=event["contribution"], repeat_key=topic,
                   effective=effective, category=category, previous=before, proposed=after, xp=points,
                   faction=event.get("faction"), activity_id=event["activity"][1]["activity_id"],
                   participation=event["participation"], difficulty=event["difficulty"],
                   skill=event.get("skill"), skill_xp=event.get("skill_xp"), proof=event.get("proof"),
                   evidence=event["evidence"], assessment=event["assessment"], certification=certification,
                   resources=resources, economic=economic, inventory=stock, state="pending", visibility="gm",
                   supersedes=None, reverses=None)
        require(SCHEMA.is_valid(row), "invalid advancement receipt")
        current[actor] = after
        pending.append(row)
        ledger.append(row)
    return deepcopy(pending)


def confirm_batch(root, pending, *, previous, ledger, old_file, history=(), allow_calendar=False):
    """Check an isolated owner commit against the private event log. No posting or clock writes."""
    validate_ledger(root, ledger, private=True)
    verify_batch(previous, ledger, old_file, lambda path: (root / path).read_bytes(),
                 allow_calendar=allow_calendar)
    events = {e["event_id"]: e for e in ledger["events"][len(previous["events"]):]}
    owners = {i["id"]: i["path"] for i in read_json(root / "index.json")["entries"]
              if i["type"] in ("characters", "creatures")}
    used = {r["receipt_id"] for r in history}
    confirmed, latest = [], {}
    for row in pending:
        ref, actor = row["receipt_id"], row["character_id"]
        require(ref not in used and SCHEMA.is_valid(row) and row["state"] == "pending"
                and "contribution" in row and row["xp"] is not None and actor in owners
                and row["proposed"]["xp"] - row["previous"]["xp"] == row["xp"]
                and (actor not in latest or latest[actor] == row["previous"]), "invalid confirmation")
        if actor not in latest:
            original = old_file(owners[actor])
            require(original and snapshot(parse_sheet(original.decode())) == row["previous"],
                    "starting sheet differs from award")
        event = events.get(row["event_id"])
        end = row["effective"]["end"]
        require(event and event["visibility"] == "gm-restricted"
                and event["reconciliation_status"] == "reconciled"
                and actor in event["affected_entity_ids"]
                and timestamp(event) == (end["year"], end["day"], end["time"])
                and (not row["faction"] or row["faction"] in event["faction_refs"])
                and set(row["evidence"]) <= set(event["source_refs"])
                and set(row["economic"]) <= {x["id"] for x in event["financial_transaction_refs"]}
                and set(row["inventory"]) <= {x["id"] for x in event["inventory_transaction_refs"]}
                and any(c["claim_id"] == ref and c["domain"] == "character"
                        and c["owner_path"] == owners[actor] for c in event["state_changes"]),
                "missing private advancement event or owner claim")
        used.add(ref)
        latest[actor] = row["proposed"]
        confirmed.append(dict(deepcopy(row), state="applied"))
    for actor, proposed in latest.items():
        require(snapshot(read_sheet(root / owners[actor])) == proposed, "sheet differs from award")
    return confirmed

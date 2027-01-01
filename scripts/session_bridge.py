"""Read-only session boundaries and all-or-nothing verification of a candidate checkout."""
from types import MappingProxyType
import re

if __package__:
    from .agency import INTENSITY
    from .campaign_calendar import checkpoint_view
    from .inventory_context import build_inventory_context
    from .relationship_context import build_relationship_context
    from .shared_events import CHANGE_FIELDS, LIVE, validate_ledger
    from .reconcile_events import verify_batch
    from .character_progression import progression_view
    from .validate import read_json, require
else:
    from agency import INTENSITY
    from campaign_calendar import checkpoint_view
    from inventory_context import build_inventory_context
    from relationship_context import build_relationship_context
    from shared_events import CHANGE_FIELDS, LIVE, validate_ledger
    from reconcile_events import verify_batch
    from character_progression import progression_view
    from validate import read_json, require

URL = "https://github.com/Taifinkaba/shadows-over-vellorin"
START = ["AGENTS.md", "governance/precedence.md", "state/checkpoint.json", "state/next-chat-handoff.md",
         "docs/living-world-sessions.md", "state/open-verifications.md"]
END = ["chronology", "checkpoint", "events", "resources", "progression", "inventory", "finances",
       "relationships", "creatures", "quests", "operations", "research", "travel", "new_entities",
       "indexes", "private_review", "uncertainties", "implementation_handoff", "next_session_handoff"]


def startup(root, *, scene=False, participants=(),
            weather_path=None, weather_region=None,
            seasonal_location=None, seasonal_scope=None,
            personal_appointments=(), clothing_path=None, accepted_revision=None, culinary_query=None):
    if accepted_revision is not None:
        if __package__:
            from .living_world_context import verify_accepted_revision
        else:
            from living_world_context import verify_accepted_revision
        verify_accepted_revision(root, accepted_revision)
    cp = read_json(root/START[2])
    bard, ctx = cp["provenance"]["wandering_bard"], cp["context"]
    actor = bard["active_persona"].casefold()
    require(cp["status"] == "ENDED" and all((root/path).is_file() for path in START), "review startup state")
    policy = read_json(root/"state/theron-capabilities.json")
    equipment = build_inventory_context(root, actor, observer="gm", panels=("equipped-gear",),
                                        equipment_view="expanded" if scene else "compact", checkpoint=cp)
    info = dict(scope="GM only", branch="main", repository=URL,
                checkpoint={k: cp[k] for k in ("date", "time", "location", "status")},
                calendar=checkpoint_view(cp), persona=bard["active_persona"], next_scene=ctx["projects"]["next_playable"],
                situation=ctx["safety"], companions=ctx["companions_present"], stats=cp["theron"],
                equipped_defense=cp["resources"]["equipped_defense"], objectives=ctx["outstanding_clues"],
                verification=ctx["projects"]["advancement"], sources=START + [cp["source"], "state/theron-capabilities.json",
                "entities/mechanics/shadow-legion.md", "state/finance-ledger.json", "state/inventory/references.json"],
                settings=INTENSITY, party=ctx["party_roles"], wandering=bard,
                permissions=policy.get(actor+"_policy"), equipment=equipment["inventory"],
                equipment_context=equipment["equipment"])
    if info["equipment_context"]:
        info["sources"].append("state/inventory/equipment.json")
    if culinary_query is not None:
        if __package__:
            from .culinary_system import culinary_context
        else:
            from culinary_system import culinary_context
        info["culinary"] = culinary_context(root, actor, gm=True, **culinary_query)
    if __package__:
        from .weather import startup_weather
    else:
        from weather import startup_weather
    info["weather"] = startup_weather(root, cp, info["calendar"], path=weather_path, region=weather_region)
    if __package__:
        from .seasonal_life import startup_seasonal
    else:
        from seasonal_life import startup_seasonal
    seasonal = startup_seasonal(
        root, cp, info["calendar"], info["weather"]["current"], persona=actor,
        region=weather_region, location=seasonal_location, scope=seasonal_scope,
        appointments=personal_appointments,
    )
    if seasonal is not None:
        info["seasonal_life"] = seasonal
    if __package__:
        from .environmental_exposure import startup_clothing
    else:
        from environmental_exposure import startup_clothing
    info["clothing"] = startup_clothing(root, info["calendar"], cp["time"], path=clothing_path)
    if __package__:
        from .living_world_context import environmental_context
    else:
        from living_world_context import environmental_context
    calendar = info["calendar"]
    if calendar is not None:
        if __package__:
            from .campaign_calendar import CampaignMoment
        else:
            from campaign_calendar import CampaignMoment
        moment = CampaignMoment.from_stamp(dict(year=calendar["year"], day=calendar["annual_day"], time=cp["time"]))
        info["environment"] = environmental_context(root, moment, region=weather_region,
                                                    location=cp["location"], current=info["weather"]["current"],
                                                    gm=True)

    if cp["provenance"].get("session") == 8:
        info["settlement"] = "Restore the private Session VIII closing accounts."
    elif cp["provenance"].get("session") == 7:
        info["settlement"] = cp["provenance"]["session7"]["festival_accounts"]
    if cp["provenance"].get("session") == 3:
        info["session3"] = read_json(root / "state/session3.json")
        info["sources"].append("state/session3.json")
    if cp["provenance"].get("session") == 4:
        register = read_json(root / "state/session4.json")
        info["session4"] = {k: register[k] for k in ("contract", "horses", "vehicles", "verification")}
        info["session4"]["close"] = cp["provenance"]["session4"]
        info["sources"].extend(["state/session4.json", "state/progression/day277-migration.json"])
    if scene:
        if participants:
            info["progression"] = {key: change for key in participants
                                   if (change := progression_view(root, key, gm=True))}
        date = re.fullmatch(r"Year (\d+) Day (\d+)", cp["date"])
        stamp = dict(year=int(date[1]), day=int(date[2]), time=cp["time"])
        info.update(resources=cp["resources"], capability_routes=policy["entries"],
                    relationships=build_relationship_context(root, actor, participants, "player", stamp)
                    if participants else None, local_conditions=None)
    return info


def handoff(root, *, scene=False, participants=(), weather_path=None, weather_region=None,
            seasonal_location=None, seasonal_scope=None, personal_appointments=(), clothing_path=None, accepted_revision=None, culinary_query=None):
    s = startup(root, scene=scene, participants=participants, weather_path=weather_path,
                weather_region=weather_region, seasonal_location=seasonal_location,
                seasonal_scope=seasonal_scope, personal_appointments=personal_appointments,
                clothing_path=clothing_path, accepted_revision=accepted_revision)
    weather = s["weather"]
    current = weather["current"]
    weather_status = (current.get("pattern") or current["status"]) if current else weather["status"]
    seasonal = s.get("seasonal_life")
    seasonal_line = []
    if seasonal is not None:
        season = seasonal["season"] or "unresolved season"
        local = seasonal["local_records_status"]
        commitments = len(seasonal["personal_commitments"])
        seasonal_line.append(f"Seasonal life · {season} · {local} · personal commitments {commitments}")
    b, p, c = s["wandering"], s["stats"], s["checkpoint"]
    policy = s["permissions"] or {}
    purse, reserve = b["earned_purse_cp"], b["emergency_reserve_cp"]
    purse_line = (f"Earned {purse:,} CP · reserve {reserve:,} CP · keep estate funds separate."
                  if purse is not None and reserve is not None else
                  "Closing purse and reserve unverified. Retrieve the dated finance ledger separately.")
    if s.get("settlement"):
        purse_line = s["settlement"]
    return "\n".join([
        f'GM only · {s["repository"]} · {s["branch"]}',
        f'{c["date"]} {c["time"]} · {c["location"]} · {c["status"]} · {s["persona"]}',
        s["situation"], s["next_scene"],
        *seasonal_line,
        f"Weather · {weather_status} · clothing and exposure · {s['clothing']['status']}",
        f"Level {p['level']} · HP {p['hp']}/{p['hp_max']} · personal MP "
        f"{p['mp'] if p['mp'] is not None else 'unknown'}/{p['mp_max']} · "
        f'DEF {p["defense"]} / {s["equipped_defense"]} equipped · public rank {b["public_rank"] if s["persona"] == "Duskiel" else b.get("venom_public_rank") or "unverified"}',
        "Companions recorded here — " + (", ".join(s["companions"]) or "none listed"),
        f'Company {b["party_id"]} · captain {b["captain_id"]} · contract {b["active_contract"] or "none recorded"}',
        purse_line,
        "Equipment and permitted effects — " + ", ".join(policy.get("approved", [])),
        "Restricted — " + ", ".join(policy.get("restricted", [])),
        "Objectives — " + " / ".join(s["objectives"]), s["verification"],
        f'Legion {b["legion_total"] if b["legion_total"] is not None else "see private record"} · verify individual orders and resources. No automatic progress.',
        "Settings out of five — " + ", ".join(f"{k} {v}" for k, v in s["settings"].items()),
        "START SESSION — verify main and these owners, then resume here on player instruction. No replay or time skip.",
        "END SESSION — stop at the last played instant. Reconcile evidence once and produce both handoffs.",
        "Read — " + ", ".join(s["sources"])])


def close_review(report, last_played, *, stopped=False):
    """Check completeness of a private close packet. Explicit unchanged findings are valid."""
    require(stopped is True and report.get("checkpoint") == last_played and last_played
            and all(report.get(key) for key in END), "incomplete or advanced session close")
    return tuple(report[key] for key in ("implementation_handoff", "next_session_handoff"))


def reviewed_batch(root, previous, current, original, expected, *, allow_calendar=False):
    """Verify an isolated candidate checkout before publication. Never write into the source checkout."""
    validate_ledger(root, current, private=True, committed=True)
    fresh = current["events"][len(previous["events"]):]
    effects = {(e["event_id"], c["domain"], c["claim_id"], c["owner_path"])
               for e in fresh if e["reconciliation_status"] in LIVE for field in CHANGE_FIELDS for c in e[field]}
    require(effects and effects == set(expected) and len(expected) == len(effects), "incomplete effect set")
    paths = {key[-1] for key in effects}
    require(set(original) == paths | {"state/checkpoint.json"}, "missing or unrelated snapshot")
    proposed = {path: (root/path).read_bytes() for path in original}
    verify_batch(previous, current, original.__getitem__, proposed.__getitem__, allow_calendar=allow_calendar)
    return MappingProxyType({path: proposed[path] for path in paths})


def personas(root):
    """Private crosswalk. A capability reference is neither a grant nor a casting."""
    cp = read_json(root/START[2])
    bard = cp["provenance"]["wandering_bard"]
    registry = read_json(root/"state/theron-capabilities.json")
    current = bard["active_persona"].casefold()
    views = {
        "theron": dict(rank=cp["theron"]["rank"], learned_routes=registry["entries"],
                       owner="entities/characters/theron-ashvale.md", pools=cp["resources"]),
        "blackscale": dict(rank=cp["theron"]["rank"], owner="entities/characters/theron-ashvale.md",
                           recognition="Historical recognition only where witnessed"),
        "duskiel": dict(rank=bard["public_rank"], owner="entities/factions/crossroads-company.md",
                        travel="entities/rules/travel-procedure.md", captain=bard["captain_id"]),
        "venom": dict(rank=bard["venom_public_rank"], owner="entities/mechanics/venom-persona.md",
                      **registry["venom_policy"]),
    }
    for persona, row in views.items():
        equipment = build_inventory_context(root, persona, observer="gm", panels=("equipped-gear",),
                                            equipment_view="expanded", checkpoint=cp)
        row.update(active=persona == current, demonstrated_to_observer=None, verified_exceptions=None,
                   scene_access=None, conditions="Check actual equipment, resource pool, permission and observer evidence",
                   inventory=build_inventory_context(root, persona, observer="player", panels=["equipped-gear"]),
                   equipment_source="state/inventory/references.json", credential_source="entities/factions/wayfarers-guild.md")
    return views


def finance_checkpoint(root, checkpoint):
    """Return the checkpoint reconciled by the dated finance ledger."""
    provenance = checkpoint.get("provenance", {})
    session_close = provenance.get(f"session{provenance.get('session')}", {})
    path = session_close.get("finance_as_of_checkpoint")
    return read_json(root / path) if path else checkpoint


def release_check(root):
    """Cheap joins for every full validation. Deep catalog checks run in release tests."""
    cp = read_json(root/START[2])
    # Historical checkpoints can share a checkout with a newer ledger.
    # Only schema 6 onward carries the persona provenance used here.
    if cp["schema_version"] < 6:
        return
    ledger = read_json(root/"state/finance-ledger.json")
    # The combined Day 117 persona and account projection starts at ledger v17.
    if ledger["schema_version"] < 17:
        return
    ledger_checkpoint = finance_checkpoint(root, cp)
    finance = ledger["as_of"]
    require(all(finance[k] == ledger_checkpoint[k] for k in ("date", "time", "location"))
            and finance["session_status"] == ledger_checkpoint["status"], "checkpoint and ledger need reconciliation")
    bard = ledger_checkpoint["provenance"]["wandering_bard"]
    accounts = ledger["wandering_accounts"]
    require(accounts["earned-personal-purse"]["balance_cp"] == bard["earned_purse_cp"]
            and accounts["original-emergency-reserve"]["balance_cp"] == bard["emergency_reserve_cp"],
            "review wandering balances against their ledger")
    bard = cp["provenance"]["wandering_bard"]
    refs = read_json(root/"state/relationships/registry.json")["public_identity_refs"]
    require(refs.get(bard["active_persona"].casefold()) == bard["active_persona"]
            and (bard["active_persona"] != "Duskiel" or bard["captain_id"] in cp["context"]["party_roles"]), "review active persona and captain")

"""Scope-aware scene and dashboard projections over the existing campaign owners."""
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import json

if __package__:
    from .campaign_calendar import CampaignMoment, checkpoint_view
    from .celestial_cycles import Geography, lunar_phase, solar_conditions
    from .regional_climate import ClimateRegistry, reference_season
    from .validate import read_json
else:
    from campaign_calendar import CampaignMoment, checkpoint_view
    from celestial_cycles import Geography, lunar_phase, solar_conditions
    from regional_climate import ClimateRegistry, reference_season
    from validate import read_json

CHECKPOINT = "state/checkpoint.json"
CONTEXT_GUIDE = "docs/living-world-integration.md"
SECTIONS = {
    "character": "Character", "environment": "Environment", "clothing": "Clothing and exposure",
    "quests": "Active quests", "company": "Crossroads Company", "finances": "Finances",
    "inventory": "Inventory and equipment", "animals": "Animals", "vehicles": "Vehicles and inventions",
    "properties": "Properties and storage", "businesses": "Businesses", "relationships": "Relationships",
    "calendar": "Calendar and upcoming events", "everyday": "Everyday life", "research": "Hidden Ascension",
    "legion": "Shadow Legion", "black-company": "Black Company", "festival": "Grand Festival Enterprise",
}
GM_ONLY = {"research", "legion", "black-company"}
CHOICE_LABELS = {
    "travel": "Continue with the company under Garrun’s direction",
    "project": "Work on a personal project if travel permits",
    "companion": "Speak with a companion",
    "care": "Check the animals or equipment",
    "combine": "Propose compatible activities on the same clock",
    "local": "Ask about a local opportunity",
    "custom": "Enter a custom action",
}


def _moment(checkpoint, calendar):
    if calendar is None:
        return None
    return CampaignMoment.from_stamp({"year": calendar["year"], "day": calendar["annual_day"],
                                      "time": checkpoint["time"]})


def _stamp(value):
    return value.stamp() if value is not None else None


def _scope(checkpoint, *, scope, persona):
    if scope not in {"public", "player", "gm"}:
        raise ValueError("unknown campaign context scope")
    if scope == "public":
        return
    current = checkpoint["provenance"]["wandering_bard"]["active_persona"].casefold()
    if persona is not None and persona != current:
        raise ValueError("the scene projection is limited to the active persona")
    return current


def environmental_context(root, moment, *, region=None, location=None, geography=None,
                          current=None, observation=None, forecast=None, gm=False):
    """Compose observations or a trusted GM simulation with separately labeled projections."""
    if moment is None:
        return {"location": location, "region": region, "weather_status": "unestablished",
                "temperature_c": None, "uncertainty": ("campaign timestamp unavailable",)}
    reference = reference_season(moment)
    climate = ClimateRegistry.load(root).query(region, moment) if region is not None else None
    profile = climate["profile"] if climate else None
    latitude = profile["geography"]["latitude_degrees"] if profile is not None else None
    geography = geography or Geography(latitude=latitude)
    solar = solar_conditions(moment, geography)
    moon = lunar_phase(moment)
    sunset = solar.daily.sunset
    weather = {}
    basis = "unestablished"
    ground, warnings, apparent, transition = None, (), None, None
    if gm and current is not None:
        if current["time"] != moment.stamp() or current["region_id"] != region:
            raise ValueError("environmental snapshot must match the campaign instant and region")
        if current["status"] == "modeled":
            basis = "authorized-simulation"
            weather = current
            apparent, ground = current["apparent_temperature_c"], current["ground_conditions"]
            warnings = current["warnings"]
            transition = current.get("expected_end_time")
    if observation is not None:
        if (observation["region_id"] != region
                or not observation["at"] <= moment.absolute_minute <= observation["valid_until"]):
            raise ValueError("weather observation must match the scene and its validity window")
        basis, weather = "recorded-observation", observation
        apparent, ground, transition = None, None, None
        if not gm or current is None:
            warnings = ()
    air = weather.get("air", {})
    return {
        "location": location, "region": region, "as_of": moment.stamp(),
        "reference_season": f"{reference.stage} {reference.name}".title(),
        "regional_climate": profile["classification"] if profile else None,
        "climate_normals": None if not climate or not (climate["temperature_c"] or climate["precipitation_mm_per_day"])
            else {"basis": "climate-normals", "temperature_c": climate["temperature_c"],
                  "precipitation_mm_per_day": climate["precipitation_mm_per_day"]},
        "meteorological_season": asdict(climate["season"]) if climate and climate["season"] else None,
        "astronomical_season": solar.astronomical_season,
        "weather_status": basis, "current_conditions": weather.get("pattern"),
        "temperature_c": weather.get("temperature_c"), "apparent_temperature_c": apparent,
        "wind_m_s": air.get("wind_m_s"), "wind_direction_degrees": air.get("wind_direction_degrees"),
        "precipitation_type": air.get("precipitation_type"), "precipitation_mm_h": air.get("precipitation_mm_h"),
        "visibility_km": air.get("visibility_km"), "ground_conditions": ground,
        "sunrise": _stamp(solar.daily.sunrise), "sunset": _stamp(sunset),
        "remaining_daylight_minutes": (max(0, moment.minutes_until(sunset)) if solar.light == "daylight" and sunset
                                       else 0 if solar.light not in (None, "daylight") else None),
        "daylight_status": solar.daily.daylight.status if solar.daily.daylight else None,
        "lunar_phase": moon.phase, "lunar_illumination_percent": moon.illumination_percent,
        "environmental_warnings": warnings,
        "forecast": forecast,
        "upcoming_weather_transition": {"basis": "modeled-estimate", "expected": transition} if transition else None,
        "uncertainty": tuple(dict.fromkeys(
            (*(("regional geography unestablished",) if not region else ()),
             *(climate["geographical_uncertainty"] if climate else ()), *solar.uncertainty,
             *(current.get("uncertainty", ()) if gm and current else ()))
        )),
    }


def trusted_environment(root, *, weather_path=None, weather_region=None, forecast=False):
    """Read a local GM save at the checkpoint. No network caller supplies the path."""
    if __package__:
        from .weather import WeatherModel, startup_weather
    else:
        from weather import WeatherModel, startup_weather
    cp = read_json(root / CHECKPOINT)
    cal = checkpoint_view(cp)
    at = _moment(cp, cal)
    saved = startup_weather(root, cp, cal, path=weather_path, region=weather_region)
    prediction = None
    if forecast and saved["status"] == "restored" and weather_path is not None and weather_region is not None:
        model = WeatherModel.load(root)
        state = model.restore(Path(weather_path))
        prediction = model.forecast(state, weather_region, at)
    projection = environmental_context(root, at, region=weather_region, location=cp["location"],
                                       current=saved["current"], forecast=prediction, gm=True)
    return dict(projection, private_weather_save=saved["status"])


def scene_choices(*, underway=False, companions=False, assets=False, local_scope=False):
    """Scene-specific prompts. Selection is a proposal to the player or GM."""
    candidates = []
    if underway:
        candidates.extend(("travel", "project"))
    if companions:
        candidates.append("companion")
    if assets:
        candidates.append("care")
    if len(candidates) > 1:
        candidates.append("combine")
    if local_scope:
        candidates.append("local")
    candidates.append("custom")
    return [{"letter": chr(65 + index), "id": key, "label": CHOICE_LABELS[key]}
            for index, key in enumerate(candidates)]


def verify_accepted_revision(root, revision):
    """Check the selected checkout against the caller-verified accepted main revision."""
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("provide the full accepted main commit")
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=Path(root), text=True,
                            capture_output=True, check=False)
    if result.returncode or result.stdout.strip() != revision:
        raise ValueError("checkout does not match the accepted main revision")
    return revision


def _identifier(value):
    return sha256(json.dumps(value, sort_keys=True, default=str, ensure_ascii=False).encode()).hexdigest()


def essential_context(root, *, scope="public", persona=None, environment=None, reviewed_scene=None):
    """Tier 1. Public viewers see the journal scope without private scene information."""
    if scope == "public":
        return {"scope": "public"}
    checkpoint = read_json(root / CHECKPOINT)
    cp = checkpoint if reviewed_scene is None else reviewed_scene
    actor = _scope(cp, scope=scope, persona=persona)
    bard, ctx = cp["provenance"]["wandering_bard"], cp["context"]
    calendar = checkpoint_view(cp)
    at = _moment(cp, calendar)
    if reviewed_scene is not None:
        original = _moment(checkpoint, checkpoint_view(checkpoint))
        if at is None or original is None or at < original:
            raise ValueError("reviewed scene precedes the authoritative checkpoint")
    if environment is not None and (at is None or environment.get("as_of") != at.stamp()):
        raise ValueError("stale campaign environment")
    if scope != "gm" and environment is not None and environment.get("weather_status") == "authorized-simulation":
        raise ValueError("player context requires a scoped weather observation")
    env = environment or environmental_context(root, at, location=cp["location"])
    p = cp["theron"]
    rank = {"duskiel": bard.get("public_rank"), "venom": bard.get("venom_public_rank")}.get(actor)
    hero = {key: p[key] for key in ("hp", "hp_max", "mp", "mp_max", "level")}
    hero.update(public_rank=rank, equipped_defense=cp["resources"]["equipped_defense"])
    equipment = {"inventory": {}}
    if (root / "state/inventory/references.json").is_file():
        if __package__:
            from .inventory_context import build_inventory_context
        else:
            from inventory_context import build_inventory_context
        equipment = build_inventory_context(root, actor, observer=scope, panels=("equipped-gear",),
                                            equipment_view="compact", checkpoint=cp)
    data = dict(scope=scope, persona=bard["active_persona"], calendar=calendar, character=hero,
                scene={"date": cp["date"], "time": cp["time"], "location": cp["location"], "status": cp["status"],
                       "situation": ctx["safety"], "next_scene": ctx["projects"]["next_playable"]},
                companions=ctx["companions_present"], objectives=ctx["outstanding_clues"][:4],
                equipment=equipment["inventory"].get("equipped-gear", [])[:3],
                equipment_context=equipment.get("equipment", {}),
                environment={key: env.get(key) for key in ("reference_season", "meteorological_season",
                    "weather_status", "current_conditions", "temperature_c", "environmental_warnings")},
                choices=scene_choices(underway=bool(bard.get("active_contract") and "road" in cp["location"].lower()),
                                      companions=bool(ctx["companions_present"]), assets=bool(bard.get("active_contract")),
                                      local_scope=env.get("region") is not None) if cp["status"] != "ENDED" else [],
                sections={key: label for key, label in SECTIONS.items() if scope == "gm" or key not in GM_ONLY},
                source_refs=[CHECKPOINT, cp["source"], CONTEXT_GUIDE])
    data["checkpoint_id"] = _identifier(checkpoint)
    data["projection_id"] = _identifier(data)
    return data


def context_changes(previous, current, *, verified_predecessor=None):
    """Compare an earlier same-scope projection without repeating unchanged sections."""
    if (not previous or previous.get("scope") != current.get("scope")
            or previous.get("persona") != current.get("persona")
            or not previous.get("projection_id") or not current.get("projection_id")):
        return {"status": "refresh", "context": current}
    if (previous.get("checkpoint_id") != current.get("checkpoint_id")
            and verified_predecessor != previous.get("checkpoint_id")):
        return {"status": "checkpoint-changed", "context": current}
    excluded = {"checkpoint_id", "projection_id"}
    return {"status": "delta", "from": previous["projection_id"], "to": current["projection_id"],
            "changed": {key: value for key, value in current.items()
                        if key not in excluded and previous.get(key) != value}}


def domain_context(root, section, *, scope="player", persona=None, checkpoint_id=None,
                   startup_options=None, authorized_weather_state=None):
    """Tier 2. Load one bounded section; protected local scope is chosen by the caller."""
    if scope == "public" or section not in SECTIONS or (section in GM_ONLY and scope != "gm"):
        raise ValueError("campaign section unavailable in this scope")
    cp = read_json(root / CHECKPOINT)
    actor = _scope(cp, scope=scope, persona=persona)
    if checkpoint_id is not None and checkpoint_id != _identifier(cp):
        raise ValueError("checkpoint changed; refresh the scene")
    bard, ctx = cp["provenance"]["wandering_bard"], cp["context"]
    calendar = checkpoint_view(cp)
    at = _moment(cp, calendar)
    section_sources = [CHECKPOINT]
    startup_options = startup_options or {}
    value = None

    if section == "character":
        stats = cp["theron"]
        value = {k: stats[k] for k in ("hp", "hp_max", "mp", "mp_max", "level", "str", "dex",
                                     "con", "int", "wis", "cha", "unspent_attributes", "defense")}
        value["equipped_defense"] = cp["resources"]["equipped_defense"]
        if scope == "gm":
            if __package__:
                from .character_progression import progression_view
            else:
                from character_progression import progression_view
            value["true_rank"] = stats["rank"]
            value["progression"] = progression_view(root, "theron-ashvale", gm=True)
    elif section in {"environment", "clothing", "calendar", "everyday", "businesses", "festival"}:
        if __package__:
            from .session_bridge import startup
            from .weather import startup_weather
        else:
            from session_bridge import startup
            from weather import startup_weather
        region = startup_options.get("weather_region")
        if section == "environment":
            gm_environment = trusted_environment(
                root, weather_path=startup_options.get("weather_path"), weather_region=region, forecast=True,
            ) if scope == "gm" else None
            if __package__:
                from .weather import checkpoint_weather
            else:
                from weather import checkpoint_weather
            disclosed = checkpoint_weather(root, cp, calendar, actor, region=region,
                                           state=authorized_weather_state)
            value = gm_environment
            if scope == "player":
                value = environmental_context(root, at, location=cp["location"], region=region,
                                              observation=disclosed["observation"], forecast=disclosed["forecast"])
                if disclosed["observation"] is not None:
                    value["environmental_warnings"] = disclosed["warnings"]
            section_sources += ["docs/regional-climate.md", "docs/persistent-weather.md", "docs/celestial-cycles.md"]
        elif section == "clothing" and scope != "gm":
            if __package__:
                from .clothing import wardrobe_context
            else:
                from clothing import wardrobe_context
            value = wardrobe_context(root, actor)
        else:
            # Only trusted local callers may supply private save paths or appointments.
            loaded = startup(root, **startup_options) if scope == "gm" else startup(root)
            seasonal = loaded.get("seasonal_life", {})
            if section == "clothing":
                value = loaded["clothing"]
            elif section == "calendar":
                keys = ("upcoming_events", "personal_commitments", "recorded_commitments")
                value = {"date": calendar, **{key: seasonal.get(key, ()) for key in keys}}
            elif section == "everyday":
                keys = ("scope", "local_records_status", "local_ecology_records", "recorded_commitments")
                value = {key: seasonal.get(key) for key in keys}
                location = startup_options.get("seasonal_location") if scope == "gm" else None
                if (at is not None and location and region and
                        (root / "state/seasonal-life/catalog.json").is_file()):
                    if __package__:
                        from .seasonal_ecology import local_season
                        from .seasonal_life import seasonal_projection
                    else:
                        from seasonal_ecology import local_season
                        from seasonal_life import seasonal_projection
                    local = local_season(at, location_id=location, region_id=region,
                                         climate=ClimateRegistry.load(root), weather=loaded["weather"]["current"])
                    value["opportunities"] = seasonal_projection(
                        root, local, persona=actor, scope=startup_options.get("seasonal_scope"))
            elif section == "businesses":
                value = seasonal.get("business_commitments")
            else:
                value = seasonal.get("festival_plan")
            section_sources.append("docs/clothing-and-exposure.md" if section == "clothing" else "docs/seasonal-life.md")
    elif section == "quests":
        value = {"objectives": ctx["outstanding_clues"], "company_contract": bard.get("active_contract")}
        if actor == "venom" and (close := cp["provenance"].get("session6")):
            value.update(active_quest=close["active_quest_id"], pending_operation=close["pending_operation"])
    elif section == "company":
        value = {"captain": bard.get("captain_id"), "companions": ctx["companions_present"],
                 "assignments": ctx["party_roles"], "contract": bard.get("active_contract")}
        if actor == "venom" and cp["provenance"].get("session6"):
            value.update(captain=None, contract=cp["provenance"]["session6"]["active_quest_id"])
    elif section == "finances":
        if actor == "duskiel":
            value = {"earned_purse_cp": bard["earned_purse_cp"],
                     "emergency_reserve_cp": bard["emergency_reserve_cp"]}
            if cp["provenance"].get("session") == 8:
                value["settlement"] = "Restore the private Session VIII closing accounts."
            elif cp["provenance"].get("session") == 7:
                value["settlement"] = cp["provenance"]["session7"]["festival_accounts"]
        elif actor == "venom" and cp["provenance"].get("session6"):
            ledger = read_json(root / "state/finance-ledger.json")
            finance = ledger["session6_venom"]
            value = {key: finance[key] for key in (
                "opening_cp", "closing_cp", "provisional_net_cp",
                "provisional_net_excluding_advance_cp", "conditional_advance_cp",
                "itemized_expenses_cp", "itemized_net_cp",
                "intact_delivery_receivable_cp",
            )}
        if scope == "gm":
            if __package__:
                from .economy_context import build_economy_context
            else:
                from economy_context import build_economy_context
            refs = root / "state/economy/references.json"
            if refs.is_file():
                ids = tuple(row["account_id"] for row in read_json(refs)["accounts"]
                            if actor in row["access_permissions"])
                view = build_economy_context(root, actor, observer="player", account_ids=ids)
                ledger_date = read_json(root / "state/finance-ledger.json")["as_of"]["date"]
                value = dict(value or {}, scoped_accounts=view["accounts"], accounts_as_of=ledger_date)
                section_sources.append("state/economy/references.json")
        section_sources.append("state/finance-ledger.json")
    elif section in {"inventory", "animals", "vehicles", "properties"}:
        if __package__:
            from .inventory_context import build_inventory_context
        else:
            from inventory_context import build_inventory_context
        panels = {"inventory": ("equipped-gear", "personal-inventory", "consumables"),
                  "animals": ("mount-equipment",), "vehicles": ("wagon-cargo", "mount-equipment"),
                  "properties": ("property-storage",)}[section]
        inventory = build_inventory_context(root, actor, observer=scope, panels=panels, checkpoint=cp,
                                            equipment_view="expanded" if section == "inventory" else None)
        value = inventory["inventory"]
        if section == "inventory" and inventory.get("equipment"):
            value["equipment-context"] = inventory["equipment"]
            section_sources.append("state/inventory/equipment.json")
        if actor == "duskiel" and section in {"animals", "vehicles"} and cp["provenance"].get("session") == 4:
            register = read_json(root / "state/session4.json")
            value["returning_caravan"] = register["horses" if section == "animals" else "vehicles"]
            if scope == "gm" and section == "animals":
                from_ids = {"luna", "ragnar", "adult-stoneback-drake"}
                value["known_references"] = tuple(
                    {"id": row["id"], "name": row["name"], "current_presence": None}
                    for row in register["register"] if row["id"] in from_ids
                )
            section_sources.append("state/session4.json")
        section_sources.append("state/inventory/references.json")
    elif section == "relationships":
        if __package__:
            from .relationship_context import build_relationship_context
        else:
            from relationship_context import build_relationship_context
        ids = tuple(key for key in ctx["party_roles"] if key != actor)
        value = build_relationship_context(root, actor, ids, "player", at.stamp() if at else None)
        section_sources.append("state/relationships/registry.json")
    elif section in GM_ONLY:
        # Stable owner references keep private catalogs out of the first scene turn.
        owners = {"research": "entities/mechanics/theron-abilities.md",
                  "legion": "entities/mechanics/shadow-legion.md",
                  "black-company": "entities/factions/black-company.md"}
        path = owners[section]
        value = {"owner": path if (root / path).is_file() else None,
                 "authorization": "Review the existing operation and its authority before any action."}
        if value["owner"]:
            section_sources.append(path)

    return {"section": section, "label": SECTIONS[section], "scope": scope, "as_of": cp["date"],
            "source_refs": section_sources, "value": value}


def continuation_sheet(root):
    """Compact local copy for a private player or GM. Reading it does not start a session."""
    view = essential_context(root, scope="player")
    c, cal, p, env = view["scene"], view["calendar"], view["character"], view["environment"]
    date = f'{cal["date_label"]} · annual Day {cal["annual_day"]} · {cal["weekday"]}' if cal else c["date"]
    time = cal["time_label"] if cal else c["time"]
    temperature = env.get("temperature_c")
    weather = env.get("current_conditions") or env["weather_status"]
    provenance = read_json(root / CHECKPOINT)["provenance"]
    session = provenance.get("session")
    number = ("II", "III", "IV", "V", "VI", "VII", "VIII", "IX")[session - 1] if type(session) is int and 1 <= session <= 8 else (
        str(session + 1) if type(session) is int else "next")
    close = provenance.get("session4", {}) if session == 4 else {}
    progression = ()
    if close.get("migration_xp") is not None and close.get("next_level_xp") is not None:
        progression = (f'XP at the recorded migration · {close["migration_xp"]:,}/{close["next_level_xp"]:,}',)
    mana = f'{p["mp"]:,}' if p["mp"] is not None else "unknown"
    return "\n".join((
        f"Shadows Over Vellorin · Session {number} continuation",
        "Private campaign context · github.com/Taifinkaba/shadows-over-vellorin · main",
        f'{date} · {time} · {c["location"]} · {c["status"]}',
        f'{view["persona"]} · Level {p["level"]} · Public Rank {p["public_rank"] or "unverified"}',
        f'HP {p["hp"]:,}/{p["hp_max"]:,} · MP {mana}/{p["mp_max"]:,} · DEF {p["equipped_defense"]}',
        *progression,
        c["situation"], c["next_scene"],
        "Present · " + (", ".join(view["companions"]) or "unestablished"),
        "Objectives · " + (" / ".join(view["objectives"]) or "review the current checkpoint"),
        f'Reference season · {env.get("reference_season") or "unknown"} · Weather · {weather} · '
        f'Temperature · {str(temperature) + " °C" if temperature is not None else "unknown"}',
        "Pending commitments · retrieve the scoped calendar, quest, and festival owners when relevant.",
        "Garrun directs Crossroads operations. Require explicit authorization for new Shadow Legion involvement.",
        "START SESSION · Verify accepted main, restore matching private state, and resume only on player instruction.",
        "END SESSION · Stop at the final played instant, review owner receipts and produce two handoffs.",
        "Retrieve only needed owners via index.json. Sources · " + " · ".join(view["source_refs"]),
    ))

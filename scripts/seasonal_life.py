"""Validated seasonal reference catalog and compact, read-only session projection."""
from dataclasses import asdict
from pathlib import Path

from jsonschema import Draft202012Validator

if __package__:
    from .campaign_calendar import CampaignMoment
    from .cultural_calendar import event_occurrences
    from .everyday_life import CATEGORIES, activity_opportunities, npc_availability
    from .regional_climate import ClimateRegistry
    from .seasonal_commerce import (business_schedule, communities, current_business_commitments,
                                     festival_plan, market_outlook)
    from .seasonal_ecology import botanical_availability, crop_suitability, local_season, wildlife_activity
    from .validate import read_json, repository_file, require
else:
    from campaign_calendar import CampaignMoment
    from cultural_calendar import event_occurrences
    from everyday_life import CATEGORIES, activity_opportunities, npc_availability
    from regional_climate import ClimateRegistry
    from seasonal_commerce import (business_schedule, communities, current_business_commitments,
                                     festival_plan, market_outlook)
    from seasonal_ecology import botanical_availability, crop_suitability, local_season, wildlife_activity
    from validate import read_json, repository_file, require


DIRECTORY = Path("state/seasonal-life")
CATALOG = DIRECTORY / "catalog.json"
SCHEMA = DIRECTORY / "catalog.schema.json"


def load_catalog(root=None):
    root = Path(__file__).resolve().parents[1] if root is None else root
    schema = read_json(root / SCHEMA)
    Draft202012Validator.check_schema(schema)
    data = read_json(root / CATALOG)
    error = next(Draft202012Validator(schema).iter_errors(data), None)
    require(error is None, f"seasonal catalog {error.json_path}: {error.message}" if error else "")
    index = {row["id"]: row for row in read_json(root / "index.json")["entries"]}
    ids = set()
    for section in ("crops", "botanical", "wildlife", "activities"):
        for record in data[section]:
            ident = record["id"]
            require(ident not in ids, f"duplicate seasonal reference: {ident}")
            ids.add(ident)
            for source in record["source_refs"]:
                repository_file(root, source, ident)
            owner = record.get("owner_id")
            if owner is not None:
                require(owner in index and index[owner]["visibility"] != "gm-secret"
                        and index[owner]["path"] in record["source_refs"], f"{ident}: invalid owner evidence")
            for location in (*record.get("locations", ()), *record.get("regions", ())):
                require(index.get(location, {}).get("type") == "locations"
                        and index[location]["visibility"] != "gm-secret", f"{ident}: unknown location or region")
            ranges = [value for value in record.get("requirements", {}).values() if isinstance(value, list)
                      and all(type(item) in (int, float) for item in value)]
            ranges.extend(record[key] for key in ("duration_minutes", "growing_duration_days", "expected_yield_range")
                          if key in record)
            require(all(low <= high for low, high in ranges), f"{ident}: reversed measurement range")
            hours = record.get("hours", record.get("active_hours"))
            require(hours is None or hours[0] < 24 and hours[0] != hours[1], f"{ident}: invalid daily hours")
            require(("expected_yield_range" in record) == ("yield_unit" in record), f"{ident}: yield needs a unit")
    return data


def _visible(row, persona, grants):
    return row["visibility"] == "public" or (persona is not None and (persona, row["id"]) in grants)


def seasonal_projection(root, local, *, persona=None, scope=None, grants=(), category=None, subject=None,
                        habitat=None, location_verified=None, context=None, market=None,
                        business=None, appointments=(), npc=None, downtime=None):
    """Return small, independently collapsible datasets for requested scene scope."""
    catalog = load_catalog(root)
    result = {
        "seasonal_opportunities": (), "local_commerce": (), "botanical_availability": (),
        "wildlife_activity": (), "upcoming_events": (), "personal_activities": (),
        "npc_schedules": (), "business_commitments": (), "downtime_opportunities": (),
        "personal_commitments": (),
    }
    context = context or {}
    result["upcoming_events"] = tuple(communities(
        root, local.at, local.at.add(days=7), scope=scope, persona=persona, preparation=True,
    )[:8])
    if category in CATEGORIES:
        result["personal_activities"] = activity_opportunities(
            catalog["activities"], local, category=category, viewer_id=persona,
            location_verified=location_verified, **context,
        )[:8]
    end = local.at.add(days=7)
    if market is not None and local.location_id is not None:
        result["local_commerce"] = (market_outlook(local, holidays=result["upcoming_events"], **market),)
    if business is not None:
        result["business_commitments"] = business_schedule(
            business["slots"], business["id"], local.at, end, persona=persona, scope=scope,
        )[:8]
    if appointments:
        result["personal_commitments"] = tuple(event_occurrences(
            appointments, local.at, end, viewer_id=persona, context=scope,
        )[:8])
    if npc is not None:
        result["npc_schedules"] = (
            npc_availability(root, npc["actor"], local.at, end, viewer_id=persona,
                             appointments=appointments, **npc.get("availability", {})),
        )
    if downtime is not None:
        result["downtime_opportunities"] = ({"minutes": downtime.elapsed_minutes,
                                              "activity_count": len(downtime.slots)},)
    if subject:
        lookups = (
            ("crops", "seasonal_opportunities", crop_suitability, {}),
            ("botanical", "botanical_availability", botanical_availability, {"habitat": habitat}),
            ("wildlife", "wildlife_activity", wildlife_activity, {"habitat": habitat}),
        )
        for key, panel, query, options in lookups:
            result[panel] = tuple(query(row, local, **options) for row in catalog[key]
                                  if subject in (row["id"], row["owner_id"])
                                  and _visible(row, persona, grants))[:8]
    return result


def startup_seasonal(root, checkpoint, calendar, weather, *, persona, region=None, location=None,
                     scope=None, appointments=()):
    """Resume established context with bounded schedules and no initialization or simulation."""
    if calendar is None or not (root / CATALOG).is_file():
        return None
    at = CampaignMoment.from_stamp(dict(year=calendar["year"], day=calendar["annual_day"], time=checkpoint["time"]))
    climate = ClimateRegistry.load(root) if region and (root / "state/climate/registry.json").is_file() else None
    local = local_season(at, location_id=location, region_id=region, climate=climate, weather=weather)
    upcoming = communities(root, at, at.add(days=7), scope=scope, persona=persona, preparation=True)
    store = root / "state/agency/registry.json"
    commitments = tuple(
        {"id": row["activity_id"], "status": row["current_status"], "planned_start": row["planned_start"],
         "source_refs": row["source_refs"]}
        for row in read_json(store)["activities"]
        if persona in row["actor_ids"] and row["visibility"] == "reviewed-reference"
        and row["current_status"] in {"scheduled", "active"}
    )[:8] if store.is_file() else ()
    personal = event_occurrences(appointments, at, at.add(days=7), viewer_id=persona, context=scope)
    festival = festival_plan(root, checkpoint, persona=persona)
    catalog = load_catalog(root) if location else None
    local_references = tuple(
        {"id": row["id"], "source_refs": row["source_refs"], "status": row["verification_status"]}
        for section in ("crops", "botanical", "wildlife")
        for row in catalog[section] if location in row.get("locations", ()) or region in row.get("regions", ())
    )[:8] if catalog else ()
    return {
        "season": local.season, "moisture_season": local.moisture_season,
        "climate_status": local.climate_status, "weather_status": local.weather_status,
        "scope": {"region_id": region, "location_id": location},
        "ecology_references": ((str(CATALOG), "state/ecology/habitats.json",
                               "entities/mechanics/traveling-botanical-collection.md")
                              if location else (str(CATALOG),)),
        "local_records_status": "scope-provided" if location else "unresolved-location",
        "local_ecology_records": local_references,
        "upcoming_events": tuple(asdict(event) for event in upcoming[:8]),
        "personal_commitments": tuple(asdict(event) for event in personal[:8]),
        "recorded_commitments": commitments, "festival_plan": festival,
        "business_commitments": current_business_commitments(root, checkpoint, persona=persona),
    }

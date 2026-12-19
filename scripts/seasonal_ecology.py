"""Local seasonal suitability and ecological context without production or encounters."""
from dataclasses import dataclass
import math

if __package__:
    from .campaign_calendar import CampaignMoment, DAYS_PER_YEAR
    from .ecology import ecology_context
    from .living_travel import weather_inputs
    from .validate import read_json
    from .weather import environment_inputs
else:
    from campaign_calendar import CampaignMoment, DAYS_PER_YEAR
    from ecology import ecology_context
    from living_travel import weather_inputs
    from validate import read_json
    from weather import environment_inputs


@dataclass(frozen=True)
class LocalSeason:
    at: CampaignMoment
    location_id: str | None
    region_id: str | None
    season: str | None
    moisture_season: str | None
    climate_status: str
    weather_status: str
    environment: dict
    travel: dict

    @property
    def seasons(self):
        return tuple(name for name in (self.season, self.moisture_season) if name)


def local_season(at, *, location_id=None, region_id=None, climate=None, weather=None):
    """Accept a matching persistent weather snapshot from a trusted caller."""
    climate_view = climate.query(region_id, at) if climate is not None and region_id else {}
    season = climate_view.get("season")
    moisture = climate_view.get("moisture_season")
    modeled = season is not None or moisture is not None or any(
        climate_view.get(key) is not None for key in ("temperature_c", "precipitation_mm_per_day")
    )
    if weather is not None:
        if region_id is None or weather.get("region_id") != region_id or weather.get("time") != at.stamp():
            raise ValueError("weather snapshot must match the region and campaign instant")
    return LocalSeason(
        at, location_id, region_id, season.name if season else None, moisture.name if moisture else None,
        "modeled" if modeled else "unresolved",
        weather["status"] if weather is not None else "unestablished",
        environment_inputs(weather) if weather is not None else {},
        weather_inputs(weather) if weather is not None else {},
    )


def seasonal_window(windows, local):
    """An explicit rule matches all supplied selectors, including a wrapped annual interval."""
    if not windows:
        return None
    unknown = False
    for window in windows:
        start, finish = window.get("days", (1, DAYS_PER_YEAR))
        day = local.at.annual_day
        inside = start <= day <= finish if start <= finish else day >= start or day <= finish
        if not inside:
            continue
        seasons = window.get("seasons")
        if not seasons or set(seasons).intersection(local.seasons):
            return True
        unknown |= not local.seasons
    return None if unknown else False


def daily_hour_match(hours, moment):
    """Test a half-open local hour interval, allowing overnight schedules."""
    first, last = hours
    if not 0 <= first < 24 or not 0 <= last <= 24 or first == last:
        raise ValueError("invalid activity hour window")
    hour = moment.hour
    return first <= hour < last if first < last else hour >= first or hour < last


def _matches(allowed, actual):
    return (actual in allowed if actual is not None else None) if allowed else None


def _scope(profile, local):
    checks = [_matches(profile[key], actual) for key, actual in
              (("locations", local.location_id), ("regions", local.region_id)) if profile.get(key)]
    if not checks or None in checks and True not in checks:
        return None
    return any(checks)


def _within(bounds, observed):
    if bounds is None or observed is None:
        return None
    if type(observed) not in (int, float) or not math.isfinite(observed):
        raise ValueError("site measurement must be finite")
    return bounds[0] <= observed <= bounds[1]


def _result(checks):
    if False in checks.values():
        return "unsuitable"
    if not checks or None in checks.values():
        return "unresolved"
    return "potential"


def crop_suitability(profile, local, *, site=None):
    """Estimate planting and harvest suitability separately from any actual crop stage."""
    site = site or {}
    weather = local.environment
    requirements = profile.get("requirements", {})
    checks = {"scope": _scope(profile, local)}
    measurements = {
        "temperature_c": weather.get("temperature_c"),
        "rainfall_mm": site.get("rainfall_mm"),
        "sunlight_hours": site.get("sunlight_hours"),
        "elevation_m": site.get("elevation_m"),
        "growing_days": site.get("growing_days"),
    }
    for name, measurement in measurements.items():
        if name in requirements:
            checks[name] = _within(requirements[name], measurement)
    if "soil" in requirements:
        checks["soil"] = _matches(requirements["soil"], site.get("soil"))
    for requirement, condition in (
        ("water_supply", site.get("water_supply")), ("irrigation", site.get("irrigation")),
        ("frost_tolerance", weather.get("frost_risk")), ("drought_tolerance", weather.get("drought_tendency")),
    ):
        if requirement in requirements:
            permitted = requirements[requirement]
            if condition is None:
                checks[requirement] = None
            elif requirement.endswith("_tolerance"):
                checks[requirement] = not condition or permitted
            else:
                checks[requirement] = condition == permitted
    stages = {stage: seasonal_window(windows, local) for stage, windows in profile.get("stage_windows", {}).items()}
    return {
        "id": profile["id"], "status": _result(checks), "checks": checks, "stage_windows": stages,
        "planting": _result({**checks, "window": stages.get("planting")}),
        "harvest": _result({**checks, "window": stages.get("harvest")}),
        "growing_duration_days": profile.get("growing_duration_days"),
        "expected_yield_range": profile.get("expected_yield_range"), "storage": profile.get("storage"),
        "weather": {
            "status": local.weather_status, "rain_mm_h": weather.get("precipitation_mm_h"),
            "frost": weather.get("frost_risk"), "drought": weather.get("drought_tendency"),
            "soil_conditions": weather.get("ground_conditions"), "snow_mm": weather.get("snow_mm"),
            "warnings": weather.get("warnings", ()),
        },
        "source_refs": profile["source_refs"], "evidence": profile["verification_status"],
        "characteristics": {key: profile.get(key) for key in ("requirements", "uses", "preservation", "spoilage", "yield_unit", "notes")},
    }


def botanical_availability(profile, local, *, habitat=None, mature_parts=(), accessible=None,
                           permission=None, expertise=None, discovery_ref=None, collection_ref=None,
                           inventory_ref=None):
    """Qualify the opportunity and expose only explicitly supplied player-known evidence references."""
    checks = {"scope": _scope(profile, local),
              "habitat": _matches(profile.get("habitats"), habitat),
              "access": accessible}
    if "weather_conditions" in profile:
        labels = local.environment.get("ground_conditions")
        checks["weather"] = (None if labels is None or local.weather_status in {"unestablished", "unresolved"}
                             else bool(set(labels) & set(profile["weather_conditions"])))
    parts = {}
    for part, windows in profile.get("parts", {}).items():
        parts[part] = _result({**checks, "season": seasonal_window(windows, local),
                              "maturity": True if part in mature_parts else None})
    return {
        "id": profile["id"], "parts": parts, "checks": checks,
        "permission": permission, "expertise": expertise,
        "collection_ready": permission is True and expertise is True and "potential" in parts.values(),
        "discovered": discovery_ref, "collected": collection_ref, "inventory": inventory_ref,
        "characteristics": {key: profile.get(key) for key in (
            "regrowth", "conservation", "storage", "preservation", "medicinal_uses", "magical_uses",
        )},
        "source_refs": profile["source_refs"], "evidence": profile["verification_status"],
    }


WILDLIFE_TENDENCIES = (
    "activity", "migration", "breeding", "nesting", "hibernation", "dormancy",
)


def wildlife_activity(profile, local, *, habitat=None):
    checks = {"scope": _scope(profile, local), "habitat": _matches(profile.get("habitats"), habitat)}
    tendencies = {
        name: _result({**checks, "season": seasonal_window(profile.get("tendencies", {}).get(name), local)})
        for name in WILDLIFE_TENDENCIES
    }
    hours = profile.get("active_hours")
    daypart = None
    if hours is not None:
        daypart = daily_hour_match(hours, local.at)
        tendencies["activity"] = _result({
            **checks, "season": seasonal_window(profile.get("tendencies", {}).get("activity"), local),
            "daypart": daypart,
        })
    return {
        "id": profile["id"], "status": _result(checks), "tendencies": tendencies,
        "behaviors": profile.get("behaviors"), "active_hours": hours, "daypart_match": daypart,
        "characteristics": {key: profile.get(key) for key in (
            "feeding", "water", "tolerance", "predators", "prey", "population_ref",
        )},
        "source_refs": profile["source_refs"], "evidence": profile["verification_status"],
    }


def animal_care(root, persona, local, subject, *, viewer="public", grants=()):
    """Review care of a known animal through its existing authority and travel weather inputs."""
    context = ecology_context(root, persona, viewer=viewer, subject=subject, grants=grants)
    reference = None
    session = root / "state/session4.json"
    if (not context["creatures"] and session.is_file() and
            (viewer == "gm" or (persona is not None and (persona, subject) in grants))):
        for row in read_json(session)["register"]:
            if row["id"] == subject and "creatures" in row["sections"]:
                reference = {"id": subject, "title": row["name"], "source_ref": "state/session4.json"}
                break
    known = bool(context["creatures"] or reference)
    return {
        "creatures": context["creatures"], "owner_routes": context["animal_routes"], "session_reference": reference,
        "weather": local.travel.get("animal_care") if known else None,
        "review": ("feed", "water", "shelter", "grooming", "exercise", "rest", "pasture", "stable", "travel")
        if known else (),
    }

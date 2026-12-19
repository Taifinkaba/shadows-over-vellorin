"""Read-only meteorological seasons and modeled regional climate normals."""
from bisect import bisect_right
from copy import deepcopy
from dataclasses import dataclass
import json
from math import isfinite
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

if __package__:
    from .campaign_calendar import CampaignMoment, DAYS_PER_YEAR, MINUTES_PER_DAY, annual_day
    from .validate import read_json, repository_file
else:
    from campaign_calendar import CampaignMoment, DAYS_PER_YEAR, MINUTES_PER_DAY, annual_day
    from validate import read_json, repository_file

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = Path("state/climate")
TEMPERATE = tuple(
    (name, annual_day(month, 1))
    for name, month in (
        ("spring", "Thawrise"), ("summer", "Suncrest"),
        ("autumn", "Goldleaf"), ("winter", "Winterveil"),
    )
)
STAGE_CUTOFFS = (40, 70)
GEOGRAPHY_FACTORS = ("mountains", "rain_shadow", "forest", "wetlands", "major_river")
ENVIRONMENT = {
    "year-round": (),
    "spring": (
        "warming", "plant growth where thaw permits", "snowmelt where snowpack exists",
        "increased rainfall where seasonally typical", "mud and flood potential during wet thaw",
    ),
    "summer": (
        "higher temperatures", "increased evaporation", "heat exposure in hot conditions",
        "thunderstorm potential where warm moist air is typical", "dry periods where seasonally typical",
    ),
    "autumn": (
        "cooling", "harvest where crops mature", "leaf changes in deciduous vegetation",
        "migration where species have seasonal ranges", "increasing frost likelihood where cold enough",
    ),
    "winter": (
        "lower temperatures", "snow and ice where cold enough", "frozen ground where cold persists",
        "heating demand where cold", "reduced vegetation growth where cold limits growth",
    ),
    "wet": ("wetter soils where rain persists", "runoff and flood potential where drainage is limited"),
    "dry": ("drying soils where evaporation exceeds rainfall", "lower surface water where runoff declines"),
}


@dataclass(frozen=True)
class Season:
    name: str
    day_within: int | None
    duration_days: int | None
    progress_percent: float | None
    stage: str | None
    days_until_next: int | None
    next_name: str | None
    next_start: CampaignMoment | None


def _temperate_cycle(hemisphere):
    if hemisphere == "north":
        return TEMPERATE
    if hemisphere == "south":
        return tuple((TEMPERATE[(index + 2) % len(TEMPERATE)][0], start)
                     for index, (_, start) in enumerate(TEMPERATE))
    if hemisphere not in (None, "equatorial"):
        raise ValueError("invalid hemisphere")
    return ()


def _cycle(value, hemisphere=None):
    if value == "temperate":
        return _temperate_cycle(hemisphere)
    if value == "year-round":
        return (("year-round", 1),)
    return tuple((item["season"], item["start_day"]) for item in value or ())


def _regional_cycle(profile):
    value = profile["season_cycle"]
    if value == "moisture":
        value = profile["moisture_cycle"]
    return _cycle(value, profile["geography"]["hemisphere"])


def _windows(cycle):
    ordered = sorted(cycle, key=lambda row: row[1])
    for index, (name, start) in enumerate(ordered):
        next_name, end = ordered[(index + 1) % len(ordered)]
        yield name, start, (end - start) % DAYS_PER_YEAR, next_name


def _season(moment, cycle):
    if len(cycle) == 1:
        return Season(cycle[0][0], None, None, None, None, None, None, None)
    for name, start, duration, next_name in _windows(cycle):
        elapsed = (moment.annual_day - start) % DAYS_PER_YEAR
        if elapsed < duration:
            percent = 100 * elapsed / duration
            stage = ("early", "middle", "late")[bisect_right(STAGE_CUTOFFS, percent)]
            days_left = duration - elapsed
            midnight = CampaignMoment(moment.year, moment.annual_day)
            return Season(name, elapsed + 1, duration, percent, stage,
                          days_left, next_name, midnight.add(days=days_left))
    return None


def reference_season(moment, hemisphere="north"):
    """Return a temperate reference, or None if no hemisphere rule applies."""
    return _season(moment, _temperate_cycle(hemisphere))


def _interpolate(moment, cycle, normals, key):
    if len(cycle) == 1:
        bounds = normals.get(cycle[0][0], {}).get(key)
        return None if bounds is None else tuple(bounds)
    anchors = sorted(
        ((start - 1 + duration / 2) % DAYS_PER_YEAR, name)
        for name, start, duration, _ in _windows(cycle)
    )
    if not anchors:
        return None
    day = moment.annual_day - 1 + (60 * moment.hour + moment.minute) / MINUTES_PER_DAY
    index = bisect_right([point for point, _ in anchors], day)
    before, before_name = anchors[index - 1]
    after, after_name = anchors[index % len(anchors)]
    earlier = normals.get(before_name, {}).get(key)
    if earlier is None:
        return None
    if day == before:
        return tuple(earlier)
    later = normals.get(after_name, {}).get(key)
    if later is None:
        return None
    fraction = ((day - before) % DAYS_PER_YEAR) / ((after - before) % DAYS_PER_YEAR)
    return tuple((1 - fraction) * low + fraction * high for low, high in zip(earlier, later))


def _geography_adjustments(geography, reference, model):
    effects = {}
    if reference is None:
        return effects
    latitude = geography["latitude_degrees"]
    if latitude is not None and reference["latitude_degrees"] is not None:
        difference = abs(latitude) - abs(reference["latitude_degrees"])
        effects["latitude"] = (-difference * model["latitude_c_per_degree"], 1, 1)
    elevation = geography["elevation_m"]
    if elevation is not None and reference["elevation_m"] is not None:
        difference = elevation - reference["elevation_m"]
        effects["elevation"] = (-difference * model["elevation_c_per_km"] / 1000, 1, 1)
    distance = geography["distance_to_major_water_km"]
    if geography["major_water_kind"] == "ocean" and distance is not None:
        proximity = max(0, 1 - distance / model["coastal_reach_km"])
        effects["coastal_proximity"] = (0, 1 + proximity * (model["coastal_amplitude"] - 1), 1)
    if geography["continental_influence"] == "continental":
        effects["continental_interior"] = (0, model["continental_amplitude"], 1)
    for factor in GEOGRAPHY_FACTORS:
        if geography[factor] is True:
            effect = model["landscape"][factor]
            effects[factor] = (effect["temperature_c"], 1, effect["precipitation_multiplier"])
    return effects


def _modeled_normals(moment, cycle, profile, model):
    normals = profile["normals"]
    temperature = _interpolate(moment, cycle, normals, "temperature_c")
    precipitation = _interpolate(moment, cycle, normals, "precipitation_mm_per_day")
    effects = _geography_adjustments(profile["geography"], profile["normal_reference"], model)
    baseline_temperatures = [normals.get(name, {}).get("temperature_c") for name, _ in cycle]
    complete_temperature = baseline_temperatures and all(baseline_temperatures)
    applied = []
    if temperature is not None and complete_temperature:
        center = sum(sum(bounds) / 2 for bounds in baseline_temperatures) / len(cycle)
    for factor, (offset, amplitude, multiplier) in effects.items():
        changed = False
        if temperature is not None and amplitude != 1 and complete_temperature:
            # Translate both bounds together to preserve the modeled range width.
            anomaly = sum(temperature) / 2 - center
            temperature = tuple(bound + anomaly * (amplitude - 1) for bound in temperature)
            changed = True
        if temperature is not None and offset:
            temperature = tuple(bound + offset for bound in temperature)
            if complete_temperature:
                center += offset
            changed = True
        if precipitation is not None and multiplier != 1:
            precipitation = tuple(bound * multiplier for bound in precipitation)
            changed = True
        if changed:
            applied.append(factor)
    return temperature, precipitation, tuple(applied)


def _validate_profile(profile):
    geography = profile["geography"]
    for name, value in geography.items():
        if isinstance(value, list) and name.endswith("_band") and value[0] > value[1]:
            raise ValueError(f"reversed {name}")
    for name, band in (("latitude_degrees", "latitude_band"), ("elevation_m", "elevation_band")):
        value, bounds = geography[name], geography[band]
        if value is not None and bounds is not None and not bounds[0] <= value <= bounds[1]:
            raise ValueError(f"{name} outside its band")
    latitude = geography["latitude_degrees"]
    band = geography["latitude_band"]
    hemisphere = geography["hemisphere"]
    if latitude is not None:
        band = (latitude, latitude)
    if band is not None:
        if ((hemisphere == "north" and (band[0] < 0 or band[1] == 0))
                or (hemisphere == "south" and (band[1] > 0 or band[0] == 0))):
            raise ValueError("latitude contradicts hemisphere")
        if hemisphere == "equatorial" and not band[0] <= 0 <= band[1]:
            raise ValueError("equatorial latitude does not include the equator")
    for key in ("season_cycle", "moisture_cycle"):
        cycle = profile[key]
        if isinstance(cycle, list):
            if len({row["start_day"] for row in cycle}) != len(cycle):
                raise ValueError(f"duplicate start day in {key}")
            if any(name == next_name for name, _, _, next_name in _windows(_cycle(cycle))):
                raise ValueError(f"adjacent phases of {key} have the same season")
    if profile["season_cycle"] == "moisture" and profile["moisture_cycle"] is None:
        raise ValueError("meteorological moisture cycle requires wet and dry boundaries")
    cycle = _regional_cycle(profile)
    names = {name for name, _ in cycle}
    if set(profile["normals"]) - names:
        raise ValueError("normal anchors require a resolved meteorological cycle")
    for ranges in profile["normals"].values():
        for bounds in ranges.values():
            if bounds[0] > bounds[1]:
                raise ValueError("reversed climate normal range")


def _check_finite(value):
    if isinstance(value, float) and not isfinite(value):
        raise ValueError("nonfinite climate input")
    if isinstance(value, dict):
        for item in value.values():
            _check_finite(item)
    if isinstance(value, list):
        for item in value:
            _check_finite(item)


def validate_registry(data, schema):
    """Validate the structure and relationships of real or synthetic registries."""
    _check_finite(data)
    try:
        Draft202012Validator(schema).validate(data)
    except ValidationError as error:
        path = ".".join(map(str, error.absolute_path))
        raise ValueError(f"climate registry {path}: {error.message}") from error
    for field in ("id", "region_id"):
        if len({profile[field] for profile in data["profiles"]}) != len(data["profiles"]):
            raise ValueError(f"duplicate climate profile {field}")
    for profile in data["profiles"]:
        _validate_profile(profile)


class ClimateRegistry:
    """Validated, explicit region lookups with detached result values."""

    def __init__(self, data, schema):
        validate_registry(data, schema)
        self._profiles = {profile["region_id"]: deepcopy(profile) for profile in data["profiles"]}
        self._model = deepcopy(data["geography_model"])
        self.classifications = tuple(schema["$defs"]["classification"]["enum"])

    @classmethod
    def load(cls, root=ROOT):
        schema = read_json(root / DIRECTORY / "registry.schema.json")
        data = read_json(root / DIRECTORY / "registry.json")
        registry = cls(data, schema)
        world = root / "entities/mechanics/world-geography.md"
        directory = json.loads(world.read_text(encoding="utf-8").split("```json\n", 1)[1].split("```", 1)[0])
        approved = {row["id"] for row in directory["nodes"]
                    if row["classification"] in {"APPROVED DESIGN", "CONFIRMED CANON"}}
        for profile in data["profiles"]:
            if profile["region_id"] not in approved:
                raise ValueError(f"climate region is unsupported: {profile['region_id']}")
            geography = profile["geography"]
            for path in set(profile["source_refs"] + geography["terrain_refs"] + geography["biome_refs"]):
                repository_file(root, path, "climate source")
        return registry

    def regional_climate(self, region_id):
        return deepcopy(self._profiles.get(region_id))

    def query(self, region_id, moment):
        """Return climate tendencies and transitions for the caller's date and region."""
        profile = self.regional_climate(region_id)
        if profile is None:
            return dict(profile=None, season=None, moisture_season=None,
                        temperature_c=None, precipitation_mm_per_day=None,
                        environmental_tendencies=(), applied_geography=(),
                        geographical_uncertainty=("regional climate profile unavailable",))
        geography = profile["geography"]
        cycle = _regional_cycle(profile)
        season = _season(moment, cycle)
        moisture = _season(moment, _cycle(profile["moisture_cycle"]))
        temperature, precipitation, applied = _modeled_normals(moment, cycle, profile, self._model)
        names = dict.fromkeys(item.name for item in (season, moisture) if item is not None)
        environment = tuple(tendency for name in names for tendency in ENVIRONMENT[name])
        unknown = tuple(key for key, value in geography.items() if value is None or value == [])
        return dict(profile=profile, season=season, moisture_season=moisture,
                    temperature_c=temperature, precipitation_mm_per_day=precipitation,
                    environmental_tendencies=environment, applied_geography=applied,
                    geographical_uncertainty=unknown)


if __name__ == "__main__":
    registry = ClimateRegistry.load()
    print(f"Climate registry valid ({len(registry.classifications)} supported classifications).")

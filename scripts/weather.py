"""Persistent weather candidates, projections, and session save/restore."""
from copy import deepcopy
from pathlib import Path
import json
from math import isfinite

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

if __package__:
    from .campaign_calendar import CampaignMoment
    from .regional_climate import ClimateRegistry, reference_season
    from .validate import read_json, repository_file
    from . import weather_rules as rules
else:
    from campaign_calendar import CampaignMoment
    from regional_climate import ClimateRegistry, reference_season
    from validate import read_json, repository_file
    import weather_rules as rules

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = Path("state/weather")
FRONTAL = {"light-rain", "moderate-rain", "heavy-rain", "drizzle",
           "light-snow", "moderate-snow", "heavy-snow"}
FORECAST_METHODS = {"local-observation", "specialist", "established-ability"}


def _finite(value):
    if isinstance(value, float) and not isfinite(value):
        raise ValueError("nonfinite weather input")
    if isinstance(value, dict):
        for item in value.values():
            _finite(item)
    if isinstance(value, (tuple, list)):
        for item in value:
            _finite(item)


def _stamp(minute):
    return CampaignMoment.from_minutes(minute).stamp() if minute is not None else None


def _source(reference):
    if not isinstance(reference, str) or not reference.strip():
        raise ValueError("weather progression requires a gameplay authorization reference")
    return reference


def _window(start, end):
    if not isinstance(start, CampaignMoment) or not isinstance(end, CampaignMoment) or end < start:
        raise ValueError("invalid authorized weather interval")


def _system_stage(system, at):
    fraction = rules.clamp((at - system["start"]) / (system["end"] - system["start"]), 0, 1)
    return "developing" if fraction < 0.18 else "dissipating" if fraction >= 0.78 else "established"


def _warnings(pattern, air, temperature, labels):
    warnings = []
    if temperature is not None:
        if temperature >= 38:
            warnings.append("dangerous-heat")
        elif temperature <= -22:
            warnings.append("dangerous-cold")
    if pattern in {"thunderstorm", "severe-thunderstorm", "hailstorm", "tropical-storm", "blizzard"}:
        warnings.append("severe-storm" if pattern != "thunderstorm" else "lightning")
    if pattern in {"extreme-rainfall", "tropical-storm"} or (
            "standing-water" in labels and air["precipitation_mm_h"] and air["precipitation_mm_h"] >= 5):
        warnings.append("flood-risk")
    if pattern in {"heavy-snow", "blizzard"}:
        warnings.append("heavy-snowfall")
    if pattern == "freezing-rain":
        warnings.append("freezing-rain")
    if air["gust_m_s"] is not None and air["gust_m_s"] >= 24:
        warnings.append("dangerous-wind")
    if air["visibility_km"] is not None and air["visibility_km"] <= 0.3:
        warnings.append("extremely-low-visibility")
    if {"ice", "standing-water", "waterlogged"}.intersection(labels):
        warnings.append("hazardous-road-conditions")
    return tuple(warnings)


class WeatherModel:
    """Pure gameplay transitions and read-only views over a caller-owned state."""

    def __init__(self, climate, settings, schema):
        self.climate = climate
        self._settings = deepcopy(settings)
        Draft202012Validator.check_schema(schema)
        self._definitions = schema["$defs"]
        self._validate_shape("settings", settings)
        for pattern, bounds in settings["duration_hours"].items():
            if pattern not in rules.PATTERNS or bounds[0] > bounds[1]:
                raise ValueError("unsupported weather duration rule")
        self._fallbacks = {row["id"]: row for row in self._settings["generic_profiles"]}
        self._regions = {row["region_id"]: row for row in self._settings["regions"]}
        if len(self._regions) != len(settings["regions"]) or len(self._fallbacks) != len(settings["generic_profiles"]):
            raise ValueError("duplicate weather region or generic profile")
        self._links = {}
        for row in settings["links"]:
            a, b = row["regions"]
            key = frozenset((a, b))
            if a == b or key in self._links:
                raise ValueError("invalid or duplicate weather relationship")
            self._links[key] = row["source_ref"]
        for row in self._regions.values():
            if row["generic_profile"] is not None and row["generic_profile"] not in self._fallbacks:
                raise ValueError("unknown generic weather profile")
        for row in self._fallbacks.values():
            if row["classification"] is not None and row["classification"] not in climate.classifications:
                raise ValueError("unsupported generic weather classification")
            self._check_ranges(row)

    @classmethod
    def load(cls, root=ROOT):
        settings = read_json(root / DIRECTORY / "settings.json")
        schema = read_json(root / DIRECTORY / "schema.json")
        model = cls(ClimateRegistry.load(root), settings, schema)
        for row in settings["regions"] + settings["links"] + settings["generic_profiles"]:
            repository_file(root, row["source_ref"], "weather evidence or approved simulation assumption")
        directory = root / "entities/mechanics/world-geography.md"
        geography = json.loads(directory.read_text(encoding="utf-8").split("```json\n", 1)[1].split("```", 1)[0])
        established = {row["id"] for row in geography["nodes"]
                       if row["classification"] in {"APPROVED DESIGN", "CONFIRMED CANON"}}
        used = set(model._regions)
        for pair in model._links:
            used.update(pair)
        if not used <= established:
            raise ValueError("weather settings reference geography outside established scope")
        return model

    def _validate_shape(self, name, data):
        _finite(data)
        try:
            Draft202012Validator({"$ref": f"#/$defs/{name}", "$defs": self._definitions}).validate(data)
        except ValidationError as error:
            path = ".".join(map(str, error.absolute_path))
            raise ValueError(f"weather {name} {path}: {error.message}") from error

    @staticmethod
    def _check_ranges(record):
        for field in ("temperature_c", "precipitation_mm_per_day"):
            bounds = record[field]
            if bounds is not None and bounds[0] > bounds[1]:
                raise ValueError(f"reversed weather range: {field}")

    def validate_state(self, state):
        self._validate_shape("state", state)
        through = state["through"]
        if through is None:
            if state["seed"] is not None or any(state[key] for key in (
                    "regions", "systems", "observations", "forecasts", "records")):
                raise ValueError("unestablished weather cannot have simulated state")
            return
        if state["seed"] is None or not state["regions"]:
            raise ValueError("established weather requires a seed and regions")
        active_ids = set()
        for region, row in state["regions"].items():
            condition = row["condition"]
            system = state["systems"].get(condition["system_id"])
            if (condition["region_id"] != region or condition["id"] in active_ids
                    or not row["since"] <= condition["start"] <= through < condition["expected_end"]
                    or condition["last_updated"] != through or system is None
                    or region not in system["affected_regions"]
                    or not system["start"] <= condition["start"] < condition["expected_end"] <= system["end"]):
                raise ValueError("inconsistent active weather")
            active_ids.add(condition["id"])
            self._check_air(condition["air"])
        for ident, row in state["systems"].items():
            if (ident != row["id"] or row["origin_region"] not in row["affected_regions"]
                    or not set(row["affected_regions"]) <= state["regions"].keys()
                    or not row["start"] < row["end"] or row["start"] > through):
                raise ValueError("inconsistent weather system")
        event_ids = set()
        for key in ("records", "observations", "forecasts"):
            previous = -1
            for row in state[key]:
                at = row["at"]
                if (not previous <= at <= through or row["id"] in event_ids
                        or row["region_id"] not in state["regions"]):
                    raise ValueError("inconsistent weather event history")
                event_ids.add(row["id"])
                previous = at
                if key == "observations":
                    self._check_air(row["air"])
                    if row["valid_until"] < at:
                        raise ValueError("observation expires before it was made")
                elif key == "forecasts":
                    if row["valid_until"] <= at:
                        raise ValueError("invalid forecast horizon")
                    value = row["temperature_c"]
                    if value is not None and value[0] > value[1]:
                        raise ValueError("reversed forecast temperature range")
                else:
                    condition = row["condition"]
                    if (row["system_id"] not in state["systems"] or row["id"] != condition["id"]
                            or at != condition["start"] or at != condition["last_updated"]
                            or any(condition[field] != row[field] for field in ("region_id", "pattern", "system_id"))):
                        raise ValueError("inconsistent modeled weather transition")
                    self._check_air(condition["air"])

    @staticmethod
    def _check_air(air):
        rain, rate = air["precipitation_type"], air["precipitation_mm_h"]
        if rain == "none" and rate not in (None, 0) or rain not in (None, "none") and rate == 0:
            raise ValueError("precipitation type contradicts rate")
        wind, gust = air["wind_m_s"], air["gust_m_s"]
        if wind is not None and gust is not None and gust < wind:
            raise ValueError("gust below sustained wind")

    @staticmethod
    def empty():
        return dict(schema_version=1, seed=None, through=None, regions={}, systems={},
                    observations=[], forecasts=[], records=[], historical_evidence=[])

    def restore(self, path):
        state = read_json(path)
        self.validate_state(state)
        return state

    def close(self, state, last_played):
        """Prepare the exact weather bytes for a closed session's private ledger."""
        _window(last_played, last_played)
        if state["through"] is not None and state["through"] != last_played.absolute_minute:
            raise ValueError("weather does not match the final played instant")
        return self.serialize(state)

    def serialize(self, state):
        """Return JSON bytes for the session's authorized owner write."""
        self.validate_state(state)
        return (json.dumps(state, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

    def _inputs(self, region, moment):
        view = self.climate.query(region, moment)
        profile = view["profile"]
        geography = profile["geography"] if profile else {}
        config = self._regions.get(region, {})
        fallback = self._fallbacks.get(config.get("generic_profile"))
        temperature, rain = view["temperature_c"], view["precipitation_mm_per_day"]
        if temperature is not None and not -100 <= temperature[0] <= temperature[1] <= 75:
            temperature = None
        if rain is not None and not 0 <= rain[0] <= rain[1] <= 500:
            rain = None
        assumed = []
        if fallback is not None:
            if temperature is None and fallback["temperature_c"] is not None:
                temperature = fallback["temperature_c"]
                assumed.append("temperature_c")
            if rain is None and fallback["precipitation_mm_per_day"] is not None:
                rain = fallback["precipitation_mm_per_day"]
                assumed.append("precipitation_mm_per_day")
        latitude = geography.get("latitude_degrees")
        sky = rules.Geography(latitude, config.get("longitude_degrees"))
        solar = rules.solar_conditions(moment, sky)
        season, moisture = view["season"], view["moisture_season"]
        if moisture is None and season and season.name in {"wet", "dry"}:
            moisture = season
        distance = geography.get("distance_to_major_water_km")
        return dict(
            temperature_c=temperature, precipitation_mm_per_day=rain,
            classification=(profile["classification"] if profile else None) or
                           (fallback["classification"] if assumed else None),
            assumption_classification=fallback["classification"] if assumed else None,
            season=season.name if season else None,
            season_progress=season.progress_percent if season else None,
            moisture_season=moisture.name if moisture else None,
            coastal=geography.get("major_water_kind") == "ocean" and distance is not None and
                    distance <= self._settings["coastal_storm_reach_km"],
            elevation_m=geography.get("elevation_m"),
            hemisphere=geography.get("hemisphere"), sky=sky, light=solar.light,
            terrain=config.get("terrain"), drainage=config.get("drainage_mm_h"),
            coverage=config.get("coverage"),
            climate_id=profile["id"] if profile else None,
            generic_profile=fallback["id"] if assumed else None,
            assumption_ref=fallback["source_ref"] if assumed else None, assumed_fields=tuple(assumed),
            uncertainty=tuple(view["geographical_uncertainty"]) + tuple(solar.uncertainty)
                        + tuple(field for field, value in (("temperature normals", temperature),
                                                           ("precipitation normals", rain)) if value is None),
        )

    def _neighbor_front(self, state, region, moment, inputs):
        temperature = inputs["temperature_c"]
        chance = rules.precipitation_chance(inputs)
        if temperature is None or chance is None or chance < 0.2:
            return None
        for neighbor in sorted(state["regions"]):
            key = frozenset((neighbor, region))
            if key not in self._links:
                continue
            existing = state["regions"][neighbor]["condition"]
            if existing is None or existing["expected_end"] <= moment.absolute_minute:
                continue
            system = state["systems"][existing["system_id"]]
            if system["origin_region"] != neighbor or system["pattern"] not in FRONTAL:
                continue
            frozen = rules.PATTERNS[system["pattern"]][0] == "snow"
            average = sum(temperature) / 2
            if (frozen and average < 0) or (not frozen and average > 1):
                return system, self._links[key]
        return None

    def _start_region(self, state, region, moment, authority):
        data = state["regions"][region]
        prior = data["condition"]
        inputs = self._inputs(region, moment)
        at = moment.absolute_minute
        previous_rain = prior["air"]["precipitation_type"] if prior else None
        local_pattern, duration = rules.select_pattern(state["seed"], region, moment, inputs,
                                                        previous_rain, self._settings)
        pattern = local_pattern
        interval = rules.HOUR
        end = ((at + duration * interval + interval - 1) // interval) * interval
        source = None
        front = self._neighbor_front(state, region, moment, inputs)
        if front:
            system, source = front
            pattern, end = system["pattern"], min(end, system["end"])
            if region not in system["affected_regions"]:
                system["affected_regions"].append(region)
                system["affected_regions"].sort()
            system["movement_tendency"] = "shared-regional-front"
        else:
            basis = f"weather-system-{region}-{at}"
            system = dict(id=basis, origin_region=region, affected_regions=[region], start=at,
                          end=end, pattern=pattern, movement_tendency=None,
                          intensity=rules.atmosphere(pattern)["storm_severity"],
                          forecast_uncertainty="climate inputs unresolved" if pattern == "unestablished"
                          else "modeled duration")
            state["systems"][basis] = system
        ident = f"weather-{region}-{at}"
        air = rules.atmosphere(pattern)
        condition = dict(id=ident, region_id=region, coverage=inputs["coverage"], start=at,
                         expected_end=end, last_updated=at, pattern=pattern, air=air,
                         previous_pattern=prior["pattern"] if prior else None,
                         blend_minutes=self._settings["thermal_blend_hours"] * interval,
                         system_id=system["id"], provenance=dict(algorithm="weather-v1",
                             climate_id=inputs["climate_id"], generic_profile=inputs["generic_profile"],
                             assumption_ref=inputs["assumption_ref"],
                             assumed_fields=list(inputs["assumed_fields"]),
                             link_ref=source, authorization_ref=authority),
                         observation_status="unobserved",
                         forecast_confidence=(0.4 if inputs["assumed_fields"] else 0.55)
                             if pattern != "unestablished" else None,
                         verification="unresolved" if pattern == "unestablished" else "modeled")
        data["condition"] = condition
        state["records"].append(dict(id=ident, at=at, region_id=region, pattern=pattern,
                                     system_id=system["id"], condition=deepcopy(condition),
                                     ground=deepcopy(data["ground"])))

    def initialize(self, state, moment, *, seed, regions, authorization_ref, ground=None):
        """Produce the initial candidate only after an explicit play authorization."""
        self.validate_state(state)
        _window(moment, moment)
        authority = _source(authorization_ref)
        ids = sorted(set(regions))
        if (state["through"] is not None or not ids or not isinstance(seed, str) or not seed.strip()
                or not set(ground or {}) <= set(ids)):
            raise ValueError("invalid weather initialization")
        result = deepcopy(state)
        result["through"], result["seed"] = moment.absolute_minute, seed
        self._add_regions(result, ids, moment, authority, ground)
        self.validate_state(result)
        return result

    def establish_regions(self, state, moment, regions, *, authorization_ref, ground=None):
        """Add newly entered regions without changing previously established weather."""
        self.validate_state(state)
        _window(moment, moment)
        authority = _source(authorization_ref)
        ids = sorted(set(regions))
        if (state["through"] != moment.absolute_minute or not ids
                or state["regions"].keys() & set(ids) or not set(ground or {}) <= set(ids)):
            raise ValueError("invalid weather region establishment")
        result = deepcopy(state)
        self._add_regions(result, ids, moment, authority, ground)
        self.validate_state(result)
        return result

    def _add_regions(self, state, ids, moment, authority, ground):
        at = moment.absolute_minute
        for region in ids:
            if self.climate.regional_climate(region) is None and region not in self._regions:
                raise ValueError(f"weather region lacks an established profile or explicit scope: {region}")
            baseline = (ground or {}).get(region, {})
            if not baseline.keys() <= rules.UNKNOWN_GROUND.keys():
                raise ValueError("unknown ground field")
            state["regions"][region] = dict(since=at, condition=None, ground=rules.UNKNOWN_GROUND | baseline)
        for region in ids:
            self._start_region(state, region, moment, authority)

    def advance(self, state, start, end, *, authorization_ref):
        """Integrate completed clock hours. Return a new candidate without changing any clock."""
        self.validate_state(state)
        _window(start, end)
        authority = _source(authorization_ref)
        before, after = start.absolute_minute, end.absolute_minute
        if state["through"] != before:
            raise ValueError("weather does not match the authorized campaign interval start")
        if after - before > self._settings["max_advance_hours"] * rules.HOUR:
            raise ValueError("split weather advancement into bounded campaign intervals")
        if before == after:
            return deepcopy(state)
        result = deepcopy(state)
        for tick in range((before // rules.HOUR + 1) * rules.HOUR, after + 1, rules.HOUR):
            for region, data in result["regions"].items():
                record = data["condition"]
                elapsed_since = max(tick - rules.HOUR, data["since"])
                sample = CampaignMoment.from_minutes((elapsed_since + tick) // 2)
                inputs = self._inputs(region, sample)
                temp, _ = rules.temperature_at(sample, inputs, record)
                data["ground"] = rules.ground_step(data["ground"], record["air"], temp, inputs["drainage"],
                                                    (tick - elapsed_since) / rules.HOUR)
            due = [region for region, data in result["regions"].items()
                   if data["condition"]["expected_end"] == tick]
            for region in sorted(due):
                self._start_region(result, region, CampaignMoment.from_minutes(tick), authority)
        result["through"] = after
        for data in result["regions"].values():
            data["condition"]["last_updated"] = after
        self.validate_state(result)
        return result

    def snapshot(self, state, region, moment):
        """Read the current model only. Earlier and later queries never project secretly."""
        inputs = self._inputs(region, moment)
        data = state["regions"].get(region)
        if data is None or state["through"] != moment.absolute_minute:
            return dict(status="unestablished", region_id=region, time=moment.stamp(),
                        temperature_c=None, air=rules.atmosphere("unestablished"),
                        ground=dict(rules.UNKNOWN_GROUND), ground_conditions=(), warnings=(),
                        systems=(), provenance=None,
                        uncertainty=("weather not established at this instant", *inputs["uncertainty"]))
        condition = deepcopy(data["condition"])
        temperature, daily = rules.temperature_at(moment, inputs, condition)
        labels = rules.ground_labels(data["ground"], inputs["terrain"])
        system = deepcopy(state["systems"][condition["system_id"]])
        system["stage"] = _system_stage(system, moment.absolute_minute)
        system["duration_hours"] = (system["end"] - system["start"]) / rules.HOUR
        air = condition["air"]
        return dict(condition, status=condition["verification"], time=moment.stamp(),
                    expected_end_time=_stamp(condition["expected_end"]), temperature_c=temperature,
                    apparent_temperature_c=rules.apparent_temperature(temperature, air),
                    estimated_daily_range_c=daily, ground=deepcopy(data["ground"]),
                    ground_conditions=labels, terrain=inputs["terrain"], systems=(system,),
                    illumination=rules.light_view(moment, inputs["sky"], air),
                    warnings=_warnings(condition["pattern"], air, temperature, labels),
                    uncertainty=inputs["uncertainty"])

    def forecast(self, state, region, moment, hours=24):
        """Estimate from norms and present persistence without reading future events or seed."""
        if type(hours) is not int or not 1 <= hours <= self._settings["max_forecast_hours"]:
            raise ValueError("invalid weather forecast horizon")
        at = moment.absolute_minute
        later = moment.add(hours=hours)
        inputs = self._inputs(region, later)
        current = self.snapshot(state, region, moment)
        air = current["air"]
        chance = rules.precipitation_chance(inputs)
        persistence = max(0, 1 - hours / 30) * 0.65
        current_pattern = current.get("pattern") if current["status"] == "modeled" else None
        if chance is not None and current_pattern is not None:
            chance = chance * (1 - persistence) + persistence * (air["precipitation_type"] != "none")
        temperature = inputs["temperature_c"]
        if temperature is not None:
            margin = 1.5 + hours / 48
            temperature = [round(rules.clamp(temperature[0] - margin, -100, 75), 2),
                           round(rules.clamp(temperature[1] + margin, -100, 75), 2)]
        confidence = (0.28 + 0.58 / (1 + hours / 36)) if chance is not None and temperature is not None else None
        return dict(kind="forecast", at=at, valid_until=later.absolute_minute,
                    region_id=region, temperature_c=temperature,
                    precipitation_probability=round(chance, 3) if chance is not None else None,
                    storm_probability=round(chance * self._settings["severe_probability"], 3)
                        if chance is not None else None,
                    wind_m_s=air["wind_m_s"] if current_pattern and hours <= 12 else None,
                    expected_conditions=current_pattern if current_pattern and hours <= 6 else None,
                    transition_tendency="current pattern may persist" if current_pattern and hours <= 12
                        else "conditions may change" if chance is not None else None,
                    confidence=round(confidence, 3) if confidence is not None else None,
                    uncertainty=list(inputs["uncertainty"]))

    def observe(self, state, region, moment, *, observer, source_ref, measurements,
                valid_minutes=60, verification="reported", share_with=()):
        """Append an explicit scoped observation, including partial measurements."""
        self.validate_state(state)
        at = moment.absolute_minute
        if state["through"] != at or region not in state["regions"]:
            raise ValueError("observations must concern an established current weather region")
        if type(valid_minutes) is not int or not 0 <= valid_minutes <= 180:
            raise ValueError("invalid observation validity")
        air = dict.fromkeys(rules.atmosphere("unestablished"))
        unknown = set(measurements) - air.keys() - {"temperature_c", "pattern"}
        if unknown or not any(value is not None for value in measurements.values()):
            raise ValueError("observation requires at least one supported measurement")
        result = deepcopy(state)
        air.update({key: value for key, value in measurements.items() if key in air})
        result["observations"].append(dict(
            id=f"weather-observation-{len(state['observations']) + 1}", at=at,
            valid_until=at + valid_minutes, region_id=region, air=air,
            temperature_c=measurements.get("temperature_c"), pattern=measurements.get("pattern"),
            observer=observer, recipients=sorted(set(share_with) | {observer}),
            source_ref=_source(source_ref), verification=verification, kind="observation"))
        self.validate_state(result)
        return result

    def share_forecast(self, state, region, moment, *, hours, recipient, method, source_ref):
        """Record an authorized disclosure from a setting-appropriate forecast source."""
        self.validate_state(state)
        if (method not in FORECAST_METHODS or state["through"] != moment.absolute_minute
                or region not in state["regions"]):
            raise ValueError("forecast disclosure requires established timing and a supported source")
        evidence = _source(source_ref)
        if method == "local-observation":
            observation = self.public_view(state, region, moment, recipient)["observation"]
            if observation is None or observation["source_ref"] != evidence:
                raise ValueError("local forecasting requires accessible recent observation evidence")
        forecast = self.forecast(state, region, moment, hours)
        result = deepcopy(state)
        result["forecasts"].append(dict(forecast, id=f"weather-forecast-{len(state['forecasts']) + 1}",
                                          recipient=recipient, method=method, source_ref=evidence))
        self.validate_state(result)
        return result

    def public_view(self, state, region, moment, persona):
        at = moment.absolute_minute
        observation = next((deepcopy(row) for row in reversed(state["observations"])
                            if row["at"] <= at <= row["valid_until"] and row["region_id"] == region
                            and persona in row["recipients"]), None)
        forecast = next((deepcopy(row) for row in reversed(state["forecasts"])
                         if row["at"] <= at < row["valid_until"] and row["region_id"] == region
                         and row["recipient"] == persona), None)
        # Local forecasts expose qualitative predictions. GM probabilities and
        # conditions from the simulation are never inherited as character knowledge.
        if observation:
            observation.pop("recipients")
        if forecast:
            chance = forecast["precipitation_probability"]
            confidence = forecast["confidence"]
            forecast = {key: forecast[key] for key in ("kind", "method", "at", "valid_until", "source_ref")}
            forecast["precipitation_tendency"] = (
                None if chance is None else "likely" if chance >= 0.6 else "possible" if chance >= 0.25 else "unlikely")
            forecast["confidence"] = None if confidence is None else "moderate" if confidence >= 0.55 else "low"
        warnings = (_warnings(observation["pattern"], observation["air"], observation["temperature_c"], ())
                    if observation else ())
        return dict(status="observed" if observation else "unestablished",
                    temperature_c=observation["temperature_c"] if observation else None,
                    observation=observation, forecast=forecast, warnings=warnings)


def _checkpoint_moment(checkpoint, calendar):
    if not calendar:
        return None
    return CampaignMoment.from_stamp(dict(year=calendar["year"], day=calendar["annual_day"],
                                          time=checkpoint["time"]))


def startup_weather(root, checkpoint, calendar, *, path=None, region=None):
    """Restore scoped private START SESSION weather without initializing or progressing."""
    state_path = Path(path) if path is not None else root / DIRECTORY / "state.json"
    result = dict(status="unestablished", stored_at=None, regions=(), current=None)
    moment = _checkpoint_moment(checkpoint, calendar)
    if moment is None or (path is None and not state_path.is_file()):
        return result
    model = WeatherModel.load(root)
    state = model.restore(state_path)
    if state["through"] is not None:
        result.update(status="review-clock" if moment.absolute_minute != state["through"] else "restored",
                      stored_at=_stamp(state["through"]), regions=tuple(sorted(state["regions"])))
        if region is not None:
            result["current"] = model.snapshot(state, region, moment)
    return result


def checkpoint_weather(root, checkpoint, calendar, persona, *, region=None, state=None):
    """Compact scene projection with explicit scope and no simulation on load."""
    reference = None
    result = dict(status="unestablished", temperature_c=None, observation=None, forecast=None, warnings=())
    moment = _checkpoint_moment(checkpoint, calendar)
    if moment is not None:
        season = reference_season(moment)
        reference = f"{season.stage} {season.name}".title()
        state_path = root / DIRECTORY / "state.json"
        if region is not None and (state is not None or state_path.is_file()):
            model = WeatherModel.load(root)
            if state is None:
                state = model.restore(state_path)
            else:
                model.validate_state(state)
            result = model.public_view(state, region, moment, persona)
    return dict(reference_season=reference, **result)


def environment_inputs(projection):
    """Shared physical inputs for later exposure, ecology, and NPC decisions."""
    air, ground = projection["air"], projection["ground"]
    temperature = projection["temperature_c"]
    snowfall = air["precipitation_type"]
    rain = air["precipitation_mm_h"]
    warnings = projection["warnings"]
    return dict(
        temperature_c=temperature, apparent_temperature_c=projection.get("apparent_temperature_c"),
        daily_temperature_range_c=projection.get("estimated_daily_range_c"),
        wind_m_s=air["wind_m_s"], gust_m_s=air["gust_m_s"],
        precipitation_type=snowfall, precipitation_mm_h=rain, humidity_percent=air["humidity_percent"],
        visibility_km=air["visibility_km"], ground_conditions=projection["ground_conditions"],
        moisture_mm=ground["moisture_mm"], standing_water_mm=ground["standing_water_mm"],
        snow_mm=ground["snow_mm"], ice_mm=ground["ice_mm"],
        frost_risk=None if temperature is None else temperature <= 0,
        drought_tendency=None if rain is None else projection.get("pattern") == "prolonged-drought",
        outdoor_shelter_review=None if rain is None else bool(warnings or snowfall != "none"),
        actual_water_availability=None, available_shelter=None,
        warnings=warnings,
    )


def display_units(current, *, imperial=False):
    """Convert documented numeric weather measurements for presentation."""
    temperature = current.get("temperature_c")
    air = current.get("air") or {}
    ground = current.get("ground") or {}
    def convert(value, scale, offset=0):
        return None if value is None else round(value * scale + offset, 2)
    return dict(
        temperature=convert(temperature, 1.8, 32) if imperial else temperature,
        apparent_temperature=convert(current.get("apparent_temperature_c"), 1.8, 32)
            if imperial else current.get("apparent_temperature_c"),
        temperature_unit="°F" if imperial else "°C",
        wind=convert(air.get("wind_m_s"), 2.236936) if imperial else air.get("wind_m_s"),
        gust=convert(air.get("gust_m_s"), 2.236936) if imperial else air.get("gust_m_s"),
        wind_unit="mph" if imperial else "m/s",
        visibility=convert(air.get("visibility_km"), 0.621371) if imperial else air.get("visibility_km"),
        distance_unit="mi" if imperial else "km",
        precipitation=convert(air.get("precipitation_mm_h"), 1 / 25.4) if imperial else air.get("precipitation_mm_h"),
        precipitation_unit="in/h" if imperial else "mm/h",
        snow=convert(ground.get("snow_mm"), 1 / 25.4) if imperial else ground.get("snow_mm"),
        ice=convert(ground.get("ice_mm"), 1 / 25.4) if imperial else ground.get("ice_mm"),
        accumulation_unit="in" if imperial else "mm",
    )


if __name__ == "__main__":
    model = WeatherModel.load()
    model.restore(ROOT / DIRECTORY / "state.json")
    print("Persistent weather schema and state valid.")

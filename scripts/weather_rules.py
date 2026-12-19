"""Deterministic weather choices and environmental projections."""
from math import cos, pi
from random import Random

if __package__:
    from .campaign_calendar import CampaignMoment, MINUTES_PER_DAY
    from .celestial_cycles import Geography, astronomical_illumination, lunar_phase, solar_conditions
else:
    from campaign_calendar import CampaignMoment, MINUTES_PER_DAY
    from celestial_cycles import Geography, astronomical_illumination, lunar_phase, solar_conditions

HOUR = 60
GROUND_FIELDS = ("moisture_mm", "standing_water_mm", "snow_mm", "ice_mm", "frozen_hours")
UNKNOWN_GROUND = dict.fromkeys(GROUND_FIELDS)
CLEAR_SKIES = ("clear", "mostly-clear", "partly-cloudy", "mostly-cloudy", "overcast")
SEVERE = (
    "heat-wave", "cold-snap", "blizzard", "hailstorm", "severe-thunderstorm",
    "dust-storm", "sandstorm", "prolonged-drought", "tropical-storm", "extreme-rainfall",
)
PRECIPITATION = ("none", "drizzle", "rain", "snow", "sleet", "freezing-rain", "hail")
WET_TROPICS = {"tropical-rainforest", "tropical-seasonal", "savanna", "humid-subtropical"}
DRY_CLIMATES = {"desert", "semi-arid"}

# Each row is precipitation, liquid-equivalent mm/h, cloud %, sustained m/s, temperature
# offset in Celsius, duration range in hours, and atmospheric visibility in km.
PATTERNS = {
    "clear": ("none", 0, 5, 2, 1, (6, 30), 35),
    "mostly-clear": ("none", 0, 20, 3, 1, (6, 24), 30),
    "partly-cloudy": ("none", 0, 45, 4, 0, (4, 24), 25),
    "mostly-cloudy": ("none", 0, 70, 4, 0, (4, 24), 20),
    "overcast": ("none", 0, 95, 4, -1, (6, 30), 14),
    "light-rain": ("rain", 0.8, 87, 5, -1, (2, 10), 8),
    "moderate-rain": ("rain", 2.5, 96, 6, -1, (3, 18), 5),
    "heavy-rain": ("rain", 7, 99, 9, -2, (2, 10), 2),
    "drizzle": ("drizzle", 0.3, 95, 3, 0, (4, 12), 4),
    "mist": ("none", 0, 80, 1, -1, (2, 8), 1.5),
    "fog": ("none", 0, 95, 1, -2, (3, 12), 0.25),
    "light-snow": ("snow", 0.6, 85, 4, -2, (3, 16), 7),
    "moderate-snow": ("snow", 2, 95, 6, -3, (4, 24), 3),
    "heavy-snow": ("snow", 4, 98, 9, -4, (4, 20), 1.2),
    "sleet": ("sleet", 1.5, 96, 6, -1, (2, 8), 3),
    "freezing-rain": ("freezing-rain", 1.3, 98, 5, -1, (2, 8), 3),
    "windy": ("none", 0, 55, 12, -1, (4, 24), 17),
    "thunderstorm": ("rain", 5, 97, 12, -2, (2, 7), 2),
    "heat-wave": ("none", 0, 12, 3, 8, (48, 120), 19),
    "cold-snap": ("none", 0, 30, 7, -9, (36, 96), 20),
    "blizzard": ("snow", 4, 100, 18, -9, (12, 48), 0.15),
    "hailstorm": ("hail", 6, 99, 15, -3, (1, 4), 1.5),
    "severe-thunderstorm": ("rain", 12, 100, 18, -4, (2, 8), 1),
    "dust-storm": ("none", 0, 40, 16, 1, (3, 18), 0.3),
    "sandstorm": ("none", 0, 38, 20, 2, (4, 18), 0.1),
    "prolonged-drought": ("none", 0, 8, 4, 4, (72, 168), 22),
    "tropical-storm": ("rain", 11, 100, 23, -3, (24, 72), 1.1),
    "extreme-rainfall": ("rain", 15, 100, 13, -3, (12, 48), 0.7),
}

MUDFORMS = {"dirt", "clay", "loam", "wetland"}


def clamp(value, low, high):
    return max(low, min(high, value))


def precipitation_chance(inputs, previous=None):
    bounds = inputs["precipitation_mm_per_day"]
    if bounds is None:
        return None
    average = sum(bounds) / 2
    phase = inputs["moisture_season"]
    seasonal = 0.08 if phase == "wet" else -0.07 if phase == "dry" else 0
    prior = 0.12 if previous and previous != "none" else 0
    return clamp(0.05 + average / (average + 7) * 0.7 + seasonal + prior, 0.01, 0.86)


def select_pattern(seed, region, moment, inputs, previous, settings):
    """Choose once per period from locally feasible patterns."""
    rng = Random(f"{seed}|{region}|{moment.absolute_minute}")
    chance = precipitation_chance(inputs, previous)
    bounds = inputs["temperature_c"]
    if chance is None or bounds is None:
        return "unestablished", settings["unestablished_hours"]
    temperature = sum(bounds) / 2
    wet = rng.random() < chance
    climate = inputs["classification"]
    options = []
    if wet:
        if temperature < -2:
            options = ["blizzard"] if chance > 0.30 else []
            ordinary = ["light-snow", "light-snow", "moderate-snow", "heavy-snow"]
        elif temperature <= 1:
            ordinary = ["light-snow", "sleet", "freezing-rain", "drizzle"]
        else:
            ordinary = ["light-rain", "moderate-rain", "light-rain", "drizzle", "heavy-rain"]
            if temperature >= 12:
                ordinary.append("thunderstorm")
                options.extend(("hailstorm", "severe-thunderstorm"))
            if chance >= 0.45:
                options.append("extreme-rainfall")
            if temperature >= 22 and climate in WET_TROPICS and inputs["coastal"]:
                options.append("tropical-storm")
    else:
        ordinary = [*CLEAR_SKIES, "partly-cloudy", "windy"]
        if chance > 0.25 and temperature > -5:
            if inputs["light"] in {"night", "astronomical twilight", "nautical twilight", "civil twilight"}:
                ordinary.extend(("mist", "fog"))
            else:
                ordinary.append("mist")
        if temperature >= 27:
            options.append("heat-wave")
        if temperature <= -8:
            options.append("cold-snap")
        if temperature >= 12 and chance < 0.18 and climate in DRY_CLIMATES:
            options.extend(("dust-storm", "prolonged-drought"))
            if inputs["terrain"] == "sand":
                options.append("sandstorm")
    pattern = rng.choice(options) if options and rng.random() < settings["severe_probability"] else rng.choice(ordinary)
    configured = settings.get("duration_hours", {}).get(pattern, PATTERNS[pattern][5])
    duration = rng.randint(*configured)
    phase = inputs["moisture_season"]
    # Persistent wet and dry regimes modestly lengthen compatible periods.
    if (wet and phase == "wet") or (not wet and phase == "dry"):
        duration = min(configured[1], max(configured[0], round(duration * 1.15)))
    return pattern, duration


def atmosphere(pattern):
    if pattern == "unestablished":
        return dict.fromkeys(("precipitation_type", "precipitation_mm_h", "cloud_percent",
                              "wind_m_s", "gust_m_s", "visibility_km", "storm_severity",
                              "humidity_percent", "wind_direction_degrees", "pressure_hpa"))
    rain, amount, clouds, wind, _, _, visibility = PATTERNS[pattern]
    humidity = 94 if rain != "none" or pattern in {"mist", "fog"} else 28 + clouds * 0.57
    severity = "severe" if pattern in SEVERE else "storm" if pattern == "thunderstorm" else "ordinary"
    return dict(precipitation_type=rain, precipitation_mm_h=amount, cloud_percent=clouds,
                wind_m_s=wind, gust_m_s=round(wind * (1.55 if severity != "ordinary" else 1.3), 2),
                visibility_km=visibility, storm_severity=severity, humidity_percent=round(humidity, 2),
                wind_direction_degrees=None, pressure_hpa=None)


def temperature_at(moment, inputs, record):
    bounds = inputs["temperature_c"]
    if bounds is None or record["pattern"] == "unestablished":
        return None, None
    cloud = record["air"]["cloud_percent"]
    offset = PATTERNS[record["pattern"]][4]
    elapsed = moment.absolute_minute - record["start"]
    if record["previous_pattern"] not in (None, "unestablished") and elapsed < record["blend_minutes"]:
        fraction = clamp(elapsed / record["blend_minutes"], 0, 1)
        previous = record["previous_pattern"]
        offset = (1 - fraction) * PATTERNS[previous][4] + fraction * offset
        cloud = (1 - fraction) * PATTERNS[previous][2] + fraction * cloud

    solar = solar_conditions(moment, inputs["sky"])
    if solar.position is None:
        return None, None
    daylight = solar.daily.daylight_minutes / MINUTES_PER_DAY
    # Shift the existing solar model to approximate afternoon thermal lag.
    lagged = CampaignMoment.from_minutes(max(0, moment.absolute_minute - 2 * HOUR))
    solar_lag = solar_conditions(lagged, inputs["sky"])
    sunrise, sunset = solar.daily.sunrise, solar.daily.sunset
    if sunrise and sunset:
        noon = solar.daily.solar_noon.absolute_minute
        dawn = sunrise.absolute_minute
        peak = min(noon + 2 * HOUR, sunset.absolute_minute)
        phase = (moment.absolute_minute - dawn) % MINUTES_PER_DAY
        peak_phase = peak - dawn
        ramp = phase / peak_phase if phase < peak_phase else (MINUTES_PER_DAY - phase) / (MINUTES_PER_DAY - peak_phase)
        fraction = (1 - cos(pi * clamp(ramp, 0, 1))) / 2
    else:
        # Polar days and nights have no crossings. Elevation supplies a bounded,
        # continuous heating response even when the sun stays below the horizon.
        fraction = clamp((solar_lag.position.elevation + 12) / 55, 0, 1)
    center = sum(bounds) / 2 + offset
    span = (bounds[1] - bounds[0]) * (0.45 + 0.55 * daylight) * (1 - 0.006 * cloud)
    low = clamp(center - span / 2, -100, 75)
    high = clamp(center + span / 2, -100, 75)
    return round(low + (high - low) * fraction, 2), (round(low, 2), round(high, 2))


def apparent_temperature(temperature, air):
    if temperature is None or air["humidity_percent"] is None or air["wind_m_s"] is None:
        return None
    if temperature < 10:
        return round(temperature - 0.37 * air["wind_m_s"], 2)
    return round(temperature + max(0, temperature - 22) * air["humidity_percent"] / 200
                 - 0.14 * air["wind_m_s"], 2)


def ground_step(ground, air, temperature, drainage, hours=1):
    """One elapsed integration interval in water-equivalent millimeters."""
    if air["precipitation_mm_h"] is None:
        # Quantitative accumulation becomes uncertain when the forcing is unknown.
        return dict(UNKNOWN_GROUND)
    if temperature is None:
        return dict(UNKNOWN_GROUND)
    moisture, water, snow, ice, frozen = (ground[key] for key in GROUND_FIELDS)
    precipitation = air["precipitation_mm_h"] * hours
    kind = air["precipitation_type"]
    liquid = precipitation if kind in {"rain", "drizzle"} else precipitation / 2 if kind == "sleet" else 0
    frozen_snow = precipitation if kind in {"snow", "hail"} else precipitation / 2 if kind == "sleet" else 0
    icefall = precipitation if kind == "freezing-rain" else 0
    evapo = max(0.06, 0.07 + 0.018 * temperature + 0.016 * air["wind_m_s"]) * hours if temperature > 0 else 0
    freezing = temperature <= 0
    if snow is not None:
        snow += frozen_snow
        melt = 0 if freezing else min(snow, temperature * 0.23 * hours)
        snow -= melt
        liquid += melt
    elif not freezing:
        liquid = None
    if ice is not None:
        ice += icefall
        melt = 0 if freezing else min(ice, temperature * 0.10 * hours)
        ice -= melt
        if liquid is not None:
            liquid += melt
    elif not freezing:
        liquid = None
    if water is not None:
        frozen_water = min(water, max(0, -temperature) * 0.25 * hours)
        water -= frozen_water
        if ice is not None:
            ice += frozen_water
    elif freezing:
        ice = None
    if moisture is not None and liquid is not None and drainage is not None:
        wet = max(0, moisture + liquid - evapo - (0 if freezing else drainage * 0.55 * hours))
        moisture = min(22, wet)
        if water is not None:
            water = max(0, water + max(0, wet - 22) - (0 if freezing else (drainage * hours + evapo)))
    else:
        moisture = water = None
    if frozen is not None:
        frozen = clamp(frozen + (hours if freezing else -2 * hours), 0, 72)
    return {key: round(value, 6) if value is not None else None
            for key, value in zip(GROUND_FIELDS, (moisture, water, snow, ice, frozen))}


def ground_labels(ground, terrain):
    moisture, water, snow, ice, frozen = (ground[key] for key in GROUND_FIELDS)
    labels = []
    if moisture is not None:
        if moisture >= 19:
            labels.append("waterlogged")
        if moisture >= 13:
            labels.append("wet")
        elif moisture >= 4:
            labels.append("damp")
        else:
            labels.append("dry")
            if terrain in {"sand", "dirt"} and moisture < 1:
                labels.append("dusty")
        if moisture >= 10 and terrain in MUDFORMS and (frozen is None or frozen < 4):
            labels.append("mud")
    if water is not None and water >= 2:
        labels.append("standing-water")
    if snow is not None and snow >= 1:
        labels.append("packed-snow" if snow >= 8 and frozen is not None and frozen >= 16 else "snow-covered")
    if ice is not None and ice >= 0.4:
        labels.append("ice")
    if frozen is not None and frozen >= 4:
        labels.append("frozen-ground")
    return tuple(labels)


def light_view(moment, sky, air):
    illumination = astronomical_illumination(moment, sky)
    moon = lunar_phase(moment)
    cloud, distance = air["cloud_percent"], air["visibility_km"]
    darkness_limit = None if illumination.score is None else 0.15 + 35 * illumination.score ** 0.6
    if cloud is None or darkness_limit is None or distance is None:
        effective = None
    else:
        effective = min(distance, darkness_limit * (1 - 0.55 * cloud / 100))
    return dict(astronomical_light=illumination.light, astronomical_score=illumination.score,
                moon_phase=moon.phase, moon_illumination_percent=moon.illumination_percent,
                moon_obscured=None if cloud is None or illumination.lunar is None else cloud >= 85,
                atmospheric_visibility_km=distance, modeled_unlit_visibility_km=effective,
                uncertainty=illumination.uncertainty)

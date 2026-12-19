"""Read-only solar and lunar projections on the campaign calendar."""
from bisect import bisect_right
from dataclasses import dataclass
from math import acos, asin, atan2, cos, degrees, hypot, isfinite, radians, sin, tau

if __package__:
    from .campaign_calendar import CampaignMoment, DAYS_PER_YEAR, MINUTES_PER_DAY, annual_day
else:
    from campaign_calendar import CampaignMoment, DAYS_PER_YEAR, MINUTES_PER_DAY, annual_day

AXIAL_TILT = radians(23.44)
SUN_HORIZON = -0.833
CIVIL_HORIZON = -6
NAUTICAL_HORIZON = -12
ASTRONOMICAL_HORIZON = -18
LUNAR_HORIZON = 0
# Integer fifths of a campaign minute keep the 29.53-day period exact.
LUNAR_PERIOD = 212_616
PHASES = (
    "new moon", "waxing crescent", "first quarter", "waxing gibbous",
    "full moon", "waning gibbous", "last quarter", "waning crescent",
)
SEASON_REFERENCES = (
    ("spring", "autumn", "equinox", "Thawrise", 20),
    ("summer", "winter", "solstice", "Suncrest", 21),
    ("autumn", "spring", "equinox", "Goldleaf", 22),
    ("winter", "summer", "solstice", "Winterveil", 21),
)
YEAR_MINUTES = DAYS_PER_YEAR * MINUTES_PER_DAY
NOON = MINUTES_PER_DAY // 2
SEASON_MINUTES = tuple(
    (annual_day(month, day) - 1) * MINUTES_PER_DAY + NOON
    for _, _, _, month, day in SEASON_REFERENCES
)


@dataclass(frozen=True)
class Geography:
    """Optional north-positive latitude and east-positive longitude in degrees."""

    latitude: float | None = None
    longitude: float | None = None

    def __post_init__(self):
        for name, limit in (("latitude", 90), ("longitude", 180)):
            value = getattr(self, name)
            if value is not None and (type(value) not in (int, float) or not -limit <= value <= limit):
                raise ValueError(f"invalid {name}")
        if self.longitude == 180:
            object.__setattr__(self, "longitude", -180)

    @property
    def uncertainty(self):
        return tuple(f"missing {name}" for name in ("latitude", "longitude")
                     if getattr(self, name) is None)

    @property
    def noon_offset(self):
        return None if self.longitude is None else NOON - self.longitude * 4


@dataclass(frozen=True)
class SkyPosition:
    elevation: float
    azimuth: float | None


@dataclass(frozen=True)
class HorizonWindow:
    """Time above a threshold during the model day centered on solar noon."""

    status: str
    duration_minutes: float
    half_width_minutes: float


@dataclass(frozen=True)
class SolarDay:
    reference_date: CampaignMoment
    geography: Geography
    daylight: HorizonWindow | None
    civil: HorizonWindow | None
    nautical: HorizonWindow | None
    astronomical: HorizonWindow | None

    def campaign_time(self, offset):
        """Convert a minute offset from reference-date midnight, including rollover."""
        absolute = self.reference_date.absolute_minute + round(offset)
        return CampaignMoment.from_minutes(absolute) if absolute >= 0 else None

    def _crossing(self, window, side):
        noon = self.geography.noon_offset
        if noon is None or window is None or window.status != "crosses":
            return None
        return self.campaign_time(noon + side * window.half_width_minutes)

    @property
    def solar_noon(self):
        noon = self.geography.noon_offset
        return self.campaign_time(noon) if noon is not None else None

    @property
    def sunrise(self):
        return self._crossing(self.daylight, -1)

    @property
    def sunset(self):
        return self._crossing(self.daylight, 1)

    @property
    def dawn(self):
        return self._crossing(self.civil, -1)

    @property
    def dusk(self):
        return self._crossing(self.civil, 1)

    @property
    def daylight_minutes(self):
        return self.daylight.duration_minutes if self.daylight else None

    @property
    def night_minutes(self):
        return MINUTES_PER_DAY - self.daylight_minutes if self.daylight else None

    def twilight_periods(self):
        """Return named bands as half-open intervals of offsets from reference midnight."""
        noon = self.geography.noon_offset
        if noon is None or self.daylight is None:
            return None
        periods = {}
        for name, upper, lower in (
            ("civil", self.daylight, self.civil),
            ("nautical", self.civil, self.nautical),
            ("astronomical", self.nautical, self.astronomical),
        ):
            inner = upper.half_width_minutes
            outer = lower.half_width_minutes
            if inner == outer:
                periods[name] = ()
            elif inner == 0:
                periods[name] = ((noon - outer, noon + outer),)
            else:
                periods[name] = ((noon - outer, noon - inner), (noon + inner, noon + outer))
        return periods


@dataclass(frozen=True)
class SolarConditions:
    position: SkyPosition | None
    light: str | None
    astronomical_season: str | None
    daily: SolarDay

    @property
    def uncertainty(self):
        return self.daily.geography.uncertainty


@dataclass(frozen=True)
class MajorPhase:
    phase: str
    moment: CampaignMoment


@dataclass(frozen=True)
class LunarPhase:
    age_days: float
    phase: str
    illumination_percent: float
    progression: str
    elongation_degrees: float
    next_major_phase: MajorPhase


@dataclass(frozen=True)
class LunarConditions:
    phase: LunarPhase
    position: SkyPosition | None
    above_horizon: bool | None
    visibility: str | None
    uncertainty: tuple[str, ...]


@dataclass(frozen=True)
class LunarDay:
    moonrises: tuple[CampaignMoment, ...]
    moonsets: tuple[CampaignMoment, ...]
    status: str
    uncertainty: tuple[str, ...]


@dataclass(frozen=True)
class AstronomicalIllumination:
    """Dimensionless model contributions and combined score, on a 0–1 scale."""

    solar: float | None
    lunar: float | None
    score: float | None
    light: str | None
    uncertainty: tuple[str, ...]


@dataclass(frozen=True)
class TidalInputs:
    lunar_phase: LunarPhase
    solar_alignment: str
    relative_alignment: float
    lunar_position: SkyPosition | None
    region_id: str | None
    coastal_parameters: tuple[tuple[str, float], ...]
    uncertainty: tuple[str, ...]


def _solar_longitude(year_minute):
    # Supply the previous winter and next spring across the year boundary.
    anchors = (SEASON_MINUTES[-1] - YEAR_MINUTES, *SEASON_MINUTES, SEASON_MINUTES[0] + YEAR_MINUTES)
    before = bisect_right(anchors, year_minute) - 1
    elapsed = (year_minute - anchors[before]) / (anchors[before + 1] - anchors[before])
    return (before - 1 + elapsed) * tau / 4


def _equatorial(longitude):
    return atan2(cos(AXIAL_TILT) * sin(longitude), cos(longitude)), asin(sin(AXIAL_TILT) * sin(longitude))


def _position(latitude, declination, hour_angle):
    lat = radians(latitude)
    east = -cos(declination) * sin(hour_angle)
    north = cos(lat) * sin(declination) - sin(lat) * cos(declination) * cos(hour_angle)
    up = sin(lat) * sin(declination) + cos(lat) * cos(declination) * cos(hour_angle)
    azimuth = None
    if abs(latitude) < 90 and hypot(east, north) > 1e-12:
        azimuth = degrees(atan2(east, north)) % 360
    return SkyPosition(degrees(asin(max(-1, min(1, up)))), azimuth)


def _hour_angle(minute, geography):
    return tau * (minute % MINUTES_PER_DAY - geography.noon_offset) / MINUTES_PER_DAY


def _window(latitude, declination, elevation):
    lat = radians(latitude)
    center = sin(lat) * sin(declination)
    amplitude = cos(lat) * cos(declination)
    threshold = sin(radians(elevation))
    if center - amplitude >= threshold - 1e-12:
        return HorizonWindow("always_above", MINUTES_PER_DAY, NOON)
    if center + amplitude <= threshold + 1e-12:
        return HorizonWindow("always_below", 0, 0)
    half_width = acos((threshold - center) / amplitude) * MINUTES_PER_DAY / tau
    return HorizonWindow("crosses", half_width * 2, half_width)


def solar_day(moment, geography=Geography()):
    """Give crossing times and day lengths for the transit nearest reference noon."""
    date = CampaignMoment(moment.year, moment.annual_day)
    if geography.latitude is None:
        return SolarDay(date, geography, None, None, None, None)
    noon = geography.noon_offset if geography.longitude is not None else NOON
    year_minute = ((moment.annual_day - 1) * MINUTES_PER_DAY + noon) % YEAR_MINUTES
    _, declination = _equatorial(_solar_longitude(year_minute))
    thresholds = (SUN_HORIZON, CIVIL_HORIZON, NAUTICAL_HORIZON, ASTRONOMICAL_HORIZON)
    windows = [_window(geography.latitude, declination, threshold) for threshold in thresholds]
    return SolarDay(date, geography, *windows)


def _light(elevation):
    if elevation >= SUN_HORIZON:
        return "daylight"
    if elevation >= CIVIL_HORIZON:
        return "civil twilight"
    if elevation >= NAUTICAL_HORIZON:
        return "nautical twilight"
    if elevation >= ASTRONOMICAL_HORIZON:
        return "astronomical twilight"
    return "night"


def _solar_position(minute, geography):
    _, declination = _equatorial(_solar_longitude(minute % YEAR_MINUTES))
    return _position(geography.latitude, declination, _hour_angle(minute, geography))


def solar_conditions(moment, geography=Geography()):
    minute = moment.absolute_minute
    position = None if geography.uncertainty else _solar_position(minute, geography)
    season = None
    if geography.latitude:
        index = bisect_right(SEASON_MINUTES, minute % YEAR_MINUTES) - 1
        season = SEASON_REFERENCES[index][0 if geography.latitude > 0 else 1]
    return SolarConditions(position, _light(position.elevation) if position else None, season,
                           solar_day(moment, geography))


def _lunar_units(minute):
    return minute * 5 % LUNAR_PERIOD


def lunar_phase(moment):
    """Project the primary moon's cycle and its next strictly future major phase."""
    minute = moment.absolute_minute
    age = _lunar_units(minute)
    angle = tau * age / LUNAR_PERIOD
    quarter = LUNAR_PERIOD // 4
    next_index = age // quarter + 1
    offset = (next_index * quarter - age + 4) // 5
    next_phase = MajorPhase(PHASES[(next_index * 2) % 8], moment.add(minutes=offset))
    phase = PHASES[((age * 16 + LUNAR_PERIOD) // (2 * LUNAR_PERIOD)) % 8]
    progression = "new" if age == 0 else "full" if age == 2 * quarter else (
        "waxing" if age < 2 * quarter else "waning"
    )
    return LunarPhase(age / (5 * MINUTES_PER_DAY), phase, (1 - cos(angle)) * 50,
                      progression, degrees(angle), next_phase)


def _lunar_position(minute, geography):
    longitude = _solar_longitude(minute % YEAR_MINUTES)
    elongation = tau * _lunar_units(minute) / LUNAR_PERIOD
    sun_ra, _ = _equatorial(longitude)
    moon_ra, moon_dec = _equatorial(longitude + elongation)
    return _position(geography.latitude, moon_dec, _hour_angle(minute, geography) + sun_ra - moon_ra)


def lunar_conditions(moment, geography=Geography()):
    phase = lunar_phase(moment)
    if geography.uncertainty:
        return LunarConditions(phase, None, None, None, geography.uncertainty)
    minute = moment.absolute_minute
    position = _lunar_position(minute, geography)
    above = position.elevation >= LUNAR_HORIZON
    if not above:
        visibility = "below horizon"
    elif phase.illumination_percent < 1:
        visibility = "near new moon"
    elif _solar_position(minute, geography).elevation >= SUN_HORIZON:
        visibility = "daylight sky"
    else:
        visibility = "potentially visible"
    return LunarConditions(phase, position, above, visibility, ())


def lunar_day(moment, geography=Geography()):
    """Sample crossings in the reference clock date at campaign-minute resolution."""
    if geography.uncertainty:
        return LunarDay((), (), "unknown", geography.uncertainty)
    start = moment.absolute_day * MINUTES_PER_DAY
    above = None if start == 0 else _lunar_position(start - 1, geography).elevation >= LUNAR_HORIZON
    rises, sets = [], []
    for minute in range(start, start + MINUTES_PER_DAY):
        current = _lunar_position(minute, geography).elevation >= LUNAR_HORIZON
        if above is not None and current != above:
            (rises if current else sets).append(CampaignMoment.from_minutes(minute))
        above = current
    status = "crosses" if rises or sets else "always_above" if above else "always_below"
    return LunarDay(tuple(rises), tuple(sets), status, ())


def astronomical_illumination(moment, geography=Geography()):
    if geography.uncertainty:
        return AstronomicalIllumination(None, None, None, None, geography.uncertainty)
    minute = moment.absolute_minute
    sun = _solar_position(minute, geography)
    moon = _lunar_position(minute, geography)
    fraction = lunar_phase(moment).illumination_percent / 100
    twilight = max(0, min(1, (sun.elevation - ASTRONOMICAL_HORIZON)
                           / (SUN_HORIZON - ASTRONOMICAL_HORIZON)))
    solar = twilight ** 3
    lunar = 0.1 * fraction * max(0, sin(radians(moon.elevation)))
    return AstronomicalIllumination(solar, lunar, max(solar, lunar), _light(sun.elevation), ())


def tidal_inputs(moment, geography=Geography(), *, region_id=None, coastal_parameters=None):
    """Forward optional regional model inputs alongside astronomical context."""
    parameters = (coastal_parameters or {}).items()
    if any(not isinstance(name, str) or type(value) not in (int, float) or not isfinite(value)
           for name, value in parameters):
        raise ValueError("coastal parameters need string names and finite numbers")
    moon = lunar_conditions(moment, geography)
    alignment = abs(cos(radians(moon.phase.elongation_degrees)))
    mode = "near syzygy" if alignment >= 0.9 else "near quadrature" if alignment <= 0.1 else "intermediate"
    return TidalInputs(moon.phase, mode, alignment, moon.position, region_id, tuple(sorted(parameters)), moon.uncertainty)

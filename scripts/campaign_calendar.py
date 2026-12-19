"""Pure arithmetic on the campaign's normalized 365-day clock."""
from bisect import bisect_left
from dataclasses import dataclass
from itertools import accumulate
import re

MONTHS = (
    ("Frostdeep", 31), ("Snowwane", 28), ("Thawrise", 31), ("Rainbloom", 30),
    ("Greenwake", 31), ("Suncrest", 30), ("Highsun", 31), ("Emberwane", 31),
    ("Goldleaf", 30), ("Harvestfall", 31), ("Mistfall", 30), ("Winterveil", 31),
)
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTH_ENDS = tuple(accumulate(length for _, length in MONTHS))
MONTH_NAMES = tuple(name for name, _ in MONTHS)
DAYS_PER_YEAR = MONTH_ENDS[-1]
MINUTES_PER_DAY = 24 * 60


def integer(value, name, minimum=None, maximum=None):
    if (type(value) is not int or (minimum is not None and value < minimum)
            or (maximum is not None and value > maximum)):
        raise ValueError(f"invalid {name}")
    return value


def month_number(month):
    """Accept a canonical name or a one-based numeric month."""
    if isinstance(month, str) and month in MONTH_NAMES:
        return MONTH_NAMES.index(month) + 1
    return integer(month, "month", 1, len(MONTHS))


def month_day(annual_day):
    integer(annual_day, "annual day", 1, DAYS_PER_YEAR)
    index = bisect_left(MONTH_ENDS, annual_day)
    return index + 1, annual_day - (MONTH_ENDS[index - 1] if index else 0)


def annual_day(month, day):
    number = month_number(month)
    integer(day, "day of month", 1, MONTHS[number - 1][1])
    return (MONTH_ENDS[number - 2] if number > 1 else 0) + day


@dataclass(frozen=True, order=True)
class CampaignMoment:
    year: int
    annual_day: int
    hour: int = 0
    minute: int = 0

    def __post_init__(self):
        integer(self.year, "year", 1)
        integer(self.annual_day, "annual day", 1, DAYS_PER_YEAR)
        integer(self.hour, "hour", 0, 23)
        integer(self.minute, "minute", 0, 59)

    @classmethod
    def from_month(cls, year, month, day, hour=0, minute=0):
        return cls(year, annual_day(month, day), hour, minute)

    @classmethod
    def from_stamp(cls, stamp):
        time = stamp["time"]
        if not isinstance(time, str) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}", time):
            raise ValueError("invalid time")
        return cls(stamp["year"], stamp["day"], *map(int, time.split(":")))

    @classmethod
    def from_minutes(cls, minutes):
        days, minute = divmod(integer(minutes, "absolute minute", 0), MINUTES_PER_DAY)
        year, day = divmod(days, DAYS_PER_YEAR)
        return cls(year + 1, day + 1, *divmod(minute, 60))

    @property
    def absolute_day(self):
        return (self.year - 1) * DAYS_PER_YEAR + self.annual_day - 1

    @property
    def absolute_minute(self):
        return self.absolute_day * MINUTES_PER_DAY + 60 * self.hour + self.minute

    @property
    def weekday(self):
        return WEEKDAYS[self.absolute_day % len(WEEKDAYS)]

    def stamp(self):
        return dict(year=self.year, day=self.annual_day, time=f"{self.hour:02}:{self.minute:02}")

    def add(self, *, minutes=0, hours=0, days=0, weeks=0, months=0, years=0):
        """Shift months and years together, then apply fixed-length units."""
        shift = integer(months, "month offset") + len(MONTHS) * integer(years, "year offset")
        base = self
        if shift:
            month, day = month_day(self.annual_day)
            year, index = divmod((self.year - 1) * len(MONTHS) + month - 1 + shift, len(MONTHS))
            base = self.from_month(year + 1, index + 1, min(day, MONTHS[index][1]), self.hour, self.minute)
        offset = (integer(minutes, "minute offset") + 60 * integer(hours, "hour offset")
                  + MINUTES_PER_DAY * (integer(days, "day offset") + len(WEEKDAYS) * integer(weeks, "week offset")))
        return self.from_minutes(base.absolute_minute + offset)

    def minutes_until(self, other):
        return other.absolute_minute - self.absolute_minute

    def days_until(self, other):
        """Count signed calendar date boundaries, independent of time of day."""
        return other.absolute_day - self.absolute_day

    def format_date(self):
        month, day = month_day(self.annual_day)
        return f"{MONTH_NAMES[month - 1]} {day}, Year {self.year}"

    def format_time(self):
        suffix = "AM" if self.hour < 12 else "PM"
        return f"{self.hour % 12 or 12}:{self.minute:02} {suffix}"


def validate_range(start, end):
    """Validate a half-open campaign interval. Equal endpoints give an empty range."""
    if not isinstance(start, CampaignMoment) or not isinstance(end, CampaignMoment) or end < start:
        raise ValueError("invalid calendar range")


def checkpoint_view(checkpoint):
    """Derive display fields from a normalized checkpoint with a known time."""
    match = re.fullmatch(r"Year ([0-9]+) Day ([0-9]+)", checkpoint["date"])
    if match is None or checkpoint["time"] is None:
        return None
    year, day = map(int, match.groups())
    # Some archived labels use an unrolled day count (for example, Day 382).
    if year < 1 or not 1 <= day <= DAYS_PER_YEAR:
        return None
    moment = CampaignMoment.from_stamp(dict(year=year, day=day, time=checkpoint["time"]))
    month, day_of_month = month_day(day)
    return dict(year=year, annual_day=day, month=month, month_name=MONTH_NAMES[month - 1],
                day_of_month=day_of_month, weekday=moment.weekday, date_label=moment.format_date(),
                time_label=moment.format_time())

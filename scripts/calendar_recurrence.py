"""Bounded, caller-owned recurrence queries over the campaign calendar."""
from dataclasses import dataclass

if __package__:
    from .campaign_calendar import CampaignMoment, MONTHS, WEEKDAYS, MINUTES_PER_DAY, integer, month_day, validate_range
else:
    from campaign_calendar import CampaignMoment, MONTHS, WEEKDAYS, MINUTES_PER_DAY, integer, month_day, validate_range


@dataclass(frozen=True)
class Occurrence:
    start: CampaignMoment
    end: CampaignMoment
    preparation_deadline: CampaignMoment


@dataclass(frozen=True)
class DateRule:
    kind: str
    anchor: CampaignMoment
    weekday: str | None = None
    ordinal: int | None = None
    interval_minutes: int | None = None
    duration_days: int = 1
    preparation_days: int = 0

    def __post_init__(self):
        if self.kind not in ("once", "annual", "monthly", "weekly", "nth-weekday", "interval"):
            raise ValueError("invalid recurrence kind")
        if not isinstance(self.anchor, CampaignMoment):
            raise ValueError("recurrence needs a campaign anchor")
        integer(self.duration_days, "duration in days", 1)
        integer(self.preparation_days, "preparation in days", 0)
        if self.preparation_days > self.anchor.absolute_day:
            raise ValueError("preparation may precede the calendar epoch")
        if self.kind == "nth-weekday":
            if self.weekday not in WEEKDAYS or type(self.ordinal) is not int or self.ordinal not in (1, 2, 3, 4, -1):
                raise ValueError("nth weekday requires a weekday and an ordinal")
        elif self.weekday is not None or self.ordinal is not None:
            raise ValueError("weekday and ordinal require an nth-weekday rule")
        if self.kind == "interval":
            integer(self.interval_minutes, "recurrence interval", 1)
        elif self.interval_minutes is not None:
            raise ValueError("interval minutes require an interval rule")

    def _monthly_start(self, year, month):
        length = MONTHS[month - 1][1]
        anchor = self.anchor
        if self.kind == "nth-weekday":
            weekday = WEEKDAYS.index(self.weekday)
            if self.ordinal == -1:
                pivot = CampaignMoment.from_month(year, month, length)
                day = length - (pivot.absolute_day - weekday) % len(WEEKDAYS)
            else:
                pivot = CampaignMoment.from_month(year, month, 1)
                day = 1 + (weekday - pivot.absolute_day) % len(WEEKDAYS) + (self.ordinal - 1) * len(WEEKDAYS)
        else:
            day = min(month_day(anchor.annual_day)[1], length)
        return CampaignMoment.from_month(year, month, day, anchor.hour, anchor.minute)

    def _starts(self, start, end):
        if self.kind == "once":
            yield self.anchor
        elif self.kind in ("weekly", "interval"):
            interval = len(WEEKDAYS) * MINUTES_PER_DAY if self.kind == "weekly" else self.interval_minutes
            base = self.anchor.absolute_minute
            first = base + ((start.absolute_minute - base + interval - 1) // interval) * interval
            for minute in range(first, end.absolute_minute, interval):
                yield CampaignMoment.from_minutes(minute)
        else:
            months = len(MONTHS)
            if self.kind == "annual":
                month, _ = month_day(self.anchor.annual_day)
                for year in range(start.year, end.year + 1):
                    yield self._monthly_start(year, month)
            else:
                first = (start.year - 1) * months + month_day(start.annual_day)[0] - 1
                last = (end.year - 1) * months + month_day(end.annual_day)[0] - 1
                for index in range(first, last + 1):
                    year, month = divmod(index, months)
                    yield self._monthly_start(year + 1, month + 1)

    def occurrences(self, start, end):
        """Yield occurrences starting in [start, end), at or after the anchor."""
        validate_range(start, end)
        start = max(start, self.anchor)
        if start >= end:
            return
        for moment in self._starts(start, end):
            if start <= moment < end:
                yield Occurrence(moment, moment.add(days=self.duration_days),
                                 moment.add(days=-self.preparation_days))

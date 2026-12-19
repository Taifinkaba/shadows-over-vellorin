# Living Calendar Foundation

The [campaign checkpoint](../state/checkpoint.json) owns the current year, annual day and time. The calendar derives month, day of month and weekday from those fields. It stores no current date, makes no changes to the checkpoint, and leaves event status, elapsed play time and payments with their existing owners.

## Calendar and weekday epoch

A year has 365 days, a week has seven days, and a day has 24 hours of 60 minutes. There are no leap days or daylight-saving adjustments.

| Month | Days | Annual days |
|---|---:|---|
| Frostdeep | 31 | 1–31 |
| Snowwane | 28 | 32–59 |
| Thawrise | 31 | 60–90 |
| Rainbloom | 30 | 91–120 |
| Greenwake | 31 | 121–151 |
| Suncrest | 30 | 152–181 |
| Highsun | 31 | 182–212 |
| Emberwane | 31 | 213–243 |
| Goldleaf | 30 | 244–273 |
| Harvestfall | 31 | 274–304 |
| Mistfall | 30 | 305–334 |
| Winterveil | 31 | 335–365 |

No reviewed source established a weekday epoch. The new convention sets Year 1, Day 1 to Monday. The sequence is Monday, Tuesday, Wednesday, Thursday, Friday, Saturday and Sunday. It continues across month and year boundaries. Computed weekdays on earlier dates are calendar projections.

Historical labels retain their original meaning. For example, the old Year 848 Suncrest 61 label corresponds to normalized Annual Day 181, which the new month scheme formats as Suncrest 30. Follow the [legacy reconciliation](../changes/chronicles/calendar-365-day-reconciliation.md) for historical normalization. See [regional climate and seasons](regional-climate.md) for the separate meteorological reference and verified regional inputs.

## Schema and date arithmetic

[CampaignMoment](../scripts/campaign_calendar.py) is a frozen, ordered value with four integer fields. `year` starts at 1, `annual_day` runs from 1 through 365, `hour` runs from 0 through 23, and `minute` runs from 0 through 59. The existing activity and travel wire format is `{"year": 862, "day": 277, "time": "16:30"}`, where `day` means annual day. Absolute day and minute are zero-based at Year 1, Day 1, 00:00.

Convert with `month_day(annual_day)` and `annual_day(month, day)`. Month input accepts the exact name or its one-based number. Use `from_month` or `from_stamp` to construct a moment. Compare moments directly, and use `validate_range(start, end)` for an ordered half-open interval.

Use signed values in `add(minutes=…, hours=…, days=…, weeks=…, months=…, years=…)`. The function combines the month and year offsets, clamps the day to the last valid day of the destination month, then applies the fixed-length offsets. For example, Frostdeep 31 plus one month becomes Snowwane 28. Each call clamps independently. A query for monthly recurrence always uses the original anchor day, so a shorter month does not shift the rest of the schedule. Moving before the epoch raises `ValueError`.

`minutes_until(target)` returns an exact signed duration. `days_until(target)` returns the signed difference in annual dates across the absolute day scale, independent of time of day. Midnight between Days 277 and 278 counts as one date boundary even if only a minute elapses. `format_date()` and `format_time()` produce display labels.

`checkpoint_view` returns fields `year`, `annual_day`, `month` (numeric), `month_name`, `day_of_month`, `weekday`, `date_label` and `time_label` for a normalized checkpoint with a known time. A legacy label without a normalized annual date or a checkpoint with unknown time yields no derived view. This includes archived unrolled dates such as Year 848 Day 382. GM startup, the calendar topic in campaign context, and the read-only dashboard use this same projection. The dashboard retains its original calendar evidence. Agency's `tick` and travel's `stamp` preserve their established formats and share the same absolute-minute conversion.

## Recurrence rules

[DateRule](../scripts/calendar_recurrence.py) accepts a kind and a campaign moment as its anchor. The anchor sets the earliest start and supplies the time of day for calendar rules. Call `occurrences(start, end)` to retrieve starts in the supplied half-open interval. The result is generated on demand, even when the interval includes future dates.

| Kind | Meaning |
|---|---|
| `once` | Start exactly at the anchor. |
| `annual` | Repeat at the anchor month and day. |
| `monthly` | Repeat on the anchor day, clamped in shorter months. |
| `weekly` | Repeat on the anchor weekday and time every seven days. |
| `nth-weekday` | Provide a weekday and ordinal 1, 2, 3, 4 or −1 (last) in every month. |
| `interval` | Repeat on the anchor’s grid using a positive `interval_minutes`. |

Each occurrence provides a start, an exclusive end using `duration_days` (default one), and a preparation deadline `preparation_days` before its start (default zero). Both offsets cross month or year boundaries. Query windows select by start time. To look for an event that started earlier but is still active, include the earlier start in the window and check its end. Validation rejects contradictory parameters, invalid intervals and preparation offsets that may predate the epoch.

```python
from scripts.campaign_calendar import CampaignMoment
from scripts.calendar_recurrence import DateRule

checkpoint = CampaignMoment(862, 277, 16, 30)
assert checkpoint.format_date() == "Harvestfall 4, Year 862"
assert checkpoint.format_time() == "4:30 PM"

anchor = CampaignMoment.from_month(862, "Harvestfall", 1, 9)
rule = DateRule("nth-weekday", anchor, weekday="Monday", ordinal=4, preparation_days=2)
for item in rule.occurrences(anchor, anchor.add(months=2)):
    print(item.start.format_date(), item.preparation_deadline.format_date())
```

## Current checkpoint and schedule compatibility

Session IV ended on Harvestfall 4, Year 862, Annual Day 277 at 4:30 PM on the southern trade road, returning caravan. Annual Days 280 and 281 convert to Harvestfall 7 and 8. The festival delivery and opening targets remain Annual Days 359 and 361, or Winterveil 25 and 27. Annual Day 365, the closing date supplied for compatibility, is Winterveil 31. The Session IV register keeps the festival targets unconfirmed and retains its existing reporting and settlement qualifiers. Conversion establishes only a date label. [Session IV register](../state/session4.json)

## Interfaces for later stages

- **Regional climate and seasons.** Consume the moment’s year and annual day with region data through the [regional climate query](regional-climate.md).
- **Solar and lunar cycles.** Consume the moment and established geographic inputs. Keep astronomical results derived.
- **Persistent weather and exposure.** Compare elapsed minutes between evidenced timestamps. Keep observations and exposure records with their owners.
- **Holidays and cultural calendars.** Supply culture-specific rules and status. Query occurrences within the period of interest.
- **Economy, ecology and everyday life.** Use recurrence windows and preparation deadlines for planning. Apply actual outcomes through the existing event and owner rules.
- **Campaign UI.** Use existing read-only context and dashboard projections. Add future environmental details when their owners can supply them.

## Historical rollover and checkpoint notes

Player-approved rule: **365 days in each year**, valid annual day numbers 1–365. Normalize a positive annual day D by advancing `floor((D-1)/365)` years and using `((D-1) % 365) + 1` as the annual day. The next day after Day 365 is the following year's Day 1.

For Year 848 historical Suncrest records only, the repository explicitly documents **annual Day = Suncrest day + 120**. This does **not** establish the calendar's complete season boundaries. Avoid output like `Suncrest 1135`, do not assign a new season name without evidence, and show `Year Y, Day N` when normalized.

Preserve literal historical dates in archived chronicles and past checkpoint source evidence. Their derived normalized annotations do not rewrite past events or certify intervening travel or time passage. Conflicting legacy dates must be reconciled separately.

Mental or simulated time does not advance outside time. Repository maintenance does not advance campaign time.

The prior *chat-played* label Year 848, Suncrest 1135 gives annual day 1255 => **Year 851, Day 160, 7:00 PM** (Theron's Estate), subject to the documented +120 offset and unverified full seasonal calendar. The original calendar reconciliation corrected the display during active play. The [later END SESSION chronicle](../changes/chronicles/year851-day160-end-session.md) records adoption of the played close.

See [reconciliation](../changes/chronicles/calendar-365-day-reconciliation.md) and [active-play calendar note](../state/active-play-calendar-note.md).

The [next played session](../changes/chronicles/year852-day1-end-session.md) includes the Day 326 observatory feast and the Day 365 year-end festival. Year 851 Day 365 rolled over at midnight to **Year 852 Day 1, 12:00 AM**. Intermediate dates, travel intervals and seasonal labels remain unverified.

The [Year 852 close](../changes/chronicles/year852-day365-end-session.md) ended on Day 365 at Ashvale Estate. The next playable date is Year 853 Day 1. The close and next playable date have no verified clock time.

The Westbridge endpoint is **Year 853 Day 52, 8:00 PM**, paused. Earlier reconstructed travel intervals and the shared Day 50 transition are documented in the [chronicle](../changes/chronicles/year853-day52.md). No seasonal label is established for this date.

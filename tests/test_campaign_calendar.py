"""Synthetic calendar rules and compatibility with the authoritative checkpoint."""
from pathlib import Path
import unittest

from scripts.agency import tick
from scripts.calendar_recurrence import DateRule
from scripts.campaign_calendar import (
    CampaignMoment as Moment, MONTHS, WEEKDAYS, annual_day, checkpoint_view, month_day, validate_range,
)
from scripts.campaign_context import build_context
from scripts.gm_dashboard import build_dashboard, verify_view
from scripts.living_travel import estimate, stamp
from scripts.session_bridge import startup
from scripts.validate import read_json

ROOT = Path(__file__).resolve().parents[1]


class CalendarTests(unittest.TestCase):
    def test_every_annual_day_and_month_boundary(self):
        offset = 0
        for month, (name, length) in enumerate(MONTHS, 1):
            for day in range(1, length + 1):
                with self.subTest(month=name, day=day):
                    day_number = offset + day
                    self.assertEqual(month_day(day_number), (month, day))
                    self.assertEqual(annual_day(name, day), day_number)
                    self.assertEqual(annual_day(month, day), day_number)
            offset += length
        self.assertEqual(offset, 365)
        self.assertEqual(annual_day("Snowwane", 28), 59)

    def test_invalid_calendar_inputs(self):
        for month, day in (("Snowwane", 29), ("January", 1), (0, 1), (13, 1), (True, 1), ("Suncrest", 0)):
            with self.subTest(month=month, day=day), self.assertRaises(ValueError):
                annual_day(month, day)
        for values in ((0, 1), (True, 1), (-1, 1), (1, 0), (1, 366), (1, 1, 24), (1, 1, 0, 60)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                Moment(*values)
        for clock in ("3:00", "24:00", "17:60", "15:2", None):
            with self.subTest(clock=clock), self.assertRaises(ValueError):
                Moment.from_stamp(dict(year=1, day=1, time=clock))
        with self.assertRaises(ValueError):
            Moment(1, 1).add(minutes=-1)
        with self.assertRaises(ValueError):
            validate_range(Moment(2, 1), Moment(1, 365))

    def test_rollover_and_signed_elapsed_arithmetic(self):
        self.assertEqual(Moment(4, 44, 23, 59).add(minutes=1), Moment(4, 45))
        self.assertEqual(Moment(4, 59, 22).add(hours=2), Moment.from_month(4, "Thawrise", 1))
        self.assertEqual(Moment(4, 365, 23, 59).add(minutes=1), Moment(5, 1))
        self.assertEqual(Moment(5, 1).add(hours=-1), Moment(4, 365, 23))
        start = Moment(9, 1, 11)
        end = start.add(years=3, weeks=2, days=-1, minutes=17)
        self.assertEqual(end, Moment(12, 14, 11, 17))
        self.assertGreater(end, start)
        duration = (3 * 365 + 13) * 1440 + 17
        self.assertEqual(start.minutes_until(end), duration)
        self.assertEqual(end.minutes_until(start), -duration)
        self.assertEqual(start.days_until(end), 1108)
        self.assertEqual(end.days_until(start), -1108)
        self.assertEqual(Moment.from_minutes(end.absolute_minute), end)
        self.assertEqual(Moment(1, 1).absolute_minute, 0)

    def test_month_end_clamping_and_formatting(self):
        start = Moment.from_month(862, "Frostdeep", 31, 16, 30)
        self.assertEqual(start.add(months=1), Moment.from_month(862, "Snowwane", 28, 16, 30))
        self.assertEqual(start.add(months=1, days=1), Moment(862, 60, 16, 30))
        self.assertEqual(start.add(months=-1), Moment(861, 365, 16, 30))
        self.assertEqual(start.add(months=13), start.add(years=1, months=1))
        self.assertEqual(Moment(862, 277, 16, 30).format_date(), "Harvestfall 4, Year 862")
        self.assertEqual(Moment(862, 277, 16, 30).format_time(), "4:30 PM")
        self.assertEqual(Moment(862, 277).format_time(), "12:00 AM")

    def test_weekdays_are_continuous_through_months_and_years(self):
        epoch = Moment(1, 1)
        self.assertEqual(tuple(epoch.add(days=i).weekday for i in range(7)), WEEKDAYS)
        self.assertEqual(Moment(2, 1).weekday, "Tuesday")
        for start in (Moment(1, 31), Moment(2, 59), Moment(2, 365), Moment(862, 277)):
            with self.subTest(start=start):
                end = start.add(days=1)
                self.assertEqual(end.weekday, WEEKDAYS[(WEEKDAYS.index(start.weekday) + 1) % 7])
                self.assertEqual(start.add(years=5).weekday, WEEKDAYS[(WEEKDAYS.index(start.weekday) + 5) % 7])
                self.assertEqual(Moment.from_stamp(start.stamp()).weekday, start.weekday)


class RecurrenceTests(unittest.TestCase):
    def starts(self, rule, start, end):
        return [row.start for row in rule.occurrences(start, end)]

    def test_fixed_annual_monthly_and_weekly_rules(self):
        anchor = Moment(1, 31, 8)
        self.assertEqual(self.starts(DateRule("annual", anchor), Moment(2, 1), Moment(4, 1)),
                         [Moment(2, 31, 8), Moment(3, 31, 8)])
        self.assertEqual(self.starts(DateRule("monthly", anchor), Moment(1, 1), Moment(1, 92)),
                         [anchor, Moment(1, 59, 8), Moment(1, 90, 8)])
        self.assertEqual(self.starts(DateRule("weekly", anchor), Moment(1, 32), Moment(1, 46)),
                         [Moment(1, 38, 8), Moment(1, 45, 8)])

    def test_first_second_third_fourth_and_last_weekday(self):
        anchor = Moment(1, 1, 17)
        for ordinal, expected in ((1, 1), (2, 8), (3, 15), (4, 22), (-1, 29)):
            with self.subTest(ordinal=ordinal):
                rule = DateRule("nth-weekday", anchor, weekday="Monday", ordinal=ordinal)
                self.assertEqual(self.starts(rule, Moment(1, 1), Moment(1, 32)), [Moment(1, expected, 17)])
        # Under the continuous epoch, the last Monday of Snowwane is Day 57.
        last = DateRule("nth-weekday", anchor, weekday="Monday", ordinal=-1)
        self.assertEqual(self.starts(last, Moment(1, 32), Moment(1, 60)), [Moment(1, 57, 17)])

    def test_preparation_and_multiday_events_cross_boundaries(self):
        for anchor, end in ((Moment(3, 31, 10), Moment(3, 33, 10)),
                            (Moment(3, 365, 10), Moment(4, 2, 10))):
            with self.subTest(anchor=anchor):
                rule = DateRule("once", anchor, duration_days=2, preparation_days=3)
                row, = rule.occurrences(anchor, anchor.add(minutes=1))
                self.assertEqual(row.end, end)
                self.assertEqual(row.preparation_deadline, anchor.add(days=-3))
                self.assertEqual(list(rule.occurrences(anchor.add(minutes=-1), anchor)), [])
                self.assertEqual(list(rule.occurrences(anchor, anchor)), [])

    def test_interval_stays_aligned_at_year_boundary(self):
        anchor = Moment(1, 365, 23, 50)
        rule = DateRule("interval", anchor, interval_minutes=15)
        self.assertEqual(self.starts(rule, Moment(2, 1), Moment(2, 1, 0, 35)),
                         [Moment(2, 1, 0, 5), Moment(2, 1, 0, 20)])

    def test_missing_or_invalid_rule_fields(self):
        for kind, options in (
            ("", {}), ("daily", {}), ("nth-weekday", {}),
            ("nth-weekday", {"weekday": "Monday", "ordinal": 5}),
            ("nth-weekday", {"weekday": "Moonday", "ordinal": 1}),
            ("interval", {}), ("interval", {"interval_minutes": 0}),
            ("once", {"interval_minutes": 60}), ("annual", {"duration_days": 0}),
            ("monthly", {"weekday": "Monday"}), ("once", {"preparation_days": 2}),
        ):
            with self.subTest(kind=kind, options=options), self.assertRaises(ValueError):
                DateRule(kind, Moment(1, 1), **options)
        with self.assertRaises(ValueError):
            DateRule("once", None)


class CalendarIntegrationTests(unittest.TestCase):
    def test_existing_schedule_consumers_share_absolute_time(self):
        origin = dict(year=862, day=365, time="23:50")
        self.assertEqual(tick(origin), Moment(862, 365, 23, 50).absolute_minute)
        self.assertEqual(stamp(tick(origin)), origin)
        self.assertEqual(estimate(origin, [("transfer", 20, "fixture")]), dict(year=863, day=1, time="00:10"))
        self.assertIsNone(tick(dict(origin, time=None)))

    def test_existing_deadlines_convert_without_changing_status(self):
        register = {row["id"]: row for row in read_json(ROOT / "state/session4.json")["register"]}
        northern = register["operation-northern-veil"]
        self.assertIn("Financial settlement scheduled Day 280.", northern["record"])
        self.assertIn("Prior's attendance unconfirmed.", northern["record"])
        oswin = register["oswin-senior-wagon-driver"]
        festival = register["grand-festival"]["record"]
        self.assertEqual(oswin["start_day"], 281)
        self.assertEqual(festival["target_days"], [359, 361])
        self.assertFalse(festival["confirmed"])
        dates = {277: "Harvestfall 4", 280: "Harvestfall 7", 281: "Harvestfall 8",
                 359: "Winterveil 25", 361: "Winterveil 27", 365: "Winterveil 31"}
        current = Moment(862, 277, 16, 30)
        for day, label in dates.items():
            with self.subTest(day=day):
                self.assertEqual(Moment(862, day).format_date(), f"{label}, Year 862")
        self.assertEqual([current.days_until(Moment(862, day)) for day in festival["target_days"]],
                         festival["days_remaining"])

    def test_checkpoint_projections_are_repeatable_and_read_only(self):
        paths = [ROOT / path for path in (
            "state/checkpoint.json", "state/session4.json", "state/finance-ledger.json",
            "state/progression/day277-migration.json", "state/events/registry.json",
        )]
        before = [p.read_bytes() for p in paths]
        checkpoint = read_json(paths[0])
        scene = build_context(ROOT, "duskiel", ("calendar",))
        derived = scene["calendar"]
        self.assertEqual(scene, build_context(ROOT, "duskiel", ("calendar",)))
        self.assertEqual(scene["scene"]["date"], checkpoint["date"])
        self.assertEqual(derived["annual_day"], checkpoint["calendar"]["annual_day"])
        self.assertEqual(startup(ROOT)["calendar"], derived)
        self.assertEqual(build_context(ROOT, "duskiel")["calendar"], derived)
        dashboard = build_dashboard(ROOT)
        self.assertEqual(dashboard["sections"]["current_scene"]["derived_calendar"]["value"], derived)
        verify_view(ROOT, dashboard)
        self.assertEqual([p.read_bytes() for p in paths], before)

    def test_legacy_label_is_independent_of_modern_month_and_unknown_time(self):
        initial = dict(date="Year 848 Day 181", time="19:30", calendar={"historical_label": "Suncrest 61"})
        derived = checkpoint_view(initial)
        self.assertEqual((derived["month_name"], derived["day_of_month"]), ("Suncrest", 30))
        self.assertEqual(initial["calendar"]["historical_label"], "Suncrest 61")
        self.assertIsNone(checkpoint_view(dict(initial, date="Year 848 Suncrest 61")))
        self.assertIsNone(checkpoint_view(dict(initial, date="Year 848 Day 382")))
        self.assertIsNone(checkpoint_view(dict(initial, time=None)))

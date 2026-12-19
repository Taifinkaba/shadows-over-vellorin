import json
from pathlib import Path
import unittest

from scripts.calendar_recurrence import DateRule
from scripts.campaign_calendar import CampaignMoment
from scripts.cultural_calendar import (
    Adoption, Audience, EventChange, Holiday, Invitation, Schedule, ScheduledEvent,
    event_occurrences, holiday_occurrences,
)
from scripts.holiday_registry import load_holidays


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ("synthetic-evidence",)
day = CampaignMoment.from_month


def appointment(schedule, **options):
    fields = dict(
        id="test-event", name="Example appointment", kind="medical-appointment",
        schedule=schedule, organizer_id="first-persona", source_refs=EVIDENCE,
    )
    return ScheduledEvent(**(fields | options))


class HolidayCalendarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.holidays = load_holidays()

    def test_registered_rules(self):
        expected = {
            "dawn-of-renewal": ("Frostdeep", 1),
            "festival-of-hearts": ("Snowwane", 14),
            "spring-awakening": ("Thawrise", 20),
            "worldroot-day": ("Rainbloom", 22),
            "remembrance-of-the-fallen": ("Greenwake", -1),
            "festival-of-the-long-sun": ("Suncrest", 21),
            "day-of-free-kingdoms": ("Highsun", 4),
            "day-of-the-artisan": ("Goldleaf", -1),
            "night-of-spirits": ("Harvestfall", 31),
            "feast-of-gratitude": ("Mistfall", -1),
            "festival-of-the-long-night": ("Winterveil", 21),
            "festival-of-giving": ("Winterveil", 25),
            "grand-festival-of-dragons": ("Winterveil", 27),
            "last-lantern": ("Winterveil", 31),
        }
        for year in (862, 863, 864):
            with self.subTest(year=year):
                result = holiday_occurrences(
                    self.holidays, CampaignMoment(year, 1), CampaignMoment(year + 1, 1),
                    catalog=True,
                )
                self.assertEqual(len(result), len(expected))
                self.assertEqual({item.entry_id for item in result}, expected.keys())
                starts = {item.entry_id: item.window.start for item in result}
                for key, (month, date) in expected.items():
                    if date > 0:
                        self.assertEqual(starts[key], day(year, month, date))
                first = min(day(year, "Goldleaf", date) for date in range(1, 8)
                            if day(year, "Goldleaf", date).weekday == "Monday")
                fourth = next(day(year, "Mistfall", date) for date in range(22, 29)
                              if day(year, "Mistfall", date).weekday == "Thursday")
                last = max(day(year, "Greenwake", date) for date in range(25, 32)
                           if day(year, "Greenwake", date).weekday == "Monday")
                self.assertEqual(starts["day-of-the-artisan"], first)
                self.assertEqual(starts["feast-of-gratitude"], fourth)
                self.assertEqual(starts["remembrance-of-the-fallen"], last)

    def test_estate_scope_and_year_end_overlap(self):
        start, end = CampaignMoment(862, 365), CampaignMoment(863, 1)
        self.assertEqual(holiday_occurrences(self.holidays, start, end), [])
        [festival] = holiday_occurrences(
            self.holidays, start, end, context={"business": {"therons-commercial-estate"}},
        )
        self.assertEqual(festival.entry_id, "grand-festival-of-dragons")
        self.assertEqual(festival.window.start, CampaignMoment(862, 361))
        self.assertEqual(festival.window.end, end)
        self.assertEqual(festival.days_until, -4)
        self.assertEqual(festival.status, "projected")
        [_, lantern] = holiday_occurrences(self.holidays, start, end, catalog=True)
        self.assertEqual(lantern.entry_id, "last-lantern")
        self.assertEqual(lantern.window.end, festival.window.end)

    def test_scoped_adoption_needs_every_dimension(self):
        today = day(862, "Rainbloom", 21)
        holiday = Holiday(
            "example-feast", "Example Feast", "Synthetic", Schedule(DateRule("annual", today)),
            EVIDENCE, "approved-design", "approved-definition",
            adoption=(
                Adoption({"region": ("test-valley",), "culture": ("test-culture",)}, EVIDENCE),
                Adoption({"settlement": ("test-harbor",)}, EVIDENCE),
            ),
        )
        for context in ({"region": ("test-valley",)}, {"culture": ("test-culture",)},
                        {"region": ("other-valley",), "culture": ("test-culture",)}):
            with self.subTest(context=context):
                self.assertEqual(holiday_occurrences([holiday], today, today.add(days=1), context=context), [])
        for context in ({"region": ("test-valley",), "culture": ("test-culture",)},
                        {"settlement": ("test-harbor",)}):
            with self.subTest(context=context):
                self.assertEqual(len(holiday_occurrences([holiday], today, today.add(days=1), context=context)), 1)


class PersonalCalendarTests(unittest.TestCase):
    def test_private_invitation_and_identity_separation(self):
        today = day(862, "Harvestfall", 4, 16, 30)
        event = appointment(
            Schedule(DateRule("once", today), duration_minutes=25),
            organizer_id="theron-ashvale",
            related_owner_ids=("duskiel", "venom"),
            audience=Audience("private", ("explicit-reader",)),
            invitations=(Invitation("guest", "declined"),),
        )
        tomorrow = today.add(days=1)
        for persona in (None, "duskiel", "venom"):
            self.assertEqual(event_occurrences([event], today, tomorrow, viewer_id=persona), [])
        for persona in ("theron-ashvale", "guest", "explicit-reader"):
            [result] = event_occurrences([event], today, tomorrow, viewer_id=persona)
            self.assertEqual(result.window.end, today.add(minutes=25))
            self.assertEqual(result.status, "scheduled")
            self.assertEqual(result.days_until, 0)
        self.assertEqual(event.invitations, (Invitation("guest", "declined"),))

    def test_unknown_birthday_and_celestial_dependency(self):
        today = CampaignMoment(862, 277)
        unknown = appointment(Schedule(), kind="birthday")
        moon = appointment(
            Schedule(celestial_kind="full-moon", celestial_ref="synthetic-moon-model"),
            id="moon-event", kind="community-activity", audience=Audience("public"),
        )
        self.assertTrue(unknown.schedule.unresolved)
        self.assertTrue(moon.schedule.unresolved)
        self.assertEqual(event_occurrences([unknown, moon], today, today.add(days=365),
                                           viewer_id="first-persona"), [])

    def test_completed_celebration_is_separate_from_holiday_projection(self):
        start = day(862, "Frostdeep", 1)
        celebration = appointment(
            Schedule(DateRule("once", start)), kind="holiday-celebration",
            holiday_id="dawn-of-renewal", audience=Audience("public"),
            changes=(EventChange(start, EVIDENCE, status="completed"),),
        )
        end = start.add(days=1)
        [definition] = holiday_occurrences(load_holidays(), start, end, catalog=True)
        [record] = event_occurrences([celebration], start, end, statuses={"completed"})
        self.assertEqual(definition.entry_id, celebration.holiday_id)
        self.assertEqual(definition.status, "projected")
        self.assertEqual(record.entry_id, celebration.id)
        self.assertEqual(celebration.invitations, ())

    def test_preparation_and_overlap_across_month_and_year(self):
        start = day(862, "Winterveil", 30)
        event = appointment(
            Schedule(DateRule("once", start, duration_days=4, preparation_days=3)),
            audience=Audience("public"),
        )
        preparation = day(862, "Winterveil", 27)
        self.assertEqual(event_occurrences([event], preparation, start), [])
        [result] = event_occurrences([event], preparation, start, include_preparation=True)
        self.assertEqual(result.window.preparation_deadline, preparation)
        self.assertEqual(result.days_until, 3)
        year_end = CampaignMoment(863, 1)
        [result] = event_occurrences([event], year_end, year_end.add(days=1))
        self.assertEqual(result.window.end, CampaignMoment(863, 3))
        self.assertEqual(event_occurrences([event], result.window.end, result.window.end.add(days=1)), [])
        month_end = day(863, "Frostdeep", 31, 23, 45)
        late = appointment(Schedule(DateRule("once", month_end), duration_minutes=30),
                           audience=Audience("public"))
        next_month = day(863, "Snowwane", 1)
        [result] = event_occurrences([late], next_month, next_month.add(days=1))
        self.assertEqual(result.window.end, next_month.add(minutes=15))

    def test_cancel_reschedule_and_complete_exact_occurrence(self):
        start = day(862, "Winterveil", 30)
        moved = day(863, "Frostdeep", 4)
        event = appointment(
            Schedule(DateRule("annual", start, preparation_days=2)),
            audience=Audience("public"),
            changes=(
                EventChange(start, EVIDENCE, new_start=moved),
                EventChange(start.add(years=1), EVIDENCE, status="cancelled"),
                EventChange(start.add(years=2), EVIDENCE, status="completed"),
            ),
        )
        self.assertEqual(event_occurrences([event], start, start.add(days=2)), [])
        [result] = event_occurrences([event], moved.add(days=-2), moved, include_preparation=True)
        self.assertEqual(result.original_start, start)
        self.assertTrue(result.rescheduled)
        self.assertEqual(result.window.start, moved)
        following = start.add(years=1)
        self.assertEqual(event_occurrences([event], following, following.add(years=2)), [])
        results = event_occurrences([event], following, following.add(years=2),
                                    statuses={"cancelled", "completed"})
        self.assertEqual([result.status for result in results], ["cancelled", "completed"])
        [unmodified] = event_occurrences([event], start.add(years=3), start.add(years=4))
        self.assertFalse(unmodified.rescheduled)
        with self.assertRaisesRegex(ValueError, "original occurrence"):
            appointment(Schedule(DateRule("once", start)),
                        changes=(EventChange(start.add(days=1), EVIDENCE, status="cancelled"),))

    def test_personal_and_regional_eligibility(self):
        start = CampaignMoment(862, 277)
        event = appointment(
            Schedule(DateRule("once", start)),
            audience=Audience("public"),
            eligibility=(Adoption({"person": ("eligible-persona",), "region": ("test-valley",)}, EVIDENCE),),
        )
        self.assertEqual(event_occurrences([event], start, start.add(days=1),
                                           context={"region": {"test-valley"}}), [])
        self.assertEqual(len(event_occurrences(
            [event], start, start.add(days=1),
            context={"person": {"eligible-persona"}, "region": {"test-valley"}},
        )), 1)


class CampaignCompatibilityTests(unittest.TestCase):
    def test_existing_dates_and_read_only_projection(self):
        protected = (
            "state/checkpoint.json", "state/session4.json", "state/events/registry.json",
            "entities/characters/elira-dawnpetal.md",
            "entities/mechanics/grand-festival-of-dragons-year860.md",
        )
        before = {path: (ROOT / path).read_bytes() for path in protected}
        checkpoint = json.loads(before["state/checkpoint.json"])
        self.assertEqual((checkpoint["date"], checkpoint["time"], checkpoint["status"]),
                         ("Year 862 Day 277", "16:30", "ENDED"))
        self.assertIn("Southern trade road", checkpoint["location"])
        session = json.loads(before["state/session4.json"])
        plan = next(item["record"] for section in session.values() if isinstance(section, list)
                    for item in section if isinstance(item, dict) and item.get("id") == "grand-festival")
        self.assertEqual(plan["target_days"], [359, 361])
        self.assertFalse(plan["confirmed"])
        self.assertEqual(plan["actual_transfers_cp"], 0)
        today = CampaignMoment(862, 277, 16, 30)
        self.assertEqual(today.format_date(), "Harvestfall 4, Year 862")
        self.assertEqual(day(862, "Winterveil", 25).annual_day, 359)
        [festival] = holiday_occurrences(load_holidays(), today, today.add(days=90),
                                         context={"business": {"therons-commercial-estate"}})
        self.assertEqual(festival.window.start.annual_day, plan["target_days"][1])
        self.assertEqual(festival.window.end.add(days=-1).annual_day, 365)
        self.assertEqual(festival.days_until, 84)
        self.assertEqual(festival.status, "projected")
        self.assertEqual(event_occurrences([], today, today.add(days=90)), [])
        self.assertEqual({path: (ROOT / path).read_bytes() for path in protected}, before)


if __name__ == "__main__":
    unittest.main()

"""Synthetic astronomy figures and read-only integration checks."""
from dataclasses import asdict, replace
from pathlib import Path
import json
import unittest

from scripts.astronomical_events import EclipseGeometry, EventSchedule, upcoming_events
from scripts.calendar_recurrence import DateRule
from scripts.campaign_calendar import CampaignMoment as Moment, MINUTES_PER_DAY
from scripts.celestial_cycles import (
    Geography, PHASES, astronomical_illumination, lunar_conditions, lunar_day, lunar_phase,
    solar_conditions, solar_day, tidal_inputs,
)

ROOT = Path(__file__).resolve().parents[1]


class SolarTests(unittest.TestCase):
    def test_seasons_and_hemispheres(self):
        summer = Moment.from_month(2, "Suncrest", 21, 12)
        winter = Moment.from_month(2, "Winterveil", 21, 12)
        north, south = Geography(45, 0), Geography(-45, 0)
        self.assertEqual(solar_conditions(summer, north).astronomical_season, "summer")
        self.assertEqual(solar_conditions(summer, south).astronomical_season, "winter")
        self.assertEqual(solar_conditions(winter, south).astronomical_season, "summer")
        self.assertEqual(solar_conditions(summer.add(minutes=-1), north).astronomical_season, "spring")
        self.assertGreater(solar_day(summer, north).daylight_minutes - solar_day(winter, north).daylight_minutes, 350)
        self.assertAlmostEqual(solar_day(summer, north).daylight_minutes,
                               solar_day(winter, south).daylight_minutes, places=6)
        self.assertAlmostEqual(solar_conditions(summer, north).position.elevation, 68.44, places=2)

    def test_year_boundary_and_same_annual_projection(self):
        near_midnight = Moment(1, 365, 23, 59)
        place = Geography(43, 131)
        before, after = (solar_conditions(near_midnight.add(minutes=delta), place) for delta in (0, 1))
        self.assertLess(abs(before.position.elevation - after.position.elevation), 0.26)
        self.assertEqual(after, solar_conditions(Moment(2, 1), place))
        later = solar_conditions(Moment(42, 1), place)
        self.assertEqual(after.position, later.position)
        self.assertEqual(after.daily.daylight_minutes, later.daily.daylight_minutes)

    def test_equinox_equatorial_day_and_twilight_order(self):
        moment = Moment.from_month(5, "Thawrise", 20, 12)
        day = solar_day(moment, Geography(0, 0))
        self.assertAlmostEqual(day.daylight_minutes, 727, delta=1)
        self.assertAlmostEqual(day.night_minutes + day.daylight_minutes, MINUTES_PER_DAY)
        self.assertEqual(day.solar_noon, moment)
        self.assertIsNone(solar_conditions(moment, Geography(0, 0)).position.azimuth)
        self.assertLess(day.dawn, day.sunrise)
        self.assertLess(day.sunrise, day.solar_noon)
        self.assertLess(day.solar_noon, day.sunset)
        self.assertLess(day.sunset, day.dusk)
        civil, nautical, astronomical = day.twilight_periods().values()
        self.assertEqual(astronomical[0][1], nautical[0][0])
        self.assertEqual(nautical[0][1], civil[0][0])
        self.assertEqual(civil[1][1], nautical[1][0])
        self.assertEqual(nautical[1][1], astronomical[1][0])
        self.assertEqual(day.campaign_time(civil[0][0]), day.dawn)

    def test_polar_conditions_and_sustained_twilight(self):
        summer, winter = Moment(8, 172, 12), Moment(8, 355, 12)
        for latitude in (75, 90):
            with self.subTest(latitude=latitude):
                warm = solar_day(summer, Geography(latitude, 0))
                cold = solar_day(winter, Geography(latitude, 0))
                self.assertEqual((warm.daylight.status, warm.daylight_minutes), ("always_above", 1440))
                self.assertEqual((cold.daylight.status, cold.daylight_minutes), ("always_below", 0))
                for day in (warm, cold):
                    self.assertIsNone(day.sunrise)
                    self.assertIsNone(day.sunset)
                self.assertTrue(all(not periods for periods in warm.twilight_periods().values()))
        winter_twilight = solar_day(winter, Geography(75, 0)).twilight_periods()
        self.assertEqual(len(winter_twilight["nautical"]), 1)
        begin, end = winter_twilight["nautical"][0]
        self.assertLess(begin, 720)
        self.assertGreater(end, 720)
        self.assertIsNone(solar_conditions(summer, Geography(90, 0)).position.azimuth)

    def test_longitude_and_valid_rollover(self):
        moment = Moment(3, 1)
        day = solar_day(moment, Geography(0, 135))
        self.assertEqual(day.solar_noon, Moment(3, 1, 3))
        self.assertEqual((day.sunrise.year, day.sunrise.annual_day), (2, 365))
        self.assertIsNone(solar_day(Moment(1, 1), Geography(0, 135)).sunrise)
        east, west = Geography(40, 180), Geography(40, -180)
        self.assertEqual(solar_conditions(moment, east), solar_conditions(moment, west))
        self.assertEqual(solar_day(moment, west).solar_noon, Moment(3, 2))

    def test_missing_coordinates_and_invalid_geography(self):
        moment = Moment(8, 100)
        conditions = solar_conditions(moment, Geography(latitude=36))
        self.assertEqual(conditions.uncertainty, ("missing longitude",))
        self.assertIsNotNone(conditions.daily.daylight_minutes)
        self.assertIsNone(conditions.daily.sunrise)
        self.assertIsNone(conditions.daily.twilight_periods())
        self.assertIsNone(conditions.position)
        self.assertIsNone(solar_day(moment, Geography(longitude=40)).daylight_minutes)
        for args in ((True, 0), (91, 0), (0, -181), (float("nan"), 0), (0, float("inf"))):
            with self.subTest(args=args), self.assertRaises(ValueError):
                Geography(*args)


class LunarTests(unittest.TestCase):
    def test_all_phases_and_illumination(self):
        epoch = Moment(1, 1)
        phases = [lunar_phase(epoch.add(minutes=round(29.53 * MINUTES_PER_DAY * index / 8)))
                  for index in range(8)]
        self.assertEqual(tuple(item.phase for item in phases), PHASES)
        self.assertEqual(phases[0].age_days, 0)
        self.assertEqual(phases[0].illumination_percent, 0)
        self.assertAlmostEqual(phases[2].illumination_percent, 50, delta=0.01)
        self.assertAlmostEqual(phases[4].illumination_percent, 100, delta=0.01)
        self.assertEqual(phases[1].progression, "waxing")
        self.assertEqual(phases[7].progression, "waning")
        for day in range(1, 32):
            self.assertTrue(0 <= lunar_phase(Moment(862, day, 4)).illumination_percent <= 100)

    def test_next_major_phase_and_period(self):
        epoch = Moment(1, 1)
        moment = epoch
        for name in (*PHASES[2::2], "new moon", "first quarter"):
            prediction = lunar_phase(moment).next_major_phase
            self.assertEqual(prediction.phase, name)
            self.assertGreater(prediction.moment, moment)
            self.assertEqual(lunar_phase(prediction.moment).phase, name)
            self.assertAlmostEqual(moment.minutes_until(prediction.moment), 29.53 * 360, delta=1)
            moment = prediction.moment
        self.assertEqual(lunar_phase(epoch), replace(
            lunar_phase(epoch.add(minutes=212_616)), next_major_phase=lunar_phase(epoch).next_major_phase,
        ))

    def test_continuity_and_read_only_lunar_visibility(self):
        for before in (Moment(862, 31, 23, 59), Moment(862, 365, 23, 59)):
            with self.subTest(before=before):
                after = before.add(minutes=1)
                a, b = (lunar_phase(moment).age_days for moment in (before, after))
                self.assertAlmostEqual((b - a) % 29.53, 1 / MINUTES_PER_DAY, places=10)
        place = Geography(42, -72)
        moment = Moment(8, 31)
        day = lunar_day(moment, place)
        self.assertEqual(day.status, "crosses")
        self.assertTrue(day.moonrises)
        self.assertTrue(day.moonsets)
        for crossings, above in ((day.moonrises, True), (day.moonsets, False)):
            for crossing in crossings:
                self.assertEqual(crossing.absolute_day, moment.absolute_day)
                self.assertEqual(lunar_conditions(crossing, place).above_horizon, above)
                self.assertEqual(lunar_conditions(crossing.add(minutes=-1), place).above_horizon, not above)
        self.assertEqual(lunar_day(moment, Geography()).status, "unknown")
        self.assertIsNone(lunar_conditions(moment, Geography(0)).visibility)

    def test_illumination_and_tidal_context(self):
        place = Geography(0, 0)
        noon, midnight = Moment(1, 1, 12), Moment(1, 1)
        light = astronomical_illumination(noon, place)
        self.assertEqual(light.score, 1)
        self.assertEqual(astronomical_illumination(midnight, place).score, 0)
        self.assertIsNone(astronomical_illumination(noon).score)
        full = Moment(1, 1).add(minutes=round(29.53 * 720))
        lunar_light = astronomical_illumination(full, Geography(0, 85))
        self.assertGreater(lunar_light.lunar, 0.05)
        self.assertEqual(lunar_light.light, "night")
        self.assertEqual(tidal_inputs(midnight).solar_alignment, "near syzygy")
        quarter = lunar_phase(midnight).next_major_phase.moment
        coast = tidal_inputs(quarter, place, region_id="synthetic", coastal_parameters={"coefficient": 0.8})
        self.assertEqual(coast.solar_alignment, "near quadrature")
        self.assertEqual(coast.coastal_parameters, (("coefficient", 0.8),))
        self.assertEqual(coast.region_id, "synthetic")


class EventTests(unittest.TestCase):
    def test_season_markers_and_bounded_recurrence(self):
        start, end = Moment(2, 1), Moment(3, 1)
        annual = upcoming_events(start, end)
        self.assertEqual([item.start.format_date() for item in annual], [
            "Thawrise 20, Year 2", "Suncrest 21, Year 2", "Goldleaf 22, Year 2", "Winterveil 21, Year 2",
        ])
        self.assertEqual({item.schedule.verification_status for item in annual}, {"unverified"})
        self.assertEqual({item.schedule.event_type for item in annual}, {"solstice", "equinox"})
        self.assertEqual(upcoming_events(start, annual[0].start), ())
        self.assertEqual(upcoming_events(start, start), ())
        anchor = Moment(2, 1, 23)
        shower = EventSchedule("synthetic-shower", "meteor shower", anchor, anchor.add(hours=3),
                               "synthetic dust stream", "test region", "scheduled", "unverified",
                               ("synthetic fixture",), DateRule("monthly", anchor))
        schedule = upcoming_events(start, Moment(2, 62), (shower,), include_seasons=False)
        self.assertEqual(len(schedule), 3)
        self.assertEqual([item.start.annual_day for item in schedule], [1, 32, 60])
        self.assertEqual(schedule[0].start.minutes_until(schedule[0].end), 180)
        self.assertEqual(len({item.occurrence_id for item in schedule}), 3)
        with self.assertRaises(ValueError):
            upcoming_events(start, end, (shower, shower))

    def test_eclipses_need_independent_alignment_and_matching_type(self):
        start = Moment(1, 1)
        end = start.add(hours=2)
        data = ("synthetic-eclipse", "solar eclipse", start, end, "synthetic orbital model",
                "test region", "predicted", "unverified", ("synthetic fixture",))
        self.assertEqual(upcoming_events(start, start.add(days=30)), ())
        with self.assertRaises(ValueError):
            EventSchedule(*data)
        geometry = EclipseGeometry(start.add(minutes=20), "conjunction", 0.5, 1.2)
        eclipse = EventSchedule(*data, eclipse=geometry)
        self.assertEqual(upcoming_events(start, end, (eclipse,))[0].schedule, eclipse)
        for changes in ({"syzygy": "opposition"}, {"node_distance_degrees": 2}, {"maximum": end}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                EventSchedule(*data, eclipse=replace(geometry, **changes))
        lunar_data = (data[0], "lunar eclipse", *data[2:])
        lunar_eclipse = EventSchedule(*lunar_data, eclipse=replace(geometry, syzygy="opposition"))
        self.assertEqual(upcoming_events(start, end, (lunar_eclipse,))[0].schedule.event_type, "lunar eclipse")
        with self.assertRaises(ValueError):
            EventSchedule(*data, recurrence=DateRule("annual", start), eclipse=geometry)

    def test_normal_queries_are_deterministic_and_do_not_act_on_campaign(self):
        paths = [ROOT / name for name in ("state/checkpoint.json", "state/session4.json",
                 "entities/characters/elira-dawnpetal.md", "entities/mechanics/party-finances.md")]
        before = [path.read_bytes() for path in paths]
        checkpoint = json.loads(before[0])
        self.assertEqual(checkpoint["status"], "ENDED")
        year, day = map(int, checkpoint["date"].split()[1::2])
        moment = Moment.from_stamp(dict(year=year, day=day, time=checkpoint["time"]))

        def projection():
            return asdict(solar_conditions(moment)), asdict(lunar_conditions(moment)), upcoming_events(
                moment, moment.add(years=1)
            ), asdict(astronomical_illumination(moment)), tidal_inputs(moment)

        self.assertEqual(projection(), projection())
        self.assertEqual(before, [path.read_bytes() for path in paths])
        self.assertEqual(moment.stamp(), dict(year=year, day=day, time=checkpoint["time"]))
        for field in (b"hp_max: 58", b"mp_max: 121"):
            self.assertIn(field, before[2])
        self.assertEqual(set(asdict(astronomical_illumination(moment))),
                         {"solar", "lunar", "score", "light", "uncertainty"})

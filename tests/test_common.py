"""Tests for scrapers/common.py. Run with:
    ./.venv/bin/python -m unittest discover -s tests -v
"""

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scrapers"))
import common  # noqa: E402


class EasterTest(unittest.TestCase):
    def test_known_easter_dates(self):
        # Published Easter Sunday dates.
        known = {
            2019: date(2019, 4, 21),
            2024: date(2024, 3, 31),
            2025: date(2025, 4, 20),
            2026: date(2026, 4, 5),
            2027: date(2027, 3, 28),
            2028: date(2028, 4, 16),
            2038: date(2038, 4, 25),   # latest possible date in this century
            2285: date(2285, 3, 22),   # earliest possible date
        }
        for year, expected in known.items():
            with self.subTest(year=year):
                self.assertEqual(common.easter_sunday(year), expected)


class HolidaysTest(unittest.TestCase):
    def test_2026_moving_holidays(self):
        h = common.polish_holidays(2026)
        self.assertEqual(h[date(2026, 4, 6)], "Poniedziałek Wielkanocny")
        self.assertEqual(h[date(2026, 5, 24)], "Zielone Świątki")
        self.assertEqual(h[date(2026, 6, 4)], "Boże Ciało")

    def test_count_and_wigilia(self):
        self.assertEqual(len(common.polish_holidays(2026)), 14)
        self.assertIn(date(2026, 12, 24), common.polish_holidays(2026))
        self.assertNotIn(date(2024, 12, 24), common.polish_holidays(2024))

    def test_normal_day(self):
        self.assertIsNone(common.holiday_name(date(2026, 12, 22)))


def slot(time, free, lanes=None, status="open"):
    s = {"time": time, "status": status, "free_min": free, "free_max": free}
    if lanes is not None:
        s["lanes"] = lanes
    return s


class IntervalsTest(unittest.TestCase):
    def test_merges_equal_neighbours(self):
        out = common.slots_to_intervals([
            slot("06:00", 3, [4, 5, 6]), slot("06:15", 3, [4, 5, 6]),
            slot("06:30", 2, [5, 6]),
        ])
        self.assertEqual(out, [
            {"from": "06:00", "to": "06:30", "status": "open", "free_min": 3,
             "free_max": 3, "lanes": [4, 5, 6]},
            {"from": "06:30", "to": "06:45", "status": "open", "free_min": 2,
             "free_max": 2, "lanes": [5, 6]},
        ])

    def test_same_count_different_lanes_do_not_merge(self):
        out = common.slots_to_intervals([slot("06:00", 2, [1, 2]), slot("06:15", 2, [5, 6])])
        self.assertEqual(len(out), 2)

    def test_gap_starts_new_range(self):
        out = common.slots_to_intervals([slot("06:00", 3), slot("07:00", 3)])
        self.assertEqual([(i["from"], i["to"]) for i in out],
                         [("06:00", "06:15"), ("07:00", "07:15")])

    def test_closed_slots_drop_counts_and_merge(self):
        out = common.slots_to_intervals([
            slot("20:00", 0, status="closed"), slot("20:15", 0, status="closed"),
        ])
        self.assertEqual(out, [{"from": "20:00", "to": "20:30", "status": "closed"}])


class HolidayRuleTest(unittest.TestCase):
    slots = [slot("06:00", 6)]

    def test_template_holiday_becomes_unknown(self):
        days = common.build_days({date(2026, 12, 25): self.slots}, "template")
        self.assertEqual(days[0]["status"], "unknown")
        self.assertEqual(days[0]["intervals"], [])
        self.assertEqual(days[0]["flags"], ["public_holiday"])

    def test_dated_holiday_keeps_data(self):
        days = common.build_days({date(2026, 12, 25): self.slots}, "dated")
        self.assertEqual(days[0]["status"], "open")
        self.assertEqual(days[0]["flags"], ["public_holiday"])

    def test_none_means_unknown(self):
        days = common.build_days({date(2026, 12, 22): None}, "dated")
        self.assertEqual(days[0]["status"], "unknown")
        self.assertEqual(days[0]["flags"], [])


if __name__ == "__main__":
    unittest.main()

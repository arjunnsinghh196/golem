"""Calendar tests. Expected dates were worked out by hand from Tex. Gov't Code s. 662.003
and a 2027 wall calendar (1 Jan 2027 is a Friday)."""

import unittest
from datetime import date

from golem.calendar import MON, THU, WEEKENDS, Calendar, last_weekday, nth_weekday, texas_holidays

TX = Calendar("tx")


class HolidayRules(unittest.TestCase):
    def test_nth_and_last_weekday(self):
        self.assertEqual(nth_weekday(2027, 1, MON, 3), date(2027, 1, 18))  # MLK Day
        self.assertEqual(nth_weekday(2027, 2, MON, 3), date(2027, 2, 15))  # Presidents' Day
        self.assertEqual(nth_weekday(2027, 9, MON, 1), date(2027, 9, 6))  # Labor Day
        self.assertEqual(nth_weekday(2027, 11, THU, 4), date(2027, 11, 25))  # Thanksgiving
        self.assertEqual(last_weekday(2027, 5, MON), date(2027, 5, 31))  # Memorial Day
        self.assertEqual(last_weekday(2027, 12, MON), date(2027, 12, 27))

    def test_texas_2027_holidays(self):
        h = texas_holidays(2027)
        for d in [
            date(2027, 1, 1), date(2027, 1, 18), date(2027, 1, 19), date(2027, 2, 15),
            date(2027, 3, 2), date(2027, 4, 21), date(2027, 5, 31), date(2027, 6, 19),
            date(2027, 7, 4), date(2027, 8, 27), date(2027, 9, 6), date(2027, 11, 11),
            date(2027, 11, 25), date(2027, 11, 26), date(2027, 12, 24), date(2027, 12, 25),
            date(2027, 12, 26),
        ]:
            self.assertIn(d, h, d)
        self.assertEqual(len(h), 17)
        # Optional holidays (Good Friday 2027 is 26 March) count as business days.
        self.assertTrue(TX.is_business_day(date(2027, 3, 26)))


class BusinessDays(unittest.TestCase):
    def test_skips_weekends_and_texas_holidays(self):
        # Fri 8 Jan + 15 business days, skipping MLK Day (18 Jan) and Confederate Heroes Day (19 Jan).
        self.assertEqual(TX.add_business_days(date(2027, 1, 8), 15), date(2027, 2, 2))

    def test_weekends_only(self):
        self.assertEqual(WEEKENDS.add_business_days(date(2027, 1, 8), 15), date(2027, 1, 29))

    def test_start_day_not_counted(self):
        self.assertEqual(TX.add_business_days(date(2027, 1, 4), 1), date(2027, 1, 5))

    def test_on_or_before_steps_back_over_holidays_and_weekend(self):
        # Tue 19 Jan (holiday) -> Mon 18 (holiday) -> Sun -> Sat -> Fri 15 Jan.
        self.assertEqual(TX.on_or_before(date(2027, 1, 19)), date(2027, 1, 15))
        self.assertEqual(WEEKENDS.on_or_before(date(2027, 1, 23)), date(2027, 1, 22))
        self.assertEqual(TX.on_or_before(date(2027, 1, 20)), date(2027, 1, 20))


if __name__ == "__main__":
    unittest.main()

import unittest

from golem.review_sheet import rows


class ReviewSheet(unittest.TestCase):
    def test_every_scenario_produces_rows(self):
        data = rows()
        scenarios = {r["Scenario"] for r in data}
        self.assertGreaterEqual(len(scenarios), 40)  # Achievement 2 asks for 40+
        self.assertTrue(all(r["Correct? (Y/N)"] == "" for r in data))
        self.assertTrue(all(r["Law"] or r["Status"] == "does not apply" for r in data))


if __name__ == "__main__":
    unittest.main()

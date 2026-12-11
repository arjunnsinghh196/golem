import unittest

from golem.ingest.policy import caps_prefix, load, parse

SAMPLE = """Jacket page
TABLE OF CONTENTS
SECTION I – EXCLUSIONS ..... 6
\fAGREEMENT
We will provide the insurance described in this policy.
DEFINITIONS
1. "Vacant" means:
a. the insured moves out; or
b. the dwelling is unoccupied.
2. “Sudden and accidental” means an abrupt event.
SECTION I – PROPERTY COVERAGE
COVERAGE A (DWELLING)
We cover:
1. the dwelling.
PROPERTY NOT COVERED. We do not cover:
1. animals or birds.
2. aircraft meaning any device used
\f
7 XYZ Homeowners Policy – Edition Date: October 28, 2024
or designed for flight.
SECTION I – PERILS INSURED AGAINST
COVERAGE A (DWELLING) AND COVERAGE B (PERSONAL PROPERTY)
We insure against sudden and accidental loss caused by a peril listed below:
1. Fire and Lightning.
2. Windstorm and Hail.
This peril does not cover:
a. loss caused by rain unless wind makes an opening.
SECTION I - CONDITIONS
3. Duties After Loss.
a. Your Duties. You must:
(3) (a) protect the property.
(b) keep records.
(6) send proof of loss, stating:
(i) the date of loss;
(ii) the cause.
b. Our Duties After Loss: (1) Within 15 days we must:
(a) acknowledge the claim
"""


class Parse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = parse(SAMPLE)

    def test_skips_jacket_and_contents(self):
        self.assertNotIn("I.exclusions", self.c)
        self.assertIn("AGREEMENT", self.c)

    def test_definitions(self):
        self.assertEqual(self.c["DEF.1.b"].text, "the dwelling is unoccupied.")
        self.assertTrue(self.c["DEF.2"].text.startswith("“Sudden and accidental”"))

    def test_sub_headings(self):
        self.assertIn("I.coverage.coverage-a-dwelling.1", self.c)
        self.assertEqual(self.c["I.coverage.property-not-covered.1"].text, "animals or birds.")

    def test_text_joined_across_a_page_break_and_footer(self):
        self.assertEqual(self.c["I.coverage.property-not-covered.2"].text,
                         "aircraft meaning any device used or designed for flight.")

    def test_lone_heading_collapsed(self):
        self.assertIn("I.perils.2.a", self.c)
        self.assertTrue(self.c["I.perils"].text.startswith("We insure against"))
        self.assertIn("I.perils.2.a", self.c["I.perils.2"].children)

    def test_two_markers_on_one_line(self):
        self.assertEqual(self.c["I.conditions.3.a.(3)"].text, "")
        self.assertEqual(self.c["I.conditions.3.a.(3).(a)"].text, "protect the property.")
        self.assertEqual(self.c["I.conditions.3.a.(3).(b)"].text, "keep records.")

    def test_roman_numerals(self):
        self.assertEqual(self.c["I.conditions.3.a.(6).(ii)"].text, "the cause.")

    def test_inline_first_item(self):
        self.assertEqual(self.c["I.conditions.3.b.(1).(a)"].text, "acknowledge the claim")

    def test_caps_prefix(self):
        self.assertEqual(caps_prefix("GOVERNMENTAL ACTION. We do not cover"), ("GOVERNMENTAL ACTION", "We do not cover"))
        self.assertEqual(caps_prefix("A fire in the home"), ("", "A fire in the home"))
        self.assertEqual(caps_prefix('"BUILDING LAWS" exclusion is modified')[0], "")


@unittest.skipIf(load("tfpa-ho-2024-10") is None, "TFPA form not fetched (python -m golem.ingest.policy fetch tfpa-ho-2024-10)")
class TFPAForm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = load("tfpa-ho-2024-10")

    def test_eight_named_perils(self):
        self.assertEqual([k for k in self.c["I.perils"].children], [f"I.perils.{n}" for n in range(1, 9)])

    def test_key_clauses(self):
        self.assertIn("rain, snow, sand, or dust", self.c["I.perils.3.b"].text)
        self.assertIn("flood, surface water", self.c["I.exclusions.1.b"].text)
        self.assertEqual(self.c["I.exclusions.9"].title, "VACANCY")
        self.assertIn("91 days", self.c["I.conditions.3.a.(6)"].text)
        self.assertEqual(self.c["I.conditions.4.a"].text, "the actual cash value; or")
        self.assertIn("2 years and one day", self.c["I.conditions.11"].text.replace("two", "2"))

    def test_exclusions_numbered_one_to_nine(self):
        kids = [k for k in self.c["I.exclusions"].children]
        self.assertEqual(kids, [f"I.exclusions.{n}" for n in range(1, 10)])


if __name__ == "__main__":
    unittest.main()

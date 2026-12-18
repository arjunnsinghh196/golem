"""Parsing the N-400 rulebook into addressed clauses. The small fixtures exercise each source
format without a network; the AgainstSources class checks the eligibility map against the real
parsed sources when they have been fetched on this machine (mirrors test_coverage)."""

import json
import unittest
from pathlib import Path

from golem.ingest.rulebook import (
    load_all,
    parse_cfr,
    parse_instructions,
    parse_policy_manual,
    parse_usc,
)
from golem.reason.eligibility import load_map, map_clauses

CITED_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "n400_cited_clauses.json"
_FX = json.loads(CITED_FIXTURE.read_text(encoding="utf-8"))

USC = """<h3 class="section-head">&sect;1427. Requirements of naturalization</h3>
<!-- field-start:statute -->
<h4 class="subsection-head">(a) Residence</h4>
<p class="statutory-body">No person shall be naturalized unless such applicant, (1) has resided \
continuously for at least five years and has been physically present for at least half of that \
time, and who has resided within the State for at least three months, (2) has resided continuously \
up to admission, and (3) during all the periods has been a person of good moral character.</p>
<h4 class="subsection-head">(b) Absences</h4>
<p class="statutory-body">Absence of more than six months but less than one year shall break the \
continuity of such residence.</p>
<!-- field-end:statute -->
<p class="source-credit">(June 27, 1952, ch. 477.)</p>
"""

CFR = """<DIV8 N="316.5" TYPE="SECTION">
<HEAD>&#xA7; 316.5 Residence and physical presence.</HEAD>
<P>(a) <I>General.</I> Residence means the applicant's domicile.</P>
<P>(c) Disruption of continuity&#x2014;(1) Absence from the United States&#x2014;(i) For continuous \
periods of between six (6) months and one (1) year. Absences during the statutory period shall \
disrupt the continuity.</P>
<P>(A) The applicant did not terminate employment;</P>
<P>(ii) For period in excess of one (1) year. Absences break the continuity of residence.</P>
</DIV8>
"""

PM = """<h1>Chapter 4 - Physical Presence</h1>
<h2>A.&nbsp;Physical Presence Requirement</h2>
<p>An applicant under INA 316(a) must be physically present for at least 913 days (30 months).</p>
<p>USCIS counts the day of departure and the day of return as days of physical presence.</p>
<h2>Footnotes</h2>
<p>This footnote text must not be ingested.</p>
"""

INSTR = """Instructions for Form N-400
What Is the Purpose of Form N-400?______________________________________ 2
Continuous Residence____________________________________________________ 19
What Is the Purpose of Form N-400?
Form N-400 is an application to become a naturalized U.S. citizen.
Continuous Residence
You may preserve your continuous residence by filing Form N-470.
"""


class USCParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = parse_usc(USC, "ina-316", "316")

    def test_subsection_heading_and_inline_paragraphs(self):
        self.assertEqual(self.c["ina-316.a"].heading, "Residence")
        self.assertTrue(self.c["ina-316.a.1"].text.startswith("has resided continuously for at least five years"))
        self.assertTrue(self.c["ina-316.a.3"].text.startswith("during all the periods"))

    def test_second_subsection(self):
        self.assertTrue(self.c["ina-316.b"].text.startswith("Absence of more than six months"))
        self.assertEqual(self.c["ina-316.b"].cite, "INA 316(b)")

    def test_source_credit_and_notes_excluded(self):
        self.assertNotIn("ina-316.c", self.c)
        self.assertTrue(all("ch. 477" not in v.text for v in self.c.values()))


class CFRParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = parse_cfr(CFR, "8cfr-316", "316")

    def test_sections_and_em_dash_joined_markers(self):
        self.assertEqual(self.c["8cfr-316.5.a"].text, "General. Residence means the applicant's domicile.")
        self.assertIn("six (6) months", self.c["8cfr-316.5.c.1.i"].text)
        self.assertEqual(self.c["8cfr-316.5.c.1.i.A"].text, "The applicant did not terminate employment;")
        self.assertIn("excess of one (1) year", self.c["8cfr-316.5.c.1.ii"].text)

    def test_citation_format(self):
        self.assertEqual(self.c["8cfr-316.5.c.1.i"].cite, "8 CFR 316.5(c)(1)(i)")


class PolicyManualParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = parse_policy_manual(PM, "pm-12-d-4", "12 USCIS-PM D.4")

    def test_section_and_paragraphs(self):
        self.assertEqual(self.c["pm-12-d-4.A"].heading, "Physical Presence Requirement")
        self.assertIn("913 days", self.c["pm-12-d-4.A.p1"].text)
        self.assertIn("day of return", self.c["pm-12-d-4.A.p2"].text)

    def test_footnotes_region_dropped(self):
        self.assertTrue(all("must not be ingested" not in v.text for v in self.c.values()))


class InstructionsParser(unittest.TestCase):
    def test_sections_split_on_toc_titles(self):
        c = parse_instructions(INSTR, "n400-instr", "Form N-400 Instructions")
        self.assertIn("Form N-470", c["n400-instr.continuous-residence"].text)
        self.assertIn("naturalized U.S. citizen", c["n400-instr.what-is-the-purpose-of-form-n-400"].text)


class CitedClausesOffline(unittest.TestCase):
    """Runs with no fetched sources, so CI catches a typo'd or stale cited clause address. The
    committed fixture holds every cited clause whose source is reachable offline (INA + 8 CFR); its
    "covers" lists those source ids. Policy-Manual and form-instructions addresses are outside
    "covers" and are checked by AgainstSources on a full local fetch instead."""

    def test_covered_cited_addresses_are_in_the_fixture(self):
        covers = set(_FX["covers"])
        for addr in sorted(map_clauses(load_map())):
            if addr.split(".", 1)[0] in covers:
                self.assertIn(addr, _FX["clauses"],
                              f"{addr} is cited but missing from the fixture; regenerate with "
                              "python -m golem.ingest.rulebook cited-fixture")

    def test_fixture_has_no_stale_entries(self):
        cited = map_clauses(load_map())
        self.assertEqual(sorted(a for a in _FX["clauses"] if a not in cited), [],
                         "fixture lists clauses the map no longer cites")

    def test_covers_matches_the_fixture_clauses(self):
        self.assertEqual(set(_FX["covers"]), {a.split(".", 1)[0] for a in _FX["clauses"]})


@unittest.skipIf(load_all() is None, "sources not fetched (python -m golem.ingest.rulebook fetch-all)")
class AgainstSources(unittest.TestCase):
    def test_every_cited_clause_exists(self):
        clauses = load_all()
        missing = sorted(a for a in map_clauses(load_map()) if a not in clauses)
        self.assertEqual(missing, [])

    def test_key_quotes_come_from_the_sources(self):
        clauses = load_all()
        self.assertIn("913 days", clauses["pm-12-d-4.A.p1"].text)
        self.assertIn("90 days", clauses["8cfr-334.2.b"].text)
        self.assertIn("fifty-five years", clauses["ina-312.b.2.B"].text)
        self.assertIn("55 years", clauses["8cfr-312.1.b.2"].text)

    def test_fixture_matches_the_real_sources(self):
        clauses = load_all()
        for addr, fx in _FX["clauses"].items():
            self.assertIn(addr, clauses, f"fixture address {addr} is not in the parsed sources")
            self.assertEqual(clauses[addr].cite, fx["cite"], f"fixture cite drifted for {addr}")
            self.assertEqual(clauses[addr].quote(), fx["quote"], f"fixture quote drifted for {addr}")

    def test_fixture_is_complete_for_covered_sources(self):
        covers = set(_FX["covers"])
        for addr in map_clauses(load_map()):
            if addr.split(".", 1)[0] in covers:
                self.assertIn(addr, _FX["clauses"], f"{addr} cited but not in the fixture")


if __name__ == "__main__":
    unittest.main()

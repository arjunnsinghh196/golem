"""India: the Bharat Griha Raksha wording and map, rupee payouts, the IRDAI timelines, interest and
penalties, the IMD weather record, and the Indian claims. Amounts were worked by hand from the
wording and the IRDAI 2024 Master Circular; if one fails, redo the sum before changing it."""

import unittest
from datetime import date
from decimal import Decimal as D

from golem import deadlines as dl
from golem import irdai
from golem import weather as wx
from golem.currency import fmt, indian_grouping, localize
from golem.eval import practice
from golem.ingest import bgr
from golem.ingest.policy import load
from golem.payout import LineItem, Policy, settle
from golem.reason.coverage import load_map, map_clauses, walk
from golem.workfile import work_claim

FORM = "nia-bgr-2021"
OK = {"sudden": True, "intentional": False, "use": "residence", "property_removed_from_home": False,
      "unendorsed_extension_over_10pct": False}


def run(facts):
    return walk(facts, FORM, clauses={})


def policy(**kw):
    p = {"form": FORM, "limits": {"dwelling": 4000000},
         "settlement": {"dwelling": "rc_no_holdback", "personal_property": "rc_no_holdback"},
         "deductible": {"amount": 0}}
    p.update(kw)
    return Policy.from_dict(p)


def item(cov, rcv, special=None):
    return LineItem.from_dict({"coverage": cov, "item": "x", "rcv": rcv, "special_limit": special})


class Parser(unittest.TestCase):
    SAMPLE = ("Contents Clause A: x\nClause B: y\n\fClause A: Preamble text here.\n"
              "Clause B: Insured Events We cover.\n1. Fire caused by burning.\n2. Explosion of anything.\n"
              "Clause C: Building\n1. What we cover.\n2. How we pay\na. Repair cost.\nb. Fees\ni. Up to 5%.\nii. Debris 2%.\n")

    def test_skips_the_contents_and_addresses_nested_clauses(self):
        c = bgr.parse(self.SAMPLE, None)
        self.assertIn("B.1", c)
        self.assertIn("C.2.b.ii", c)
        self.assertIn("Debris", c["C.2.b.ii"].text)
        self.assertIn("Explosion", c["B.2"].text)

    def test_the_fetched_wording_has_every_clause_the_map_cites(self):
        clauses = load(FORM)
        if clauses is None:
            self.skipTest("the BGR wording is not fetched on this machine (python -m golem.ingest.policy fetch nia-bgr-2021)")
        self.assertGreater(len(clauses), 200)
        self.assertEqual(sorted(map_clauses(load_map(FORM)) - set(clauses)), [])
        self.assertIn("30 days", clauses["G.IV.4.a.i"].text)


class Coverage(unittest.TestCase):
    def test_flood_is_an_insured_event(self):
        w = run({"cause": "flood", "damaged": ["dwelling"], **OK})
        self.assertEqual(w.verdict, "covered")
        self.assertEqual(w.peril_id, "storm_flood")

    def test_theft_alone_is_not_covered(self):
        w = run({"cause": "theft", "damaged": ["personal_property"], "theft_after_insured_event": False, **OK})
        self.assertEqual(w.verdict, "not_covered")

    def test_theft_within_seven_days_of_a_flood_is_covered(self):
        w = run({"cause": "theft", "damaged": ["personal_property"], "theft_after_insured_event": True,
                 "theft_outside_home": False, "attached_outside_unsecured": False, **OK})
        self.assertEqual(w.verdict, "covered")

    def test_short_circuit_spreading_fire_is_partly_covered(self):
        w = run({"cause": "short_circuit", "ensuing": ["fire"], "damaged": ["personal_property"], **OK})
        self.assertEqual(w.verdict, "partly_covered")

    def test_seepage_is_not_an_insured_event(self):
        self.assertEqual(run({"cause": "seepage", "damaged": ["dwelling"], **OK}).verdict, "not_covered")

    def test_subsidence_from_excavation_is_carved_out(self):
        w = run({"cause": "subsidence", "subsidence_cause": "construction_work", "damaged": ["dwelling"], **OK})
        self.assertEqual(w.verdict, "not_covered")

    def test_landslide_without_its_cause_asks(self):
        w = run({"cause": "landslide", "damaged": ["dwelling"], **OK})
        self.assertEqual(w.verdict, "need_facts")
        self.assertTrue(w.questions)

    def test_holiday_home_is_not_covered(self):
        w = run({"cause": "flood", "damaged": ["dwelling"], **{**OK, "use": "holiday_home"}})
        self.assertEqual(w.verdict, "not_covered")

    def test_a_rare_carve_out_is_a_check_not_a_question(self):
        w = run({"cause": "fire", "damaged": ["dwelling"], **OK})
        self.assertEqual(w.verdict, "covered")
        self.assertTrue(any("public authority" in q for q in w.confirm))

    def test_sonic_boom_is_left_out_of_impact(self):
        self.assertEqual(run({"cause": "vehicle", "damaged": ["dwelling"], **OK}).verdict, "covered")
        self.assertEqual(run({"cause": "sonic_boom", "damaged": ["dwelling"], **OK}).verdict, "not_covered")


class Rupees(unittest.TestCase):
    def test_indian_grouping(self):
        self.assertEqual(indian_grouping("1234567"), "12,34,567")
        self.assertEqual(indian_grouping("100000"), "1,00,000")
        self.assertEqual(indian_grouping("999"), "999")
        self.assertEqual(fmt(D("1234567.5"), "INR"), "₹12,34,567.50")

    def test_localize(self):
        self.assertEqual(localize("pay $350,000.00 now", "INR"), "pay ₹3,50,000.00 now")
        self.assertEqual(localize("pay $350,000.00 now", "USD"), "pay $350,000.00 now")
        with self.assertRaises(ValueError):
            localize("x", "EUR")


class Payout(unittest.TestCase):
    def test_no_depreciation_no_excess_and_fee_caps(self):
        s = settle(policy(), [item("dwelling", 350000), item("dwelling", 30000, "professional_fees"),
                              item("dwelling", 5000, "debris_removal")])
        # 3,50,000 + 5% of it (17,500) + the 5,000 debris (within 2%, 7,000).
        self.assertEqual(s.net_now, D("372500.00"))
        self.assertEqual(s.currency, "INR")

    def test_built_in_contents_is_20_percent_capped_at_10_lakh(self):
        p = policy(limits={"dwelling": 8000000})
        self.assertEqual(p.limits["C"], D("1000000"))
        p = policy(limits={"dwelling": 2000000})
        self.assertEqual(p.limits["C"], D("400000"))

    def test_jewellery_without_the_valuables_cover_pays_nothing(self):
        s = settle(policy(), [item("personal_property", 80000), item("personal_property", 250000, "valuables")])
        self.assertEqual(s.net_now, D("80000.00"))

    def test_valuables_cover_pays_to_its_agreed_value(self):
        s = settle(policy(special_limits={"valuables": 200000}),
                   [item("personal_property", 236000, "valuables")])
        self.assertEqual(s.net_now, D("200000.00"))

    def test_the_machine_that_short_circuited_is_not_paid(self):
        s = settle(policy(), [item("personal_property", 48000, "electrical_breakdown"),
                              item("personal_property", 71000)])
        self.assertEqual(s.net_now, D("71000.00"))


def in_claim(**events):
    return dl.Claim.from_dict({"id": "t", "state": "IN", "events": events})


class Deadlines(unittest.TestCase):
    def by_id(self, claim, as_of="2024-03-01"):
        return {d.id: d for d in dl.compute(claim, date.fromisoformat(as_of))}

    def test_decision_runs_from_the_earlier_of_report_or_day_15(self):
        d = self.by_id(in_claim(notice_received="2023-12-06", surveyor_appointed="2023-12-07",
                                survey_report_received="2024-01-05"))
        # Day 15 after appointment (22 Dec) comes before the report: 22 Dec + 7 = 29 Dec.
        self.assertEqual(d["in.decide"].due, date(2023, 12, 29))
        d = self.by_id(in_claim(notice_received="2023-12-06", surveyor_appointed="2023-12-07",
                                survey_report_received="2023-12-15"))
        self.assertEqual(d["in.decide"].due, date(2023, 12, 22))

    def test_reinstatement_building_cover_skips_the_decision_timeline(self):
        c = dl.Claim.from_dict({"id": "t", "state": "IN", "flags": {"reinstatement_basis": True},
                                "events": {"notice_received": "2023-12-06", "surveyor_appointed": "2023-12-07"}})
        d = self.by_id(c)
        self.assertEqual(d["in.decide"].status, "not_applicable")
        self.assertEqual(d["in.interest"].status, "not_applicable")

    def test_surveyor_within_24_hours(self):
        d = self.by_id(in_claim(notice_received="2023-12-06", surveyor_appointed="2023-12-08"))
        self.assertEqual(d["in.surveyor"].status, "missed")


class Money(unittest.TestCase):
    def test_bank_rate_steps(self):
        self.assertEqual(irdai.bank_rate_on(date(2024, 1, 1)), D("6.75"))
        self.assertEqual(irdai.bank_rate_on(date(2025, 12, 5)), D("5.50"))
        with self.assertRaises(ValueError):
            irdai.bank_rate_on(date(2020, 1, 1))

    def test_interest_at_bank_rate_plus_two(self):
        # 1,60,000 x 8.75% x 66 / 365 = 2,531.51
        amt, _ = irdai.interest(date(2023, 12, 6), date(2024, 2, 10), D(160000))
        self.assertEqual(amt, D("2531.51"))

    def test_interest_splits_at_a_rate_change(self):
        # 1,00,000 at 8.75% for 6 days, then 8.50% for 4: 143.84 + 93.15 = 236.99
        amt, steps = irdai.interest(date(2025, 2, 1), date(2025, 2, 11), D(100000))
        self.assertEqual(len(steps), 2)
        self.assertEqual(amt, D("236.99"))

    def test_late_survey_and_unpaid_award(self):
        claim = {"state": "IN", "events": {"surveyor_appointed": "2023-12-07", "survey_report_received": "2024-01-05",
                                           "award_received": "2024-07-01", "award_paid": "2024-08-15"}}
        e = irdai.for_claim(claim, date(2024, 9, 1))
        got = {i.code: i.amount for i in e.items}
        self.assertEqual(got, {"survey_delay": D("7000.00"), "ombudsman_delay": D("75000.00")})
        self.assertIn("₹", e.summary())

    def test_not_for_other_states(self):
        self.assertIsNone(irdai.for_claim({"state": "TX"}, date(2024, 1, 1)))


class Weather(unittest.TestCase):
    def test_michaung_rain_in_chennai(self):
        wc = wx.check("IN", "Chennai", "2023-12-04", "flood")
        self.assertEqual(wc.status, "corroborated")
        self.assertEqual(wc.source, "IMD")
        self.assertIn("Chennai district", wc.summary())

    def test_biparjoy_in_kutch(self):
        self.assertEqual(wx.check("IN", "Kutch", "2023-06-16", "cyclone").status, "corroborated")

    def test_no_record_is_not_a_denial(self):
        wc = wx.check("IN", "Pune", "2023-12-04", "flood")
        self.assertEqual(wc.status, "no_record")
        self.assertIn("not a reason to deny", wc.note)

    def test_texas_still_uses_noaa(self):
        self.assertEqual(wx.check("TX", "Harris", "2024-05-16", "wind").source, "NOAA")


class Worksheet(unittest.TestCase):
    def test_rupees_throughout_and_reinstatement_flag(self):
        claim = {"id": "t", "state": "IN", "location": {"district": "Chennai"},
                 "facts": {"cause": "flood", "damaged": ["dwelling"], "date_of_loss": "2023-12-04", **OK},
                 "policy": {"form": FORM, "limits": {"dwelling": 2000000},
                            "settlement": {"dwelling": "rc_no_holdback"}, "deductible": {"amount": 0}},
                 "estimate": [{"coverage": "dwelling", "item": "plaster", "rcv": 145000}],
                 "events": {"notice_received": "2023-12-06", "surveyor_appointed": "2023-12-07"}}
        wf = work_claim(claim, as_of=date(2023, 12, 10))
        self.assertEqual(wf.currency, "INR")
        self.assertEqual({d.id: d.status for d in wf.deadlines}["in.decide"], "not_applicable")
        from golem.workfile import render  # noqa: PLC0415
        text = render(wf)
        self.assertIn("₹1,45,000.00", text)
        self.assertIn("WEATHER (IMD)", text)
        self.assertNotIn("$", text)


class Claims(unittest.TestCase):
    def test_every_indian_claim_agrees(self):
        results = practice.run(practice.INDIA_DIR)
        self.assertGreaterEqual(len(results), 30)
        for r in results:
            with self.subTest(claim=r.claim_id):
                self.assertEqual(r.problems, [])


if __name__ == "__main__":
    unittest.main()


class Display(unittest.TestCase):
    """The workbench shows a rupee claim in dollars at a stated rate; the engine stays in rupees."""

    def test_text_and_amounts_convert(self):
        from golem.currency import convert, text_to_usd  # noqa: PLC0415
        self.assertEqual(convert("160000", "92.14"), D("1736.49"))
        self.assertEqual(text_to_usd("owed ₹7,000.00 and ₹1,60,000.00.", "92.14"), "owed $75.97 and $1,736.49.")
        self.assertEqual(text_to_usd("no rupees here: $5.00", "92.14"), "no rupees here: $5.00")

    def test_worksheet_payload_is_in_dollars(self):
        from golem.web import serialize  # noqa: PLC0415
        wf = work_claim(practice.load(practice.INDIA_DIR)[0], as_of=date(2024, 1, 10))
        out = serialize.workfile_to_dict(wf)
        self.assertEqual(out["money"]["currency"], "USD")
        self.assertEqual(out["money"]["policy_currency"], "INR")
        self.assertEqual(out["payout"]["currency"], "USD")
        self.assertNotIn("₹", str({k: v for k, v in out.items() if k != "money"}))
        self.assertEqual(D(out["payout"]["net_now"]), (wf.settlement.net_now / D("92.14")).quantize(D("0.01")))

    def test_native_display_keeps_rupees(self):
        import os  # noqa: PLC0415

        from golem.web import serialize  # noqa: PLC0415
        os.environ["GOLEM_DISPLAY_CURRENCY"] = "native"
        try:
            wf = work_claim(practice.load(practice.INDIA_DIR)[0], as_of=date(2024, 1, 10))
            out = serialize.workfile_to_dict(wf)
            self.assertEqual(out["money"]["currency"], "INR")
            self.assertEqual(D(out["payout"]["net_now"]), wf.settlement.net_now)
        finally:
            del os.environ["GOLEM_DISPLAY_CURRENCY"]

    def test_us_claims_are_untouched(self):
        from golem.web import serialize  # noqa: PLC0415
        self.assertEqual(serialize.money_display("USD")["rate"], None)

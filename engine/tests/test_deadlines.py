"""Deadline tests. Every expected date was worked out by hand from the statute text in
data/sources/ and a 2027 calendar (1 Jan 2027 is a Friday). If a test fails, check the
statute before changing the expected value."""

import unittest
from datetime import date
from pathlib import Path

from golem.deadlines import Claim, compute, load_rules

ENGINE = Path(__file__).resolve().parent.parent


def run(state, events, flags=None, as_of=date(2027, 1, 5), **extra):
    claim = Claim(id="T-1", state=state, events=events, flags=flags or {}, **extra)
    return {d.id: d for d in compute(claim, as_of)}


class Texas(unittest.TestCase):
    def test_acknowledge_15_calendar_days(self):
        d = run("TX", {"notice_received": date(2027, 1, 4)})["tx.acknowledge"]
        self.assertEqual(d.due, date(2027, 1, 19))
        # 19 Jan is Confederate Heroes Day and 18 Jan is MLK Day, so the safe date is Fri 15 Jan.
        self.assertEqual(d.act_by, date(2027, 1, 15))
        self.assertIn("Tex. Ins. Code s. 542.055(a)", d.cites)

    def test_acknowledge_surplus_lines_30_business_days(self):
        d = run("TX", {"notice_received": date(2027, 1, 4)}, {"surplus_lines": True})["tx.acknowledge"]
        # 30 business days after Mon 4 Jan, skipping 18 and 19 Jan and 15 Feb (Presidents' Day).
        self.assertEqual(d.due, date(2027, 2, 18))
        self.assertEqual(d.act_by, date(2027, 2, 12))  # 15 Feb is Presidents' Day

    def test_decide_15_business_days(self):
        d = run("TX", {"all_items_received": date(2027, 1, 8)})["tx.decide"]
        self.assertEqual(d.due, date(2027, 2, 2))
        self.assertEqual(d.act_by, date(2027, 1, 29))  # weekends-only recount

    def test_decide_arson_30_calendar_days(self):
        d = run("TX", {"all_items_received": date(2027, 1, 8)}, {"arson_suspected": True})["tx.decide"]
        self.assertEqual(d.due, date(2027, 2, 7))  # a Sunday
        self.assertEqual(d.act_by, date(2027, 2, 5))
        self.assertIn("Tex. Ins. Code s. 542.056(b)", d.cites)

    def test_decide_extension_in_time(self):
        d = run("TX", {"all_items_received": date(2027, 1, 8), "extension_notice_sent": date(2027, 1, 20)})["tx.decide"]
        self.assertEqual(d.due, date(2027, 3, 6))  # 45 days after 20 Jan, a Saturday
        self.assertEqual(d.act_by, date(2027, 3, 5))
        self.assertIn("Tex. Ins. Code s. 542.056(d)", d.cites)

    def test_decide_extension_too_late_does_not_help(self):
        d = run(
            "TX",
            {"all_items_received": date(2027, 1, 8), "extension_notice_sent": date(2027, 2, 3)},
            as_of=date(2027, 2, 10),
        )["tx.decide"]
        self.assertEqual(d.due, date(2027, 2, 2))
        self.assertEqual(d.status, "overdue")
        self.assertEqual(d.late_by, 8)
        self.assertTrue(any("does not extend" in a for a in d.adjustments))

    def test_pay_5_business_days(self):
        d = run("TX", {"acceptance_notice_sent": date(2027, 1, 14)})["tx.pay"]
        self.assertEqual(d.due, date(2027, 1, 25))
        self.assertEqual(d.act_by, date(2027, 1, 21))

    def test_pay_surplus_lines_20_business_days(self):
        d = run("TX", {"acceptance_notice_sent": date(2027, 1, 14)}, {"surplus_lines": True})["tx.pay"]
        self.assertEqual(d.due, date(2027, 2, 16))

    def test_pay_conditioned_starts_when_act_performed(self):
        d = run(
            "TX",
            {"acceptance_notice_sent": date(2027, 1, 14), "condition_performed": date(2027, 1, 20)},
            {"payment_conditioned": True},
        )["tx.pay"]
        self.assertEqual(d.trigger, "condition_performed")
        self.assertEqual(d.due, date(2027, 1, 27))

    def test_rejected_claim_has_no_payment_deadlines(self):
        r = run("TX", {"all_items_received": date(2027, 1, 8)}, {"claim_rejected": True})
        self.assertEqual(r["tx.pay"].status, "not_applicable")
        self.assertEqual(r["tx.delay_limit"].status, "not_applicable")

    def test_catastrophe_adds_15_days(self):
        d = run("TX", {"notice_received": date(2027, 1, 4)}, {"catastrophe_declared": True})["tx.acknowledge"]
        self.assertEqual(d.due, date(2027, 2, 3))
        self.assertEqual(d.act_by, date(2027, 2, 3))
        self.assertIn("Tex. Ins. Code s. 542.059(b)", d.cites)

    def test_delay_limit_60_days_and_late_payment(self):
        d = run("TX", {"all_items_received": date(2027, 1, 8), "paid": date(2027, 3, 10)})["tx.delay_limit"]
        self.assertEqual(d.due, date(2027, 3, 9))
        self.assertEqual(d.status, "missed")
        self.assertEqual(d.late_by, 1)


class Status(unittest.TestCase):
    def test_met(self):
        d = run("TX", {"notice_received": date(2027, 1, 4), "acknowledged": date(2027, 1, 12)})["tx.acknowledge"]
        self.assertEqual(d.status, "met")

    def test_open_and_urgent(self):
        d = run("TX", {"notice_received": date(2027, 1, 4)}, as_of=date(2027, 1, 17))["tx.acknowledge"]
        self.assertEqual(d.status, "open")
        self.assertEqual(d.days_left, 2)
        self.assertEqual(d.days_to_act, -2)  # the safe date was Fri 15 Jan
        self.assertTrue(d.urgent)

    def test_urgent_goes_by_the_safe_date(self):
        # Due Tue 19 Jan, safe date Fri 15 Jan: on Wed 13 Jan there are 6 days to the due date
        # but only 2 to the safe date, so it is urgent.
        d = run("TX", {"notice_received": date(2027, 1, 4)}, as_of=date(2027, 1, 13))["tx.acknowledge"]
        self.assertEqual(d.days_left, 6)
        self.assertTrue(d.urgent)
        d = run("TX", {"notice_received": date(2027, 1, 4)}, as_of=date(2027, 1, 12))["tx.acknowledge"]
        self.assertFalse(d.urgent)

    def test_overdue(self):
        d = run("TX", {"notice_received": date(2027, 1, 4)}, as_of=date(2027, 1, 20))["tx.acknowledge"]
        self.assertEqual(d.status, "overdue")
        self.assertEqual(d.late_by, 1)

    def test_waiting_without_trigger(self):
        d = run("TX", {"notice_received": date(2027, 1, 4)})["tx.decide"]
        self.assertEqual(d.status, "waiting")
        self.assertIsNone(d.due)

    def test_unknown_event_is_rejected(self):
        with self.assertRaises(ValueError):
            run("TX", {"notice_recieved": date(2027, 1, 4)})  # typo on purpose

    def test_unknown_state_is_rejected(self):
        with self.assertRaises(ValueError):
            run("CA", {"notice_received": date(2027, 1, 4)})


class Florida(unittest.TestCase):
    def test_acknowledge_and_pay_or_deny(self):
        r = run("FL", {"notice_received": date(2027, 1, 4)})
        self.assertEqual(r["fl.acknowledge"].due, date(2027, 1, 11))
        self.assertEqual(r["fl.pay_or_deny"].due, date(2027, 3, 5))
        self.assertEqual(r["fl.pay_or_deny"].act_by, date(2027, 3, 5))

    def test_investigation_and_inspection(self):
        r = run("FL", {"proof_of_loss_received": date(2027, 1, 6)}, {"physical_inspection": True})
        self.assertEqual(r["fl.begin_investigation"].due, date(2027, 1, 13))
        self.assertEqual(r["fl.inspect"].due, date(2027, 2, 5))

    def test_no_inspection_deadline_without_physical_inspection(self):
        r = run("FL", {"proof_of_loss_received": date(2027, 1, 6)})
        self.assertEqual(r["fl.inspect"].status, "not_applicable")

    def test_estimate_copy_weekend_steps_back(self):
        d = run("FL", {"estimate_generated": date(2027, 1, 16)})["fl.send_estimate"]
        self.assertEqual(d.due, date(2027, 1, 23))  # a Saturday
        self.assertEqual(d.act_by, date(2027, 1, 22))

    def test_office_extension(self):
        d = run("FL", {"notice_received": date(2027, 1, 4)}, oir_extension_days=30)["fl.pay_or_deny"]
        self.assertEqual(d.due, date(2027, 4, 4))  # a Sunday
        self.assertEqual(d.act_by, date(2027, 4, 2))

    def test_office_extension_capped_at_30_for_pay_or_deny(self):
        r = run("FL", {"notice_received": date(2027, 1, 4)}, oir_extension_days=45)
        self.assertEqual(r["fl.pay_or_deny"].due, date(2027, 4, 4))
        self.assertTrue(any("caps" in a for a in r["fl.pay_or_deny"].adjustments))
        self.assertEqual(r["fl.acknowledge"].due, date(2027, 2, 25))  # no cap on this one

    def test_mediation_pauses_only_deadlines_it_overlaps(self):
        r = run(
            "FL",
            {"notice_received": date(2027, 1, 4)},
            mediation=[{"start": date(2027, 2, 1), "end": date(2027, 2, 11)}],
        )
        self.assertEqual(r["fl.pay_or_deny"].due, date(2027, 3, 15))  # 10 days paused
        self.assertEqual(r["fl.pay_or_deny"].act_by, date(2027, 3, 5))  # safe date ignores the pause
        self.assertEqual(r["fl.acknowledge"].due, date(2027, 1, 11))  # ended before mediation

    def test_late_information_pauses_the_clock(self):
        r = run(
            "FL",
            {"notice_received": date(2027, 1, 4)},
            info_requests=[{"sent": date(2027, 1, 20), "received_by_policyholder": date(2027, 1, 22),
                            "info_received": date(2027, 2, 15)}],
        )
        # 10 days' grace after 22 Jan; paused from 2 Feb until 15 Feb = 13 days.
        self.assertEqual(r["fl.pay_or_deny"].due, date(2027, 3, 18))

    def test_information_in_time_means_no_pause(self):
        r = run(
            "FL",
            {"notice_received": date(2027, 1, 4)},
            info_requests=[{"sent": date(2027, 1, 20), "received_by_policyholder": date(2027, 1, 22),
                            "info_received": date(2027, 1, 30)}],
        )
        self.assertEqual(r["fl.pay_or_deny"].due, date(2027, 3, 5))

    def test_request_sent_too_close_to_deadline_does_not_pause(self):
        r = run(
            "FL",
            {"notice_received": date(2027, 1, 4)},
            info_requests=[{"sent": date(2027, 2, 25), "received_by_policyholder": date(2027, 2, 26),
                            "info_received": date(2027, 3, 20)}],
            as_of=date(2027, 3, 1),
        )
        self.assertEqual(r["fl.pay_or_deny"].due, date(2027, 3, 5))


class RuleFiles(unittest.TestCase):
    def test_every_deadline_cites_the_law_and_the_source_exists(self):
        for state in ("TX", "FL"):
            rules = load_rules(state)
            self.assertTrue((ENGINE / rules["source_file"]).exists(), rules["source_file"])
            for r in rules["deadlines"]:
                self.assertTrue(r.get("cite"), r["id"])
                for v in r.get("variants", []):
                    self.assertTrue(v.get("cite"), r["id"])


if __name__ == "__main__":
    unittest.main()

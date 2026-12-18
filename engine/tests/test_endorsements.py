"""Endorsements, the Tenant and Condominium forms, the NOAA weather check, Texas late-payment
interest, and the grounded claims built on them.

Amounts were worked by hand from the endorsement text; if one fails, redo the sum before changing
it."""

import re
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from golem import endorsements as endorse
from golem import escalate as esc
from golem import tppca
from golem import weather as wx
from golem.eval import practice
from golem.ingest.policy import POLICIES, load
from golem.payout import LineItem, Policy, settle
from golem.reason.coverage import load_map, map_clauses, walk

HO, TENANT, CONDO = "tfpa-ho-2024-10", "tfpa-tenant-2025-04", "tfpa-condo-2025-03"
OK = {"sudden": True, "vacant_days": 0, "intentional": False}
WATER = {**OK, "below_slab": False, "deterioration": False}


def run(facts, form=HO, ends=()):
    return walk(facts, form, clauses={}, endorsements=ends)


def ho_policy(*ends, a=200000, b=80000, **kw):
    p = {"form": HO, "limits": {"dwelling": a, "personal_property": b},
         "settlement": {"dwelling": "rc_holdback" if {"ho-802", "ho-804"} & set(ends) else "acv",
                        "personal_property": "rc_holdback" if "ho-803" in ends else "acv"},
         "deductible": {"amount": 1000}, "endorsements": list(ends)}
    p.update(kw)
    return Policy.from_dict(p)


def item(cov, rcv, dep=0, **flags):
    return LineItem.from_dict({"coverage": cov, "item": "x", "rcv": rcv, "depreciation": dep, **flags})


class Loading(unittest.TestCase):
    def test_every_endorsement_loads_and_names_its_forms(self):
        for eid in endorse.known():
            e = endorse.load(eid)
            self.assertEqual(e["id"], eid)
            self.assertTrue(e["applies_to"])
            self.assertTrue(e["clauses"])

    def test_unknown_endorsement_is_refused(self):
        with self.assertRaises(ValueError):
            endorse.load("ho-999")

    def test_endorsement_for_another_form_is_refused(self):
        with self.assertRaises(ValueError):
            run({"cause": "plumbing_leak", **WATER}, TENANT, ("ho-400",))

    def test_every_clause_an_endorsement_cites_has_its_words(self):
        for eid in endorse.known():
            e = endorse.load(eid)
            m = endorse.apply(load_map(e["applies_to"][0]), [eid], e["applies_to"][0])
            cited = {a for a in map_clauses(m) if a.upper().startswith(eid.upper())}
            self.assertEqual(sorted(cited - set(e["clauses"])), [], eid)


class Wind(unittest.TestCase):
    def test_ho140_takes_out_wind_hail_and_rain(self):
        for cause in ("wind", "hail", "rain"):
            w = run({"cause": cause, "wind_opening": True, **OK}, ends=("ho-140",))
            self.assertEqual(w.verdict, "not_covered", cause)
            self.assertIn("HO-140", [s.clause for s in w.steps])

    def test_ho140_leaves_fire_alone(self):
        self.assertEqual(run({"cause": "fire", **OK}, ends=("ho-140",)).verdict, "covered")

    def test_without_ho140_wind_is_covered(self):
        self.assertEqual(run({"cause": "wind", **OK}).verdict, "covered")


class Water(unittest.TestCase):
    def test_base_form_does_not_cover_a_burst_pipe(self):
        self.assertEqual(run({"cause": "plumbing_leak", **WATER}).verdict, "not_covered")

    def test_ho400_covers_a_sudden_burst(self):
        w = run({"cause": "plumbing_leak", **WATER}, ends=("ho-400",))
        self.assertEqual(w.verdict, "covered")
        self.assertEqual(w.peril_id, "water_discharge")
        self.assertEqual(w.peril_rules["aggregate_limit"]["amount"], 5000)

    def test_ho400_exclusions(self):
        for facts, clause in (({"sudden": False}, "HO-400.excl-10.c"), ({"below_slab": True}, "HO-400.excl-10.f"),
                              ({"deterioration": True}, "HO-400.excl-14.a")):
            w = run({"cause": "plumbing_leak", **WATER, **facts}, ends=("ho-400",))
            self.assertEqual(w.verdict, "not_covered", clause)
            self.assertIn(clause, [s.clause for s in w.steps if s.outcome == "fails"])

    def test_freezing_turns_on_reasonable_care(self):
        warm = run({"cause": "freezing", **WATER, "reasonable_care": True}, ends=("ho-400",))
        cold = run({"cause": "freezing", **WATER, "reasonable_care": False}, ends=("ho-400",))
        unknown = run({"cause": "freezing", **WATER}, ends=("ho-400",))
        self.assertEqual((warm.verdict, cold.verdict, unknown.verdict), ("covered", "not_covered", "need_facts"))
        self.assertIn("heat", " ".join(unknown.questions))

    def test_sewer_backup_still_not_covered_and_cites_the_endorsement(self):
        w = run({"cause": "sewer_backup", **WATER}, ends=("ho-400",))
        self.assertEqual(w.verdict, "not_covered")
        self.assertIn("HO-400.excl-10.a", [s.clause for s in w.steps])

    def test_peril9_cap_and_leak_source(self):
        rules = run({"cause": "appliance_leak", **WATER}, ends=("ho-400",)).peril_rules
        items = [item("dwelling", 9000), item("dwelling", 1600, leak_source=True), item("personal_property", 800)]
        s = settle(ho_policy("ho-400"), items, peril_rules=rules)
        # 9,000 + 800 - 1,000 deductible = 8,800, capped at 5,000; the heater is never counted.
        self.assertEqual(s.pay_now, D("5000.00"))
        self.assertTrue(any("Not paid" in x for x in s.steps))

    def test_peril9_cap_is_per_policy_period(self):
        rules = run({"cause": "appliance_leak", **WATER}, ends=("ho-400",)).peril_rules
        s = settle(ho_policy("ho-400", peril_paid_this_period=3200), [item("dwelling", 4000)], peril_rules=rules)
        self.assertEqual(s.pay_now, D("1800.00"))   # 3,000 owed, 1,800 left of the 5,000


class ReplacementCost(unittest.TestCase):
    def test_ho802_pays_acv_now_and_rc_later(self):
        s = settle(ho_policy("ho-802"), [item("dwelling", 10000, 4000)])
        self.assertEqual((s.pay_now, s.pay_full), (D("5000.00"), D("9000.00")))

    def test_ho804_keeps_the_roof_at_acv(self):
        s = settle(ho_policy("ho-804"), [item("dwelling", 10000, 4000, roof_covering=True), item("dwelling", 2000, 1000)])
        # now: 6,000 + 1,000 - 1,000; full: roof stays 6,000, the rest 2,000 -> 8,000 - 1,000.
        self.assertEqual((s.pay_now, s.pay_full), (D("6000.00"), D("7000.00")))

    def test_ho802_roof_is_at_replacement_cost(self):
        s = settle(ho_policy("ho-802"), [item("dwelling", 10000, 4000, roof_covering=True)])
        self.assertEqual(s.pay_full, D("9000.00"))

    def test_fences_stay_at_acv_under_ho802(self):
        s = settle(ho_policy("ho-802"), [item("dwelling", 4000, 2000, acv_only=True)])
        self.assertEqual(s.pay_full, D("1000.00"))

    def test_eighty_percent_rule(self):
        p = ho_policy("ho-802", a=150000, dwelling_replacement_cost=250000)
        s = settle(p, [item("dwelling", 20000, 6300)])
        # 150,000 / 200,000 = 75% of 20,000 = 15,000 in full; ACV 13,700 now.
        self.assertEqual((s.pay_now, s.pay_full), (D("12700.00"), D("14000.00")))

    def test_eighty_percent_rule_needs_the_replacement_cost(self):
        s = settle(ho_policy("ho-802"), [item("dwelling", 20000, 6300)])
        self.assertTrue(any("80%" in x for x in s.issues))

    def test_ho803_small_loss_paid_at_replacement_cost_now(self):
        s = settle(ho_policy("ho-803"), [item("personal_property", 1400, 600)])
        self.assertEqual(s.pay_now, D("400.00"))       # 1,400 - 1,000 deductible, no holdback
        s = settle(ho_policy("ho-803"), [item("personal_property", 3000, 1000)])
        self.assertEqual((s.pay_now, s.pay_full), (D("1000.00"), D("2000.00")))

    def test_rc_typed_into_the_claim_without_an_endorsement_is_flagged(self):
        p = Policy.from_dict({"form": HO, "limits": {"dwelling": 100000}, "settlement": {"dwelling": "rc_holdback"},
                              "deductible": {"amount": 1000}})
        self.assertTrue(any("no replacement-cost endorsement" in x for x in p.issues))


class OtherForms(unittest.TestCase):
    def test_tenant_has_no_vacancy_exclusion(self):
        self.assertEqual(run({"cause": "theft", **OK, "vacant_days": 200}, TENANT).verdict, "covered")
        self.assertEqual(run({"cause": "theft", **OK, "vacant_days": 200}, HO).verdict, "not_covered")

    def test_tenant_power_surge_is_carved_out_of_fire_and_lightning(self):
        w = run({"cause": "power_surge", **OK}, TENANT)
        self.assertEqual(w.verdict, "not_covered")
        self.assertIn("I.perils.1", [s.clause for s in w.steps])

    def test_tenant_flood_gives_back_theft_not_smoke(self):
        self.assertEqual(run({"cause": "flood", "ensuing": ["theft"], **OK}, TENANT).verdict, "partly_covered")
        self.assertEqual(run({"cause": "flood", "ensuing": ["smoke"], **OK}, TENANT).verdict, "not_covered")

    def test_one_deductible_for_every_peril(self):
        m = load_map(TENANT)
        self.assertEqual(m["deductibles"]["wind_hail"], m["deductibles"]["all_other"])

    def test_condo_unit_improvements_are_covered_property(self):
        self.assertEqual(run({"cause": "fire", "damaged": ["unit_improvements"], **OK}, CONDO).verdict, "covered")


@unittest.skipIf(any(load(f) is None for f in (TENANT, CONDO)), "Tenant/Condo forms not fetched")
class AgainstTheForms(unittest.TestCase):
    def test_every_cited_clause_exists(self):
        for f in (TENANT, CONDO):
            clauses = load(f)
            self.assertEqual(sorted(a for a in map_clauses(load_map(f)) if a not in clauses), [], f)


def _letters(s: str) -> str:
    return re.sub(r"[^a-z]", "", s.lower())


class EndorsementWords(unittest.TestCase):
    """Each quoted clause must be in the endorsement's own text. The PDF's 'SPECIMEN' watermark
    leaves stray capitals in the extracted text, so the check compares letters only and lets a few
    stray ones sit between the quote's letters."""

    def test_quotes_match_the_downloaded_text(self):
        checked = 0
        for eid in endorse.known():
            txt = POLICIES / "tx" / f"tfpa-{eid}.txt"
            if not txt.exists():
                continue
            # The watermark's letters come out as stray capital "words": "outside the E slab".
            raw = re.sub(r"(?<![A-Za-z])(SPECIMEN|SPECIME|SPEC|IM|N|E|C|P|S)(?![a-z])", " ", txt.read_text(encoding="utf-8"))
            source = _letters(raw)
            for addr, words in endorse.load(eid)["clauses"].items():
                q = _letters(words)
                pattern = ".{0,12}".join(re.escape(q[i:i + 12]) for i in range(0, len(q), 12))
                self.assertRegex(source, pattern, f"{addr} is not in {txt.name}")
                checked += 1
        if not checked:
            self.skipTest("no endorsement text fetched (python -m golem.ingest.policy fetch tfpa-ho-400 ...)")


class Weather(unittest.TestCase):
    def test_the_may_2024_houston_derecho_is_on_record(self):
        wc = wx.check("TX", "Harris", "2024-05-16", "wind")
        self.assertEqual(wc.status, "corroborated")
        self.assertIn("1188414", [e.event_id for e in wc.events])

    def test_hail_size_is_reported(self):
        self.assertEqual(wx.check("TX", "Denton", date(2024, 3, 14), "hail").largest_hail, 3.5)

    def test_forecast_zones_match_their_county(self):
        wc = wx.check("TX", "Brazoria", "2024-06-19", "wind")
        self.assertIn("Brazoria Islands", [e.area for e in wc.events])

    def test_no_record_is_not_a_denial(self):
        wc = wx.check("TX", "Tarrant", "2024-08-14", "hail")
        self.assertEqual(wc.status, "no_record")
        self.assertIn("not a reason to deny", wc.note)

    def test_not_checked_without_county_or_outside_the_years(self):
        self.assertEqual(wx.check("TX", None, "2024-05-16", "wind").status, "not_checked")
        self.assertEqual(wx.check("TX", "Harris", "2019-05-16", "wind").status, "not_checked")
        self.assertEqual(wx.check("TX", "Harris", "2024-05-16", "theft").status, "not_checked")

    def test_no_record_asks_a_senior_to_review_not_decide(self):
        e = esc.assess(weather=wx.check("TX", "Tarrant", "2024-08-14", "hail"))
        self.assertEqual([t.code for t in e.triggers], ["weather_unconfirmed"])
        self.assertFalse(e.escalate)


class LatePayment(unittest.TestCase):
    def test_paid_in_time_no_interest(self):
        e = tppca.compute("2024-04-15", [{"date": "2024-04-30", "amount": 5000}], 5000)
        self.assertFalse(e.exposed)
        self.assertEqual(e.interest, D("0.00"))

    def test_nothing_paid_runs_from_day_sixty(self):
        e = tppca.compute("2024-06-20", [], D("13193.78"), "2025-01-21")
        self.assertEqual(e.deadline, date(2024, 8, 19))
        # 13,193.78 x 18% x 155 / 365
        self.assertEqual(e.interest, D("1008.51"))

    def test_timely_partial_payment_still_owes_on_the_shortfall(self):
        e = tppca.compute("2024-06-10", [{"date": "2024-07-01", "amount": 6000},
                                         {"date": "2024-12-10", "amount": 12000}], 18000)
        # 12,000 unpaid from 9 Aug to 10 Dec 2024 (123 days) at 18%.
        self.assertEqual(e.interest, D("727.89"))
        self.assertTrue(any("Hinojos" in c for c in e.cites))

    def test_award_owed_is_award_less_deductible(self):
        claim = {"state": "TX", "events": {"all_items_received": "2024-06-20"},
                 "appraisal": {"award_amount": 22699.78}, "policy": {"deductible": {"amount": 9506}}}
        self.assertEqual(tppca.owed_for_claim(claim), D("13193.78"))

    def test_only_texas(self):
        self.assertIsNone(tppca.for_claim({"state": "FL", "events": {"all_items_received": "2024-01-01"}, "owed": 1}))


class GroundedClaims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claims = practice.load(practice.GROUNDED_DIR)

    def test_there_are_enough(self):
        self.assertGreaterEqual(len(self.claims), 40)

    def test_each_names_a_county_and_its_grounding(self):
        for c in self.claims:
            self.assertTrue((c.get("location") or {}).get("county"), c["id"])
            self.assertTrue(c.get("grounded_in"), c["id"])
            self.assertIsNone(c["review"]["reviewed_on"], c["id"])

    def test_documents_exist(self):
        base = practice.GROUNDED_DIR
        for c in self.claims:
            for name in c["documents"]:
                self.assertTrue(Path(base / c["documents_dir"] / name).exists(), f"{c['id']}: {name}")

    def test_golem_agrees_with_every_answer(self):
        for c in self.claims:
            with self.subTest(claim=c["id"]):
                r = practice.score(c)
                self.assertEqual(r.problems, [])


if __name__ == "__main__":
    unittest.main()

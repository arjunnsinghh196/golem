# Grounded claims

44 claims built on real public records, so the facts that can be real are real.

**What is real in each claim:**
- **The storm.** It is a NOAA Storm Events record, quoted in the file's `05-weather-noaa.txt`:
  - the event id, county or forecast zone, and time;
  - the hail size or wind gust;
  - NOAA's own narrative.
- **The policy.** It is the Texas FAIR Plan Homeowners, Tenant or Condominium form, with the real
  TFPA endorsements:
  - HO-140, which takes wind and hail out on the coast;
  - HO-400 and HO-401, sudden water discharge capped at $5,000;
  - HO-802, HO-803 and HO-804, replacement cost.
- **The late-payment claims.** They follow Texas court decisions:
  - `GR-TPPCA-101` uses the amounts the court reported in *Texas FAIR Plan Ass'n v. Ahmed*,
    No. 14-20-00585-CV (Tex. App.—Houston [14th Dist.] 2022): estimate $1,091.47, deductible
    $9,506, appraisal award $22,699.78. Its dates are illustrative.
  - `GR-TPPCA-102` follows the rule in *Hinojos v. State Farm Lloyds* (Tex. 2021), with fictional
    amounts.

**What is fictional, on purpose:**
- policyholders, street addresses and policy numbers;
- estimate line items.

No real policyholder's file is used, and none may be added here (see `../../README.md`).

## The answers

**Who wrote them:**
- The answers are Claude's reasoning from the form and endorsement text.
- The amounts come from `tools/grounded/arith.py`, which was written separately from `golem/payout.py`.
- None has been reviewed by a licensed adjuster. Each file says so in `review`.

**What each answer gives, beyond the practice claims:**
- `amount_full`: what is owed once repairs are done, under replacement cost.
- `triggers`: escalation codes Golem must raise, such as `weather_unconfirmed`.
- `interest`: the statutory interest to date.

## The groups

| Group | Claims | What they test |
|---|---|---|
| Hail and wind on real storm days | GR-HAIL-1xx, GR-WIND-1xx | ACV, HO-802, HO-804 roofs at ACV, the 80% rule, HO-803 and its $1,500 rule, supplements, under-deductible, over authority |
| The coast | GR-COAST-1xx | HO-140 denies wind and hail and refers to TWIA; storm surge is excluded anyway; Galveston without HO-140 is covered |
| No weather record | GR-NOREC-1xx | Hurricane Beryl in Houston is missing from NOAA's file, so Golem asks for a weather report instead of denying |
| Water | GR-WATER-1xx | HO-400 covers sudden discharge and its cap applies per policy period; the leak source is not paid; slow leaks, slab leaks and sewer backup are excluded; freezing turns on whether the heat was on (real Jan 2024 freeze) |
| Tenant | GR-TEN-1xx | No vacancy exclusion; power surge is carved out; flood is excluded; HO-401 |
| Condominium | GR-CONDO-1xx | Unit additions at replacement cost, special limits, surface water, HO-401 |
| Late payment | GR-TPPCA-1xx | Ahmed and Hinojos, plus a control paid on time |

## Run them

```
golem-practice --dir data/claims/grounded --all
python tools/grounded/gen.py        # rebuild from tools/grounded/claims.py
```

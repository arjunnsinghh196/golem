# Indian claims

33 home claims worked under Indian rules. The facts that can be real are real.

**What is real in each claim:**
- **The weather.** These are India Meteorological Department records, quoted in the claim's
  `04-imd-weather.txt` with the IMD document and page:
  - Cyclone Michaung: rain and wind in Chennai, Tiruvallur, Chengalpattu, Kancheepuram, Nellore
    and Bapatla, December 2023;
  - Cyclone Biparjoy: Kutch, Devbhumi Dwarka and Jamnagar, June 2023.
- **The policy.** It is the Bharat Griha Raksha standard wording, as filed by New India Assurance
  (UIN IRDAN190RP0010V02202021).
- **The timelines, interest and penalties.** They come from the IRDAI Master Circular on
  Protection of Policyholders' Interests, 2024, and the RBI Bank Rate.

**What is fictional, on purpose:**
- policyholders, addresses and policy numbers;
- surveyors, the FIRs and fire brigade reports;
- line-item amounts.

No real policyholder's file is used, and none may be added here.

## The answers

**Who wrote them:**
- The answers are Claude's reasoning from the wording and the circular.
- The amounts come from `tools/india/arith.py`, which was written separately from
  `golem/payout.py` and `golem/irdai.py`. It works interest day by day, while Golem works it rate
  period by rate period.
- None has been reviewed by a licensed surveyor or claims manager. Each file says so in `review`.

On top of the usual fields, `delay_money` is the IRDAI interest plus penalties owed to date.

## The groups

- **Michaung** (13): Chennai flood claims covering:
  - built-in contents and the fee and debris caps;
  - a car in the stilt parking (F.6);
  - jewellery with and without the Valuable Contents cover;
  - looting within 7 days of the flood, which is paid, against a burglary three weeks later, which
    is denied;
  - a late survey report with interest;
  - a holiday home;
  - underinsurance waived;
  - a loss over the sum insured;
  - late intimation;
  - two Andhra wind claims.
- **Biparjoy** (7): Kutch, Dwarka and Jamnagar claims covering:
  - roof damage, rooftop solar and a compound wall;
  - loss of rent;
  - a total loss;
  - an undeclared extension (F.11);
  - a wind claim with no IMD record, which is asked about, not denied.
- **Other** (13):
  - an LPG fire;
  - a short-circuited TV, which is denied, and an AC fire that spread, which is paid in part;
  - an overhead tank burst against slow seepage;
  - subsidence from excavation against a natural landslide;
  - malicious damage against an unlawful occupier;
  - a vehicle impact;
  - mysterious disappearance;
  - arson by the insured, which goes to a senior;
  - an Ombudsman award paid 15 days late.

Regenerate with `python -I tools/india/gen.py`. Score with
`python -m golem.eval.practice --dir data/claims/india`.

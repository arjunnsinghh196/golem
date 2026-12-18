# Golem data

Everything here is either public law, public policy filings, or practice claims we write
ourselves. **No real policyholder data goes in this folder or this repo**, ever. Real design-partner
files will live in a separate, access-controlled store under a data agreement.

## sources/: the law

Statute text the rule files cite. Each file starts with where it came from and when.

| File | What | Status |
|---|---|---|
| `tx-insurance-code-542-subch-b.txt` | Texas prompt payment of claims, ss. 542.051–542.061 | Mirror text (May 2025). Check the official site for 2025 amendments |
| `tx-government-code-662.003.txt` | Texas holidays | Mirror text. Check the official site |
| `fl-statutes-627.70131.txt` | Florida claim acknowledgement, investigation, pay or deny | Official 2026 text |
| `fl-statutes-683.01.txt` | Florida legal holidays (reference only; Florida deadlines count calendar days) | Official 2026 text |
| `fl-statutes-627.7011.txt` | Florida replacement cost: first payment at least ACV less deductible; no holdback on a total loss | Official 2026 text |
| `irdai-master-circular-pphi-2024-extract.txt` | India: IRDAI Master Circular on Protection of Policyholders' Interests, 2024 (IRDAI/PP&GR/CIR/MISC/117/9/2024), Part C sections V–VI and Ch. VII para 25 | Official text, from irdai.gov.in |

**India: the RBI Bank Rate.** `golem/rules/in.yaml` holds the Bank Rate (= the MSF rate) with the
date each rate took effect, for interest under the IRDAI circular. Check it against RBI's policy
statements before relying on it, and add each new rate when the MPC changes it. `bank_rate_checked`
records when it was last checked.

**Still to collect for the coverage walk (Achievement 1):**
- Texas Insurance Code ch. 541 (unfair practices) and the TDI claim rules in 28 TAC ch. 21.
- Florida s. 626.9541(1)(i) (unfair claim settlement practices) and s. 627.70132 (notice of claim deadlines for policyholders).
- The NAIC Unfair Claims Settlement Practices Model Act.

## sources/uscis/: the N-400 (naturalization) rulebook

The primary sources for the Immigration Desk eligibility walk, as data. `index.yaml` records each
one — the statute (INA §§312/316/319 = 8 U.S.C. §§1423/1427/1430, from GPO's govinfo), the regulation
(8 CFR parts 312/316/319/334, from the eCFR versioner API, pinned to a date), the USCIS Policy Manual
(Vol. 12 Part D, public HTML), and the official Form N-400 instructions (PDF) — with its source URL,
edition and sha256.

- `python -m golem.ingest.rulebook fetch-all` downloads each, checks the checksum, and parses it into
  addressed, citable clauses (e.g. `ina-316.a`, `8cfr-316.5.c.1.i`, `pm-12-d-4.A.p1`).
- The downloaded bytes, extracted text and parsed clauses are gitignored; only `index.yaml` is
  committed, so the repo doesn't redistribute anyone's document and the checksum proves a re-fetch
  matches. **We never hand-type statutory or regulatory text.**

## cases/naturalization/: practice N-400 cases

Fictional applicants (no real data), each with the facts and the hand-computed expected verdict and
day counts. They prove the eligibility walk the way the practice claims prove coverage; the tests run
them without a network.

## policies/: homeowners policy forms (to collect)

Carriers file their policy forms with each state. The filings are public.
- **Where:** SERFF Filing Access (filingaccess.serff.com). Pick Texas or Florida, then search
  homeowners filings by carrier. Download the policy form and its endorsements.
- **Target:** 5–10 forms across Texas and Florida, from a mix of large carriers and regional
  insurers, plus the common endorsements (water backup, roof surfacing, ordinance or law,
  windstorm or hurricane deductible).
- **Save as** `policies/<state>/<id>.pdf`, with an entry in `policies/index.yaml`: issuer, form,
  edition date, source URL (or SERFF filing number), sha256 and the date downloaded.
  `python -m golem.ingest.policy fetch <id>` then checks the file and splits it into clauses.
- The PDFs and extracted text are gitignored: only the index is committed, so the repo doesn't
  redistribute anyone's form. Anyone can fetch the same file and the checksum proves it matches.
- **In so far:**
  - Forms:
    - `tfpa-ho-2024-10`, the Texas FAIR Plan Homeowners policy (checksum matched again on
      18 Dec 2026, so it is still the live edition);
    - `tfpa-tenant-2025-04` (Tenant);
    - `tfpa-condo-2025-03` (Condominium).
  - Endorsements HO-140, HO-400, HO-401, HO-802, HO-803 and HO-804 (`kind: endorsement`). Their
    coverage rules and quoted words are in `golem/rules/endorsements/`.
- **Not yet:**
  - The TFPA Dwelling policy: its layout needs parser work.
  - The other TFPA endorsements (liability, community property, animals), which the property walk
    doesn't use.
  - Florida Citizens HO-3: Citizens does not post its form.
- **India:** `nia-bgr-2021`, the Bharat Griha Raksha standard wording as filed by New India
  Assurance (`policies/in/`, `parser: bgr`).
  - IRDAI made this a standard product, so other insurers' Bharat Griha Raksha wordings should
    follow the same clauses. Copies from Digit, IFFCO Tokio, Tata AIG, SBI General and Universal
    Sompo were downloaded, but not yet compared clause by clause: check one before using this map
    for another insurer.
  - Known issue: in B.6 and B.14 the two table columns interleave in the quoted text. The
    addresses are right.

## weather/: NOAA storm records

`storm-events-tx-fl.csv` is an extract of NOAA's Storm Events Database (public domain):
- Texas and Florida, 2024–2025;
- property-relevant event types only: hail, wind, tornado, tropical, flood, surge, lightning,
  wildfire, freeze.

It was built by `tools/noaa/extract.py` from these NCEI files (sha256):
- `StormEvents_details-ftp_v1.0_d2024_c20261119.csv.gz` (c8cd847a…1cfb)
- `StormEvents_details-ftp_v1.0_d2025_c20261119.csv.gz` (dfa46274…39b9)

It is incomplete: NOAA has no Harris County entry for Hurricane Beryl (8 Jul 2024). So a missing
record is a reason to order a weather report, never to deny.

`imd-events-in.csv` has the same columns and holds India Meteorological Department records, entered
by hand. Each row cites its IMD document and page:
- **Cyclone Michaung (Dec 2023):** 24-hour rainfall to 0830 IST on 4 Dec in Chennai, Tiruvallur,
  Chengalpattu and Kancheepuram, and wind at Nellore and Bapatla. From IMD press releases and the
  RSMC bulletins.
- **Cyclone Biparjoy (June 2023):** wind and rain at landfall in Kutch, Devbhumi Dwarka and
  Jamnagar. From IMD's review in Mausam 75(3), July 2024.
- Areas are districts (`area_type: D`); magnitudes are in cm or kmph.
- It covers named events only, so "no record" in India means ask for the district weather record.

## Court decisions

Read through search, not stored here. Justia, CourtListener and search.txcourts.gov all refuse
automated reads. CourtListener needs an API token, which needs an account.

Cited in `golem/tppca.py`:
- *Barbara Technologies v. State Farm Lloyds*, 589 S.W.3d 806 (Tex. 2019)
- *Ortiz v. State Farm Lloyds*, 589 S.W.3d 127 (Tex. 2019)
- *Hinojos v. State Farm Lloyds*, 619 S.W.3d 651 (Tex. 2021)
- *Texas FAIR Plan Ass'n v. Ahmed*, No. 14-20-00585-CV (14th COA 2022)

Read the full opinions before relying on them.

## claims/: practice claims

- `TEMPLATE.yaml` is the format. One file per claim, in `claims/practice/`.
- **Who writes them:** the reviewing adjuster (retired or licensed, about $75/hr), with us.
  Each claim has the facts, the documents in the file, the handling dates, and the right
  answer with the clauses it rests on, plus the traps a new adjuster would fall into.
- **How many:** 60 to start (water, wind, hail, theft; Texas and Florida).
- **The test set:** as soon as 60 exist, move 30 at random into `claims/heldout/` and **never use
  them while building**. They only ever go through `golem/eval`. Record the split date here.
- `india/` holds 33 Indian home claims under Bharat Griha Raksha, with real IMD weather and the
  IRDAI timelines (see `claims/india/README.md`).
- `examples/` holds demo claims for the deadline tool. Their facts are illustrative and their
  answers are not reviewed.

## review/: the adjuster's check

- `deadline-scenarios.yaml` lists the scenarios. Add more freely; never change one to make the
  engine pass.
- `python -m golem.review_sheet` writes `deadline-review.csv`. The adjuster fills in the last two
  columns. Every "N" becomes a test case before the code is fixed.

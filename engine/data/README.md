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

**Still to collect for the coverage walk (Achievement 1):**
- Texas Insurance Code ch. 541 (unfair practices) and the TDI claim rules in 28 TAC ch. 21.
- Florida s. 626.9541(1)(i) (unfair claim settlement practices) and s. 627.70132 (notice of claim deadlines for policyholders).
- The NAIC Unfair Claims Settlement Practices Model Act.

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
- `examples/` holds demo claims for the deadline tool. Their facts are illustrative and their
  answers are not reviewed.

## review/: the adjuster's check

- `deadline-scenarios.yaml` lists the scenarios. Add more freely; never change one to make the
  engine pass.
- `python -m golem.review_sheet` writes `deadline-review.csv`. The adjuster fills in the last two
  columns. Every "N" becomes a test case before the code is fixed.

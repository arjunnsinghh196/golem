# Golem engine

The part of Golem that does the work. Built step by step against `../achievements.md`.

## What works today

**1. Claim-handling deadlines** for Texas and Florida homeowners claims (Achievement 2).
Give it a claim's dates; it tells you every statutory deadline, the safe date to act by, and
whether each one is met, open, overdue or missed, with the statute section behind each.

```
python -m golem.deadlines data/claims/examples/tx-water-001.yaml --as-of 2027-01-20
python -m golem.deadlines data/claims/examples/fl-wind-001.yaml --as-of 2027-02-05
```

**2. Payout maths** (Achievement 2). Give it the policy and the estimate; it works out
replacement cost, depreciation, actual cash value, the deductible, limits, what's payable now and
what's held back until repairs are done, step by step. The maths runs on ISO coverage letters
(A dwelling, B other structures, C personal property, D loss of use), but a form can rename them
for display: the TFPA form, for one, calls personal property "Coverage B", so its table says so
while the sums are unchanged. A form sets this with `coverage_labels` in its map; a claim file can
override with `policy.coverage_labels`.

```
python -m golem.payout data/claims/examples/tx-water-001.yaml      # ISO names
python -m golem.payout data/claims/examples/tx-rain-tfpa-001.yaml  # TFPA names (Coverage B = contents)
```

**3. The adjuster's review sheet.** 42 deadline scenarios aimed at the hard cases (holidays,
year end, weekends, every variant), one row per deadline, with blank columns to mark right or wrong.

```
python -m golem.review_sheet      # writes data/review/deadline-review.csv
```

**4. Coverage walk** (Achievement 1). Reads a policy form into addressed clauses
(`I.perils.3.b`), then walks a claim through it the way an adjuster does: covered property,
sudden and accidental, a covered peril and its carve-outs, exclusions and what they give back,
limits, the deductible, how it settles, and the policyholder's duties. Every step cites a clause
and quotes the form. Facts it needs but doesn't have become questions.

```
python -m golem.ingest.policy fetch tfpa-ho-2024-10     # once per machine: download and parse
python -m golem.reason.coverage data/claims/examples/tx-rain-tfpa-001.yaml   # covered: wind made the opening
python -m golem.reason.coverage data/claims/examples/tx-leak-tfpa-001.yaml   # the trap: no plumbing peril
```

**5. Facts from documents.** Reads the claim's documents (first notice of loss, inspection
notes) and fills in the facts the coverage walk needs, each with the document it came from and a
word-for-word quote. Code checks every quote is really in that document and drops any fact whose
quote isn't; where documents disagree, it says so. Facts typed into the claim file override
what it reads, so an adjuster's correction always wins.

Two providers, same quote check either way:

- **Groq** (open models, default `openai/gpt-oss-120b`): set `GROQ_API_KEY`. No extra package.
  Change the model with `GOLEM_GROQ_MODEL`; it needs strict JSON-schema support on Groq.
- **Anthropic** (Claude Opus 5.5): `pip install anthropic`, then `ant auth login` or set
  `ANTHROPIC_API_KEY`.

Pick with `--provider=groq` or `--provider=anthropic`, or `GOLEM_LLM`. With neither, Golem uses
Groq when only `GROQ_API_KEY` is set.

```
python -m golem.reason.facts data/claims/examples/tx-roof-tfpa-001.yaml --provider=groq
python -m golem.reason.coverage data/claims/examples/tx-roof-tfpa-001.yaml --from-documents --provider=groq
```

The documents go to the provider's API, so use practice claims only until a data agreement covers
real files. The tests use stand-ins for both providers. It has been run live on Groq (14 Dec) on
the two TFPA examples and read both correctly: the rain claim comes back covered (wind made the
opening), the roof claim comes back roof wear with the mould and the storm-vs-wear conflict flagged.
Groq's free tier allows only 8,000 tokens a minute and each document call is ~7k, so a rate-limit
(HTTP 429) is waited out and retried. Broader accuracy is measured on practice claims (Achievement 3).

**6. Eval: Golem vs the plain-prompt baseline** (Achievement 3, plan.md s.5). The question that
decides whether there's a product: does Golem beat the same model with the same documents and a
plain prompt? For every scored practice claim (one with an `answer` section, see
`data/claims/TEMPLATE.yaml`) this runs both and reports four numbers for each — decision agreement,
citation accuracy, escalation recall and false-escalation rate — against the gate in plan.md s.5.

```
python -m golem.eval data/claims/examples --provider=groq
```

Built and tested with stand-ins. Both sides call the model once per claim, so a real run needs
`GROQ_API_KEY` and, past a few claims, a paid Groq tier. The numbers only mean something on
adjuster-reviewed claims; the two example claims carry provisional, unreviewed answers so the
command has something to score.

**6b. Golden eval — the deterministic regression gate** (`golem.eval.golden`). The harness above
scores the model-driven fact extraction. This scores the part that is *not* the model: the coverage
walk run on explicit facts, the deadline maths and the payout maths. It runs a versioned, hand-
authored answer key (`data/eval/golden.yaml`) with no API key and no model call, reproducible to the
cent and the day, so it belongs in CI as a regression gate.

```
python -m golem.eval.golden           # or: golem-golden
```

Each case names a `kind` (coverage, deadlines or payout), explicit inputs, the expected outcome, and
`cites` — the form clause or statute (in `data/sources/`, `golem/rules/`) the outcome rests on, so a
reviewer checks the answer against the law, not against anyone's say-so. This is the "source-grounded
+ spot-check" ground truth in practice. A failing case means an outcome moved: if on purpose, update
the expected value and bump `version`. `tests/test_golden.py` requires the whole set to pass.

Coverage cases can also pin which deductible the walk picks (`expect.deductible: wind_hail` or
`all_other`, the map's keys), and payout cases can state `prior_payments`. Check a new case against
the clause *text* in the parsed form, not only the coverage map: the map can be wrong, and the golden
set is how that gets caught.

**6c. Practice claims — whole files, end to end** (`golem.eval.practice`). The golden set checks one
piece at a time. `data/claims/practice/` holds 92 fictional TFPA claims, each with its documents
(declarations, first notice, inspection, estimate, police or weather reports) and a decision written
from the form text: decision, amount, deductible, cited clauses and whether a senior must decide.
`golem-practice` works every one end to end (walk, deadlines, payout, escalation) as of the claim's
own `as_of` date and reports each disagreement. `tests/test_practice.py` requires all of them to
agree. The decisions are not adjuster-reviewed; see the folder's README. The generator is in
`tools/practice/`.

```
golem-practice          # or: python -m golem.eval.practice [--all]
```

Two things this added to the engine:
- **Two deductibles.** A policy can list `deductibles: {wind_hail: ..., all_other: ...}`, and the
  payout takes the one the coverage walk chose.
- **Special limits.** A form map's `special_limits` (TFPA Coverage B: money $100, valuable papers
  $500, theft of jewelry/watches/furs $500, business property $2,500) cap any estimate line that
  names its category with `special_limit:`. An exclusion marked `senior:` in the map (TFPA
  intentional loss) makes the file a senior's call.

**6d. Real sources: endorsements, two more forms, NOAA weather, late-payment interest.**
Built from documents downloaded from the issuers and the government, not written by us:

- **Endorsements** (`golem/endorsements.py`, `golem/rules/endorsements/`). A claim lists
  `policy.endorsements`; the walk and the payout apply them and cite their clauses. Each file keeps
  the endorsement's own words, and a test checks them against the downloaded PDF text.
  - **HO-140** removes windstorm and hail on the coast. Wind, hail and wind-driven rain are denied,
    and the file is referred to TWIA.
  - **HO-400 / HO-401** add Peril 9, sudden discharge of water:
    - capped at $5,000 for the policy period, less earlier Peril 9 payments
      (`policy.peril_paid_this_period`);
    - the leaking pipe or appliance is not paid (estimate line `leak_source: true`);
    - excludes slow leaks, below-slab leaks and deterioration, and freezing unless the heat was kept
      on.
  - **HO-802 / HO-804** pay the dwelling at replacement cost, actual cash value until repaired.
    - HO-804 keeps the roof covering at ACV (`roof_covering: true`); both keep fences, carpet and
      awnings at ACV (`acv_only: true`).
    - The 80% insurance-to-value share needs `policy.dwelling_replacement_cost`.
  - **HO-803** pays contents at replacement cost, and pays it at once at or under $1,500.
  - If a claim types in replacement cost on a form that settles at ACV without such an endorsement,
    the payout flags it.
- **TFPA Tenant and Condominium forms** (`tfpa-tenant-2025-04`, `tfpa-condo-2025-03`): their own
  maps, with these differences from Homeowners:
  - no vacancy exclusion;
  - electrical damage is carved out of Fire and Lightning;
  - flood gives back fire, explosion and theft, but not smoke;
  - one deductible;
  - Condo only: the unit's alterations and fixtures at replacement cost.
- **NOAA weather check** (`golem/weather.py`, `golem-weather TX Harris 2024-05-16 wind`). It looks up
  a wind, hail, flood or freeze claim's county and date in NOAA's Storm Events Database:
  - The extract covers Texas and Florida, 2024–2025, 10,661 events, built by `tools/noaa/extract.py`.
  - "No record" raises a *review*, never a denial. NOAA's file, for one, has no Harris County entry
    for Hurricane Beryl.
  - A claim needs `location.county`.
- **Texas late-payment interest** (`golem/tppca.py`): 18% a year on what was owed and unpaid after
  day 60 (ss. 542.058, 542.060).
  - It follows *Barbara Technologies* and *Ortiz* (Tex. 2019): paying an appraisal award doesn't end
    the exposure.
  - It follows *Hinojos* (Tex. 2021): a timely partial payment doesn't stop interest on the rest.
  - It cites *Texas FAIR Plan v. Ahmed* (14th COA 2022) for a TFPA claim.
  - Exposure makes the file a senior's call.
- **44 grounded claims** (`data/claims/grounded/`, generator `tools/grounded/`): real NOAA storms,
  real forms and endorsements, and late-payment claims built on the court decisions. Golem agrees on
  all 44 (`golem-practice --dir data/claims/grounded`); see that folder's README.

**7. Work a file end to end** (Achievement 4, the demo spine). Composes the pieces above for one
claim — facts → coverage walk → deadlines → payout — into a single adjuster worksheet, with a
"needs attention now" list at the top (urgent or missed deadlines, open questions, confirm-before-
paying flags). With `--letters` it also drafts the two letters an adjuster sends: a
missing-documents request and a coverage letter, each citing the clauses behind it. The letters are
drafts with placeholders for the firm and the adjuster — they name no real insurer and are for a
licensed adjuster to review and sign.

```
python -m golem.workfile data/claims/examples/tx-rain-tfpa-001.yaml --as-of 2027-04-25 --letters
python -m golem.workfile data/claims/examples/tx-roof-tfpa-001.yaml --from-documents --provider=groq --letters
```

**8. The decision trail** (Achievement 4's audit log; Achievement 9's correction data). Records
what Golem recommended and what the adjuster did with it — an approval, or a correction with the
reason — to an append-only log. The log is a hash chain: each line carries the SHA-256 of the line
before it, so altering, inserting or removing any past line breaks the chain and `--show` reports
it. Corrections (where the adjuster overruled Golem) are the training signal for Achievement 9. The
log is gitignored: claim decisions stay local.

```
python -m golem.audit data/claims/examples/tx-rain-tfpa-001.yaml --decision pay --by maya --reason "agrees with the walk"
python -m golem.audit --show --log data/audit/decisions.jsonl
```

**9. The workbench** (Achievement 4, the demo). A thin web app over everything above. `golem/web/`
is a FastAPI layer that reshapes what the engine already produces (it decides nothing), and
`engine/web/` is the React/Vite front end. It looks like one cream window on watercolor paper:
- **Around it:** the same header as before (logo, search, notifications, settings, account) and the same footer.
- **The window:** a title bar, the practice queue down the left (one card per chosen claim, with a
  dot for its state), and one claim on the right.
- **The claim:** a header, then three cards that tell the file at a glance:
  - **file facts:** the policyholder's words, quoted verbatim from the notice of loss;
  - **coverage walk:** what decided it, the clause, and the recommended path with the amount;
  - **deadlines & payout:** the next or missed deadline and what's payable now.
- **The full file below:** who decides, what needs attention, reading documents, the clause-by-clause
  walk with quotes, the deadlines table, the payout table, the adjuster's decision and the draft
  letters.

Cream is the default palette. The header's sun/moon switch turns on the dark cocoa theme, and the choice is remembered.

```
pip install -r golem/web/requirements.txt    # once
python -m uvicorn golem.web.app:app           # the API, on http://127.0.0.1:8000
# then, in another shell, from engine/web:
npm install && npm run dev                    # the UI, on http://localhost:5173 (proxies /api to :8000)
```

Documents you upload go to the model provider, so use practice claims only. Uploaded documents and
the audit log stay local (gitignored). See `engine/web/README.md` for the endpoints and layout.

**10. Which clauses a claim engages.** The coverage walk (4) decides the verdict; `golem.retrieve`
answers a narrower, reusable question over the *same* form map: given a claim's facts, which clauses
are in play, and in what state — settled by the facts, or still open on a fact we're missing. It's a
"what does this file touch in the form?" index that feeds escalation (11) and a by-hand check that
the map has an address for every fact a claim raises.

```
python -m golem.retrieve data/claims/examples/tx-rain-tfpa-001.yaml
```

**11. Who decides** (Achievement 4; feeds Achievement 3's escalation measures). Golem never
overrules a person. `golem.escalate` reads the worked file — the coverage walk's open questions and
confirm-before-paying flags, the fact reader's document conflicts, the deadline engine's overdue
dates, the payout's soft spots and the handler's authority limit — and turns them into one call with
two levels: **escalate** (a senior *must* decide: facts missing, documents disagree, a statutory
deadline blown, or the amount over authority) and **review** (a senior *should* look: an exclusion
to confirm, a split loss, a payout the engine couldn't fully compute). The worksheet (7) and the
workbench (9) show this at the top, and the eval harness (6) scores its escalate call, so the eval
measures the same logic the product shows. An optional per-claim `settings.authority_limit` turns on
the over-authority check.

**12. India** (a second jurisdiction, built from public documents). A claim with `state: IN` is
worked under Indian rules end to end:
- **The policy.** It is the Bharat Griha Raksha standard home policy, which IRDAI made every insurer
  offer from 1 April 2021, as filed by New India Assurance (UIN IRDAN190RP0010V02202021).
  - `golem/ingest/bgr.py` splits it into 231 addressed clauses (`B.5`, `C.5.f.i`, `G.IV.4.a.i`).
  - `golem/rules/forms/nia-bgr-2021.yaml` maps it:
    - flood, cyclone and earthquake are insured events;
    - theft is covered only within 7 days of an insured event;
    - a short circuit is excluded for that machine only;
    - there is no depreciation and no excess;
    - fees are capped at 5% and debris removal at 2%;
    - contents are built in at 20% of the building sum insured, at most Rs 10 lakh;
    - jewellery is covered only under the optional Valuable Contents cover;
    - underinsurance is waived.
- **The timelines.** `golem/rules/in.yaml` holds the IRDAI Master Circular on Protection of
  Policyholders' Interests, 2024:
  - surveyor appointed within 24 hours;
  - survey report within 15 days;
  - decision within 7 days of the report, or of day 15 if earlier. This does not apply to
    reinstatement-value building cover.
  - complaints resolved in 14 days;
  - an Ombudsman award paid within 30 days.
- **What delay costs.** `golem/irdai.py` works out:
  - interest at the RBI Bank Rate plus 2%, from intimation to payment, at the rate in force each day;
  - Rs 500 a day for a late survey report;
  - Rs 5,000 a day for an unpaid Ombudsman award.
- **Weather.** India Meteorological Department records by district, for Cyclone Michaung (Chennai,
  Dec 2023) and Cyclone Biparjoy (Kutch, June 2023).
- **Currency.** The engine computes in rupees and its command-line output uses Indian grouping
  (₹12,34,567.00), set by the form map's `currency: INR`.
  - The workbench shows every amount in US dollars by default, converted at a stated rate
    (`GOLEM_INR_PER_USD`, default ₹92.14 = $1, the FBIL/RBI reference rate of 17 Dec 2026). Each
    Indian payout states the rate it used.
  - An amount the adjuster types is turned back into rupees before it goes in the audit trail.
  - Quoted rules keep their own figures, such as "Rs 500 a day".
- **Choosing claims.** After sign-in, the workbench asks which claims to work: a short sample,
  India only, US only, or any group or single claim. Only those are worked. "Change claims" in the
  queue reopens the choice.

```
python -m golem.ingest.policy fetch nia-bgr-2021      # once: download and split the wording
python -m golem.workfile data/claims/india/in-flood-107.yaml
python -m golem.irdai data/claims/india/in-flood-107.yaml --as-of 2024-02-15
python -m golem.weather IN Chennai 2023-12-04 flood
python -m golem.eval.practice --dir data/claims/india
```

**13. Immigration Desk — N-400 eligibility** (a second vertical, first slice). The same
rules-as-data + citations shape, pointed at U.S. naturalization. `golem.ingest.rulebook` reads the
primary sources into addressed, citable clauses — the statute (INA §§312/316/319, as codified in
8 U.S.C. §§1423/1427/1430), the regulation (8 CFR parts 312/316/319 and 334.2(b)'s 90-day rule), the
USCIS Policy Manual (Vol. 12, Part D), and the official Form N-400 instructions — with the same
local-bytes + committed-index + sha256 discipline as the policy forms. `golem.reason.eligibility`
then walks an applicant through the eligibility tests: each statutory element is a gate that cites
**and quotes** its source; the date engine (on `golem/calendar.py`) runs the trip ledger → physical-
presence day count (913 days of 5 years, 548 of 3), the 6-to-12-month rebuttable continuous-residence
presumption, the one-year break (with the Form N-470 question), the 90-day early-filing window, the
three-month state-residence rule, and the 50/20 & 55/15 English/civics age exceptions. A missing date
or fact becomes a question; good moral character, attachment and the exam itself are discretionary and
route to `golem.escalate` (11). **Golem never advises the applicant or decides eligibility** —
preparing an application for someone else is the practice of law, so this is a tool for a licensed
attorney or DOJ-accredited representative, who signs.

```
python -m golem.ingest.rulebook fetch-all      # once per machine: download, check, parse the sources
python -m golem.reason.eligibility data/cases/naturalization/nat-5yr-clear.yaml      # meets the tests
python -m golem.reason.eligibility data/cases/naturalization/nat-5yr-trip-13mo.yaml  # a 1-year break; escalates
python -m golem.reason.eligibility data/cases/naturalization/nat-5yr-gmc-trap.yaml   # a GMC trap -> refer to the human
```

Seven hand-computed practice cases under `data/cases/naturalization/` (clear approve; a 7-month trip;
a 13-month trip; physical presence short by one day; the 90-day edge; a 55/15 exception; a GMC trap)
pin the expected verdicts and day counts; `tests/test_eligibility.py` checks them with no network, and
`tests/test_rulebook.py` checks every clause the map cites exists in the parsed sources (when fetched).
The map is `golem/rules/forms/uscis-n400.yaml`; the source index is `data/sources/uscis/index.yaml`.

The first form is the Texas FAIR Plan homeowners policy, a named-perils form. The decision
logic for each form is a map in `golem/rules/forms/`, written from the form's text; a test
checks every clause it cites exists in the parsed form. The claim's facts (`cause`,
`wind_opening`, `vacant_days` and so on) are typed in, or read from the documents (below).

All commands run from `engine/`. On Windows, set `PYTHONIOENCODING=utf-8` if the output shows odd
characters.

## Developing

The engine is a package (`golem-engine`, see `pyproject.toml`). The engine itself needs only the
standard library plus PyYAML; the Anthropic SDK is needed only to read documents live, and the
workbench API needs the `web` extra. An editable install with the dev tools:

```
python -m pip install -e ".[dev,web]"   # from engine/
```

Then, from `engine/`:

```
ruff check .      # lint
mypy              # types (lenient baseline, tightened over time)
pytest -q         # the test suite
```

`pytest` runs the same suite as `python -m unittest discover -s tests -t .`, which still works with
no install (standard library + PyYAML, plus the web deps for the workbench tests) — except the
property-based tests, which need `hypothesis` (in the `dev` extra). Those (`tests/test_*_properties.py`)
assert the invariants of the deadline and payout maths over hundreds of generated claims: the safe
act-by date never falls after the legal due date and always on a business day, money stays exact to
the cent, nothing pays below zero or above a limit, the holdback is never negative. CI
(`.github/workflows/ci.yml`) runs ruff, mypy and pytest on Python 3.12 and 3.13, and builds and
lints the web app, on every push and pull request.

### Configuration, errors, logging

One module reads the environment: `golem/config.py` (`get_settings()`), so keys, model choice, log
level and paths come from one documented place instead of scattered `os.environ` reads. Settings are
read fresh each call, so a test can patch the environment and see the change. The variables:

| variable | what it sets | default |
| --- | --- | --- |
| `GOLEM_LLM` | default provider: `groq` or `anthropic` | inferred from the keys |
| `GROQ_API_KEY` / `ANTHROPIC_API_KEY` | provider keys | — |
| `GOLEM_GROQ_MODEL` / `GOLEM_ANTHROPIC_MODEL` | model ids | `openai/gpt-oss-120b` / `claude-opus-5-5` |
| `GOLEM_GROQ_MAX_RETRIES` / `GOLEM_GROQ_MAX_WAIT` | 429 backoff | `5` / `65`s |
| `GOLEM_LOG_LEVEL` / `GOLEM_LOG_FORMAT` | logging level, `text` or `json` | `INFO` / `text` |
| `GOLEM_AUDIT_LOG` | decision-log path (the JSONL log) | `data/audit/decisions.jsonl` |
| `GOLEM_DATABASE_URL` | data store, `sqlite:///<path>` or `sqlite:///:memory:` | `data/golem.db` |
| `GOLEM_TENANT` | the tenant the workbench serves (until auth lands) | `practice` |
| `GOLEM_DISPLAY_CURRENCY` | how the workbench shows money: `USD` converts rupee claims to dollars; `native` keeps each policy's currency | `USD` |
| `GOLEM_INR_PER_USD` / `GOLEM_FX_DATE` | the rupee rate for that conversion, and its date | `92.14` / `2026-12-17` (FBIL/RBI reference rate) |

Errors the engine raises on purpose live in `golem/errors.py` under one base, `GolemError`
(`ConfigError`, `DataError`, `ProviderError`, and `ExtractionError`/`GroqError`). Library code raises
these instead of `SystemExit`; the CLIs wrap `main` with `golem/cli.py`'s `cli_entry` to print a
clean one-line message and exit 2, and the web API maps them to 503 / 422 / 502. Logging goes
through `golem/log.py` — the engine is silent on import (a `NullHandler`) and an app calls
`configure_logging()` once to turn it on.

### The data store

`golem/store/` is the engine's database: claims, their documents, and the decision trail, in
SQLite today and Postgres-ready by design (all SQL lives in that one package behind a `connect(url)`
seam). Every row belongs to a **tenant** (an adjusting firm or TPA); you don't query for a tenant's
data directly, you take a `TenantStore` that scopes every statement, so one firm can't read or write
another's claims. The `decisions` table keeps the same hash chain the JSONL audit log uses (seq /
`prev_hash` / `entry_hash`), so `TenantStore.verify()` proves the trail is intact. YAML stays the
seed — the practice claims import into a tenant:

```
python -m golem.store --seed          # into data/golem.db, tenant "practice" (idempotent)
```

The workbench API runs off the store: it lists claims from the tenant, works each claim from the
stored record, keeps uploaded documents there, and records every adjuster decision into the tenant's
hash chain (`/api/audit` verifies it). The store opens and seeds itself from the practice YAML on
first use, so `uvicorn golem.web.app:app` just works; `GOLEM_DATABASE_URL` and `GOLEM_TENANT` point
it elsewhere. Until auth lands the API serves one tenant (`GOLEM_TENANT`, default `practice`). The
standalone `golem-audit` CLI still keeps its own JSONL trail for the file-based workflow.

## How it works

- **The rules are data.** `golem/rules/tx.yaml` and `golem/rules/fl.yaml` hold each deadline:
  what starts it, how many days, calendar or business days, the variants (surplus lines, arson,
  conditioned payment), extensions, pauses, and the statute section. Changing a rule means editing
  YAML with the clause that justifies it, not code.
- **The law it comes from is in the repo.** `data/sources/` holds the statute text each rule cites,
  so later steps can quote the exact clause.
- **Dates are calculated, never guessed.** `golem/calendar.py` counts Texas business days, skipping
  weekends and the national and state holidays in Tex. Gov't Code s. 662.003, computed for any year.
- **Two dates for every deadline:**
  - **Due:** the legal date under our reading of the rule.
  - **Act by:** the safe date. It recounts business days without holidays, steps back off weekends
    and holidays, and ignores Florida pauses. No reading of the law gives an earlier date. Urgency
    ("act now") goes by this date.

## Readings we chose (confirm with counsel)

| Rule | What the law leaves open | What we do |
|---|---|---|
| Texas catastrophe extension (s. 542.059(b)) | "15 days": calendar or business? | 15 calendar days, the earlier reading |
| Texas optional holidays (Gov't Code s. 662.003(c)) | Are they "recognized" holidays? | Counted as business days, which gives earlier deadlines |
| Florida late-information pause (s. 627.70131(8)(b)) | Does the pause start on day 10 or day 11? | Day 11, the shorter pause |
| Florida pauses (s. 627.70131(8)) | Do they pause every requirement, or only pay-or-deny? | Every requirement for the due date; the act-by date ignores all pauses |
| Weekend or holiday due dates | Does the deadline roll forward to the next business day? | The due date stays as counted; act-by steps back |
| Deductible and limit (payout) | Take the deductible before or after capping at the limit? | Before, following the ISO HO-3 wording "subject to the applicable limit". Set `deductible_before_limit: false` if the form says otherwise |
| Deductible order (payout) | Which coverage absorbs the deductible first? | A, then B, then C; loss of use and law and ordinance are left out. Set `deductible_applies_to` per form |
| Texas replacement-cost holdback (payout) | No statute like Florida's | Follows the policy's settlement basis |
| Exclusion facts not given (coverage) | Decide, or wait? | The verdict stands, and each unknown becomes a "confirm before paying" check. Unknown peril facts block the verdict instead |
| HO-802/804 80% rule while unrepaired | Does the share cap the ACV payment too? | ACV is paid now but never more than the share of replacement cost |
| HO-400 $5,000 cap across coverages | Which coverage gives way when the cap binds? | Personal property first, then the dwelling (the total is the same) |
| Condo unit additions vs contents | One Coverage B limit for both | Carried as two lines; give each its share of the limit in the claim |
| Weather "no record" | Deny, or ask? | Ask: a senior reviews and a weather report is ordered |
| Late-payment interest | Is a timely partial payment "reasonable" enough (Hinojos)? | Interest is computed on the shortfall; whether it is owed is a senior's and counsel's call |
| India: decision timeline (IRDAI 2024, V.4.5) | "7 days of the survey report or after expiry of 15 days from allocation, whichever is earlier" | Due 7 days after the earlier of the report or day 15 from appointment |
| India: interest (V.3.ii) | Which Bank Rate, when it changes mid-claim? | The rate in force on each day, simple interest, 365-day year |
| India: reinstatement basis (V.4.5) | Which claims are on reinstatement value? | A Bharat Griha Raksha claim with building lines; contents-only claims keep the 7-day timeline |
| India: rare peril carve-outs | Ask on every fire claim whether a public authority ordered the burning? | No: a check before paying (`confirm: true` in the map) |

## What's verified, and what isn't

- **Florida** rules come from the official 2026 Florida Statutes.
- **Texas** rules come from a mirror of the official statutes (texas.public.law, text dated May 2025),
  because the official site is now a JavaScript app that couldn't be fetched. **Check
  statutes.capitol.texas.gov for any 2025 amendments** before showing this to a buyer as definitive.
- All expected dates, amounts and coverage verdicts in the tests were worked out by hand.
- The Texas FAIR Plan form's Section I parses cleanly. Parts of Section II (liability) and two
  conditions come out of order because of the two-column layout; the coverage walk doesn't use them.
- **Next:** the reviewing adjuster marks `data/review/deadline-review.csv` (89 rows from 42
  scenarios) and checks the payout maths against a few of their own closed files.
- Not legal advice. This flags deadlines for a licensed adjuster, who stays responsible.

## Layout

```
golem/
  config.py       one place that reads the environment (get_settings())
  errors.py       GolemError and its kinds, raised instead of SystemExit
  log.py          logging setup; the engine is silent until an app turns it on
  cli.py          cli_entry: wraps a tool's main to report engine errors cleanly
  store/          the database: claims, documents, decisions; tenant-scoped, Postgres-ready
    models.py     the rows as dataclasses; seed.py: import the practice claims from YAML
  calendar.py     business days and Texas holidays
  deadlines.py    the deadline calculator and command line
  payout.py       replacement cost, depreciation, deductible, limits, holdback, endorsement rules
  endorsements.py endorsements as data: remove or add a peril, change loss settlement
  weather.py      weather check for a claim's county (NOAA) or Indian district (IMD) and date
  tppca.py        Texas late-payment interest (ss. 542.058, 542.060), with the court decisions
  irdai.py        India: interest at Bank Rate + 2% and the IRDAI per-day penalties
  currency.py     rupees and Indian digit grouping (12,34,567); dollars unchanged
  review_sheet.py builds the adjuster's review spreadsheet
  rules/          tx.yaml, fl.yaml, in.yaml: deadlines as data, each with its statute or circular section
    forms/        one coverage map per policy form (TFPA Homeowners, Tenant, Condominium; Bharat Griha
                  Raksha; uscis-n400: the N-400 eligibility map)
    endorsements/ one file per endorsement, with its own words (HO-140, 400, 401, 802, 803, 804)
  ingest/         policy.py: fetch a form, check its checksum, split it into addressed clauses
                  (bgr.py: the parser for IRDAI standard wordings);
                  rulebook.py: the N-400 rulebook (INA, 8 CFR, Policy Manual, form instructions) as clauses;
                  documents.py: read a claim document (PDF via pypdf, or .txt) to text
  usage.py        model-call token usage + an estimated (configurable) per-model cost
  retention.py    delete stored document text past GOLEM_RETENTION_DAYS, auditing each deletion
  crypto.py       encrypt stored document text at rest (AES-GCM) when GOLEM_ENCRYPTION_KEY is set
  auditlog.py     the tamper-evident audit-chain algorithm, standalone (verifies an exported trail)
  audit_verify.py golem-audit-verify: verify the live chain, or an exported trail file, exit non-zero
  retrieve/       which clauses a claim's facts engage in a form (a queryable index over the map)
  reason/         coverage.py: the coverage walk; facts.py: facts from documents, quotes checked;
                  eligibility.py: the N-400 naturalization eligibility walk + date engine
  escalate/       who decides: turns the scattered signals into one escalate/review call
  eval/           baseline.py: the plain-prompt baseline; harness.py: score Golem vs it on claims;
                  golden.py: the deterministic regression gate (data/eval/golden.yaml)
                  practice.py: work the practice and grounded claims end to end against their answers
  workfile.py     work a claim end to end: one worksheet + the two draft letters
  audit.py        append-only, hash-chained log of decisions and corrections
  web/            the workbench API: FastAPI over the engine (app.py), JSON serialization (serialize.py)
data/
  sources/        statute text the rules cite; sources/uscis/: the N-400 rulebook index (bytes local)
  policies/       index.yaml of policy forms; the PDFs stay local (gitignored)
  claims/         practice claims: TEMPLATE.yaml, examples/, practice/ (92), grounded/ (44, real storms and forms),
                  india/ (33, IMD cyclones and the Bharat Griha Raksha wording)
  cases/          naturalization/: hand-computed N-400 eligibility cases
  weather/        NOAA Storm Events extract, Texas and Florida 2024-2025 (public domain); IMD cyclone records
  review/         deadline scenarios and the generated review sheet
tests/            unittest suite
```

The React/Vite front end lives one level up, in `engine/web/` (its own `README.md`).

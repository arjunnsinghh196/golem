# SERFF policy-form download checklist

A step-by-step for collecting the 4–9 more TX/FL homeowners policy forms the coverage walk needs
(Achievement 1). Companion to [`README.md`](README.md) → *policies/*. Public filings only; no real
policyholder data. Tick a form off only once `python -m golem.ingest.policy fetch <id>` runs clean.

## One-time setup
- [ ] Open **SERFF Filing Access**: https://filingaccess.serff.com/
- [ ] Pick the state instance: **Texas** and/or **Florida** (each is a separate landing page).
- [ ] **Accept the site's terms** when prompted (this is the step only you can do — it gates search).

## Target mix (aim for 5–10 forms total; we already have 1)
- [ ] At least **one open-perils HO-3-style form** (covered-unless-excluded) — top priority, so the
      walk handles more than named perils. The one form we have (TFPA) is named-perils.
- [ ] A spread of **large national carriers** and **regional/state insurers**, across **TX and FL**.
- [ ] The common **endorsements** that change coverage: water backup, roof surfacing / roof payment
      schedule, ordinance or law, windstorm or hurricane deductible.

## For each form (repeat)
- [ ] In Filing Access, search **homeowners** filings by carrier (filter Type of Insurance = Homeowners).
- [ ] Open a filing with the **policy form (and endorsements)** as a PDF; download the PDF.
- [ ] Note whether it is **open-perils** (HO-3: covers unless excluded) or **named-perils** (HO-2/FAIR
      Plan: covers only listed perils) — this sets `kind:` below.
- [ ] Choose an id: `<issuer>-<form>-<edition yyyy-mm>`, e.g. `statefarm-ho3-2023-05`.
- [ ] Save the PDF as `policies/<state>/<id>.pdf` (e.g. `policies/tx/statefarm-ho3-2023-05.pdf`).
      These PDFs are gitignored — only `index.yaml` is committed.
- [ ] Compute the checksum (PowerShell), lowercased to match the index style:

```powershell
(Get-FileHash "engine\data\policies\tx\<id>.pdf" -Algorithm SHA256).Hash.ToLower()
```

- [ ] Add an entry to [`policies/index.yaml`](policies/index.yaml) using the template below.
- [ ] Run the ingest; it re-checks the file against the checksum and splits it into clauses:

```powershell
cd engine; python -m golem.ingest.policy fetch <id>
```

- [ ] If it reports clause extraction glitches (two-column layouts can reorder sections), record them
      under `known_issues:` as the TFPA entry does.

## index.yaml entry template
Copy, fill in, keep the two-space indent:

```yaml
- id: <issuer>-<form>-<edition yyyy-mm>
  state: TX            # or FL
  issuer: <carrier legal name>
  title: <form title as printed>
  edition: <yyyy-mm-dd>
  kind: open_perils    # open_perils (HO-3) | named_perils (HO-2 / FAIR Plan)
  url: <direct PDF URL, or the SERFF filing number if there is no stable URL>
  sha256: <lowercase hex from Get-FileHash>
  downloaded: 2026-12-16
  why: >
    <one or two lines: why this form, how it differs from the ones we have>
  known_issues:
    - <extraction glitches, if any; delete this key if none>
```

## When you've added forms, ping me to
- [ ] Review the clause map the walk produces for each new form (the adjuster should sanity-check it).
- [ ] Extend the coverage walk if an open-perils form needs the "covered unless excluded" path
      (currently the walk is proven on the named-perils TFPA form).

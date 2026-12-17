# Golem workbench (web UI)

The product front end for Golem — the app an adjuster works a file in (Achievement 4, the demo).
React + Vite + TypeScript, talking to the FastAPI layer in `../golem/web`. It renders what the
engine produces; it holds no coverage, deadline or payout logic of its own.

This is the **product** (`app.golem.ai`); the marketing site is separate, in the repo's `site/`
(`golem.ai`).

## Run it

Two processes — the API and the dev server:

```
# 1. the API, from engine/
pip install -r golem/web/requirements.txt
python -m uvicorn golem.web.app:app            # http://127.0.0.1:8000

# 2. the UI, from engine/web/
npm install
npm run dev                                     # http://localhost:5173
```

Vite proxies `/api` to `http://127.0.0.1:8000`, so the browser talks to one origin (set `GOLEM_API`
to point at a backend on another port — e.g. to run a second instance alongside a running one). Reading a
claim's documents live needs a model key (`GROQ_API_KEY`, or Anthropic); everything else runs
offline from the practice claims. Build with `npm run build` (runs `tsc` then Vite).

## Configuration and sign-in

- **API base** — the browser calls `VITE_API_BASE` + `/api/...` (see [`src/config.ts`](src/config.ts)).
  Leave it empty for same origin (the dev proxy, or the API served alongside the built SPA); set it
  when the SPA is hosted separately from the API. It's a build-time value — copy
  [`.env.example`](.env.example) to `.env.local` or set it in the build environment. (`.env.local`
  is gitignored.)
- **Sign-in** — the entry screen asks `GET /api/health` whether the backend enforces auth:
  - **open dev mode** (backend has no `GOLEM_API_KEYS`): no key needed, just open the workbench;
  - **enforced**: it collects an API key, verifies it against the API, and keeps it in
    `sessionStorage` for the tab (gone when the tab closes). Every request then carries it as the
    `X-API-Key` header ([`src/api.ts`](src/api.ts), [`src/auth.ts`](src/auth.ts)). A `401` on any
    call signs the tab out.

## Deploy

In production one process serves both the API and the built UI, so the SPA talks to its own origin
(no CORS, no separate static host). Point the API at the build and it serves it:

```
# from engine/web/
npm run build                 # -> engine/web/dist

# from engine/, serve both /api and the app on one port
python -m uvicorn golem.web.app:app --host 0.0.0.0 --port 8000
```

The API serves `engine/web/dist` by default; set `GOLEM_WEB_DIST` to point elsewhere. A real asset
is served by its path; any other path returns the SPA's `index.html`. When no build is present, the
root returns a clear `404` and `/api/...` keeps working. Enforce auth in production with
`GOLEM_API_KEYS` (see **Auth and tenants** below).

### Container

The repo root has a [`Dockerfile`](../../Dockerfile) that does both stages — build the frontend, then
run the API serving it:

```
docker build -t golem-workbench .
docker run -p 8000:8000 golem-workbench                      # open dev mode
docker run -p 8000:8000 -e GOLEM_API_KEYS="key:acme" golem-workbench   # enforce auth
```

The sqlite store is ephemeral inside the container; set `GOLEM_DATABASE_URL` to a mounted path to
keep it. Practice claims only — no real policyholder data.

## What it shows

- **Claims queue** — one row per practice claim, worked by the engine: coverage verdict, the
  recommended decision, deadline status and what's payable now, with a coverage-distribution rail.
- **Worksheet** — open a claim: a "needs attention now" triage, the facts (each with the quote the
  engine checked), the coverage walk (every step with its clause citation and the form's words),
  the deadlines table, and the payout maths.
- **Read documents** — upload a claim's documents (first notice of loss, inspection notes), as `.txt`
  or **PDF**; the fact reader pulls the facts, checks every quote, and the coverage walk re-runs.
  PDF text is extracted with `pypdf`; a scanned PDF with no text layer is refused (OCR is out of
  scope), as is any other binary. Up to 8 files, 4 MB each, 16 MB total.
- **Who decides** — an escalation banner on the worksheet (and an *Escalate* tag on the queue row)
  when a senior must decide the file (missing facts, documents disagree, a deadline blown, an amount
  over authority) or should review it (an exclusion to confirm, a split loss, a payout issue). It
  reads the `escalation` field the API returns (`golem/escalate`).
- **Decide and audit** — choose the recommended or alternative path, record an approval or a
  correction with its reason, and verify the hash-chained audit log.
- **Letters** — load and review the missing-documents and coverage drafts before completing and
  signing them.

## Identity

The marketing homepage, product page, and engine app share a cocoa, cream, and clay visual system,
and now share one painted backdrop stack: a `bg-wash` + `paper` wash base, the watercolor scene,
and a `grain` overlay. The engine has a **light/dark theme toggle** (sun/moon in the top nav,
matching the marketing site, reading the shared `golem-theme` key, dark by default); in dark it
shows `night-scene.webp`, and light hides the scene for a cream backdrop. Solid cocoa surfaces,
cream text, and clay accents carry across the prototype notice and footer. The engine footer
follows the product page's compact brand, product-label, and status treatment.

The queue and worksheet remain solid, high-contrast work surfaces. Dashboard figures come from the practice claims (SLA, at-risk, priority, stage, deadline counts, open questions, and documents); there are no invented people or history. Gentle entrances and hover motion respect prefers-reduced-motion.

## Layout

```
src/
  App.tsx            shell: login gate, queue <-> worksheet, loading/empty states, background, footer
  api.ts             fetch helpers for the API
  types.ts           the shapes the API returns
  format.ts          money/date/fact display helpers
  components/
    TopNav.tsx        pill nav + wordmark + search, notifications, settings, account menus, light/dark toggle
    Login.tsx         brand sign-in gate (demo: any details continue; no auth backend yet)
    Queue.tsx         the CANOPY-style dashboard (KPIs, tabs, table, at-risk, rail charts)
    Worksheet.tsx     the end-to-end worksheet
    DecisionPanel.tsx choose/record an option and verify the audit chain
    (Worksheet.tsx also renders the escalation "Who decides" banner)
    LettersPanel.tsx  load and review the missing-docs and coverage drafts
    UploadPanel.tsx   upload documents -> facts -> re-run coverage
    Citation.tsx      a clause address + the form's quoted words
    chips.tsx         verdict / decision status chips
    icons.tsx         inline stroke icons for the product chrome (incl. IconSun / IconMoon)
public/night-scene.webp   the watercolor night scene (dark theme); hidden in light
public/bg-wash.webp, paper.webp, grain.webp  the shared backdrop wash + grain layers
public/golem-mascot.webp  the clay golem that stands in the footer
public/favicon.svg, icons.svg  the product favicon and icon sheet
```

(`bg-sky.webp` from the earlier single-image background is still in `public/` but no longer
referenced; it can be removed in a later cleanup.)

## API (from `../golem/web/app.py`)

- `GET  /api/queue` — the queue rows
- `GET  /api/claim/{id}` — the full worksheet
- `GET  /api/claim/{id}/letters` — the two draft letters
- `POST /api/claim/{id}/read-documents` — upload documents (`.txt` or PDF), read facts, re-run coverage
- `POST /api/claim/{id}/decision` — record an approve/edit to the tenant's decision trail
- `GET  /api/claim/{id}/audit`, `GET /api/audit` — the decision trail + chain-verify
- `DELETE /api/claim/{id}/documents` — erase a claim's stored document text (right-to-erasure);
  keeps the claim and its decisions, records the deletion in the audit trail
- `GET  /api/usage` (optional `?claim_id=`) — the tenant's model-call usage: per-call rows and
  running totals (calls, tokens, estimated cost)
- `GET  /api/health` — public (no key); reports `auth: enabled | disabled`

The API runs off the data store (`golem/store`): claims, uploaded documents and the hash-chained
decision trail all live there, each request scoped to one tenant. Practice claims only: uploaded
documents go to the model provider, and are also kept locally (gitignored) for provenance.

### Retention and erasure

Document text is the sensitive data a claim carries, so there are two ways to remove it — both keep
the claim and its decision history, and both record the deletion in the tamper-evident audit trail
(a `purge_documents` / `erase_documents` event), so the chain shows what became of the data:

- **On request** — `DELETE /api/claim/{id}/documents` erases that claim's stored document text (store
  rows + the local provenance copies).
- **On a schedule** — `golem-retention` (or `python -m golem.retention`) deletes document text older
  than `GOLEM_RETENTION_DAYS` across every tenant. `--dry-run` reports what would go; run it from
  cron. Unset window = keep indefinitely.

The audit chain spans decisions and these events, and `GET /api/audit` still verifies end to end
after a deletion — removing content never breaks the trail.

**Portable, independently-verifiable trail.** `GET /api/audit/export` returns the whole chain as a
self-contained document — the entries plus the genesis and chain state. The hashing algorithm lives
on its own in `golem/auditlog.py`, so anyone holding the exported file can re-check it with no access
to the store: `golem-audit-verify --file trail.json` (or `golem.auditlog.verify_entries`). The same
CLI with no `--file` verifies every tenant's live chain and exits non-zero on any break — run it on a
schedule to catch tampering, or at startup via `Store.verify_all()`.

### Encryption at rest

Set `GOLEM_ENCRYPTION_KEY` (a 32-byte key, base64url or hex — generate one with `python -m
golem.crypto`) and stored document text is encrypted at rest with AES-256-GCM. It's transparent: the
store encrypts on write and decrypts on read, so the API is unchanged. Opt-in — unset, text is stored
as plaintext, and the `cryptography` package (the `crypto` extra) is only needed when a key is set.

A store can hold a mix: encrypted values carry a version prefix, and anything without it (older
plaintext rows) still reads. After turning the key on, encrypt the rows already there with
`golem-encrypt` (`python -m golem.encrypt_store`). **Keep the key safe — without it the encrypted
text can't be read.**

### Auth and tenants

How a request is scoped to a tenant depends on configuration (`golem/web/auth.py`):

- **Authenticated** — set `GOLEM_API_KEYS="key1:tenantA,key2:tenantB"`. Every data endpoint then
  needs its key (`Authorization: Bearer <key>` or `X-API-Key: <key>`); the request is scoped to that
  key's tenant, and the store's tenant isolation keeps one firm's claims and decisions from another's.
  A missing or unknown key is a `401`. Keys are compared in constant time.
- **Dev (open)** — no keys set. The API is open and serves the single `GOLEM_TENANT` (default
  `practice`), for local development and the example workbench. **Production must set
  `GOLEM_API_KEYS`**; `GET /api/health` reports which mode is live so a misconfigured (open)
  deployment is obvious.

(The React `Login.tsx` is still a demo gate with no backend; wiring the UI to real keys comes with
the frontend/deploy workstream.)

### Request validation

Bad input is rejected with a `422` and a clear message, never a `500`. The decision body
(`POST /api/claim/{id}/decision`) is a strict model: unknown fields are refused, `decision` must be
one of the known calls, `amount` must be a non-negative number (a malformed amount no longer reaches
`Decimal()` and crashes), `actor` and `reason` are length-bounded (they go into the hash-chained
audit trail), and `provider` must be `anthropic` or `groq`. `provider` and `as_of` are validated on
every endpoint that takes them, and the `claim_id` path segment is length-capped.

### Model-call cost tracking

When reading documents calls a model, the token usage is captured and written to the tenant's usage
ledger in the store; `GET /api/usage` returns the per-call rows and the running totals. **Token
counts are exact** (straight from the provider); the dollar figure is an **estimate** from a
per-model price table in `golem/usage.py` — prices move, so override them with `usage.set_price(...)`
to match your contract. A model with no price set still has its tokens tracked (the summary's
`priced` flag goes false so the cost reads as a floor, not the whole bill).

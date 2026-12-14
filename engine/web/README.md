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

Vite proxies `/api` to `http://127.0.0.1:8000`, so the browser talks to one origin. Reading a
claim's documents live needs a model key (`GROQ_API_KEY`, or Anthropic); everything else runs
offline from the practice claims. Build with `npm run build` (runs `tsc` then Vite).

## What it shows

- **Claims queue** — one row per practice claim, worked by the engine: coverage verdict, the
  recommended decision, deadline status and what's payable now, with a coverage-distribution rail.
- **Worksheet** — open a claim: a "needs attention now" triage, the facts (each with the quote the
  engine checked), the coverage walk (every step with its clause citation and the form's words),
  the deadlines table, and the payout maths.
- **Read documents** — upload a claim's `.txt` documents (first notice of loss, inspection notes);
  the fact reader pulls the facts, checks every quote, and the coverage walk re-runs.

## Identity

The two-worlds brand: cream/off-white surfaces, dark ink text, **terracotta** for actions and
AI-generated elements, **leaf green** for verified/covered states. The wordmark and type match the
landing page (Bricolage Grotesque wordmark, Newsreader titles, Geist body). The layout follows a
CANOPY-style supervisor dashboard — KPI cards, filter tabs, a queue table, an at-risk panel and a
right rail of distributions/charts — but **every figure is derived from the real practice claims**
(SLA/at-risk/priority/stage from the engine's coverage verdict, deadline counts, open questions and
documents); no invented people, aging dates or history. A warm watercolor sky (`public/bg-sky.webp`,
matching the marketing site's day scene) sits full-bleed behind the app at 30% opacity (`.app__bg`);
opaque cards sit on top so tables read crisply. A full-width footer closes the page, with the
golem mascot (`public/golem-mascot.webp`, from the marketing site) standing up out of it. Gentle
entrances, hover lift, a soft mascot bob and a soft
badge pulse add life (all disabled under `prefers-reduced-motion`). No gradients, no glow, no
floating bubbles. (Design decision recorded in Claude's project memory.)

## Layout

```
src/
  App.tsx            shell: login gate, queue <-> worksheet, loading/empty states, background, footer
  api.ts             fetch helpers for the API
  types.ts           the shapes the API returns
  format.ts          money/date/fact display helpers
  components/
    TopNav.tsx        pill nav + wordmark + search, notifications, settings, account menus
    Login.tsx         brand sign-in gate (demo: any details continue; no auth backend yet)
    Queue.tsx         the CANOPY-style dashboard (KPIs, tabs, table, at-risk, rail charts)
    Worksheet.tsx     the end-to-end worksheet
    UploadPanel.tsx   upload documents -> facts -> re-run coverage
    Citation.tsx      a clause address + the form's quoted words
    chips.tsx         verdict / decision status chips
    icons.tsx         inline stroke icons for the product chrome
public/bg-sky.webp   the watercolor sky background (site day-scene style, 30%)
public/golem-mascot.webp  the clay golem mascot (from the site), standing in the footer
```

## API (from `../golem/web/app.py`)

- `GET  /api/queue` — the queue rows
- `GET  /api/claim/{id}` — the full worksheet
- `GET  /api/claim/{id}/letters` — the two draft letters
- `POST /api/claim/{id}/read-documents` — upload documents, read facts, re-run coverage
- `POST /api/claim/{id}/decision` — record an approve/edit to the audit log
- `GET  /api/claim/{id}/audit`, `GET /api/audit` — the decision trail + chain-verify

Practice claims only: uploaded documents go to the model provider, and are kept locally
(gitignored) for provenance.

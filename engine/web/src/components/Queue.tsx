import { useMemo, useState } from 'react'
import type { QueueResponse, QueueRow } from '../types'
import { longDate, money } from '../format'
import { VerdictChip } from './chips'
import { IconInbox, IconAlert, IconClock, IconDollar, IconShield } from './icons'

/* ------------------------------------------------------------------ *
 * Everything here is derived from the real practice claims. Stage and
 * priority are read off the engine's own signals (coverage verdict,
 * deadline counts, open questions, documents) — no invented people,
 * dates or history.
 * ------------------------------------------------------------------ */

const breached = (r: QueueRow) => r.deadlines.overdue + r.deadlines.missed > 0
const atRisk = (r: QueueRow) => !breached(r) && (r.deadlines.urgent > 0 || r.open_questions > 0)
const needsAttention = (r: QueueRow) =>
  breached(r) || r.deadlines.urgent > 0 || r.open_questions > 0 || !r.has_documents || !r.verdict

function stage(r: QueueRow): string {
  if (r.verdict && r.verdict !== 'need_facts') return 'Risk Review'
  if (r.verdict === 'need_facts') return 'Triage'
  if (!r.has_documents) return 'Submission'
  return 'Intake'
}

function priority(r: QueueRow): { label: string; tone: string; note: string } {
  const od = r.deadlines.overdue + r.deadlines.missed
  if (od > 0) return { label: 'P1', tone: 'terra', note: `${od} overdue` }
  if (r.deadlines.urgent > 0) return { label: 'P2', tone: 'amber', note: 'act now' }
  if (r.open_questions > 0) return { label: 'P2', tone: 'amber', note: `${r.open_questions} question${r.open_questions === 1 ? '' : 's'}` }
  if (!r.verdict) return { label: 'P3', tone: 'slate', note: 'no map' }
  return { label: 'P3', tone: 'leaf', note: 'on track' }
}

function blocker(r: QueueRow): string | null {
  const od = r.deadlines.overdue + r.deadlines.missed
  if (od > 0) return `${od} deadline${od === 1 ? '' : 's'} overdue`
  if (!r.has_documents) return 'Missing documents'
  if (r.open_questions > 0) return `${r.open_questions} open question${r.open_questions === 1 ? '' : 's'}`
  if (!r.verdict) return 'No coverage map'
  if (r.deadlines.urgent > 0) return `${r.deadlines.urgent} act-now`
  return null
}

const num = (s: string | null | undefined) => (s == null ? 0 : Number(s) || 0)

/* ---- Stat cards ---------------------------------------------------- */
function StatCard({ icon, label, value, note, tone, chip }: {
  icon: React.ReactNode; label: string; value: string | number; note?: string
  tone?: string; chip?: { text: string; tone: string }
}) {
  return (
    <div className={`stat${tone ? ` stat--${tone}` : ''}`}>
      <div className="stat__top">
        <span className={`stat__icon${tone ? ` stat__icon--${tone}` : ''}`}>{icon}</span>
        <span className="stat__label">{label}</span>
        {chip && <span className={`stat__chip stat__chip--${chip.tone}`}>{chip.text}</span>}
      </div>
      <span className="stat__value">{value}</span>
      {note && <span className="stat__sub">{note}</span>}
    </div>
  )
}

/* ---- Right-rail: segmented bars ----------------------------------- */
const COVERAGE_SEG = [
  { key: 'covered', tone: 'leaf', label: 'Covered' },
  { key: 'partly_covered', tone: 'amber', label: 'Partly' },
  { key: 'not_covered', tone: 'terra', label: 'Not covered' },
  { key: 'need_facts', tone: 'slate', label: "Can't decide" },
  { key: 'no_walk', tone: 'neutral', label: 'No map' },
]

function SegBar({ title, segs, foot }: {
  title: string; foot?: string
  segs: { tone: string; label: string; n: number }[]
}) {
  const total = segs.reduce((a, s) => a + s.n, 0)
  return (
    <div className="rail-card">
      <h3>{title}</h3>
      <div className="segbar" role="img" aria-label={title}>
        {segs.map((s) => s.n > 0 && (
          <span key={s.label} className={`segbar__seg segbar__seg--${s.tone}`} style={{ flex: s.n }} title={`${s.label}: ${s.n}`} />
        ))}
        {total === 0 && <span className="segbar__seg segbar__seg--neutral" style={{ flex: 1 }} />}
      </div>
      <ul className="legend">
        {segs.map((s) => s.n > 0 && (
          <li key={s.label}><span className={`swatch swatch--${s.tone}`} />{s.label}<strong>{s.n}</strong></li>
        ))}
      </ul>
      {foot && <p className="rail-card__foot">{foot}</p>}
    </div>
  )
}

/* ---- Right-rail: per-claim deadline chart ------------------------- */
const DL_SEG: { key: keyof QueueRow['deadlines'] | 'breach'; tone: string; label: string }[] = [
  { key: 'breach', tone: 'terra', label: 'Overdue' },
  { key: 'urgent', tone: 'amber', label: 'Act now' },
  { key: 'open', tone: 'slate', label: 'Open' },
  { key: 'met', tone: 'leaf', label: 'Met' },
]
function dlValue(r: QueueRow, key: string): number {
  if (key === 'breach') return r.deadlines.overdue + r.deadlines.missed
  return (r.deadlines as unknown as Record<string, number>)[key] ?? 0
}

function DeadlineChart({ rows }: { rows: QueueRow[] }) {
  const max = Math.max(1, ...rows.map((r) => r.deadlines.total))
  const W = 260, H = 132, pad = 22, bw = (W - pad * 2) / rows.length
  return (
    <div className="rail-card">
      <h3>Deadlines by file</h3>
      <svg className="dlchart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Deadlines by claim file">
        {rows.map((r, i) => {
          const x = pad + i * bw + bw * 0.18
          const barW = bw * 0.64
          let y = H - 20
          return (
            <g key={r.id}>
              {DL_SEG.map((s) => {
                const v = dlValue(r, s.key as string)
                if (!v) return null
                const h = (v / max) * (H - 38)
                y -= h
                return <rect key={s.label} x={x} y={y} width={barW} height={h}
                             className={`dlbar dlbar--${s.tone}`} rx="1.5" />
              })}
              <text x={x + barW / 2} y={H - 7} className="dlchart__x">{(r.id.split('-')[1] ?? r.id).slice(0, 5)}</text>
            </g>
          )
        })}
      </svg>
      <ul className="legend legend--row">
        {DL_SEG.map((s) => <li key={s.label}><span className={`swatch swatch--${s.tone}`} />{s.label}</li>)}
      </ul>
    </div>
  )
}

/* ================================================================== */

const TABS = [
  { key: 'all', label: 'All' },
  { key: 'breached', label: 'Breached' },
  { key: 'atrisk', label: 'At risk' },
  { key: 'high', label: 'High priority' },
  { key: 'missing', label: 'Missing docs' },
] as const
type TabKey = (typeof TABS)[number]['key']

interface Props {
  data: QueueResponse
  onOpen: (id: string) => void
  search: string
  attentionOnly: boolean
}

export default function Queue({ data, onOpen, search, attentionOnly }: Props) {
  const [tab, setTab] = useState<TabKey>('all')
  const [selected, setSelected] = useState<Set<string>>(new Set())

  // Base rows after the global search + the settings "needs-attention only" toggle.
  const base = useMemo(() => {
    const q = search.trim().toLowerCase()
    return data.rows.filter((r) => {
      if (attentionOnly && !needsAttention(r)) return false
      if (!q) return true
      return (r.id + ' ' + r.state_name + ' ' + r.summary).toLowerCase().includes(q)
    })
  }, [data.rows, search, attentionOnly])

  const rows = useMemo(() => base.filter((r) => {
    switch (tab) {
      case 'breached': return breached(r)
      case 'atrisk': return r.deadlines.urgent > 0 || r.open_questions > 0
      case 'high': return needsAttention(r)
      case 'missing': return !r.has_documents
      default: return true
    }
  }), [base, tab])

  // Queue-wide, real figures.
  const totalOverdue = data.rows.reduce((a, r) => a + r.deadlines.overdue + r.deadlines.missed, 0)
  const totalQuestions = data.rows.reduce((a, r) => a + r.open_questions, 0)
  const nBreached = data.rows.filter(breached).length
  const nAtRisk = data.rows.filter(atRisk).length
  const nOnTrack = data.total - nBreached - nAtRisk
  const nMissing = data.rows.filter((r) => !r.has_documents).length
  const nAttention = data.rows.filter(needsAttention).length
  const payable = data.rows.reduce((a, r) => a + num(r.net_now), 0)
  const nPayable = data.rows.filter((r) => num(r.net_now) > 0).length

  const atRiskRows = data.rows.filter((r) => blocker(r))

  // Deadline totals across the queue, for the pressure bar.
  const dlTotals = data.rows.reduce(
    (a, r) => ({
      breach: a.breach + r.deadlines.overdue + r.deadlines.missed,
      urgent: a.urgent + r.deadlines.urgent,
      open: a.open + r.deadlines.open,
      met: a.met + r.deadlines.met,
    }),
    { breach: 0, urgent: 0, open: 0, met: 0 },
  )

  const allChecked = rows.length > 0 && rows.every((r) => selected.has(r.id))
  function toggleAll() {
    setSelected(allChecked ? new Set() : new Set(rows.map((r) => r.id)))
  }
  function toggleOne(id: string) {
    setSelected((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n })
  }

  const firstAttention = data.rows.find(needsAttention)?.id
  const firstMissing = data.rows.find((r) => !r.has_documents)?.id

  return (
    <div className="queue">
      <div className="queue__head">
        <div className="queue__title">
          <p className="queue__eyebrow">Property claims · practice workspace</p>
          <h1>Claims workbench</h1>
          <p className="queue__intro">Review the file, check the cited rules, and record the adjuster’s decision.</p>
        </div>
        <div className="queue__context">
          <span className="context-chip">TX · FL deadline rules</span>
          <span className="context-date">Snapshot as of {longDate(data.as_of)}</span>
        </div>
      </div>

      <div className="stats">
        <StatCard icon={<IconInbox />} label="Total Claims in Queue" value={data.total}
                  note={`${data.total} practice claim${data.total === 1 ? '' : 's'}`} />
        <StatCard icon={<IconAlert />} label="Deadlines Past Due" value={nBreached} tone="terra"
                  note="files past a deadline"
                  chip={totalOverdue ? { text: `${totalOverdue} overdue`, tone: 'terra' } : undefined} />
        <StatCard icon={<IconClock />} label="Deadlines to Review" value={nAtRisk} tone="amber"
                  note="act-by dates or open questions"
                  chip={totalQuestions ? { text: `${totalQuestions} questions`, tone: 'amber' } : undefined} />
        <StatCard icon={<IconDollar />} label="Engine Estimate" value={money(String(payable))} tone="leaf"
                  note={`net now across ${nPayable} practice file${nPayable === 1 ? '' : 's'} · not a payment`} />
      </div>

      <div className="queue__body">
        <div className="queue__left">
          <section className="table-card">
            <header className="table-card__head queue__bar">
              <div className="tabs">
                {TABS.map((t) => {
                  const count = base.filter((r) => {
                    switch (t.key) {
                      case 'breached': return breached(r)
                      case 'atrisk': return r.deadlines.urgent > 0 || r.open_questions > 0
                      case 'high': return needsAttention(r)
                      case 'missing': return !r.has_documents
                      default: return true
                    }
                  }).length
                  return (
                    <button key={t.key} type="button"
                            className={`tab${tab === t.key ? ' tab--active' : ''}`}
                            onClick={() => setTab(t.key)}>
                      {t.label}<span className="tab__n">{count}</span>
                    </button>
                  )
                })}
              </div>
            </header>

            {selected.size > 0 && (
              <div className="selbar">
                <span>{selected.size} selected</span>
                <button type="button" className="btn btn--ghost btn--sm" onClick={() => setSelected(new Set())}>Clear</button>
              </div>
            )}

            <div className="table-scroll">
              <table className="queue-table">
                <thead>
                  <tr>
                    <th className="col-check">
                      <input type="checkbox" aria-label="Select all" checked={allChecked} onChange={toggleAll} />
                    </th>
                    <th>Claim</th><th>Priority</th><th>Coverage</th><th>Stage</th>
                    <th>Engine estimate</th><th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => {
                    const pr = priority(r)
                    return (
                      <tr key={r.id} className={selected.has(r.id) ? 'is-selected' : undefined}>
                        <td className="col-check" onClick={(e) => e.stopPropagation()}>
                          <input type="checkbox" aria-label={`Select ${r.id}`}
                                 checked={selected.has(r.id)} onChange={() => toggleOne(r.id)} />
                        </td>
                        <td onClick={() => onOpen(r.id)}>
                          <div className="cell-claim">
                            <span className={`badge badge--${r.state.toLowerCase()}`}>{r.state}</span>
                            <span className="cell-claim__id">{r.id}</span>
                          </div>
                          <span className="cell-claim__summary">{r.summary}</span>
                        </td>
                        <td onClick={() => onOpen(r.id)}>
                          <span className={`prio prio--${pr.tone}`}>{pr.label}</span>
                          <span className={`prio__note prio__note--${pr.tone}`}>{pr.note}</span>
                        </td>
                        <td onClick={() => onOpen(r.id)}>
                          <VerdictChip verdict={r.verdict} />
                          {r.escalate && <span className="escalate-tag" title="A senior must decide this file">Escalate</span>}
                          {r.peril && <span className="cell-peril">{r.peril}</span>}
                        </td>
                        <td onClick={() => onOpen(r.id)}><span className="stage">{stage(r)}</span></td>
                        <td className="num" onClick={() => onOpen(r.id)}>
                          {r.net_now ? money(r.net_now) : <span className="muted">—</span>}
                        </td>
                        <td>
                          <div className="cell-action">
                            <button type="button" className="btn btn--primary btn--sm"
                                    onClick={() => onOpen(r.id)}>Open</button>
                            <button type="button" className="linklike" onClick={() => onOpen(r.id)}>View Detail</button>
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                  {rows.length === 0 && (
                    <tr><td colSpan={7} className="table-empty">No claims match this filter.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>

          {/* At Risk Queue */}
          <section className="table-card">
            <header className="table-card__head"><h2>At Risk Queue</h2></header>
            <div className="table-scroll">
              <table className="queue-table risk-table">
                <thead>
                  <tr><th>Case</th><th>Stage</th><th>Blocker</th><th>Next action</th></tr>
                </thead>
                <tbody>
                  {atRiskRows.map((r) => (
                    <tr key={r.id} onClick={() => onOpen(r.id)}>
                      <td>
                        <span className={`risk-dot risk-dot--${breached(r) ? 'terra' : 'amber'}`} />
                        <span className="cell-claim__id">{r.id}</span>
                      </td>
                      <td><span className="stage">{stage(r)}</span></td>
                      <td>{blocker(r)}</td>
                      <td>
                        <button type="button" className="btn btn--ghost btn--sm"
                                onClick={(e) => { e.stopPropagation(); onOpen(r.id) }}>Resolve →</button>
                      </td>
                    </tr>
                  ))}
                  {atRiskRows.length === 0 && (
                    <tr><td colSpan={4} className="table-empty">Nothing at risk. The queue is clear.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>

        <aside className="queue__rail">
          {/* Quick Action */}
          <div className="rail-card quick">
            <h3>Quick action</h3>
            <div className="quick__row">
              <span className="quick__icon quick__icon--terra"><IconAlert width={16} height={16} /></span>
              <span className="quick__text">{nAttention} claim{nAttention === 1 ? '' : 's'} need attention</span>
              <button type="button" className="btn btn--ghost btn--sm" disabled={!firstAttention}
                      onClick={() => firstAttention && onOpen(firstAttention)}>Review</button>
            </div>
            <div className="quick__row">
              <span className="quick__icon quick__icon--leaf"><IconShield width={16} height={16} /></span>
              <span className="quick__text">{nMissing} file{nMissing === 1 ? '' : 's'} missing documents</span>
              <button type="button" className="btn btn--primary btn--sm" disabled={!firstMissing}
                      onClick={() => firstMissing && onOpen(firstMissing)}>Open</button>
            </div>
          </div>

          {/* Deadline status distribution */}
          <div className="rail-card">
            <h3>Deadline status</h3>
            <div className="slastat">
              <div><span className="slastat__n slastat__n--terra">{nBreached}</span><span className="slastat__k">Past due</span></div>
              <div><span className="slastat__n slastat__n--amber">{nAtRisk}</span><span className="slastat__k">Needs review</span></div>
              <div><span className="slastat__n slastat__n--leaf">{nOnTrack}</span><span className="slastat__k">No current flags</span></div>
            </div>
          </div>

          <SegBar title="Deadline pressure" segs={[
            { tone: 'terra', label: 'Overdue', n: dlTotals.breach },
            { tone: 'amber', label: 'Act now', n: dlTotals.urgent },
            { tone: 'slate', label: 'Open', n: dlTotals.open },
            { tone: 'leaf', label: 'Met', n: dlTotals.met },
          ]} foot={`${totalOverdue} overdue across the queue`} />

          <SegBar title="Coverage across the queue"
                  segs={COVERAGE_SEG.map((s) => ({ tone: s.tone, label: s.label, n: data.verdicts[s.key] ?? 0 }))}
                  foot={`${data.total} file${data.total === 1 ? '' : 's'}, each worked by the engine`} />

          <DeadlineChart rows={data.rows} />
        </aside>
      </div>
    </div>
  )
}

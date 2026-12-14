import type { QueueResponse, QueueRow } from '../types'
import { longDate, money } from '../format'
import { DecisionChip, VerdictChip } from './chips'

function StatCard({ label, value, sub, tone }: { label: string; value: string | number; sub?: string; tone?: string }) {
  return (
    <div className={`stat${tone ? ` stat--${tone}` : ''}`}>
      <span className="stat__label">{label}</span>
      <span className="stat__value">{value}</span>
      {sub && <span className="stat__sub">{sub}</span>}
    </div>
  )
}

function DeadlineCell({ row }: { row: QueueRow }) {
  const d = row.deadlines
  const bits = []
  if (d.missed) bits.push(<span key="m" className="dot dot--terra">{d.missed} missed</span>)
  if (d.overdue) bits.push(<span key="o" className="dot dot--terra">{d.overdue} overdue</span>)
  if (d.urgent) bits.push(<span key="u" className="dot dot--amber">{d.urgent} act now</span>)
  if (bits.length === 0) {
    if (d.total === 0) return <span className="muted">—</span>
    bits.push(<span key="ok" className="dot dot--leaf">{d.met}/{d.total} on track</span>)
  }
  return <div className="dl-cell">{bits}</div>
}

const VERDICT_SEG = [
  { key: 'covered', tone: 'leaf', label: 'Covered' },
  { key: 'partly_covered', tone: 'amber', label: 'Partly' },
  { key: 'not_covered', tone: 'terra', label: 'Not covered' },
  { key: 'need_facts', tone: 'slate', label: "Can't decide" },
  { key: 'no_walk', tone: 'neutral', label: 'No map' },
]

function CoverageBar({ verdicts, total }: { verdicts: Record<string, number>; total: number }) {
  return (
    <div className="rail-card">
      <h3>Coverage across the queue</h3>
      <div className="segbar" role="img" aria-label="Coverage distribution">
        {VERDICT_SEG.map((s) => {
          const n = verdicts[s.key] ?? 0
          if (!n) return null
          return <span key={s.key} className={`segbar__seg segbar__seg--${s.tone}`} style={{ flex: n }} title={`${s.label}: ${n}`} />
        })}
      </div>
      <ul className="legend">
        {VERDICT_SEG.map((s) => {
          const n = verdicts[s.key] ?? 0
          if (!n) return null
          return (
            <li key={s.key}>
              <span className={`swatch swatch--${s.tone}`} />
              {s.label}<strong>{n}</strong>
            </li>
          )
        })}
      </ul>
      <p className="rail-card__foot">{total} practice claim{total === 1 ? '' : 's'}, each worked by the engine.</p>
    </div>
  )
}

interface Props {
  data: QueueResponse
  onOpen: (id: string) => void
}

export default function Queue({ data, onOpen }: Props) {
  const totalOverdue = data.rows.reduce((a, r) => a + r.deadlines.overdue + r.deadlines.missed, 0)
  return (
    <div className="queue">
      <div className="queue__head">
        <div>
          <h1>Claims queue</h1>
          <p className="queue__meta">As of {longDate(data.as_of)} · practice claims only</p>
        </div>
      </div>

      <div className="stats">
        <StatCard label="Claims in queue" value={data.total} />
        <StatCard label="Need attention" value={data.needs_attention} tone="terra"
                  sub="overdue, act-now or open questions" />
        <StatCard label="Covered" value={data.verdicts.covered ?? 0} tone="leaf" />
        <StatCard label="Deadlines overdue" value={totalOverdue} tone={totalOverdue ? 'terra' : undefined} />
      </div>

      <div className="queue__body">
        <section className="table-card">
          <header className="table-card__head"><h2>Open files</h2></header>
          <table className="queue-table">
            <thead>
              <tr>
                <th>Claim</th><th>Coverage</th><th>Recommends</th><th>Deadlines</th><th>Payable now</th><th></th>
              </tr>
            </thead>
            <tbody>
              {data.rows.map((r) => (
                <tr key={r.id} onClick={() => onOpen(r.id)} tabIndex={0}
                    onKeyDown={(e) => e.key === 'Enter' && onOpen(r.id)}>
                  <td>
                    <div className="cell-claim">
                      <span className={`badge badge--${r.state.toLowerCase()}`}>{r.state}</span>
                      <span className="cell-claim__id">{r.id}</span>
                    </div>
                    <span className="cell-claim__summary">{r.summary}</span>
                  </td>
                  <td><VerdictChip verdict={r.verdict} />{r.peril && <span className="cell-peril">{r.peril}</span>}</td>
                  <td><DecisionChip decision={r.decision} /></td>
                  <td><DeadlineCell row={r} /></td>
                  <td className="num">{r.net_now ? money(r.net_now) : <span className="muted">—</span>}</td>
                  <td><span className="open-link">Open →</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <aside className="queue__rail">
          <CoverageBar verdicts={data.verdicts} total={data.total} />
          <div className="rail-card rail-card--note">
            <h3>How this is built</h3>
            <p>Every row is worked by Golem's engine — the coverage walk on the policy form, the
              state deadline clock, and the payout maths — not summarized by a model. Two files have
              no coverage map yet (no form for the state), so they show deadlines and payout only.</p>
          </div>
        </aside>
      </div>
    </div>
  )
}

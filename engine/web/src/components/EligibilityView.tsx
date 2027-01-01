import type { ReactNode } from 'react'
import type { Eligibility, EligGate, Escalation } from '../types'
import Citation from './Citation'
import { longDate } from '../format'

// The N-400 eligibility walk, rendered like the claims worksheet: one verdict up top, then each
// statutory element as a gate citing (and, when the rulebook is fetched, quoting) its source, the
// physical-presence day count, the questions to ask, who decides, and the UPL disclaimer.

const VERDICT_TONE: Record<string, string> = {
  meets_tests: 'leaf', fails_a_test: 'terra', need_facts: 'slate', refer: 'amber',
}

const GATE_TONE: Record<string, string> = {
  pass: 'leaf', fail: 'terra', unknown: 'slate', review: 'amber', escalate: 'terra', note: 'quiet',
}
const GATE_MARK: Record<string, string> = {
  pass: '✓', fail: '✕', unknown: '?', review: '→', escalate: '!', note: '·',
}

export default function EligibilityView({ e }: { e: Eligibility }) {
  return (
    <article className="worksheet elig">
      <header className="worksheet__head">
        <div>
          <p className="worksheet__meta">N-400 naturalization · {e.basis_label}</p>
          <h1>{e.case_id}</h1>
        </div>
        <div className="worksheet__verdict">
          <span className={`chip chip--${VERDICT_TONE[e.verdict] ?? 'neutral'}`}>{e.verdict_label}</span>
        </div>
      </header>

      <EscalationBanner e={e.escalation} />

      <Section title="Eligibility tests" subtitle="Each statutory element, with the source it rests on">
        <ul className="gates">
          {e.gates.map((g) => <GateRow key={g.id} g={g} />)}
        </ul>
      </Section>

      {e.presence && (
        <Section title="Physical presence"
                 subtitle={`${e.presence.period_years}-year period · ${longDate(e.presence.period_start)} → ${longDate(e.presence.filing_date)}`}>
          <p className="presence__sum">
            <span>{e.presence.period_days} days in the period</span>
            <span aria-hidden> − </span>
            <span>{e.presence.absent_days} absent</span>
            <span aria-hidden> = </span>
            <strong className={e.presence.present_days >= e.presence.required_days ? 'ok' : 'short'}>
              {e.presence.present_days} present
            </strong>
            <span className="presence__need"> (need {e.presence.required_days})</span>
          </p>
          {e.presence.trips.length > 0 && (
            <table className="trips">
              <tbody>
                {e.presence.trips.map((t, i) => (
                  <tr key={i}><td>{t.label}</td><td className="trips__days">{t.absent_days} day(s) absent</td></tr>
                ))}
              </tbody>
            </table>
          )}
        </Section>
      )}

      {e.questions.length > 0 && (
        <Section title="Ask before deciding" subtitle="A missing fact the file needs, not a denial">
          <ul className="questions">
            {e.questions.map((q, i) => <li key={i}>{q}</li>)}
          </ul>
        </Section>
      )}

      {e.warnings.length > 0 && (
        <div className="callout callout--warn">
          <strong>Note:</strong>
          <ul>{e.warnings.map((w, i) => <li key={i}>{w}</li>)}</ul>
        </div>
      )}

      <p className="elig__disclaimer">{e.disclaimer}</p>
    </article>
  )
}

function GateRow({ g }: { g: EligGate }) {
  const tone = GATE_TONE[g.status] ?? 'quiet'
  return (
    <li className={`gate gate--${tone}`}>
      <span className={`gate__mark gate__mark--${tone}`} aria-hidden>{GATE_MARK[g.status] ?? '·'}</span>
      <div className="gate__body">
        <span className="gate__name">{g.name}</span>
        <p className="gate__detail">{g.detail}</p>
        {g.question && <p className="gate__q">{g.question}</p>}
        <Citation clause={g.quote_cite || g.cites[0]} quote={g.quote} />
      </div>
    </li>
  )
}

function EscalationBanner({ e }: { e: Escalation }) {
  if (!e.review) return null
  const must = e.level === 'escalate'
  return (
    <section className={`escalation escalation--${e.level}`} role="note" aria-label="Who decides">
      <div className="escalation__head">
        <span className="escalation__badge">{must ? 'Refer to a person' : 'Needs review'}</span>
        <strong>{must
          ? 'A licensed representative must decide this — Golem does not.'
          : 'A licensed representative should review this before filing.'}</strong>
      </div>
      <ul className="escalation__list">
        {e.triggers.map((t, i) => (
          <li key={i} className={`escalation__item escalation__item--${t.severity}`}>
            <span className="escalation__sev" aria-hidden>{t.severity === 'must' ? 'Must' : 'Should'}</span>
            <span>
              {t.detail}
              {t.clauses.length > 0 && (
                <span className="escalation__clauses">
                  {t.clauses.map((c) => <code key={c} className="clause">{c}</code>)}
                </span>
              )}
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}

function Section({ title, subtitle, children }: { title: string; subtitle?: string; children: ReactNode }) {
  return (
    <section className="section">
      <header className="section__head"><h3>{title}</h3>{subtitle && <span className="section__subtitle">{subtitle}</span>}</header>
      {children}
    </section>
  )
}

import type { ReactNode } from 'react'
import type { Coverage, Deadline, Escalation, Extraction, Payout, WorkFile } from '../types'
import { factValue, longDate, money } from '../format'
import Citation from './Citation'
import { DecisionChip } from './chips'
import DecisionPanel from './DecisionPanel'
import LettersPanel from './LettersPanel'
import UploadPanel from './UploadPanel'

const OUTCOME_MARK: Record<string, string> = { ok: '✓', fails: '✕', unknown: '?', note: '·' }

function Section({ title, subtitle, children }: { title: string; subtitle?: string; children: ReactNode }) {
  return (
    <section className="section">
      <header className="section__head">
        <h3>{title}</h3>
        {subtitle && <span className="section__subtitle">{subtitle}</span>}
      </header>
      {children}
    </section>
  )
}

function EscalationBanner({ e }: { e: Escalation }) {
  if (!e.review) return null
  const must = e.level === 'escalate'
  return (
    <section className={`escalation escalation--${e.level}`} role="note" aria-label="Who decides">
      <div className="escalation__head">
        <span className="escalation__badge">{must ? 'Escalate' : 'Senior review'}</span>
        <strong>{must ? 'A senior must decide this file.' : 'A senior should review this file before it goes out.'}</strong>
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

function Triage({ items }: { items: string[] }) {
  const tone = (s: string) =>
    s.startsWith('[!]') ? 'urgent' : s.startsWith('[?]') ? 'question' : s.startsWith('[~]') ? 'confirm' : 'calm'
  return (
    <section className="triage" aria-label="Needs attention now">
      <h3>Needs attention now</h3>
      <ul>
        {items.map((it, i) => (
          <li key={i} className={`triage__item triage__item--${tone(it)}`}>
            {it.replace(/^\[.\]\s*/, '')}
          </li>
        ))}
      </ul>
    </section>
  )
}

function Facts({ facts }: { facts: Extraction }) {
  if (facts.facts.length === 0 && facts.conflicts.length === 0 && facts.rejected.length === 0) {
    return <p className="muted">No facts read from documents.</p>
  }
  return (
    <>
      {facts.facts.length > 0 && (
        <table className="facts">
          <tbody>
            {facts.facts.map((f) => (
              <tr key={f.name}>
                <th scope="row">{f.name.replace(/_/g, ' ')}</th>
                <td><strong>{factValue(f.value)}</strong></td>
                <td><Citation quote={f.quote} /><span className="facts__doc">{f.document}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {facts.conflicts.length > 0 && (
        <div className="callout callout--warn">
          <strong>Documents disagree:</strong>
          <ul>{facts.conflicts.map((c, i) => <li key={i}>{c.fact}: {c.what}</li>)}</ul>
        </div>
      )}
      {facts.rejected.length > 0 && (
        <details className="rejected">
          <summary>{facts.rejected.length} fact(s) not used (quote not found or disputed)</summary>
          <ul>{facts.rejected.map((r, i) => <li key={i}>{r}</li>)}</ul>
        </details>
      )}
    </>
  )
}

function CoverageWalk({ c }: { c: Coverage }) {
  return (
    <>
      <ol className="walk">
        {c.steps.map((s, i) => (
          <li key={i} className={`walk__step walk__step--${s.outcome}`}>
            <div className="walk__line">
              <span className={`mark mark--${s.outcome}`} aria-hidden>{OUTCOME_MARK[s.outcome]}</span>
              <div>
                <p className="walk__q">{s.question}</p>
                <p className="walk__a">{s.answer}</p>
                <Citation clause={s.clause} quote={s.quote} />
              </div>
            </div>
          </li>
        ))}
      </ol>
      {c.questions.length > 0 && (
        <div className="callout callout--question">
          <strong>Ask before deciding:</strong>
          <ul>{c.questions.map((q, i) => <li key={i}>{q}</li>)}</ul>
        </div>
      )}
      {c.confirm.length > 0 && (
        <div className="callout callout--confirm">
          <strong>Confirm before paying:</strong>
          <ul>{c.confirm.map((q, i) => <li key={i}>{q}</li>)}</ul>
        </div>
      )}
      {(c.limits.length > 0 || c.deductible || c.settlement) && (
        <dl className="kv">
          {c.limits.length > 0 && <><dt>Limits</dt><dd>{c.limits.join('; ')}</dd></>}
          {c.deductible && <><dt>Deductible</dt><dd>{c.deductible}</dd></>}
          {c.settlement && <><dt>Settlement</dt><dd>{c.settlement}</dd></>}
        </dl>
      )}
      {c.duties.length > 0 && (
        <div className="duties">
          <strong>Duties to check:</strong>
          <ul>{c.duties.map((d, i) => <li key={i}>{d.answer} <code className="clause">{d.clause}</code></li>)}</ul>
        </div>
      )}
      {c.warnings.length > 0 && c.warnings.map((w, i) => <p key={i} className="muted">Note: {w}</p>)}
    </>
  )
}

function Deadlines({ deadlines }: { deadlines: Deadline[] }) {
  const statusText = (d: Deadline) => {
    switch (d.status) {
      case 'met': return `Met (${longDate(d.done_date)})`
      case 'missed': return `Missed — ${d.late_by} day(s) late`
      case 'overdue': return `Overdue by ${d.late_by} day(s)`
      case 'open': return `Open — ${d.days_left} day(s) left${d.urgent ? ' · act now' : ''}`
      case 'waiting': return `Waiting for ${d.trigger_label}`
      default: return 'Not applicable'
    }
  }
  return (
    <table className="deadlines">
      <thead>
        <tr><th>Deadline</th><th>Due</th><th>Act by</th><th>Status</th></tr>
      </thead>
      <tbody>
        {deadlines.map((d) => (
          <tr key={d.id} className={`dl dl--${d.status}${d.urgent ? ' dl--urgent' : ''}`}>
            <td>
              {d.title}
              <span className="dl__cite">{d.cites.join('; ')}</span>
            </td>
            <td>{longDate(d.due)}</td>
            <td>{longDate(d.act_by)}</td>
            <td><span className={`status status--${d.status}`}>{statusText(d)}</span></td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function PayoutTable({ p }: { p: Payout }) {
  return (
    <>
      <table className="payout">
        <thead>
          <tr>
            <th>Coverage</th><th>Repl. cost</th><th>Deprec.</th><th>ACV</th>
            <th>Deductible</th><th>Pay now</th><th>Held back</th>
          </tr>
        </thead>
        <tbody>
          {p.coverages.map((c) => (
            <tr key={c.coverage}>
              <td>{c.label}{c.capped && <span className="tag">capped</span>}</td>
              <td>{money(c.rcv)}</td>
              <td>{money(c.depreciation)}</td>
              <td>{money(c.acv)}</td>
              <td>{money(c.deductible_now)}</td>
              <td>{money(c.pay_now)}</td>
              <td>{money(c.held_back)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th colSpan={5}>Total</th>
            <td>{money(p.pay_now)}</td>
            <td>{money(p.held_back)}</td>
          </tr>
        </tfoot>
      </table>
      <dl className="kv">
        <dt>Deductible</dt><dd>{p.deductible_note}</dd>
        {Number(p.prior_payments) > 0 && <><dt>Already paid</dt><dd>{money(p.prior_payments)}</dd></>}
        <dt>Net payable now</dt><dd><strong>{money(p.net_now)}</strong></dd>
        <dt>Owed in full once work is done</dt><dd>{money(p.pay_full)}</dd>
      </dl>
      {p.issues.length > 0 && (
        <div className="callout callout--warn">
          <strong>Check:</strong>
          <ul>{p.issues.map((x, i) => <li key={i}>{x}</li>)}</ul>
        </div>
      )}
      <details className="steps">
        <summary>How it adds up</summary>
        <ul>{p.steps.map((s, i) => <li key={i}>{s}</li>)}</ul>
      </details>
    </>
  )
}

interface WorksheetProps {
  wf: WorkFile
  onBack: () => void
  onUpdate: (wf: WorkFile) => void
}

export default function Worksheet({ wf, onBack, onUpdate }: WorksheetProps) {
  const v = wf.coverage?.verdict ?? ''
  const rec = wf.recommendation.decision
  return (
    <article className="worksheet">
      <button className="backlink" type="button" onClick={onBack}>← Claims queue</button>
      <header className="worksheet__head">
        <div>
          <h1>{wf.claim_id}</h1>
          <p className="worksheet__meta">
            {wf.state_name} · as of {longDate(wf.as_of)}
          </p>
          {wf.summary && <p className="worksheet__summary">{wf.summary}</p>}
        </div>
        <div className="worksheet__verdict">
          {wf.coverage && <span className={`verdict verdict--${v}`}>{wf.coverage.verdict_label}</span>}
          {rec && <span className="rec">Recommends <DecisionChip decision={rec} /></span>}
        </div>
      </header>

      {wf.escalation && <EscalationBanner e={wf.escalation} />}

      <Triage items={wf.triage} />

      {wf.coverage && (
        <UploadPanel claimId={wf.claim_id} asOf={wf.as_of ?? ''}
                     highlight={v === 'need_facts'} onUpdate={onUpdate} />
      )}

      {wf.facts && (
        <Section title="Facts from the documents" subtitle="each with the quote code checked">
          <Facts facts={wf.facts} />
        </Section>
      )}

      {wf.coverage && (
        <Section title="Coverage" subtitle={`walk on ${wf.coverage.form}`}>
          <CoverageWalk c={wf.coverage} />
        </Section>
      )}

      {wf.deadlines.length > 0 && (
        <Section title="Deadlines">
          <Deadlines deadlines={wf.deadlines} />
        </Section>
      )}

      {wf.payout && (
        <Section title="Payout">
          {wf.money?.rate && <p className="money-note">{wf.money.note}</p>}
          <PayoutTable p={wf.payout} />
        </Section>
      )}

      {wf.coverage && <DecisionPanel key={`${wf.claim_id}:${wf.recommendation.decision}:${wf.recommendation.amount ?? ''}`} wf={wf} />}
      {wf.coverage && <LettersPanel claimId={wf.claim_id} asOf={wf.as_of} />}

      {wf.notes.length > 0 && (
        <Section title="Not in this file">
          <ul className="muted">{wf.notes.map((n, i) => <li key={i}>{n}</li>)}</ul>
        </Section>
      )}

      <footer className="worksheet__foot">
        A licensed adjuster makes the coverage decision and signs what goes out.
        This worksheet shows the clauses and maths it rests on.
      </footer>
    </article>
  )
}

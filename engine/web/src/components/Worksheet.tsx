import type { ReactNode } from 'react'
import type { Coverage, Deadline, Escalation, Extraction, Payout, WorkFile } from '../types'
import { factValue, longDate, money } from '../format'
import Citation from './Citation'
import { DECISION_LABEL } from './chips'
import DecisionPanel from './DecisionPanel'
import LettersPanel from './LettersPanel'
import UploadPanel from './UploadPanel'

const OUTCOME_MARK: Record<string, string> = { ok: '✓', fails: '✕', unknown: '?', note: '·' }

function Section({ title, subtitle, children, id }: { title: string; subtitle?: string; children: ReactNode; id?: string }) {
  return (
    <section className="section" id={id}>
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

function PayoutTable({ p, currency }: { p: Payout; currency?: string }) {
  const m = (s: string | null | undefined) => money(s, currency)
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
              <td>{m(c.rcv)}</td>
              <td>{m(c.depreciation)}</td>
              <td>{m(c.acv)}</td>
              <td>{m(c.deductible_now)}</td>
              <td>{m(c.pay_now)}</td>
              <td>{m(c.held_back)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th colSpan={5}>Total</th>
            <td>{m(p.pay_now)}</td>
            <td>{m(p.held_back)}</td>
          </tr>
        </tfoot>
      </table>
      <dl className="kv">
        <dt>Deductible</dt><dd>{p.deductible_note}</dd>
        {Number(p.prior_payments) > 0 && <><dt>Already paid</dt><dd>{m(p.prior_payments)}</dd></>}
        <dt>Net payable now</dt><dd><strong>{m(p.net_now)}</strong></dd>
        <dt>Owed in full once work is done</dt><dd>{m(p.pay_full)}</dd>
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

// ---- The summary cards: the file at a glance, as a reader would want it --------------------------

const VERDICT_PILL: Record<string, string> = {
  covered: 'Covered', partly_covered: 'Partly covered', not_covered: 'Not covered', need_facts: 'Facts missing',
}

const PATH_LABEL: Record<string, string> = {
  pay: 'Pay covered loss', pay_in_part: 'Pay the covered part', deny: 'Deny, citing the clause',
  reserve_rights: 'Reserve rights', need_more_info: 'Get the missing facts',
}

const strip = (s: string) => s.replace(/^(Yes|No|Depends)[:.]?\s*/, '')
const sentence = (s: string) => {
  const t = s.trim()
  return t && !/[.!?]$/.test(t) ? `${t}.` : t
}

// The coverage story in two lines: what decided it, and the clause it rests on.
function coverageStory(c: Coverage, label?: string): { head: string; body: string; clause: string } {
  const failing = c.steps.find((st) => st.outcome === 'fails')
  const peril = c.steps.find((st) => /covered peril\?$/.test(st.question) && st.outcome === 'ok')
  const carve = c.steps.filter((st) => st.question.startsWith('Does the peril itself') && st.outcome === 'ok').pop()
  // A long listed-peril name ("Storm, cyclone, tempest, ...") reads better as the claim's own label.
  const full = c.peril ? c.peril.replace(/\s*\([^)]*\)\s*$/, '') : ''
  const perilName = full.length > 32 && label ? label : full
  switch (c.verdict) {
    case 'covered':
      return {
        head: perilName ? `Covered as ${perilName.toLowerCase()}.` : 'Covered.',
        body: carve ? sentence(strip(carve.answer))
          : `${full ? `${full} is an insured peril` : 'It is a covered peril'}, and no exclusion applies on the facts given.`,
        clause: carve?.clause ?? peril?.clause ?? '',
      }
    case 'partly_covered':
      return { head: 'Partly covered.', body: sentence(strip(failing?.answer ?? '')), clause: failing?.clause ?? '' }
    case 'not_covered':
      return { head: 'Not covered.', body: sentence(strip(failing?.answer ?? '')), clause: failing?.clause ?? '' }
    default:
      return {
        head: 'Facts are missing before a decision.',
        body: c.questions[0] ?? 'Answer the open questions below.',
        clause: c.steps.find((st) => st.outcome === 'unknown')?.clause ?? '',
      }
  }
}

function FactsCard({ wf }: { wf: WorkFile }) {
  const n = wf.card?.notice
  const read = wf.facts?.facts.find((f) => f.quote)
  return (
    <section className="card card--facts">
      <h3 className="card__label">File facts</h3>
      {read ? (
        <>
          <blockquote className="card__quote">“{read.quote}”</blockquote>
          <p className="card__check"><span className="tick" aria-hidden>✓</span>Quote checked in {read.document}</p>
        </>
      ) : n ? (
        <>
          <blockquote className="card__quote">“{n.text}”</blockquote>
          <p className="card__check">
            <span className="tick" aria-hidden>✓</span>
            {n.source ? `Quoted from the ${n.label}` : `As reported in ${n.label}`}
          </p>
        </>
      ) : (
        <p className="muted">{wf.summary}</p>
      )}
    </section>
  )
}

function DeadlinePayoutCard({ wf }: { wf: WorkFile }) {
  const live = wf.deadlines.filter((d) => d.due && d.status !== 'not_applicable')
  const blown = live.find((d) => d.status === 'missed' || d.status === 'overdue')
  const next = live.filter((d) => d.status === 'open').sort((a, b) => (a.due! < b.due! ? -1 : 1))[0]
  const p = wf.payout
  const ded = p ? Number(p.deductible) : 0
  return (
    <section className="card card--numbers">
      <h3 className="card__label">Deadlines &amp; payout</h3>
      {blown ? (
        <div className="figure">
          <span className="figure__label">Deadline missed</span>
          <span className="figure__value figure__value--terra">{longDate(blown.due)}</span>
          <span className="figure__note">{blown.title} · {blown.late_by} day(s) late</span>
        </div>
      ) : next ? (
        <div className="figure">
          <span className="figure__label">Next handling date</span>
          <span className="figure__value">{longDate(next.due)}</span>
          <span className="figure__note">{next.title}</span>
        </div>
      ) : (
        <div className="figure">
          <span className="figure__label">Deadlines</span>
          <span className="figure__value">{live.length ? 'All met' : 'None running'}</span>
          <span className="figure__note">{live.length ? `${live.length} deadline(s) on this file` : 'Waiting for the next event'}</span>
        </div>
      )}
      <div className="figure">
        <span className="figure__label">Payable now</span>
        <span className="figure__value">{p ? money(p.net_now, wf.money?.currency) : '—'}</span>
        <span className="figure__note">
          {!p ? 'No estimate on file yet'
            : ded > 0 ? `After ${money(p.deductible, wf.money?.currency)} deductible`
              : 'No deductible taken'}
          {wf.money?.rate ? ` · converted from rupees at ₹${wf.money.rate} = $1` : ''}
        </span>
      </div>
    </section>
  )
}

function CoverageCard({ wf }: { wf: WorkFile }) {
  const c = wf.coverage
  const rec = wf.recommendation
  if (!c) {
    return (
      <section className="card card--walk">
        <h3 className="card__label">Coverage walk</h3>
        <p className="card__head">No coverage map for this form yet.</p>
        <p className="card__body">Deadlines and payout still run; coverage is decided by hand.</p>
      </section>
    )
  }
  const story = coverageStory(c, wf.card?.peril_label)
  return (
    <section className="card card--walk">
      <h3 className="card__label">Coverage walk</h3>
      <p className="card__head">{story.head}</p>
      {story.body && <p className="card__body">{story.body}</p>}
      {story.clause && <a className="clausechip" href="#walk">{story.clause} <span aria-hidden>↗</span></a>}
      {rec.decision && (
        <div className="path">
          <div>
            <span className="path__label">Recommended path</span>
            <span className="path__name">{PATH_LABEL[rec.decision] ?? DECISION_LABEL[rec.decision] ?? rec.decision}</span>
          </div>
          {rec.amount && rec.decision !== 'deny' && <span className="path__amount">{money(rec.amount, wf.money?.currency)} net now</span>}
        </div>
      )}
      <p className="card__fine">
        {wf.escalation?.level === 'escalate' ? 'A senior must decide this file: see why below.'
          : wf.escalation?.level === 'review' ? 'A senior should review this file: see why below.'
            : 'The adjuster reviews the clauses and records the final decision.'}
      </p>
    </section>
  )
}

interface WorksheetProps {
  wf: WorkFile
  onUpdate: (wf: WorkFile) => void
}

export default function Worksheet({ wf, onUpdate }: WorksheetProps) {
  const v = wf.coverage?.verdict ?? ''
  const card = wf.card
  return (
    <article className="worksheet">
      <header className="claimhead">
        <div>
          <p className="claimhead__eyebrow">
            {card ? `${card.peril_label} · ${card.form_name || wf.state_name}` : wf.state_name}
          </p>
          <h1 className="claimhead__id">{wf.claim_id}</h1>
          {wf.summary && <p className="claimhead__summary">{wf.summary}</p>}
        </div>
        <div className="claimhead__pills">
          {v && <span className={`verdictpill verdictpill--${v}`}>{VERDICT_PILL[v] ?? wf.coverage?.verdict_label}</span>}
          {wf.escalation?.level === 'escalate' && <span className="verdictpill verdictpill--escalate">Escalate</span>}
        </div>
      </header>

      <div className="cards">
        <div className="cards__col">
          <FactsCard wf={wf} />
          <DeadlinePayoutCard wf={wf} />
        </div>
        <CoverageCard wf={wf} />
      </div>

      <h2 className="fullfile">The full file <span>{wf.state_name} · as of {longDate(wf.as_of)}</span></h2>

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
        <Section title="Coverage" subtitle={`walk on ${wf.coverage.form}`} id="walk">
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
          <PayoutTable p={wf.payout} currency={wf.money?.currency} />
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

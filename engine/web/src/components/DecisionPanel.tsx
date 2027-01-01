import { useState, type ReactNode } from 'react'
import { getClaimAudit, recordDecision } from '../api'
import type { AdjusterDecision, AuditLog, DecisionResult, WorkFile } from '../types'
import { DECISION_LABEL, DecisionChip } from './chips'

const DECISIONS: AdjusterDecision[] = ['pay', 'pay_in_part', 'deny', 'reserve_rights', 'need_more_info']

interface Props { wf: WorkFile }

export default function DecisionPanel({ wf }: Props) {
  const recommended = (DECISIONS.includes(wf.recommendation.decision as AdjusterDecision)
    ? wf.recommendation.decision
    : 'need_more_info') as AdjusterDecision
  const [decision, setDecision] = useState<AdjusterDecision>(recommended)
  const [actor, setActor] = useState('Adjuster')
  const [amount, setAmount] = useState(wf.recommendation.amount ?? '')
  const [reason, setReason] = useState('')
  const [latest, setLatest] = useState<DecisionResult | null>(null)
  const [audit, setAudit] = useState<AuditLog | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const alternate: AdjusterDecision = recommended === 'need_more_info' ? 'reserve_rights' : 'need_more_info'
  const corrected = decision !== recommended || (amount.trim() !== '' && amount.trim() !== (wf.recommendation.amount ?? ''))

  function choose(value: AdjusterDecision) {
    setDecision(value)
    if (value === recommended) setAmount(wf.recommendation.amount ?? '')
    else if (value === 'need_more_info' || value === 'reserve_rights') setAmount('')
  }

  async function save() {
    setBusy(true)
    setError('')
    try {
      const result = await recordDecision(wf.claim_id, {
        decision,
        actor: actor.trim() || 'Adjuster',
        amount: amount.trim() || null,
        reason: reason.trim(),
        as_of: wf.as_of,
      })
      setLatest(result)
      setReason('')
      try {
        setAudit(await getClaimAudit(wf.claim_id))
      } catch {
        setAudit(null)
      }
    } catch (e) {
      setError(String((e as Error).message ?? e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Section title="Your decision" subtitle="Choose a path, then record your call to the audit log">
      <div className="decision-options" aria-label="Decision options">
        <button type="button" className={`decision-option${decision === recommended ? ' decision-option--selected' : ''}`}
                aria-pressed={decision === recommended} onClick={() => choose(recommended)}>
          <span className="decision-option__eyebrow">Recommended</span>
          <strong><DecisionChip decision={recommended} /></strong>
          <span>{wf.recommendation.amount ? `Engine estimate: ${money(wf.recommendation.amount, wf.money?.currency)} net now.` : 'Based on the cited coverage walk and facts in this file.'}</span>
          {wf.recommendation.clauses.length > 0 && <small>Grounded in {wf.recommendation.clauses.join(', ')}</small>}
        </button>
        <button type="button" className={`decision-option${decision === alternate ? ' decision-option--selected' : ''}`}
                aria-pressed={decision === alternate} onClick={() => choose(alternate)}>
          <span className="decision-option__eyebrow">Alternative path</span>
          <strong><DecisionChip decision={alternate} /></strong>
          <span>{alternate === 'need_more_info'
            ? 'Keep the file open while you request supporting information or resolve an open question.'
            : 'If a decision cannot yet be made, assess whether a reservation is warranted under the policy and applicable law; route it for senior review.'}</span>
          <small>This is an adjuster-selected option, not a second engine recommendation.</small>
        </button>
      </div>

      <div className="decision-form">
        <label className="field"><span className="field__label">Final decision</span>
          <select value={decision} onChange={(e) => choose(e.target.value as AdjusterDecision)}>
            {DECISIONS.map((value) => <option key={value} value={value}>{DECISION_LABEL[value]}</option>)}
          </select>
        </label>
        <label className="field"><span className="field__label">Adjuster</span>
          <input value={actor} onChange={(e) => setActor(e.target.value)} autoComplete="name" />
        </label>
        <label className="field"><span className="field__label">Final amount (optional)</span>
          <input type="number" min="0" step="0.01" inputMode="decimal" value={amount}
                 onChange={(e) => setAmount(e.target.value)} placeholder="Leave blank if not applicable" />
        </label>
        <label className="field decision-form__reason"><span className="field__label">Reason for an edit</span>
          <input value={reason} onChange={(e) => setReason(e.target.value)}
                 placeholder={corrected ? 'Explain why you changed the recommendation' : 'Optional unless you change the recommendation'} />
        </label>
        {corrected && <p className="decision-form__hint">This differs from Golem’s recommendation and will be recorded as a correction.</p>}
        {error && <p className="upload__error" role="alert">{error}</p>}
        <button className="btn btn--primary" type="button" onClick={save} disabled={busy || (corrected && !reason.trim())}>
          {busy ? 'Recording…' : corrected ? 'Record edited decision' : 'Approve recommendation'}
        </button>
      </div>

      {(latest || audit) && <div className="audit-result" role="status" aria-live="polite">
        <div className="audit-result__head"><strong>Decision recorded</strong>
          {audit && <span className={audit.chain_intact ? 'audit-ok' : 'audit-broken'}>
            {audit.chain_intact ? 'Hash chain verified' : 'Hash chain check failed'}
          </span>}
        </div>
        {latest && <p>Entry #{latest.seq} · {latest.actor} · {latest.is_correction ? 'correction' : 'approved'} · {new Date(latest.at).toLocaleString()}</p>}
        {audit && <p>{audit.entries.length} decision{audit.entries.length === 1 ? '' : 's'} in this claim · {audit.corrections} correction{audit.corrections === 1 ? '' : 's'}</p>}
        {audit?.problems.map((problem, i) => <p className="audit-broken" key={i}>{problem}</p>)}
      </div>}
    </Section>
  )
}

function Section({ title, subtitle, children }: { title: string; subtitle?: string; children: ReactNode }) {
  return <section className="section"><header className="section__head"><h3>{title}</h3>{subtitle && <span className="section__subtitle">{subtitle}</span>}</header>{children}</section>
}

function money(amount: string, currency = 'USD') {
  const locale = currency === 'INR' ? 'en-IN' : 'en-US'
  return new Intl.NumberFormat(locale, { style: 'currency', currency }).format(Number(amount))
}

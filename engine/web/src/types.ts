// The shapes the workbench API returns (golem/web/serialize.py). Money fields are strings so the
// exact cents survive JSON; dates are ISO strings or null.

export interface Health {
  ok: boolean
  auth: 'enabled' | 'disabled'
  decisions: string[]
}

export type Outcome = 'ok' | 'fails' | 'unknown' | 'note'

export interface Step {
  question: string
  answer: string
  clause: string
  quote: string
  outcome: Outcome
}

export interface Coverage {
  claim_id: string
  form: string
  verdict: string
  verdict_label: string
  peril: string
  steps: Step[]
  questions: string[]
  confirm: string[]
  limits: string[]
  deductible: string
  settlement: string
  duties: Step[]
  warnings: string[]
}

export type DeadlineStatus =
  | 'waiting' | 'open' | 'met' | 'missed' | 'overdue' | 'not_applicable'

export interface Deadline {
  id: string
  title: string
  kind: string
  cites: string[]
  trigger: string
  trigger_label: string
  trigger_date: string | null
  due: string | null
  act_by: string | null
  done_date: string | null
  status: DeadlineStatus
  urgent: boolean
  days_left: number | null
  days_to_act: number | null
  late_by: number | null
  adjustments: string[]
  notes: string[]
}

export interface CoverageResult {
  coverage: string
  label: string
  settlement: string
  rcv: string
  depreciation: string
  nonrecoverable: string
  acv: string
  limit: string | null
  deductible_now: string
  pay_now: string
  pay_full: string
  held_back: string
  capped: boolean
}

export interface Payout {
  deductible: string
  deductible_note: string
  prior_payments: string
  pay_now: string
  pay_full: string
  held_back: string
  net_now: string
  coverages: CoverageResult[]
  steps: string[]
  issues: string[]
}

export interface Fact {
  name: string
  value: unknown
  document: string
  quote: string
}

export interface Extraction {
  facts: Fact[]
  rejected: string[]
  conflicts: { fact: string; what: string; quotes: string[] }[]
}

export interface Recommendation {
  decision: string
  amount: string | null
  clauses: string[]
  escalate?: boolean
}

export type EscalationLevel = 'escalate' | 'review' | 'none'

export interface EscalationTrigger {
  code: string
  severity: 'must' | 'should'
  detail: string
  clauses: string[]
}

export interface Escalation {
  level: EscalationLevel
  escalate: boolean
  review: boolean
  triggers: EscalationTrigger[]
}

export type AdjusterDecision = 'pay' | 'pay_in_part' | 'deny' | 'reserve_rights' | 'need_more_info'

export interface DecisionInput {
  decision: AdjusterDecision
  actor: string
  amount: string | null
  reason: string
  as_of?: string | null
}

export interface DecisionResult {
  seq: number
  at: string
  claim_id: string
  actor: string
  action: 'approve' | 'edit'
  is_correction: boolean
  recommended: { decision: string; amount: string | null; clauses: string[] }
  final: { decision: string; amount: string | null }
  reason: string
}

export interface AuditLog {
  claim_id: string
  entries: DecisionResult[]
  corrections: number
  chain_intact: boolean
  problems: string[]
}

export interface Letters {
  missing_documents: string
  coverage: string
}

export interface WorkFile {
  claim_id: string
  state: string
  state_name: string
  summary: string
  as_of: string | null
  triage: string[]
  facts: Extraction | null
  coverage: Coverage | null
  deadlines: Deadline[]
  payout: Payout | null
  escalation: Escalation | null
  notes: string[]
  recommendation: Recommendation
  money?: MoneyDisplay
  card?: ClaimCard
}

// The short labels the claim cards show (golem/web/cards.py).
export interface ClaimCard {
  title: string
  kind: string
  form_name: string
  peril_label: string
  notice: { text: string; source: string; label: string } | null
}

// How a claim's money is shown: in its policy's currency, or converted to dollars at a stated rate.
export interface MoneyDisplay {
  currency: string
  policy_currency: string
  rate: number | null
  rate_date: string | null
  note: string
}

export interface ClaimSummary {
  id: string
  state: string
  summary: string
  peril?: string
  form: string | null
  collection?: string | null
  has_estimate: boolean
  has_documents: boolean
}

export interface DeadlineCounts {
  overdue: number
  missed: number
  urgent: number
  open: number
  met: number
  total: number
}

export interface QueueRow {
  id: string
  title?: string
  kind?: string
  state: string
  state_name: string
  summary: string
  form: string | null
  verdict: string
  verdict_label: string
  peril: string
  decision: string
  net_now: string | null
  deadlines: DeadlineCounts
  open_questions: number
  escalate: boolean
  has_documents: boolean
}

export interface QueueResponse {
  rows: QueueRow[]
  total: number
  needs_attention: number
  verdicts: Record<string, number>
  as_of: string | null
}

// Immigration Desk — N-400 naturalization eligibility (golem/reason/eligibility.py).

export interface EligGate {
  id: string
  name: string
  status: 'pass' | 'fail' | 'unknown' | 'note' | 'review' | 'escalate'
  detail: string
  cites: string[]
  quote: string
  quote_cite: string
  question: string
}

export interface Presence {
  period_years: number
  period_start: string | null
  filing_date: string | null
  period_days: number
  required_days: number
  absent_days: number
  present_days: number
  trips: { label: string; absent_days: number }[]
}

export interface Eligibility {
  case_id: string
  basis: string
  basis_label: string
  verdict: string
  verdict_label: string
  gates: EligGate[]
  presence: Presence | null
  questions: string[]
  escalation: Escalation
  disclaimer: string
  warnings: string[]
}

export interface CaseRow {
  id: string
  basis: string
  basis_label: string
  verdict: string
  verdict_label: string
  needs_attention: boolean
}

export interface CasesResponse {
  cases: CaseRow[]
}

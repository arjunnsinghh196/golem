// Small status chips shared by the queue and the worksheet. Tone maps to the brand palette:
// leaf = verified/covered/pay, terracotta = denied/not covered, amber = partial/at-risk,
// slate = needs more, neutral = no walk yet.

const VERDICT_TONE: Record<string, string> = {
  covered: 'leaf', partly_covered: 'amber', not_covered: 'terra', need_facts: 'slate',
}
const VERDICT_LABEL: Record<string, string> = {
  covered: 'Covered', partly_covered: 'Partly covered', not_covered: 'Not covered',
  need_facts: "Can't decide yet",
}
const DECISION_TONE: Record<string, string> = {
  pay: 'leaf', pay_in_part: 'amber', deny: 'terra', reserve_rights: 'amber', need_more_info: 'slate',
}
const DECISION_LABEL: Record<string, string> = {
  pay: 'Pay', pay_in_part: 'Pay in part', deny: 'Deny',
  reserve_rights: 'Reserve rights', need_more_info: 'Need more info',
}

export function VerdictChip({ verdict }: { verdict: string }) {
  if (!verdict) return <span className="chip chip--neutral">No coverage map</span>
  return <span className={`chip chip--${VERDICT_TONE[verdict] ?? 'neutral'}`}>{VERDICT_LABEL[verdict] ?? verdict}</span>
}

export function DecisionChip({ decision }: { decision: string }) {
  if (!decision) return <span className="chip chip--ghost">—</span>
  return <span className={`chip chip--${DECISION_TONE[decision] ?? 'neutral'}`}>{DECISION_LABEL[decision] ?? decision}</span>
}

export { VERDICT_LABEL, DECISION_LABEL }

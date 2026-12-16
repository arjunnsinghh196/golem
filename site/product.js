const claims = {
  rain: {
    kind: 'Wind & rain · TFPA Homeowners',
    title: 'TX-RAIN-TFPA-001',
    summary: 'Spring storm tore shingles from the roof; rain came through the opening and damaged the bedroom.',
    verdict: 'Covered', tone: 'covered',
    quote: '“We heard a loud bang on the roof and then water started dripping through the bedroom ceiling within a few minutes.”',
    source: 'Checked against the first notice of loss',
    call: 'Wind made an opening; rain entered through it.',
    explanation: 'The policy’s windstorm peril includes ensuing rain when wind first opens the roof or wall.',
    citation: 'I.perils.3.b', decision: 'Pay covered loss', amount: '$1,944.00 net now',
    human: 'The adjuster reviews the clauses and records the final decision.',
    deadline: '4 May 2027', deadlineLabel: 'Acknowledge & begin investigation',
    payable: '$1,944.00', payableNote: 'After $1,800 wind/hail deductible',
  },
  roof: {
    kind: 'Roof leak · TFPA Homeowners',
    title: 'TX-ROOF-TFPA-001',
    summary: 'A storm-related roof leak is reported; inspection notes an older roof, rusted flashing, and long-term staining.',
    verdict: 'Needs more information', tone: 'pending',
    quote: '“The storm on May 3 damaged our roof and now the living room ceiling leaks.”',
    source: 'Cause is not established by the claim facts yet',
    call: 'The cause of damage is still unknown.',
    explanation: 'The coverage walk pauses when the peril facts needed for a decision are missing. Resolve the cause before deciding coverage.',
    citation: '', decision: 'Request more information', amount: 'No payout calculated',
    human: 'Ask for the missing cause information; the adjuster makes the coverage decision.',
    deadline: '21 May 2027', deadlineLabel: 'Acknowledge & begin investigation',
    payable: '—', payableNote: 'No estimate in this practice file',
  },
}

const tabs = [...document.querySelectorAll('[data-claim]')]
const $ = (id) => document.getElementById(id)

function showClaim(key) {
  const claim = claims[key]
  if (!claim) return
  tabs.forEach((tab) => {
    const active = tab.dataset.claim === key
    tab.classList.toggle('is-active', active)
    tab.setAttribute('aria-selected', String(active))
    tab.tabIndex = active ? 0 : -1
  })
  const panel = $('claim-panel')
  panel.setAttribute('aria-labelledby', `tab-${key}`)
  $('claim-kind').textContent = claim.kind
  $('claim-title').textContent = claim.title
  $('claim-summary').textContent = claim.summary
  $('claim-verdict').textContent = claim.verdict
  $('claim-verdict').className = `verdict verdict--${claim.tone}`
  $('claim-quote').textContent = claim.quote
  $('claim-source').textContent = claim.source
  $('call-title').textContent = claim.call
  $('claim-explanation').textContent = claim.explanation
  const citation = $('claim-citation')
  citation.textContent = claim.citation ? `${claim.citation} ↗` : 'Policy facts still needed'
  citation.href = claim.citation ? '#scope' : '#workflow'
  $('claim-decision').textContent = claim.decision
  $('claim-amount').textContent = claim.amount
  $('claim-human').textContent = claim.human
  $('claim-deadline').textContent = claim.deadline
  $('claim-deadline-label').textContent = claim.deadlineLabel
  $('claim-payable').textContent = claim.payable
  $('claim-payable-note').textContent = claim.payableNote
}

tabs.forEach((tab, i) => {
  tab.addEventListener('click', () => showClaim(tab.dataset.claim))
  tab.addEventListener('keydown', (event) => {
    if (!['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(event.key)) return
    event.preventDefault()
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1
      : (i + (event.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length
    tabs[next].focus()
    showClaim(tabs[next].dataset.claim)
  })
})

/* light / dark switch: the floating side button */
;(() => {
  const root = document.documentElement
  const btn = document.getElementById('themebtn')
  if (!btn) return
  const sync = () => {
    const dark = root.dataset.theme === 'dark'
    btn.setAttribute('aria-label', dark ? 'Switch to light mode' : 'Switch to dark mode')
  }
  btn.addEventListener('click', () => {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'
    try { localStorage.setItem('golem-theme', root.dataset.theme) } catch (e) {}
    sync()
  })
  sync()
})()

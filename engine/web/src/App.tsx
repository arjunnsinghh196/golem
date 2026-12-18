import { useEffect, useMemo, useState } from 'react'
import { getClaim, getQueue, ApiError } from './api'
import { clearApiKey, getApiKey } from './auth'
import type { QueueResponse, QueueRow, WorkFile } from './types'
import TopNav from './components/TopNav'
import type { Note } from './components/TopNav'
import { longDate } from './format'
import Rail from './components/Rail'
import Worksheet from './components/Worksheet'
import Login from './components/Login'
import ClaimPicker from './components/ClaimPicker'
import { savedChoice, saveChoice } from './choice'
import './App.css'

// A fixed "as of" date so the demo's deadline countdowns are stable (the examples are dated 2027).
const AS_OF = '2027-04-25'

// The needs-attention claims, turned into notifications for the bell.
function toNotes(rows: QueueRow[]): Note[] {
  const notes: Note[] = []
  for (const r of rows) {
    const od = r.deadlines.overdue + r.deadlines.missed
    if (od > 0) notes.push({ id: r.id, text: `${od} deadline${od === 1 ? '' : 's'} overdue`, tone: 'terra' })
    else if (r.deadlines.urgent > 0) notes.push({ id: r.id, text: `${r.deadlines.urgent} deadline${r.deadlines.urgent === 1 ? '' : 's'} to act on now`, tone: 'amber' })
    else if (r.open_questions > 0) notes.push({ id: r.id, text: `${r.open_questions} open question${r.open_questions === 1 ? '' : 's'}`, tone: 'slate' })
    else if (!r.has_documents) notes.push({ id: r.id, text: 'missing documents', tone: 'slate' })
  }
  return notes
}

const needsAttention = (r: QueueRow) =>
  r.escalate || r.open_questions > 0 || r.deadlines.overdue + r.deadlines.missed + r.deadlines.urgent > 0

export default function App() {
  // Resume an authenticated session if a key is already held for this tab; open dev mode has none,
  // so it starts at the sign-in screen's "open workbench" button.
  const [authed, setAuthed] = useState(() => getApiKey() !== null)
  const [queue, setQueue] = useState<QueueResponse | null>(null)
  const [openId, setOpenId] = useState<string | null>(null)
  const [wf, setWf] = useState<WorkFile | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  // The claims chosen after sign-in (null: not chosen yet, so ask), and whether the picker is open.
  const [chosen, setChosen] = useState<string[] | null>(() => savedChoice())
  const [picking, setPicking] = useState(false)
  // The header's claim search and needs-attention filter narrow the queue rail.
  const [search, setSearch] = useState('')
  const [attentionOnly, setAttentionOnly] = useState(false)

  const signOut = () => {
    clearApiKey(); saveChoice(null); setChosen(null); setAuthed(false)
    setQueue(null); setOpenId(null); setWf(null); setError(null)
  }

  // A rejected key (401) can only mean this session is no longer signed in: drop it and go back.
  const onError = (e: unknown) => {
    if (e instanceof ApiError && e.status === 401) {
      signOut()
      setError('Your session was rejected. Sign in again.')
    } else {
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  useEffect(() => {
    if (!authed || !chosen) return
    getQueue(AS_OF, chosen)
      .then((q) => {
        setQueue(q)
        // Open the first file, as a reader would; the queue stays on the left to switch.
        setOpenId((cur) => cur ?? q.rows[0]?.id ?? null)
      })
      .catch(onError)
  }, [authed, chosen])

  useEffect(() => {
    if (!openId) return
    setLoading(true)
    setError(null)
    getClaim(openId, AS_OF)
      .then(setWf)
      .catch(onError)
      .finally(() => setLoading(false))
  }, [openId])

  const notes = useMemo(() => (queue ? toNotes(queue.rows) : []), [queue])
  const rows = useMemo(() => {
    if (!queue) return null
    const q = search.trim().toLowerCase()
    return queue.rows.filter((r) => (!attentionOnly || needsAttention(r)) &&
      (!q || [r.id, r.state, r.summary, r.title ?? ''].some((x) => x.toLowerCase().includes(q))))
  }, [queue, search, attentionOnly])
  const open = (id: string) => { if (id !== openId) { setWf(null); setOpenId(id) } }

  // A re-read from documents returns the worksheet without the card labels: keep the ones we have.
  const update = (next: WorkFile) => setWf((prev) => ({ ...next, card: next.card ?? prev?.card }))

  if (!authed) return <Login onSignIn={() => setAuthed(true)} />
  if (!chosen || picking) {
    return (
      <ClaimPicker initial={chosen}
        onDone={(ids) => {
          saveChoice(ids); setQueue(null); setOpenId(null); setWf(null); setError(null)
          setChosen(ids); setPicking(false)
        }}
        onCancel={chosen ? () => setPicking(false) : undefined} />
    )
  }

  return (
    <div className="app">
      <div className="app__bg" aria-hidden />
      <TopNav
        onHome={() => { if (queue?.rows[0]) open(queue.rows[0].id) }}
        search={search} onSearch={setSearch}
        notes={notes} onOpenClaim={open}
        attentionOnly={attentionOnly} onAttentionOnly={setAttentionOnly}
        asOfLabel={longDate(AS_OF)} onSignOut={signOut}
      />
    <div className="desk">
      <div className="window">
        <header className="window__bar">
          <span className="window__dots" aria-hidden><i /><i /><i /></span>
          <span className="window__path">Golem <span aria-hidden>/</span> Claims workbench</span>
          <span className="window__tools">
            <span className="winpill">Practice data</span>
          </span>
        </header>

        <div className="window__body">
          <Rail rows={rows} openId={openId} onOpen={open}
                onChange={() => setPicking(true)} />

          <main id="main" className="pane">
            {error && <div className="banner banner--error" role="alert">{error}</div>}
            {wf && !loading ? (
              <Worksheet wf={wf} onUpdate={update} />
            ) : queue && queue.rows.length === 0 ? (
              <State title="None of the chosen claims could be worked" note="Change claims to pick others." />
            ) : (
              !error && <State spinner title={queue ? 'Working the file…' : 'Working the chosen claims…'}
                               note="Reading the policy, counting the deadlines, doing the maths." />
            )}
            <p className="pane__foot">
              Practice-file walkthrough · results from the current local engine · not a live claim,
              adjuster-reviewed answer, or decision
            </p>
          </main>
        </div>
      </div>
    </div>

      <footer className="appfoot">
        <div className="appfoot__inner">
          <img className="appfoot__mascot" src="/golem-mascot.webp"
               alt="" width="280" height="522" />
          <div className="appfoot__body">
            <span className="wmk wmk--sm" aria-hidden>
              g
              <svg className="odot" viewBox="0 0 30 30"><circle cx="15" cy="15" r="12" /><rect x="18" y="8" width="2.6" height="14" rx="1.3" /></svg>
              lem
            </span>
            <p className="appfoot__tag">The claims workbench — every file worked end to end, each answer citing its clause.</p>
            <p className="appfoot__copy">
              © 2026 Golem · Practice environment ·{' '}
              <a href="#" onClick={(e) => e.preventDefault()}>Privacy</a> ·{' '}
              <a href="#" onClick={(e) => e.preventDefault()}>Terms</a>
            </p>
          </div>
          <span className="appfoot__status"><span className="appfoot__dot" /> Practice claims only</span>
        </div>
      </footer>
    </div>
  )
}

function State({ title, note, spinner }: { title: string; note?: string; spinner?: boolean }) {
  return (
    <div className="state">
      {spinner ? <span className="spinner" aria-hidden /> : <span className="state__mark" aria-hidden />}
      <h2 className="state__title">{title}</h2>
      {note && <p className="state__note">{note}</p>}
    </div>
  )
}

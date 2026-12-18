import { useEffect, useMemo, useState } from 'react'
import { getClaim, getQueue, ApiError } from './api'
import { clearApiKey, getApiKey } from './auth'
import type { QueueResponse, QueueRow, WorkFile } from './types'
import TopNav from './components/TopNav'
import type { Note } from './components/TopNav'
import Queue from './components/Queue'
import Worksheet from './components/Worksheet'
import Login from './components/Login'
import ClaimPicker from './components/ClaimPicker'
import { savedChoice, saveChoice } from './choice'
import { longDate } from './format'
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

export default function App() {
  // Resume an authenticated session if a key is already held for this tab; open dev mode has none,
  // so it starts at the sign-in screen's "open workbench" button.
  const [authed, setAuthed] = useState(() => getApiKey() !== null)
  const [queue, setQueue] = useState<QueueResponse | null>(null)
  const [openId, setOpenId] = useState<string | null>(null)
  const [wf, setWf] = useState<WorkFile | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [attentionOnly, setAttentionOnly] = useState(false)
  // The claims chosen after sign-in (null: not chosen yet, so ask), and whether the picker is open.
  const [chosen, setChosen] = useState<string[] | null>(() => savedChoice())
  const [picking, setPicking] = useState(false)

  const signOut = () => { clearApiKey(); saveChoice(null); setChosen(null); setAuthed(false); setQueue(null); setOpenId(null); setWf(null); setError(null) }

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
    getQueue(AS_OF, chosen).then(setQueue).catch(onError)
  }, [authed, chosen])

  useEffect(() => {
    if (!openId) return
    setLoading(true)
    setError(null)
    setWf(null)
    getClaim(openId, AS_OF)
      .then(setWf)
      .catch(onError)
      .finally(() => setLoading(false))
  }, [openId])

  const notes = useMemo(() => (queue ? toNotes(queue.rows) : []), [queue])

  const home = () => { setOpenId(null); setWf(null); setError(null) }
  const open = (id: string) => { setSearch(''); setOpenId(id) }

  if (!authed) return <Login onSignIn={() => setAuthed(true)} />
  if (!chosen || picking) {
    return (
      <ClaimPicker initial={chosen}
        onDone={(ids) => { saveChoice(ids); setQueue(null); setChosen(ids); setPicking(false); home() }}
        onCancel={chosen ? () => setPicking(false) : undefined} />
    )
  }

  return (
    <div className="app">
      {/* Same watercolor night scene as the site (dark mode), full-bleed at 50%. */}
      <div className="app__bg" aria-hidden />
      <TopNav
        onHome={home}
        search={search} onSearch={setSearch}
        notes={notes} onOpenClaim={open}
        attentionOnly={attentionOnly} onAttentionOnly={setAttentionOnly}
        asOfLabel={longDate(AS_OF)} onSignOut={signOut}
      />
      <aside className="prototype-banner" aria-label="Prototype data notice">
        <span className="prototype-banner__mark" aria-hidden="true">i</span>
        <p><strong>Practice workspace.</strong> This local prototype uses synthetic claims. Do not upload real policyholder documents; document text is sent to the selected model provider for extraction.</p>
        <span className="prototype-banner__scope">{chosen.length} claim{chosen.length === 1 ? '' : 's'} chosen</span>
        <button type="button" className="btn btn--sm" onClick={() => setPicking(true)}>Change claims</button>
      </aside>
      <main id="main" className="app__main">
        {error && <div className="banner banner--error">{error}</div>}

        {openId ? (
          loading || !wf ? (
            <Loading title="Working the file…"
                     note="Reading the policy, counting the deadlines, doing the maths." />
          ) : (
            <Worksheet wf={wf} onBack={home} onUpdate={setWf} />
          )
        ) : queue ? (
          queue.total === 0
            ? <Empty title="No claims yet" note="Practice claims will appear here once they're added." />
            : <Queue data={queue} onOpen={open} search={search} attentionOnly={attentionOnly} />
        ) : (
          !error && <Loading title="Loading the queue…" />
        )}
      </main>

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

function Loading({ title, note }: { title: string; note?: string }) {
  return (
    <div className="state">
      <span className="spinner" aria-hidden />
      <h2 className="state__title">{title}</h2>
      {note && <p className="state__note">{note}</p>}
    </div>
  )
}

function Empty({ title, note }: { title: string; note?: string }) {
  return (
    <div className="state">
      <span className="state__mark" aria-hidden />
      <h2 className="state__title">{title}</h2>
      {note && <p className="state__note">{note}</p>}
    </div>
  )
}

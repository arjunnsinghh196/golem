import { useEffect, useState } from 'react'
import { getClaim, getQueue, ApiError } from './api'
import { clearApiKey, getApiKey } from './auth'
import type { QueueResponse, WorkFile } from './types'
import Rail from './components/Rail'
import Worksheet from './components/Worksheet'
import Login from './components/Login'
import ClaimPicker from './components/ClaimPicker'
import { savedChoice, saveChoice } from './choice'
import './App.css'

// A fixed "as of" date so the demo's deadline countdowns are stable (the examples are dated 2027).
const AS_OF = '2027-04-25'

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
    <div className="desk">
      <div className="window">
        <header className="window__bar">
          <span className="window__dots" aria-hidden><i /><i /><i /></span>
          <span className="window__path">Golem <span aria-hidden>/</span> Claims workbench</span>
          <span className="window__tools">
            <span className="pill">Practice data</span>
            <button type="button" className="window__signout" onClick={signOut}>Sign out</button>
          </span>
        </header>

        <div className="window__body">
          <Rail rows={queue?.rows ?? null} openId={openId}
                onOpen={(id) => { if (id !== openId) { setWf(null); setOpenId(id) } }}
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

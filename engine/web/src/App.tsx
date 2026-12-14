import { useEffect, useState } from 'react'
import { getClaim, getQueue } from './api'
import type { QueueResponse, WorkFile } from './types'
import TopNav from './components/TopNav'
import Queue from './components/Queue'
import Worksheet from './components/Worksheet'
import Sketch from './components/Sketch'
import './App.css'

// A fixed "as of" date so the demo's deadline countdowns are stable (the examples are dated 2027).
const AS_OF = '2027-04-25'

export default function App() {
  const [queue, setQueue] = useState<QueueResponse | null>(null)
  const [openId, setOpenId] = useState<string | null>(null)
  const [wf, setWf] = useState<WorkFile | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getQueue(AS_OF).then(setQueue).catch((e) => setError(String(e.message ?? e)))
  }, [])

  useEffect(() => {
    if (!openId) return
    setLoading(true)
    setError(null)
    setWf(null)
    getClaim(openId, AS_OF)
      .then(setWf)
      .catch((e) => setError(String(e.message ?? e)))
      .finally(() => setLoading(false))
  }, [openId])

  const home = () => { setOpenId(null); setWf(null); setError(null) }

  return (
    <div className="app">
      <TopNav onHome={home} />
      <main className="app__main">
        {error && <div className="banner banner--error">{error}</div>}

        {openId ? (
          loading || !wf ? (
            <Sketch image="sketch-loading.png" working title="Working the file…"
                    note="Reading the policy, counting the deadlines, doing the maths." />
          ) : (
            <Worksheet wf={wf} onBack={home} onUpdate={setWf} />
          )
        ) : queue ? (
          queue.total === 0
            ? <Sketch image="sketch-empty-queue.png" title="No claims yet"
                      note="Practice claims will appear here once they're added." />
            : <Queue data={queue} onOpen={setOpenId} />
        ) : (
          !error && <Sketch image="sketch-loading.png" working title="Loading the queue…" />
        )}
      </main>
    </div>
  )
}

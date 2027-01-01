import { useEffect, useMemo, useState } from 'react'
import { getClaims } from '../api'
import type { ClaimSummary } from '../types'

// Asked right after sign-in: which claims to work this session. Working a claim runs the whole
// engine on it, so a short, chosen queue loads fast and keeps the demo on the files that matter.
// The choice is kept for the tab (sessionStorage) and can be changed from the queue.

const PLACE: Record<string, string> = { TX: 'Texas', FL: 'Florida', IN: 'India' }

// A group is a jurisdiction and, in India, the storm the claim comes from; elsewhere, the collection
// (the small example set, the 92 worked practice claims, or the 44 grounded on real storms & forms).
function groupOf(c: ClaimSummary): string {
  const place = PLACE[c.state] ?? c.state
  if (c.state === 'IN') {
    const id = c.id.toUpperCase()
    const s = c.summary.toLowerCase()
    if (s.includes('michaung')) return 'India · Cyclone Michaung (Dec 2023)'
    if (s.includes('biparjoy')) return 'India · Cyclone Biparjoy (Jun 2023)'
    if (id.startsWith('IN-FIRE')) return 'India · fire and short circuit'
    return 'India · other losses'
  }
  if (c.collection === 'practice') return `${place} · practice set (worked end to end)`
  if (c.collection === 'grounded') return `${place} · grounded in real storms & forms`
  return `${place} · examples`
}

// A short sample that shows each part of the engine once.
const SAMPLE = ['TX-RAIN-TFPA-001', 'FL-WIND-001', 'IN-FLOOD-101', 'IN-FLOOD-107', 'IN-CYC-107', 'IN-FIRE-103', 'IN-FLOOD-106']

export default function ClaimPicker({ initial, onDone, onCancel }:
  { initial: string[] | null; onDone: (ids: string[]) => void; onCancel?: () => void }) {
  const [claims, setClaims] = useState<ClaimSummary[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [picked, setPicked] = useState<Set<string>>(new Set(initial ?? []))
  const [firstTime] = useState(initial === null)   // pre-tick the sample only on the first visit
  const [openGroup, setOpenGroup] = useState<string | null>(null)

  useEffect(() => {
    getClaims()
      .then((r) => {
        setClaims(r.claims)
        if (firstTime) setPicked(new Set(r.claims.map((c) => c.id).filter((id) => SAMPLE.includes(id))))
      })
      .catch((e) => setError(e instanceof Error ? e.message : String(e)))
  }, [firstTime])

  const groups = useMemo(() => {
    const m = new Map<string, ClaimSummary[]>()
    for (const c of claims ?? []) {
      const g = groupOf(c)
      m.set(g, [...(m.get(g) ?? []), c])
    }
    return [...m.entries()]
  }, [claims])

  const toggle = (ids: string[], on: boolean) => {
    const next = new Set(picked)
    ids.forEach((id) => (on ? next.add(id) : next.delete(id)))
    setPicked(next)
  }

  const all = claims?.map((c) => c.id) ?? []

  return (
    <div className="picker">
      <section className="picker__card" aria-labelledby="picker-title">
        <span className="login__eyebrow">Practice workspace · step 2 of 2</span>
        <h1 id="picker-title">Which claims do you want to work?</h1>
        <p className="login__hint">Only the claims you pick are loaded and worked. You can change this from the queue.</p>

        {error && <div className="banner banner--error" role="alert">{error}</div>}
        {!claims && !error && <p className="login__hint">Loading the claim list…</p>}

        {claims && (
          <>
            <div className="picker__quick">
              <button type="button" className="btn btn--sm" onClick={() => setPicked(new Set(all.filter((id) => SAMPLE.includes(id))))}>A short sample</button>
              <button type="button" className="btn btn--sm" onClick={() => setPicked(new Set(all.filter((id) => id.startsWith('IN-'))))}>India only</button>
              <button type="button" className="btn btn--sm" onClick={() => setPicked(new Set(all.filter((id) => !id.startsWith('IN-'))))}>US only</button>
              <button type="button" className="btn btn--sm btn--ghost" onClick={() => setPicked(new Set())}>Clear</button>
            </div>

            <ul className="picker__groups">
              {groups.map(([name, items]) => {
                const ids = items.map((c) => c.id)
                const n = ids.filter((id) => picked.has(id)).length
                const expanded = openGroup === name
                return (
                  <li key={name} className="picker__group">
                    <div className="picker__row">
                      <label className="picker__label">
                        <input type="checkbox" checked={n === ids.length}
                               ref={(el) => { if (el) el.indeterminate = n > 0 && n < ids.length }}
                               onChange={(e) => toggle(ids, e.target.checked)} />
                        <span>{name}</span>
                      </label>
                      <button type="button" className="picker__count" aria-expanded={expanded}
                              onClick={() => setOpenGroup(expanded ? null : name)}>
                        {n}/{ids.length} {expanded ? '▴' : '▾'}
                      </button>
                    </div>
                    {expanded && (
                      <ul className="picker__claims">
                        {items.map((c) => (
                          <li key={c.id}>
                            <label className="picker__claim">
                              <input type="checkbox" checked={picked.has(c.id)} onChange={(e) => toggle([c.id], e.target.checked)} />
                              <span className="picker__id">{c.id}</span>
                              <span className="picker__sum">{c.summary}</span>
                            </label>
                          </li>
                        ))}
                      </ul>
                    )}
                  </li>
                )
              })}
            </ul>

            <button type="button" className="btn btn--primary btn--block" disabled={picked.size === 0}
                    onClick={() => onDone(all.filter((id) => picked.has(id)))}>
              {picked.size === 0 ? 'Pick at least one claim' : `Work ${picked.size} claim${picked.size === 1 ? '' : 's'}`}
            </button>
            {onCancel && <button type="button" className="btn btn--ghost btn--block" onClick={onCancel}>Keep the current queue</button>}
          </>
        )}
      </section>
    </div>
  )
}

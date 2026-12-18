import type { QueueRow } from '../types'

// The practice queue down the left of the window: one quiet card per chosen claim. The dot is the
// file's state at a glance: terracotta when a senior must decide or a deadline is blown, amber when
// a question or check is open, leaf when the file is clean.
function tone(r: QueueRow): string {
  if (r.escalate || r.deadlines.overdue + r.deadlines.missed > 0) return 'terra'
  if (r.open_questions > 0 || r.deadlines.urgent > 0 || r.verdict === 'need_facts') return 'amber'
  if (r.verdict === 'covered' || r.verdict === 'not_covered' || r.verdict === 'partly_covered') return 'leaf'
  return 'quiet'
}

const TONE_LABEL: Record<string, string> = {
  terra: 'A senior must decide, or a deadline is past',
  amber: 'A question or check is open',
  leaf: 'Worked; nothing blocking',
  quiet: 'Not worked by a coverage map',
}

export default function Rail({ rows, openId, onOpen, onChange }:
  { rows: QueueRow[] | null; openId: string | null; onOpen: (id: string) => void; onChange: () => void }) {
  return (
    <aside className="rail" aria-label="Practice queue">
      <header className="rail__head">
        <span>Practice queue</span>
        <span>{rows ? `${rows.length} file${rows.length === 1 ? '' : 's'}` : '…'}</span>
      </header>
      {!rows && <p className="rail__hint">Working the chosen claims…</p>}
      <ul className="rail__list">
        {rows?.map((r) => {
          const t = tone(r)
          return (
            <li key={r.id}>
              <button type="button" className={`rail__card${r.id === openId ? ' is-open' : ''}`}
                      aria-current={r.id === openId ? 'true' : undefined} onClick={() => onOpen(r.id)}>
                <span className="rail__kind">{r.kind ?? r.state}</span>
                <span className={`rail__dot rail__dot--${t}`} title={TONE_LABEL[t]} aria-label={TONE_LABEL[t]} />
                <span className="rail__title">{r.title ?? r.id}</span>
                <span className="rail__id">{r.id}</span>
              </button>
            </li>
          )
        })}
      </ul>
      <footer className="rail__foot">
        <span>Illustrative practice files only</span>
        <button type="button" className="rail__change" onClick={onChange}>Change claims</button>
      </footer>
    </aside>
  )
}

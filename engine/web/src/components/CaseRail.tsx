import type { CaseRow } from '../types'

// The N-400 case queue, same look as the claims rail. The dot: terracotta when it fails a test or
// must be referred, amber when a fact is missing or a discretionary review is open, leaf when it
// meets every test cleanly.
function tone(r: CaseRow): string {
  if (r.verdict === 'fails_a_test' || r.verdict === 'refer') return 'terra'
  if (r.verdict === 'need_facts') return 'amber'
  if (r.verdict === 'meets_tests') return 'leaf'
  return 'quiet'
}

const TONE_LABEL: Record<string, string> = {
  terra: 'Fails a test, or must be referred to a person',
  amber: 'A fact is missing',
  leaf: 'Meets every test',
  quiet: 'Not yet assessed',
}

export default function CaseRail({ rows, openId, onOpen }:
  { rows: CaseRow[] | null; openId: string | null; onOpen: (id: string) => void }) {
  return (
    <aside className="rail" aria-label="Naturalization cases">
      <header className="rail__head">
        <span>Practice cases</span>
        <span>{rows ? `${rows.length} case${rows.length === 1 ? '' : 's'}` : '…'}</span>
      </header>
      {!rows && <p className="rail__hint">Loading the cases…</p>}
      <ul className="rail__list">
        {rows?.map((r) => {
          const t = tone(r)
          return (
            <li key={r.id}>
              <button type="button" className={`rail__card${r.id === openId ? ' is-open' : ''}`}
                      aria-current={r.id === openId ? 'true' : undefined} onClick={() => onOpen(r.id)}>
                <span className="rail__kind">{r.basis_label}</span>
                <span className={`rail__dot rail__dot--${t}`} title={TONE_LABEL[t]} aria-label={TONE_LABEL[t]} />
                <span className="rail__title">{r.verdict_label}</span>
                <span className="rail__id">{r.id}</span>
              </button>
            </li>
          )
        })}
      </ul>
      <footer className="rail__foot">
        <span>Source-grounded practice cases · not legal advice</span>
      </footer>
    </aside>
  )
}

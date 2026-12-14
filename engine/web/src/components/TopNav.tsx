import { useEffect, useRef, useState } from 'react'
import { IconBell, IconSearch, IconSettings, IconCheck } from './icons'

// The product-world chrome: the wordmark, the pill nav (only Claims is live; the rest read as
// "soon"), and the right-hand cluster — a working search, a notifications bell fed by the real
// needs-attention claims, a settings popover, and the avatar menu.

const NAV = [
  { key: 'overview', label: 'Overview', soon: true },
  { key: 'work', label: 'Work Queue', soon: true },
  { key: 'policies', label: 'Policies', soon: true },
  { key: 'quotes', label: 'Quotes', soon: true },
  { key: 'claims', label: 'Claims', soon: false },
]

export interface Note { id: string; text: string; tone: 'terra' | 'amber' | 'slate' }

interface Props {
  onHome: () => void
  search: string
  onSearch: (s: string) => void
  notes: Note[]
  onOpenClaim: (id: string) => void
  attentionOnly: boolean
  onAttentionOnly: (b: boolean) => void
  asOfLabel: string
  onSignOut: () => void
}

type Menu = null | 'search' | 'bell' | 'settings' | 'avatar'

export default function TopNav(p: Props) {
  const [menu, setMenu] = useState<Menu>(null)
  const rootRef = useRef<HTMLDivElement>(null)
  const searchRef = useRef<HTMLInputElement>(null)

  // Close any open popover on an outside click or Escape.
  useEffect(() => {
    if (!menu) return
    function onDown(e: MouseEvent) {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) setMenu(null)
    }
    function onKey(e: KeyboardEvent) { if (e.key === 'Escape') setMenu(null) }
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => { document.removeEventListener('mousedown', onDown); document.removeEventListener('keydown', onKey) }
  }, [menu])

  useEffect(() => { if (menu === 'search') searchRef.current?.focus() }, [menu])

  const toggle = (m: Menu) => setMenu((cur) => (cur === m ? null : m))

  return (
    <header className="topnav">
      <button className="topnav__brand" onClick={p.onHome} type="button" aria-label="Golem, home">
        <span className="wmk">
          g
          <svg className="odot" viewBox="0 0 30 30" aria-hidden="true">
            <circle cx="15" cy="15" r="12" />
            <rect x="18" y="8" width="2.6" height="14" rx="1.3" />
          </svg>
          lem
        </span>
      </button>

      <nav className="topnav__pills" aria-label="Sections">
        {NAV.map((n) => (
          <span
            key={n.key}
            className={`pill${!n.soon ? ' pill--active' : ''}${n.soon ? ' pill--soon' : ''}`}
            title={n.soon ? 'Coming soon' : undefined}
          >
            {n.label}
            {n.soon && <span className="pill__soon">soon</span>}
          </span>
        ))}
      </nav>

      <div className="topnav__right" ref={rootRef}>
        {/* Search */}
        <div className="iconmenu">
          <button type="button" className={`iconbtn${menu === 'search' ? ' iconbtn--on' : ''}`}
                  aria-label="Search claims" aria-expanded={menu === 'search'} onClick={() => toggle('search')}>
            <IconSearch />
          </button>
          {menu === 'search' && (
            <div className="pop pop--search" role="dialog" aria-label="Search">
              <IconSearch />
              <input ref={searchRef} type="search" placeholder="Search claim id, state or summary…"
                     value={p.search} onChange={(e) => p.onSearch(e.target.value)} />
              {p.search && <button type="button" className="pop__clear" onClick={() => p.onSearch('')}>Clear</button>}
            </div>
          )}
        </div>

        {/* Notifications */}
        <div className="iconmenu">
          <button type="button" className={`iconbtn${menu === 'bell' ? ' iconbtn--on' : ''}`}
                  aria-label={`Notifications (${p.notes.length})`} aria-expanded={menu === 'bell'} onClick={() => toggle('bell')}>
            <IconBell />
            {p.notes.length > 0 && <span className="iconbtn__dot">{p.notes.length}</span>}
          </button>
          {menu === 'bell' && (
            <div className="pop pop--list" role="dialog" aria-label="Notifications">
              <h4 className="pop__head">Needs attention</h4>
              {p.notes.length === 0 ? (
                <p className="pop__empty">Nothing flagged. The queue is clear.</p>
              ) : (
                <ul className="pop__notes">
                  {p.notes.map((n) => (
                    <li key={n.id}>
                      <button type="button" onClick={() => { p.onOpenClaim(n.id); setMenu(null) }}>
                        <span className={`dot dot--${n.tone}`} />
                        <span className="pop__note-text"><strong>{n.id}</strong> — {n.text}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>

        {/* Settings */}
        <div className="iconmenu">
          <button type="button" className={`iconbtn${menu === 'settings' ? ' iconbtn--on' : ''}`}
                  aria-label="Settings" aria-expanded={menu === 'settings'} onClick={() => toggle('settings')}>
            <IconSettings />
          </button>
          {menu === 'settings' && (
            <div className="pop pop--menu" role="dialog" aria-label="Settings">
              <h4 className="pop__head">View settings</h4>
              <button type="button" className="pop__toggle" role="switch" aria-checked={p.attentionOnly}
                      onClick={() => p.onAttentionOnly(!p.attentionOnly)}>
                <span>Needs-attention only</span>
                <span className={`switch${p.attentionOnly ? ' switch--on' : ''}`}><span className="switch__knob" /></span>
              </button>
              <p className="pop__meta">As of {p.asOfLabel} · practice claims only</p>
            </div>
          )}
        </div>

        {/* Avatar */}
        <div className="iconmenu">
          <button type="button" className="topnav__avatar" aria-label="Your account"
                  aria-expanded={menu === 'avatar'} onClick={() => toggle('avatar')}>AD</button>
          {menu === 'avatar' && (
            <div className="pop pop--menu pop--right" role="dialog" aria-label="Account">
              <div className="pop__who">
                <span className="topnav__avatar topnav__avatar--sm" aria-hidden>AD</span>
                <div><strong>Adjuster Demo</strong><span className="pop__meta">Supervisor</span></div>
              </div>
              <button type="button" className="pop__item"><IconCheck /> Practice workspace</button>
              <button type="button" className="pop__item pop__item--sep" onClick={p.onSignOut}>Sign out</button>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}

// The pill nav of the product world. Routes mirror the planned app: app.golem.ai/cases,
// /knowledge, /settings. Only Cases is live today; the rest are shown but marked "soon" so the
// shape of the product reads without pretending the pages exist.
const NAV = [
  { key: 'overview', label: 'Overview', soon: true },
  { key: 'cases', label: 'Cases', soon: false },
  { key: 'knowledge', label: 'Knowledge', soon: true },
  { key: 'settings', label: 'Settings', soon: true },
]

export default function TopNav({ onHome }: { onHome: () => void }) {
  return (
    <header className="topnav">
      <button className="topnav__brand" onClick={onHome} type="button" aria-label="Golem, home">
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
            className={`pill${n.key === 'cases' ? ' pill--active' : ''}${n.soon ? ' pill--soon' : ''}`}
            title={n.soon ? 'Coming soon' : undefined}
          >
            {n.label}
            {n.soon && <span className="pill__soon">soon</span>}
          </span>
        ))}
      </nav>

      <div className="topnav__right">
        <span className="topnav__avatar" title="You" aria-hidden>AD</span>
      </div>
    </header>
  )
}

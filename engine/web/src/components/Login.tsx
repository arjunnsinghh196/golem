import { useEffect, useState } from 'react'
import { getClaims, getHealth, ApiError } from '../api'
import { clearApiKey, setApiKey } from '../auth'

// The entry screen. It asks the backend whether auth is enforced:
//  - open dev mode (GOLEM_API_KEYS unset): no key needed, just open the workbench;
//  - enforced: collect an API key, verify it against the API, and keep it for the tab (auth.ts).
export default function Login({ onSignIn }: { onSignIn: () => void }) {
  const [mode, setMode] = useState<'loading' | 'open' | 'key' | 'unreachable'>('loading')
  const [key, setKey] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let live = true
    getHealth()
      .then((h) => { if (live) setMode(h.auth === 'enabled' ? 'key' : 'open') })
      .catch(() => { if (live) setMode('unreachable') })
    return () => { live = false }
  }, [])

  async function submitKey(e: React.FormEvent) {
    e.preventDefault()
    const trimmed = key.trim()
    if (!trimmed) { setError('Enter your API key.'); return }
    setBusy(true)
    setError(null)
    setApiKey(trimmed)
    try {
      await getClaims() // a request the backend only answers with a valid key
      onSignIn()
    } catch (err) {
      clearApiKey()
      setError(err instanceof ApiError && err.status === 401
        ? 'That key was not accepted. Check it and try again.'
        : `Could not sign in: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login">
      <aside className="login__brand">
        <span className="wmk wmk--lg" aria-label="Golem">
          g
          <svg className="odot" viewBox="0 0 30 30" aria-hidden="true"><circle cx="15" cy="15" r="12" /><rect x="18" y="8" width="2.6" height="14" rx="1.3" /></svg>
          lem
        </span>
        <p className="login__tag">A claims file, worked with the rulebook open.</p>
        <p className="login__sub">Review supported practice claims, inspect the policy citations and deadline calculations, then record an adjuster’s decision.</p>
        <ul className="login__proof">
          <li>Texas &amp; Florida deadline rules · IRDAI timelines for India</li>
          <li>Texas FAIR Plan and Bharat Griha Raksha coverage maps</li>
          <li>Human decision and audit trail</li>
        </ul>
      </aside>

      <main className="login__panel">
        <section className="login__card" aria-labelledby="welcome-title">
          {mode === 'loading' && (
            <>
              <span className="login__eyebrow">Connecting</span>
              <h1 id="welcome-title">Reaching the workbench…</h1>
              <p className="login__hint">Checking how this environment signs you in.</p>
            </>
          )}

          {mode === 'unreachable' && (
            <>
              <span className="login__eyebrow">Offline</span>
              <h1 id="welcome-title">Can’t reach the API</h1>
              <p className="login__hint">The workbench API didn’t answer. Make sure the backend is running, then try again.</p>
              <button type="button" className="btn btn--primary btn--block" onClick={() => setMode('loading')}>Retry</button>
            </>
          )}

          {mode === 'open' && (
            <>
              <span className="login__eyebrow">Local prototype · practice data</span>
              <h1 id="welcome-title">Enter the practice workspace</h1>
              <p className="login__hint">This environment runs in open mode — no API key is required.</p>
              <div className="login__notice"><strong>Use practice files only.</strong><span>Do not upload real policyholder information. Uploaded document text is sent to the selected model provider.</span></div>
              <button type="button" className="btn btn--primary btn--block" onClick={onSignIn}>Open claims workbench</button>
            </>
          )}

          {mode === 'key' && (
            <>
              <span className="login__eyebrow">Sign in · API key</span>
              <h1 id="welcome-title">Enter your workbench key</h1>
              <p className="login__hint">Your firm’s API key scopes you to your own claims. It’s kept for this tab only.</p>
              {error && <div className="banner banner--error" role="alert">{error}</div>}
              <form onSubmit={submitKey}>
                <div className="field">
                  <label className="field__label" htmlFor="apikey">API key</label>
                  <input id="apikey" type="password" autoComplete="current-password"
                         autoFocus value={key} onChange={(e) => setKey(e.target.value)}
                         placeholder="Paste your key" disabled={busy} />
                </div>
                <div className="login__notice"><strong>Use practice files only.</strong><span>Do not upload real policyholder information. Uploaded document text is sent to the selected model provider.</span></div>
                <button type="submit" className="btn btn--primary btn--block" disabled={busy}>
                  {busy ? 'Signing in…' : 'Sign in'}
                </button>
              </form>
            </>
          )}
        </section>
      </main>
    </div>
  )
}

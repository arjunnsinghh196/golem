import { useState } from 'react'

// A front-of-house sign-in gate for the workbench. There is no auth backend yet, so this is a
// brand-styled demo gate: any email + password proceeds. It carries the landing-page wordmark and
// the two-worlds warmth without the watercolor scenes. Practice environment — no real credentials.
export default function Login({ onSignIn }: { onSignIn: () => void }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  function submit(e: React.FormEvent) {
    e.preventDefault()
    onSignIn()
  }

  return (
    <div className="login">
      <aside className="login__brand" aria-hidden>
        <span className="wmk wmk--lg">
          g
          <svg className="odot" viewBox="0 0 30 30"><circle cx="15" cy="15" r="12" /><rect x="18" y="8" width="2.6" height="14" rx="1.3" /></svg>
          lem
        </span>
        <p className="login__tag">The claims workbench.</p>
        <p className="login__sub">
          Every file worked end to end — coverage walked on the policy form, deadlines on the
          state clock, payout to the cent — each answer citing the clause it came from.
        </p>
      </aside>

      <main className="login__panel">
        <form className="login__card" onSubmit={submit}>
          <h1>Sign in</h1>
          <p className="login__hint">Practice environment — use any details to continue.</p>

          <label className="field">
            <span className="field__label">Work email</span>
            <input type="email" autoComplete="username" placeholder="you@firm.com"
                   value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>

          <label className="field">
            <span className="field__label">Password</span>
            <input type="password" autoComplete="current-password" placeholder="••••••••"
                   value={password} onChange={(e) => setPassword(e.target.value)} required />
          </label>

          <div className="login__row">
            <label className="check-inline">
              <input type="checkbox" defaultChecked /> Keep me signed in
            </label>
            <a href="#" onClick={(e) => e.preventDefault()}>Forgot password?</a>
          </div>

          <button type="submit" className="btn btn--primary btn--block">Sign in</button>

          <p className="login__foot">
            New to Golem? <a href="#" onClick={(e) => e.preventDefault()}>Request access</a>
          </p>
        </form>
      </main>
    </div>
  )
}

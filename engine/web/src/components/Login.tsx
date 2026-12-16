// A prototype entry screen. This local demo has no account system, so it does not collect
// credentials that would not be used for authentication.
export default function Login({ onSignIn }: { onSignIn: () => void }) {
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
          <li>Texas & Florida deadline rules</li>
          <li>Texas FAIR Plan coverage map</li>
          <li>Human decision and audit trail</li>
        </ul>
      </aside>

      <main className="login__panel">
        <section className="login__card" aria-labelledby="welcome-title">
          <span className="login__eyebrow">Local prototype · practice data</span>
          <h1 id="welcome-title">Enter the practice workspace</h1>
          <p className="login__hint">There is no account system in this demo. No email or password is needed.</p>
          <div className="login__notice"><strong>Use practice files only.</strong><span>Do not upload real policyholder information. Uploaded document text is sent to the selected model provider.</span></div>
          <button type="button" className="btn btn--primary btn--block" onClick={onSignIn}>Open claims workbench</button>
        </section>
      </main>
    </div>
  )
}

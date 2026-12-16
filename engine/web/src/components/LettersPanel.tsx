import { useState } from 'react'
import { getLetters } from '../api'
import type { Letters } from '../types'

interface Props { claimId: string; asOf: string | null }

export default function LettersPanel({ claimId, asOf }: Props) {
  const [letters, setLetters] = useState<Letters | null>(null)
  const [kind, setKind] = useState<'missing_documents' | 'coverage'>('missing_documents')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)

  async function load() {
    if (letters) return
    setBusy(true)
    setError('')
    try { setLetters(await getLetters(claimId, asOf ?? undefined)) }
    catch (e) { setError(String((e as Error).message ?? e)) }
    finally { setBusy(false) }
  }

  async function copy() {
    if (!letters) return
    try {
      await navigator.clipboard.writeText(letters[kind])
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1800)
    } catch { setError('Clipboard access is unavailable in this browser.') }
  }

  return (
    <section className="section letters">
      <header className="section__head"><h3>Draft letters</h3><span className="section__subtitle">Review, complete, and sign before sending</span></header>
      {!letters ? <>
        <p className="muted">Prepare a missing-documents request and a coverage letter from this worksheet.</p>
        <button className="btn btn--ghost" type="button" onClick={load} disabled={busy}>{busy ? 'Preparing drafts…' : 'View draft letters'}</button>
      </> : <>
        <div className="letters__toolbar">
          <div className="letters__tabs" role="tablist" aria-label="Draft letter">
            <button role="tab" aria-selected={kind === 'missing_documents'} className={kind === 'missing_documents' ? 'tab tab--active' : 'tab'}
                    onClick={() => setKind('missing_documents')}>Missing documents</button>
            <button role="tab" aria-selected={kind === 'coverage'} className={kind === 'coverage' ? 'tab tab--active' : 'tab'}
                    onClick={() => setKind('coverage')}>Coverage</button>
          </div>
          <button className="btn btn--ghost" type="button" onClick={copy}>{copied ? 'Copied' : 'Copy draft'}</button>
        </div>
        <pre className="letter-draft">{letters[kind]}</pre>
      </>}
      {error && <p className="upload__error" role="alert">{error}</p>}
    </section>
  )
}

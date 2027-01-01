import { useRef, useState } from 'react'
import type { DragEvent } from 'react'
import { readDocuments } from '../api'
import type { WorkFile } from '../types'
import { IconUpload } from './icons'

interface Props {
  claimId: string
  asOf: string
  highlight: boolean           // verdict is need_facts — make the panel prominent
  onUpdate: (wf: WorkFile) => void
}

// Mirror the backend's limits (golem/web/app.py) so the reader learns before a round trip, not after.
const MAX_FILES = 8
const MAX_FILE_BYTES = 4 * 1024 * 1024
const MAX_TOTAL_BYTES = 16 * 1024 * 1024
// The engine reads a UTF-8 text file or a PDF with a text layer; anything else it refuses.
const accepted = (f: File) =>
  /\.(txt|pdf)$/i.test(f.name) || f.type === 'text/plain' || f.type === 'application/pdf'

export default function UploadPanel({ claimId, asOf, highlight, onUpdate }: Props) {
  const [open, setOpen] = useState(highlight)
  const [files, setFiles] = useState<File[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  // Accept what the engine can read, skip the rest, and say plainly what was skipped and why —
  // a dropped image or a 40 MB scan should never reach the model as an empty or truncated document.
  function add(list: FileList | null) {
    if (!list) return
    const names = new Set(files.map((f) => f.name))
    const rejected: string[] = []
    const tooBig: string[] = []
    const empty: string[] = []
    const fresh: File[] = []
    for (const f of Array.from(list)) {
      if (names.has(f.name)) continue
      if (!accepted(f)) { rejected.push(f.name); continue }
      if (f.size === 0) { empty.push(f.name); continue }
      if (f.size > MAX_FILE_BYTES) { tooBig.push(f.name); continue }
      names.add(f.name)
      fresh.push(f)
    }
    let merged = [...files, ...fresh]
    const msgs: string[] = []
    if (merged.length > MAX_FILES) {
      merged = merged.slice(0, MAX_FILES)
      msgs.push(`At most ${MAX_FILES} documents at once — kept the first ${MAX_FILES}.`)
    }
    if (rejected.length) msgs.push(`Skipped ${rejected.join(', ')} — Golem reads .txt and .pdf only.`)
    if (tooBig.length) msgs.push(`${tooBig.join(', ')}: over the 4 MB per-file limit.`)
    if (empty.length) msgs.push(`${empty.join(', ')}: the file is empty.`)
    if (merged.reduce((n, f) => n + f.size, 0) > MAX_TOTAL_BYTES) {
      msgs.push('These add up to more than 16 MB — remove one before reading.')
    }
    setFiles(merged)
    setError(msgs.length ? msgs.join(' ') : null)
  }

  function onDrop(e: DragEvent) {
    e.preventDefault()
    setDragging(false)
    add(e.dataTransfer.files)
  }

  async function read() {
    if (files.length === 0) return
    setBusy(true)
    setError(null)
    try {
      const wf = await readDocuments(claimId, files, asOf)
      onUpdate(wf)
      setFiles([])
      setOpen(false)
    } catch (e) {
      setError(String((e as Error).message ?? e))
    } finally {
      setBusy(false)
    }
  }

  if (!open) {
    return (
      <div className="section upload upload--collapsed">
        <span>Read more documents to refine the facts.</span>
        <button type="button" className="btn btn--ghost" onClick={() => setOpen(true)}>
          Read documents →
        </button>
      </div>
    )
  }

  return (
    <section className={`section upload${highlight ? ' upload--highlight' : ''}`}>
      <header className="section__head">
        <h3>Read the claim's documents</h3>
        <span className="section__subtitle">first notice of loss, inspection notes — .txt or .pdf</span>
      </header>

      {busy ? (
        <div className="upload__busy">
          <span className="spinner" aria-hidden />
          <p>Reading the documents, checking every quote…</p>
        </div>
      ) : (
        <>
          <div
            className={`dropzone${dragging ? ' dropzone--over' : ''}`}
            onClick={() => inputRef.current?.click()}
            onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => e.key === 'Enter' && inputRef.current?.click()}
          >
            <span className="dropzone__icon" aria-hidden><IconUpload width={28} height={28} /></span>
            <p className="dropzone__text">
              <strong>Drop documents here</strong> or click to choose
            </p>
            <input
              ref={inputRef}
              type="file"
              accept=".txt,.pdf,text/plain,application/pdf"
              multiple
              hidden
              onChange={(e) => add(e.target.files)}
            />
          </div>

          {files.length > 0 && (
            <ul className="upload__files">
              {files.map((f) => (
                <li key={f.name}>
                  <span className="upload__file-name">{f.name}</span>
                  <button type="button" className="upload__remove"
                          onClick={() => setFiles((p) => p.filter((x) => x.name !== f.name))}>
                    remove
                  </button>
                </li>
              ))}
            </ul>
          )}

          {error && <p className="upload__error">{error}</p>}

          <div className="upload__actions">
            <button type="button" className="btn btn--primary" disabled={files.length === 0} onClick={read}>
              Read {files.length > 0 ? `${files.length} document${files.length === 1 ? '' : 's'}` : 'documents'}
            </button>
            <button type="button" className="btn btn--ghost" onClick={() => { setOpen(false); setFiles([]); setError(null) }}>
              Cancel
            </button>
            <span className="upload__note">Practice text only. Files go to the selected model provider and are saved locally.</span>
          </div>
        </>
      )}
    </section>
  )
}

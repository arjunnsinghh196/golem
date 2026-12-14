import { useRef, useState } from 'react'
import type { DragEvent } from 'react'
import { readDocuments } from '../api'
import type { WorkFile } from '../types'

interface Props {
  claimId: string
  asOf: string
  highlight: boolean           // verdict is need_facts — make the panel prominent
  onUpdate: (wf: WorkFile) => void
}

export default function UploadPanel({ claimId, asOf, highlight, onUpdate }: Props) {
  const [open, setOpen] = useState(highlight)
  const [files, setFiles] = useState<File[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  function add(list: FileList | null) {
    if (!list) return
    const incoming = Array.from(list)
    setFiles((prev) => {
      const names = new Set(prev.map((f) => f.name))
      return [...prev, ...incoming.filter((f) => !names.has(f.name))]
    })
    setError(null)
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
        <span className="section__subtitle">first notice of loss, inspection notes — .txt for now</span>
      </header>

      {busy ? (
        <div className="upload__busy">
          <img className="upload__sketch" src="/sketches/sketch-loading.png" alt="" />
          <p><span className="sketch__pulse" aria-hidden /> Reading the documents, checking every quote…</p>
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
            <img className="dropzone__sketch" src="/sketches/sketch-empty-docs.png" alt="" />
            <p className="dropzone__text">
              <strong>Drop documents here</strong> or click to choose
            </p>
            <input
              ref={inputRef}
              type="file"
              accept=".txt,text/plain"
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
            <span className="upload__note">Documents go to the model provider. Practice claims only.</span>
          </div>
        </>
      )}
    </section>
  )
}

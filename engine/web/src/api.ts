import type { QueueResponse, WorkFile } from './types'

async function get<T>(url: string): Promise<T> {
  const r = await fetch(url)
  if (!r.ok) {
    let detail = `${r.status} ${r.statusText}`
    try {
      const body = await r.json()
      if (body?.detail) detail = String(body.detail)
    } catch {
      /* no JSON body */
    }
    throw new Error(detail)
  }
  return r.json() as Promise<T>
}

export function getQueue(asOf?: string): Promise<QueueResponse> {
  const qs = asOf ? `?as_of=${encodeURIComponent(asOf)}` : ''
  return get(`/api/queue${qs}`)
}

export function getClaim(id: string, asOf?: string): Promise<WorkFile> {
  const qs = asOf ? `?as_of=${encodeURIComponent(asOf)}` : ''
  return get(`/api/claim/${encodeURIComponent(id)}${qs}`)
}

export async function readDocuments(id: string, files: File[], asOf?: string): Promise<WorkFile> {
  const fd = new FormData()
  files.forEach((f) => fd.append('files', f))
  const qs = asOf ? `?as_of=${encodeURIComponent(asOf)}` : ''
  const r = await fetch(`/api/claim/${encodeURIComponent(id)}/read-documents${qs}`, {
    method: 'POST',
    body: fd,
  })
  if (!r.ok) {
    let detail = `${r.status} ${r.statusText}`
    try {
      const body = await r.json()
      if (body?.detail) detail = String(body.detail)
    } catch {
      /* no JSON body */
    }
    throw new Error(detail)
  }
  return r.json() as Promise<WorkFile>
}

import type {
  AuditLog, CasesResponse, ClaimSummary, DecisionInput, DecisionResult, Eligibility, Health, Letters,
  QueueResponse, WorkFile,
} from './types'
import { API_BASE } from './config'
import { getApiKey } from './auth'

// Carries the HTTP status so callers can tell an auth failure (401) from anything else.
export class ApiError extends Error {
  status: number
  constructor(status: number, detail: string) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
  }
}

// One place for every API call: prepend the configured base, attach the API key when there is one,
// and turn a non-2xx response into an ApiError carrying the backend's `detail` message.
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers)
  const key = getApiKey()
  if (key) headers.set('X-API-Key', key)

  const r = await fetch(`${API_BASE}${path}`, { ...init, headers })
  if (!r.ok) {
    let detail = `${r.status} ${r.statusText}`
    try {
      const body = await r.json()
      if (body?.detail) detail = String(body.detail)
    } catch {
      /* no JSON body */
    }
    throw new ApiError(r.status, detail)
  }
  return r.json() as Promise<T>
}

function jsonBody(body: unknown): RequestInit {
  return { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
}

// Public: no key required. Reports whether the backend enforces auth, so the sign-in screen knows
// whether to ask for a key.
export function getHealth(): Promise<Health> {
  return request('/api/health')
}

// Used to confirm a key is accepted (requires auth when the backend enforces it).
export function getClaims(): Promise<{ claims: ClaimSummary[] }> {
  return request('/api/claims')
}

export function getQueue(asOf?: string, ids?: string[] | null): Promise<QueueResponse> {
  const p = new URLSearchParams()
  if (asOf) p.set('as_of', asOf)
  if (ids) p.set('ids', ids.join(','))
  const qs = p.toString() ? `?${p}` : ''
  return request(`/api/queue${qs}`)
}

export function getClaim(id: string, asOf?: string): Promise<WorkFile> {
  const qs = asOf ? `?as_of=${encodeURIComponent(asOf)}` : ''
  return request(`/api/claim/${encodeURIComponent(id)}${qs}`)
}

export function getLetters(id: string, asOf?: string): Promise<Letters> {
  const qs = asOf ? `?as_of=${encodeURIComponent(asOf)}` : ''
  return request(`/api/claim/${encodeURIComponent(id)}/letters${qs}`)
}

export function getClaimAudit(id: string): Promise<AuditLog> {
  return request(`/api/claim/${encodeURIComponent(id)}/audit`)
}

export function recordDecision(id: string, body: DecisionInput): Promise<DecisionResult> {
  return request(`/api/claim/${encodeURIComponent(id)}/decision`, jsonBody(body))
}

// Immigration Desk — the N-400 eligibility cases.
export function getCases(): Promise<CasesResponse> {
  return request('/api/cases')
}

export function getCase(id: string): Promise<Eligibility> {
  return request(`/api/case/${encodeURIComponent(id)}`)
}

export function readDocuments(id: string, files: File[], asOf?: string): Promise<WorkFile> {
  const fd = new FormData()
  files.forEach((f) => fd.append('files', f))
  const qs = asOf ? `?as_of=${encodeURIComponent(asOf)}` : ''
  // No Content-Type header: the browser sets the multipart boundary itself.
  return request(`/api/claim/${encodeURIComponent(id)}/read-documents${qs}`, { method: 'POST', body: fd })
}

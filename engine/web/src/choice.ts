// The claims the adjuster chose to work this session, kept for the tab (like the API key in auth.ts).

const KEY = 'golem-chosen-claims'

export function savedChoice(): string[] | null {
  try {
    const raw = sessionStorage.getItem(KEY)
    return raw ? (JSON.parse(raw) as string[]) : null
  } catch {
    return null
  }
}

export function saveChoice(ids: string[] | null) {
  if (ids === null) sessionStorage.removeItem(KEY)
  else sessionStorage.setItem(KEY, JSON.stringify(ids))
}

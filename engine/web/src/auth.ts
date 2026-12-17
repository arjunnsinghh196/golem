// The adjuster's API key for this tab. Kept in sessionStorage, so it's gone when the tab closes
// and never written to disk; it's sent as the X-API-Key header on every API call (see api.ts).
// When the backend runs in open dev mode (GOLEM_API_KEYS unset) there is no key and none is needed.
const STORAGE_KEY = 'golem.apiKey'

export function getApiKey(): string | null {
  try {
    return sessionStorage.getItem(STORAGE_KEY)
  } catch {
    return null // storage can be blocked (private mode, embedded contexts)
  }
}

export function setApiKey(key: string): void {
  try {
    sessionStorage.setItem(STORAGE_KEY, key)
  } catch {
    /* storage unavailable: the key stays only in memory for this page load */
  }
}

export function clearApiKey(): void {
  try {
    sessionStorage.removeItem(STORAGE_KEY)
  } catch {
    /* nothing to clear */
  }
}

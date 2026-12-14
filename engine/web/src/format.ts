// Display helpers. The API sends money as exact-cent strings and dates as ISO strings.

export function money(s: string | null | undefined): string {
  if (s == null) return '—'
  const n = Number(s)
  if (Number.isNaN(n)) return s
  return n.toLocaleString('en-US', { style: 'currency', currency: 'USD' })
}

export function longDate(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso + 'T00:00:00')
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleDateString('en-US', {
    weekday: 'short', day: '2-digit', month: 'short', year: 'numeric',
  })
}

export function factValue(v: unknown): string {
  if (v === true) return 'yes'
  if (v === false) return 'no'
  if (Array.isArray(v)) return v.map((x) => String(x).replace(/_/g, ' ')).join(', ')
  return String(v).replace(/_/g, ' ')
}

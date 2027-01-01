// Display helpers. The API sends money as exact-cent strings and dates as ISO strings.

// The API's MoneyDisplay.currency says which currency the shown amounts are in (USD, or INR in
// native mode). Pass it so ₹ claims don't get a $ sign. Defaults to USD for US claims.
export function money(s: string | null | undefined, currency = 'USD'): string {
  if (s == null) return '—'
  const n = Number(s)
  if (Number.isNaN(n)) return s
  const locale = currency === 'INR' ? 'en-IN' : 'en-US'
  return n.toLocaleString(locale, { style: 'currency', currency })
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

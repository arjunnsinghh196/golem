// A clause address and, when we have it, the form's own words. Used across the worksheet so every
// step the engine took is traceable to the policy text it rests on.
interface Props {
  clause?: string
  quote?: string
}

export default function Citation({ clause, quote }: Props) {
  if (!clause && !quote) return null
  return (
    <div className="citation">
      {clause && <code className="clause">{clause}</code>}
      {quote && <blockquote className="quote">{quote}</blockquote>}
    </div>
  )
}

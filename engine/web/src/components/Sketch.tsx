// Brand-world moment for loading and empty states: a watercolor golem sketch at half opacity,
// on the cream page, with a calm line of copy. Images live in public/sketches/.

interface Props {
  image: string        // file under /sketches/, e.g. "sketch-loading.png"
  title: string
  note?: string
  working?: boolean
}

export default function Sketch({ image, title, note, working }: Props) {
  return (
    <div className="sketch">
      <img className="sketch__img" src={`/sketches/${image}`} alt="" />
      <h2 className="sketch__title">
        {working && <span className="sketch__pulse" aria-hidden />}
        {title}
      </h2>
      {note && <p className="sketch__note">{note}</p>}
    </div>
  )
}

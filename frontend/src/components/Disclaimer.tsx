interface Props {
  text?: string | null
}

export default function Disclaimer({ text }: Props) {
  if (!text) return null
  return (
    <p className="mt-2 rounded bg-amber-50 px-3 py-2 text-xs text-amber-900">
      {text}
    </p>
  )
}

import type { Source } from '../types'

interface Props {
  source: Source
}

/** Kartu evidence tunggal (dipakai untuk rincian sumber). */
export default function EvidenceCard({ source }: Props) {
  return (
    <article className="rounded-lg border border-slate-200 bg-white p-3 text-sm">
      <header className="flex flex-wrap items-center gap-2">
        {source.evidence_id && (
          <span className="rounded bg-slate-700 px-1.5 py-0.5 font-mono text-xs text-white">
            {source.evidence_id}
          </span>
        )}
        <h5 className="font-medium">{source.title || source.chunk_id}</h5>
      </header>
      <p className="mt-2 whitespace-pre-wrap text-slate-700">
        {source.excerpt}
      </p>
      {source.url && (
        <a
          href={source.url}
          target="_blank"
          rel="noreferrer noopener"
          className="mt-2 inline-block text-xs text-blue-700 underline"
        >
          Buka sumber asli
        </a>
      )}
    </article>
  )
}

import type { Source } from '../types'

interface Props {
  sources: Source[]
}

const ORIGIN_LABEL: Record<string, string> = {
  graph: 'graph',
  vector: 'vektor',
  both: 'graph+vektor',
}

/** Daftar sumber — hanya evidence yang benar-benar dipakai backend. */
export default function SourceList({ sources }: Props) {
  if (sources.length === 0) return null
  return (
    <div className="mt-3">
      <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
        Sumber ({sources.length})
      </h4>
      <ul className="mt-1 space-y-1">
        {sources.map((s, i) => (
          <li
            key={`${s.chunk_id}-${i}`}
            className="rounded border border-slate-200 bg-slate-50 p-2 text-xs"
          >
            <div className="flex flex-wrap items-center gap-2">
              {s.evidence_id && (
                <span className="rounded bg-slate-700 px-1.5 py-0.5 font-mono text-white">
                  {s.evidence_id}
                </span>
              )}
              <span className="font-medium text-slate-800">
                {s.title || s.chunk_id}
              </span>
              {s.origin && (
                <span className="rounded bg-sky-100 px-1.5 py-0.5 text-sky-800">
                  {ORIGIN_LABEL[s.origin] ?? s.origin}
                </span>
              )}
              {typeof s.score === 'number' && (
                <span className="text-slate-500">
                  skor {s.score.toFixed(3)}
                </span>
              )}
            </div>
            {s.url && (
              <a
                href={s.url}
                target="_blank"
                rel="noreferrer noopener"
                className="mt-1 break-all text-blue-700 underline"
              >
                {s.url}
              </a>
            )}
            <p className="mt-1 line-clamp-3 text-slate-600">{s.excerpt}</p>
          </li>
        ))}
      </ul>
    </div>
  )
}

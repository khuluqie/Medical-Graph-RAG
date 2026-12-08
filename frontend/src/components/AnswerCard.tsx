import type { ChatResponse } from '../types'
import SourceList from './SourceList'
import Disclaimer from './Disclaimer'

interface Props {
  response: ChatResponse
}

const STATUS_LABEL: Record<string, string> = {
  hybrid: 'Hybrid (graph + vektor)',
  graph_only: 'Hanya graph',
  vector_only: 'Hanya vektor',
  no_evidence: 'Tidak ada evidence',
}

/** Kartu jawaban: teks + status retrieval + sumber + disclaimer. */
export default function AnswerCard({ response }: Props) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-3 text-sm">
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <span
          className={`rounded px-2 py-0.5 font-medium ${
            response.retrieval_status === 'no_evidence'
              ? 'bg-slate-200 text-slate-700'
              : 'bg-emerald-100 text-emerald-800'
          }`}
        >
          {STATUS_LABEL[response.retrieval_status] ?? response.retrieval_status}
        </span>
        {response.insufficient_evidence && (
          <span className="rounded bg-amber-100 px-2 py-0.5 text-amber-900">
            Evidence terbatas
          </span>
        )}
        <span className="text-slate-500">
          {response.timings.total_ms} ms · request {response.request_id.slice(0, 8)}
        </span>
      </div>

      <p className="mt-2 whitespace-pre-wrap leading-relaxed text-slate-900">
        {response.answer}
      </p>

      {response.warnings.length > 0 && (
        <ul className="mt-2 space-y-1">
          {response.warnings.map((w, i) => (
            <li key={i} className="rounded bg-orange-50 px-2 py-1 text-xs text-orange-900">
              {w}
            </li>
          ))}
        </ul>
      )}

      <SourceList sources={response.sources} />
      <Disclaimer text={response.disclaimer} />
    </div>
  )
}

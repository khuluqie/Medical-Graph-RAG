import type { HealthResponse } from '../types'

interface Props {
  health: HealthResponse | null
  error: string | null
}

const LABELS: Record<string, string> = {
  neo4j: 'Neo4j',
  ollama: 'Ollama',
  llm: 'LLM',
}

function statusBadge(status: string | undefined) {
  const good = ['connected', 'available', 'configured', 'ok']
  const bad = ['error', 'unavailable']
  const cls = good.includes(status ?? '')
    ? 'bg-emerald-100 text-emerald-800'
    : bad.includes(status ?? '')
      ? 'bg-red-100 text-red-800'
      : 'bg-slate-200 text-slate-600'
  return (
    <span className={`rounded px-2 py-0.5 text-xs font-medium ${cls}`}>
      {status ?? 'memeriksa…'}
    </span>
  )
}

export default function Header({ health, error }: Props) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-4 py-3">
      <div>
        <h1 className="text-lg font-semibold text-slate-900">
          Medical GraphRAG
        </h1>
        <p className="text-xs text-slate-500">
          Asisten informasi medis berbasis knowledge graph — edukatif, bukan
          pengganti konsultasi tenaga medis.
        </p>
      </div>
      <div
        className="flex items-center gap-2 text-xs"
        aria-label="Status layanan"
      >
        {error ? (
          <span className="rounded bg-red-100 px-2 py-0.5 text-red-800">
            status: {error}
          </span>
        ) : (
          Object.entries(LABELS).map(([key, label]) => (
            <span key={key} className="flex items-center gap-1">
              <span className="text-slate-500">{label}</span>
              {statusBadge(health?.services?.[key])}
            </span>
          ))
        )}
      </div>
    </header>
  )
}

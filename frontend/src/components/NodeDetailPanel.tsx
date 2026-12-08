import { useEffect, useState } from 'react'
import { fetchNodeDetail, ApiError } from '../api/client'
import type { NodeDetail, RelationDetail } from '../types'
import RelationshipDetail from './RelationshipDetail'
import ErrorState from './ErrorState'
import LoadingIndicator from './LoadingIndicator'

interface Props {
  nodeId: string
  onClose: () => void
}

/** Panel detail node (klik node) — memuat data nyata dari backend. */
export default function NodeDetailPanel({ nodeId, onClose }: Props) {
  const [detail, setDetail] = useState<NodeDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [selectedRel, setSelectedRel] = useState<RelationDetail | null>(null)

  useEffect(() => {
    const ac = new AbortController()
    setLoading(true)
    setError(null)
    setSelectedRel(null)
    fetchNodeDetail(nodeId, ac.signal)
      .then((d) => setDetail(d))
      .catch((e: unknown) => {
        if (e instanceof DOMException && e.name === 'AbortError') return
        setError(e instanceof ApiError ? e.message : 'Gagal memuat detail node')
      })
      .finally(() => setLoading(false))
    return () => ac.abort()
  }, [nodeId])

  return (
    <aside
      className="flex h-full flex-col overflow-y-auto rounded-lg border border-slate-200 bg-white p-3 text-sm"
      aria-label="Detail node"
    >
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-slate-900">Detail Node</h3>
        <button
          type="button"
          onClick={onClose}
          className="rounded px-2 py-1 text-xs text-slate-600 hover:bg-slate-100"
          aria-label="Tutup detail"
        >
          ✕
        </button>
      </div>

      {loading && <div className="mt-3"><LoadingIndicator label="Memuat detail" /></div>}
      {error && <div className="mt-3"><ErrorState message={error} /></div>}

      {detail && (
        <div className="mt-2 space-y-3">
          <div>
            <p className="font-mono text-xs text-slate-500">{detail.id}</p>
            <div className="mt-1 flex flex-wrap gap-1">
              {detail.labels.map((l) => (
                <span key={l} className="rounded bg-slate-800 px-1.5 py-0.5 text-xs text-white">
                  {l}
                </span>
              ))}
            </div>
          </div>

          {Object.keys(detail.properties).length > 0 && (
            <dl className="space-y-1">
              {Object.entries(detail.properties).map(([k, v]) => (
                <div key={k} className="flex gap-2">
                  <dt className="w-28 shrink-0 text-xs font-medium text-slate-500">{k}</dt>
                  <dd className="break-words text-xs text-slate-800">
                    {typeof v === 'string' ? v : JSON.stringify(v)}
                  </dd>
                </div>
              ))}
            </dl>
          )}

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Relasi ({detail.relations.length}
              {detail.truncated ? '+' : ''})
            </h4>
            <ul className="mt-1 space-y-1">
              {detail.relations.map((r, i) => (
                <li key={`${r.id ?? i}-${i}`}>
                  <button
                    type="button"
                    onClick={() => setSelectedRel(r)}
                    className="w-full rounded border border-slate-200 px-2 py-1 text-left text-xs hover:bg-slate-50"
                  >
                    <span className="font-mono text-slate-700">{r.type}</span>
                    <span className="text-slate-500"> → {r.other.name || r.other.id}</span>
                  </button>
                </li>
              ))}
            </ul>
            {detail.truncated && (
              <p className="mt-1 text-xs text-amber-700">
                Menampilkan relasi terbatas (batas backend).
              </p>
            )}
          </div>

          {selectedRel && <RelationshipDetail relation={selectedRel} />}
        </div>
      )}
    </aside>
  )
}

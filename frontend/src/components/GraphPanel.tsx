import { useState } from 'react'
import type { GraphEdge, GraphNode, GraphPayload } from '../types'
import KnowledgeGraph, { LABEL_COLORS } from './KnowledgeGraph'
import NodeDetailPanel from './NodeDetailPanel'
import EmptyState from './EmptyState'

interface Props {
  graph: GraphPayload | null
  loading: boolean
}

/**
 * Panel graph kiri: visualisasi + fallback daftar (aksesibilitas/debugging).
 * Data hanya dari respons backend.
 */
export default function GraphPanel({ graph, loading }: Props) {
  const [selectedNode, setSelectedNode] = useState<string | null>(null)
  const [selectedEdge, setSelectedEdge] = useState<GraphEdge | null>(null)

  const nodes: GraphNode[] = graph?.nodes ?? []
  const edges: GraphEdge[] = graph?.edges ?? []
  const hasGraph = nodes.length > 0

  return (
    <section
      className="flex h-full min-h-0 flex-col"
      aria-label="Panel knowledge graph"
    >
      <div className="flex items-center justify-between px-1 pb-2">
        <h2 className="text-sm font-semibold text-slate-700">
          Knowledge Graph
          {hasGraph && (
            <span className="ml-2 font-normal text-slate-500">
              {nodes.length} node · {edges.length} edge
            </span>
          )}
        </h2>
      </div>

      <div className="grid min-h-0 flex-1 grid-cols-1 gap-3 lg:grid-cols-[1fr_260px]">
        <div className="min-h-[320px] lg:min-h-0">
          {loading ? (
            <div className="flex h-full items-center justify-center rounded-lg border border-slate-200 bg-white text-sm text-slate-600">
              Memuat graph…
            </div>
          ) : !hasGraph ? (
            <EmptyState
              title="Tidak ada graph"
              description="Pertanyaan ini tidak menghasilkan bukti graph dari database."
            />
          ) : (
            <KnowledgeGraph
              nodes={nodes}
              edges={edges}
              truncated={nodes.length >= 50}
              onSelectNode={(id) => {
                setSelectedNode(id)
                setSelectedEdge(null)
              }}
              onSelectEdge={(e) => {
                setSelectedEdge(e)
                setSelectedNode(null)
              }}
            />
          )}
        </div>

        <div className="min-h-0 overflow-y-auto">
          {selectedNode ? (
            <NodeDetailPanel
              nodeId={selectedNode}
              onClose={() => setSelectedNode(null)}
            />
          ) : selectedEdge ? (
            <div className="rounded-lg border border-slate-200 bg-white p-3 text-sm">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Relasi terpilih
              </h3>
              <p className="mt-1 font-mono">{selectedEdge.type}</p>
              <p className="mt-1 break-all text-xs text-slate-600">
                {selectedEdge.source} → {selectedEdge.target}
              </p>
              <p className="mt-1 text-xs text-slate-500">id: {selectedEdge.id}</p>
              <button
                type="button"
                className="mt-2 rounded border border-slate-300 px-2 py-1 text-xs"
                onClick={() => setSelectedEdge(null)}
              >
                Tutup
              </button>
            </div>
          ) : (
            <>
              <div className="rounded-lg border border-slate-200 bg-white p-3">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Legenda label
                </h3>
                <ul className="mt-2 space-y-1">
                  {usedLabels(nodes).map((label) => (
                    <li key={label} className="flex items-center gap-2 text-xs">
                      <span
                        className="inline-block h-3 w-3 rounded-full"
                        style={{
                          backgroundColor:
                            LABEL_COLORS[label] ?? '#334155',
                        }}
                        aria-hidden="true"
                      />
                      {label}
                    </li>
                  ))}
                </ul>
              </div>

              {/* Fallback daftar: selalu tampil (aksesibilitas + debugging). */}
              <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Daftar node (fallback)
                </h3>
                <ul className="mt-2 space-y-1">
                  {nodes.slice(0, 60).map((n) => (
                    <li key={n.id}>
                      <button
                        type="button"
                        onClick={() => setSelectedNode(n.id)}
                        className="w-full rounded px-1 py-0.5 text-left text-xs hover:bg-slate-50"
                      >
                        <span
                          className="mr-1 inline-block h-2 w-2 rounded-full"
                          style={{
                            backgroundColor:
                              LABEL_COLORS[n.label] ?? '#334155',
                          }}
                          aria-hidden="true"
                        />
                        <span className="font-medium">{n.name || n.id}</span>
                        <span className="text-slate-500"> · {n.label}</span>
                      </button>
                    </li>
                  ))}
                </ul>
                <h3 className="mt-3 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Daftar relasi
                </h3>
                <ul className="mt-1 space-y-0.5">
                  {edges.slice(0, 60).map((e) => (
                    <li key={e.id} className="break-all font-mono text-[11px] text-slate-600">
                      {e.type}
                    </li>
                  ))}
                </ul>
              </div>
            </>
          )}
        </div>
      </div>
    </section>
  )
}

function usedLabels(nodes: GraphNode[]): string[] {
  return [...new Set(nodes.map((n) => n.label).filter(Boolean))]
}

import { useEffect, useRef, useState } from 'react'
import type { GraphEdge, GraphNode } from '../types'

interface Props {
  nodes: GraphNode[]
  edges: GraphEdge[]
  onSelectNode?: (id: string) => void
  onSelectEdge?: (edge: GraphEdge) => void
  truncated?: boolean
}

/** Warna konsisten per label (PRD 12.2). */
export const LABEL_COLORS: Record<string, string> = {
  Penyakit: '#dc2626',
  Gejala: '#f59e0b',
  Obat: '#2563eb',
  TindakanMedis: '#7c3aed',
  PemeriksaanMedis: '#0891b2',
  Organ: '#16a34a',
  Mikroorganisme: '#9333ea',
  KondisiMedis: '#0f766e',
  FaktorRisiko: '#b91c1c',
  Nutrisi: '#ca8a04',
  Prosedur: '#4f46e5',
  DokumenMedis: '#475569',
  PotonganDokumen: '#64748b',
  Pertanyaan: '#0369a1',
  GejalaUmum: '#f59e0b',
  MetodePengobatan: '#db2777',
  Komplikasi: '#c2410c',
}

const FALLBACK_COLOR = '#334155'

/**
 * Subgraph hasil retrieval (bukan seluruh database).
 * Data SELALU berasal dari respons backend — komponen ini tidak pernah
 * membuat node/edge sendiri.
 */
export default function KnowledgeGraph({
  nodes,
  edges,
  onSelectNode,
  onSelectEdge,
  truncated,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const cyRef = useRef<import('cytoscape').Core | null>(null)
  const [cyError, setCytoscapeError] = useState<string | null>(null)
  const [selected, setSelected] = useState<string | null>(null)

  useEffect(() => {
    const el = containerRef.current
    if (!el) return
    // jsdom/konteks canvas tidak tersedia — lewati render (fallback list tetap tampil).
    if (typeof document !== 'undefined' && !document.createElement('canvas').getContext('2d'))
      return

    let cy: import('cytoscape').Core | null = null
    let cancelled = false

    ;(async () => {
      const cytoscape = (await import('cytoscape')).default
      if (cancelled || !containerRef.current) return
      try {
        cy = cytoscape({
          container: containerRef.current,
          elements: [
            ...nodes.map((n) => ({
              data: {
                id: n.id,
                label: n.label,
                name: n.name || n.id,
                color: LABEL_COLORS[n.label] ?? FALLBACK_COLOR,
              },
            })),
            ...edges.map((e) => ({
              data: {
                id: e.id,
                source: e.source,
                target: e.target,
                type: e.type,
              },
            })),
          ],
          style: [
            {
              selector: 'node',
              style: {
                label: 'data(name)',
                'font-size': '10px',
                'text-wrap': 'ellipsis',
                'text-max-width': '90px',
                'text-valign': 'bottom',
                'text-margin-y': 4,
                color: '#0f172a',
                'background-color': 'data(color)',
                width: 26,
                height: 26,
                shape: 'ellipse',
                'border-width': 1,
                'border-color': '#0f172a33',
              },
            },
            {
              selector: 'node:selected',
              style: {
                'border-width': 3,
                'border-color': '#0f172a',
              },
            },
            {
              selector: 'edge',
              style: {
                label: 'data(type)',
                'font-size': 8,
                color: '#475569',
                'curve-style': 'bezier',
                'target-arrow-shape': 'triangle',
                'target-arrow-color': '#94a3b8',
                'line-color': '#94a3b8',
                width: 1.5,
                'text-rotation': 'autorotate',
              },
            },
          ],
          layout: { name: 'cose', animate: false, padding: 24 },
          wheelSensitivity: 0.2,
        })

        cy.on('tap', 'node', (evt) => {
          const id = String(evt.target.id())
          setSelected(id)
          onSelectNode?.(id)
        })
        cy.on('tap', 'edge', (evt) => {
          const d = evt.target.data() as { id: string; source: string; target: string; type: string }
          onSelectEdge?.({ id: d.id, source: d.source, target: d.target, type: d.type })
        })
        cy.on('cxttap', () => {
          cy?.fit()
          setSelected(null)
        })
        cyRef.current = cy
        // Hook uji browser (hanya dev; hilang di build produksi): memungkinkan
        // skrip CDP mengklik node/edge sungguhan pada koordinat render.
        if (import.meta.env.DEV) {
          ;(window as unknown as { __cy?: unknown }).__cy = cy
        }
      } catch (err) {
        setCytoscapeError(err instanceof Error ? err.message : 'Gagal memuat graph')
      }
    })()

    return () => {
      cancelled = true
      cyRef.current = null
      if (import.meta.env.DEV) {
        delete (window as unknown as { __cy?: unknown }).__cy
      }
      cy?.destroy()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nodes, edges])

  if (nodes.length === 0) return null

  return (
    <div className="relative h-full w-full">
      <div
        ref={containerRef}
        className="h-full w-full rounded-lg border border-slate-200 bg-white"
        data-testid="cytoscape-container"
        aria-label="Visualisasi subgraph"
      />
      {truncated && (
        <p className="absolute left-2 top-2 rounded bg-amber-100 px-2 py-1 text-xs text-amber-900">
          Menampilkan bagian paling relevan (batas backend), bukan seluruh graph.
        </p>
      )}
      <div className="absolute bottom-2 right-2 flex gap-1">
        <button
          type="button"
          className="rounded border border-slate-300 bg-white px-2 py-1 text-xs hover:bg-slate-50"
          onClick={() => cyRef.current?.fit()}
          title="Fit to screen"
        >
          Fit
        </button>
      </div>
      {cyError && (
        <p className="absolute inset-x-2 bottom-2 rounded bg-red-50 px-2 py-1 text-xs text-red-800">
          Render graph gagal — gunakan daftar di bawah. ({cyError})
        </p>
      )}
      {selected && (
        <p className="absolute left-2 top-11 rounded bg-slate-800 px-2 py-1 text-xs text-white">
          Node dipilih: {selected}
        </p>
      )}
    </div>
  )
}

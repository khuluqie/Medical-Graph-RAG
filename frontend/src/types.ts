// Tipe yang mengikuti kontrak API backend (PRD bagian 14).
// Semua field adalah representasi data NYATA dari backend — frontend tidak
// pernah membuat node/edge/sumber sendiri.

export interface Source {
  chunk_id: string
  document_id?: string | null
  title?: string | null
  url?: string | null
  excerpt: string
  score?: number | null
  origin?: string | null // graph | vector | both
  evidence_id?: string | null
}

export interface GraphNode {
  id: string
  label: string
  name?: string | null
  properties: Record<string, unknown>
}

export interface GraphEdge {
  id: string
  source: string
  target: string
  type: string
}

export interface GraphPayload {
  nodes: GraphNode[]
  edges: GraphEdge[]
}

export interface Timings {
  query_understanding_ms: number
  graph_retrieval_ms: number
  vector_retrieval_ms: number
  generation_ms: number
  total_ms: number
}

export type RetrievalStatus = 'hybrid' | 'graph_only' | 'vector_only' | 'no_evidence'

export interface ChatResponse {
  request_id: string
  conversation_id: string
  answer: string
  retrieval_status: RetrievalStatus
  insufficient_evidence: boolean
  disclaimer?: string | null
  sources: Source[]
  graph: GraphPayload
  timings: Timings
  warnings: string[]
}

export interface ChatRequest {
  message: string
  conversation_id?: string | null
  options?: { graph_enabled: boolean; vector_enabled: boolean }
}

export interface HealthResponse {
  status: string
  services: Record<string, string>
}

export interface RelationDetail {
  id: string | null
  type: string
  source: string
  target: string
  other: { id: string; label: string; name?: string | null }
}

export interface NodeDetail {
  id: string
  labels: string[]
  properties: Record<string, unknown>
  relations: RelationDetail[]
  truncated: boolean
}

export interface ApiErrorBody {
  error: { code: string; message: string; request_id: string }
}

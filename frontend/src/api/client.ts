// Klien API — semua request lewat sini (tanpa secret di frontend).
import type { ApiErrorBody, ChatRequest, ChatResponse, HealthResponse, NodeDetail } from '../types'

const BASE: string =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') ||
  '/api/v1'

export class ApiError extends Error {
  code: string
  requestId: string
  status: number

  constructor(status: number, code: string, message: string, requestId: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.requestId = requestId
  }
}

async function parseError(res: Response): Promise<ApiError> {
  let code = 'UNKNOWN'
  let message = 'Terjadi kesalahan.'
  let requestId = ''
  try {
    const body = (await res.json()) as ApiErrorBody & { detail?: unknown }
    if (body.error) {
      code = body.error.code
      message = body.error.message
      requestId = body.error.request_id
    } else if (typeof body.detail === 'string') {
      message = body.detail
    } else if (Array.isArray(body.detail)) {
      message = 'Input tidak valid.'
      code = 'VALIDATION_ERROR'
    }
  } catch {
    /* body bukan JSON — pakai default */
  }
  return new ApiError(res.status, code, message, requestId)
}

export async function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const res = await fetch(`${BASE}/health`, { signal })
  if (!res.ok) throw await parseError(res)
  return (await res.json()) as HealthResponse
}

export async function sendChat(req: ChatRequest, signal?: AbortSignal): Promise<ChatResponse> {
  const res = await fetch(`${BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
    signal,
  })
  if (!res.ok) throw await parseError(res)
  return (await res.json()) as ChatResponse
}

export async function fetchNodeDetail(nodeId: string, signal?: AbortSignal): Promise<NodeDetail> {
  const res = await fetch(`${BASE}/graph/node/${encodeURIComponent(nodeId)}`, { signal })
  if (!res.ok) throw await parseError(res)
  return (await res.json()) as NodeDetail
}

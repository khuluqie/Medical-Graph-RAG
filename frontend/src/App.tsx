import { useCallback, useEffect, useRef, useState } from 'react'
import AppShell from './components/AppShell'
import Header from './components/Header'
import ChatPanel from './components/ChatPanel'
import GraphPanel from './components/GraphPanel'
import type { UiMessage } from './components/MessageBubble'
import { ApiError, fetchHealth, sendChat } from './api/client'
import type { GraphPayload, HealthResponse } from './types'

let seq = 0
const nextId = () => `m${++seq}`

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [healthError, setHealthError] = useState<string | null>(null)

  const [messages, setMessages] = useState<UiMessage[]>([])
  const [sending, setSending] = useState(false)
  const [graph, setGraph] = useState<GraphPayload | null>(null)
  const [graphLoading, setGraphLoading] = useState(false)

  // Tab untuk layar sempit (PRD 13.1: jangan paksa dua panel sempit).
  const [tab, setTab] = useState<'chat' | 'graph'>('chat')
  const [isNarrow, setIsNarrow] = useState(
    typeof window !== 'undefined' ? window.innerWidth < 1024 : false,
  )
  const lastRetryRef = useRef<string | null>(null)

  useEffect(() => {
    const ac = new AbortController()
    fetchHealth(ac.signal)
      .then((h) => {
        setHealth(h)
        setHealthError(null) // reset bila sebelumnya pernah gagal
      })
      .catch((e: unknown) => {
        // Abort (mis. StrictMode dev double-mount) bukan kegagalan nyata.
        if (e instanceof DOMException && e.name === 'AbortError') return
        setHealthError(e instanceof ApiError ? e.message : 'tidak terjangkau')
      })
    return () => ac.abort()
  }, [])

  useEffect(() => {
    const onResize = () => setIsNarrow(window.innerWidth < 1024)
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])

  const ask = useCallback(async (message: string, retryId?: string) => {
    const userMsgId = retryId ?? nextId()
    lastRetryRef.current = userMsgId

    if (!retryId) {
      setMessages((prev) => [
        ...prev,
        { id: userMsgId, role: 'user', text: message },
        { id: `${userMsgId}-a`, role: 'assistant', text: '', loading: true },
      ])
    } else {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === `${userMsgId}-a`
            ? { ...m, loading: true, error: undefined }
            : m,
        ),
      )
    }

    setSending(true)
    setGraphLoading(true)
    if (isNarrow) setTab('chat')

    try {
      const res = await sendChat({
        message,
        conversation_id: null,
        options: { graph_enabled: true, vector_enabled: true },
      })
      setMessages((prev) =>
        prev.map((m) =>
          m.id === `${userMsgId}-a`
            ? { ...m, loading: false, response: res, text: res.answer }
            : m,
        ),
      )
      setGraph(res.graph)
      setHealth((h) => h) // tidak mengubah status layanan
    } catch (e: unknown) {
      const msg =
        e instanceof ApiError
          ? `${e.message}${e.requestId ? ` (req ${e.requestId.slice(0, 8)})` : ''}`
          : 'Gagal menghubungi server. Periksa backend lalu coba lagi.'
      setMessages((prev) =>
        prev.map((m) =>
          m.id === `${userMsgId}-a`
            ? { ...m, loading: false, error: msg }
            : m,
        ),
      )
    } finally {
      setSending(false)
      setGraphLoading(false)
    }
  }, [isNarrow])

  const handleSend = useCallback(
    (message: string) => {
      void ask(message)
    },
    [ask],
  )

  const handleRetry = useCallback(
    (assistantId: string) => {
      const userId = assistantId.replace(/-a$/, '')
      setMessages((prev) => {
        const userMsg = prev.find((m) => m.id === userId)
        if (userMsg) void ask(userMsg.text, userId)
        return prev
      })
    },
    [ask],
  )

  const showChat = !isNarrow || tab === 'chat'
  const showGraph = !isNarrow || tab === 'graph'

  return (
    <AppShell>
      <Header health={health} error={healthError} />

      {isNarrow && (
        <div className="flex gap-2 px-4 pt-3" role="tablist" aria-label="Panel">
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'chat'}
            onClick={() => setTab('chat')}
            className={`rounded-t px-4 py-2 text-sm font-medium ${
              tab === 'chat'
                ? 'bg-white text-blue-700 shadow'
                : 'bg-slate-200 text-slate-600'
            }`}
          >
            Chat
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'graph'}
            onClick={() => setTab('graph')}
            className={`rounded-t px-4 py-2 text-sm font-medium ${
              tab === 'graph'
                ? 'bg-white text-blue-700 shadow'
                : 'bg-slate-200 text-slate-600'
            }`}
          >
            Graph
          </button>
        </div>
      )}

      <main
        className={`grid min-h-0 flex-1 gap-4 p-4 ${
          isNarrow ? 'grid-cols-1' : 'grid-cols-1 lg:grid-cols-[1.1fr_1fr]'
        }`}
      >
        {showGraph && (
          <div className={isNarrow ? 'h-[60vh]' : 'min-h-0'}>
            <GraphPanel graph={graph} loading={graphLoading} />
          </div>
        )}
        {showChat && (
          <div className="min-h-0">
            <ChatPanel
              messages={messages}
              onSend={handleSend}
              onRetry={handleRetry}
              sending={sending}
            />
          </div>
        )}
      </main>
    </AppShell>
  )
}

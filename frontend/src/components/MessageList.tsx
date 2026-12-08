import { useEffect, useRef } from 'react'
import MessageBubble, { type UiMessage } from './MessageBubble'
import EmptyState from './EmptyState'

interface Props {
  messages: UiMessage[]
  onRetry?: (id: string) => void
}

export default function MessageList({ messages, onRetry }: Props) {
  const endRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ behavior: 'smooth' })
  }, [messages])

  if (messages.length === 0) {
    return (
      <div className="flex-1 overflow-y-auto p-3">
        <EmptyState
          title="Belum ada percakapan"
          description="Contoh: “Apa gejala demam berdarah?” atau “Obat apa untuk hipertensi?”"
        />
      </div>
    )
  }

  return (
    <div className="flex-1 space-y-4 overflow-y-auto p-3" role="log" aria-live="polite">
      {messages.map((m) => (
        <MessageBubble
          key={m.id}
          message={m}
          onRetry={m.error && onRetry ? () => onRetry(m.id) : undefined}
        />
      ))}
      <div ref={endRef} />
    </div>
  )
}

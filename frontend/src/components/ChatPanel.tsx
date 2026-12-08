import MessageList from './MessageList'
import type { UiMessage } from './MessageBubble'
import ChatInput from './ChatInput'

interface Props {
  messages: UiMessage[]
  onSend: (message: string) => void
  onRetry: (id: string) => void
  sending: boolean
}

export default function ChatPanel({ messages, onSend, onRetry, sending }: Props) {
  return (
    <section className="flex h-full min-h-0 flex-col" aria-label="Panel chatbot">
      <div className="px-1 pb-2">
        <h2 className="text-sm font-semibold text-slate-700">Percakapan</h2>
      </div>
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-lg border border-slate-200 bg-slate-50">
        <MessageList messages={messages} onRetry={onRetry} />
        <ChatInput onSend={onSend} disabled={sending} />
      </div>
    </section>
  )
}

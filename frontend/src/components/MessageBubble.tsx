import type { ChatResponse } from '../types'
import AnswerCard from './AnswerCard'
import ErrorState from './ErrorState'
import LoadingIndicator from './LoadingIndicator'

export interface UiMessage {
  id: string
  role: 'user' | 'assistant'
  text: string
  response?: ChatResponse
  error?: string
  loading?: boolean
}

interface Props {
  message: UiMessage
  onRetry?: () => void
}

export default function MessageBubble({ message, onRetry }: Props) {
  const isUser = message.role === 'user'
  return (
    <div
      className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}
      data-testid={`message-${message.id}`}
    >
      <div className={`max-w-[92%] ${isUser ? 'text-right' : ''}`}>
        {isUser ? (
          <p className="inline-block rounded-lg bg-blue-600 px-3 py-2 text-sm text-white">
            {message.text}
          </p>
        ) : message.loading ? (
          <div className="rounded-lg border border-slate-200 bg-white p-3">
            <LoadingIndicator label="Menganalisis pertanyaan" />
          </div>
        ) : message.error ? (
          <ErrorState message={message.error} onRetry={onRetry} />
        ) : message.response ? (
          <AnswerCard response={message.response} />
        ) : (
          <div className="rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-600">
            {message.text}
          </div>
        )}
      </div>
    </div>
  )
}

import { cn } from '@/lib/utils'
import type { DisplayMessage } from './useChat'

type Props = {
  message: DisplayMessage
  onRetry?: () => void
}

export function MessageBubble({ message, onRetry }: Props) {
  if (message.kind === 'a2ui') {
    // Renderer is plugged in Task 8 — for now show a placeholder so this file
    // doesn't break before A2UI lands.
    return (
      <div className="rounded-lg bg-slate-100 p-3 text-sm text-slate-600 italic">
        [A2UI form — renderer not yet wired]
      </div>
    )
  }

  const isUser = message.role === 'user'
  const isError = message.status === 'error'

  return (
    <div className={cn('flex', isUser ? 'justify-end' : 'justify-start')}>
      <div
        className={cn(
          'max-w-[80%] rounded-lg px-3 py-2 text-sm whitespace-pre-wrap',
          isUser ? 'bg-slate-900 text-white' : 'bg-slate-100 text-slate-900',
          isError && 'bg-red-100 text-red-900',
        )}
      >
        {message.content}
        {isError && onRetry && (
          <button onClick={onRetry} className="ml-2 underline text-xs">
            tentar de novo
          </button>
        )}
      </div>
    </div>
  )
}

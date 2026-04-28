import { cn } from '@/lib/utils'
import type { DisplayMessage } from './useChat'
import { Renderer } from '@/a2ui/Renderer'
import type { A2UIPayload } from '@/a2ui/types'

type Props = {
  message: DisplayMessage
  onRetry?: () => void
  onFormSubmit?: (surfaceId: string, dataModel: Record<string, unknown>) => void
}

export function MessageBubble({ message, onRetry, onFormSubmit }: Props) {
  if (message.kind === 'a2ui') {
    // `message.payload` is typed as `Record<string, unknown>` in DisplayMessage
    // because postChat returns unvalidated JSON. The backend already validates
    // via Pydantic before returning, so the shape is trusted at runtime.
    // Runtime validation at the API boundary (Zod) is deferred to Task 10.
    const payload = message.payload as unknown as A2UIPayload
    return (
      <div className="w-full">
        <Renderer
          payload={payload}
          onSubmit={(_actionName, dataModel) => onFormSubmit?.(payload.surfaceId, dataModel)}
        />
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

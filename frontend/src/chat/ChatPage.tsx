import { useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { useChat } from './useChat'
import { MessageBubble } from './MessageBubble'

export function ChatPage() {
  const { messages, send, retryLast, isSending } = useChat()
  const [draft, setDraft] = useState('')

  const submitDraft = () => {
    const text = draft.trim()
    if (!text || isSending) return
    setDraft('')
    void send(text)
  }

  const onSubmit = (e: FormEvent) => {
    e.preventDefault()
    submitDraft()
  }

  return (
    <div className="mx-auto flex h-screen max-w-3xl flex-col p-4">
      <header className="mb-4">
        <h1 className="text-xl font-semibold">POC Richform — Copiloto Clínico</h1>
        <p className="text-sm text-slate-500">Pergunte, peça anamnese, prescrição, etc.</p>
      </header>

      <div className="flex-1 space-y-3 overflow-y-auto pb-4">
        {messages.map((m, i) => (
          <MessageBubble
            key={m.id}
            message={m}
            onRetry={i === messages.length - 1 ? retryLast : undefined}
            onFormSubmit={(surfaceId, dataModel) => {
              void send({
                type: 'action',
                action_name: 'submit_form',
                surfaceId,
                dataModel,
              })
            }}
          />
        ))}
        {messages.length === 0 && (
          <p className="text-center text-slate-400 text-sm pt-12">
            Comece a conversa.
          </p>
        )}
      </div>

      <form onSubmit={onSubmit} className="flex gap-2">
        <Textarea
          aria-label="Mensagem para o agente"
          value={draft}
          onChange={e => setDraft(e.target.value)}
          placeholder="Digite sua pergunta..."
          rows={2}
          className="resize-none"
          onKeyDown={e => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              submitDraft()
            }
          }}
        />
        <Button type="submit" disabled={isSending || !draft.trim()}>
          Enviar
        </Button>
      </form>
    </div>
  )
}

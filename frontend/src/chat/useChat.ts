import { useCallback, useRef, useState } from 'react'
import { postChat, type ChatMessageContent } from '@/api/client'

export type DisplayMessage =
  | { id: string; kind: 'text'; role: 'user' | 'assistant'; content: string; status?: 'pending' | 'sent' | 'error' }
  | { id: string; kind: 'a2ui'; role: 'assistant'; payload: Record<string, unknown> }

const SESSION_KEY = 'poc-richform.session_id'

function getOrCreateSessionId(): string {
  const existing = localStorage.getItem(SESSION_KEY)
  if (existing) return existing
  const fresh = crypto.randomUUID()
  localStorage.setItem(SESSION_KEY, fresh)
  return fresh
}

export function useChat() {
  const [messages, setMessages] = useState<DisplayMessage[]>([])
  const [isSending, setIsSending] = useState(false)
  const isSendingRef = useRef(false)
  const sessionIdRef = useRef<string>(getOrCreateSessionId())

  const send = useCallback(async (content: ChatMessageContent) => {
    if (isSendingRef.current) return
    isSendingRef.current = true
    setIsSending(true)
    const userMsg: DisplayMessage = {
      id: crypto.randomUUID(),
      kind: 'text',
      role: 'user',
      content: typeof content === 'string' ? content : `[Form submetido]`,
      status: 'pending',
    }
    setMessages(prev => [...prev, userMsg])
    try {
      const res = await postChat(sessionIdRef.current, { role: 'user', content })
      // mark user message as sent
      setMessages(prev =>
        prev.map((m, i) =>
          i === prev.length - 1 && m.kind === 'text' ? { ...m, status: 'sent' as const } : m,
        ),
      )
      // push assistant response
      const r = res.response
      if (r.type === 'text') {
        setMessages(prev => [
          ...prev,
          { id: crypto.randomUUID(), kind: 'text', role: 'assistant', content: r.content },
        ])
      } else {
        setMessages(prev => [
          ...prev,
          { id: crypto.randomUUID(), kind: 'a2ui', role: 'assistant', payload: r.payload },
        ])
      }
    } catch (_err) {
      setMessages(prev =>
        prev.map((m, i) =>
          i === prev.length - 1 && m.kind === 'text' ? { ...m, status: 'error' as const } : m,
        ),
      )
    } finally {
      isSendingRef.current = false
      setIsSending(false)
    }
  }, []) // stable — no state deps, reads via refs

  const retryLast = useCallback(() => {
    setMessages(prev => {
      const last = prev[prev.length - 1]
      if (last?.kind === 'text' && last.status === 'error') {
        const remaining = prev.slice(0, -1)
        queueMicrotask(() => void send(last.content))
        return remaining
      }
      return prev
    })
  }, [send]) // send is stable, so retryLast is stable too

  return { messages, send, retryLast, isSending }
}

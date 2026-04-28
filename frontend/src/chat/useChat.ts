import { useCallback, useEffect, useRef, useState } from 'react'
import { postChat, type ChatMessageContent } from '@/api/client'

export type DisplayMessage =
  | { kind: 'text'; role: 'user' | 'assistant'; content: string; status?: 'pending' | 'sent' | 'error' }
  | { kind: 'a2ui'; role: 'assistant'; payload: Record<string, unknown> }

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
  const sessionIdRef = useRef<string>('')

  useEffect(() => {
    sessionIdRef.current = getOrCreateSessionId()
  }, [])

  const send = useCallback(async (content: ChatMessageContent) => {
    if (isSending) return
    const userMsg: DisplayMessage = {
      kind: 'text',
      role: 'user',
      content: typeof content === 'string' ? content : `[Form submetido]`,
      status: 'pending',
    }
    setMessages(prev => [...prev, userMsg])
    setIsSending(true)
    try {
      const res = await postChat(sessionIdRef.current, { role: 'user', content })
      // mark user message as sent
      setMessages(prev => prev.map((m, i) => (i === prev.length - 1 && m.kind === 'text' ? { ...m, status: 'sent' as const } : m)))
      // push assistant response
      const r = res.response
      if (r.type === 'text') {
        setMessages(prev => [...prev, { kind: 'text', role: 'assistant', content: r.content }])
      } else {
        setMessages(prev => [...prev, { kind: 'a2ui', role: 'assistant', payload: r.payload }])
      }
    } catch (_err) {
      setMessages(prev => prev.map((m, i) => (i === prev.length - 1 && m.kind === 'text' ? { ...m, status: 'error' as const } : m)))
    } finally {
      setIsSending(false)
    }
  }, [isSending])

  const retryLast = useCallback(async () => {
    const last = messages[messages.length - 1]
    if (last?.kind === 'text' && last.status === 'error') {
      setMessages(prev => prev.slice(0, -1))
      await send(last.content)
    }
  }, [messages, send])

  return { messages, send, retryLast, isSending }
}

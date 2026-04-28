export const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export type ChatMessageContent =
  | string
  | { type: 'action'; action_name: string; surfaceId: string; dataModel: Record<string, unknown> }

export type OutgoingMessage = {
  role: 'user'
  content: ChatMessageContent
}

export type ChatResponse = {
  response:
    | { type: 'text'; content: string }
    | { type: 'a2ui'; payload: Record<string, unknown> }
}

export async function postChat(sessionId: string, message: OutgoingMessage): Promise<ChatResponse> {
  const res = await fetch(`${BASE_URL}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, message }),
  })
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`)
  }
  return res.json() as Promise<ChatResponse>
}

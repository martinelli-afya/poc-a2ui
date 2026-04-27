from fastapi import APIRouter, Depends, Request
from app.models import ChatRequest, ChatResponse, Message, TextResponse
from app.sessions.store import InMemorySessionStore

router = APIRouter()


def get_store(request: Request) -> InMemorySessionStore:
    return request.app.state.store


@router.post("/chat", response_model=ChatResponse)
def post_chat(req: ChatRequest, store: InMemorySessionStore = Depends(get_store)) -> ChatResponse:
    store.append(req.session_id, req.message)
    # TODO Task 5: replace hardcoded reply with LangChain agent
    reply_text = f"Recebi: {req.message.content}"
    assistant_msg = Message(role="assistant", content=reply_text)
    store.append(req.session_id, assistant_msg)
    return ChatResponse(response=TextResponse(content=reply_text))


# NOTE: POC-only debug route exposing session history without auth.
# Used by tests (test_history_persists_across_requests) to introspect state.
# Before any deployment beyond local dev, gate this with a DEBUG env flag
# or remove entirely. See ADR 0004 (auth/persistence are out of POC scope).
@router.get("/debug/sessions/{session_id}")
def get_debug_session(session_id: str, store: InMemorySessionStore = Depends(get_store)):
    return [m.model_dump() for m in store.get(session_id)]

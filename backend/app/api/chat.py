import logging
from fastapi import APIRouter, Depends, Request
from app.models import (
    A2UIResponse,
    ChatRequest,
    ChatResponse,
    Message,
    TextResponse,
)
from app.sessions.store import InMemorySessionStore
from app.agent.graph import run_agent
from app.agent.output_parser import ParseError, parse_llm_output

logger = logging.getLogger(__name__)
router = APIRouter()


def get_store(request: Request) -> InMemorySessionStore:
    return request.app.state.store


_RETRY_PROMPT = (
    "Sua última resposta tentou ser um formulário A2UI mas falhou na "
    "validação. Erro: {error}. Por favor, gere o JSON A2UI v0.8 novamente, "
    "respeitando o schema. Responda APENAS com o JSON, sem texto antes ou depois."
)

_FAILURE_TEXT = (
    "Tentei gerar um formulário mas o resultado veio quebrado. "
    "Tenta reformular o pedido, por favor."
)


def _process_llm_output(history: list[Message], raw: str, *, retried: bool = False):
    """Tenta parsear; em caso de A2UI inválido, faz 1 retry."""
    try:
        return parse_llm_output(raw)
    except ParseError as err:
        logger.warning("A2UI parse failed (retry=%s): %s | raw=%s", retried, err, err.raw_output)
        if retried:
            return None  # caller envia _FAILURE_TEXT
        retry_history = history + [
            Message(role="assistant", content=raw),
            Message(role="user", content=_RETRY_PROMPT.format(error=err.validation_error)),
        ]
        try:
            retry_raw = run_agent(retry_history)
        except Exception:
            logger.exception("LLM call failed during A2UI retry")
            return None  # caller envia _FAILURE_TEXT
        return _process_llm_output(retry_history, retry_raw, retried=True)


@router.post("/chat", response_model=ChatResponse)
def post_chat(req: ChatRequest, store: InMemorySessionStore = Depends(get_store)) -> ChatResponse:
    store.append(req.session_id, req.message)
    history = store.get(req.session_id)

    try:
        raw = run_agent(history)
    except Exception:
        logger.exception("LLM call failed")
        text = "Estou com instabilidade pra falar com a IA. Tenta de novo daqui a pouco."
        store.append(req.session_id, Message(role="assistant", content=text))
        return ChatResponse(response=TextResponse(content=text))

    parsed = _process_llm_output(history, raw)

    if parsed is None:
        store.append(req.session_id, Message(role="assistant", content=_FAILURE_TEXT))
        return ChatResponse(response=TextResponse(content=_FAILURE_TEXT))

    if parsed.kind == "text":
        store.append(req.session_id, Message(role="assistant", content=parsed.text))
        return ChatResponse(response=TextResponse(content=parsed.text))

    # parsed.kind == "a2ui"
    store.append(req.session_id, Message(role="assistant", content=parsed.payload))
    return ChatResponse(response=A2UIResponse(payload=parsed.payload))


# NOTE: POC-only debug route exposing session history without auth.
# Used by tests (test_history_persists) to introspect state.
# Before any deployment beyond local dev, gate this with a DEBUG env flag
# or remove entirely. See ADR 0004 (auth/persistence are out of POC scope).
@router.get("/debug/sessions/{session_id}")
def get_debug_session(session_id: str, store: InMemorySessionStore = Depends(get_store)):
    return [m.model_dump() for m in store.get(session_id)]

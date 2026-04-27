# POC Richform Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a conversational agent POC where a doctor (user) chats with an LLM that can return either plain text or rich forms via the Google A2UI v0.8 protocol (subset).

**Architecture:** Two-folder monorepo coordinated by `Makefile`. Backend = FastAPI + LangChain + OpenAI with in-memory sessions and Pydantic validation of A2UI JSON. Frontend = React + Vite + Tailwind + shadcn with a custom A2UI renderer that maps 9 component types to shadcn widgets. Sessions/conversation history live in-memory in the backend.

**Tech Stack:** Python 3.12, uv, FastAPI, LangChain 0.3, langchain-openai, Pydantic 2, pytest, httpx · Node 20, React 18, TypeScript 5.6, Vite 5, Tailwind 4, shadcn-ui, vitest, @testing-library/react.

**Spec:** [`docs/superpowers/specs/2026-04-27-poc-richform-design.md`](../specs/2026-04-27-poc-richform-design.md)

---

## Task ordering rationale

1. **Bootstrap** — repo skeleton, Makefile, envs, docs scaffolding (ADR 0001).
2. **Backend skeleton** — `/chat` with hardcoded text reply, in-memory sessions, smoke tests (ADR 0004).
3. **A2UI schema** — Pydantic models, catalog, graph integrity validators, schema tests + `docs/a2ui-protocol.md` (ADR 0003).
4. **Output parser** — text vs A2UI discrimination + retry stub + tests (ADR 0005).
5. **LangChain agent** — `ChatOpenAI` wired to `/chat`, system prompt v1, agent design doc (ADRs 0006, 0007, 0008).
6. **Frontend bootstrap** — Vite + Tailwind + shadcn install, `App.tsx` shell.
7. **Chat UI (text-only)** — `ChatPage`, `MessageBubble`, `useChat`, API client. End-to-end text round-trip working.
8. **A2UI core** — TS types, `Renderer`, `FormState`, empty `catalog` with placeholder fallback (ADR 0002).
9. **9 A2UI widgets** — `Column`, `Text`, `TextField`, `NumberInput`, `Select`, `RadioGroup`, `Checkbox`, `DateTimeInput`, `Button` + widget tests + populate catalog.
10. **End-to-end + tuning + final docs** — manual round-trip with form generation, system prompt iteration, `docs/data-flow.md`, remaining ADRs, root README polish.

---

## Task 1: Monorepo bootstrap

**Files:**
- Create: `Makefile`
- Create: `.gitignore`
- Create: `README.md`
- Create: `backend/.env.example`
- Create: `frontend/.env.example`
- Create: `docs/architecture.md`
- Create: `docs/decisions/0001-monorepo-structure.md`

- [ ] **Step 1: Create `.gitignore`**

```gitignore
# Python
__pycache__/
*.py[cod]
.venv/
.pytest_cache/
.ruff_cache/

# Node
node_modules/
dist/
.vite/

# Env
.env
.env.local

# OS
.DS_Store
Thumbs.db

# IDE
.idea/
.vscode/
*.swp
```

- [ ] **Step 2: Create `Makefile`**

```makefile
.PHONY: install dev test clean help

help:           ## list targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "%-15s %s\n", $$1, $$2}'

install:        ## install backend and frontend deps
	cd backend && uv sync
	cd frontend && npm install

dev:            ## run backend (8000) and frontend (5173) in parallel
	(cd backend && uv run uvicorn app.main:app --reload --port 8000) & \
	(cd frontend && npm run dev) & \
	wait

test:           ## run backend and frontend tests
	cd backend && uv run pytest
	cd frontend && npm test -- --run

clean:          ## remove venvs, node_modules, build artifacts
	rm -rf backend/.venv frontend/node_modules frontend/dist
```

- [ ] **Step 3: Create `backend/.env.example`**

```
OPENAI_API_KEY=
OPENAI_API_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o
ALLOWED_ORIGINS=http://localhost:5173
```

- [ ] **Step 4: Create `frontend/.env.example`**

```
VITE_API_URL=http://localhost:8000
```

- [ ] **Step 5: Create `README.md` (raiz, tutorial de entrada)**

```markdown
# POC Richform

Proof of concept de agente conversacional onde a LLM gera formulários
ricos via protocolo **A2UI v0.8** da Google.

## O que é

Um médico (usuário) conversa com um agente. O agente decide responder
em texto ou gerar um formulário interativo (anamnese, prescrição etc.)
que aparece dentro do chat. O médico preenche o form, o agente recebe
os valores e continua a conversa.

## Stack

- **Backend**: Python 3.12 · FastAPI · LangChain · OpenAI
- **Frontend**: React 18 · Vite · TypeScript · Tailwind · shadcn-ui
- **Protocolo**: A2UI v0.8 (subset)

## Pré-requisitos

- Python 3.12 + [uv](https://docs.astral.sh/uv/)
- Node 20 LTS
- `make`
- Chave OpenAI

## Rodar

```bash
cp backend/.env.example backend/.env  # cole sua OPENAI_API_KEY
cp frontend/.env.example frontend/.env
make install
make dev
# abre http://localhost:5173
```

## Mapa do repositório

- `backend/` — FastAPI + LangChain. Detalhes: [`backend/README.md`](backend/README.md)
- `frontend/` — React + renderer A2UI. Detalhes: [`frontend/README.md`](frontend/README.md)
- `docs/` — documentação:
  - [`architecture.md`](docs/architecture.md) — visão de alto nível
  - [`a2ui-protocol.md`](docs/a2ui-protocol.md) — o que é A2UI e qual subset usamos
  - [`agent-design.md`](docs/agent-design.md) — anatomia do system prompt
  - [`data-flow.md`](docs/data-flow.md) — fluxo de uma requisição
  - [`decisions/`](docs/decisions/) — ADRs (decisões arquiteturais)
  - [`prompts/`](docs/prompts/) — versões do system prompt

## Por onde começar

Se você é novo em A2UI: leia `docs/a2ui-protocol.md`.
Se você quer entender o agente: leia `docs/agent-design.md`.
Se você quer mexer no código: leia o README do subprojeto.
```

- [ ] **Step 6: Create `docs/architecture.md`**

```markdown
# Arquitetura

## Visão geral

```
┌──────────────────────┐         ┌─────────────────────────┐         ┌──────────┐
│  Frontend (React)    │  HTTPS  │  Backend (FastAPI)      │  HTTPS  │ OpenAI   │
│                      │ ◄─────► │                         │ ◄─────► │ API      │
│  • Chat UI           │  JSON   │  • /chat endpoint       │         │ (gpt-4o) │
│  • A2UI renderer     │         │  • LangChain agent      │         │          │
│  • shadcn widgets    │         │  • Sessions in-memory   │         └──────────┘
│  • Vite dev server   │         │  • A2UI JSON validator  │
└──────────────────────┘         └─────────────────────────┘
```

## Componentes

### Backend

- `app/api/chat.py` — único endpoint público (`POST /chat`).
- `app/agent/` — LangChain + system prompt + output parser. Independente de HTTP.
- `app/a2ui/` — schema Pydantic + catálogo do subset v0.8.
- `app/sessions/` — store in-memory de histórico por `session_id`.

### Frontend

- `src/chat/` — UI da conversa.
- `src/a2ui/` — biblioteca interna: types, renderer, FormState, catálogo de widgets, 9 componentes.
- `src/components/ui/` — primitivos shadcn.

## Princípios de boundaries

- `agent/` roda sem HTTP — facilita teste e troca futura.
- `frontend/src/a2ui/` é "biblioteca interna": apenas `<Renderer />` e `types` saem dela.
- Catálogo é declarado em **dois pontos sincronizados**: `backend/app/a2ui/catalog.py` e `frontend/src/a2ui/catalog.tsx`. Manter coerentes é regra do ADR 0003.

## Sub-documentos

- [`a2ui-protocol.md`](a2ui-protocol.md)
- [`agent-design.md`](agent-design.md)
- [`data-flow.md`](data-flow.md)
- [`decisions/`](decisions/)
```

- [ ] **Step 7: Create `docs/decisions/0001-monorepo-structure.md`**

```markdown
# 0001 — Estrutura monorepo: duas pastas + Makefile

**Status**: aceito · 2026-04-27

## Contexto

Precisamos coordenar um backend Python e um frontend TypeScript em um
único repositório para um POC. Existem ferramentas como turborepo, nx,
e pnpm workspaces que automatizam orquestração de monorepos.

## Decisão

Usar duas pastas top-level (`backend/`, `frontend/`) com gerenciadores
nativos de cada ecossistema (`uv` para Python, `npm` para Node), e um
`Makefile` na raiz para comandos cross-stack (`make install`, `make dev`,
`make test`).

## Consequências

**Positivas**

- Cada subprojeto usa idiomáticamente sua própria toolchain.
- Sem dependências de runtime adicional (turborepo etc.) para um POC.
- `make` é universal em macOS/Linux/WSL e auto-documentado (`make help`).

**Negativas**

- Sem cache cross-stack (não problema em POC).
- Sem `pnpm`/`workspaces` significa que se o frontend virar multi-package,
  precisaremos reavaliar.

## Alternativas consideradas

- **Turborepo / nx**: overkill para 2 subprojetos heterogêneos (Python+TS).
  Esses tools brilham em monorepos JS-puros.
- **pnpm workspaces**: idem — não cobre Python.
- **Docker compose orquestrando dev**: adiciona Docker como dependência
  obrigatória, atrito desnecessário no POC.
```

- [ ] **Step 8: Initial commit**

```bash
git add .gitignore Makefile README.md backend/.env.example frontend/.env.example docs/architecture.md docs/decisions/0001-monorepo-structure.md
git commit -m "chore: bootstrap monorepo skeleton with Makefile and docs"
```

---

## Task 2: Backend skeleton + /chat endpoint + in-memory sessions

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/models.py`
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/api/chat.py`
- Create: `backend/app/sessions/__init__.py`
- Create: `backend/app/sessions/store.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_sessions_store.py`
- Create: `backend/tests/test_chat_api.py`
- Create: `backend/README.md`
- Create: `docs/decisions/0004-in-memory-sessions.md`

- [ ] **Step 1: Create `backend/pyproject.toml`**

```toml
[project]
name = "poc-richform-backend"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.32",
    "langchain>=0.3",
    "langchain-openai>=0.2",
    "pydantic>=2.9",
    "python-dotenv>=1.0",
]

[dependency-groups]
dev = [
    "pytest>=8",
    "httpx>=0.27",
    "ruff>=0.6",
]

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py312"
```

- [ ] **Step 2: Run `uv sync` to materialize the venv**

```bash
cd backend && uv sync
```
Expected: `.venv/` created, lockfile generated.

- [ ] **Step 3: Write failing test for `InMemorySessionStore`**

`backend/tests/test_sessions_store.py`:

```python
from app.sessions.store import InMemorySessionStore
from app.models import Message


def test_get_unknown_session_returns_empty_history():
    store = InMemorySessionStore()
    assert store.get("never-seen") == []


def test_append_and_get_round_trip():
    store = InMemorySessionStore()
    msg = Message(role="user", content="oi")
    store.append("s1", msg)
    assert store.get("s1") == [msg]


def test_sessions_are_isolated():
    store = InMemorySessionStore()
    store.append("s1", Message(role="user", content="a"))
    store.append("s2", Message(role="user", content="b"))
    assert len(store.get("s1")) == 1
    assert len(store.get("s2")) == 1
    assert store.get("s1")[0].content == "a"
    assert store.get("s2")[0].content == "b"
```

- [ ] **Step 4: Create `backend/app/models.py`**

```python
from typing import Literal, Any
from pydantic import BaseModel


class Message(BaseModel):
    """Uma mensagem dentro de uma sessão.

    `content` é tipado como Any porque pode ser str (texto livre)
    ou um dict estruturado (ex.: action de submit de formulário).
    O agente decide como serializar isso para o prompt da LLM.
    """
    role: Literal["user", "assistant", "system"]
    content: Any


class ChatRequest(BaseModel):
    session_id: str
    message: Message


class TextResponse(BaseModel):
    type: Literal["text"] = "text"
    content: str


class A2UIResponse(BaseModel):
    type: Literal["a2ui"] = "a2ui"
    payload: dict  # validado em app/a2ui/schema.py antes de chegar aqui


class ChatResponse(BaseModel):
    response: TextResponse | A2UIResponse
```

- [ ] **Step 5: Create `backend/app/sessions/store.py`**

```python
from collections import defaultdict
from app.models import Message


class InMemorySessionStore:
    """Histórico por sessão em memória. POC; perde tudo no restart.

    Interface intencionalmente pequena (get/append) para facilitar
    troca por Redis/SQLite no futuro sem mexer no resto do código.
    """

    def __init__(self) -> None:
        self._sessions: dict[str, list[Message]] = defaultdict(list)

    def get(self, session_id: str) -> list[Message]:
        return list(self._sessions[session_id])

    def append(self, session_id: str, message: Message) -> None:
        self._sessions[session_id].append(message)
```

- [ ] **Step 6: Create `backend/app/__init__.py`, `backend/app/api/__init__.py`, `backend/app/sessions/__init__.py`, `backend/tests/__init__.py`** (empty files)

```bash
touch backend/app/__init__.py backend/app/api/__init__.py backend/app/sessions/__init__.py backend/tests/__init__.py
```

- [ ] **Step 7: Run sessions tests**

```bash
cd backend && uv run pytest tests/test_sessions_store.py -v
```
Expected: all 3 pass.

- [ ] **Step 8: Write failing test for `/chat` endpoint**

`backend/tests/conftest.py`:

```python
import pytest
from fastapi.testclient import TestClient
from app.main import create_app


@pytest.fixture
def client():
    return TestClient(create_app())
```

`backend/tests/test_chat_api.py`:

```python
def test_post_chat_returns_text_response(client):
    resp = client.post("/chat", json={
        "session_id": "s1",
        "message": {"role": "user", "content": "oi"},
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["response"]["type"] == "text"
    assert isinstance(body["response"]["content"], str)


def test_unknown_session_id_creates_new_session(client):
    resp = client.post("/chat", json={
        "session_id": "brand-new",
        "message": {"role": "user", "content": "oi"},
    })
    assert resp.status_code == 200


def test_history_persists_across_requests(client):
    client.post("/chat", json={
        "session_id": "s1",
        "message": {"role": "user", "content": "primeira"},
    })
    client.post("/chat", json={
        "session_id": "s1",
        "message": {"role": "user", "content": "segunda"},
    })
    # we'll expose history via a debug route for tests
    resp = client.get("/debug/sessions/s1")
    assert resp.status_code == 200
    history = resp.json()
    user_msgs = [m for m in history if m["role"] == "user"]
    assert len(user_msgs) == 2
    assert user_msgs[0]["content"] == "primeira"
    assert user_msgs[1]["content"] == "segunda"
```

- [ ] **Step 9: Create `backend/app/api/chat.py` (hardcoded reply for now)**

```python
from fastapi import APIRouter, Depends
from app.models import ChatRequest, ChatResponse, Message, TextResponse
from app.sessions.store import InMemorySessionStore

router = APIRouter()
_store = InMemorySessionStore()


def get_store() -> InMemorySessionStore:
    return _store


@router.post("/chat", response_model=ChatResponse)
def post_chat(req: ChatRequest, store: InMemorySessionStore = Depends(get_store)) -> ChatResponse:
    store.append(req.session_id, req.message)
    # TODO Task 5: replace hardcoded reply with LangChain agent
    reply_text = f"Recebi: {req.message.content}"
    assistant_msg = Message(role="assistant", content=reply_text)
    store.append(req.session_id, assistant_msg)
    return ChatResponse(response=TextResponse(content=reply_text))


@router.get("/debug/sessions/{session_id}")
def get_debug_session(session_id: str, store: InMemorySessionStore = Depends(get_store)):
    return [m.model_dump() for m in store.get(session_id)]
```

- [ ] **Step 10: Create `backend/app/main.py`**

```python
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.chat import router as chat_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv()
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="POC Richform", lifespan=lifespan)
    origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(chat_router)
    return app


app = create_app()
```

- [ ] **Step 11: Run chat API tests**

```bash
cd backend && uv run pytest tests/test_chat_api.py -v
```
Expected: all 3 pass.

- [ ] **Step 12: Manual smoke — start server and hit endpoint**

```bash
cd backend && uv run uvicorn app.main:app --port 8000
```
In another terminal:
```bash
curl -s -X POST http://localhost:8000/chat -H 'Content-Type: application/json' -d '{"session_id":"s1","message":{"role":"user","content":"hello"}}' | jq
```
Expected JSON: `{"response":{"type":"text","content":"Recebi: hello"}}`. Stop the server.

- [ ] **Step 13: Create `backend/README.md`**

```markdown
# Backend — POC Richform

FastAPI + LangChain + OpenAI. Endpoint único `/chat`.

## Rodar

```bash
cp .env.example .env  # cole OPENAI_API_KEY
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

## Estrutura

- `app/main.py` — FastAPI factory + CORS + montagem de rotas.
- `app/api/chat.py` — único endpoint público `POST /chat` + debug route.
- `app/agent/` — LangChain agent + system prompt + output parser.
- `app/a2ui/` — schema Pydantic e catálogo do subset v0.8.
- `app/sessions/store.py` — histórico em memória por sessão.
- `app/models.py` — Pydantic shared (Message, ChatRequest, ChatResponse).

## Variáveis de ambiente

- `OPENAI_API_KEY` — obrigatória.
- `OPENAI_API_URL` — opcional. Default: `https://api.openai.com/v1`. Use
  para Azure OpenAI, gateways internos, OpenRouter, LM Studio.
- `OPENAI_MODEL` — default `gpt-4o`. Use `gpt-4o-mini` para iterar barato.
- `ALLOWED_ORIGINS` — CSV de origins permitidas no CORS.

## Testes

```bash
uv run pytest          # tudo
uv run pytest -k schema  # só validação A2UI
```
```

- [ ] **Step 14: Create `docs/decisions/0004-in-memory-sessions.md`**

```markdown
# 0004 — Sessões em memória (sem DB)

**Status**: aceito · 2026-04-27

## Contexto

O agente é multi-turno: cada sessão precisa de um histórico de
mensagens para contextualizar a próxima call à LLM. Opções:
DB (SQLite/Postgres), Redis, ou dict em memória.

## Decisão

Dict em memória keyed por `session_id`, encapsulado em
`InMemorySessionStore` com interface mínima (`get`, `append`).

## Consequências

**Positivas**

- Zero dependências extras.
- Testes diretos sem fixture de banco.
- Interface trocável: substituir por Redis = trocar a classe.

**Negativas**

- Restart do servidor = todas as sessões perdidas.
- Sem TTL: se o servidor rodar muito, dict cresce indefinidamente.
- Não escala horizontalmente (não há sticky sessions).

Para um POC todas as desvantagens são aceitáveis.

## Alternativas consideradas

- **SQLite**: mínima, mas adiciona migrations e setup de ORM/SQL.
- **Redis**: ótimo para produção, exige Redis rodando localmente.
- **LangChain memory abstrato**: leak da abstração — preferimos
  controlar nós mesmos a serialização do histórico para o prompt.
```

- [ ] **Step 15: Run full test suite**

```bash
cd backend && uv run pytest -v
```
Expected: all 6 tests pass.

- [ ] **Step 16: Commit**

```bash
git add backend/ docs/decisions/0004-in-memory-sessions.md
git commit -m "feat(backend): /chat endpoint with in-memory sessions"
```

---

## Task 3: A2UI schema (Pydantic) + catalog + validation tests

**Files:**
- Create: `backend/app/a2ui/__init__.py`
- Create: `backend/app/a2ui/catalog.py`
- Create: `backend/app/a2ui/schema.py`
- Create: `backend/tests/test_a2ui_schema.py`
- Create: `docs/a2ui-protocol.md`
- Create: `docs/decisions/0003-a2ui-v08-subset.md`

- [ ] **Step 1: Create `backend/app/a2ui/__init__.py`** (empty)

- [ ] **Step 2: Create `backend/app/a2ui/catalog.py`**

```python
"""Catálogo único de tipos A2UI permitidos no POC.

Toda decisão de "qual componente é válido" passa por aqui. O frontend
tem um arquivo equivalente (`frontend/src/a2ui/catalog.tsx`) que **deve
ficar em sincronia** com este — ver ADR 0003.
"""
from typing import Final

ALLOWED_COMPONENT_TYPES: Final[set[str]] = {
    "Column",
    "Text",
    "TextField",
    "NumberInput",
    "Select",
    "RadioGroup",
    "Checkbox",
    "DateTimeInput",
    "Button",
}

A2UI_VERSION: Final[str] = "0.8"
```

- [ ] **Step 3: Write failing tests for the schema**

`backend/tests/test_a2ui_schema.py`:

```python
import pytest
from pydantic import ValidationError
from app.a2ui.schema import A2UIPayload


VALID_PAYLOAD = {
    "a2ui_version": "0.8",
    "surfaceId": "anamnese-001",
    "surfaceUpdate": {
        "components": [
            {"id": "root", "component": {"Column": {"children": ["title", "queixa", "submit"]}}},
            {"id": "title", "component": {"Text": {"text": "Anamnese", "variant": "heading"}}},
            {"id": "queixa", "component": {"TextField": {
                "label": "Queixa", "value": {"path": "/queixa"}, "multiline": True, "required": True
            }}},
            {"id": "submit", "component": {"Button": {
                "child": "submit-label", "action": {"name": "submit_form"}
            }}},
            {"id": "submit-label", "component": {"Text": {"text": "Enviar"}}},
        ]
    },
    "dataModelUpdate": {"queixa": ""},
    "beginRendering": {"surfaceId": "anamnese-001", "root": "root"},
}


def test_accepts_valid_payload():
    A2UIPayload.model_validate(VALID_PAYLOAD)  # should not raise


def test_rejects_wrong_version():
    bad = {**VALID_PAYLOAD, "a2ui_version": "0.9"}
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(bad)


def test_rejects_unknown_component_type():
    bad = {**VALID_PAYLOAD}
    bad["surfaceUpdate"] = {
        "components": [
            {"id": "root", "component": {"FooBar": {"x": 1}}},
        ]
    }
    bad["beginRendering"] = {"surfaceId": "anamnese-001", "root": "root"}
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(bad)
    assert "FooBar" in str(exc.value)


def test_rejects_duplicate_ids():
    bad = {
        **VALID_PAYLOAD,
        "surfaceUpdate": {
            "components": [
                {"id": "root", "component": {"Column": {"children": ["dup"]}}},
                {"id": "dup", "component": {"Text": {"text": "a"}}},
                {"id": "dup", "component": {"Text": {"text": "b"}}},
            ]
        },
    }
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(bad)
    assert "duplicate" in str(exc.value).lower()


def test_rejects_broken_child_reference():
    bad = {
        **VALID_PAYLOAD,
        "surfaceUpdate": {
            "components": [
                {"id": "root", "component": {"Column": {"children": ["does-not-exist"]}}},
            ]
        },
        "beginRendering": {"surfaceId": "anamnese-001", "root": "root"},
    }
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(bad)
    assert "does-not-exist" in str(exc.value)


def test_rejects_root_not_in_components():
    bad = {
        **VALID_PAYLOAD,
        "beginRendering": {"surfaceId": "anamnese-001", "root": "ghost"},
    }
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(bad)
    assert "ghost" in str(exc.value)


def test_rejects_cycle_in_graph():
    bad = {
        "a2ui_version": "0.8",
        "surfaceId": "x",
        "surfaceUpdate": {
            "components": [
                {"id": "a", "component": {"Column": {"children": ["b"]}}},
                {"id": "b", "component": {"Column": {"children": ["a"]}}},
            ]
        },
        "dataModelUpdate": {},
        "beginRendering": {"surfaceId": "x", "root": "a"},
    }
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(bad)
    assert "cycle" in str(exc.value).lower()
```

- [ ] **Step 4: Run tests — confirm they all fail (no schema yet)**

```bash
cd backend && uv run pytest tests/test_a2ui_schema.py -v
```
Expected: ImportError (schema module not yet created).

- [ ] **Step 5: Create `backend/app/a2ui/schema.py`**

```python
"""Pydantic schema do subset A2UI v0.8 implementado no POC.

Spec base: https://a2ui.org/ (v0.8 stable)

Diferenças do v0.8 oficial:
- Apenas 9 component types (ver `catalog.py`).
- `dataModelUpdate` aceita só objeto plano (sem JSON pointer aninhado).
- Sem `dataModelUpdate` parcial — sempre full state.
"""
from typing import Any, Literal
from pydantic import BaseModel, Field, model_validator
from app.a2ui.catalog import ALLOWED_COMPONENT_TYPES, A2UI_VERSION


class ValuePath(BaseModel):
    """Referência a uma chave do dataModel via JSON pointer.

    Exemplo: ``{"path": "/queixa_principal"}`` aponta para
    ``dataModel["queixa_principal"]``.
    """
    path: str = Field(pattern=r"^/[a-zA-Z_][a-zA-Z0-9_]*$")


class Component(BaseModel):
    """Wrapper de um nó do grafo de componentes.

    Shape do v0.8: ``{ "id": "...", "component": { "<Type>": {...props} } }``.
    Validação fina por tipo é feita em `A2UIPayload.validate_graph`.
    """
    id: str = Field(min_length=1)
    component: dict[str, Any]

    @model_validator(mode="after")
    def validate_component_shape(self):
        if len(self.component) != 1:
            raise ValueError("'component' must have exactly one key (the type)")
        type_name = next(iter(self.component))
        if type_name not in ALLOWED_COMPONENT_TYPES:
            raise ValueError(
                f"unknown component type: {type_name!r}. "
                f"Allowed: {sorted(ALLOWED_COMPONENT_TYPES)}"
            )
        return self


class SurfaceUpdate(BaseModel):
    components: list[Component]


class BeginRendering(BaseModel):
    surfaceId: str
    root: str


class A2UIPayload(BaseModel):
    a2ui_version: Literal["0.8"]
    surfaceId: str
    surfaceUpdate: SurfaceUpdate
    dataModelUpdate: dict[str, Any] = Field(default_factory=dict)
    beginRendering: BeginRendering

    @model_validator(mode="after")
    def validate_graph(self):
        components = self.surfaceUpdate.components
        ids = [c.id for c in components]
        if len(ids) != len(set(ids)):
            duplicates = {x for x in ids if ids.count(x) > 1}
            raise ValueError(f"duplicate component ids: {sorted(duplicates)}")

        id_set = set(ids)
        if self.beginRendering.root not in id_set:
            raise ValueError(
                f"beginRendering.root {self.beginRendering.root!r} not in components"
            )

        # Build adjacency: parent_id -> [child_id]
        adjacency: dict[str, list[str]] = {}
        for c in components:
            type_name, props = next(iter(c.component.items()))
            children: list[str] = []
            if type_name == "Column":
                children = props.get("children", []) or []
            elif type_name == "Button":
                child = props.get("child")
                if child:
                    children = [child]
            for child_id in children:
                if child_id not in id_set:
                    raise ValueError(
                        f"component {c.id!r}: child reference {child_id!r} not found"
                    )
            adjacency[c.id] = children

        # DFS from root to detect cycles
        WHITE, GRAY, BLACK = 0, 1, 2
        color: dict[str, int] = {i: WHITE for i in id_set}

        def dfs(node: str):
            color[node] = GRAY
            for nbr in adjacency.get(node, []):
                if color[nbr] == GRAY:
                    raise ValueError(
                        f"cycle detected involving components {node!r} -> {nbr!r}"
                    )
                if color[nbr] == WHITE:
                    dfs(nbr)
            color[node] = BLACK

        dfs(self.beginRendering.root)
        return self
```

- [ ] **Step 6: Run tests, confirm all pass**

```bash
cd backend && uv run pytest tests/test_a2ui_schema.py -v
```
Expected: all 7 tests pass.

- [ ] **Step 7: Create `docs/a2ui-protocol.md`**

```markdown
# A2UI — Protocolo (subset v0.8 do POC)

## O que é A2UI

[A2UI](https://a2ui.org/) (Agent-to-User Interface) é um protocolo
open-source da Google que padroniza como uma LLM descreve, em JSON,
uma interface de usuário para um cliente renderizar. Em vez da LLM
gerar HTML/JSX (inseguro e específico de plataforma), ela emite um
JSON declarativo que referencia componentes de um catálogo aprovado
pelo cliente.

**Por quê isso importa**: o cliente nunca executa código vindo da LLM.
Toda renderização passa por componentes locais que **você definiu**.
Se a LLM pedir um componente fora do catálogo, é rejeitado.

## Versão usada

**v0.8** — release estável (Public Preview) em 2026-04. v0.9 está em draft.

## O subset do POC

### Estrutura da mensagem

Um payload A2UI v0.8 tem três blocos principais:

- **`surfaceUpdate.components`** — lista de componentes (adjacency list).
  Cada item: `{ "id": "<unique>", "component": { "<Type>": {...props} } }`.
- **`dataModelUpdate`** — objeto JSON com valores iniciais bindados aos
  inputs via `path` (JSON pointer estilo `/foo`).
- **`beginRendering`** — qual `surfaceId` e qual `id` é a raiz.

Por que adjacency list em vez de árvore aninhada: a LLM gera melhor
listas planas com referências por id (cada item independente). Árvores
aninhadas exigem que a LLM mantenha equilíbrio de chaves em texto longo,
o que ela faz pior.

### Componentes suportados (9)

| Tipo | Categoria | Props principais |
|---|---|---|
| `Column` | layout | `children: [id]` |
| `Text` | display | `text`, `variant: "body"\|"heading"` |
| `TextField` | input | `label`, `value: {path}`, `multiline?`, `required?` |
| `NumberInput` | input | `label`, `value: {path}`, `min?`, `max?` |
| `Select` | input | `label`, `value: {path}`, `options: [{value,label}]` |
| `RadioGroup` | input | idem `Select` |
| `Checkbox` | input | `label`, `value: {path}`, `options?` (multi) |
| `DateTimeInput` | input | `label`, `value: {path}`, `enable_date?`, `enable_time?` |
| `Button` | action | `child: id`, `action: {name}` |

### O que não suportamos (e por quê)

- **Aninhamento profundo de layouts** — `Column` pode conter outros
  `Column`, mas formulários típicos do POC são planos. Não há
  validação que impeça mais profundidade; só não foi pensado.
- **`dataModelUpdate` parcial** — sempre estado completo.
- **Components do v0.8 não listados** (Image, Card, Tabs, etc.) — fora
  do escopo do POC. ADR 0003.

### Exemplo completo

```json
{
  "a2ui_version": "0.8",
  "surfaceId": "anamnese-001",
  "surfaceUpdate": {
    "components": [
      {"id": "root", "component": {"Column": {"children": ["title", "queixa", "submit"]}}},
      {"id": "title", "component": {"Text": {"text": "Anamnese", "variant": "heading"}}},
      {"id": "queixa", "component": {"TextField": {"label": "Queixa", "value": {"path": "/queixa"}, "multiline": true, "required": true}}},
      {"id": "submit", "component": {"Button": {"child": "lbl", "action": {"name": "submit_form"}}}},
      {"id": "lbl", "component": {"Text": {"text": "Enviar"}}}
    ]
  },
  "dataModelUpdate": {"queixa": ""},
  "beginRendering": {"surfaceId": "anamnese-001", "root": "root"}
}
```

### Validações server-side (Pydantic)

Em ordem:

1. `a2ui_version == "0.8"`.
2. Cada `Component`: tipo no catálogo permitido.
3. IDs únicos.
4. `beginRendering.root` existe na lista.
5. Toda referência (`children`, `child`) aponta para id existente.
6. Sem ciclos no grafo (DFS com 3-coloring).

Se qualquer falhar: 1 retry automático com instrução de correção
para a LLM. Falhou de novo → resposta texto de erro.

### Submissão (frontend → backend)

Quando o usuário clica num `Button` cuja `action.name == "submit_form"`,
o frontend envia uma mensagem do tipo `action`:

```json
{
  "type": "action",
  "action_name": "submit_form",
  "surfaceId": "anamnese-001",
  "dataModel": { "queixa": "Dor torácica há 3 dias" }
}
```

O backend serializa esse payload em texto humano antes de enviar à LLM
(ver `app/agent/prompts.py`).
```

- [ ] **Step 8: Create `docs/decisions/0003-a2ui-v08-subset.md`**

```markdown
# 0003 — Subset A2UI v0.8 com 9 componentes

**Status**: aceito · 2026-04-27

## Contexto

O A2UI v0.8 oficial possui dezenas de componentes (Image, Card, Tabs,
Slider, List dinâmico etc.) e features avançadas (data binding com
JSON pointer aninhado, dataModelUpdate parcial, ações com parâmetros
estruturados). Implementar tudo é projeto de meses, não POC.

## Decisão

Usar um subset com 9 component types: `Column`, `Text`, `TextField`,
`NumberInput`, `Select`, `RadioGroup`, `Checkbox`, `DateTimeInput`,
`Button`. Versão fixada como `"0.8"` no envelope.

Catálogo é fonte única em `backend/app/a2ui/catalog.py` e espelhado
em `frontend/src/a2ui/catalog.tsx`. Os dois precisam estar em sincronia.

## Consequências

**Positivas**

- Cobre 95% de formulários clínicos planos (anamnese, prescrição, exame).
- Schema Pydantic + renderer cabem em <500 linhas cada.
- Adicionar widget = arquivo no front + entrada no catálogo + 1 teste.

**Negativas**

- Espelhar o catálogo em duas linguagens é manual. Possível drift entre
  backend e frontend.
- Sem layouts complexos (Row, Grid). Formulários são empilhados.

## Alternativas consideradas

- **A2UI v0.9 (draft)**: instável, sujeito a mudanças quebradoras
  enquanto especificação está em draft.
- **Schema próprio inspirado em A2UI mas simplificado**: rejeitado —
  defeita o objetivo educativo (aprender A2UI de verdade).
- **Gerar TS types do Pydantic** (datamodel-code-generator): excelente
  para evitar drift, mas adiciona ferramenta extra. Reavaliar quando
  o catálogo crescer.

## Mitigação do drift catálogo backend↔frontend

- Lista canonical de strings em ambos os arquivos.
- Teste no front (`catalog.test.tsx`) garante que cada string do catálogo
  tem componente registrado.
- Code review: PR que mexe num lado deve mexer no outro.
```

- [ ] **Step 9: Run full test suite**

```bash
cd backend && uv run pytest -v
```
Expected: all 13 tests pass (6 prior + 7 schema).

- [ ] **Step 10: Commit**

```bash
git add backend/app/a2ui/ backend/tests/test_a2ui_schema.py docs/a2ui-protocol.md docs/decisions/0003-a2ui-v08-subset.md
git commit -m "feat(backend): A2UI v0.8 subset schema with graph integrity validation"
```

---

## Task 4: Output parser (text vs A2UI discrimination)

**Files:**
- Create: `backend/app/agent/__init__.py`
- Create: `backend/app/agent/output_parser.py`
- Create: `backend/tests/test_output_parser.py`
- Create: `docs/decisions/0005-text-vs-a2ui-discrimination.md`

- [ ] **Step 1: Create `backend/app/agent/__init__.py`** (empty)

- [ ] **Step 2: Write failing tests for output parser**

`backend/tests/test_output_parser.py`:

```python
import pytest
from app.agent.output_parser import parse_llm_output, ParseResult, ParseError


def test_plain_text_returns_text():
    result = parse_llm_output("Olá, posso ajudar?")
    assert isinstance(result, ParseResult)
    assert result.kind == "text"
    assert result.text == "Olá, posso ajudar?"


def test_valid_a2ui_json_returns_a2ui():
    raw = '''{
      "a2ui_version": "0.8",
      "surfaceId": "s1",
      "surfaceUpdate": {"components": [
        {"id": "root", "component": {"Text": {"text": "hi"}}}
      ]},
      "dataModelUpdate": {},
      "beginRendering": {"surfaceId": "s1", "root": "root"}
    }'''
    result = parse_llm_output(raw)
    assert result.kind == "a2ui"
    assert result.payload["a2ui_version"] == "0.8"


def test_a2ui_inside_markdown_fence_is_extracted():
    raw = '''Aqui o formulário:

```json
{
  "a2ui_version": "0.8",
  "surfaceId": "s1",
  "surfaceUpdate": {"components": [
    {"id": "root", "component": {"Text": {"text": "hi"}}}
  ]},
  "dataModelUpdate": {},
  "beginRendering": {"surfaceId": "s1", "root": "root"}
}
```'''
    result = parse_llm_output(raw)
    assert result.kind == "a2ui"


def test_invalid_a2ui_json_raises():
    raw = '{"a2ui_version": "0.8", "surfaceId": "s1", "surfaceUpdate": {"components": []}, "dataModelUpdate": {}, "beginRendering": {"surfaceId": "s1", "root": "ghost"}}'
    with pytest.raises(ParseError) as exc:
        parse_llm_output(raw)
    assert exc.value.raw_output == raw  # raw kept for logging/retry


def test_malformed_json_starting_with_brace_raises():
    raw = '{ "a2ui_version": "0.8", broken'
    with pytest.raises(ParseError):
        parse_llm_output(raw)


def test_text_starting_with_brace_but_not_json_treated_as_text():
    # if there's no a2ui_version key, treat as text
    raw = '{"foo": "bar"}'
    result = parse_llm_output(raw)
    assert result.kind == "text"
    assert result.text == raw
```

- [ ] **Step 3: Create `backend/app/agent/output_parser.py`**

```python
"""Discrimina entre texto livre e payload A2UI vindo da LLM.

Heurística simples (ADR 0005):
- Tenta extrair JSON de um bloco markdown ```json ... ``` se houver.
- Caso contrário tenta parse direto.
- Se parse OK e tem chave "a2ui_version" → é A2UI; valida via Pydantic.
- Se parse OK mas sem "a2ui_version" → é texto.
- Se parse falha → é texto puro.

Em caso de A2UI inválido, levanta ParseError com o output cru anexado
(o backend usa isso para 1 retry com instrução de correção).
"""
import json
import re
from dataclasses import dataclass
from typing import Any, Literal
from pydantic import ValidationError
from app.a2ui.schema import A2UIPayload


@dataclass
class ParseResult:
    kind: Literal["text", "a2ui"]
    text: str | None = None
    payload: dict[str, Any] | None = None


class ParseError(Exception):
    """Levantada quando o JSON parece A2UI mas falha na validação.

    Carrega o output cru para que o caller possa logar e re-promptar.
    """
    def __init__(self, message: str, raw_output: str, validation_error: Exception | None = None):
        super().__init__(message)
        self.raw_output = raw_output
        self.validation_error = validation_error


_FENCE_RE = re.compile(r"```(?:json)?\s*(.+?)\s*```", re.DOTALL)


def _extract_json_candidate(raw: str) -> str | None:
    """Devolve string JSON candidata, ou None se nada parece JSON."""
    stripped = raw.strip()
    fence_match = _FENCE_RE.search(stripped)
    if fence_match:
        return fence_match.group(1).strip()
    if stripped.startswith("{"):
        return stripped
    return None


def parse_llm_output(raw: str) -> ParseResult:
    candidate = _extract_json_candidate(raw)
    if candidate is None:
        return ParseResult(kind="text", text=raw)

    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError as e:
        # Started with `{` (or fenced) but malformed — likely a half-formed
        # A2UI attempt. Surface as ParseError so the agent can retry.
        if candidate.lstrip().startswith("{") and "a2ui_version" in candidate:
            raise ParseError("malformed JSON in candidate A2UI payload", raw, e) from e
        return ParseResult(kind="text", text=raw)

    if not isinstance(parsed, dict) or "a2ui_version" not in parsed:
        return ParseResult(kind="text", text=raw)

    try:
        A2UIPayload.model_validate(parsed)
    except ValidationError as e:
        raise ParseError("A2UI payload failed schema validation", raw, e) from e

    return ParseResult(kind="a2ui", payload=parsed)
```

- [ ] **Step 4: Run tests, confirm all pass**

```bash
cd backend && uv run pytest tests/test_output_parser.py -v
```
Expected: all 6 tests pass.

- [ ] **Step 5: Create `docs/decisions/0005-text-vs-a2ui-discrimination.md`**

```markdown
# 0005 — Discriminação texto vs A2UI no output da LLM

**Status**: aceito · 2026-04-27

## Contexto

A LLM pode responder com texto livre OU com um payload A2UI. O backend
precisa distinguir os dois casos antes de devolver ao frontend.

## Decisão

Heurística simples no `output_parser.py`:

1. Procurar bloco markdown ` ```json ... ``` `; se houver, usar o conteúdo.
2. Se não, e o output começa com `{`, considerar candidato.
3. Tentar `json.loads`.
4. Se parse OK + tem chave `a2ui_version` → validar via Pydantic.
5. Se parse OK mas sem `a2ui_version` → tratar como texto.
6. Se parse falha mas o candidato continha `a2ui_version` → erro
   (LLM estava tentando gerar A2UI e errou); 1 retry.
7. Caso contrário → texto livre.

## Consequências

**Positivas**

- Sem necessidade de ferramentas avançadas (function calling, structured
  output) — funciona em qualquer LLM.
- Robusto a quirks comuns: LLM envolver JSON em markdown, LLM escrever
  texto antes do JSON.

**Negativas**

- Heurístico — pode haver casos de borda (texto livre que comece com `{`
  e tenha `a2ui_version` em prosa). Mitigado pela combinação de checks.
- Sem garantia da LLM emitir A2UI quando deveria — depende do system
  prompt.

## Alternativas consideradas

- **OpenAI function calling / structured output**: a LLM declararia uma
  "function" `render_form` cujos parâmetros são o A2UI. Pró: garantia
  de schema. Contra: vincula a OpenAI/Azure (não funciona em qualquer
  provider). POC tenta ser provider-agnostic via LangChain.
- **Tag XML especial** (`<a2ui>...</a2ui>`): mais explícito, mas A2UI
  oficial é JSON; introduzir tag custom seria divergir do protocolo.
```

- [ ] **Step 6: Run full test suite**

```bash
cd backend && uv run pytest -v
```
Expected: 19 tests pass (6 + 7 + 6).

- [ ] **Step 7: Commit**

```bash
git add backend/app/agent/ backend/tests/test_output_parser.py docs/decisions/0005-text-vs-a2ui-discrimination.md
git commit -m "feat(backend): output parser distinguishing text vs A2UI"
```

---

## Task 5: LangChain agent + system prompt + integration with /chat

**Files:**
- Create: `backend/app/agent/prompts.py`
- Create: `backend/app/agent/graph.py`
- Modify: `backend/app/api/chat.py`
- Modify: `backend/tests/test_chat_api.py`
- Create: `backend/tests/test_agent_graph.py`
- Create: `docs/prompts/system-prompt-v1.md`
- Create: `docs/agent-design.md`
- Create: `docs/decisions/0006-no-streaming-poc.md`
- Create: `docs/decisions/0007-error-as-message-not-modal.md`
- Create: `docs/decisions/0008-langchain-vs-direct-sdk.md`

- [ ] **Step 1: Create `backend/app/agent/prompts.py`**

```python
"""System prompt and few-shots para o agente médico.

A versão atual do prompt é replicada em ``docs/prompts/system-prompt-v1.md``
para versionamento humano. Quando alterar, criar v2.md e atualizar.
"""
from app.a2ui.catalog import ALLOWED_COMPONENT_TYPES

SYSTEM_PROMPT = f"""\
Você é um assistente clínico. O usuário do chat é um MÉDICO em
atendimento ao paciente. Seu papel é apoiá-lo gerando formulários
estruturados quando ele precisar coletar dados (anamnese, prescrição,
solicitação de exames, etc.) e respondendo em texto curto e direto
quando a pergunta for conceitual ou a tarefa não exigir formulário.

# Quando responder em TEXTO

- Perguntas conceituais ("qual a dose máxima de X?", "diferença entre Y e Z").
- Continuação de conversa após formulário ("ok, próximo passo").
- Confirmações curtas, esclarecimentos.

# Quando responder com FORMULÁRIO A2UI

- Médico pede explicitamente: "monta uma anamnese", "ficha de prescrição".
- Médico descreve um cenário onde estruturar dados ajuda: "preciso registrar
  os sintomas do paciente cardiopata".

# Como gerar A2UI

Ao gerar formulário, responda APENAS com um único bloco JSON A2UI v0.8 —
sem texto antes ou depois, sem markdown wrapper. Schema:

```
{{
  "a2ui_version": "0.8",
  "surfaceId": "<slug-único-do-form>",
  "surfaceUpdate": {{
    "components": [
      {{ "id": "<unique>", "component": {{ "<Type>": {{ ...props }} }} }}
    ]
  }},
  "dataModelUpdate": {{ "<field_name>": null_or_default }},
  "beginRendering": {{ "surfaceId": "<mesmo>", "root": "<id-da-Column-raiz>" }}
}}
```

## Component types permitidos ({len(ALLOWED_COMPONENT_TYPES)})

- `Column` — layout vertical. Props: `children: [id]`.
- `Text` — texto. Props: `text: str`, `variant: "body"|"heading"`.
- `TextField` — input texto. Props: `label`, `value: {{path: "/foo"}}`,
  `multiline?: bool`, `required?: bool`, `placeholder?: str`.
- `NumberInput` — Props: `label`, `value: {{path}}`, `min?`, `max?`, `required?`.
- `Select` — Props: `label`, `value: {{path}}`, `options: [{{value, label}}]`, `required?`.
- `RadioGroup` — mesmas props do `Select`.
- `Checkbox` — Props: `label`, `value: {{path}}`, `options?: [...]` (multi-select).
- `DateTimeInput` — Props: `label`, `value: {{path}}`, `enable_date?`, `enable_time?`.
- `Button` — Props: `child: <id-de-Text>`, `action: {{name: "submit_form"}}`.

## Regras estritas

- IDs únicos dentro do form.
- `beginRendering.root` referencia o `Column` que envolve tudo.
- Toda `value: {{path: "/x"}}` deve ter `x` em `dataModelUpdate`.
- Sempre incluir um `Button` final com `action.name == "submit_form"`.
- `dataModelUpdate` é objeto plano (sem aninhamento).

## Quando o médico submete o formulário

Você recebe na próxima mensagem do user algo como:

```
[Form submission] Surface 'anamnese-001':
- queixa_principal: ...
- idade: 58
```

Use isso como contexto para a próxima resposta (texto resumindo / sugerindo
próximo passo, OU outro formulário, conforme apropriado).

## Tom

Profissional, direto, em português brasileiro. Linguagem clínica adequada.
Sem floreios. Sem auto-referência ("como assistente, eu...").
"""


def serialize_action_message(action_payload: dict) -> str:
    """Converte uma submissão de form em prosa para a LLM raciocinar.

    Entrada: ``{"type":"action","action_name":"submit_form","surfaceId":"...","dataModel":{...}}``
    Saída: texto humano linha-a-linha.
    """
    surface_id = action_payload.get("surfaceId", "<unknown>")
    data = action_payload.get("dataModel", {})
    lines = [f"[Form submission] Surface '{surface_id}':"]
    for key, value in data.items():
        lines.append(f"- {key}: {value}")
    return "\n".join(lines)
```

- [ ] **Step 2: Create `backend/app/agent/graph.py`**

```python
"""LangChain wrapper: histórico → ChatOpenAI → output bruto.

Não decide nada sobre A2UI vs texto — só faz a chamada à LLM.
A discriminação é feita em `output_parser.parse_llm_output`.

ADR 0008 explica por que LangChain (não openai-python direto).
"""
import os
from typing import Any
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_openai import ChatOpenAI
from app.agent.prompts import SYSTEM_PROMPT, serialize_action_message
from app.models import Message


def build_chat_model() -> ChatOpenAI:
    """Cria ChatOpenAI lendo env. `base_url` opcional para Azure/gateways."""
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_API_URL") or None,
        temperature=0.2,
    )


def _to_langchain_messages(history: list[Message]) -> list[BaseMessage]:
    """Converte nosso formato interno para o formato LangChain.

    `Message.content` pode ser string ou dict (action). Ações são
    serializadas como prosa via `serialize_action_message`.
    """
    out: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]
    for m in history:
        content = m.content
        if isinstance(content, dict) and content.get("type") == "action":
            content = serialize_action_message(content)
        elif not isinstance(content, str):
            content = str(content)

        if m.role == "user":
            out.append(HumanMessage(content=content))
        elif m.role == "assistant":
            out.append(AIMessage(content=content))
        # role == "system" é skip — já temos o nosso
    return out


def run_agent(history: list[Message], llm: ChatOpenAI | None = None) -> str:
    """Roda uma volta do agente. Retorna o output BRUTO da LLM."""
    chat = llm or build_chat_model()
    messages = _to_langchain_messages(history)
    response = chat.invoke(messages)
    return response.content if isinstance(response.content, str) else str(response.content)
```

- [ ] **Step 3: Write tests for the agent (mocked LLM)**

`backend/tests/test_agent_graph.py`:

```python
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from app.agent.graph import run_agent, _to_langchain_messages
from app.models import Message


class FakeLLM:
    def __init__(self, reply: str):
        self.reply = reply
        self.last_messages = None

    def invoke(self, messages):
        self.last_messages = messages
        return AIMessage(content=self.reply)


def test_run_agent_returns_llm_output():
    fake = FakeLLM("oi doutor")
    history = [Message(role="user", content="bom dia")]
    result = run_agent(history, llm=fake)
    assert result == "oi doutor"


def test_run_agent_includes_system_prompt():
    fake = FakeLLM("ok")
    run_agent([Message(role="user", content="x")], llm=fake)
    assert fake.last_messages[0].type == "system"
    assert "MÉDICO" in fake.last_messages[0].content


def test_action_message_is_serialized_to_prose():
    fake = FakeLLM("ok")
    history = [Message(role="user", content={
        "type": "action",
        "action_name": "submit_form",
        "surfaceId": "anam-1",
        "dataModel": {"queixa": "dor", "idade": 58},
    })]
    run_agent(history, llm=fake)
    user_msg = [m for m in fake.last_messages if m.type == "human"][0]
    assert "anam-1" in user_msg.content
    assert "queixa: dor" in user_msg.content
    assert "idade: 58" in user_msg.content
```

- [ ] **Step 4: Run agent tests**

```bash
cd backend && uv run pytest tests/test_agent_graph.py -v
```
Expected: 3 tests pass.

- [ ] **Step 5: Update `backend/app/api/chat.py` to use the agent**

Replace the entire file:

```python
import logging
from fastapi import APIRouter, Depends
from app.models import (
    A2UIResponse,
    ChatRequest,
    ChatResponse,
    Message,
    TextResponse,
)
from app.sessions.store import InMemorySessionStore
from app.agent.graph import run_agent, build_chat_model
from app.agent.output_parser import ParseError, parse_llm_output

logger = logging.getLogger(__name__)
router = APIRouter()
_store = InMemorySessionStore()


def get_store() -> InMemorySessionStore:
    return _store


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
        retry_raw = run_agent(retry_history)
        return _process_llm_output(retry_history, retry_raw, retried=True)


@router.post("/chat", response_model=ChatResponse)
def post_chat(req: ChatRequest, store: InMemorySessionStore = Depends(get_store)) -> ChatResponse:
    store.append(req.session_id, req.message)
    history = store.get(req.session_id)

    try:
        raw = run_agent(history)
    except Exception as e:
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


@router.get("/debug/sessions/{session_id}")
def get_debug_session(session_id: str, store: InMemorySessionStore = Depends(get_store)):
    return [m.model_dump() for m in store.get(session_id)]
```

- [ ] **Step 6: Update `backend/tests/test_chat_api.py` to mock the LLM**

Replace the file:

```python
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import create_app


@pytest.fixture
def client():
    return TestClient(create_app())


@pytest.fixture
def mock_llm_text():
    with patch("app.api.chat.run_agent", return_value="Olá doutor."):
        yield


@pytest.fixture
def mock_llm_a2ui():
    payload = '{"a2ui_version":"0.8","surfaceId":"s","surfaceUpdate":{"components":[{"id":"r","component":{"Text":{"text":"hi"}}}]},"dataModelUpdate":{},"beginRendering":{"surfaceId":"s","root":"r"}}'
    with patch("app.api.chat.run_agent", return_value=payload):
        yield


def test_post_chat_text_response(client, mock_llm_text):
    resp = client.post("/chat", json={
        "session_id": "s1",
        "message": {"role": "user", "content": "oi"},
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["response"]["type"] == "text"
    assert body["response"]["content"] == "Olá doutor."


def test_post_chat_a2ui_response(client, mock_llm_a2ui):
    resp = client.post("/chat", json={
        "session_id": "s2",
        "message": {"role": "user", "content": "monta um form"},
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["response"]["type"] == "a2ui"
    assert body["response"]["payload"]["a2ui_version"] == "0.8"


def test_history_persists(client, mock_llm_text):
    client.post("/chat", json={"session_id": "s3", "message": {"role": "user", "content": "primeira"}})
    client.post("/chat", json={"session_id": "s3", "message": {"role": "user", "content": "segunda"}})
    history = client.get("/debug/sessions/s3").json()
    user_msgs = [m for m in history if m["role"] == "user"]
    assert len(user_msgs) == 2


def test_unknown_session_creates_new(client, mock_llm_text):
    resp = client.post("/chat", json={
        "session_id": "brand-new",
        "message": {"role": "user", "content": "oi"},
    })
    assert resp.status_code == 200


def test_llm_failure_returns_friendly_text(client):
    with patch("app.api.chat.run_agent", side_effect=Exception("boom")):
        resp = client.post("/chat", json={
            "session_id": "s4",
            "message": {"role": "user", "content": "oi"},
        })
    assert resp.status_code == 200
    assert resp.json()["response"]["type"] == "text"
    assert "instabilidade" in resp.json()["response"]["content"]
```

- [ ] **Step 7: Run full test suite**

```bash
cd backend && uv run pytest -v
```
Expected: 22 tests pass.

- [ ] **Step 8: Create `docs/prompts/system-prompt-v1.md`**

```markdown
# System prompt v1 — 2026-04-27

Cópia humana do prompt vivo em `backend/app/agent/prompts.py`.
Ao alterar, criar v2.md.

## Diff vs v0

- v1 é a primeira versão.

## Decisões de design

- **Linguagem em português, tom direto**: usuário-alvo é médico
  brasileiro. Sem floreios.
- **Persona não-evidenciada**: instruído a não dizer "como assistente,
  eu...". Médicos preferem respostas funcionais.
- **Quando texto vs form**: regras explícitas para evitar a LLM gerar
  form quando uma resposta de texto resolve.
- **Schema A2UI inline**: o prompt inclui o schema completo do subset
  para reduzir alucinação de campos. Custo: prompt maior (~600 tokens).
- **Submissão de form serializada como prosa**: a LLM raciocina melhor
  sobre "queixa: dor torácica" do que sobre `{"queixa":"dor torácica"}`.

## A copiar para v2 quando iterar

- [ ] Adicionar 2 few-shots (uma anamnese boa, uma prescrição boa).
- [ ] Adicionar regra "se médico mencionar paciente <X anos, considere ..."
      conforme casos surgirem em testes manuais.
```

- [ ] **Step 9: Create `docs/agent-design.md`**

```markdown
# Agent design

## Anatomia

```
Histórico (Message[]) ─► _to_langchain_messages ─► [System, Human, AI, ...]
                                                            │
                                                            ▼
                                                       ChatOpenAI
                                                            │
                                                       (string output)
                                                            │
                                                            ▼
                                                  parse_llm_output
                                                            │
                                                ┌───────────┼───────────┐
                                              text         a2ui      ParseError
                                                            │           │
                                                            ▼           ▼
                                                        validar      retry x1
```

## System prompt

Vive em `backend/app/agent/prompts.py:SYSTEM_PROMPT`. Versionado em
`docs/prompts/system-prompt-vN.md` para rastrear mudanças com motivação.

Princípios:

- **Regras de quando-usar-texto vs quando-gerar-form** explícitas.
- **Schema A2UI inline** para reduzir alucinação. Custa tokens; cabe.
- **Sem texto antes/depois do JSON**: a LLM tende a comentar a
  resposta ("Aqui está o formulário:"). Instruir explicitamente.
- **Action de submit serializada em prosa**: ver
  `serialize_action_message` em `prompts.py`.

## Tuning tips

- Se a LLM gera JSON com markdown wrapper apesar da instrução: o
  output_parser já trata. Se incomodar, reforçar a regra no prompt.
- Se a LLM responde texto quando deveria form: adicionar few-shot
  do caso problemático (próxima versão do prompt).
- Se a LLM esquece o `Button submit`: regra estrita no prompt está
  lá; reforçar com few-shot.
- Iterar sobre `OPENAI_MODEL=gpt-4o-mini` enquanto tuning, voltar para
  `gpt-4o` para demos.

## Não-objetivos

- **Tools/function calling**: o agente não chama ferramentas externas.
  Toda a interação é texto+form.
- **RAG**: sem base de conhecimento médica conectada. POC.
- **Streaming**: ver ADR 0006.
```

- [ ] **Step 10: Create `docs/decisions/0006-no-streaming-poc.md`**

```markdown
# 0006 — Sem streaming no POC (request/response síncrono)

**Status**: aceito · 2026-04-27

## Contexto

LLMs modernas suportam streaming (SSE / WebSocket) de tokens conforme
geram, melhorando UX percebida. Implementar streaming exige:
endpoint SSE no backend, parser incremental no frontend, e renderer
A2UI capaz de consumir um payload parcial.

## Decisão

Request/response síncrono. Cliente espera o output completo da LLM.

## Consequências

**Positivas**

- Backend e frontend triviais.
- A2UI é validável só quando completo — alinhado com modo síncrono.
- Sem complexidade de buffering / partial JSON parsing no front.

**Negativas**

- UX percebida pior em respostas longas (sem feedback de progresso).
- Demo fica menos "showy" comparado a chats com streaming.

## Alternativas consideradas

- **Streaming SSE**: descartado por escopo. Reavaliar pós-POC se
  produto evoluir.
- **Streaming só para texto, batch para A2UI**: meio-termo razoável,
  mas duplica caminhos. Volta na lista pós-POC.
```

- [ ] **Step 11: Create `docs/decisions/0007-error-as-message-not-modal.md`**

```markdown
# 0007 — Erros viram bolhas de chat, não modais ou toasts

**Status**: aceito · 2026-04-27

## Contexto

Quando algo falha (LLM caiu, JSON inválido, timeout), há várias formas
de comunicar ao usuário: modal bloqueante, toast notification, banner
no topo da página, ou mensagem inline na conversa.

## Decisão

Erros viram **mensagens da própria conversa** (do "assistente"), no mesmo
fluxo visual de qualquer outra resposta. Frontend recebe e renderiza
como uma `MessageBubble` comum (com talvez cor diferente para `is_error`).

HTTP **sempre 200** quando o problema é de domínio (LLM falhou ou JSON
quebrado). 4xx/5xx só para falhas de transporte/auth/sistema.

## Consequências

**Positivas**

- Mantém contexto: o médico vê histórico + erro + pode reformular sem
  perder lugar.
- Modal interrompe; chat não.
- Cliente trata um único shape (`{type, content}`).

**Negativas**

- Erros de transporte (rede caiu) ainda precisam de UX separada
  (botão "tentar de novo" inline na bolha do user).

## Alternativas consideradas

- **Modal**: rejeitado por interromper fluxo conversacional.
- **Toast**: rejeitado porque some — médico pode não ver e ficar
  esperando resposta.
- **HTTP 5xx em erros de domínio**: rejeitado porque cliente teria
  que codar ramificações para "200 mas o conteúdo é erro" vs "5xx";
  unificar é mais simples.
```

- [ ] **Step 12: Create `docs/decisions/0008-langchain-vs-direct-sdk.md`**

```markdown
# 0008 — LangChain em vez de openai-python direto

**Status**: aceito · 2026-04-27

## Contexto

Para chamar a OpenAI temos duas escolhas no Python: o SDK oficial
`openai` ou um framework de orquestração como `langchain`.

## Decisão

`langchain-openai` (`ChatOpenAI`).

## Consequências

**Positivas**

- Abstração de mensagens (`SystemMessage`, `HumanMessage`,
  `AIMessage`) já idiomática para o que precisamos.
- Trocar provider (Anthropic, Gemini) = trocar uma linha; o resto
  do `graph.py` permanece.
- Caminho natural para adicionar tools/function-calling/RAG depois,
  caso o POC evolua.
- Comunidade grande, docs e exemplos abundantes — bom para aprendizado.

**Negativas**

- Mais uma camada de abstração, mais peso na install.
- LangChain mexe sua API com frequência (v0.x → v0.x). Lock em
  `^0.3` para o POC.

## Alternativas consideradas

- **`openai` puro**: zero abstração extra, mas teríamos que escrever
  conversão de mensagens, gerência de exceptions, suporte a base_url
  para Azure manualmente. Sem ganho real para um POC pequeno.
- **LlamaIndex**: focado em RAG; overkill aqui.
- **Vercel AI SDK no backend Python**: existe portage parcial, ainda
  imaturo em Python (forte em TS).
```

- [ ] **Step 13: (manual) End-to-end smoke with real OpenAI**

Skip if no `OPENAI_API_KEY`. Otherwise:
```bash
cd backend && cp .env.example .env  # paste your key
uv run uvicorn app.main:app --port 8000
```
In another terminal:
```bash
curl -s -X POST http://localhost:8000/chat -H 'Content-Type: application/json' \
  -d '{"session_id":"s1","message":{"role":"user","content":"olá"}}' | jq
curl -s -X POST http://localhost:8000/chat -H 'Content-Type: application/json' \
  -d '{"session_id":"s1","message":{"role":"user","content":"monta uma anamnese cardiológica simples"}}' | jq
```
Expected: first returns text; second returns `type:"a2ui"` with a populated payload. Stop the server. If second comes back as text, iterate the prompt — leave a note in `docs/prompts/system-prompt-v1.md`.

- [ ] **Step 14: Commit**

```bash
git add backend/ docs/agent-design.md docs/prompts/ docs/decisions/0006-no-streaming-poc.md docs/decisions/0007-error-as-message-not-modal.md docs/decisions/0008-langchain-vs-direct-sdk.md
git commit -m "feat(backend): wire LangChain agent into /chat with retry on invalid A2UI"
```

---

## Task 6: Frontend skeleton — Vite + Tailwind + shadcn

**Files:**
- Create (via tooling): `frontend/package.json`, `frontend/vite.config.ts`, `frontend/tailwind.config.ts`, `frontend/postcss.config.js`, `frontend/tsconfig.json`, `frontend/components.json`, `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/index.css`, `frontend/src/lib/utils.ts`, `frontend/src/components/ui/*` (gerados pelo shadcn)

- [ ] **Step 1: Scaffold Vite + React + TS**

```bash
cd /Users/mateus/projects/poc-richform
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
```
Expected: project created, dev server runnable.

- [ ] **Step 2: Install Tailwind v4 + dependencies**

```bash
cd frontend
npm install -D tailwindcss@4 @tailwindcss/vite postcss autoprefixer
npm install clsx tailwind-merge lucide-react
npm install -D @types/node
```

- [ ] **Step 3: Configure Vite for Tailwind v4**

Replace `frontend/vite.config.ts`:

```typescript
import path from 'node:path'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
})
```

- [ ] **Step 4: Update `frontend/tsconfig.json` to include path alias**

Open `frontend/tsconfig.json` and ensure `compilerOptions` contains:

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "useDefineForClassFields": true,
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "moduleDetection": "force",
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "baseUrl": ".",
    "paths": { "@/*": ["./src/*"] }
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

Also update `frontend/tsconfig.node.json` if it has `compilerOptions.allowSyntheticDefaultImports` missing — leave defaults from Vite scaffold otherwise.

- [ ] **Step 5: Replace `frontend/src/index.css`**

```css
@import "tailwindcss";

@layer base {
  :root {
    --background: 0 0% 100%;
    --foreground: 222.2 84% 4.9%;
    --card: 0 0% 100%;
    --card-foreground: 222.2 84% 4.9%;
    --primary: 222.2 47.4% 11.2%;
    --primary-foreground: 210 40% 98%;
    --secondary: 210 40% 96.1%;
    --secondary-foreground: 222.2 47.4% 11.2%;
    --muted: 210 40% 96.1%;
    --muted-foreground: 215.4 16.3% 46.9%;
    --accent: 210 40% 96.1%;
    --accent-foreground: 222.2 47.4% 11.2%;
    --destructive: 0 84.2% 60.2%;
    --destructive-foreground: 210 40% 98%;
    --border: 214.3 31.8% 91.4%;
    --input: 214.3 31.8% 91.4%;
    --ring: 222.2 84% 4.9%;
    --radius: 0.5rem;
  }
  body {
    @apply bg-white text-slate-900;
  }
}
```

- [ ] **Step 6: Create `frontend/src/lib/utils.ts`**

```typescript
import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}
```

- [ ] **Step 7: Initialize shadcn**

```bash
cd frontend
npx shadcn@latest init -d
```

Accept defaults. This creates `components.json` and updates `src/index.css` if needed. Then add the components we'll need:

```bash
npx shadcn@latest add button input textarea select radio-group checkbox label card
```
Expected: files appear under `src/components/ui/`.

For DatePicker, shadcn provides it via composition (`Popover` + `Calendar`):

```bash
npx shadcn@latest add popover calendar
npm install date-fns react-day-picker
```

- [ ] **Step 8: Replace `frontend/src/App.tsx` with a placeholder**

```tsx
import './App.css'

export default function App() {
  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center">
      <div className="text-center">
        <h1 className="text-2xl font-semibold">POC Richform</h1>
        <p className="text-slate-600 mt-2">Frontend scaffold OK. Próximo: ChatPage.</p>
      </div>
    </div>
  )
}
```

- [ ] **Step 9: Replace `frontend/src/main.tsx`**

```tsx
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
```

- [ ] **Step 10: Run dev server and verify in browser**

```bash
cd frontend && npm run dev
```
Open `http://localhost:5173`. Expected: white page with "POC Richform" heading, Tailwind clearly applied (slate background). Stop server.

- [ ] **Step 11: Install vitest and testing-library**

```bash
cd frontend
npm install -D vitest @testing-library/react @testing-library/jest-dom @testing-library/user-event jsdom
```

- [ ] **Step 12: Configure vitest in `frontend/vite.config.ts`**

Add `test` block. Replace the file:

```typescript
/// <reference types="vitest" />
import path from 'node:path'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test-setup.ts'],
  },
})
```

- [ ] **Step 13: Create `frontend/src/test-setup.ts`**

```typescript
import '@testing-library/jest-dom/vitest'
```

- [ ] **Step 14: Add scripts to `frontend/package.json`**

In `package.json` `scripts`, ensure:

```json
{
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview",
    "test": "vitest"
  }
}
```

- [ ] **Step 15: Smoke test that vitest runs**

`frontend/src/sanity.test.ts`:

```typescript
import { describe, expect, it } from 'vitest'

describe('sanity', () => {
  it('runs', () => {
    expect(1 + 1).toBe(2)
  })
})
```

```bash
cd frontend && npm test -- --run
```
Expected: 1 test passes.

- [ ] **Step 16: Delete `frontend/src/sanity.test.ts`** (was just smoke)

```bash
rm frontend/src/sanity.test.ts
```

- [ ] **Step 17: Create `frontend/README.md`**

```markdown
# Frontend — POC Richform

React + Vite + TypeScript + Tailwind 4 + shadcn-ui.

## Rodar

```bash
cp .env.example .env  # ajuste VITE_API_URL se backend não estiver em :8000
npm install
npm run dev
# abre http://localhost:5173
```

## Estrutura

- `src/main.tsx`, `src/App.tsx` — bootstrap.
- `src/chat/` — UI do chat (ChatPage, MessageBubble, useChat).
- `src/a2ui/` — biblioteca interna A2UI: types, Renderer, FormState, catalog, widgets.
- `src/components/ui/` — primitivos shadcn (gerados).
- `src/api/client.ts` — cliente HTTP do backend.
- `src/lib/utils.ts` — utilitários (cn).

## Variáveis de ambiente

- `VITE_API_URL` — URL do backend. Default `http://localhost:8000`.

## Testes

```bash
npm test            # vitest watch
npm test -- --run   # vitest one-shot
```
```

- [ ] **Step 18: Commit**

```bash
git add frontend/ -- ':!frontend/node_modules'
git commit -m "chore(frontend): bootstrap Vite + React + Tailwind + shadcn + vitest"
```

---

## Task 7: Chat UI (text-only) — ChatPage, MessageBubble, useChat, API client

**Files:**
- Create: `frontend/src/api/client.ts`
- Create: `frontend/src/chat/useChat.ts`
- Create: `frontend/src/chat/MessageBubble.tsx`
- Create: `frontend/src/chat/ChatPage.tsx`
- Modify: `frontend/src/App.tsx`
- Create: `frontend/src/chat/MessageBubble.test.tsx`

- [ ] **Step 1: Create `frontend/src/api/client.ts`**

```typescript
const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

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
  return res.json()
}
```

- [ ] **Step 2: Create `frontend/src/chat/useChat.ts`**

```typescript
import { useCallback, useEffect, useRef, useState } from 'react'
import { postChat, type ChatMessageContent, type ChatResponse } from '@/api/client'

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
      const res: ChatResponse = await postChat(sessionIdRef.current, { role: 'user', content })
      // mark user message as sent
      setMessages(prev => prev.map((m, i) => (i === prev.length - 1 && m.kind === 'text' ? { ...m, status: 'sent' as const } : m)))
      // push assistant response
      if (res.response.type === 'text') {
        setMessages(prev => [...prev, { kind: 'text', role: 'assistant', content: res.response.content }])
      } else {
        setMessages(prev => [...prev, { kind: 'a2ui', role: 'assistant', payload: res.response.payload }])
      }
    } catch (err) {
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
```

- [ ] **Step 3: Create `frontend/src/chat/MessageBubble.tsx`**

```tsx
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
```

- [ ] **Step 4: Create `frontend/src/chat/ChatPage.tsx`**

```tsx
import { useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { useChat } from './useChat'
import { MessageBubble } from './MessageBubble'

export function ChatPage() {
  const { messages, send, retryLast, isSending } = useChat()
  const [draft, setDraft] = useState('')

  const onSubmit = (e: FormEvent) => {
    e.preventDefault()
    const text = draft.trim()
    if (!text || isSending) return
    setDraft('')
    void send(text)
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
            key={i}
            message={m}
            onRetry={i === messages.length - 1 ? retryLast : undefined}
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
          value={draft}
          onChange={e => setDraft(e.target.value)}
          placeholder="Digite sua pergunta..."
          rows={2}
          className="resize-none"
          onKeyDown={e => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              onSubmit(e)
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
```

- [ ] **Step 5: Replace `frontend/src/App.tsx`**

```tsx
import { ChatPage } from './chat/ChatPage'

export default function App() {
  return <ChatPage />
}
```

- [ ] **Step 6: Test MessageBubble rendering**

`frontend/src/chat/MessageBubble.test.tsx`:

```tsx
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { MessageBubble } from './MessageBubble'

describe('MessageBubble', () => {
  it('renders user text', () => {
    render(<MessageBubble message={{ kind: 'text', role: 'user', content: 'olá' }} />)
    expect(screen.getByText('olá')).toBeInTheDocument()
  })

  it('renders assistant text', () => {
    render(<MessageBubble message={{ kind: 'text', role: 'assistant', content: 'oi doutor' }} />)
    expect(screen.getByText('oi doutor')).toBeInTheDocument()
  })

  it('shows retry button on error', async () => {
    const onRetry = vi.fn()
    render(<MessageBubble message={{ kind: 'text', role: 'user', content: 'falha', status: 'error' }} onRetry={onRetry} />)
    const btn = screen.getByRole('button', { name: /tentar de novo/i })
    await userEvent.click(btn)
    expect(onRetry).toHaveBeenCalledOnce()
  })

  it('renders A2UI placeholder for now', () => {
    render(<MessageBubble message={{ kind: 'a2ui', role: 'assistant', payload: {} }} />)
    expect(screen.getByText(/A2UI form/)).toBeInTheDocument()
  })
})
```

- [ ] **Step 7: Run frontend tests**

```bash
cd frontend && npm test -- --run
```
Expected: 4 tests pass.

- [ ] **Step 8: Manual end-to-end smoke (text only)**

In one terminal:
```bash
cd backend && uv run uvicorn app.main:app --reload --port 8000
```
In another:
```bash
cd frontend && npm run dev
```
Open `http://localhost:5173`. Type "olá", press Enter. Expected: user message in dark bubble on right, assistant text reply on left. Type "monta uma anamnese cardiológica simples". Expected: assistant returns either text or A2UI placeholder ("[A2UI form — renderer not yet wired]"). Either is OK at this stage.

- [ ] **Step 9: Commit**

```bash
git add frontend/src/api/ frontend/src/chat/ frontend/src/App.tsx
git commit -m "feat(frontend): chat UI with text round-trip and error retry"
```

---

## Task 8: A2UI core — types, Renderer, FormState, catalog skeleton

**Files:**
- Create: `frontend/src/a2ui/types.ts`
- Create: `frontend/src/a2ui/FormState.ts`
- Create: `frontend/src/a2ui/catalog.tsx`
- Create: `frontend/src/a2ui/Renderer.tsx`
- Create: `frontend/src/a2ui/FormState.test.ts`
- Create: `frontend/src/a2ui/Renderer.test.tsx`
- Create: `docs/decisions/0002-custom-renderer-vs-sdk.md`

- [ ] **Step 1: Create `frontend/src/a2ui/types.ts`**

```typescript
/**
 * TypeScript types espelhando o schema Pydantic em
 * `backend/app/a2ui/schema.py`. Manter sincronizado.
 */

export const ALLOWED_COMPONENT_TYPES = [
  'Column',
  'Text',
  'TextField',
  'NumberInput',
  'Select',
  'RadioGroup',
  'Checkbox',
  'DateTimeInput',
  'Button',
] as const

export type ComponentType = (typeof ALLOWED_COMPONENT_TYPES)[number]

export type ValuePath = { path: string }
export type Option = { value: string; label: string }

export type ColumnProps = { children: string[] }
export type TextProps = { text: string; variant?: 'body' | 'heading' }
export type TextFieldProps = {
  label: string
  value: ValuePath
  multiline?: boolean
  required?: boolean
  placeholder?: string
}
export type NumberInputProps = {
  label: string
  value: ValuePath
  min?: number
  max?: number
  required?: boolean
}
export type SelectProps = {
  label: string
  value: ValuePath
  options: Option[]
  required?: boolean
}
export type RadioGroupProps = SelectProps
export type CheckboxProps = {
  label: string
  value: ValuePath
  options?: Option[]
  required?: boolean
}
export type DateTimeInputProps = {
  label: string
  value: ValuePath
  enable_date?: boolean
  enable_time?: boolean
}
export type ButtonProps = { child: string; action: { name: string } }

export type ComponentProps =
  | { Column: ColumnProps }
  | { Text: TextProps }
  | { TextField: TextFieldProps }
  | { NumberInput: NumberInputProps }
  | { Select: SelectProps }
  | { RadioGroup: RadioGroupProps }
  | { Checkbox: CheckboxProps }
  | { DateTimeInput: DateTimeInputProps }
  | { Button: ButtonProps }

export type Component = {
  id: string
  component: ComponentProps
}

export type SurfaceUpdate = { components: Component[] }
export type BeginRendering = { surfaceId: string; root: string }
export type DataModel = Record<string, unknown>

export type A2UIPayload = {
  a2ui_version: '0.8'
  surfaceId: string
  surfaceUpdate: SurfaceUpdate
  dataModelUpdate: DataModel
  beginRendering: BeginRendering
}
```

- [ ] **Step 2: Write failing tests for FormState**

`frontend/src/a2ui/FormState.test.ts`:

```typescript
import { describe, expect, it } from 'vitest'
import { createFormState } from './FormState'

describe('FormState', () => {
  it('initializes with the dataModelUpdate', () => {
    const fs = createFormState({ queixa: '', idade: null })
    expect(fs.get('/queixa')).toBe('')
    expect(fs.get('/idade')).toBe(null)
  })

  it('updates a value by path', () => {
    const fs = createFormState({ queixa: '' })
    fs.set('/queixa', 'dor torácica')
    expect(fs.get('/queixa')).toBe('dor torácica')
  })

  it('snapshot returns the entire data model', () => {
    const fs = createFormState({ a: 1, b: 2 })
    fs.set('/a', 10)
    expect(fs.snapshot()).toEqual({ a: 10, b: 2 })
  })

  it('validates required fields', () => {
    const fs = createFormState({ queixa: '', idade: null })
    expect(fs.validateRequired(['/queixa', '/idade'])).toEqual(['/queixa', '/idade'])
    fs.set('/queixa', 'dor')
    fs.set('/idade', 50)
    expect(fs.validateRequired(['/queixa', '/idade'])).toEqual([])
  })

  it('subscribes to changes', () => {
    const fs = createFormState({ a: 0 })
    let count = 0
    fs.subscribe(() => count++)
    fs.set('/a', 1)
    fs.set('/a', 2)
    expect(count).toBe(2)
  })

  it('treats empty arrays and empty strings as missing for required', () => {
    const fs = createFormState({ a: '', b: [] })
    expect(fs.validateRequired(['/a', '/b'])).toEqual(['/a', '/b'])
  })
})
```

- [ ] **Step 3: Create `frontend/src/a2ui/FormState.ts`**

```typescript
import { useEffect, useState } from 'react'
import type { DataModel } from './types'

/**
 * State holder para os valores dos inputs de um surface A2UI.
 *
 * Por que não react-hook-form: a lógica é pequena (~50 linhas) e isolada
 * desse módulo. Adicionar uma lib externa para um form que vive segundos
 * é overkill no POC. Quando o catálogo crescer, reavaliar.
 */
export type FormState = {
  get: (path: string) => unknown
  set: (path: string, value: unknown) => void
  snapshot: () => DataModel
  subscribe: (listener: () => void) => () => void
  validateRequired: (paths: string[]) => string[] // returns missing paths
}

function pathToKey(path: string): string {
  // path is "/foo" → key is "foo". JSON pointer flat (POC restriction).
  if (!path.startsWith('/')) throw new Error(`invalid path: ${path}`)
  return path.slice(1)
}

function isMissing(value: unknown): boolean {
  if (value === null || value === undefined) return true
  if (typeof value === 'string' && value.trim() === '') return true
  if (Array.isArray(value) && value.length === 0) return true
  return false
}

export function createFormState(initial: DataModel): FormState {
  let data: DataModel = { ...initial }
  const listeners = new Set<() => void>()

  return {
    get: (path) => data[pathToKey(path)],
    set: (path, value) => {
      data = { ...data, [pathToKey(path)]: value }
      listeners.forEach(l => l())
    },
    snapshot: () => ({ ...data }),
    subscribe: (listener) => {
      listeners.add(listener)
      return () => { listeners.delete(listener) }
    },
    validateRequired: (paths) => paths.filter(p => isMissing(data[pathToKey(p)])),
  }
}

/** Hook que re-renderiza quando o FormState muda. */
export function useFormStateValue(formState: FormState, path: string): [unknown, (v: unknown) => void] {
  const [, force] = useState(0)
  useEffect(() => formState.subscribe(() => force(x => x + 1)), [formState])
  return [formState.get(path), (v) => formState.set(path, v)]
}
```

- [ ] **Step 4: Run FormState tests**

```bash
cd frontend && npm test -- --run FormState
```
Expected: 6 tests pass.

- [ ] **Step 5: Create `frontend/src/a2ui/catalog.tsx` (empty for now)**

```tsx
import type { Component } from './types'
import type { FormState } from './FormState'

export type WidgetProps<P = unknown> = {
  id: string
  props: P
  formState: FormState
  resolveChild: (id: string) => React.ReactNode
  onAction: (actionName: string) => void
}

export type WidgetComponent = React.ComponentType<WidgetProps<any>>

/**
 * Catálogo único: mapeia tipo de componente A2UI → componente React.
 *
 * Boundary de segurança: o renderer SÓ renderiza tipos presentes aqui.
 * Tipos desconhecidos viram placeholder vermelho (não quebram a UI).
 *
 * Manter em sincronia com `backend/app/a2ui/catalog.py`.
 */
export const CATALOG: Record<string, WidgetComponent> = {
  // populated in Task 9
}

export function getWidget(component: Component): WidgetComponent | null {
  const type = Object.keys(component.component)[0]
  return CATALOG[type] ?? null
}

export function getComponentTypeName(component: Component): string {
  return Object.keys(component.component)[0]
}

export function getComponentProps(component: Component): unknown {
  const type = Object.keys(component.component)[0]
  return (component.component as Record<string, unknown>)[type]
}
```

- [ ] **Step 6: Write failing tests for Renderer**

`frontend/src/a2ui/Renderer.test.tsx`:

```tsx
import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { Renderer } from './Renderer'
import type { A2UIPayload } from './types'

const minimalPayload: A2UIPayload = {
  a2ui_version: '0.8',
  surfaceId: 's',
  surfaceUpdate: {
    components: [
      { id: 'root', component: { Column: { children: ['child'] } } },
      { id: 'child', component: { Text: { text: 'hello world' } } },
    ],
  },
  dataModelUpdate: {},
  beginRendering: { surfaceId: 's', root: 'root' },
}

describe('Renderer', () => {
  it('renders unknown component as placeholder when catalog is empty', () => {
    render(<Renderer payload={minimalPayload} onSubmit={() => {}} />)
    // catalog has no widgets yet → both root and child show placeholder
    const placeholders = screen.getAllByText(/não suportado/i)
    expect(placeholders.length).toBeGreaterThanOrEqual(1)
  })

  it('handles missing root gracefully', () => {
    const bad: A2UIPayload = { ...minimalPayload, beginRendering: { surfaceId: 's', root: 'ghost' } }
    render(<Renderer payload={bad} onSubmit={() => {}} />)
    expect(screen.getByText(/root/i)).toBeInTheDocument()
  })

  it('limits recursion depth to avoid runaway cycles', () => {
    const cyclic: A2UIPayload = {
      a2ui_version: '0.8',
      surfaceId: 'c',
      surfaceUpdate: {
        components: [
          { id: 'a', component: { Column: { children: ['b'] } } },
          { id: 'b', component: { Column: { children: ['a'] } } },
        ],
      },
      dataModelUpdate: {},
      beginRendering: { surfaceId: 'c', root: 'a' },
    }
    // should render without throwing
    render(<Renderer payload={cyclic} onSubmit={() => {}} />)
  })
})
```

- [ ] **Step 7: Create `frontend/src/a2ui/Renderer.tsx`**

```tsx
import { useMemo } from 'react'
import type { A2UIPayload, Component } from './types'
import { createFormState, type FormState } from './FormState'
import { CATALOG, getComponentTypeName, getComponentProps } from './catalog'

const MAX_DEPTH = 16

type Props = {
  payload: A2UIPayload
  onSubmit: (actionName: string, dataModel: Record<string, unknown>) => void
}

export function Renderer({ payload, onSubmit }: Props) {
  const formState = useMemo(
    () => createFormState(payload.dataModelUpdate),
    [payload.surfaceId],
  )

  const componentsById = useMemo(() => {
    const map = new Map<string, Component>()
    for (const c of payload.surfaceUpdate.components) map.set(c.id, c)
    return map
  }, [payload])

  const root = componentsById.get(payload.beginRendering.root)
  if (!root) {
    return <PlaceholderError text={`root '${payload.beginRendering.root}' not found`} />
  }

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <RenderNode
        id={payload.beginRendering.root}
        componentsById={componentsById}
        formState={formState}
        onAction={(name) => onSubmit(name, formState.snapshot())}
        depth={0}
      />
    </div>
  )
}

type NodeProps = {
  id: string
  componentsById: Map<string, Component>
  formState: FormState
  onAction: (name: string) => void
  depth: number
}

function RenderNode({ id, componentsById, formState, onAction, depth }: NodeProps) {
  if (depth > MAX_DEPTH) {
    return <PlaceholderError text={`max depth exceeded at ${id}`} />
  }
  const component = componentsById.get(id)
  if (!component) return <PlaceholderError text={`component '${id}' not found`} />

  const typeName = getComponentTypeName(component)
  const Widget = CATALOG[typeName]
  const props = getComponentProps(component)

  if (!Widget) {
    return (
      <div className="rounded border border-red-300 bg-red-50 px-2 py-1 text-xs text-red-800">
        [componente "{typeName}" não suportado nesta versão (id: {id})]
      </div>
    )
  }

  return (
    <Widget
      id={id}
      props={props}
      formState={formState}
      resolveChild={(childId) => (
        <RenderNode
          id={childId}
          componentsById={componentsById}
          formState={formState}
          onAction={onAction}
          depth={depth + 1}
        />
      )}
      onAction={onAction}
    />
  )
}

function PlaceholderError({ text }: { text: string }) {
  return (
    <div className="rounded border border-red-300 bg-red-50 px-2 py-1 text-xs text-red-800">
      [Renderer error: {text}]
    </div>
  )
}
```

- [ ] **Step 8: Run Renderer tests**

```bash
cd frontend && npm test -- --run Renderer
```
Expected: 3 tests pass.

- [ ] **Step 9: Wire Renderer into MessageBubble**

Replace `frontend/src/chat/MessageBubble.tsx`:

```tsx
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
```

- [ ] **Step 10: Wire onFormSubmit through ChatPage and useChat**

Update `frontend/src/chat/ChatPage.tsx` — only the `messages.map` block:

Find:
```tsx
        {messages.map((m, i) => (
          <MessageBubble
            key={i}
            message={m}
            onRetry={i === messages.length - 1 ? retryLast : undefined}
          />
        ))}
```

Replace with:
```tsx
        {messages.map((m, i) => (
          <MessageBubble
            key={i}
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
```

- [ ] **Step 11: Update existing MessageBubble test** — it still passes because the placeholder text test was loose. Verify:

```bash
cd frontend && npm test -- --run MessageBubble
```
Expected: 4 tests pass. If the A2UI placeholder test is too strict, replace it with:

```tsx
  it('renders A2UI placeholder when catalog is empty', () => {
    const payload = {
      a2ui_version: '0.8',
      surfaceId: 'x',
      surfaceUpdate: { components: [{ id: 'r', component: { Text: { text: 'hi' } } }] },
      dataModelUpdate: {},
      beginRendering: { surfaceId: 'x', root: 'r' },
    }
    render(<MessageBubble message={{ kind: 'a2ui', role: 'assistant', payload }} />)
    expect(screen.getByText(/não suportado/i)).toBeInTheDocument()
  })
```

- [ ] **Step 12: Create `docs/decisions/0002-custom-renderer-vs-sdk.md`**

```markdown
# 0002 — Renderer A2UI próprio em vez da SDK oficial Google

**Status**: aceito · 2026-04-27

## Contexto

A Google publica SDKs oficiais para A2UI (Lit, Angular, React, Flutter,
Compose etc.). Usar a SDK React seria o caminho rápido e "production":
componentes prontos, atualizações automáticas com a evolução do
protocolo, theming pronto.

## Decisão

Implementar renderer próprio. ~250 linhas, mapeando 9 tipos do v0.8
para componentes shadcn-ui que controlamos.

## Consequências

**Positivas**

- **Objetivo educativo**: o POC existe para aprender A2UI. Esconder a
  mecânica em uma SDK derrota a finalidade.
- Visual e comportamento 100% no nosso controle (theming, validação,
  comportamento de erros).
- Menor surface area de bugs vindas de uma dep externa em fase Public Preview.

**Negativas**

- Não acompanha automaticamente atualizações do v0.8 → v0.9 → v1.0.
- Reescrever quando o protocolo mudar (provavelmente pequeno; subset é raso).

## Alternativas consideradas

- **SDK oficial Google**: rejeitada por escopo educativo.
- **Híbrido (SDK + customização)**: rejeitado — complica sem ganho real
  para 9 widgets.
```

- [ ] **Step 13: Run full frontend test suite**

```bash
cd frontend && npm test -- --run
```
Expected: 13 tests pass (4 MessageBubble + 6 FormState + 3 Renderer).

- [ ] **Step 14: Commit**

```bash
git add frontend/src/a2ui/ frontend/src/chat/ docs/decisions/0002-custom-renderer-vs-sdk.md
git commit -m "feat(frontend): A2UI Renderer + FormState with placeholder fallback"
```

---

## Task 9: Implement 9 A2UI widgets

**Files:**
- Create: `frontend/src/a2ui/widgets/ColumnLayout.tsx`
- Create: `frontend/src/a2ui/widgets/TextDisplay.tsx`
- Create: `frontend/src/a2ui/widgets/TextField.tsx`
- Create: `frontend/src/a2ui/widgets/NumberInput.tsx`
- Create: `frontend/src/a2ui/widgets/SelectField.tsx`
- Create: `frontend/src/a2ui/widgets/RadioGroupField.tsx`
- Create: `frontend/src/a2ui/widgets/CheckboxField.tsx`
- Create: `frontend/src/a2ui/widgets/DateTimeField.tsx`
- Create: `frontend/src/a2ui/widgets/ButtonAction.tsx`
- Modify: `frontend/src/a2ui/catalog.tsx`
- Create: `frontend/src/a2ui/widgets/widgets.test.tsx`

- [ ] **Step 1: ColumnLayout**

`frontend/src/a2ui/widgets/ColumnLayout.tsx`:

```tsx
import type { WidgetProps } from '../catalog'
import type { ColumnProps } from '../types'

export function ColumnLayout({ props, resolveChild }: WidgetProps<ColumnProps>) {
  return (
    <div className="flex flex-col gap-3">
      {props.children.map(childId => (
        <div key={childId}>{resolveChild(childId)}</div>
      ))}
    </div>
  )
}
```

- [ ] **Step 2: TextDisplay**

`frontend/src/a2ui/widgets/TextDisplay.tsx`:

```tsx
import type { WidgetProps } from '../catalog'
import type { TextProps } from '../types'

export function TextDisplay({ props }: WidgetProps<TextProps>) {
  if (props.variant === 'heading') {
    return <h2 className="text-lg font-semibold">{props.text}</h2>
  }
  return <p className="text-sm text-slate-700">{props.text}</p>
}
```

- [ ] **Step 3: TextField**

`frontend/src/a2ui/widgets/TextField.tsx`:

```tsx
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { TextFieldProps } from '../types'

export function TextField({ id, props, formState }: WidgetProps<TextFieldProps>) {
  const [value, setValue] = useFormStateValue(formState, props.value.path)
  const Comp = props.multiline ? Textarea : Input
  return (
    <div className="space-y-1">
      <Label htmlFor={id}>
        {props.label}
        {props.required && <span className="text-red-600"> *</span>}
      </Label>
      <Comp
        id={id}
        value={(value as string) ?? ''}
        placeholder={props.placeholder}
        required={props.required}
        onChange={(e) => setValue(e.target.value)}
      />
    </div>
  )
}
```

- [ ] **Step 4: NumberInput**

`frontend/src/a2ui/widgets/NumberInput.tsx`:

```tsx
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { NumberInputProps } from '../types'

export function NumberInput({ id, props, formState }: WidgetProps<NumberInputProps>) {
  const [value, setValue] = useFormStateValue(formState, props.value.path)
  return (
    <div className="space-y-1">
      <Label htmlFor={id}>
        {props.label}
        {props.required && <span className="text-red-600"> *</span>}
      </Label>
      <Input
        id={id}
        type="number"
        value={value === null || value === undefined ? '' : String(value)}
        min={props.min}
        max={props.max}
        required={props.required}
        onChange={(e) => {
          const raw = e.target.value
          if (raw === '') return setValue(null)
          const num = Number(raw)
          setValue(Number.isFinite(num) ? num : null)
        }}
      />
    </div>
  )
}
```

- [ ] **Step 5: SelectField**

`frontend/src/a2ui/widgets/SelectField.tsx`:

```tsx
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { SelectProps } from '../types'

export function SelectField({ id, props, formState }: WidgetProps<SelectProps>) {
  const [value, setValue] = useFormStateValue(formState, props.value.path)
  return (
    <div className="space-y-1">
      <Label htmlFor={id}>
        {props.label}
        {props.required && <span className="text-red-600"> *</span>}
      </Label>
      <Select value={(value as string) ?? ''} onValueChange={setValue}>
        <SelectTrigger id={id}>
          <SelectValue placeholder="Selecione..." />
        </SelectTrigger>
        <SelectContent>
          {props.options.map(opt => (
            <SelectItem key={opt.value} value={opt.value}>{opt.label}</SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  )
}
```

- [ ] **Step 6: RadioGroupField**

`frontend/src/a2ui/widgets/RadioGroupField.tsx`:

```tsx
import { Label } from '@/components/ui/label'
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { RadioGroupProps } from '../types'

export function RadioGroupField({ id, props, formState }: WidgetProps<RadioGroupProps>) {
  const [value, setValue] = useFormStateValue(formState, props.value.path)
  return (
    <div className="space-y-1">
      <Label>
        {props.label}
        {props.required && <span className="text-red-600"> *</span>}
      </Label>
      <RadioGroup value={(value as string) ?? ''} onValueChange={setValue}>
        {props.options.map(opt => (
          <div key={opt.value} className="flex items-center space-x-2">
            <RadioGroupItem id={`${id}-${opt.value}`} value={opt.value} />
            <Label htmlFor={`${id}-${opt.value}`} className="font-normal">{opt.label}</Label>
          </div>
        ))}
      </RadioGroup>
    </div>
  )
}
```

- [ ] **Step 7: CheckboxField (single + multi)**

`frontend/src/a2ui/widgets/CheckboxField.tsx`:

```tsx
import { Checkbox } from '@/components/ui/checkbox'
import { Label } from '@/components/ui/label'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { CheckboxProps } from '../types'

export function CheckboxField({ id, props, formState }: WidgetProps<CheckboxProps>) {
  const [value, setValue] = useFormStateValue(formState, props.value.path)

  if (!props.options) {
    // single boolean checkbox
    return (
      <div className="flex items-center space-x-2">
        <Checkbox
          id={id}
          checked={value === true}
          onCheckedChange={(c) => setValue(c === true)}
        />
        <Label htmlFor={id}>
          {props.label}
          {props.required && <span className="text-red-600"> *</span>}
        </Label>
      </div>
    )
  }

  // multi-select
  const selected: string[] = Array.isArray(value) ? (value as string[]) : []
  const toggle = (v: string) => {
    if (selected.includes(v)) setValue(selected.filter(x => x !== v))
    else setValue([...selected, v])
  }

  return (
    <div className="space-y-1">
      <Label>
        {props.label}
        {props.required && <span className="text-red-600"> *</span>}
      </Label>
      <div className="space-y-2">
        {props.options.map(opt => (
          <div key={opt.value} className="flex items-center space-x-2">
            <Checkbox
              id={`${id}-${opt.value}`}
              checked={selected.includes(opt.value)}
              onCheckedChange={() => toggle(opt.value)}
            />
            <Label htmlFor={`${id}-${opt.value}`} className="font-normal">{opt.label}</Label>
          </div>
        ))}
      </div>
    </div>
  )
}
```

- [ ] **Step 8: DateTimeField**

`frontend/src/a2ui/widgets/DateTimeField.tsx`:

```tsx
import { format } from 'date-fns'
import { Calendar as CalendarIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Calendar } from '@/components/ui/calendar'
import { Label } from '@/components/ui/label'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { cn } from '@/lib/utils'
import { useFormStateValue } from '../FormState'
import type { WidgetProps } from '../catalog'
import type { DateTimeInputProps } from '../types'

export function DateTimeField({ id, props, formState }: WidgetProps<DateTimeInputProps>) {
  const [value, setValue] = useFormStateValue(formState, props.value.path)
  const date = value ? new Date(value as string) : undefined

  return (
    <div className="space-y-1">
      <Label htmlFor={id}>{props.label}</Label>
      <Popover>
        <PopoverTrigger asChild>
          <Button
            id={id}
            variant="outline"
            className={cn('w-full justify-start text-left font-normal', !date && 'text-muted-foreground')}
          >
            <CalendarIcon className="mr-2 h-4 w-4" />
            {date ? format(date, 'yyyy-MM-dd') : 'Selecione uma data'}
          </Button>
        </PopoverTrigger>
        <PopoverContent className="w-auto p-0">
          <Calendar
            mode="single"
            selected={date}
            onSelect={(d) => setValue(d ? format(d, 'yyyy-MM-dd') : null)}
          />
        </PopoverContent>
      </Popover>
    </div>
  )
}
```

- [ ] **Step 9: ButtonAction**

`frontend/src/a2ui/widgets/ButtonAction.tsx`:

```tsx
import { Button } from '@/components/ui/button'
import type { WidgetProps } from '../catalog'
import type { ButtonProps as A2UIButtonProps } from '../types'

export function ButtonAction({ props, resolveChild, onAction }: WidgetProps<A2UIButtonProps>) {
  return (
    <Button onClick={() => onAction(props.action.name)}>
      {resolveChild(props.child)}
    </Button>
  )
}
```

- [ ] **Step 10: Populate `frontend/src/a2ui/catalog.tsx`**

Replace the file:

```tsx
import type { Component } from './types'
import type { FormState } from './FormState'
import { ColumnLayout } from './widgets/ColumnLayout'
import { TextDisplay } from './widgets/TextDisplay'
import { TextField } from './widgets/TextField'
import { NumberInput } from './widgets/NumberInput'
import { SelectField } from './widgets/SelectField'
import { RadioGroupField } from './widgets/RadioGroupField'
import { CheckboxField } from './widgets/CheckboxField'
import { DateTimeField } from './widgets/DateTimeField'
import { ButtonAction } from './widgets/ButtonAction'

export type WidgetProps<P = unknown> = {
  id: string
  props: P
  formState: FormState
  resolveChild: (id: string) => React.ReactNode
  onAction: (actionName: string) => void
}

export type WidgetComponent = React.ComponentType<WidgetProps<any>>

/**
 * Catálogo único: mapeia tipo de componente A2UI → componente React.
 *
 * Boundary de segurança: o renderer SÓ renderiza tipos presentes aqui.
 * Tipos desconhecidos viram placeholder vermelho (não quebram a UI).
 *
 * Manter em sincronia com `backend/app/a2ui/catalog.py`.
 */
export const CATALOG: Record<string, WidgetComponent> = {
  Column: ColumnLayout,
  Text: TextDisplay,
  TextField: TextField,
  NumberInput: NumberInput,
  Select: SelectField,
  RadioGroup: RadioGroupField,
  Checkbox: CheckboxField,
  DateTimeInput: DateTimeField,
  Button: ButtonAction,
}

export function getWidget(component: Component): WidgetComponent | null {
  const type = Object.keys(component.component)[0]
  return CATALOG[type] ?? null
}

export function getComponentTypeName(component: Component): string {
  return Object.keys(component.component)[0]
}

export function getComponentProps(component: Component): unknown {
  const type = Object.keys(component.component)[0]
  return (component.component as Record<string, unknown>)[type]
}
```

- [ ] **Step 11: Write widget integration test**

`frontend/src/a2ui/widgets/widgets.test.tsx`:

```tsx
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { Renderer } from '../Renderer'
import type { A2UIPayload } from '../types'
import { CATALOG } from '../catalog'
import { ALLOWED_COMPONENT_TYPES } from '../types'

describe('catalog completeness', () => {
  it.each(ALLOWED_COMPONENT_TYPES)('catalog has widget for %s', (type) => {
    expect(CATALOG[type]).toBeDefined()
  })
})

describe('full form render and submission', () => {
  const payload: A2UIPayload = {
    a2ui_version: '0.8',
    surfaceId: 'anam-1',
    surfaceUpdate: {
      components: [
        { id: 'root', component: { Column: { children: ['title', 'queixa', 'idade', 'sexo', 'submit'] } } },
        { id: 'title', component: { Text: { text: 'Anamnese', variant: 'heading' } } },
        { id: 'queixa', component: { TextField: { label: 'Queixa', value: { path: '/queixa' }, multiline: true, required: true } } },
        { id: 'idade', component: { NumberInput: { label: 'Idade', value: { path: '/idade' } } } },
        { id: 'sexo', component: { RadioGroup: { label: 'Sexo', value: { path: '/sexo' }, options: [{ value: 'M', label: 'Masc' }, { value: 'F', label: 'Fem' }] } } },
        { id: 'submit', component: { Button: { child: 'submit-label', action: { name: 'submit_form' } } } },
        { id: 'submit-label', component: { Text: { text: 'Enviar' } } },
      ],
    },
    dataModelUpdate: { queixa: '', idade: null, sexo: null },
    beginRendering: { surfaceId: 'anam-1', root: 'root' },
  }

  it('renders all widget types', () => {
    render(<Renderer payload={payload} onSubmit={() => {}} />)
    expect(screen.getByText('Anamnese')).toBeInTheDocument()
    expect(screen.getByLabelText(/Queixa/)).toBeInTheDocument()
    expect(screen.getByLabelText(/Idade/)).toBeInTheDocument()
    expect(screen.getByText(/Sexo/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Enviar' })).toBeInTheDocument()
  })

  it('captures values and emits on submit', async () => {
    const onSubmit = vi.fn()
    render(<Renderer payload={payload} onSubmit={onSubmit} />)

    const queixa = screen.getByLabelText(/Queixa/)
    await userEvent.type(queixa, 'dor torácica')

    const idade = screen.getByLabelText(/Idade/)
    await userEvent.type(idade, '58')

    await userEvent.click(screen.getByLabelText('Masc'))

    await userEvent.click(screen.getByRole('button', { name: 'Enviar' }))

    expect(onSubmit).toHaveBeenCalledOnce()
    const [actionName, dataModel] = onSubmit.mock.calls[0]
    expect(actionName).toBe('submit_form')
    expect(dataModel.queixa).toBe('dor torácica')
    expect(dataModel.idade).toBe(58)
    expect(dataModel.sexo).toBe('M')
  })
})
```

- [ ] **Step 12: Run all frontend tests**

```bash
cd frontend && npm test -- --run
```
Expected: 24 tests pass (4 MessageBubble + 6 FormState + 3 Renderer + 9 catalog completeness + 2 full form). If any fail, inspect: most likely a shadcn import path or a Label/Input prop mismatch — fix and rerun.

- [ ] **Step 13: Commit**

```bash
git add frontend/src/a2ui/
git commit -m "feat(frontend): implement 9 A2UI widgets with shadcn"
```

---

## Task 10: End-to-end + tuning + final docs

**Files:**
- Create: `docs/data-flow.md`
- Modify: `README.md` (root, polish)
- Modify: `docs/prompts/system-prompt-v1.md` (notes from manual testing)
- Modify: `backend/app/agent/prompts.py` (if iterations needed)

- [ ] **Step 1: Run full stack end-to-end manually**

```bash
make install   # if not already done
make dev
```
Open `http://localhost:5173`.

Test cases (try each):

1. "Olá" → expect plain text reply.
2. "Diferença entre IECA e BRA?" → expect plain text.
3. "Monta uma anamnese cardiológica simples" → expect A2UI form rendered. Fill out fields, click "Enviar".
4. After submit, expect agent to reply in text (e.g., "Anamnese registrada. Posso sugerir..."). The form bubble should remain visible.
5. "Agora gera uma prescrição para HAS" → expect another A2UI form.
6. Same session: "Quem foi meu paciente nessa anamnese?" → agent should remember details from earlier submission.

- [ ] **Step 2: If LLM struggles in any case, capture in `docs/prompts/system-prompt-v1.md`**

Append a "## Iteração 2026-04-27" section listing what failed and how the prompt should evolve. Optionally bump to v2 if the change is substantive (copy `system-prompt-v1.md` → `v2.md`, mutate, update `prompts.py`, re-run).

- [ ] **Step 3: Create `docs/data-flow.md`**

```markdown
# Data flow — fluxo de uma requisição

## 1. Médico envia mensagem

```
[médico digita "monta uma anamnese"]
    │
    ▼
ChatPage.onSubmit
    │
    ▼
useChat.send("monta uma anamnese")
    │  (push DisplayMessage user, pending)
    │
    ▼
api/client.ts → POST {API}/chat
    body: { session_id, message: { role:"user", content:"monta uma anamnese" } }
```

## 2. Backend processa

```
api/chat.py: post_chat
    │
    ├─ store.append(session_id, user_msg)
    ├─ history = store.get(session_id)
    │
    ▼
agent/graph.py: run_agent(history)
    │
    ├─ build_chat_model() → ChatOpenAI
    ├─ _to_langchain_messages(history) → [System, Human, ...]
    │
    ▼
ChatOpenAI.invoke → string output
    │
    ▼
agent/output_parser.py: parse_llm_output(raw)
    │
    ├─ extrai JSON candidato (markdown fence ou direto)
    ├─ tenta json.loads
    ├─ se tem a2ui_version → A2UIPayload.model_validate
    │
    ├─ ParseError? → 1 retry (history + msg de correção)
    │   └─ ainda falha? → text "Tentei gerar mas quebrou"
    │
    ▼
ChatResponse {type: "text"|"a2ui", payload}
    │
    ▼
store.append(session_id, assistant_msg)
    │
    ▼
HTTP 200 com JSON
```

## 3. Frontend renderiza

```
api/client.ts → resposta JSON
    │
    ▼
useChat.send (continuação)
    │
    ├─ marca user msg como "sent"
    ├─ push DisplayMessage assistant (text ou a2ui)
    │
    ▼
ChatPage re-render
    │
    ▼
MessageBubble
    │
    ├─ kind="text" → bolha colorida
    │
    └─ kind="a2ui" → <Renderer payload={...} onSubmit={...} />
            │
            ├─ createFormState(dataModelUpdate)
            ├─ build Map de id → Component
            ├─ RenderNode(beginRendering.root)
            │   │
            │   └─ recursão: catalog[type] resolve via resolveChild(...)
            │
            ▼
        Tela mostra form
```

## 4. Submissão de form

```
[médico preenche e clica Enviar]
    │
    ▼
ButtonAction onClick → onAction("submit_form")
    │
    ▼
Renderer onSubmit("submit_form", formState.snapshot())
    │
    ▼
MessageBubble.onFormSubmit(surfaceId, dataModel)
    │
    ▼
ChatPage's onFormSubmit handler:
    send({type:"action", action_name:"submit_form", surfaceId, dataModel})
    │
    ▼
POST {API}/chat
    body: { session_id, message: { role:"user", content: {...action} } }
    │
    ▼
[volta ao passo 2: backend processa]
    │
    ▼
agent/prompts.py: serialize_action_message
    │  converte action → texto humano:
    │  "[Form submission] Surface 'anam-1':
    │   - queixa: dor torácica
    │   - idade: 58"
    │
    ▼
LLM recebe esse texto como mensagem do user e responde
    (geralmente em texto resumindo / sugerindo próximo passo)
```

## Pontos de atenção

- **Histórico no backend mantém o shape original** (action é dict, não
  string). O texto serializado é só para o prompt — preserva fidelidade
  caso reformulação futura precise da action estruturada.
- **`session_id` vive em `localStorage`** no front. Limpar = nova
  conversa (debug: devtools → Application → Local Storage).
- **Render placeholder vermelho**: se LLM emitir um componente que não
  está no `CATALOG` do front (ex.: catálogos dessincronizados), aparece
  inline. App não quebra.
```

- [ ] **Step 4: Polish root `README.md`** (small additions)

Open `README.md` and append:

```markdown
## Como funciona (visão de 30 segundos)

1. Médico digita uma pergunta no front.
2. Backend pega o histórico da sessão e manda para a OpenAI via LangChain.
3. A LLM decide: responder em texto ou gerar um payload A2UI.
4. Backend valida o JSON A2UI (Pydantic). Se inválido, faz 1 retry.
5. Frontend renderiza: texto vira bolha, A2UI vira formulário interativo.
6. Médico preenche o form → backend serializa como prosa → LLM continua.

Detalhes em [`docs/data-flow.md`](docs/data-flow.md).

## Status

POC educativo. Não use em produção sem revisão de:
- Auth/autorização (atualmente sem).
- Persistência (sessões em memória somem com restart).
- Compliance LGPD/HIPAA para dados clínicos reais.
- Rate limiting.
```

- [ ] **Step 5: Run full test suite (backend + frontend) one last time**

```bash
make test
```
Expected: backend 22 tests pass, frontend 24 tests pass. If anything fails, fix before commit.

- [ ] **Step 6: Final commit**

```bash
git add docs/data-flow.md README.md docs/prompts/system-prompt-v1.md backend/app/agent/prompts.py
git commit -m "docs: data-flow doc, README polish, system prompt iteration notes"
```

- [ ] **Step 7: Log a memory note about delivery state**

Save to `/Users/mateus/.claude/projects/-Users-mateus-projects-poc-richform/memory/project_state.md`:

```markdown
---
name: POC richform delivery state
description: POC richform is implemented and tested locally — A2UI v0.8 subset working end-to-end with OpenAI
type: project
---

POC `poc-richform` foi entregue como descrito em `docs/superpowers/specs/2026-04-27-poc-richform-design.md`. Estado em 2026-04-27:

- 10 tasks do plano completas, todos os testes passando (backend pytest + frontend vitest).
- Sessões em memória, sem persistência. Restart do backend reseta tudo.
- 9 widgets A2UI implementados; catálogo backend e frontend em sincronia manual.
- System prompt v1 vivo em `backend/app/agent/prompts.py`; cópia em `docs/prompts/system-prompt-v1.md`.

**Why:** ponto de partida para futura iteração (próximas: tuning de prompt v2, RAG sobre formulário-padrão da clínica, persistência em DB se evoluir).

**How to apply:** quando voltar ao projeto, rodar `make test` para confirmar baseline; ler `docs/data-flow.md` e `docs/agent-design.md` para refrescar o modelo mental antes de mexer.
```

E adicionar uma linha em `MEMORY.md`:
```markdown
- [POC richform delivery state](project_state.md) — POC entregue em 2026-04-27, 10 tasks, ponto de partida para iteração
```

---

## Self-Review

**Spec coverage:**

- §2 Escopo dentro: multi-turno (Tasks 2,5), texto OU form (Task 5), 9 component types (Task 9), validação + 1 retry (Tasks 3,5), submissão como prosa (Task 5), docs completos (Tasks 1,3,5,8,10), `OPENAI_API_URL` configurável (Tasks 1,2,5). ✓
- §2 Escopo fora: nenhum item fora de escopo é introduzido. ✓
- §3 Stack: versões respeitadas (Tasks 2,6). ✓
- §4 Arquitetura: estrutura monorepo idêntica à spec (Task 1, validada nas seguintes). ✓
- §5 Contrato A2UI: schema (Task 3), submissão (Tasks 7,9), validações (Task 3). ✓
- §6 Fluxo de requisição: implementado em Tasks 2,5,7,8,9; documentado em Task 10. ✓
- §7 Erros: cobertos em Tasks 5 (backend), 7 (retry user-side), 8 (placeholder). ✓
- §8 Testes: schema (Task 3), parser (Task 4), agent (Task 5), API (Tasks 2,5), Renderer (Task 8), FormState (Task 8), catálogo (Task 9). ✓
- §9 Setup local: Makefile (Task 1), envs (Task 1), `OPENAI_API_URL` (Tasks 1,2,5). ✓
- §10 Documentação: estrutura completa criada ao longo das tasks; docs específicos em Tasks 1,3,5,8,10. ✓
- §11 ADRs: 0001 (Task 1), 0002 (Task 8), 0003 (Task 3), 0004 (Task 2), 0005 (Task 4), 0006-0008 (Task 5). 8/8 ✓
- §13 Riscos: sistema de catálogo sincronizado documentado em ADR 0003 + teste de completeness no Task 9. ✓

**Placeholder scan:** apenas referências intencionais (ex.: ` "TODO Task 5: replace hardcoded reply"` em Task 2 — esse é um marcador genuíno de hand-off entre tasks, removido em Task 5). Sem TBD/FIXME pendentes.

**Type consistency:** `Message`, `ChatRequest`, `ChatResponse`, `TextResponse`, `A2UIResponse`, `A2UIPayload`, `Component`, `WidgetProps`, `FormState` — todos com mesma assinatura nas Tasks que os referenciam. `parse_llm_output`, `run_agent`, `_to_langchain_messages`, `serialize_action_message`, `createFormState`, `useFormStateValue`, `getComponentTypeName`, `getComponentProps`, `getWidget` — todos consistentes entre definição e uso.

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-04-27-poc-richform.md`. Two execution options:**

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**

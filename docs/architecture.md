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

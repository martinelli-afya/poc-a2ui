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

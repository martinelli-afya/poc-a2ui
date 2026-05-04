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
- **Frontend**: React 19 · Vite · TypeScript · Tailwind · shadcn-ui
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
- `catalog/v0_8/catalog.json` — catálogo de componentes A2UI em JSON Schema (fonte única consumida por back e front)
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

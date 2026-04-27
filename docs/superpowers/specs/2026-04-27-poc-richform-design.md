# POC Richform — Design

**Data**: 2026-04-27
**Autor**: Mateus Paegle (com brainstorming Claude)
**Status**: aprovado pelo usuário, pronto para plano de implementação

## 1. Objetivo

Construir um **Proof of Concept** de um agente conversacional que demonstra integração entre:

- **LangChain** (Python) orquestrando uma LLM da OpenAI.
- **Protocolo A2UI v0.8** da Google (subset reduzido) para que a LLM gere **formulários ricos** declarativamente.
- **Frontend React** com renderer A2UI próprio sobre componentes shadcn.

**Domínio simulado**: agente copiloto para um **médico em atendimento ao cliente**. O usuário do front é o médico; o agente o auxilia gerando formulários sob demanda (anamnese, prescrição, solicitação de exames, etc.).

**Objetivo educativo explícito**: o repositório precisa estar **fortemente documentado**, com explicações do *porquê* de cada decisão, para servir como material de aprendizado de A2UI + LangChain + agentes conversacionais.

## 2. Escopo

### Dentro do escopo

- Conversa multi-turno com histórico de sessão.
- LLM responde com **texto OU formulário A2UI** — escolha da própria LLM, guiada por system prompt.
- Subset A2UI v0.8 com 9 component types: `Column`, `Text`, `TextField`, `NumberInput`, `Select`, `RadioGroup`, `Checkbox`, `DateTimeInput`, `Button`.
- Validação server-side do JSON A2UI gerado pela LLM, com 1 retry automático em caso de schema inválido.
- Submissão do formulário preenchido de volta para a LLM como nova mensagem do user, traduzida para texto legível.
- Documentação completa: `README` raiz tutorial, READMEs por subprojeto, `docs/architecture.md`, `docs/a2ui-protocol.md`, `docs/agent-design.md`, `docs/data-flow.md`, 8 ADRs iniciais, `docs/prompts/system-prompt-v1.md`.
- Suporte a `OPENAI_API_URL` configurável (Azure OpenAI / gateways internos / endpoints compatíveis).

### Fora do escopo

- Autenticação / autorização.
- Persistência em DB — sessões em memória, perdem-se no restart.
- Streaming SSE / WebSockets — request/response síncrono.
- Docker / docker-compose / deploy — apenas dev local.
- A2UI v0.9 (draft) — usamos v0.8 estável.
- Componentes A2UI complexos (Table, List dinâmico, dataModelUpdate parcial, layouts aninhados profundos).
- Testes E2E.
- Múltiplos providers de LLM — OpenAI fixo (mas via `base_url` configurável).
- Internacionalização (interface em pt-BR, único idioma).

## 3. Stack

### Backend

- Python 3.12 (gerenciado via `uv`).
- FastAPI ^0.115 + uvicorn ^0.32.
- LangChain ^0.3 + langchain-openai ^0.2.
- Pydantic ^2.9.
- python-dotenv ^1.0.
- Dev: pytest ^8, httpx ^0.27 (test client), ruff ^0.6.

### Frontend

- Node 20 LTS.
- React 18 + TypeScript 5.6 + Vite 5.
- Tailwind 4 + shadcn-ui.
- lucide-react, clsx, tailwind-merge.
- Dev: vitest, @testing-library/react, @testing-library/user-event, eslint, prettier.

### Orquestração

- `Makefile` na raiz com `install`, `dev`, `test`, `clean`.
- Sem turborepo / pnpm workspaces / nx — duas pastas independentes coordenadas por make.

## 4. Arquitetura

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

### Estrutura do monorepo

```
poc-richform/
├── README.md                  # tutorial de entrada
├── Makefile                   # install / dev / test / clean
├── backend/
│   ├── pyproject.toml
│   ├── README.md
│   ├── .env.example
│   ├── app/
│   │   ├── main.py            # FastAPI + CORS + rotas
│   │   ├── api/
│   │   │   └── chat.py        # POST /chat (único endpoint público)
│   │   ├── agent/
│   │   │   ├── graph.py       # ChatOpenAI + chain LangChain
│   │   │   ├── prompts.py     # SYSTEM_PROMPT + few-shots
│   │   │   └── output_parser.py # texto vs A2UI; validação; retry
│   │   ├── a2ui/
│   │   │   ├── schema.py      # Pydantic do subset v0.8
│   │   │   └── catalog.py     # lista permitida de componentes
│   │   ├── sessions/
│   │   │   └── store.py       # InMemorySessionStore
│   │   └── models.py          # ChatRequest, ChatResponse, Message
│   └── tests/
│       ├── test_chat_api.py
│       ├── test_a2ui_schema.py
│       ├── test_output_parser.py
│       └── test_sessions_store.py
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.ts
│   ├── components.json
│   ├── README.md
│   ├── .env.example
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── chat/
│   │   │   ├── ChatPage.tsx
│   │   │   ├── MessageBubble.tsx
│   │   │   └── useChat.ts
│   │   ├── a2ui/
│   │   │   ├── types.ts       # TS types espelham schema Pydantic
│   │   │   ├── catalog.tsx    # mapa { type: Component } — boundary de segurança
│   │   │   ├── Renderer.tsx
│   │   │   ├── FormState.ts
│   │   │   └── widgets/
│   │   │       ├── TextField.tsx
│   │   │       ├── NumberInput.tsx
│   │   │       ├── SelectField.tsx
│   │   │       ├── RadioGroupField.tsx
│   │   │       ├── CheckboxField.tsx
│   │   │       ├── DateTimeField.tsx
│   │   │       ├── ButtonAction.tsx
│   │   │       ├── ColumnLayout.tsx
│   │   │       └── TextDisplay.tsx
│   │   ├── components/ui/     # gerado pelo shadcn
│   │   ├── api/
│   │   │   └── client.ts
│   │   └── lib/utils.ts
│   └── public/
└── docs/
    ├── architecture.md
    ├── a2ui-protocol.md
    ├── agent-design.md
    ├── data-flow.md
    ├── decisions/
    │   ├── 0001-monorepo-structure.md
    │   ├── 0002-custom-renderer-vs-sdk.md
    │   ├── 0003-a2ui-v08-subset.md
    │   ├── 0004-in-memory-sessions.md
    │   ├── 0005-text-vs-a2ui-discrimination.md
    │   ├── 0006-no-streaming-poc.md
    │   ├── 0007-error-as-message-not-modal.md
    │   └── 0008-langchain-vs-direct-sdk.md
    └── prompts/
        └── system-prompt-v1.md
```

### Princípios de boundaries

- `backend/app/agent/` é independente de `backend/app/api/` — agente roda sem HTTP.
- `frontend/src/a2ui/` é "biblioteca interna" — apenas `<Renderer />` e `types` são consumidos por fora.
- Catálogo A2UI é declarado em **dois pontos sincronizados**: `backend/app/a2ui/catalog.py` e `frontend/src/a2ui/catalog.tsx`. ADR 0003 cobre essa restrição.

## 5. Contrato A2UI (subset v0.8)

### 5.1 Resposta da LLM (assistant → frontend)

A LLM gera uma única mensagem JSON combinando os 3 sub-blocos do v0.8:

```json
{
  "a2ui_version": "0.8",
  "surfaceId": "anamnese-cardio-001",
  "surfaceUpdate": {
    "components": [
      { "id": "root", "component": { "Column": { "children": ["title", "queixa", "idade", "sexo", "submit"] } } },
      { "id": "title", "component": { "Text": { "text": "Anamnese cardiológica", "variant": "heading" } } },
      { "id": "queixa", "component": { "TextField": { "label": "Queixa principal", "value": { "path": "/queixa_principal" }, "multiline": true, "required": true } } },
      { "id": "idade", "component": { "NumberInput": { "label": "Idade", "value": { "path": "/idade" }, "min": 0, "max": 130 } } },
      { "id": "sexo", "component": { "RadioGroup": { "label": "Sexo", "value": { "path": "/sexo" }, "options": [{"value":"M","label":"Masc"},{"value":"F","label":"Fem"},{"value":"O","label":"Outro"}] } } },
      { "id": "submit", "component": { "Button": { "child": "submit-label", "action": { "name": "submit_form" } } } },
      { "id": "submit-label", "component": { "Text": { "text": "Enviar anamnese" } } }
    ]
  },
  "dataModelUpdate": { "queixa_principal": "", "idade": null, "sexo": null },
  "beginRendering": { "surfaceId": "anamnese-cardio-001", "root": "root" }
}
```

### 5.2 Catálogo POC (9 component types)

| Tipo | Categoria | Implementação shadcn |
|---|---|---|
| `Column` | layout | `<div class="flex flex-col gap-3">` envolvendo children |
| `Text` | display | `<p>`/`<h2>` com variant `body`/`heading` |
| `TextField` | input | `<Input>` ou `<Textarea>` se `multiline:true` |
| `NumberInput` | input | `<Input type="number">` |
| `Select` | input | `<Select>` shadcn |
| `RadioGroup` | input | `<RadioGroup>` shadcn |
| `Checkbox` | input | `<Checkbox>` (single) ou grupo (multi) |
| `DateTimeInput` | input | `<DatePicker>` shadcn |
| `Button` | action | `<Button>` com `action.name` → handler |

### 5.3 Submissão (frontend → backend, como mensagem do user)

Após o médico clicar em um Button cuja `action.name` é `submit_form`, o frontend monta:

```json
{
  "type": "action",
  "action_name": "submit_form",
  "surfaceId": "anamnese-cardio-001",
  "dataModel": {
    "queixa_principal": "Dor torácica há 3 dias...",
    "idade": 58,
    "sexo": "M"
  }
}
```

O backend serializa esse payload em texto legível **antes** de mandar para a LLM:

```
[Form submission] Surface 'anamnese-cardio-001':
- queixa_principal: Dor torácica há 3 dias...
- idade: 58
- sexo: M
```

A LLM raciocina sobre prosa estruturada melhor do que sobre JSON cru. A versão estruturada original permanece guardada no histórico para reprocessamento futuro.

### 5.4 Validações server-side (Pydantic)

1. `a2ui_version == "0.8"`.
2. Cada componente tem `id` único e tipo no catálogo permitido.
3. Toda referência (`children`, `child`, `root`) aponta para um id existente.
4. Sem ciclos no grafo de referências.
5. `dataModelUpdate` é um objeto JSON plano.
6. Em caso de falha: 1 retry com instrução de correção para a LLM. Falhou de novo → resposta texto: "Tentei gerar um formulário mas o resultado veio quebrado. Tenta reformular o pedido." Output cru é logado para diagnóstico.

## 6. Fluxo de uma requisição (multi-turno)

1. Médico digita texto. Frontend faz `POST /chat` com `{ session_id, message }`.
2. Backend `api/chat.py` recupera histórico, chama agente, persiste resposta, retorna ao frontend.
3. Agente em `agent/graph.py`: monta prompt com `SYSTEM_PROMPT` + histórico, chama `ChatOpenAI`.
4. `output_parser.py` discrimina texto vs JSON A2UI:
   - Heurística: começa com `{` e contém `a2ui_version` → tenta parse + validação Pydantic.
   - JSON inválido → 1 retry. Falhou → resposta texto de erro.
   - Texto puro → empacota como `{ type: "text", content }`.
5. Backend devolve `{ type: "text" | "a2ui", payload }`.
6. Frontend `<MessageBubble>` discrimina pelo `type`:
   - `text` → bolha de chat.
   - `a2ui` → `<A2UIRenderer payload={...} />`.
7. Renderer inicializa `FormState` com `dataModelUpdate`, percorre grafo a partir de `beginRendering.root`, renderiza recursivamente via `catalog[type]`.
8. Médico preenche; clica Button com `action.name == "submit_form"`.
9. Frontend monta payload `action`, faz `POST /chat` com mensagem estruturada.
10. Backend serializa em texto, manda para LLM, LLM responde texto, fluxo recomeça.

## 7. Tratamento de erros

| Erro | Onde | Comportamento |
|---|---|---|
| OpenAI API down/5xx | `agent/graph.py` | 1 retry com backoff curto. Persistir? Resposta `{type:"text", content:"Estou com instabilidade pra falar com a IA."}` HTTP 200. |
| OpenAI rate limit (429) | mesmo | sem retry. Mensagem clara: "Limite de uso atingido, espera ~30s". |
| LLM gera JSON inválido | `output_parser.py` | 1 retry com instrução de correção. Falhou → texto de erro + log do output cru. |
| Widget fora do catálogo | `a2ui/schema.py` | mesmo caminho. |
| Referência de ID quebrada | mesmo | mesmo caminho. |
| Sessão inexistente no GET | `sessions/store.py` | trata como sessão nova (cria histórico vazio). |
| Frontend perde conexão | `useChat.ts` | bolha do user fica com erro + botão "tentar de novo". Sem retry automático. |
| Renderer recebe componente desconhecido | `Renderer.tsx` | placeholder vermelho `[componente "X" não suportado]`. App não quebra. |
| Submit sem campos required | `FormState.ts` | validação client-side: sublinha campos faltantes, não envia. |

**Princípios**:

- Erros viram **mensagens da conversa**, não modais. Mantém contexto e permite o médico tentar novamente sem perder o fluxo.
- HTTP **sempre 200** quando o problema é de domínio (LLM falhou, JSON quebrado). 4xx/5xx só para erros de transporte/auth/sistema.
- Logar output cru da LLM em qualquer falha de parse — é a ferramenta principal de iteração no system prompt.
- 1 retry máximo em qualquer ponto. Falhou duas vezes = mostra ao usuário, decisão dele.
- Cliente não persiste mensagem do user no histórico até confirmação de sucesso do POST.

## 8. Estratégia de testes

### Backend (`pytest`)

| Arquivo | Foco |
|---|---|
| `test_a2ui_schema.py` | Aceita 3-4 payloads válidos. Rejeita: versão errada, id duplicado, ref quebrada, widget fora do catálogo, ciclo. |
| `test_chat_api.py` | Smoke: POST /chat retorna shape correto; session_id desconhecido cria sessão; histórico persiste entre requests. LLM mockada. |
| `test_output_parser.py` | Texto puro → type=text. JSON A2UI válido → type=a2ui. JSON malformado → erro com payload logado. JSON dentro de markdown ``` (caso de borda comum). |
| `test_sessions_store.py` | append, get, isolation entre session_ids. |

**Fora**: chamada real à OpenAI, qualidade de prompts, retry da LLM (manual/exploratório).

### Frontend (`vitest` + `@testing-library/react`)

| Arquivo | Foco |
|---|---|
| `Renderer.test.tsx` | Cada um dos 9 tipos renderiza. Id desconhecido → placeholder. Ciclo no grafo (caso passe pelo backend) limita recursão e não quebra. |
| `FormState.test.ts` | onChange atualiza dataModel pelo path. Submit retorna dataModel completo. Required preenchido → válido; faltando → inválido. |
| `catalog.test.tsx` | Cada widget renderiza campo controlado e dispara onChange. |

**Fora**: ChatPage E2E, shadcn (não é nosso código), styling.

### Como rodar

- `cd backend && uv run pytest` (ou `pytest -k schema`).
- `cd frontend && npm test`.
- Raiz: `make test` roda os dois.

## 9. Setup local

### Variáveis de ambiente

`backend/.env.example`:
```
OPENAI_API_KEY=
OPENAI_API_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o
ALLOWED_ORIGINS=http://localhost:5173
```

`frontend/.env.example`:
```
VITE_API_URL=http://localhost:8000
```

`OPENAI_API_URL` é opcional na prática — se não setar, LangChain usa o default. Está exposto desde o início para suportar Azure OpenAI, gateways internos, OpenRouter, ou LM Studio local sem mudanças de código.

### Makefile (raiz)

```makefile
.PHONY: install dev test clean

install:
	cd backend && uv sync
	cd frontend && npm install

dev:
	(cd backend && uv run uvicorn app.main:app --reload --port 8000) & \
	(cd frontend && npm run dev) & \
	wait

test:
	cd backend && uv run pytest
	cd frontend && npm test -- --run

clean:
	rm -rf backend/.venv frontend/node_modules frontend/dist
```

### Pré-requisitos

`python 3.12`, `uv`, `node 20`, `make`. Documentados no README raiz com links.

## 10. Documentação

### Estrutura

- **README raiz** — tutorial de entrada com passo-a-passo de execução e mapa do repo.
- **READMEs por subprojeto** (`backend/`, `frontend/`) — operacional: instalar, rodar, debugar, padrões locais.
- **`docs/architecture.md`** — alto nível com diagrama.
- **`docs/a2ui-protocol.md`** — peça educativa central: o que é A2UI, por que adjacency list, o que o subset cobre/não cobre, exemplos.
- **`docs/agent-design.md`** — anatomia do system prompt: personalidade, regras texto-vs-form, escolha dos few-shots, tuning tips.
- **`docs/data-flow.md`** — versão escrita do fluxo da Seção 6.
- **`docs/decisions/NNNN-*.md`** — ADRs (Michael Nygard format): Contexto / Decisão / Consequências / Alternativas. 8 ADRs iniciais cobrindo as decisões do brainstorming.
- **`docs/prompts/system-prompt-vN.md`** — versionar o system prompt como artefato, permite comparar versões e rastrear regressões.

### Comentários inline

Apenas onde o **porquê** não é óbvio. Comentário explicando o **que** o código faz é redundante com identifiers bem nomeados. Comentário de decisão não-óbvia (ex.: "usamos JSON pointer paths porque A2UI v0.8 padroniza assim") é o que permanece.

## 11. ADRs iniciais

1. **0001-monorepo-structure** — Por que duas pastas + Makefile em vez de turborepo/pnpm workspaces (mistura Python+TS torna ferramentas JS-centric pouco úteis).
2. **0002-custom-renderer-vs-sdk** — Por que renderer próprio em vez da SDK oficial Google (objetivo educativo: entender A2UI, não escondê-lo).
3. **0003-a2ui-v08-subset** — Quais 9 componentes, quais validações, por que esse recorte cobre 95% de formulários clínicos.
4. **0004-in-memory-sessions** — Por que dict em memória, não Redis/SQLite (POC; perda no restart é aceitável; interface trocável).
5. **0005-text-vs-a2ui-discrimination** — Heurística no `output_parser`, alternativas consideradas (function calling, structured output), por que o approach atual.
6. **0006-no-streaming-poc** — Por que síncrono request/response em vez de SSE/WebSocket.
7. **0007-error-as-message-not-modal** — Princípio de UX em chat: erros viram bolhas, mantém contexto.
8. **0008-langchain-vs-direct-sdk** — Por que LangChain em vez de openai-python direto (abstração de chain, manutenção de histórico, conveniência futura para tools).

## 12. Decisões consolidadas

- **Domínio**: agente copiloto para médico (B na Pergunta 1).
- **Usuário**: médico (B na Pergunta 2).
- **Conversa**: multi-turno com histórico (C na Pergunta 3).
- **LLM provider**: OpenAI, mas com `OPENAI_API_URL` configurável.
- **A2UI**: renderer próprio + catálogo enxuto custom (B na Pergunta 5), shape conforme v0.8 estável.
- **Documentação**: estrutura formal `docs/` + ADRs + READMEs (B+C na Pergunta 6).
- **Arquitetura**: POC estruturado com camadas internas claras (B nas abordagens).

## 13. Riscos & mitigações

| Risco | Mitigação |
|---|---|
| LLM gera JSON inconsistentemente | Few-shots no system prompt + 1 retry com correção + log de outputs crus para iterar prompt. |
| Catálogo backend e frontend desincronizados | ADR 0003 explicita a regra. Teste manual durante PR review. (Solução robusta: gerar TS types do Pydantic — fora do escopo do POC.) |
| Custos OpenAI durante iteração | `gpt-4o-mini` configurável via `OPENAI_MODEL` para iteração; `gpt-4o` para demos. |
| Vendor lock-in OpenAI | LangChain abstrai o provider. Trocar para Anthropic/Gemini é uma issue futura, não bloqueante. |
| A2UI v0.8 quebrar (ainda é "Public Preview") | Snapshot do schema implementado é nosso. Atualizamos quando o protocolo estabilizar — o subset é pequeno o suficiente para acompanhar. |

## 14. Próximo passo

Plano de implementação detalhado via skill `superpowers:writing-plans`, particionando em fases com checkpoints de revisão (ex.: 1. setup do monorepo + Makefile + envs; 2. backend skeleton + endpoint mock; 3. schema A2UI + validação + testes; 4. integração LangChain + system prompt v1; 5. frontend skeleton + ChatPage; 6. renderer A2UI + 9 widgets + testes; 7. fluxo end-to-end + tuning de prompt; 8. documentação `docs/` + ADRs).

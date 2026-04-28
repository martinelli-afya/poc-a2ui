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
- **TypeError na validação A2UI**: modelos pequenos (ex.: Gemma 4B) podem
  emitir `Column.children` como lista de objetos completos em vez de lista
  de IDs. O parser captura `TypeError` além de `ValidationError` e
  converte em `ParseError`, ativando o mecanismo de retry. Ver
  `output_parser.py` e o teste de regressão `test_column_children_as_dicts_raises_parse_error`.

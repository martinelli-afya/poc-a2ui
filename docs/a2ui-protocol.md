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

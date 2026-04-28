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

## Iteração 2026-04-28

**Contexto:** smoke manual contra `google/gemma-4-e4b` via LM Studio local
(`http://127.0.0.1:1234/v1`). Modelo de 4 bilhões de parâmetros.

### Casos que passaram (texto puro)

- `"Olá"` → texto fluente, tom correto: _"Bom dia. Estou à disposição..."_ (type=text).
- `"Diferença entre IECA e BRA?"` → resposta clínica detalhada com mecanismos
  de ação, exemplos e diferença de efeitos colaterais (type=text). Qualidade alta.

### Caso que falhou (geração de formulário A2UI)

- `"Monta uma anamnese cardiológica simples"` → modelo retornou JSON com
  `a2ui_version: "0.8"` e estrutura geral correta, mas com **erro estrutural
  crítico**: `Column.children` foi emitido como `[{id, component}]` (objetos
  completos de componente aninhados) em vez de `["id-string"]` (lista de IDs
  com resolução plana, conforme spec). A validação Pydantic gerou `TypeError:
  unhashable type: 'dict'` antes de conseguir criar um `ValidationError`
  convencional.
- O **retry** (segunda tentativa, com mensagem de correção) também falhou:
  o modelo repetiu o mesmo erro estrutural E o JSON veio truncado (malformado).
- Resultado final ao médico: mensagem de fallback _"Tentei gerar um formulário
  mas o resultado veio quebrado. Tenta reformular o pedido, por favor."_

### Bug de infra encontrado e corrigido

O `TypeError` escapava do bloco `except ValidationError` no `output_parser.py`,
causando HTTP 500 em vez de ativar o retry. Corrigido capturando `(ValidationError,
TypeError)`. Teste de regressão adicionado: `test_column_children_as_dicts_raises_parse_error`.

### Análise das falhas do modelo

**Falha 1 — children como objetos aninhados (não IDs)**
O prompt instrui `children: [id]` mas não exemplifica a diferença entre
_"lista de strings que são IDs"_ e _"lista de objetos componente"_. Gemma 4B
aparentemente interpola o padrão a partir do contexto geral do JSON (onde cada
componente é um objeto) e produz objetos aninhados. Um few-shot explícito com
`Column.children: ["text-1", "button-submit"]` provavelmente resolve.

**Falha 2 — JSON truncado na segunda tentativa**
Gemma 4B tem context window limitada e a mensagem de retry (histórico completo
+ instrução de correção) ultrapassa o conforto do modelo, causando geração
incompleta. Opções para v2: reduzir o prompt ou usar `max_tokens` mais
conservador no retry.

**Falha 3 — Button.child como objeto aninhado**
O `Button` também recebeu `"child": {id, component}` em vez de `"child": "text-id"`.
Mesma causa raiz da falha 1: o modelo não distingue referência por ID de
objeto inline.

### Recomendações para v2 (não implementadas nesta POC)

1. **Few-shot canônico**: incluir no prompt um exemplo completo e correto de
   anamnese mínima (2–3 campos + botão) com `children` correto. Provavelmente
   o maior ganho.
2. **Instrução negativa explícita**: adicionar após `Column.children`:
   _"Importante: children é uma lista de STRINGS (IDs), NÃO de objetos.
   Exemplo correto: `"children": ["field-nome", "btn-submit"]`"_.
3. **max_tokens no retry**: limitar a geração do retry a ~1000 tokens para
   evitar truncamento.
4. **Modelo maior**: com GPT-4o ou Claude 3.5 Sonnet, o prompt v1 funciona
   sem alterações. A falha é específica a modelos pequenos (<7B).
5. **Validação no front antes de enviar**: se o front receber JSON com
   children como objetos, poderia normalizar antes de renderizar — mas isso
   esconde o problema e não é recomendado; melhor corrigir no prompt.

## Prompt completo (v1)

```text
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
{
  "a2ui_version": "0.8",
  "surfaceId": "<slug-único-do-form>",
  "surfaceUpdate": {
    "components": [
      { "id": "<unique>", "component": { "<Type>": { ...props } } }
    ]
  },
  "dataModelUpdate": { "<field_name>": null_or_default },
  "beginRendering": { "surfaceId": "<mesmo>", "root": "<id-da-Column-raiz>" }
}
```

## Component types permitidos (9)

- `Column` — layout vertical. Props: `children: [id]`.
- `Text` — texto. Props: `text: str`, `variant: "body"|"heading"`.
- `TextField` — input texto. Props: `label`, `value: {path: "/foo"}`,
  `multiline?: bool`, `required?: bool`, `placeholder?: str`.
- `NumberInput` — Props: `label`, `value: {path}`, `min?`, `max?`, `required?`.
- `Select` — Props: `label`, `value: {path}`, `options: [{value, label}]`, `required?`.
- `RadioGroup` — mesmas props do `Select`.
- `Checkbox` — Props: `label`, `value: {path}`, `options?: [...]` (multi-select).
- `DateTimeInput` — Props: `label`, `value: {path}`, `enable_date?`, `enable_time?`.
- `Button` — Props: `child: <id-de-Text>`, `action: {name: "submit_form"}`.

## Regras estritas

- IDs únicos dentro do form.
- `beginRendering.root` referencia o `Column` que envolve tudo.
- Toda `value: {path: "/x"}` deve ter `x` em `dataModelUpdate`.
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
```

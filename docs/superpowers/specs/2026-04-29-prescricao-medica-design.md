# Prescrição Médica como componente A2UI de domínio

**Status**: design aprovado · 2026-04-29
**Antecede**: plano de implementação (writing-plans)
**Premissa**: spec do POC original em `2026-04-27-poc-richform-design.md` continua válida

## Contexto

O POC `poc-richform` entrega A2UI v0.8 com um catálogo de 9 primitivas
(Column, Text, TextField, NumberInput, Select, RadioGroup, Checkbox,
DateTimeInput, Button). A LLM gera o payload a cada turno, escolhendo
livremente como compor primitivas para anamnese, prescrição etc.

A documentação oficial do A2UI (https://a2ui.org/concepts/components/)
trata o catálogo como um JSON Schema descrevendo componentes, e
explicitamente convida cada cliente a declarar seu próprio catálogo
de componentes — incluindo **componentes de domínio** que encapsulam
a estrutura interna de uma entidade do negócio.

Este design dá o primeiro passo nessa direção: introduzir
`Prescription` como componente de domínio do POC, com vocabulário
clínico encapsulado e contrato sobre o sub-objeto que ele edita no
dataModel.

## Decisões fixadas no brainstorming

- **C2 — Componente de domínio.** A LLM emite um único nó
  `{"component": {"Prescription": {...}}}`; o renderer expande
  internamente os 5 campos clínicos. Não é um wrapper com filhos por
  slot, nem uma composição de primitivas no payload.
- **Um item por formulário.** Receituário com múltiplos medicamentos
  fica fora do escopo desta iteração — múltiplas prescrições viram
  problema de conversação (a LLM gera vários forms ao longo do diálogo),
  não problema de UI dinâmica.
- **Listas controladas no frontend.** Frequência, via, unidade de
  dose e unidade de duração são parte do design system encapsulado
  pelo widget `Prescription` — hard-coded em constantes do React.
  A LLM não as carrega no payload; não pode inventar opção fora da
  allowlist.
- **JSON pointer multinível.** `ValuePath` ganha suporte real a paths
  aninhados (`/prescription/medication`). Backend valida que cada path
  resolve em `dataModelUpdate`. Frontend `FormState` ganha helpers
  `getByPath`/`setByPath` recursivos. Investimento que paga para
  futuros componentes de domínio.
- **Forma D — base path único + sub-chaves canônicas.** O componente
  carrega só `value: {path}` e `label?`; o sub-objeto canônico vive
  no dataModel sob o path declarado. Sub-chaves (`medication`, `dose`,
  `doseUnit`, `frequency`, `route`, `duration`, `durationUnit`) são
  parte do contrato do componente, declaradas no spec, no widget e no
  validador.
- **Escopo in-memory.** Sem novo store, sem endpoint de prescrições,
  sem DB. "Persistível" significa shape canônico pronto pra
  serialização. "Edição" significa o renderer carregar
  `dataModelUpdate.prescription` pré-populado quando o agent injetar
  valores anteriores — mecanismo já existente, agora estendido a
  sub-objetos.
- **Catálogo backend evolui para registry tipado.** `frozenset[str]`
  vira `dict[str, ComponentSpec]`. Primitivos ganham specs triviais.
  `Prescription` é o primeiro spec com props_model + validate_data.
  Validação por componente sai do `if/elif` em `validate_graph` e
  passa a viver no spec de cada tipo.

## Defaults clínicos

**Required:** `medication`, `dose`, `doseUnit`, `frequency`, `route`.
**Opcional:** `duration`, `durationUnit` (uso contínuo é caso real).

**Frequência:** `1x ao dia`, `2x ao dia (12/12h)`, `3x ao dia (8/8h)`,
`4x ao dia (6/6h)`, `de 4 em 4 horas`, `SOS (se necessário)`,
`dose única`.

**Via de administração:** `Oral`, `Sublingual`, `Endovenosa (IV)`,
`Intramuscular (IM)`, `Subcutânea (SC)`, `Tópica`, `Inalatória`,
`Retal`.

**Unidade de dose:** `mg`, `g`, `mcg`, `ml`, `UI`, `gotas`,
`comprimido(s)`.

**Unidade de duração:** `dias`, `semanas`, `meses`, `uso contínuo`.

**Validação backend:** `frequency`/`route`/`doseUnit`/`durationUnit`
(quando não-null) ∈ allowlists; `dose > 0`; `duration > 0` se não-null;
sub-chaves desconhecidas rejeitadas.

## Arquitetura

### Backend — catálogo como registry

`backend/app/a2ui/catalog.py` deixa de exportar apenas `frozenset[str]`
e passa a expor `COMPONENT_REGISTRY: dict[str, ComponentSpec]`.
`ALLOWED_COMPONENT_TYPES` continua disponível como derivado para
compatibilidade.

```
backend/app/a2ui/
├── __init__.py
├── catalog.py              # alterado: REGISTRY + ALLOWED derivado
├── schema.py               # alterado: ValuePath multinível, validate_graph delega ao spec
└── components/
    ├── __init__.py         # novo: ComponentSpec, REGISTRY assemblage
    ├── _primitives.py      # novo: specs triviais para os 9 tipos atuais
    └── prescription.py     # novo: listas controladas + spec do Prescription
```

`ComponentSpec` (forma):

```python
@dataclass(frozen=True)
class ComponentSpec:
    type_name: str
    props_model: type[BaseModel] | None = None    # valida `component[type]` props
    data_keys: tuple[str, ...] | None = None      # sub-chaves canônicas, se houver
    validate_data: Callable[[Any], None] | None = None  # valida o sub-objeto no dataModel
```

`prescription.py` declara:

- Constantes `FREQUENCIES`, `ROUTES`, `DOSE_UNITS`, `DURATION_UNITS`
  (tuplas `(value, label)`, formato `Option`).
- Conjuntos `_FREQUENCY_VALUES` etc. para lookup O(1).
- `PrescriptionProps(BaseModel)`: `value: ValuePath`,
  `label: str = "Prescrição médica"`.
- `DATA_KEYS = ("medication", "dose", "doseUnit", "frequency", "route", "duration", "durationUnit")`.
- `REQUIRED_KEYS = ("medication", "dose", "doseUnit", "frequency", "route")`.
- `validate_data(submodel)`:
  - `isinstance(submodel, dict)` — caso contrário `ValueError`.
  - Sub-objeto `{}` aceito (campos serão preenchidos pelo médico).
  - Toda chave presente em `submodel` deve pertencer a `DATA_KEYS`
    — sub-chaves desconhecidas são rejeitadas (ex.: `{"foo": "bar"}`
    falha; `{}` passa).
  - Quando uma chave de allowlist (`frequency`, `route`, `doseUnit`,
    `durationUnit`) é não-null, seu valor deve estar na allowlist.
  - `dose > 0` quando não-null.
  - `duration > 0` quando não-null.
- `SPEC = ComponentSpec(...)`.

### Backend — `schema.py`

- `ValuePath.path` regex:
  `^/[a-zA-Z_][a-zA-Z0-9_]*(/[a-zA-Z_][a-zA-Z0-9_]*)*$`.
- `Component.validate_component_shape` continua igual (já checa nome
  contra `ALLOWED_COMPONENT_TYPES`, agora derivado do registry).
- `A2UIPayload.validate_graph`, depois das validações estruturais
  existentes, faz duas etapas novas:
  1. Para cada componente, se `spec.props_model` ≠ None, valida props.
  2. Para cada componente, se `spec.validate_data` ≠ None:
     - Resolve `value.path` no `dataModelUpdate` via helper
       `_resolve_path`.
     - Verifica que o caminho existe (não inventa nó).
     - Chama `spec.validate_data(submodel)`.
- `validate_graph` só roda em payloads vindos da LLM (caminho de
  geração: `output_parser → A2UIPayload.model_validate`). Submissões
  do médico (`action`) não passam por `A2UIPayload`, portanto não
  são revalidadas — UX no front + interpretação da LLM cuidam de
  required vazio.
- Helpers privados:
  - `_resolve_path(data: dict, path: str) -> Any` — split por `/`,
    walk por níveis, retorna leaf ou levanta `ValueError` se algum
    nível intermediário não for dict.
  - `_validate_path_exists(data, path) -> None` — wrapper que rejeita
    paths sem destino. Aplicado a todos os componentes que carregam
    `value: {path}` (não só os com spec custom).

### Backend — `output_parser.py`

Hoje captura `(ValidationError, TypeError)`. Estende para incluir
`ValueError` (validators levantam isso para erros semânticos).
Mensagem de retry passa o erro literal pra LLM como antes.

### Backend — `prompts.py`

- Importa de `app.a2ui.components.prescription` as constantes.
  Single source of truth: o prompt e o validador leem da mesma lista.
- Seção nova "## Componente de domínio: `Prescription`":
  - Quando usar (médico pediu prescrição, cenário envolve medicação).
  - Shape do payload (forma D, exemplo curto inline).
  - Sub-chaves canônicas e tipos esperados.
  - Listas válidas (interpoladas das constantes — `", ".join(...)`).
  - Required vs opcional.
- Few-shot completo ao final do prompt: turno do médico
  ("monta uma prescrição de amoxicilina") → payload A2UI usando
  `Prescription`.
- `serialize_action_message` ganha tratamento de valor `dict`: itera
  o sub-objeto e renderiza linha-a-linha indentada
  (`  - medication: ...`). Sem dict ainda chama `str()`. Recursão
  limitada a 2 níveis (suficiente para sub-objetos de domínio).
- Cópia humana em `docs/prompts/system-prompt-v2.md`.

### Frontend — `FormState.ts`

`getByPath(path)`: split por `/`, walk por níveis, retorna leaf ou
`undefined`.
`setByPath(path, value)`: split por `/`, walk imutável criando
objetos intermediários conforme necessário, retorna novo state.
`useFormStateValue(state, path)` continua sendo a API pública.
Backward compatible: paths de 1 nível seguem funcionando.

### Frontend — `widgets/Prescription.tsx`

- Constantes `FREQUENCIES`, `ROUTES`, `DOSE_UNITS`, `DURATION_UNITS`
  espelhando o backend. Sincronia manual, igual ao catálogo
  (registrar nota no widget).
- Lê o sub-objeto via `useFormStateValue(formState, props.value.path)`.
  Se `undefined`, usa `{}` como base.
- Helper interno `setSubKey(key, val)`: produz novo sub-objeto
  imutável e empurra para FormState via `setValue`.
- Layout:
  - Rótulo grande (default "Prescrição médica" ou `props.label`).
  - `Column` interno:
    - `TextField` Medicamento (required).
    - Linha (flex Tailwind) com `NumberInput` Dose + `Select` doseUnit
      (ambos required).
    - `Select` Frequência (required).
    - `Select` Via (required).
    - Linha com `NumberInput` Duração + `Select` durationUnit
      (opcional, label "Duração (opcional)").
- Subwidgets são HTML/shadcn direto (não reutiliza widgets A2UI —
  esses esperam `ValuePath` por fora).
- Required: asterisco vermelho no label, `required` HTML5 no input.
  Sem mensagens de erro custom (alinhado ao padrão atual do POC,
  ADR 0007).

### Frontend — `types.ts`, `catalog.tsx`

- `PrescriptionProps = { label?: string; value: ValuePath }` em
  `types.ts`.
- `'Prescription'` adicionado à constante
  `ALLOWED_COMPONENT_TYPES`.
- `CATALOG['Prescription'] = Prescription` em `catalog.tsx`.
- `widgets.test.tsx` ganha `Prescription` ao caso "todo tipo do
  catálogo tem widget".

## Fluxo de dados

### Geração

```
Médico: "preciso prescrever amoxicilina"
   │
   ▼
agent/graph.py → ChatOpenAI (prompt v2)
   │
   ▼
Output bruto (esperado):
{
  "a2ui_version": "0.8",
  "surfaceId": "rx-amox-1",
  "surfaceUpdate": {"components": [
    {"id":"root","component":{"Column":{"children":["rx","submit"]}}},
    {"id":"rx","component":{"Prescription":{"value":{"path":"/prescription"}}}},
    {"id":"submit","component":{"Button":{"child":"lbl","action":{"name":"submit_form"}}}},
    {"id":"lbl","component":{"Text":{"text":"Salvar prescrição"}}}
  ]},
  "dataModelUpdate": {"prescription": {
    "medication": "Amoxicilina",
    "dose": 500, "doseUnit": "mg",
    "frequency": "3x ao dia (8/8h)",
    "route": "Oral",
    "duration": 7, "durationUnit": "dias"
  }},
  "beginRendering": {"surfaceId":"rx-amox-1","root":"root"}
}
   │
   ▼
output_parser → A2UIPayload.model_validate
   │  Pydantic: shape OK
   │  validate_graph: structural (IDs, refs, ciclos) OK
   │  spec.props_model.validate(props) OK
   │  _validate_path_exists OK
   │  spec.validate_data(submodel) → checa allowlists/ranges
   │
   ▼
ChatResponse{type:"a2ui", payload}
```

A LLM pode pré-popular sugestões (caso acima) ou enviar sub-objeto
vazio (`{"medication":"","dose":null,...}`) para o médico preencher.
Ambos passam — sub-chaves obrigatórias **vazias/null são aceitas no
payload de geração**, só são exigidas conceitualmente na submissão
(validação de submissão é UX no front + interpretação da LLM, não
hard-fail no backend).

### Render

```
createFormState(payload.dataModelUpdate)
   │
   ▼
RenderNode("root") → Column → renderChildren
   │
   └─ RenderNode("rx") → Prescription widget
         ├─ useFormStateValue(formState, "/prescription") → sub-objeto
         ├─ TextField Medicamento + onChange setSubKey("medication", ...)
         ├─ NumberInput Dose + Select doseUnit
         ├─ Select Frequency
         ├─ Select Route
         └─ NumberInput Duration + Select durationUnit (opcional)
```

Edição é gratuita: `dataModelUpdate.prescription` pré-populado
aparece nos campos via `useFormStateValue`.

### Submit

```
Médico clica Botão "submit_form"
   │
   ▼
Renderer.onSubmit("submit_form", formState.snapshot())
   │  snapshot() = dataModel inteiro:
   │  {"prescription": {"medication": "Amoxicilina", ...}}
   │
   ▼
POST /chat com action_name=submit_form, dataModel
   │
   ▼
agent/graph._to_langchain_messages → serialize_action_message
   │  Texto:
   │  [Form submission] Surface 'rx-amox-1':
   │  - prescription:
   │      - medication: Amoxicilina
   │      - dose: 500
   │      - doseUnit: mg
   │      - frequency: 3x ao dia (8/8h)
   │      - route: Oral
   │      - duration: 7
   │      - durationUnit: dias
   │
   ▼
LLM responde texto ou outro form
```

### Edição (in-memory)

```
LLM tem no histórico:
  user (action submit) — prescrição completa
  assistant — "Prescrição registrada"
  user — "ajusta a duração pra 10 dias"
   │
   ▼
LLM gera novo A2UI com mesmo shape, dataModelUpdate.prescription
       igual ao anterior + duration=10
   │
   ▼
Renderer monta form pré-populado, médico revisa, submete novamente
```

A "memória" da prescrição vive no histórico da conversa. Se a LLM
esquecer um campo, o renderer mostra subcampo vazio (comportamento
esperado para POC).

## Tratamento de erros

| Origem | Ação |
|---|---|
| LLM emite payload com shape A2UI inválido | Path atual: parser → 1 retry → fallback texto |
| LLM emite props de `Prescription` inválidas | `PrescriptionProps.model_validate` → `ValidationError` → retry |
| LLM emite sub-objeto fora do contrato (allowlist, dose ≤ 0, sub-chave desconhecida) | `validate_data` → `ValueError` → retry |
| LLM aponta `value.path` para nó inexistente no dataModel | `_validate_path_exists` → `ValueError` → retry |
| Path multinível com nível intermediário ausente ou não-dict | `_resolve_path` → `ValueError` → retry |
| Médico submete form com required vazio | UX HTML5 (`required` + asterisco). Backend não bloqueia; a LLM pede o que faltou em texto na próxima volta |
| Sub-objeto malformado chega ao widget (caso de bug) | Widget assume `{}` ou ignora valor inválido em sub-chave; nunca crasha |
| Backend manda `Prescription`, frontend não tem widget | Placeholder vermelho inline (já é o padrão) |

## Testes

**Backend — `app/a2ui/`**

- `tests/a2ui/test_value_path.py` — regex multinível: 1, 2, 3+ níveis;
  `""`, `"/"`, `"foo"`, `"/foo/"`, `"/123"` rejeitados.
- `tests/a2ui/test_path_resolution.py` — `_resolve_path` /
  `_validate_path_exists`: encontra a 1, 2, 3 níveis; `None`
  intermediário rejeita; chave inexistente rejeita; escalar onde
  caminho continua rejeita.
- `tests/a2ui/components/test_prescription_props.py` —
  `PrescriptionProps`: aceita `{value: {path}, label?}`, rejeita
  props extras, rejeita `value` ausente.
- `tests/a2ui/components/test_prescription_data.py` —
  `validate_data`:
  - sub-objeto vazio aceito.
  - todas required presentes válidas: aceita.
  - `frequency`/`route`/`doseUnit`/`durationUnit` fora da allowlist:
    rejeita.
  - `dose ≤ 0`: rejeita.
  - `duration ≤ 0` quando não-null: rejeita.
  - sub-objeto não-dict: rejeita.
  - sub-chave desconhecida: rejeita.
- `tests/a2ui/test_schema_prescription.py` — payload inteiro com
  `Prescription`: passa; payload com path quebrado: rejeita; payload
  com `Prescription` sem `dataModelUpdate.prescription`: rejeita.
- `tests/a2ui/test_registry.py` — registry contém os 9 primitivos +
  `Prescription`; `ALLOWED_COMPONENT_TYPES == frozenset(REGISTRY.keys())`.

**Backend — `app/agent/`**

- `tests/agent/test_serialize_action.py` — caso com sub-objeto:
  `dataModel = {"prescription": {...}}` produz texto indentado.
- `tests/agent/test_output_parser.py` — payload `Prescription` válido
  passa; payload com `frequency` inválida cai em retry; payload com
  path quebrado cai em retry; parser captura `ValueError` (regression).

**Frontend — `src/a2ui/`**

- `FormState.test.ts` — paths multinível: get/set leaf; `setByPath`
  imutável; sub-objetos não tocados preservados; submeter `/a` quando
  só `/a/b` foi escrito retorna sub-objeto inteiro.
- `widgets/Prescription.test.tsx` — novo:
  - Sub-objeto pré-populado: campos aparecem com valores.
  - Sub-objeto vazio: campos em branco.
  - Editar Medicamento atualiza
    `formState.snapshot().prescription.medication`.
  - Trocar Frequência atualiza sub-chave.
  - Editar Dose preserva draft local "1." (mesmo padrão do
    `NumberInput` atual).
  - Asteriscos required apenas nos 5 obrigatórios.
- `widgets/widgets.test.tsx` — `Prescription` no caso "todo tipo do
  catálogo tem widget".
- `Renderer.test.tsx` — payload com `Prescription` no `Column` raiz
  renderiza sem placeholder vermelho.

**Smoke / integração leve**

- Backend: teste de geração com LLM **mockada** retornando o
  few-shot da prescrição → passa pelo parser → devolve
  `ChatResponse{type:"a2ui"}` com `Prescription` em
  `surfaceUpdate.components`. Sem chamar OpenAI real.

**Invariantes (não métrica de coverage%)**

- Toda `frequency`/`route`/`doseUnit`/`durationUnit` que sai do
  validador está na allowlist correspondente.
- Toda submissão do front retorna sub-objeto canônico no shape
  declarado em `DATA_KEYS`.
- Retry da LLM dispara em qualquer modo de falha de `Prescription`.
- Nenhum teste depende de chamar a LLM real.

## Fora do escopo

- Receituário com múltiplos medicamentos no mesmo formulário.
- Persistência em DB (sem mudança ao status quo in-memory).
- Endpoint `/sessions/{id}/prescriptions` ou store dedicado.
- Autocomplete de medicamento (TextField simples por enquanto).
- Validação contextual por especialidade ou paciente.
- Publicação do catálogo como JSON Schema externo (Abordagem 3
  rejeitada no brainstorming).
- Frontend registry de specs (escopo enxuto — só backend tem
  registry; front conhece os widgets que renderiza).

## Padrão para componentes de domínio futuros

A introdução de `Prescription` cria um padrão replicável. Para
adicionar `Anamnese`, `LabRequest`, `VitalSigns` etc.:

1. Criar `backend/app/a2ui/components/<nome>.py` declarando
   constantes de domínio, `PropsModel`, `DATA_KEYS`,
   `REQUIRED_KEYS`, `validate_data`, `SPEC`.
2. Registrar `SPEC` em `components/__init__.py`.
3. Adicionar seção no system prompt importando das constantes do
   módulo (single source of truth).
4. Adicionar few-shot relevante.
5. Adicionar tipo no `frontend/src/a2ui/types.ts`.
6. Criar `frontend/src/a2ui/widgets/<Nome>.tsx` consumindo
   `value: {path}` único e gerenciando sub-objeto via `useFormStateValue`
   + helper `setSubKey`.
7. Registrar widget em `frontend/src/a2ui/catalog.tsx`.
8. Cobrir com testes equivalentes aos de `Prescription`.

Cada novo componente é arquivo novo + entrada no registry — sem
mexer em `validate_graph`, `output_parser`, `Renderer` ou `FormState`.

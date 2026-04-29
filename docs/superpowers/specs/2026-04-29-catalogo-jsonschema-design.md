# Catálogo A2UI externalizado em JSON Schema

**Status**: design aprovado · 2026-04-29
**Antecede**: plano de implementação (writing-plans)
**Premissa**: Sprint 1 (`2026-04-29-prescricao-medica-design.md`) entregue e mergeado em `main` (commit `c42e852`, tag `0.1` no estado anterior).
**Sucessor**: spec do segundo componente de domínio (`LabRequest`) virá depois deste merger, exercitando o padrão novo.

## Contexto

O Sprint 1 introduziu `Prescription` como primeiro componente A2UI de
domínio. A implementação ficou em código Python: constantes de
vocabulário (`FREQUENCIES`, `ROUTES`, ...) em `prescription.py`,
modelo Pydantic `PrescriptionProps`, validador `validate_data`. O
mesmo vocabulário foi espelhado manualmente em TypeScript no widget
React (`PRESCRIPTION_FREQUENCIES`, etc.). System prompt v2 interpola
as constantes Python por f-string.

A documentação oficial do A2UI
(https://a2ui.org/concepts/components/) e o sample
`samples/agent/adk/restaurant_finder` da Google estabelecem padrão
diferente: **catálogo é JSON Schema**. O `A2uiSchemaManager.generate_system_prompt(include_schema=True)`
consome o JSON, gera o system prompt como texto, e a mesma fonte
serve à validação backend e ao consumo frontend.

Esta migração externaliza o catálogo do POC para JSON Schema 2020-12,
seguindo o espírito do padrão Google sem a obrigação de adotar a lib
oficial `a2ui-python` (que é v0.9-only e quebraria o payload format
do POC v0.8 — migração v0.9 fica como spec separado).

## Decisões fixadas no brainstorming

- **Implementação própria, mantém v0.8** (Pergunta 1, opção b). A
  lib oficial Google é v0.9-only; subir pra v0.9 quebra payload
  format do POC. Implementação própria seguindo o padrão (JSON
  Schema externalizado) preserva v0.8 e o resto do trabalho do
  Sprint 1.
- **Migrar todo o catálogo** (Pergunta 2, opção c). Primitivos
  ganham declaração stub no JSON; componentes de domínio têm
  `props` + `data` completos. Catálogo 100% data-driven.
- **JSON Schema 2020-12 simplificado** (Pergunta 3, opção b). Usa
  `type`, `enum`, `properties`, `required`, `exclusiveMinimum`,
  `additionalProperties`, `oneOf`, `$ref`, `description`,
  `examples`, `default`. Não usa `allOf`/`oneOf+discriminator` na
  raiz porque a estrutura nossa não exige polimorfismo.
- **Localização: `catalog/v0_8/catalog.json` no root** (Pergunta 4,
  opção a). Diretório novo, fora de `backend/` e `frontend/` —
  catálogo é o protocolo entre os dois, não pertence a nenhum.
  Versionamento por subpasta (espelha
  `specification/v0_X/` da Google).
- **JSON Schema cobre 100% das regras de validação** (Pergunta 5,
  opção a). `validate_data` Python e `PrescriptionProps` Pydantic
  são deletados. Quando uma regra "complexa demais para JSON
  Schema" aparecer, criamos `validate_data` *naquele momento* —
  YAGNI até lá.
- **Auto-gerador modular do prompt** (Pergunta 6, opção a). Novo
  `prompt_builder.py` com `build_system_prompt(catalog) -> str`.
  Estrutura externa do prompt continua texto fixo no Python; blocos
  por componente de domínio são gerados iterando o JSON. Adicionar
  componente novo = editar 1 arquivo JSON, ZERO mudança em código
  do prompt.
- **Frontend lê JSON via runtime helpers** (Pergunta 7, opção a).
  `catalog_loader.ts` exporta `ALLOWED_COMPONENT_TYPES`, `getEnum`,
  `getDomainComponents`, `getRequiredOnSubmit`. Sem geração estática
  de tipos TS (tipos perdem narrowing literal — aceitável pra POC).
- **Examples inline no schema** (default da Pergunta 8). Cada
  componente declara `examples` como array de
  `{userMessage, payload}`. Few-shots são parte do contrato do
  componente, não arquivos separados.
- **Big bang num único spec/PR, com plano de commits ordenados**
  (Pergunta 9, abordagem 1). Suíte verde a cada commit; janela em
  que código velho e novo coexistem é restrita ao plano, não ao
  produto.

## Arquitetura

### Antes (Sprint 1)

```
Constantes Python (FREQUENCIES, ROUTES, ...) ── lê ──▶ validate_data
                                              └─ lê ──▶ system prompt (interpolação)

Constantes TS (PRESCRIPTION_FREQUENCIES, ...) ── lê ──▶ widget Prescription.tsx

Drift detectado por ADR 0003 + sincronização manual.
```

### Depois (esta migração)

```
catalog/v0_8/catalog.json    (single source of truth — JSON Schema 2020-12)
       │
       ├─▶ backend/app/a2ui/catalog_loader.py
       │      │
       │      ├─▶ COMPONENT_REGISTRY (dict[str, ComponentSpec])
       │      ├─▶ ALLOWED_COMPONENT_TYPES (frozenset derivado)
       │      └─▶ A2UI_VERSION (lido do JSON)
       │             │
       │             └─▶ schema.py validate_graph chama jsonschema.validate
       │
       ├─▶ backend/app/agent/prompt_builder.py
       │      │
       │      └─▶ build_system_prompt(catalog) → texto interpolado
       │             │
       │             └─▶ prompts.py: SYSTEM_PROMPT = build_system_prompt(load_catalog())
       │
       └─▶ frontend/src/a2ui/catalog_loader.ts (Vite alias @catalog)
              │
              ├─▶ ALLOWED_COMPONENT_TYPES, getEnum, getDomainComponents, getRequiredOnSubmit
              │
              └─▶ widgets/Prescription.tsx usa getEnum em vez de constantes hard-coded
```

**Princípios:**

1. **JSON é dado, não código.** Adicionar componente novo
   (LabRequest) = editar 1 arquivo.
2. **Validação delegada à `jsonschema` lib.** `validate_data`
   Python, `PrescriptionProps` Pydantic e constantes
   `FREQUENCIES`/`ROUTES`/etc. são deletados.
3. **Prompt é gerado, não escrito.** Mudou enum no JSON → próximo
   `import prompts.SYSTEM_PROMPT` reflete.
4. **Frontend é leitor passivo.** Sem build step extra.
5. **Catálogo de widgets React continua hard-coded.**
   `frontend/src/a2ui/catalog.tsx` mapeia `type_name → React.Component`.
   Drift catalog↔registry detectado mecanicamente pelo
   `widgets.test.tsx`.
6. **Pydantic preservado para o envelope A2UI.** `A2UIPayload`,
   `Component`, `ValuePath` continuam Pydantic — contratos de
   transporte. Validação de conteúdo (props + data por componente)
   sai deles e vai pra `jsonschema.validate`.
7. **Big bang num spec, plano com commits ordenados.** Suíte verde
   a cada commit (provado no Sprint 1).
8. **Versionamento previsto.** `catalog/v0_8/` deixa óbvio onde
   futuras versões moram.

## Estrutura do JSON Schema

`catalog/v0_8/catalog.json`:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "version": "0.8",
  "$defs": {
    "ValuePath": {
      "type": "object",
      "properties": {
        "path": {
          "type": "string",
          "pattern": "^/[a-zA-Z_][a-zA-Z0-9_]*(/[a-zA-Z_][a-zA-Z0-9_]*)*$"
        }
      },
      "required": ["path"],
      "additionalProperties": false
    },
    "Option": {
      "type": "object",
      "properties": {
        "value": { "type": "string" },
        "label": { "type": "string" }
      },
      "required": ["value", "label"]
    }
  },
  "components": {
    "Column": {
      "props": {
        "type": "object",
        "properties": {
          "children": { "type": "array", "items": { "type": "string" } }
        },
        "required": ["children"],
        "additionalProperties": false
      }
    },
    "Text": {
      "props": {
        "type": "object",
        "properties": {
          "text": { "type": "string" },
          "variant": { "enum": ["body", "heading"] }
        },
        "required": ["text"],
        "additionalProperties": false
      }
    },
    "TextField": {
      "props": {
        "type": "object",
        "properties": {
          "label": { "type": "string" },
          "value": { "$ref": "#/$defs/ValuePath" },
          "multiline": { "type": "boolean" },
          "required": { "type": "boolean" },
          "placeholder": { "type": "string" }
        },
        "required": ["label", "value"],
        "additionalProperties": false
      }
    },
    "NumberInput": {
      "props": {
        "type": "object",
        "properties": {
          "label": { "type": "string" },
          "value": { "$ref": "#/$defs/ValuePath" },
          "min": { "type": "number" },
          "max": { "type": "number" },
          "required": { "type": "boolean" }
        },
        "required": ["label", "value"],
        "additionalProperties": false
      }
    },
    "Select": {
      "props": {
        "type": "object",
        "properties": {
          "label": { "type": "string" },
          "value": { "$ref": "#/$defs/ValuePath" },
          "options": { "type": "array", "items": { "$ref": "#/$defs/Option" } },
          "required": { "type": "boolean" }
        },
        "required": ["label", "value", "options"],
        "additionalProperties": false
      }
    },
    "RadioGroup": {
      "props": {
        "type": "object",
        "properties": {
          "label": { "type": "string" },
          "value": { "$ref": "#/$defs/ValuePath" },
          "options": { "type": "array", "items": { "$ref": "#/$defs/Option" } },
          "required": { "type": "boolean" }
        },
        "required": ["label", "value", "options"],
        "additionalProperties": false
      }
    },
    "Checkbox": {
      "props": {
        "type": "object",
        "properties": {
          "label": { "type": "string" },
          "value": { "$ref": "#/$defs/ValuePath" },
          "options": { "type": "array", "items": { "$ref": "#/$defs/Option" } },
          "required": { "type": "boolean" }
        },
        "required": ["label", "value"],
        "additionalProperties": false
      }
    },
    "DateTimeInput": {
      "props": {
        "type": "object",
        "properties": {
          "label": { "type": "string" },
          "value": { "$ref": "#/$defs/ValuePath" },
          "enable_date": { "type": "boolean" },
          "enable_time": { "type": "boolean" }
        },
        "required": ["label", "value"],
        "additionalProperties": false
      }
    },
    "Button": {
      "props": {
        "type": "object",
        "properties": {
          "child": { "type": "string" },
          "action": {
            "type": "object",
            "properties": { "name": { "type": "string" } },
            "required": ["name"]
          }
        },
        "required": ["child", "action"],
        "additionalProperties": false
      }
    },
    "Prescription": {
      "description": "Componente de domínio: prescrição médica (1 medicamento por formulário).",
      "props": {
        "type": "object",
        "properties": {
          "value": { "$ref": "#/$defs/ValuePath" },
          "label": { "type": "string", "default": "Prescrição médica" }
        },
        "required": ["value"],
        "additionalProperties": false
      },
      "data": {
        "type": "object",
        "properties": {
          "medication": { "type": "string" },
          "dose": { "type": "number", "exclusiveMinimum": 0 },
          "doseUnit": {
            "type": "string",
            "enum": ["mg", "g", "mcg", "ml", "UI", "gotas", "comprimido(s)"]
          },
          "frequency": {
            "type": "string",
            "enum": [
              "1x ao dia",
              "2x ao dia (12/12h)",
              "3x ao dia (8/8h)",
              "4x ao dia (6/6h)",
              "de 4 em 4 horas",
              "SOS (se necessário)",
              "dose única"
            ]
          },
          "route": {
            "type": "string",
            "enum": [
              "Oral",
              "Sublingual",
              "Endovenosa (IV)",
              "Intramuscular (IM)",
              "Subcutânea (SC)",
              "Tópica",
              "Inalatória",
              "Retal"
            ]
          },
          "duration": {
            "oneOf": [
              { "type": "number", "exclusiveMinimum": 0 },
              { "type": "null" }
            ]
          },
          "durationUnit": {
            "oneOf": [
              { "type": "string", "enum": ["dias", "semanas", "meses", "uso contínuo"] },
              { "type": "null" }
            ]
          }
        },
        "additionalProperties": false
      },
      "requiredOnSubmit": ["medication", "dose", "doseUnit", "frequency", "route"],
      "examples": [
        {
          "userMessage": "monta uma prescrição de amoxicilina 500mg pra ITU adulta",
          "payload": {
            "a2ui_version": "0.8",
            "surfaceId": "rx-amox-1",
            "surfaceUpdate": {
              "components": [
                { "id": "root", "component": { "Column": { "children": ["rx", "submit"] } } },
                { "id": "rx", "component": { "Prescription": { "value": { "path": "/prescription" } } } },
                { "id": "submit", "component": { "Button": { "child": "lbl", "action": { "name": "submit_form" } } } },
                { "id": "lbl", "component": { "Text": { "text": "Salvar prescrição" } } }
              ]
            },
            "dataModelUpdate": {
              "prescription": {
                "medication": "Amoxicilina",
                "dose": 500, "doseUnit": "mg",
                "frequency": "3x ao dia (8/8h)",
                "route": "Oral",
                "duration": 7, "durationUnit": "dias"
              }
            },
            "beginRendering": { "surfaceId": "rx-amox-1", "root": "root" }
          }
        }
      ]
    }
  }
}
```

**Convenções:**
- Componente sem `data` é primitivo. Componente com `data` é
  componente de domínio.
- `requiredOnSubmit` é nosso campo (extension JSON Schema). Usado
  pelo frontend (`required` HTML5 + asterisco). Backend ignora —
  validação de submissão é UX no front, não validação do payload da
  LLM.
- `examples` é array JSON Schema 2020-12 padrão. Cada item é nosso
  shape `{userMessage, payload}`.

## Componentes (cada arquivo novo ou alterado)

**`catalog/v0_8/catalog.json` (novo)** — single source of truth
descrito acima.

**`backend/pyproject.toml` (alterado)** — adiciona dep `jsonschema`.

**`backend/app/a2ui/catalog_loader.py` (novo)** — lê o JSON, expõe
registry e helpers:

```python
import json
from pathlib import Path
from typing import Final
from app.a2ui.components._spec import ComponentSpec

_CATALOG_PATH = Path(__file__).resolve().parents[3] / "catalog" / "v0_8" / "catalog.json"


def _load() -> dict:
    return json.loads(_CATALOG_PATH.read_text())


_CATALOG: Final[dict] = _load()
A2UI_VERSION: Final[str] = _CATALOG["version"]


def _build_registry() -> dict[str, ComponentSpec]:
    out: dict[str, ComponentSpec] = {}
    for name, defn in _CATALOG["components"].items():
        out[name] = ComponentSpec(
            type_name=name,
            props_schema=defn.get("props"),
            data_schema=defn.get("data"),
            required_on_submit=tuple(defn.get("requiredOnSubmit", ())),
            examples=tuple(defn.get("examples", ())),
            description=defn.get("description"),
        )
    return out


COMPONENT_REGISTRY: Final[dict[str, ComponentSpec]] = _build_registry()
ALLOWED_COMPONENT_TYPES: Final[frozenset[str]] = frozenset(COMPONENT_REGISTRY.keys())
CATALOG: Final[dict] = _CATALOG
```

**`backend/app/a2ui/components/_spec.py` (alterado)** —
`ComponentSpec` muda forma:

```python
@dataclass(frozen=True)
class ComponentSpec:
    type_name: str
    props_schema: dict | None = None
    data_schema: dict | None = None
    required_on_submit: tuple[str, ...] | None = None
    examples: tuple[dict, ...] | None = None
    description: str | None = None
```

Sem mais `props_model`, `validate_data`, `data_keys`.

**`backend/app/a2ui/catalog.py` (alterado)** — vira shim:

```python
from app.a2ui.catalog_loader import (
    COMPONENT_REGISTRY,
    ALLOWED_COMPONENT_TYPES,
    A2UI_VERSION,
    CATALOG,
)
```

Preserva imports `from app.a2ui.catalog import ALLOWED_COMPONENT_TYPES`
existentes em `schema.py` e `prompts.py`.

**`backend/app/a2ui/components/__init__.py` (alterado)** — simplifica:

```python
from app.a2ui.components._spec import ComponentSpec
from app.a2ui.catalog_loader import COMPONENT_REGISTRY as REGISTRY

__all__ = ["ComponentSpec", "REGISTRY"]
```

**`backend/app/a2ui/components/_primitives.py` (deletado)** —
informação migrou pro JSON.

**`backend/app/a2ui/components/prescription.py` (deletado)** —
idem.

**`backend/app/a2ui/schema.py` (alterado)** — `validate_graph` usa
`jsonschema`:

```python
import jsonschema
...
# dentro do loop por componente em validate_graph:
if spec.props_schema is not None:
    try:
        jsonschema.validate(props, spec.props_schema)
    except jsonschema.ValidationError as e:
        raise ValueError(
            f"component {c.id!r} ({type_name}): invalid props — {e.message}"
        ) from e

value_prop = props.get("value") if isinstance(props, dict) else None
if isinstance(value_prop, dict) and "path" in value_prop:
    path = value_prop["path"]
    try:
        _validate_path_exists(data_model, path)
    except ValueError as e:
        raise ValueError(f"component {c.id!r} ({type_name}): {e}") from e
    if spec.data_schema is not None:
        submodel = _resolve_path(data_model, path)
        try:
            jsonschema.validate(submodel, spec.data_schema)
        except jsonschema.ValidationError as e:
            raise ValueError(
                f"component {c.id!r} ({type_name}) at {path!r}: {e.message}"
            ) from e
```

`_resolve_path`/`_validate_path_exists` inalterados.
`Component.validate_component_shape` continua com lazy import de
`ALLOWED_COMPONENT_TYPES`.

**`backend/app/agent/prompt_builder.py` (novo)** —
`build_system_prompt`:

```python
def build_system_prompt(catalog: dict) -> str:
    sections = [
        _ROLE_HEADER,
        _render_when_text(),
        _render_when_a2ui(),
        _render_payload_format(catalog["version"]),
        _render_component_types(catalog),
        _render_strict_rules(),
        *(_render_domain_section(name, defn)
          for name, defn in catalog["components"].items()
          if "data" in defn),
        _render_submission_format(catalog),
        _render_tone(),
    ]
    return "\n\n".join(sections)
```

Helpers privados pequenos. Cada um testável em isolamento. Texto
fixo (role header, when_text, when_a2ui, etc.) vive como constantes
no próprio módulo.

**`backend/app/agent/prompts.py` (alterado)** — perde 90% do
conteúdo:

```python
from app.a2ui.catalog_loader import CATALOG
from app.agent.prompt_builder import build_system_prompt

SYSTEM_PROMPT: str = build_system_prompt(CATALOG)


def serialize_action_message(action_payload: dict) -> str:
    # mantém igual — Task 8 do Sprint 1
    ...
```

Sem mais imports de `_RX_FREQUENCIES` etc.

**`docs/prompts/system-prompt-v3.md` (novo)** — cópia humana do
prompt v3. Nota:
"agora gerado, não escrito; a fonte de verdade é
`catalog/v0_8/catalog.json`."

**`frontend/vite.config.ts` (alterado)** — adiciona alias:

```ts
resolve: {
  alias: {
    '@': path.resolve(__dirname, './src'),
    '@catalog': path.resolve(__dirname, '../catalog/v0_8'),
  },
}
```

**`frontend/src/a2ui/catalog_loader.ts` (novo)**:

```ts
import catalog from '@catalog/catalog.json'

export { catalog }
export const A2UI_VERSION: string = catalog.version
export const ALLOWED_COMPONENT_TYPES: string[] = Object.keys(catalog.components)

export function getDomainComponents(): string[] {
  return Object.keys(catalog.components).filter(
    name => 'data' in (catalog.components as Record<string, unknown>)[name]!,
  )
}

export function getEnum(componentName: string, field: string): string[] {
  const c = (catalog.components as Record<string, any>)[componentName]
  return c?.data?.properties?.[field]?.enum ?? []
}

export function getRequiredOnSubmit(componentName: string): string[] {
  const c = (catalog.components as Record<string, any>)[componentName]
  return c?.requiredOnSubmit ?? []
}
```

**`frontend/src/a2ui/types.ts` (alterado)** — limpa o que veio do
JSON:

- Remove: `ALLOWED_COMPONENT_TYPES` const tuple, `ComponentType`
  derivado, `PrescriptionProps`, união `ComponentProps`, e os
  types específicos por widget primitivo (`TextFieldProps`, etc.)
  que viraram dinâmicos.
- Mantém: `ValuePath`, `Option`, `Component`, `SurfaceUpdate`,
  `BeginRendering`, `DataModel`, `A2UIPayload` (envelope).
- `Component['component']` passa a ser `Record<string, unknown>`
  genérico (já era na prática, com a união só servindo de docs).

**`frontend/src/a2ui/widgets/Prescription.tsx` (alterado)**:

```tsx
import { getEnum, getRequiredOnSubmit } from '../catalog_loader'

const FREQUENCIES = getEnum('Prescription', 'frequency')
const ROUTES = getEnum('Prescription', 'route')
const DOSE_UNITS = getEnum('Prescription', 'doseUnit')
const DURATION_UNITS = getEnum('Prescription', 'durationUnit')
const REQUIRED_KEYS = new Set(getRequiredOnSubmit('Prescription'))
```

`PRESCRIPTION_*` constantes exportadas hoje somem. Required
asterisks viram `REQUIRED_KEYS.has('medication')`.

**`frontend/src/a2ui/catalog.tsx` (alterado)** — só pequeno ajuste
no teste `getComponentTypeName`/`getComponentProps`. `CATALOG: Record<string, WidgetComponent>`
mapeando React components continua igual (não dá pra serializar
componente React em JSON).

**`frontend/src/a2ui/widgets/widgets.test.tsx` (alterado)** —
`it.each(ALLOWED_COMPONENT_TYPES)` agora importa do
`catalog_loader`.

**`frontend/src/a2ui/widgets/Prescription.test.tsx` (alterado)** —
testes que importavam `PRESCRIPTION_FREQUENCIES`/`PRESCRIPTION_ROUTES`
consultam `getEnum` do loader.

**Arquivos deletados:**
- `backend/app/a2ui/components/_primitives.py`
- `backend/app/a2ui/components/prescription.py`
- `backend/tests/a2ui/components/test_prescription_props.py`
- `backend/tests/a2ui/components/test_prescription_data.py`

## Fluxo de dados

### Boot (carga inicial)

```
Backend boot:
  catalog_loader.py importado
    │
    ├─ json.load("catalog/v0_8/catalog.json")
    ├─ valida shape do envelope (existência de "version", "components")
    ├─ COMPONENT_REGISTRY construído
    └─ A2UI_VERSION extraído
       │
       ▼
  prompts.py importado
    │
    └─ SYSTEM_PROMPT = build_system_prompt(CATALOG)

Frontend boot:
  Vite resolve `@catalog/catalog.json`
    │
    └─ catalog_loader.ts importado
        │
        ├─ ALLOWED_COMPONENT_TYPES (keys runtime)
        └─ helpers exportados
```

JSON é lido **uma vez** em cada lado. Mudanças em runtime exigem
reinício (POC).

### Geração de payload (LLM → backend)

```
Médico: "preciso prescrever amoxicilina"
   │
   ▼
agent/graph.py → ChatOpenAI (system_prompt v3 gerado de catalog.json)
   │
   ▼
Output bruto da LLM (esperado: payload A2UI com Prescription)
   │
   ▼
output_parser.parse_llm_output(raw)
   │
   ├─ extrai JSON candidato (igual hoje)
   ├─ json.loads
   └─ A2UIPayload.model_validate(parsed)
       │
       ├─ validate_graph estrutural (IDs, refs, ciclos) ← inalterado
       │
       └─ validate_graph delega ao spec:
           ├─ jsonschema.validate(props, spec.props_schema)
           ├─ _validate_path_exists(data_model, value.path) ← inalterado
           └─ jsonschema.validate(submodel, spec.data_schema)
   │
   ▼
ChatResponse {type: "a2ui", payload}
```

`jsonschema.ValidationError` → re-empacotada como `ValueError` →
Pydantic embrulha em `ValidationError` → `output_parser` pega no
`except (ValidationError, TypeError, ValueError)` (já existente).
Retry da LLM continua. **Caminho idêntico ao Sprint 1** — só a
primeira exceção muda de tipo.

### Render

```
ChatPage recebe ChatResponse type=a2ui
   │
   ▼
Renderer monta com payload (sem mudança no Renderer.tsx)
   │
   ▼
RenderNode → catalog.tsx CATALOG[type] resolve componente React
   │
   ▼
Prescription widget chama getEnum('Prescription', 'frequency') etc.
   │
   └─ catalog_loader.ts retorna lista do JSON
       │
       └─ <Select> renderiza opções
```

### Submit + edição

Sem mudança em relação ao Sprint 1.
`serialize_action_message` mantém comportamento (lida com
sub-objetos genericamente). Edição idem — agent injeta
`dataModelUpdate.prescription = {valores anteriores + ajustes}`,
renderer carrega form preenchido.

## Tratamento de erros

| Origem | Comportamento |
|---|---|
| `catalog/v0_8/catalog.json` inexistente ou JSON malformado | `json.JSONDecodeError` propaga no boot. Backend não sobe. Erro de deploy. |
| Schema JSON Schema inválido (ex.: `"type": "objet"` typo) | `Draft202012Validator.check_schema(...)` no boot. Levanta no startup. Fail-fast. |
| Campos esperados ausentes (componente sem `props` nem `data`, `version` ausente) | Loader levanta `ValueError` com mensagem apontando o componente. |
| LLM emite props inválidas | `jsonschema.validate(props, props_schema)` → `jsonschema.ValidationError` → `ValueError` com contexto → retry da LLM (caminho do Sprint 1). |
| LLM emite sub-objeto fora do contrato | `jsonschema.validate(submodel, data_schema)` → idem. |
| LLM aponta `value.path` para nó inexistente | `_validate_path_exists` → `ValueError` → retry (inalterado). |
| Médico submete form com required vazio | UX HTML5 (`required` + asterisco). Frontend aplica `getRequiredOnSubmit` em vez de hard-coded. Backend não bloqueia. |
| Frontend recebe componente que não está no `CATALOG` React | Placeholder vermelho inline (inalterado). Detector via `widgets.test.tsx` usando `ALLOWED_COMPONENT_TYPES` do loader. |
| `examples[].payload` no JSON viola o próprio schema do componente | `test_catalog_examples_validate.py` falha CI. Defesa contra regressão silenciosa do few-shot. |

Mensagens de erro de `jsonschema.ValidationError.message` são bem
diagnósticas (ex.: `"'a cada lua cheia' is not one of ['1x ao dia', ...]"`)
— úteis pra LLM corrigir no retry.

## Testes

### Backend — apagados

- `tests/a2ui/components/test_prescription_props.py`
- `tests/a2ui/components/test_prescription_data.py`

### Backend — novos

- **`tests/a2ui/test_catalog_loader.py`**
  - JSON carrega sem erro.
  - `A2UI_VERSION == "0.8"`.
  - `ALLOWED_COMPONENT_TYPES` contém os 9 primitivos + `Prescription`.
  - `COMPONENT_REGISTRY["Prescription"]` tem `props_schema`,
    `data_schema`, `required_on_submit`, `examples`, `description`
    populados.
  - Componentes primitivos têm `data_schema is None`,
    `required_on_submit == ()`, `examples == ()`.

- **`tests/a2ui/test_catalog_schema_well_formed.py`**
  - O JSON do catálogo é JSON Schema 2020-12 válido
    (`Draft202012Validator.check_schema` em cada `props_schema`/
    `data_schema`).

- **`tests/a2ui/test_catalog_examples_validate.py`**
  - Para cada `component.examples[]`, valida `payload` contra a
    estrutura A2UI (envelope) e contra o `data_schema` do próprio
    componente.

- **`tests/a2ui/test_validate_graph_with_jsonschema.py`** *(consolidação)*
  - Payload `Prescription` válido completo passa.
  - Sub-objeto vazio `{}` passa.
  - `frequency` fora da allowlist rejeita.
  - `route`/`doseUnit`/`durationUnit` inválidos rejeitam.
  - `dose ≤ 0` rejeita.
  - `dose` como string rejeita.
  - `dose` como bool rejeita (`jsonschema` distingue boolean de
    number).
  - `duration` `null` aceito; `duration ≤ 0` quando não-null
    rejeita.
  - Sub-chave desconhecida rejeita.
  - Path quebrado rejeita.
  - Props inválidas (faltando `value`, ou com props extras)
    rejeitam.
  - Caso de TextField com path quebrado preserva contexto do ID
    (regression do Sprint 1).

- **`tests/agent/test_prompt_builder.py`**
  - `build_system_prompt(catalog)` retorna string não-vazia.
  - String contém `MÉDICO` (preserva
    `test_run_agent_includes_system_prompt`).
  - Para cada componente com `data`, string contém uma seção com o
    nome do componente e as listas de `enum`.
  - Para componentes sem `data`, NÃO há seção de domínio.
  - Few-shot do `Prescription` aparece na string.
  - Helpers privados (`_render_component_types`,
    `_render_domain_section`) testados em isolamento.

### Backend — alterados

- `tests/test_a2ui_schema.py`: inalterado.
- `tests/test_output_parser.py`: o teste do Sprint 1
  (`test_value_error_from_validator_raises_parse_error`) continua
  válido; ValueError agora vem de `jsonschema` re-empacotado.
- `tests/agent/test_smoke_prescription.py` (Sprint 1): inalterado.
- `tests/test_agent_graph.py`: inalterado.

**Total estimado:** sai de 110 pytest → ~115–120 (apagados ~24
componentes + novos ~30).

### Frontend — alterados

- `widgets/Prescription.test.tsx`: testes que importavam
  `PRESCRIPTION_FREQUENCIES`/`PRESCRIPTION_ROUTES` agora chamam
  `getEnum`. Demais testes intactos.
- `widgets/widgets.test.tsx`: `it.each(ALLOWED_COMPONENT_TYPES)`
  agora importa de `catalog_loader.ts`.

### Frontend — novos

- **`a2ui/catalog_loader.test.ts`**
  - `ALLOWED_COMPONENT_TYPES` contém os 10 nomes esperados.
  - `getDomainComponents()` retorna `['Prescription']`.
  - `getEnum('Prescription', 'frequency')` retorna lista com
    `'3x ao dia (8/8h)'`.
  - `getEnum('Prescription', 'medication')` retorna `[]` (sem
    enum).
  - `getEnum('NaoExiste', 'foo')` retorna `[]` (não crasha).
  - `getRequiredOnSubmit('Prescription')` retorna 5 campos.
  - `A2UI_VERSION === '0.8'`.

**Total estimado:** sai de 43 vitest → ~48–50.

### Sincronia backend↔frontend

Ambos os loaders leem o **mesmo arquivo**. Drift impossível por
construção. Não há teste cross-language.

### Smoke / integração leve

`tests/agent/test_smoke_prescription.py` segue válido com o novo
schema.

### Invariantes

Mantidos do Sprint 1:
- Payload com `Prescription` válido passa pipeline completo.
- Payload com qualquer regra violada rejeita e ativa retry.
- Toda submissão devolve sub-objeto canônico no shape declarado.
- Nenhum teste depende de chamar a LLM real.

Novo:
- Cada `examples[].payload` no JSON valida contra o schema do
  próprio componente.

## Fora do escopo

- Subir POC para A2UI v0.9 ou adotar lib `a2ui-python` (spec
  separado, possivelmente nunca).
- Geração estática de tipos TS (`json-schema-to-typescript`) —
  runtime helpers bastam para POC.
- LabRequest e outros componentes de domínio — spec próximo, depois
  do merge desta migração.
- Hot-reload do JSON em runtime — POC reinicia para mudanças.
- Compartilhar JSON Schema com outros agentes A2UI externos —
  publicar via URL fica para quando houver cliente real.

## Padrão para componentes de domínio futuros (atualizado)

A migração simplifica drasticamente o template de "adicionar
componente de domínio":

1. Editar `catalog/v0_8/catalog.json`. Adicionar entrada em
   `components.<NomeNovo>` com `description`, `props`, `data`,
   `requiredOnSubmit`, `examples`.
2. Adicionar widget React em
   `frontend/src/a2ui/widgets/<NomeNovo>.tsx`. Importar
   `getEnum`/`getRequiredOnSubmit` do `catalog_loader`. Mapear
   sub-chaves canônicas para sub-widgets internos.
3. Registrar widget em `frontend/src/a2ui/catalog.tsx`.
4. Cobrir com testes equivalentes aos do `Prescription`.

Sem mudanças em `validate_graph`, `output_parser`, `prompt_builder`,
`Renderer` ou `FormState`. O catálogo é o único ponto de extensão.

Esse é o ROI real da migração — exercitar com `LabRequest` no
próximo spec.

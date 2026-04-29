# Catálogo JSON Schema Externalizado — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Migrar o catálogo A2UI de constantes Python + Pydantic para um JSON Schema 2020-12 externalizado em `catalog/v0_8/catalog.json`, lido por backend e frontend a partir da mesma fonte.

**Architecture:** Catálogo é dado, não código. Backend lê o JSON via `catalog_loader.py` e valida payloads com `jsonschema` lib; system prompt é gerado iterando o JSON; frontend consome via runtime helpers (Vite alias `@catalog`). Single source of truth elimina drift entre validador, prompt e widget.

**Tech Stack:** Python 3.12 · `jsonschema` lib · Pydantic (mantido só para envelope A2UI) · pytest · React 19 · TypeScript · Vite · Vitest.

**Spec base:** `docs/superpowers/specs/2026-04-29-catalogo-jsonschema-design.md` (commit `fb65dd6`).

---

## File Structure

**Novo:**
- `catalog/v0_8/catalog.json` — single source of truth.
- `backend/app/a2ui/catalog_loader.py` — carrega o JSON, expõe `COMPONENT_REGISTRY`, `ALLOWED_COMPONENT_TYPES`, `A2UI_VERSION`, `CATALOG`.
- `backend/app/agent/prompt_builder.py` — `build_system_prompt(catalog) -> str` + helpers.
- `backend/tests/a2ui/test_catalog_loader.py`
- `backend/tests/a2ui/test_catalog_schema_well_formed.py`
- `backend/tests/a2ui/test_catalog_examples_validate.py`
- `backend/tests/a2ui/test_validate_graph_with_jsonschema.py`
- `backend/tests/agent/test_prompt_builder.py`
- `frontend/src/a2ui/catalog_loader.ts` — `getEnum`, `getDomainComponents`, `getRequiredOnSubmit`, `ALLOWED_COMPONENT_TYPES`, `A2UI_VERSION`, `catalog`.
- `frontend/src/a2ui/catalog_loader.test.ts`
- `docs/prompts/system-prompt-v3.md` — cópia humana.

**Alterado:**
- `backend/pyproject.toml` — adiciona `jsonschema`.
- `backend/app/a2ui/components/_spec.py` — novos campos (`props_schema`, `data_schema`, `required_on_submit`, `examples`, `description`); remove `props_model`, `validate_data`, `data_keys`.
- `backend/app/a2ui/components/__init__.py` — simplifica (re-exporta do `catalog_loader`).
- `backend/app/a2ui/catalog.py` — vira shim do `catalog_loader`.
- `backend/app/a2ui/schema.py` — `validate_graph` usa `jsonschema.validate`.
- `backend/app/agent/prompts.py` — perde 90% (vira shim do `prompt_builder`).
- `frontend/vite.config.ts` — alias `@catalog`.
- `frontend/tsconfig.app.json` — path alias.
- `frontend/src/a2ui/types.ts` — limpa `ALLOWED_COMPONENT_TYPES`, `ComponentType`, `PrescriptionProps`, `ComponentProps` união, e os types específicos por widget. Mantém `ValuePath`, `Option`, `Component`, `SurfaceUpdate`, `BeginRendering`, `DataModel`, `A2UIPayload`.
- `frontend/src/a2ui/widgets/Prescription.tsx` — substitui `PRESCRIPTION_*` constantes por chamadas a `getEnum`.
- `frontend/src/a2ui/widgets/Prescription.test.tsx` — usa `getEnum` em vez de imports antigos.
- `frontend/src/a2ui/widgets/widgets.test.tsx` — `it.each` lê de `catalog_loader`.

**Deletado:**
- `backend/app/a2ui/components/_primitives.py`
- `backend/app/a2ui/components/prescription.py`
- `backend/tests/a2ui/components/test_prescription_props.py`
- `backend/tests/a2ui/components/test_prescription_data.py`
- (Diretório `backend/tests/a2ui/components/` se ficar vazio.)

---

## Task 1: Setup paralelo — `catalog.json`, deps, aliases

Setup completo sem tocar em código existente. Suíte continua igual ao baseline (110 + 43).

**Files:**
- Create: `catalog/v0_8/catalog.json`
- Modify: `backend/pyproject.toml`
- Modify: `frontend/vite.config.ts`
- Modify: `frontend/tsconfig.app.json`

- [ ] **Step 1: Criar `catalog/v0_8/catalog.json`** com o conteúdo completo:

```bash
mkdir -p catalog/v0_8
```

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

- [ ] **Step 2: Adicionar `jsonschema` ao `backend/pyproject.toml`**

Localizar a seção `dependencies` e adicionar:

```toml
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.32",
    "langchain>=0.3",
    "langchain-openai>=0.2",
    "pydantic>=2.9",
    "python-dotenv>=1.0",
    "jsonschema>=4.23",
]
```

Rodar `uv sync` pra resolver:

```bash
cd backend && uv sync
```

- [ ] **Step 3: Atualizar `frontend/vite.config.ts`**

Substituir o bloco `resolve.alias`:

```ts
resolve: {
  alias: {
    '@': path.resolve(__dirname, './src'),
    '@catalog': path.resolve(__dirname, '../catalog/v0_8'),
  },
},
```

- [ ] **Step 4: Atualizar `frontend/tsconfig.app.json`**

Substituir o bloco `paths`:

```json
"paths": {
  "@/*": ["./src/*"],
  "@catalog/*": ["../catalog/v0_8/*"]
}
```

- [ ] **Step 5: Smoke test — JSON é válido e parseável**

Rodar:

```bash
python3 -c "import json; data = json.load(open('catalog/v0_8/catalog.json')); assert data['version'] == '0.8'; assert 'Prescription' in data['components']; print('catalog.json OK', len(data['components']), 'components')"
```

Expected output: `catalog.json OK 10 components`

- [ ] **Step 6: Smoke test — frontend compila com novo alias**

```bash
cd frontend && npm run build
```

Expected: build completa sem erros (alias funcional, mas nada usa ainda).

- [ ] **Step 7: Suíte completa — baseline preservado**

```bash
make test
```

Expected: 110 backend pytest + 43 frontend vitest, todos verdes.

- [ ] **Step 8: Commit**

```bash
git add catalog/ backend/pyproject.toml backend/uv.lock frontend/vite.config.ts frontend/tsconfig.app.json
git commit -m "$(cat <<'EOF'
chore(setup): catalog/v0_8/catalog.json + jsonschema dep + Vite alias

Setup paralelo do Sprint 2: catálogo JSON Schema 2020-12 com os
10 componentes (9 primitivos + Prescription), dep jsonschema
adicionada ao backend, alias @catalog configurado no Vite e no
tsconfig. Nenhum código existente toca o JSON ainda — próximas
tasks consomem.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 2: Backend rollover — `_spec.py`, `catalog_loader.py`, `schema.py`, deletes

Substitui o caminho velho (Pydantic + validate_data) pelo novo (JSON Schema + jsonschema lib) numa única transição. Suite final desta task fica verde.

**Files:**
- Modify: `backend/app/a2ui/components/_spec.py`
- Create: `backend/app/a2ui/catalog_loader.py`
- Modify: `backend/app/a2ui/catalog.py`
- Modify: `backend/app/a2ui/components/__init__.py`
- Modify: `backend/app/a2ui/schema.py:198-228` (bloco de validação por componente)
- Delete: `backend/app/a2ui/components/_primitives.py`
- Delete: `backend/app/a2ui/components/prescription.py`
- Delete: `backend/tests/a2ui/components/test_prescription_props.py`
- Delete: `backend/tests/a2ui/components/test_prescription_data.py`

- [ ] **Step 1: Substituir `backend/app/a2ui/components/_spec.py`** pelo conteúdo novo:

```python
"""Definição da estrutura ``ComponentSpec``.

A partir de Sprint 2 o spec carrega referências a JSON Schemas
(``props_schema``, ``data_schema``) construídos a partir de
``catalog/v0_8/catalog.json`` pelo loader. Não há mais
Pydantic models por componente nem validadores Python — a
validação é delegada à `jsonschema` lib.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class ComponentSpec:
    """Descreve um tipo de componente do catálogo do POC.

    ``props_schema``: JSON Schema 2020-12 (dict) que valida
        ``component[type]`` props.
    ``data_schema``: JSON Schema (dict) que valida o sub-objeto
        resolvido pelo ``value.path`` no dataModel. Presente apenas
        em componentes de domínio.
    ``required_on_submit``: tupla de chaves obrigatórias na
        submissão (UX no frontend; backend não bloqueia).
    ``examples``: tupla de ``{"userMessage": str, "payload": dict}``
        usados como few-shots no system prompt.
    ``description``: texto descritivo usado pelo prompt builder.
    """
    type_name: str
    props_schema: dict | None = None
    data_schema: dict | None = None
    required_on_submit: tuple[str, ...] = ()
    examples: tuple[dict, ...] = ()
    description: str | None = None
```

- [ ] **Step 2: Criar `backend/app/a2ui/catalog_loader.py`**

```python
"""Loader do catálogo A2UI a partir de catalog/v0_8/catalog.json.

Source of truth única do POC para nomes de componentes, schemas de
props/data, listas controladas, examples e descriptions. Substitui
as constantes Python que viviam em ``components/_primitives.py`` e
``components/prescription.py``.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Final

from app.a2ui.components._spec import ComponentSpec


# catalog/v0_8/catalog.json fica no root do repo. Este arquivo está
# em backend/app/a2ui/, então sobe 4 níveis.
_CATALOG_PATH: Final[Path] = (
    Path(__file__).resolve().parents[3] / "catalog" / "v0_8" / "catalog.json"
)


def _load() -> dict:
    return json.loads(_CATALOG_PATH.read_text(encoding="utf-8"))


CATALOG: Final[dict] = _load()
A2UI_VERSION: Final[str] = CATALOG["version"]


def _build_registry() -> dict[str, ComponentSpec]:
    out: dict[str, ComponentSpec] = {}
    for name, defn in CATALOG["components"].items():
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
```

- [ ] **Step 3: Substituir `backend/app/a2ui/catalog.py`** por shim:

```python
"""Catálogo único de tipos A2UI permitidos no POC.

Source of truth: ``catalog/v0_8/catalog.json``. Este módulo é shim
preservando os imports antigos (``from app.a2ui.catalog import
ALLOWED_COMPONENT_TYPES, COMPONENT_REGISTRY, A2UI_VERSION``).

Frontend tem o equivalente em ``frontend/src/a2ui/catalog_loader.ts``
que lê o **mesmo arquivo JSON** — drift entre back e front é
impossível por construção.
"""
from app.a2ui.catalog_loader import (
    A2UI_VERSION,
    ALLOWED_COMPONENT_TYPES,
    CATALOG,
    COMPONENT_REGISTRY,
)

__all__ = ["A2UI_VERSION", "ALLOWED_COMPONENT_TYPES", "CATALOG", "COMPONENT_REGISTRY"]
```

- [ ] **Step 4: Substituir `backend/app/a2ui/components/__init__.py`** por:

```python
"""Re-exporta ``ComponentSpec`` e ``REGISTRY`` do loader.

Backward compat: imports `from app.a2ui.components import ComponentSpec, REGISTRY`
continuam funcionando.
"""
from app.a2ui.catalog_loader import COMPONENT_REGISTRY as REGISTRY
from app.a2ui.components._spec import ComponentSpec

__all__ = ["ComponentSpec", "REGISTRY"]
```

- [ ] **Step 5: Atualizar `backend/app/a2ui/schema.py`** — substituir o bloco de validação por componente.

Localize, dentro de `validate_graph` (a partir de aproximadamente da linha 198), o bloco que começa com `# Validação por componente (delegada ao ComponentSpec).` e termina antes de `return self`. Substitua TODO o bloco por:

```python
        # Validação por componente (delegada ao ComponentSpec).
        # Sprint 2: usa jsonschema.validate em vez de Pydantic/validate_data.
        # Roda só no caminho de geração (LLM → A2UIPayload.model_validate);
        # submissões do médico não passam por aqui.
        # A validação de presença de path (_validate_path_exists) aplica
        # a TODOS os componentes com `value: {path}`, incluindo primitivos.
        import jsonschema  # local import: lib pesada, evita custo no boot
        from app.a2ui.catalog import COMPONENT_REGISTRY  # local: evita ciclo

        data_model = self.dataModelUpdate
        for c in components:
            type_name, props = next(iter(c.component.items()))
            spec = COMPONENT_REGISTRY.get(type_name)
            if spec is None:
                continue  # tipo desconhecido — já bloqueado em Component.validate

            # 1. Props validation
            if spec.props_schema is not None:
                try:
                    jsonschema.validate(props, spec.props_schema)
                except jsonschema.ValidationError as e:
                    raise ValueError(
                        f"component {c.id!r} ({type_name}): invalid props — {e.message}"
                    ) from e

            # 2. Path existence + data validation
            value_prop = props.get("value") if isinstance(props, dict) else None
            if isinstance(value_prop, dict) and "path" in value_prop:
                path = value_prop["path"]
                try:
                    _validate_path_exists(data_model, path)
                except ValueError as e:
                    raise ValueError(
                        f"component {c.id!r} ({type_name}): {e}"
                    ) from e
                if spec.data_schema is not None:
                    submodel = _resolve_path(data_model, path)
                    try:
                        jsonschema.validate(submodel, spec.data_schema)
                    except jsonschema.ValidationError as e:
                        raise ValueError(
                            f"component {c.id!r} ({type_name}) at {path!r}: {e.message}"
                        ) from e
        return self
```

Isso substitui as chamadas `spec.props_model.model_validate(props)` e `spec.validate_data(submodel)` por `jsonschema.validate(...)`. Note que o `from pydantic import ValidationError as _PydanticValidationError` que existe nesse bloco DEIXA DE SER NECESSÁRIO — pode ser removido junto com o bloco antigo.

- [ ] **Step 6: Apagar arquivos**

```bash
rm backend/app/a2ui/components/_primitives.py
rm backend/app/a2ui/components/prescription.py
rm backend/tests/a2ui/components/test_prescription_props.py
rm backend/tests/a2ui/components/test_prescription_data.py
```

(Note que `prompts.py` ainda importa `from app.a2ui.components.prescription import ...` — ele será atualizado em Task 4. Por enquanto, **não rode pytest entre Step 6 e Step 8** — o import quebrado é esperado.)

- [ ] **Step 7: Atualizar imports temporários em `backend/app/agent/prompts.py`**

Para manter a suíte verde até Task 4 substituir o prompt builder, este step apaga os imports quebrados de `prescription` e troca por leitura do `CATALOG`:

Substitua o bloco no topo de `backend/app/agent/prompts.py`:

```python
from app.a2ui.catalog import ALLOWED_COMPONENT_TYPES
from app.a2ui.components.prescription import (
    DATA_KEYS as _RX_DATA_KEYS,
    REQUIRED_KEYS as _RX_REQUIRED_KEYS,
    FREQUENCIES as _RX_FREQUENCIES,
    ROUTES as _RX_ROUTES,
    DOSE_UNITS as _RX_DOSE_UNITS,
    DURATION_UNITS as _RX_DURATION_UNITS,
)
```

Por:

```python
from app.a2ui.catalog import ALLOWED_COMPONENT_TYPES, CATALOG

_PRESCRIPTION = CATALOG["components"]["Prescription"]
_RX_DATA_KEYS: tuple[str, ...] = tuple(_PRESCRIPTION["data"]["properties"].keys())
_RX_REQUIRED_KEYS: tuple[str, ...] = tuple(_PRESCRIPTION["requiredOnSubmit"])
_RX_FREQUENCIES: tuple[str, ...] = tuple(_PRESCRIPTION["data"]["properties"]["frequency"]["enum"])
_RX_ROUTES: tuple[str, ...] = tuple(_PRESCRIPTION["data"]["properties"]["route"]["enum"])
_RX_DOSE_UNITS: tuple[str, ...] = tuple(_PRESCRIPTION["data"]["properties"]["doseUnit"]["enum"])
# durationUnit é oneOf [enum, null] — extrai o enum do primeiro branch
_RX_DURATION_UNITS: tuple[str, ...] = tuple(_PRESCRIPTION["data"]["properties"]["durationUnit"]["oneOf"][0]["enum"])
```

Isso mantém a f-string longa de `SYSTEM_PROMPT` funcionando inalterada — agora alimentada pelo JSON em vez das constantes Python deletadas. Task 4 substitui essa f-string por `prompt_builder.build_system_prompt`.

- [ ] **Step 8: Suite backend completa**

```bash
cd backend && uv run pytest
```

Expected: PASS. Espera-se que o número de testes caia de 110 para ~86 (apagados ~24 testes dos componentes; os outros mantêm passando).

> Se o output_parser pegar `jsonschema.ValidationError` cru sem re-empacotar como `ValueError`, falha algum teste. Se acontecer, o `validate_graph` (Step 5) precisa estar capturando e re-raising — confirme que é esse o caso revisando o bloco editado.

- [ ] **Step 9: Suíte frontend (sanidade — não deve mudar)**

```bash
cd frontend && npm test -- --run
```

Expected: 43 passed, 0 failures (frontend não foi tocado).

- [ ] **Step 10: Commit**

```bash
git add backend/app/a2ui/components/_spec.py backend/app/a2ui/catalog_loader.py backend/app/a2ui/catalog.py backend/app/a2ui/components/__init__.py backend/app/a2ui/schema.py backend/app/agent/prompts.py
git rm backend/app/a2ui/components/_primitives.py backend/app/a2ui/components/prescription.py backend/tests/a2ui/components/test_prescription_props.py backend/tests/a2ui/components/test_prescription_data.py
git commit -m "$(cat <<'EOF'
refactor(a2ui): catálogo backend lê de catalog.json via jsonschema

ComponentSpec muda forma (props_schema/data_schema/required_on_submit/
examples/description). catalog_loader.py é nova source of truth.
catalog.py vira shim. components/{__init__, _spec} atualizados;
_primitives.py e prescription.py apagados (dados foram pro JSON).
schema.validate_graph valida via jsonschema.validate em vez de
Pydantic + validate_data. Tests apagados serão substituídos em
Task 3 (test_validate_graph_with_jsonschema.py).

prompts.py temporariamente lê constantes do CATALOG dict pra
preservar suíte; será reescrito em Task 4 com prompt_builder.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 3: Backend tests novos — cobrir o que foi apagado

Cobertura nova focada no JSON Schema e no validate_graph. Cada teste é independente.

**Files:**
- Test: `backend/tests/a2ui/test_catalog_loader.py` (novo)
- Test: `backend/tests/a2ui/test_catalog_schema_well_formed.py` (novo)
- Test: `backend/tests/a2ui/test_catalog_examples_validate.py` (novo)
- Test: `backend/tests/a2ui/test_validate_graph_with_jsonschema.py` (novo)

- [ ] **Step 1: Criar `backend/tests/a2ui/test_catalog_loader.py`**

```python
from app.a2ui.catalog_loader import (
    CATALOG,
    COMPONENT_REGISTRY,
    ALLOWED_COMPONENT_TYPES,
    A2UI_VERSION,
)
from app.a2ui.components._spec import ComponentSpec


EXPECTED_TYPES = {
    "Column", "Text", "TextField", "NumberInput", "Select",
    "RadioGroup", "Checkbox", "DateTimeInput", "Button",
    "Prescription",
}


def test_a2ui_version_loaded_from_json():
    assert A2UI_VERSION == "0.8"


def test_allowed_component_types_matches_registry_keys():
    assert ALLOWED_COMPONENT_TYPES == frozenset(COMPONENT_REGISTRY.keys())


def test_registry_has_all_expected_types():
    assert set(COMPONENT_REGISTRY.keys()) == EXPECTED_TYPES


def test_each_spec_is_a_component_spec():
    for name, spec in COMPONENT_REGISTRY.items():
        assert isinstance(spec, ComponentSpec)
        assert spec.type_name == name


def test_primitives_have_no_data_schema():
    primitives = EXPECTED_TYPES - {"Prescription"}
    for name in primitives:
        spec = COMPONENT_REGISTRY[name]
        assert spec.data_schema is None
        assert spec.required_on_submit == ()
        assert spec.examples == ()


def test_prescription_spec_is_complete():
    spec = COMPONENT_REGISTRY["Prescription"]
    assert spec.props_schema is not None
    assert spec.data_schema is not None
    assert spec.description is not None
    assert "medication" in spec.required_on_submit
    assert "dose" in spec.required_on_submit
    assert "doseUnit" in spec.required_on_submit
    assert "frequency" in spec.required_on_submit
    assert "route" in spec.required_on_submit
    assert "duration" not in spec.required_on_submit
    assert "durationUnit" not in spec.required_on_submit
    assert len(spec.examples) >= 1
    example = spec.examples[0]
    assert "userMessage" in example
    assert "payload" in example
    assert example["payload"]["a2ui_version"] == "0.8"


def test_catalog_dict_exposed():
    # Direct dict acesso para o prompt_builder
    assert CATALOG["version"] == "0.8"
    assert "Prescription" in CATALOG["components"]
```

- [ ] **Step 2: Rodar — esperado PASS**

```bash
cd backend && uv run pytest tests/a2ui/test_catalog_loader.py -v
```

Expected: 7 passed.

- [ ] **Step 3: Criar `backend/tests/a2ui/test_catalog_schema_well_formed.py`**

```python
"""Garante que o catálogo JSON é JSON Schema 2020-12 válido.

Pega typos como `"type": "objet"` no boot, antes de qualquer payload.
"""
import jsonschema
from jsonschema import Draft202012Validator
from app.a2ui.catalog_loader import CATALOG


def test_each_props_schema_is_valid_jsonschema():
    for name, defn in CATALOG["components"].items():
        if "props" in defn:
            try:
                Draft202012Validator.check_schema(defn["props"])
            except jsonschema.SchemaError as e:
                raise AssertionError(
                    f"props schema of {name!r} is not valid JSON Schema 2020-12: {e}"
                ) from e


def test_each_data_schema_is_valid_jsonschema():
    for name, defn in CATALOG["components"].items():
        if "data" in defn:
            try:
                Draft202012Validator.check_schema(defn["data"])
            except jsonschema.SchemaError as e:
                raise AssertionError(
                    f"data schema of {name!r} is not valid JSON Schema 2020-12: {e}"
                ) from e


def test_defs_are_valid_jsonschema():
    for name, schema in CATALOG.get("$defs", {}).items():
        try:
            Draft202012Validator.check_schema(schema)
        except jsonschema.SchemaError as e:
            raise AssertionError(
                f"$defs.{name} is not valid JSON Schema 2020-12: {e}"
            ) from e
```

- [ ] **Step 4: Rodar — esperado PASS**

```bash
cd backend && uv run pytest tests/a2ui/test_catalog_schema_well_formed.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Criar `backend/tests/a2ui/test_catalog_examples_validate.py`**

```python
"""Garante que cada examples[].payload no JSON valida contra o
schema do próprio componente. Defesa contra regressão silenciosa
do few-shot.
"""
import jsonschema
from app.a2ui.catalog_loader import CATALOG
from app.a2ui.schema import A2UIPayload


def test_each_example_payload_is_valid_a2ui_envelope():
    """Examples passam pela validação completa do envelope (Pydantic +
    structural + per-component via jsonschema)."""
    for component_name, defn in CATALOG["components"].items():
        for i, example in enumerate(defn.get("examples", [])):
            payload = example["payload"]
            try:
                A2UIPayload.model_validate(payload)
            except Exception as e:
                raise AssertionError(
                    f"{component_name}.examples[{i}].payload failed envelope validation: {e}"
                ) from e


def test_each_example_user_message_is_string():
    for component_name, defn in CATALOG["components"].items():
        for i, example in enumerate(defn.get("examples", [])):
            assert isinstance(example.get("userMessage"), str), (
                f"{component_name}.examples[{i}].userMessage must be string"
            )
            assert example["userMessage"].strip(), (
                f"{component_name}.examples[{i}].userMessage must be non-empty"
            )
```

- [ ] **Step 6: Rodar — esperado PASS**

```bash
cd backend && uv run pytest tests/a2ui/test_catalog_examples_validate.py -v
```

Expected: 2 passed (1 example no Prescription).

- [ ] **Step 7: Criar `backend/tests/a2ui/test_validate_graph_with_jsonschema.py`** *(consolida tests apagados de prescription_props/data)*

```python
"""Validação ponta-a-ponta de Prescription via jsonschema lib
embutida no validate_graph. Substitui os tests apagados de
test_prescription_props.py e test_prescription_data.py.
"""
import pytest
from pydantic import ValidationError
from app.a2ui.schema import A2UIPayload


def _make_payload(*, data_model=None, prescription_props=None):
    """Builds a minimal valid payload com um Prescription."""
    return {
        "a2ui_version": "0.8",
        "surfaceId": "rx-1",
        "surfaceUpdate": {
            "components": [
                {"id": "root", "component": {"Column": {"children": ["rx", "submit"]}}},
                {"id": "rx", "component": {"Prescription": prescription_props or {
                    "value": {"path": "/prescription"},
                }}},
                {"id": "submit", "component": {"Button": {
                    "child": "lbl", "action": {"name": "submit_form"},
                }}},
                {"id": "lbl", "component": {"Text": {"text": "Salvar"}}},
            ],
        },
        "dataModelUpdate": data_model if data_model is not None else {
            "prescription": {
                "medication": "Amoxicilina",
                "dose": 500, "doseUnit": "mg",
                "frequency": "3x ao dia (8/8h)",
                "route": "Oral",
                "duration": 7, "durationUnit": "dias",
            },
        },
        "beginRendering": {"surfaceId": "rx-1", "root": "root"},
    }


# === Aceitação ===

def test_accepts_full_prescription_payload():
    A2UIPayload.model_validate(_make_payload())


def test_accepts_empty_prescription_subobject():
    A2UIPayload.model_validate(_make_payload(data_model={"prescription": {}}))


def test_accepts_required_only_with_optional_null():
    A2UIPayload.model_validate(_make_payload(data_model={"prescription": {
        "medication": "Losartana",
        "dose": 50, "doseUnit": "mg",
        "frequency": "1x ao dia", "route": "Oral",
        "duration": None, "durationUnit": None,
    }}))


def test_accepts_dose_as_float():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["dose"] = 0.5
    A2UIPayload.model_validate(payload)


def test_accepts_custom_label_in_props():
    A2UIPayload.model_validate(_make_payload(prescription_props={
        "value": {"path": "/prescription"},
        "label": "Receita controlada",
    }))


# === Rejeição: data ===

def test_rejects_invalid_frequency():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["frequency"] = "a cada lua cheia"
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "frequency" in str(exc.value).lower()


def test_rejects_invalid_route():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["route"] = "Teleporte"
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "route" in str(exc.value).lower()


def test_rejects_invalid_dose_unit():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["doseUnit"] = "litros"
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


def test_rejects_invalid_duration_unit():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["durationUnit"] = "anos"
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


def test_rejects_dose_zero_or_negative():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["dose"] = 0
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)
    payload["dataModelUpdate"]["prescription"]["dose"] = -1
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


def test_rejects_dose_as_bool():
    """jsonschema lib distingue boolean de number."""
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["dose"] = True
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


def test_rejects_dose_as_string():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["dose"] = "500mg"
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


def test_rejects_duration_zero_or_negative_when_present():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["duration"] = 0
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


def test_rejects_unknown_subkey():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["foo"] = "bar"
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "foo" in str(exc.value)


# === Rejeição: props ===

def test_rejects_prescription_without_value_prop():
    payload = _make_payload(prescription_props={})
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "value" in str(exc.value).lower()


def test_rejects_prescription_with_extra_prop():
    payload = _make_payload(prescription_props={
        "value": {"path": "/prescription"},
        "label": "x",
        "fooBar": "extra",
    })
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


# === Rejeição: path ===

def test_rejects_when_path_missing_from_data_model():
    payload = _make_payload(data_model={})
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "/prescription" in str(exc.value)


def test_rejects_textfield_with_missing_path():
    """Path-existence check aplica a primitivos também (regression)."""
    payload = {
        "a2ui_version": "0.8",
        "surfaceId": "tf-1",
        "surfaceUpdate": {
            "components": [
                {"id": "root", "component": {"Column": {"children": ["tf"]}}},
                {"id": "tf", "component": {"TextField": {
                    "label": "Q", "value": {"path": "/inexistente"},
                }}},
            ],
        },
        "dataModelUpdate": {},
        "beginRendering": {"surfaceId": "tf-1", "root": "root"},
    }
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    msg = str(exc.value)
    assert "/inexistente" in msg
    assert "tf" in msg
```

- [ ] **Step 8: Rodar — esperado PASS**

```bash
cd backend && uv run pytest tests/a2ui/test_validate_graph_with_jsonschema.py -v
```

Expected: 17 passed (5 accept + 12 reject).

- [ ] **Step 9: Suite backend completa — confirma nova baseline**

```bash
cd backend && uv run pytest
```

Expected: ~115 passed total (86 do baseline pós-Task-2 + 29 novos: 7 + 3 + 2 + 17).

- [ ] **Step 10: Commit**

```bash
git add backend/tests/a2ui/test_catalog_loader.py backend/tests/a2ui/test_catalog_schema_well_formed.py backend/tests/a2ui/test_catalog_examples_validate.py backend/tests/a2ui/test_validate_graph_with_jsonschema.py
git commit -m "$(cat <<'EOF'
test(catalog): cobertura do JSON Schema e da validação delegada

4 novos arquivos de teste:
- test_catalog_loader: registry derivado, types esperados, formas de spec.
- test_catalog_schema_well_formed: cada props_schema e data_schema é
  JSON Schema 2020-12 válido (pega typos no boot).
- test_catalog_examples_validate: cada examples[].payload valida
  contra o envelope A2UI (defesa contra regressão de few-shots).
- test_validate_graph_with_jsonschema: substituto consolidado dos
  tests apagados de prescription_props.py e prescription_data.py.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 4: `prompt_builder.py` + refator de `prompts.py`

Substitui o f-string longo de `SYSTEM_PROMPT` por geração modular a partir do JSON.

**Files:**
- Create: `backend/app/agent/prompt_builder.py`
- Create: `backend/tests/agent/test_prompt_builder.py`
- Modify: `backend/app/agent/prompts.py`
- Create: `docs/prompts/system-prompt-v3.md`

- [ ] **Step 1: Criar `backend/app/agent/prompt_builder.py`**

```python
"""Gera o system prompt iterando o catálogo JSON.

A estrutura externa do prompt (texto sobre quando responder em
texto vs A2UI, regras estritas, tom) vive como constantes de texto
neste módulo. Os blocos dinâmicos (lista de tipos, seções por
componente de domínio, formato de submissão) são gerados iterando
``catalog["components"]``.

Adicionar componente novo = editar 1 arquivo JSON. ZERO mudança
neste módulo a cada componente novo (a não ser que mude estrutura
de prompt em si).
"""
from __future__ import annotations
from typing import Any
import json


_ROLE_HEADER = """\
Você é um assistente clínico. O usuário do chat é um MÉDICO em
atendimento ao paciente. Seu papel é apoiá-lo gerando formulários
estruturados quando ele precisar coletar dados (anamnese, prescrição,
solicitação de exames, etc.) e respondendo em texto curto e direto
quando a pergunta for conceitual ou a tarefa não exigir formulário."""


_WHEN_TEXT = """\
# Quando responder em TEXTO

- Perguntas conceituais ("qual a dose máxima de X?", "diferença entre Y e Z").
- Continuação de conversa após formulário ("ok, próximo passo").
- Confirmações curtas, esclarecimentos."""


_WHEN_A2UI = """\
# Quando responder com FORMULÁRIO A2UI

- Médico pede explicitamente: "monta uma anamnese", "ficha de prescrição".
- Médico descreve um cenário onde estruturar dados ajuda: "preciso registrar
  os sintomas do paciente cardiopata"."""


_STRICT_RULES = """\
## Regras estritas

- IDs únicos dentro do form.
- `beginRendering.root` referencia o `Column` que envolve tudo.
- Toda `value: {path: "/x"}` deve ter `x` em `dataModelUpdate`.
- Sempre incluir um `Button` final com `action.name == "submit_form"`.
- `dataModelUpdate` em geral é objeto plano. Componentes de domínio
  usam sub-objeto canônico no path declarado."""


_TONE = """\
## Tom

Profissional, direto, em português brasileiro. Linguagem clínica adequada.
Sem floreios. Sem auto-referência ("como assistente, eu...")."""


def _render_payload_format(version: str) -> str:
    return f"""\
# Como gerar A2UI

Ao gerar formulário, responda APENAS com um único bloco JSON A2UI v{version} —
sem texto antes ou depois, sem markdown wrapper. Schema:

```
{{
  "a2ui_version": "{version}",
  "surfaceId": "<slug-único-do-form>",
  "surfaceUpdate": {{
    "components": [
      {{ "id": "<unique>", "component": {{ "<Type>": {{ ...props }} }} }}
    ]
  }},
  "dataModelUpdate": {{ "<field_name>": null_or_default }},
  "beginRendering": {{ "surfaceId": "<mesmo>", "root": "<id-da-Column-raiz>" }}
}}
```"""


def _render_component_types(catalog: dict) -> str:
    """Lista todos os tipos disponíveis. Domínio ganha referência à seção."""
    n = len(catalog["components"])
    lines = [f"## Component types permitidos ({n})", ""]
    for name, defn in catalog["components"].items():
        if "data" in defn:
            lines.append(f"- `{name}` — componente de domínio (ver seção dedicada abaixo).")
        else:
            lines.append(f"- `{name}` — primitivo.")
    return "\n".join(lines)


def _format_enum(values: list[str]) -> str:
    """Formata uma lista de valores como bullets entre chaves."""
    return ", ".join(repr(v) for v in values)


def _extract_enum(prop: dict) -> list[str] | None:
    """Extrai enum de uma propriedade JSON Schema, considerando oneOf [enum, null]."""
    if "enum" in prop:
        return prop["enum"]
    if "oneOf" in prop:
        for branch in prop["oneOf"]:
            if "enum" in branch:
                return branch["enum"]
    return None


def _render_field_type(field_name: str, prop: dict, optional: bool) -> str:
    """Render uma linha descrevendo o tipo de um sub-campo."""
    enum = _extract_enum(prop)
    nullable = optional or (
        "oneOf" in prop and any(b.get("type") == "null" for b in prop["oneOf"])
    )
    suffix = " ou null" if nullable else ""

    if enum is not None:
        return f"- `{field_name}`: string ∈ {{ {_format_enum(enum)} }}{suffix}."
    if "type" in prop:
        t = prop["type"]
        constraint = ""
        if prop.get("exclusiveMinimum") is not None:
            constraint = f" > {prop['exclusiveMinimum']}"
        elif prop.get("minimum") is not None:
            constraint = f" >= {prop['minimum']}"
        return f"- `{field_name}`: {t}{constraint}{suffix}."
    # oneOf sem enum (ex.: number | null)
    if "oneOf" in prop:
        types = [b.get("type", "?") for b in prop["oneOf"]]
        non_null = [t for t in types if t != "null"]
        constraint = ""
        for branch in prop["oneOf"]:
            if branch.get("exclusiveMinimum") is not None:
                constraint = f" > {branch['exclusiveMinimum']}"
        if non_null:
            return f"- `{field_name}`: {non_null[0]}{constraint}{suffix}."
    return f"- `{field_name}`: ?"


def _render_few_shot(example: dict) -> str:
    user_msg = example["userMessage"]
    payload_json = json.dumps(example["payload"], indent=2, ensure_ascii=False)
    return f"""\
## Few-shot

User: "{user_msg}"

Assistant (responde APENAS com o JSON abaixo, sem texto):

```
{payload_json}
```"""


def _render_domain_section(name: str, defn: dict) -> str:
    """Gera a seção do prompt para um componente de domínio."""
    description = defn.get("description", "")
    data_props: dict[str, Any] = defn["data"]["properties"]
    data_keys = list(data_props.keys())
    required_on_submit = defn.get("requiredOnSubmit", [])
    required_set = set(required_on_submit)

    lines = [f"# Componente de domínio: `{name}`"]
    if description:
        lines.append("")
        lines.append(description)

    lines.append("")
    lines.append("## Shape do payload")
    lines.append("")
    lines.append("```")
    lines.append(f'{{ "id": "<id>", "component": {{ "{name}": {{')
    lines.append('  "value": { "path": "/<path-do-sub-objeto>" }')
    if defn.get("props", {}).get("properties", {}).get("label"):
        lines.append('  // "label" opcional')
    lines.append("}} }}")
    lines.append("```")

    lines.append("")
    lines.append("## Sub-chaves canônicas")
    lines.append("")
    lines.append(
        f"Em `dataModelUpdate` deve haver `{{ \"<chave-do-path>\": {{ ... {len(data_keys)} sub-chaves ... }} }}`."
    )
    lines.append(f"Sub-chaves: {_format_enum(data_keys)}.")
    lines.append("")
    if required_on_submit:
        lines.append(
            "Required (não podem ficar em branco quando o médico submeter):"
        )
        lines.append(_format_enum(required_on_submit) + ".")
        lines.append("")

    lines.append("Tipos:")
    for key, prop in data_props.items():
        lines.append(_render_field_type(key, prop, optional=key not in required_set))

    examples = defn.get("examples", [])
    if examples:
        lines.append("")
        lines.append(_render_few_shot(examples[0]))

    return "\n".join(lines)


def _render_submission_format(catalog: dict) -> str:
    """Documenta o formato em que submissões chegam ao agent."""
    domain_with_data = [
        name for name, defn in catalog["components"].items() if "data" in defn
    ]
    body = """\
# Quando o médico submete o formulário

Você recebe na próxima mensagem do user algo como:

```
[Form submission] Surface 'anamnese-001':
- queixa_principal: ...
- idade: 58
```"""
    if domain_with_data:
        body += """

Para componentes de domínio o sub-objeto é expandido com indentação:

```
[Form submission] Surface 'rx-amox-1':
- prescription:
  - medication: Amoxicilina
  - dose: 500
  - doseUnit: mg
  - frequency: 3x ao dia (8/8h)
  - route: Oral
  - duration: 7
  - durationUnit: dias
```"""
    body += """

Use isso como contexto para a próxima resposta (texto resumindo / sugerindo
próximo passo, OU outro formulário, conforme apropriado).

## Edição de formulário anterior

Quando o médico pedir para ajustar dados já submetidos ("aumenta a duração
pra 10 dias"), gere outro componente do mesmo tipo (mesmo `surfaceId`
ou um novo) e injete em `dataModelUpdate` o sub-objeto anterior **com os
ajustes solicitados**. O renderer carrega o form pré-populado."""
    return body


def build_system_prompt(catalog: dict) -> str:
    """Monta o system prompt completo iterando o catálogo."""
    sections: list[str] = [
        _ROLE_HEADER,
        _WHEN_TEXT,
        _WHEN_A2UI,
        _render_payload_format(catalog["version"]),
        _render_component_types(catalog),
        _STRICT_RULES,
    ]
    # Seções por componente de domínio
    for name, defn in catalog["components"].items():
        if "data" in defn:
            sections.append(_render_domain_section(name, defn))
    sections.append(_render_submission_format(catalog))
    sections.append(_TONE)
    return "\n\n".join(sections)
```

- [ ] **Step 2: Criar `backend/tests/agent/test_prompt_builder.py`**

```python
from app.a2ui.catalog_loader import CATALOG
from app.agent.prompt_builder import (
    build_system_prompt,
    _render_component_types,
    _render_domain_section,
    _render_field_type,
    _extract_enum,
    _render_few_shot,
)


# === Smoke do builder completo ===

def test_build_system_prompt_returns_non_empty_string():
    prompt = build_system_prompt(CATALOG)
    assert isinstance(prompt, str)
    assert len(prompt) > 500


def test_build_system_prompt_contains_role_keyword():
    """Preserva a invariante do test_run_agent_includes_system_prompt."""
    prompt = build_system_prompt(CATALOG)
    assert "MÉDICO" in prompt


def test_build_system_prompt_lists_all_component_types():
    prompt = build_system_prompt(CATALOG)
    for name in CATALOG["components"].keys():
        assert f"`{name}`" in prompt, f"missing component reference: {name}"


def test_build_system_prompt_includes_domain_section_for_prescription():
    prompt = build_system_prompt(CATALOG)
    assert "Componente de domínio: `Prescription`" in prompt


def test_build_system_prompt_does_not_include_domain_section_for_primitives():
    prompt = build_system_prompt(CATALOG)
    assert "Componente de domínio: `Column`" not in prompt
    assert "Componente de domínio: `TextField`" not in prompt


def test_build_system_prompt_interpolates_frequency_enum():
    prompt = build_system_prompt(CATALOG)
    assert "3x ao dia (8/8h)" in prompt
    assert "1x ao dia" in prompt


def test_build_system_prompt_interpolates_route_enum():
    prompt = build_system_prompt(CATALOG)
    assert "Oral" in prompt
    assert "Endovenosa (IV)" in prompt


def test_build_system_prompt_includes_few_shot_user_message():
    prompt = build_system_prompt(CATALOG)
    assert "amoxicilina" in prompt.lower()


def test_build_system_prompt_includes_few_shot_payload():
    prompt = build_system_prompt(CATALOG)
    assert '"a2ui_version": "0.8"' in prompt
    assert '"surfaceId": "rx-amox-1"' in prompt


# === Helpers em isolamento ===

def test_extract_enum_from_direct_property():
    prop = {"type": "string", "enum": ["a", "b", "c"]}
    assert _extract_enum(prop) == ["a", "b", "c"]


def test_extract_enum_from_oneof_with_null():
    prop = {"oneOf": [{"type": "string", "enum": ["x", "y"]}, {"type": "null"}]}
    assert _extract_enum(prop) == ["x", "y"]


def test_extract_enum_returns_none_for_plain_type():
    prop = {"type": "string"}
    assert _extract_enum(prop) is None


def test_render_field_type_for_enum():
    line = _render_field_type("frequency", {"type": "string", "enum": ["a", "b"]}, optional=False)
    assert "frequency" in line
    assert "'a'" in line
    assert "'b'" in line


def test_render_field_type_for_optional_oneof_null():
    prop = {"oneOf": [{"type": "number", "exclusiveMinimum": 0}, {"type": "null"}]}
    line = _render_field_type("duration", prop, optional=True)
    assert "duration" in line
    assert "ou null" in line


def test_render_field_type_for_number_with_constraint():
    line = _render_field_type("dose", {"type": "number", "exclusiveMinimum": 0}, optional=False)
    assert "> 0" in line


def test_render_component_types_lists_domain_with_marker():
    catalog = {"components": {
        "Foo": {"props": {}},
        "Bar": {"props": {}, "data": {}},
    }}
    out = _render_component_types(catalog)
    assert "`Foo`" in out
    assert "`Bar`" in out
    assert "componente de domínio" in out  # Bar é domínio
    assert "primitivo" in out               # Foo é primitivo


def test_render_domain_section_includes_required_keys():
    component = CATALOG["components"]["Prescription"]
    section = _render_domain_section("Prescription", component)
    for key in component["requiredOnSubmit"]:
        assert key in section


def test_render_few_shot_includes_user_and_payload():
    example = {
        "userMessage": "test message",
        "payload": {"a2ui_version": "0.8", "x": 1},
    }
    out = _render_few_shot(example)
    assert "test message" in out
    assert '"a2ui_version": "0.8"' in out
```

- [ ] **Step 3: Rodar — esperado PASS**

```bash
cd backend && uv run pytest tests/agent/test_prompt_builder.py -v
```

Expected: 18 passed.

- [ ] **Step 4: Substituir `backend/app/agent/prompts.py`** completo:

```python
"""System prompt e few-shots para o agente médico.

A partir de Sprint 2 o prompt é GERADO iterando
``catalog/v0_8/catalog.json`` via ``prompt_builder.build_system_prompt``.
A cópia humana renderizada está em ``docs/prompts/system-prompt-v3.md``.
Quando alterar o catálogo (adicionar componente, mudar enum), regerar
a cópia humana com ``python -c "from app.agent.prompts import SYSTEM_PROMPT; print(SYSTEM_PROMPT)" > docs/prompts/system-prompt-v3.md``.
"""
from app.a2ui.catalog import CATALOG
from app.agent.prompt_builder import build_system_prompt


SYSTEM_PROMPT: str = build_system_prompt(CATALOG)


def serialize_action_message(action_payload: dict) -> str:
    """Converte uma submissão de form em prosa para a LLM raciocinar.

    Entrada: ``{"type":"action","action_name":"submit_form","surfaceId":"...","dataModel":{...}}``
    Saída: texto humano linha-a-linha. Sub-objetos (1 nível) são
    expandidos com indentação de 2 espaços. Estruturas mais profundas
    caem em ``str()`` (Python repr) — POC não usa.
    """
    surface_id = action_payload.get("surfaceId", "<unknown>")
    data = action_payload.get("dataModel", {})
    lines = [f"[Form submission] Surface '{surface_id}':"]
    for key, value in data.items():
        if isinstance(value, dict):
            lines.append(f"- {key}:")
            for subkey, subvalue in value.items():
                lines.append(f"  - {subkey}: {subvalue}")
        else:
            lines.append(f"- {key}: {value}")
    return "\n".join(lines)
```

- [ ] **Step 5: Rodar suite backend completa**

```bash
cd backend && uv run pytest
```

Expected: PASS. Inclui o existente `test_run_agent_includes_system_prompt` (verifica `MÉDICO` no prompt) e os novos testes do prompt_builder.

- [ ] **Step 6: Gerar cópia humana do prompt v3**

```bash
cd backend && uv run python -c "from app.agent.prompts import SYSTEM_PROMPT; print(SYSTEM_PROMPT)" > ../docs/prompts/system-prompt-v3.md
```

Adicionar header ao topo do arquivo (manualmente — ou via subseção do plan; aqui faço ambos os steps separados):

Editar `docs/prompts/system-prompt-v3.md` para começar com:

```markdown
# System Prompt v3 (2026-04-29)

> **AVISO**: agora gerado, não escrito. A fonte de verdade é
> `catalog/v0_8/catalog.json` lido por `backend/app/agent/prompt_builder.py`.
> Esta cópia humana é o output renderizado, regerável via:
>
> ```bash
> cd backend && uv run python -c "from app.agent.prompts import SYSTEM_PROMPT; print(SYSTEM_PROMPT)"
> ```
>
> Mudanças no catálogo (novo componente, novo enum) atualizam o prompt
> automaticamente; basta regerar este arquivo para revisão humana.

## Mudanças relativas à v2

- Listas controladas (frequência, via, unidades) interpoladas a
  partir do JSON Schema do componente, não de constantes Python.
- Seção "Componente de domínio: `<Nome>`" gerada por iteração — a
  cada componente novo adicionado ao catálogo, o prompt ganha a
  seção sem alteração no `prompt_builder.py`.
- Estrutura mantida (Role, When-text, When-A2UI, Component types,
  Strict rules, Domain sections, Submission format, Tone).

---

```

E em seguida, o output do prompt renderizado.

- [ ] **Step 7: Suíte backend completa final**

```bash
cd backend && uv run pytest
```

Expected: ~133 passed (115 da Task 3 + 18 do prompt_builder). Já estamos acima do baseline original de 110.

- [ ] **Step 8: Commit**

```bash
git add backend/app/agent/prompt_builder.py backend/app/agent/prompts.py backend/tests/agent/test_prompt_builder.py docs/prompts/system-prompt-v3.md
git commit -m "$(cat <<'EOF'
feat(prompt): builder modular gera system prompt do catalog.json

prompt_builder.build_system_prompt itera catalog["components"]
para gerar seções por componente de domínio. Listas controladas
(frequency, route, etc.) extraídas dos enums do JSON Schema —
adicionar componente novo = editar 1 arquivo JSON.

prompts.py vira shim chamando o builder; serialize_action_message
preservada (Sprint 1).

Cópia humana do prompt em system-prompt-v3.md, regerável via
python -c "from app.agent.prompts import SYSTEM_PROMPT; print(...)".

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 5: Frontend `catalog_loader.ts` + tests

Criar o loader frontend, sem ainda mudar widgets.

**Files:**
- Create: `frontend/src/a2ui/catalog_loader.ts`
- Create: `frontend/src/a2ui/catalog_loader.test.ts`

- [ ] **Step 1: Criar `frontend/src/a2ui/catalog_loader.ts`**

```typescript
/**
 * Loader do catálogo A2UI a partir de catalog/v0_8/catalog.json.
 *
 * Source of truth única — o backend (catalog_loader.py) lê o MESMO
 * arquivo. Drift entre back e front é impossível por construção.
 *
 * Vite resolve `@catalog/catalog.json` via alias configurado em
 * vite.config.ts e tsconfig.app.json.
 */
import catalog from '@catalog/catalog.json'

export { catalog }

export const A2UI_VERSION: string = catalog.version

export const ALLOWED_COMPONENT_TYPES: string[] = Object.keys(catalog.components)

export function getDomainComponents(): string[] {
  const components = catalog.components as Record<string, { data?: unknown }>
  return Object.keys(components).filter((name) => 'data' in components[name]!)
}

export function getEnum(componentName: string, field: string): string[] {
  const components = catalog.components as Record<string, any>
  const component = components[componentName]
  return component?.data?.properties?.[field]?.enum ?? []
}

export function getRequiredOnSubmit(componentName: string): string[] {
  const components = catalog.components as Record<string, any>
  return components[componentName]?.requiredOnSubmit ?? []
}
```

- [ ] **Step 2: Criar `frontend/src/a2ui/catalog_loader.test.ts`**

```typescript
import { describe, expect, it } from 'vitest'
import {
  catalog,
  A2UI_VERSION,
  ALLOWED_COMPONENT_TYPES,
  getDomainComponents,
  getEnum,
  getRequiredOnSubmit,
} from './catalog_loader'

describe('catalog_loader', () => {
  it('exposes A2UI_VERSION from JSON', () => {
    expect(A2UI_VERSION).toBe('0.8')
  })

  it('ALLOWED_COMPONENT_TYPES contains all 10 expected names', () => {
    const expected = [
      'Column', 'Text', 'TextField', 'NumberInput', 'Select',
      'RadioGroup', 'Checkbox', 'DateTimeInput', 'Button',
      'Prescription',
    ]
    for (const name of expected) {
      expect(ALLOWED_COMPONENT_TYPES).toContain(name)
    }
    expect(ALLOWED_COMPONENT_TYPES).toHaveLength(expected.length)
  })

  it('getDomainComponents returns only Prescription (1 domain component)', () => {
    expect(getDomainComponents()).toEqual(['Prescription'])
  })

  it('getEnum returns the frequency list', () => {
    const freqs = getEnum('Prescription', 'frequency')
    expect(freqs).toContain('3x ao dia (8/8h)')
    expect(freqs).toContain('1x ao dia')
    expect(freqs.length).toBeGreaterThan(3)
  })

  it('getEnum returns the route list', () => {
    const routes = getEnum('Prescription', 'route')
    expect(routes).toContain('Oral')
    expect(routes).toContain('Endovenosa (IV)')
  })

  it('getEnum returns the doseUnit list', () => {
    expect(getEnum('Prescription', 'doseUnit')).toContain('mg')
  })

  it('getEnum returns empty array for field without enum (medication is free text)', () => {
    expect(getEnum('Prescription', 'medication')).toEqual([])
  })

  it('getEnum does not crash on unknown component name', () => {
    expect(getEnum('NaoExiste', 'foo')).toEqual([])
  })

  it('getEnum does not crash on unknown field', () => {
    expect(getEnum('Prescription', 'nonExistentField')).toEqual([])
  })

  it('getRequiredOnSubmit returns the 5 expected fields', () => {
    const required = getRequiredOnSubmit('Prescription')
    expect(required).toEqual(['medication', 'dose', 'doseUnit', 'frequency', 'route'])
  })

  it('getRequiredOnSubmit returns empty array for primitive', () => {
    expect(getRequiredOnSubmit('TextField')).toEqual([])
  })

  it('catalog dict is exposed for direct inspection', () => {
    expect(catalog.version).toBe('0.8')
    expect(catalog.components).toHaveProperty('Prescription')
  })
})
```

- [ ] **Step 3: Rodar — esperado PASS**

```bash
cd frontend && npm test -- --run src/a2ui/catalog_loader.test.ts
```

Expected: 12 passed.

- [ ] **Step 4: Suíte frontend completa**

```bash
cd frontend && npm test -- --run
```

Expected: 55 passed (43 + 12 novos), 0 failures. Widgets ainda usam constantes hard-coded — Tasks 6 e 7 fecham.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/a2ui/catalog_loader.ts frontend/src/a2ui/catalog_loader.test.ts
git commit -m "$(cat <<'EOF'
feat(catalog-frontend): loader runtime para catalog.json

catalog_loader.ts importa catalog/v0_8/catalog.json via alias
@catalog (Vite) e expõe ALLOWED_COMPONENT_TYPES, getEnum,
getDomainComponents, getRequiredOnSubmit, A2UI_VERSION.

12 tests cobrem a API. Próximas tasks (6, 7) refatoram widget e
testes de integração para usar o loader.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 6: Refator `Prescription.tsx` + ajustes nos seus testes

Substitui as constantes `PRESCRIPTION_FREQUENCIES`/etc. exportadas pelo widget por chamadas a `getEnum`/`getRequiredOnSubmit`.

**Files:**
- Modify: `frontend/src/a2ui/widgets/Prescription.tsx`
- Modify: `frontend/src/a2ui/widgets/Prescription.test.tsx`

- [ ] **Step 1: Substituir `frontend/src/a2ui/widgets/Prescription.tsx`** por:

```tsx
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useFormStateValue } from '../FormState'
import { getEnum, getRequiredOnSubmit } from '../catalog_loader'
import type { WidgetProps } from '../catalog'
import type { PrescriptionProps } from '../types'

/**
 * Listas controladas vêm do catálogo JSON em runtime — single source
 * of truth com o backend (que valida payloads contra os mesmos enums).
 */
const FREQUENCIES = getEnum('Prescription', 'frequency')
const ROUTES = getEnum('Prescription', 'route')
const DOSE_UNITS = getEnum('Prescription', 'doseUnit')
const DURATION_UNITS = getEnum('Prescription', 'durationUnit')
const REQUIRED_KEYS = new Set(getRequiredOnSubmit('Prescription'))

type Sub = {
  medication?: string
  dose?: number | null
  doseUnit?: string | null
  frequency?: string | null
  route?: string | null
  duration?: number | null
  durationUnit?: string | null
}

function isObject(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v)
}

function RequiredMark({ field }: { field: string }) {
  return REQUIRED_KEYS.has(field) ? <span className="text-red-600"> *</span> : null
}

export function Prescription({ id, props, formState }: WidgetProps<PrescriptionProps>) {
  const [raw, setRaw] = useFormStateValue(formState, props.value.path)
  const sub: Sub = isObject(raw) ? (raw as Sub) : {}
  const label = props.label ?? 'Prescrição médica'

  const updateKey = <K extends keyof Sub>(key: K, value: Sub[K]) => {
    setRaw({ ...sub, [key]: value })
  }

  return (
    <div className="rounded-md border border-slate-200 p-3 space-y-3">
      <h3 className="text-base font-medium">{label}</h3>

      <div className="space-y-1">
        <Label htmlFor={`${id}-medication`}>
          Medicamento<RequiredMark field="medication" />
        </Label>
        <Input
          id={`${id}-medication`}
          required={REQUIRED_KEYS.has('medication')}
          value={sub.medication ?? ''}
          onChange={(e) => updateKey('medication', e.target.value)}
        />
      </div>

      <div className="flex gap-2">
        <div className="flex-1 space-y-1">
          <Label htmlFor={`${id}-dose`}>
            Dose<RequiredMark field="dose" />
          </Label>
          <Input
            id={`${id}-dose`}
            type="number"
            required={REQUIRED_KEYS.has('dose')}
            value={sub.dose ?? ''}
            onChange={(e) => {
              const raw = e.target.value
              if (raw === '') {
                updateKey('dose', null)
                return
              }
              const n = Number(raw)
              if (Number.isFinite(n)) updateKey('dose', n)
            }}
          />
        </div>
        <div className="w-32 space-y-1">
          <Label htmlFor={`${id}-doseUnit`}>
            Unidade<RequiredMark field="doseUnit" />
          </Label>
          <Select
            value={sub.doseUnit ?? undefined}
            onValueChange={(v) => updateKey('doseUnit', v)}
          >
            <SelectTrigger id={`${id}-doseUnit`}>
              <SelectValue placeholder="—" />
            </SelectTrigger>
            <SelectContent>
              {DOSE_UNITS.map((u) => (
                <SelectItem key={u} value={u}>{u}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className="space-y-1">
        <Label htmlFor={`${id}-frequency`}>
          Frequência<RequiredMark field="frequency" />
        </Label>
        <Select
          value={sub.frequency ?? undefined}
          onValueChange={(v) => updateKey('frequency', v)}
        >
          <SelectTrigger id={`${id}-frequency`}>
            <SelectValue placeholder="Selecione..." />
          </SelectTrigger>
          <SelectContent>
            {FREQUENCIES.map((f) => (
              <SelectItem key={f} value={f}>{f}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="space-y-1">
        <Label htmlFor={`${id}-route`}>
          Via<RequiredMark field="route" />
        </Label>
        <Select
          value={sub.route ?? undefined}
          onValueChange={(v) => updateKey('route', v)}
        >
          <SelectTrigger id={`${id}-route`}>
            <SelectValue placeholder="Selecione..." />
          </SelectTrigger>
          <SelectContent>
            {ROUTES.map((r) => (
              <SelectItem key={r} value={r}>{r}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="flex gap-2">
        <div className="flex-1 space-y-1">
          <Label htmlFor={`${id}-duration`}>Duração (opcional)</Label>
          <Input
            id={`${id}-duration`}
            type="number"
            value={sub.duration ?? ''}
            onChange={(e) => {
              const raw = e.target.value
              if (raw === '') {
                updateKey('duration', null)
                return
              }
              const n = Number(raw)
              if (Number.isFinite(n)) updateKey('duration', n)
            }}
          />
        </div>
        <div className="w-32 space-y-1">
          <Label htmlFor={`${id}-durationUnit`}>Unidade</Label>
          <Select
            value={sub.durationUnit ?? undefined}
            onValueChange={(v) => updateKey('durationUnit', v)}
          >
            <SelectTrigger id={`${id}-durationUnit`}>
              <SelectValue placeholder="—" />
            </SelectTrigger>
            <SelectContent>
              {DURATION_UNITS.map((u) => (
                <SelectItem key={u} value={u}>{u}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>
    </div>
  )
}
```

(Compare com a versão atual: as constantes locais `PRESCRIPTION_FREQUENCIES`/etc. foram **removidas** das exportações. O widget agora chama `getEnum` no topo do módulo. `RequiredMark` substitui o asterisco hard-coded.)

- [ ] **Step 2: Substituir `frontend/src/a2ui/widgets/Prescription.test.tsx`** por:

```tsx
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { Prescription } from './Prescription'
import { getEnum, getRequiredOnSubmit } from '../catalog_loader'
import { createFormState } from '../FormState'
import type { PrescriptionProps } from '../types'

function renderWidget(initial: Record<string, unknown>) {
  const formState = createFormState(initial)
  const props: PrescriptionProps = { value: { path: '/prescription' } }
  render(
    <Prescription
      id="rx"
      props={props}
      formState={formState}
      resolveChild={() => null}
      onAction={() => {}}
    />,
  )
  return formState
}

describe('Prescription widget', () => {
  it('renders all required fields with required asterisks', () => {
    renderWidget({ prescription: {} })
    expect(screen.getByLabelText(/Medicamento/)).toBeInTheDocument()
    expect(screen.getByLabelText(/^Dose/)).toBeInTheDocument()
    expect(screen.getByText(/Frequência/)).toBeInTheDocument()
    expect(screen.getByText(/Via/)).toBeInTheDocument()
    expect(screen.getByLabelText(/Duração \(opcional\)/)).toBeInTheDocument()
  })

  it('renders pre-populated submodel values', () => {
    renderWidget({
      prescription: {
        medication: 'Amoxicilina',
        dose: 500,
        doseUnit: 'mg',
        frequency: '3x ao dia (8/8h)',
        route: 'Oral',
        duration: 7,
        durationUnit: 'dias',
      },
    })
    expect(screen.getByLabelText(/Medicamento/)).toHaveValue('Amoxicilina')
    expect(screen.getByLabelText(/^Dose/)).toHaveValue(500)
    expect(screen.getByLabelText(/Duração \(opcional\)/)).toHaveValue(7)
  })

  it('renders an empty submodel cleanly', () => {
    renderWidget({})
    expect(screen.getByLabelText(/Medicamento/)).toHaveValue('')
  })

  it('updates the submodel when the medication is typed', async () => {
    const fs = renderWidget({ prescription: {} })
    await userEvent.type(screen.getByLabelText(/Medicamento/), 'Losartana')
    const sub = (fs.snapshot() as { prescription: { medication: string } }).prescription
    expect(sub.medication).toBe('Losartana')
  })

  it('updates dose with finite numbers', async () => {
    const fs = renderWidget({ prescription: {} })
    await userEvent.type(screen.getByLabelText(/^Dose/), '500')
    const sub = (fs.snapshot() as { prescription: { dose: number } }).prescription
    expect(sub.dose).toBe(500)
  })

  it('updates frequency when an option is selected from the dropdown', async () => {
    const fs = renderWidget({ prescription: {} })
    await userEvent.click(screen.getByRole('combobox', { name: /Frequência/ }))
    await userEvent.click(screen.getByRole('option', { name: '3x ao dia (8/8h)' }))
    const sub = (fs.snapshot() as { prescription: { frequency: string } }).prescription
    expect(sub.frequency).toBe('3x ao dia (8/8h)')
  })

  it('uses controlled vocabularies from catalog_loader', () => {
    const freqs = getEnum('Prescription', 'frequency')
    const routes = getEnum('Prescription', 'route')
    expect(freqs).toContain('3x ao dia (8/8h)')
    expect(routes).toContain('Oral')
  })

  it('required asterisks reflect getRequiredOnSubmit (medication, dose, doseUnit, frequency, route)', () => {
    const required = new Set(getRequiredOnSubmit('Prescription'))
    expect(required.has('medication')).toBe(true)
    expect(required.has('dose')).toBe(true)
    expect(required.has('duration')).toBe(false)
    expect(required.has('durationUnit')).toBe(false)
  })
})
```

(Note que o teste antigo `'exposes the controlled vocabularies as exports'` que importava `PRESCRIPTION_FREQUENCIES`/`PRESCRIPTION_ROUTES` do widget foi substituído pelo equivalente lendo do `catalog_loader`. As constantes não são mais exportadas pelo widget.)

- [ ] **Step 3: Rodar — esperado PASS**

```bash
cd frontend && npm test -- --run src/a2ui/widgets/Prescription.test.tsx
```

Expected: 8 passed.

- [ ] **Step 4: Suíte frontend completa**

```bash
cd frontend && npm test -- --run
```

Expected: 55 passed total. Os widgets.test.tsx ainda funcionam porque ele NÃO importa as constantes que sumiram (importa `ALLOWED_COMPONENT_TYPES` de `types`, que será refatorado em Task 7).

- [ ] **Step 5: Commit**

```bash
git add frontend/src/a2ui/widgets/Prescription.tsx frontend/src/a2ui/widgets/Prescription.test.tsx
git commit -m "$(cat <<'EOF'
refactor(prescription-widget): consume vocabularies from catalog_loader

Listas controladas (FREQUENCIES, ROUTES, DOSE_UNITS, DURATION_UNITS)
e required keys deixam de ser hard-coded no widget — vêm runtime via
getEnum/getRequiredOnSubmit. Drift entre back e front impossível
agora (mesmo arquivo JSON).

PRESCRIPTION_* constantes não são mais exportadas. Tests do widget
ajustados pra ler do catalog_loader.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 7: Frontend `types.ts` cleanup + `widgets.test.tsx`

Limpa types que viraram dinâmicos e troca a fonte de `ALLOWED_COMPONENT_TYPES` no test de catálogo.

**Files:**
- Modify: `frontend/src/a2ui/types.ts`
- Modify: `frontend/src/a2ui/widgets/widgets.test.tsx`
- Modify: `frontend/src/a2ui/catalog.tsx` (se necessário, ajuste pequeno)

- [ ] **Step 1: Substituir `frontend/src/a2ui/types.ts`** por:

```typescript
/**
 * Types do envelope A2UI (estrutura do payload).
 *
 * A partir de Sprint 2 os types específicos por componente
 * (`PrescriptionProps`, `TextFieldProps`, etc.) e a constante
 * `ALLOWED_COMPONENT_TYPES` foram removidos — a fonte de verdade
 * é `catalog/v0_8/catalog.json`, lida em runtime por
 * `catalog_loader.ts`. Componente.props passa a ser
 * `Record<string, unknown>` genérico; cada widget faz cast/parse
 * do shape que espera (validação real é no backend, antes do
 * payload chegar ao renderer).
 */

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

// Componentes de domínio: types continuam declarados aqui pra autocomplete
// nos widgets que os consomem. Mas a *validação* deles vive no JSON Schema.
export type PrescriptionProps = {
  label?: string
  value: ValuePath
}

export type Component = {
  id: string
  component: Record<string, unknown>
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

(Removido: `ALLOWED_COMPONENT_TYPES` const, `ComponentType` derivado, `ComponentProps` união. Mantidos: types de props específicos por widget para autocomplete e o type `PrescriptionProps` que o widget importa.)

- [ ] **Step 2: Atualizar `frontend/src/a2ui/widgets/widgets.test.tsx`**

No topo do arquivo, substituir:

```typescript
import { ALLOWED_COMPONENT_TYPES } from '../types'
```

Por:

```typescript
import { ALLOWED_COMPONENT_TYPES } from '../catalog_loader'
```

(O resto do arquivo continua igual — `it.each(ALLOWED_COMPONENT_TYPES)` agora itera sobre os mesmos 10 nomes, vindo do catalog_loader.)

- [ ] **Step 3: Verificar `frontend/src/a2ui/catalog.tsx`** — sanity. Sem mudança esperada (continua mapeando `type_name → React.Component`). Mas ele importa `Component` de `types.ts`, que mudou — confirma que ainda compila.

```bash
cd frontend && npm run build
```

Expected: build passa.

- [ ] **Step 4: Suite frontend completa**

```bash
cd frontend && npm test -- --run
```

Expected: 55 passed (43 baseline + 12 catalog_loader + ajustes nos demais — total preservado).

- [ ] **Step 5: Commit**

```bash
git add frontend/src/a2ui/types.ts frontend/src/a2ui/widgets/widgets.test.tsx
git commit -m "$(cat <<'EOF'
refactor(types): types.ts perde ALLOWED_COMPONENT_TYPES e ComponentProps

ALLOWED_COMPONENT_TYPES e ComponentType derivado removidos —
catalog_loader exporta a versão runtime. ComponentProps união
removida (Component.component vira Record<string, unknown>).
Types específicos por widget mantidos pra autocomplete.

widgets.test.tsx importa ALLOWED_COMPONENT_TYPES de catalog_loader
(passou a iterar sobre os mesmos nomes, vindos do JSON).

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 8: Wrap-up — `make test`, atualizar memória de projeto

Verificação final + housekeeping.

- [ ] **Step 1: `make test` na raiz**

```bash
make test
```

Expected: backend ~133 + frontend 55 — todos verdes.

- [ ] **Step 2: Sanity manual com dev server (opcional)**

```bash
make dev
```

Em outra aba, abrir http://localhost:5173, digitar "monta uma prescrição de amoxicilina", confirmar que o form aparece com os mesmos enums (vindos do JSON), submit retorna sub-objeto canônico.

- [ ] **Step 3: Verificar git log**

```bash
git log --oneline main..HEAD
```

Expected: ~8 commits de feature + N commits de fixup (se houver). Cada commit é uma task do plano.

- [ ] **Step 4: Atualizar `~/.claude/projects/-Users-mateus-projects-poc-richform/memory/project_state.md`**

Editar manualmente para refletir:
- Sprint 2 completo: catálogo agora em `catalog/v0_8/catalog.json`.
- Adicionar componente de domínio = editar 1 arquivo JSON.
- LabRequest é o próximo (spec separado).
- Tag `0.2` será criada no merge desta branch.
- Suite atual ~133 backend + 55 frontend.

- [ ] **Step 5: Commit final (se houver alterações no repo)**

Não há mais mudanças no repo (memory do Claude vive fora dele). Pular.

---

## Critérios de aceite finais

- `make test` passa.
- `catalog/v0_8/catalog.json` é JSON Schema 2020-12 válido.
- `Prescription` é o único componente com `data` no JSON.
- Backend valida payloads via `jsonschema.validate` (não mais Pydantic models por componente nem `validate_data` Python).
- System prompt é gerado por `prompt_builder.build_system_prompt(catalog)`.
- `prompts.py` perdeu 90% do conteúdo (vira shim).
- Frontend widget `Prescription.tsx` consome listas via `getEnum` do `catalog_loader.ts`.
- Arquivos deletados: `_primitives.py`, `prescription.py`, `test_prescription_props.py`, `test_prescription_data.py`.
- Examples no JSON validam contra o próprio schema do componente (regression test em `test_catalog_examples_validate.py`).
- Drift backend↔frontend = zero (mesmo arquivo).
- `LabRequest` ainda não existe — vem em spec separado depois do merge.

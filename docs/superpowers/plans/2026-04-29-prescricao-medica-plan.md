# Prescrição Médica Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Adicionar `Prescription` como componente A2UI de domínio (forma D — base path único + sub-chaves canônicas) ao subset v0.8 do POC, evoluindo o catálogo backend para registry tipado e dando suporte a JSON pointer multinível.

**Architecture:** Backend ganha `ComponentSpec` registry em `app/a2ui/components/`; o validador delega validação por componente ao spec. Frontend ganha widget `Prescription.tsx` que gerencia um sub-objeto canônico via `useFormStateValue` apontando para `value.path` único. Listas controladas (frequência, via, unidades) vivem em constantes — em Python no spec do backend (fonte para o prompt) e espelhadas em TS no widget React.

**Tech Stack:** Python 3.12 · Pydantic v2 · pytest · React 19 · TypeScript · Vitest · Testing Library · shadcn-ui.

**Spec base:** `docs/superpowers/specs/2026-04-29-prescricao-medica-design.md` (commit 7d51d8a).

---

## File Structure

**Backend — novo:**
- `backend/app/a2ui/components/__init__.py` — define `ComponentSpec` (dataclass), agrega `REGISTRY: dict[str, ComponentSpec]`.
- `backend/app/a2ui/components/_primitives.py` — specs triviais para os 9 tipos atuais.
- `backend/app/a2ui/components/prescription.py` — listas controladas, `PrescriptionProps`, `validate_data`, `SPEC`.

**Backend — alterado:**
- `backend/app/a2ui/catalog.py` — exporta `COMPONENT_REGISTRY` e mantém `ALLOWED_COMPONENT_TYPES` derivado.
- `backend/app/a2ui/schema.py` — `ValuePath` regex multinível; helpers `_resolve_path`/`_validate_path_exists`; `validate_graph` delega ao spec.
- `backend/app/agent/output_parser.py` — `except` inclui `ValueError`.
- `backend/app/agent/prompts.py` — importa constantes de `prescription.py`, adiciona seção e few-shot, `serialize_action_message` indenta sub-objeto.

**Backend — testes novos:**
- `backend/tests/a2ui/__init__.py`
- `backend/tests/a2ui/test_value_path.py`
- `backend/tests/a2ui/test_path_resolution.py`
- `backend/tests/a2ui/test_registry.py`
- `backend/tests/a2ui/components/__init__.py`
- `backend/tests/a2ui/components/test_prescription_props.py`
- `backend/tests/a2ui/components/test_prescription_data.py`
- `backend/tests/a2ui/test_schema_prescription.py`
- `backend/tests/agent/__init__.py` (se necessário)
- `backend/tests/agent/test_serialize_action.py` (movido de inline em test_agent_graph se preferir; aqui criamos novo arquivo focado)
- `backend/tests/agent/test_smoke_prescription.py`

**Docs — novo:**
- `docs/prompts/system-prompt-v2.md` — cópia humana do prompt atualizado.

**Frontend — novo:**
- `frontend/src/a2ui/widgets/Prescription.tsx`
- `frontend/src/a2ui/widgets/Prescription.test.tsx`

**Frontend — alterado:**
- `frontend/src/a2ui/types.ts` — `PrescriptionProps`, `'Prescription'` em `ALLOWED_COMPONENT_TYPES`, união `ComponentProps`.
- `frontend/src/a2ui/FormState.ts` — `getByPath`/`setByPath` multinível. Backward compatible com paths de 1 nível.
- `frontend/src/a2ui/FormState.test.ts` — adiciona casos multinível.
- `frontend/src/a2ui/catalog.tsx` — registra `Prescription`.
- `frontend/src/a2ui/widgets/widgets.test.tsx` — `Prescription` aparece nos casos.

---

## Task 1: ValuePath aceita JSON pointer multinível

**Files:**
- Modify: `backend/app/a2ui/schema.py:21`
- Test: `backend/tests/a2ui/test_value_path.py` (novo)
- Test: `backend/tests/a2ui/__init__.py` (novo, vazio)

- [ ] **Step 1: Criar `backend/tests/a2ui/__init__.py` (arquivo vazio)**

```python
```

- [ ] **Step 2: Escrever testes falhando — `backend/tests/a2ui/test_value_path.py`**

```python
import pytest
from pydantic import ValidationError
from app.a2ui.schema import ValuePath


@pytest.mark.parametrize("path", [
    "/foo",
    "/foo_bar",
    "/_priv",
    "/a/b",
    "/prescription/medication",
    "/a/b/c/d/e",
])
def test_accepts_valid_paths(path: str):
    ValuePath.model_validate({"path": path})


@pytest.mark.parametrize("path", [
    "",
    "/",
    "foo",
    "/foo/",
    "/123",
    "/foo//bar",
    "/foo/123",
    "//foo",
    "/foo bar",
])
def test_rejects_invalid_paths(path: str):
    with pytest.raises(ValidationError):
        ValuePath.model_validate({"path": path})
```

- [ ] **Step 3: Rodar para verificar falha**

```bash
cd backend && uv run pytest tests/a2ui/test_value_path.py -v
```

Expected: **FAIL** — paths multinível como `/a/b` rejeitados pela regex atual.

- [ ] **Step 4: Atualizar regex em `schema.py`**

Trocar:
```python
    path: str = Field(pattern=r"^/[a-zA-Z_][a-zA-Z0-9_]*$")
```

Por:
```python
    path: str = Field(pattern=r"^/[a-zA-Z_][a-zA-Z0-9_]*(/[a-zA-Z_][a-zA-Z0-9_]*)*$")
```

- [ ] **Step 5: Rodar de novo — esperado PASS**

```bash
cd backend && uv run pytest tests/a2ui/test_value_path.py -v
```

Expected: **PASS** — todos os casos.

- [ ] **Step 6: Rodar suíte backend completa para regressão**

```bash
cd backend && uv run pytest
```

Expected: **PASS** — testes existentes (incluindo `test_a2ui_schema.py`) seguem passando, paths de 1 nível continuam válidos.

- [ ] **Step 7: Commit**

```bash
git add backend/app/a2ui/schema.py backend/tests/a2ui/__init__.py backend/tests/a2ui/test_value_path.py
git commit -m "$(cat <<'EOF'
feat(schema): aceitar JSON pointer multinível em ValuePath

Regex passa a aceitar /foo/bar/baz mantendo /foo válido. Habilita
componentes de domínio que apontam para sub-objetos canônicos no
dataModel.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 2: Helpers de resolução de path multinível em `schema.py`

**Files:**
- Modify: `backend/app/a2ui/schema.py`
- Test: `backend/tests/a2ui/test_path_resolution.py` (novo)

- [ ] **Step 1: Escrever testes — `backend/tests/a2ui/test_path_resolution.py`**

```python
import pytest
from app.a2ui.schema import _resolve_path, _validate_path_exists


def test_resolve_one_level():
    assert _resolve_path({"foo": 1}, "/foo") == 1


def test_resolve_two_levels():
    assert _resolve_path({"a": {"b": 2}}, "/a/b") == 2


def test_resolve_three_levels():
    assert _resolve_path({"a": {"b": {"c": "x"}}}, "/a/b/c") == "x"


def test_resolve_returns_none_for_missing_leaf():
    assert _resolve_path({"a": {"b": 1}}, "/a/c") is None


def test_resolve_raises_when_intermediate_is_not_dict():
    with pytest.raises(ValueError) as exc:
        _resolve_path({"a": 1}, "/a/b")
    assert "/a/b" in str(exc.value) or "/a" in str(exc.value)


def test_resolve_raises_when_intermediate_is_none():
    with pytest.raises(ValueError):
        _resolve_path({"a": None}, "/a/b")


def test_validate_path_exists_accepts_existing_leaf():
    _validate_path_exists({"a": {"b": 1}}, "/a/b")  # should not raise


def test_validate_path_exists_accepts_null_leaf():
    # null no leaf é aceitável (campo opcional/vazio)
    _validate_path_exists({"a": {"b": None}}, "/a/b")  # should not raise


def test_validate_path_exists_rejects_missing_leaf():
    with pytest.raises(ValueError) as exc:
        _validate_path_exists({"a": {"b": 1}}, "/a/c")
    assert "/a/c" in str(exc.value)


def test_validate_path_exists_rejects_missing_top_level():
    with pytest.raises(ValueError):
        _validate_path_exists({}, "/foo")


def test_validate_path_exists_accepts_object_leaf():
    # path apontando para sub-objeto inteiro (caso do Prescription)
    _validate_path_exists({"prescription": {"medication": ""}}, "/prescription")
```

- [ ] **Step 2: Rodar para verificar falha**

```bash
cd backend && uv run pytest tests/a2ui/test_path_resolution.py -v
```

Expected: **FAIL** — `_resolve_path`/`_validate_path_exists` ainda não existem.

- [ ] **Step 3: Adicionar helpers ao final de `backend/app/a2ui/schema.py`**

Adicionar antes da definição de `class A2UIPayload`:

```python
def _resolve_path(data: dict, path: str) -> object:
    """Caminha pelo dataModel seguindo um JSON pointer multinível.

    Retorna o valor encontrado, ou ``None`` se algum nível final não existir.
    Levanta ``ValueError`` se um nível intermediário não for ``dict`` (ou for
    ``None``) — paths quebrados estruturalmente são erro, não ausência.
    """
    if not path.startswith("/"):
        raise ValueError(f"invalid path {path!r}: must start with '/'")
    parts = path.lstrip("/").split("/")
    current: object = data
    for i, key in enumerate(parts):
        if not isinstance(current, dict):
            traversed = "/" + "/".join(parts[:i])
            raise ValueError(
                f"path {path!r}: cannot descend into non-dict at {traversed!r}"
            )
        if key not in current:
            # leaf ausente; chamadores que exigem presença devem checar via
            # _validate_path_exists.
            return None
        current = current[key]
    return current


def _validate_path_exists(data: dict, path: str) -> None:
    """Garante que o caminho final existe no dataModel.

    Aceita leaf ``None`` (campo opcional/vazio). Rejeita ausência total da
    chave no nível final (path quebrado).
    """
    if not path.startswith("/"):
        raise ValueError(f"invalid path {path!r}: must start with '/'")
    parts = path.lstrip("/").split("/")
    current: object = data
    for i, key in enumerate(parts):
        if not isinstance(current, dict):
            traversed = "/" + "/".join(parts[:i])
            raise ValueError(
                f"path {path!r}: cannot descend into non-dict at {traversed!r}"
            )
        if key not in current:
            raise ValueError(f"path {path!r}: not found in dataModel")
        current = current[key]
```

- [ ] **Step 4: Rodar — esperado PASS**

```bash
cd backend && uv run pytest tests/a2ui/test_path_resolution.py -v
```

- [ ] **Step 5: Rodar suíte backend completa**

```bash
cd backend && uv run pytest
```

Expected: **PASS** — helpers ainda não são chamados pelo validador, então nenhum comportamento muda.

- [ ] **Step 6: Commit**

```bash
git add backend/app/a2ui/schema.py backend/tests/a2ui/test_path_resolution.py
git commit -m "$(cat <<'EOF'
feat(schema): adicionar helpers _resolve_path e _validate_path_exists

Resolução multinível com erros distintos para chave ausente vs
intermediário não-dict. Ainda não usados pelo validador — Task 5
liga.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 3: Refatorar catálogo para registry tipado (mantendo backward compat)

Refator neutro em comportamento: catálogo passa de `frozenset[str]` para `dict[str, ComponentSpec]`, mas `ALLOWED_COMPONENT_TYPES` continua exportado como derivado para que os imports atuais não quebrem. Os specs dos 9 primitivos atuais ficam triviais (sem `props_model`, sem `validate_data`).

**Atenção a ciclos de import:** `catalog.py` passa a importar de `components/`, que (em Task 4) vai importar `ValuePath` de `schema.py`. Antes de habilitar o ciclo, **movemos o import top-level de `ALLOWED_COMPONENT_TYPES` em `schema.py`** para dentro do validator que o usa. Resultado: `schema.py` carrega sem tocar em `catalog.py`, e os módulos de domínio (carregados sob demanda) podem voltar a importar `ValuePath` sem fechar o ciclo na fase de carga.

**Files:**
- Modify: `backend/app/a2ui/schema.py` (mover import top-level para dentro do validator)
- Modify: `backend/app/a2ui/catalog.py`
- Create: `backend/app/a2ui/components/__init__.py`
- Create: `backend/app/a2ui/components/_primitives.py`
- Test: `backend/tests/a2ui/test_registry.py` (novo)

- [ ] **Step 1: Quebrar o ciclo em `schema.py` — mover import para dentro do validator**

Em `backend/app/a2ui/schema.py`, **remover** a linha de import top-level:

```python
from app.a2ui.catalog import ALLOWED_COMPONENT_TYPES
```

E **mover para dentro de `Component.validate_component_shape`**, no início do método:

```python
    @model_validator(mode="after")
    def validate_component_shape(self):
        # Lazy import: catalog.py importa de components/, que importa
        # ValuePath daqui. Resolver na chamada do validator (em vez
        # de no carregamento do módulo) garante que a cadeia
        # schema → catalog → components → schema feche depois de
        # ValuePath estar definida.
        from app.a2ui.catalog import ALLOWED_COMPONENT_TYPES

        if len(self.component) != 1:
            raise ValueError("'component' must have exactly one key (the type)")
        type_name = next(iter(self.component))
        if type_name not in ALLOWED_COMPONENT_TYPES:
            raise ValueError(
                f"unknown component type: {type_name!r}. "
                f"Allowed: {sorted(ALLOWED_COMPONENT_TYPES)}"
            )
        return self
```

- [ ] **Step 2: Rodar suíte backend para garantir que o lazy import não regrediu nada**

```bash
cd backend && uv run pytest
```

Expected: **PASS** — `ALLOWED_COMPONENT_TYPES` segue sendo `frozenset` em `catalog.py` (não mexemos lá ainda); só mudou onde o import acontece.

- [ ] **Step 3: Escrever teste de registry — `backend/tests/a2ui/test_registry.py`**

```python
from app.a2ui.catalog import COMPONENT_REGISTRY, ALLOWED_COMPONENT_TYPES
from app.a2ui.components import ComponentSpec


EXPECTED_PRIMITIVES = {
    "Column", "Text", "TextField", "NumberInput", "Select",
    "RadioGroup", "Checkbox", "DateTimeInput", "Button",
}


def test_registry_contains_all_primitives():
    for name in EXPECTED_PRIMITIVES:
        assert name in COMPONENT_REGISTRY, f"missing primitive spec: {name}"


def test_allowed_component_types_is_derived_from_registry():
    assert ALLOWED_COMPONENT_TYPES == frozenset(COMPONENT_REGISTRY.keys())


def test_each_spec_is_a_component_spec():
    for name, spec in COMPONENT_REGISTRY.items():
        assert isinstance(spec, ComponentSpec)
        assert spec.type_name == name


def test_primitive_specs_have_no_validation():
    # Primitivos não têm props_model nem validate_data por enquanto.
    # (Prescription terá em uma task posterior.)
    for name in EXPECTED_PRIMITIVES:
        spec = COMPONENT_REGISTRY[name]
        assert spec.props_model is None
        assert spec.validate_data is None
```

- [ ] **Step 4: Rodar — esperado FAIL**

```bash
cd backend && uv run pytest tests/a2ui/test_registry.py -v
```

Expected: **FAIL** com `ImportError` em `app.a2ui.components` ou `COMPONENT_REGISTRY`.

- [ ] **Step 5: Criar `backend/app/a2ui/components/__init__.py`**

```python
"""Registry tipado de componentes A2UI do POC.

Cada ``ComponentSpec`` declara, por tipo: o nome, opcionalmente o
modelo Pydantic de props, o conjunto de sub-chaves canônicas no
dataModel e um validador do sub-objeto associado.

Componentes primitivos (Column, Text, etc.) têm specs triviais — só
o nome. Componentes de domínio (Prescription) declaram contrato
completo aqui.

ADR 0003 segue válido: catálogo backend e frontend são espelhados
manualmente. O registry centraliza o lado backend.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable
from pydantic import BaseModel


@dataclass(frozen=True)
class ComponentSpec:
    """Descreve um tipo de componente do catálogo do POC.

    ``props_model``: Pydantic model que valida ``component[type]`` props.
    ``data_keys``: sub-chaves canônicas esperadas no sub-objeto do
        dataModel (informativo; o validador é quem aplica).
    ``validate_data``: função que valida o sub-objeto resolvido pelo
        ``value.path``. Recebe o valor resolvido (chamadores garantem
        presença antes via ``_validate_path_exists``).
    """
    type_name: str
    props_model: type[BaseModel] | None = None
    data_keys: tuple[str, ...] | None = None
    validate_data: Callable[[Any], None] | None = None


# Import depois de definir ComponentSpec para que `_primitives` possa
# importar do nosso namespace parcial sem fechar o ciclo.
from app.a2ui.components._primitives import PRIMITIVE_SPECS  # noqa: E402


REGISTRY: dict[str, ComponentSpec] = {spec.type_name: spec for spec in PRIMITIVE_SPECS}
```

- [ ] **Step 6: Criar `backend/app/a2ui/components/_primitives.py`**

```python
"""Specs triviais para os 9 componentes primitivos do POC.

Primitivos não têm validação custom de props nem de sub-objeto: os
9 tipos atuais já são validados pela estrutura do A2UIPayload (IDs,
refs, ciclos) e pela tipagem implícita do JSON. Quando algum deles
ganhar validação custom, basta preencher props_model / validate_data
aqui.
"""
from __future__ import annotations

# __init__.py define ComponentSpec antes de importar este módulo, então
# o nome já está no namespace parcial do package quando esse import
# resolve. Padrão seguro: dependência é unidirecional em runtime.
from app.a2ui.components import ComponentSpec  # type: ignore[import]


_PRIMITIVE_NAMES = (
    "Column", "Text", "TextField", "NumberInput", "Select",
    "RadioGroup", "Checkbox", "DateTimeInput", "Button",
)

PRIMITIVE_SPECS: tuple[ComponentSpec, ...] = tuple(
    ComponentSpec(type_name=name) for name in _PRIMITIVE_NAMES
)
```

- [ ] **Step 7: Atualizar `backend/app/a2ui/catalog.py`**

Substituir conteúdo por:

```python
"""Catálogo único de tipos A2UI permitidos no POC.

Toda decisão de "qual componente é válido" passa por aqui. O frontend
tem um arquivo equivalente (`frontend/src/a2ui/catalog.tsx`) que **deve
ficar em sincronia** com este — ver ADR 0003.

A partir de 2026-04-29 o catálogo é um registry tipado:
``COMPONENT_REGISTRY: dict[str, ComponentSpec]``. ``ALLOWED_COMPONENT_TYPES``
continua exportado como ``frozenset[str]`` derivado para
compatibilidade com imports existentes.
"""
from typing import Final

from app.a2ui.components import REGISTRY as COMPONENT_REGISTRY


ALLOWED_COMPONENT_TYPES: Final[frozenset[str]] = frozenset(COMPONENT_REGISTRY.keys())

A2UI_VERSION: Final[str] = "0.8"
```

- [ ] **Step 8: Rodar testes — esperado PASS**

```bash
cd backend && uv run pytest tests/a2ui/test_registry.py -v
```

- [ ] **Step 9: Rodar suíte backend completa**

```bash
cd backend && uv run pytest
```

Expected: **PASS** — testes existentes (`test_a2ui_schema.py`, `test_output_parser.py`, etc.) seguem passando porque `ALLOWED_COMPONENT_TYPES` ainda é um `frozenset[str]` com os mesmos 9 nomes.

- [ ] **Step 10: Commit**

```bash
git add backend/app/a2ui/schema.py backend/app/a2ui/catalog.py backend/app/a2ui/components/ backend/tests/a2ui/test_registry.py
git commit -m "$(cat <<'EOF'
refactor(a2ui): catálogo backend vira registry tipado de ComponentSpec

ALLOWED_COMPONENT_TYPES segue exportado como frozenset derivado para
compatibilidade. Primitivos têm specs triviais (só nome). Habilita
componentes com props_model/validate_data próprios — Prescription é
o primeiro caso, em task subsequente. Import de ALLOWED_COMPONENT_TYPES
em schema.py virou lazy (dentro do validator) para quebrar ciclo
com components/.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 4: Componente `Prescription` — constantes e `PrescriptionProps`

**Files:**
- Create: `backend/app/a2ui/components/prescription.py`
- Create: `backend/tests/a2ui/components/__init__.py` (vazio)
- Test: `backend/tests/a2ui/components/test_prescription_props.py` (novo)

- [ ] **Step 1: Criar `backend/tests/a2ui/components/__init__.py` (vazio)**

```python
```

- [ ] **Step 2: Escrever testes — `backend/tests/a2ui/components/test_prescription_props.py`**

```python
import pytest
from pydantic import ValidationError
from app.a2ui.components.prescription import (
    PrescriptionProps,
    FREQUENCIES, ROUTES, DOSE_UNITS, DURATION_UNITS,
    DATA_KEYS, REQUIRED_KEYS,
)


def test_props_accepts_minimal():
    p = PrescriptionProps.model_validate({"value": {"path": "/prescription"}})
    assert p.value.path == "/prescription"
    assert p.label == "Prescrição médica"


def test_props_accepts_custom_label():
    p = PrescriptionProps.model_validate({
        "value": {"path": "/p"},
        "label": "Receita controlada",
    })
    assert p.label == "Receita controlada"


def test_props_rejects_missing_value():
    with pytest.raises(ValidationError):
        PrescriptionProps.model_validate({"label": "x"})


def test_props_rejects_extra_fields():
    with pytest.raises(ValidationError):
        PrescriptionProps.model_validate({
            "value": {"path": "/p"},
            "label": "x",
            "foo": "bar",
        })


def test_props_rejects_value_not_object():
    with pytest.raises(ValidationError):
        PrescriptionProps.model_validate({"value": "/p"})


def test_constants_are_non_empty_tuples_of_strings():
    for const in (FREQUENCIES, ROUTES, DOSE_UNITS, DURATION_UNITS):
        assert isinstance(const, tuple)
        assert len(const) > 0
        for item in const:
            assert isinstance(item, str)
            assert item.strip() == item
            assert len(item) > 0


def test_data_keys_canonical_shape():
    assert DATA_KEYS == (
        "medication", "dose", "doseUnit", "frequency",
        "route", "duration", "durationUnit",
    )


def test_required_keys_subset_of_data_keys():
    assert set(REQUIRED_KEYS).issubset(set(DATA_KEYS))
    assert "duration" not in REQUIRED_KEYS
    assert "durationUnit" not in REQUIRED_KEYS
    for k in ("medication", "dose", "doseUnit", "frequency", "route"):
        assert k in REQUIRED_KEYS
```

- [ ] **Step 3: Rodar — esperado FAIL (`prescription` ainda não existe)**

```bash
cd backend && uv run pytest tests/a2ui/components/test_prescription_props.py -v
```

- [ ] **Step 4: Criar `backend/app/a2ui/components/prescription.py`**

```python
"""Componente A2UI de domínio: ``Prescription``.

Encapsula uma prescrição médica (1 medicamento por formulário). O
componente A2UI carrega apenas ``value: {path}`` apontando para um
sub-objeto canônico no dataModel; as sub-chaves (``medication``,
``dose``, ``doseUnit``, ``frequency``, ``route``, ``duration``,
``durationUnit``) são parte do contrato — declaradas aqui, conhecidas
pelo widget React e validadas semanticamente em ``validate_data``.

Listas controladas (frequências, vias, unidades) vivem aqui como
fonte única; o system prompt as interpola e o frontend espelha
manualmente (ADR 0003).
"""
from __future__ import annotations
from typing import Any
from pydantic import BaseModel, ConfigDict

from app.a2ui.components import ComponentSpec
from app.a2ui.schema import ValuePath


# === Listas controladas (fonte única de verdade) ===

FREQUENCIES: tuple[str, ...] = (
    "1x ao dia",
    "2x ao dia (12/12h)",
    "3x ao dia (8/8h)",
    "4x ao dia (6/6h)",
    "de 4 em 4 horas",
    "SOS (se necessário)",
    "dose única",
)

ROUTES: tuple[str, ...] = (
    "Oral",
    "Sublingual",
    "Endovenosa (IV)",
    "Intramuscular (IM)",
    "Subcutânea (SC)",
    "Tópica",
    "Inalatória",
    "Retal",
)

DOSE_UNITS: tuple[str, ...] = (
    "mg", "g", "mcg", "ml", "UI", "gotas", "comprimido(s)",
)

DURATION_UNITS: tuple[str, ...] = (
    "dias", "semanas", "meses", "uso contínuo",
)

_FREQUENCY_SET = frozenset(FREQUENCIES)
_ROUTE_SET = frozenset(ROUTES)
_DOSE_UNIT_SET = frozenset(DOSE_UNITS)
_DURATION_UNIT_SET = frozenset(DURATION_UNITS)


# === Contrato do sub-objeto no dataModel ===

DATA_KEYS: tuple[str, ...] = (
    "medication", "dose", "doseUnit",
    "frequency", "route",
    "duration", "durationUnit",
)

REQUIRED_KEYS: tuple[str, ...] = (
    "medication", "dose", "doseUnit", "frequency", "route",
)

_DATA_KEY_SET = frozenset(DATA_KEYS)


# === Props do componente A2UI ===

class PrescriptionProps(BaseModel):
    """Props mínimas do componente Prescription (forma D)."""
    model_config = ConfigDict(extra="forbid")

    value: ValuePath
    label: str = "Prescrição médica"


# === Spec será registrado em components/__init__.py via Task 6 ===
# (validate_data definida na Task 5)
```

- [ ] **Step 5: Rodar — esperado PASS**

```bash
cd backend && uv run pytest tests/a2ui/components/test_prescription_props.py -v
```

- [ ] **Step 6: Rodar suíte backend completa**

```bash
cd backend && uv run pytest
```

Expected: **PASS** — `Prescription` ainda não está no registry, então não muda comportamento global.

- [ ] **Step 7: Commit**

```bash
git add backend/app/a2ui/components/prescription.py backend/tests/a2ui/components/
git commit -m "$(cat <<'EOF'
feat(prescription): constantes clínicas e PrescriptionProps

Listas controladas (frequência, via, unidades) e contrato de
sub-chaves canônicas declarados como fonte única no backend.
Próximo passo (Task 5) adiciona validate_data; Task 6 registra
no catálogo.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 5: `validate_data` do `Prescription`

**Files:**
- Modify: `backend/app/a2ui/components/prescription.py`
- Test: `backend/tests/a2ui/components/test_prescription_data.py` (novo)

- [ ] **Step 1: Escrever testes — `backend/tests/a2ui/components/test_prescription_data.py`**

```python
import pytest
from app.a2ui.components.prescription import validate_data, FREQUENCIES, ROUTES


def _full_valid() -> dict:
    return {
        "medication": "Amoxicilina",
        "dose": 500, "doseUnit": "mg",
        "frequency": "3x ao dia (8/8h)",
        "route": "Oral",
        "duration": 7, "durationUnit": "dias",
    }


def test_accepts_full_valid_submodel():
    validate_data(_full_valid())


def test_accepts_empty_submodel():
    # sub-objeto vazio é aceito na geração (médico vai preencher)
    validate_data({})


def test_accepts_required_only_with_optional_null():
    validate_data({
        "medication": "Losartana",
        "dose": 50, "doseUnit": "mg",
        "frequency": "1x ao dia",
        "route": "Oral",
        "duration": None, "durationUnit": None,
    })


def test_rejects_non_dict():
    with pytest.raises(ValueError):
        validate_data(None)
    with pytest.raises(ValueError):
        validate_data([])
    with pytest.raises(ValueError):
        validate_data("string")


def test_rejects_unknown_subkey():
    bad = _full_valid()
    bad["foo"] = "bar"
    with pytest.raises(ValueError) as exc:
        validate_data(bad)
    assert "foo" in str(exc.value)


def test_rejects_only_unknown_subkeys():
    with pytest.raises(ValueError):
        validate_data({"foo": "bar"})


def test_rejects_invalid_frequency():
    bad = _full_valid()
    bad["frequency"] = "a cada lua cheia"
    with pytest.raises(ValueError) as exc:
        validate_data(bad)
    assert "frequency" in str(exc.value)


def test_rejects_invalid_route():
    bad = _full_valid()
    bad["route"] = "Teleporte"
    with pytest.raises(ValueError) as exc:
        validate_data(bad)
    assert "route" in str(exc.value)


def test_rejects_invalid_dose_unit():
    bad = _full_valid()
    bad["doseUnit"] = "litros"
    with pytest.raises(ValueError):
        validate_data(bad)


def test_rejects_invalid_duration_unit():
    bad = _full_valid()
    bad["durationUnit"] = "anos"
    with pytest.raises(ValueError):
        validate_data(bad)


def test_rejects_dose_zero_or_negative():
    bad = _full_valid()
    bad["dose"] = 0
    with pytest.raises(ValueError) as exc:
        validate_data(bad)
    assert "dose" in str(exc.value)
    bad["dose"] = -1
    with pytest.raises(ValueError):
        validate_data(bad)


def test_rejects_duration_zero_or_negative_when_present():
    bad = _full_valid()
    bad["duration"] = 0
    with pytest.raises(ValueError):
        validate_data(bad)
    bad["duration"] = -3
    with pytest.raises(ValueError):
        validate_data(bad)


def test_accepts_all_listed_frequencies():
    base = _full_valid()
    for f in FREQUENCIES:
        base["frequency"] = f
        validate_data(base)


def test_accepts_all_listed_routes():
    base = _full_valid()
    for r in ROUTES:
        base["route"] = r
        validate_data(base)


def test_accepts_dose_as_float():
    bad = _full_valid()
    bad["dose"] = 0.5
    validate_data(bad)


def test_rejects_dose_non_number():
    bad = _full_valid()
    bad["dose"] = "500mg"
    with pytest.raises(ValueError):
        validate_data(bad)
```

- [ ] **Step 2: Rodar — esperado FAIL (`validate_data` não existe)**

```bash
cd backend && uv run pytest tests/a2ui/components/test_prescription_data.py -v
```

- [ ] **Step 3: Implementar `validate_data` em `prescription.py`**

Substituir o final do arquivo (a partir do comentário `=== Spec será registrado ...`) por:

```python
# === Validação semântica do sub-objeto ===

def validate_data(submodel: Any) -> None:
    """Valida o sub-objeto canônico de uma prescrição.

    Aceita ``{}`` (geração inicial) e qualquer combinação parcial de
    chaves canônicas com valores escalares válidos. Rejeita:
    - tipo diferente de dict;
    - chaves fora de DATA_KEYS;
    - valores fora das allowlists;
    - dose ou duration <= 0 quando presentes.
    """
    if not isinstance(submodel, dict):
        raise ValueError(
            f"Prescription submodel must be a dict, got {type(submodel).__name__}"
        )

    unknown = set(submodel.keys()) - _DATA_KEY_SET
    if unknown:
        raise ValueError(
            f"Prescription submodel has unknown keys: {sorted(unknown)}. "
            f"Allowed: {list(DATA_KEYS)}"
        )

    # frequency
    freq = submodel.get("frequency")
    if freq is not None and freq != "" and freq not in _FREQUENCY_SET:
        raise ValueError(
            f"Prescription.frequency {freq!r} not in allowlist {list(FREQUENCIES)}"
        )

    # route
    route = submodel.get("route")
    if route is not None and route != "" and route not in _ROUTE_SET:
        raise ValueError(
            f"Prescription.route {route!r} not in allowlist {list(ROUTES)}"
        )

    # doseUnit
    dose_unit = submodel.get("doseUnit")
    if dose_unit is not None and dose_unit != "" and dose_unit not in _DOSE_UNIT_SET:
        raise ValueError(
            f"Prescription.doseUnit {dose_unit!r} not in allowlist {list(DOSE_UNITS)}"
        )

    # durationUnit
    dur_unit = submodel.get("durationUnit")
    if dur_unit is not None and dur_unit != "" and dur_unit not in _DURATION_UNIT_SET:
        raise ValueError(
            f"Prescription.durationUnit {dur_unit!r} not in allowlist {list(DURATION_UNITS)}"
        )

    # dose
    dose = submodel.get("dose")
    if dose is not None:
        if isinstance(dose, bool) or not isinstance(dose, (int, float)):
            raise ValueError(f"Prescription.dose must be a number, got {dose!r}")
        if dose <= 0:
            raise ValueError(f"Prescription.dose must be > 0, got {dose}")

    # duration
    duration = submodel.get("duration")
    if duration is not None:
        if isinstance(duration, bool) or not isinstance(duration, (int, float)):
            raise ValueError(
                f"Prescription.duration must be a number, got {duration!r}"
            )
        if duration <= 0:
            raise ValueError(f"Prescription.duration must be > 0, got {duration}")


# === Spec exportado ===

SPEC = ComponentSpec(
    type_name="Prescription",
    props_model=PrescriptionProps,
    data_keys=DATA_KEYS,
    validate_data=validate_data,
)
```

- [ ] **Step 4: Rodar — esperado PASS**

```bash
cd backend && uv run pytest tests/a2ui/components/test_prescription_data.py -v
```

- [ ] **Step 5: Rodar suíte backend completa**

```bash
cd backend && uv run pytest
```

Expected: **PASS** — `SPEC` existe mas ainda não está no registry global.

- [ ] **Step 6: Commit**

```bash
git add backend/app/a2ui/components/prescription.py backend/tests/a2ui/components/test_prescription_data.py
git commit -m "$(cat <<'EOF'
feat(prescription): validate_data + SPEC do componente

Validação semântica do sub-objeto canônico (allowlists, dose>0,
duration>0, sub-chaves desconhecidas rejeitadas, sub-objeto vazio
aceito na geração). SPEC ainda não registrado — Task 6 liga.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 6: Registrar `Prescription` no registry e ligar `validate_graph` ao spec

Este é o passo onde o componente passa a existir no catálogo e o validador delega validação por componente ao `ComponentSpec`. Quando terminar, payloads contendo `Prescription` são validados ponta-a-ponta.

**Files:**
- Modify: `backend/app/a2ui/components/__init__.py`
- Modify: `backend/app/a2ui/schema.py`
- Test: `backend/tests/a2ui/test_schema_prescription.py` (novo)
- Modify: `backend/tests/a2ui/test_registry.py` (adiciona caso de Prescription)

- [ ] **Step 1: Adicionar Prescription ao registry — `backend/app/a2ui/components/__init__.py`**

Substituir a linha final pelo bloco abaixo (mantendo o resto do arquivo):

```python
REGISTRY: dict[str, ComponentSpec] = {spec.type_name: spec for spec in PRIMITIVE_SPECS}

# Componentes de domínio. Importados após PRIMITIVE_SPECS para evitar ciclo
# (prescription importa ComponentSpec daqui).
from app.a2ui.components.prescription import SPEC as _PRESCRIPTION_SPEC  # noqa: E402

REGISTRY[_PRESCRIPTION_SPEC.type_name] = _PRESCRIPTION_SPEC
```

- [ ] **Step 2: Atualizar `backend/tests/a2ui/test_registry.py` (acrescentar testes)**

Adicionar ao final:

```python
def test_registry_contains_prescription():
    assert "Prescription" in COMPONENT_REGISTRY


def test_prescription_spec_has_validation():
    spec = COMPONENT_REGISTRY["Prescription"]
    assert spec.props_model is not None
    assert spec.validate_data is not None
    assert spec.data_keys is not None
```

- [ ] **Step 3: Escrever testes de integração — `backend/tests/a2ui/test_schema_prescription.py`**

```python
import pytest
from pydantic import ValidationError
from app.a2ui.schema import A2UIPayload


def _make_payload(*, data_model=None, prescription_path="/prescription"):
    """Builds a minimal valid payload com um Prescription."""
    return {
        "a2ui_version": "0.8",
        "surfaceId": "rx-1",
        "surfaceUpdate": {
            "components": [
                {"id": "root", "component": {"Column": {"children": ["rx", "submit"]}}},
                {"id": "rx", "component": {"Prescription": {
                    "value": {"path": prescription_path},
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


def test_accepts_full_prescription_payload():
    A2UIPayload.model_validate(_make_payload())


def test_accepts_empty_prescription_subobject():
    payload = _make_payload(data_model={"prescription": {}})
    A2UIPayload.model_validate(payload)


def test_rejects_when_path_missing_from_data_model():
    payload = _make_payload(data_model={})  # sem chave "prescription"
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "/prescription" in str(exc.value)


def test_rejects_invalid_frequency_in_payload():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["frequency"] = "a cada lua cheia"
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "frequency" in str(exc.value)


def test_rejects_negative_dose_in_payload():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["dose"] = -1
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "dose" in str(exc.value)


def test_rejects_unknown_subkey_in_payload():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["foo"] = "bar"
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "foo" in str(exc.value)


def test_rejects_prescription_without_value_prop():
    payload = _make_payload()
    payload["surfaceUpdate"]["components"][1] = {
        "id": "rx", "component": {"Prescription": {}},
    }
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)
```

- [ ] **Step 4: Rodar — esperado FAIL**

```bash
cd backend && uv run pytest tests/a2ui/test_schema_prescription.py tests/a2ui/test_registry.py -v
```

- [ ] **Step 5: Atualizar `validate_graph` em `backend/app/a2ui/schema.py`**

No corpo de `validate_graph`, **depois** do bloco de detecção de ciclos (após `return self` removido — mantenha o `return self` no final), adicionar antes do `return self`:

Localize o final atual:
```python
                if color[nbr] == WHITE:
                    stack.append((nbr, False))
        return self
```

Substitua por:
```python
                if color[nbr] == WHITE:
                    stack.append((nbr, False))

        # Validação por componente (delegada ao ComponentSpec).
        # Roda só no caminho de geração (LLM → A2UIPayload.model_validate);
        # submissões do médico não passam por aqui.
        from app.a2ui.catalog import COMPONENT_REGISTRY  # local import: evita ciclo
        data_model = self.dataModelUpdate
        for c in components:
            type_name, props = next(iter(c.component.items()))
            spec = COMPONENT_REGISTRY.get(type_name)
            if spec is None:
                continue  # tipo desconhecido — já bloqueado em Component.validate

            # 1. Props validation
            if spec.props_model is not None:
                try:
                    spec.props_model.model_validate(props)
                except Exception as e:
                    raise ValueError(
                        f"component {c.id!r} ({type_name}): invalid props — {e}"
                    ) from e

            # 2. Path existence + data validation
            value_prop = props.get("value") if isinstance(props, dict) else None
            if isinstance(value_prop, dict) and "path" in value_prop:
                path = value_prop["path"]
                # presença sempre exigida quando há value.path
                _validate_path_exists(data_model, path)
                if spec.validate_data is not None:
                    submodel = _resolve_path(data_model, path)
                    try:
                        spec.validate_data(submodel)
                    except ValueError as e:
                        raise ValueError(
                            f"component {c.id!r} ({type_name}) at {path!r}: {e}"
                        ) from e
        return self
```

- [ ] **Step 6: Rodar — esperado PASS**

```bash
cd backend && uv run pytest tests/a2ui/test_schema_prescription.py tests/a2ui/test_registry.py -v
```

- [ ] **Step 7: Rodar suíte backend completa — atenção a regressões**

```bash
cd backend && uv run pytest
```

Expected: **PASS** — incluindo `test_a2ui_schema.py`. **Nota:** o `VALID_PAYLOAD` em `test_a2ui_schema.py` aponta `value.path = "/queixa"` e `dataModelUpdate = {"queixa": ""}`, então o novo `_validate_path_exists` aceita. Outros testes desse arquivo focam em erros estruturais que continuam acionando antes da validação por componente.

> **Se houver regressão:** algum teste pode estar usando `value.path` apontando para chave ausente. Inspecione o teste, adicione a chave no `dataModelUpdate` se for caso legítimo, ou ajuste o payload para refletir a nova invariante.

- [ ] **Step 8: Commit**

```bash
git add backend/app/a2ui/components/__init__.py backend/app/a2ui/schema.py backend/tests/a2ui/test_schema_prescription.py backend/tests/a2ui/test_registry.py
git commit -m "$(cat <<'EOF'
feat(a2ui): validate_graph delega ao ComponentSpec; Prescription registrado

Após validações estruturais, validate_graph valida props (props_model)
e sub-objeto (validate_data) por componente. Path de cada value.path
é exigido no dataModel. Prescription entra no registry — payloads com
ele passam pelo pipeline completo.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 7: `output_parser` captura `ValueError` (retry path)

**Files:**
- Modify: `backend/app/agent/output_parser.py:84`
- Modify: `backend/tests/test_output_parser.py` (acrescenta caso)

- [ ] **Step 1: Acrescentar teste em `backend/tests/test_output_parser.py`**

Adicionar ao final:

```python
def test_value_error_from_validator_raises_parse_error():
    """Regression: validate_data levanta ValueError para erros semânticos.
    O parser deve capturar e converter em ParseError (caminho de retry).
    """
    raw = '''{
      "a2ui_version": "0.8",
      "surfaceId": "rx-1",
      "surfaceUpdate": {"components": [
        {"id": "root", "component": {"Column": {"children": ["rx", "submit"]}}},
        {"id": "rx", "component": {"Prescription": {"value": {"path": "/prescription"}}}},
        {"id": "submit", "component": {"Button": {"child": "lbl", "action": {"name": "submit_form"}}}},
        {"id": "lbl", "component": {"Text": {"text": "ok"}}}
      ]},
      "dataModelUpdate": {"prescription": {"frequency": "a cada lua cheia"}},
      "beginRendering": {"surfaceId": "rx-1", "root": "root"}
    }'''
    with pytest.raises(ParseError):
        parse_llm_output(raw)
```

- [ ] **Step 2: Rodar — esperado FAIL**

`ValueError` ainda escapa porque só `(ValidationError, TypeError)` são pegos.

```bash
cd backend && uv run pytest tests/test_output_parser.py::test_value_error_from_validator_raises_parse_error -v
```

> **Nota importante:** Pydantic v2 envolve a maior parte dos `ValueError` levantados em validators dentro de `ValidationError`. Se este teste passar **sem** alteração no parser, o nosso `ValueError` está sendo embrulhado e o `except` atual já o pega via `ValidationError`. Vamos verificar o output do teste:
>
> - Se passar antes da modificação: significa que o caminho atual é suficiente. Step 3 vira no-op (apenas adicionar `ValueError` por defesa).
> - Se falhar com `ValueError` cru: aplicamos a modificação.
>
> Em qualquer caso, **adicionamos `ValueError` ao tuplo** por segurança e clareza (documenta a intenção).

- [ ] **Step 3: Atualizar `output_parser.py:84`**

Trocar:
```python
    except (ValidationError, TypeError) as e:
```

Por:
```python
    except (ValidationError, TypeError, ValueError) as e:
```

E atualizar o comentário acima para incluir o caso `ValueError`:

```python
        # ValueError é levantado por validators custom (ex.: Prescription.validate_data
        # quando frequency está fora da allowlist). Pydantic v2 normalmente
        # embrulha esses em ValidationError, mas adicionamos ao tuple por
        # defesa — também cobre helpers fora de validators (ex.: _validate_path_exists).
```

- [ ] **Step 4: Rodar — esperado PASS**

```bash
cd backend && uv run pytest tests/test_output_parser.py -v
```

- [ ] **Step 5: Rodar suíte backend completa**

```bash
cd backend && uv run pytest
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/agent/output_parser.py backend/tests/test_output_parser.py
git commit -m "$(cat <<'EOF'
fix(parser): capturar ValueError além de ValidationError/TypeError

Validators custom (ex.: Prescription.validate_data) podem levantar
ValueError diretamente. Adicionado ao except para garantir que
sempre vire ParseError e ative o caminho de retry.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 8: `serialize_action_message` com sub-objeto

**Files:**
- Modify: `backend/app/agent/prompts.py:87-103` (a função `serialize_action_message`)
- Test: `backend/tests/test_agent_graph.py` (acrescenta caso)

- [ ] **Step 1: Acrescentar teste em `backend/tests/test_agent_graph.py`**

Adicionar ao final:

```python
from app.agent.prompts import serialize_action_message


def test_serialize_action_with_nested_subobject():
    payload = {
        "type": "action",
        "action_name": "submit_form",
        "surfaceId": "rx-1",
        "dataModel": {
            "prescription": {
                "medication": "Amoxicilina",
                "dose": 500,
                "doseUnit": "mg",
                "frequency": "3x ao dia (8/8h)",
                "route": "Oral",
                "duration": 7,
                "durationUnit": "dias",
            }
        },
    }
    out = serialize_action_message(payload)
    # Header da surface
    assert "rx-1" in out
    # Top-level key visible
    assert "- prescription:" in out
    # Sub-keys indented under it
    assert "  - medication: Amoxicilina" in out
    assert "  - dose: 500" in out
    assert "  - frequency: 3x ao dia (8/8h)" in out


def test_serialize_action_with_scalar_only_unchanged():
    """Backward compat: forms sem sub-objeto seguem com formato antigo."""
    payload = {
        "type": "action",
        "action_name": "submit_form",
        "surfaceId": "anam-1",
        "dataModel": {"queixa": "dor", "idade": 58},
    }
    out = serialize_action_message(payload)
    assert "- queixa: dor" in out
    assert "- idade: 58" in out
```

- [ ] **Step 2: Rodar — esperado FAIL**

```bash
cd backend && uv run pytest tests/test_agent_graph.py::test_serialize_action_with_nested_subobject -v
```

A asserção `"  - medication: Amoxicilina" in out` falha — atualmente sai como
`- prescription: {'medication': 'Amoxicilina', ...}` (Python repr do dict).

- [ ] **Step 3: Atualizar `serialize_action_message` em `backend/app/agent/prompts.py`**

Substituir a função inteira por:

```python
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

- [ ] **Step 4: Rodar — esperado PASS**

```bash
cd backend && uv run pytest tests/test_agent_graph.py -v
```

- [ ] **Step 5: Rodar suíte backend completa**

```bash
cd backend && uv run pytest
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/agent/prompts.py backend/tests/test_agent_graph.py
git commit -m "$(cat <<'EOF'
feat(agent): serialize_action_message expande sub-objetos com indentação

Formulários com sub-objeto canônico (Prescription) viram texto
hierárquico legível ao invés de Python repr. Comportamento para
dataModel plano permanece idêntico.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 9: System prompt v2 + cópia humana

**Files:**
- Modify: `backend/app/agent/prompts.py` (constante `SYSTEM_PROMPT`)
- Create: `docs/prompts/system-prompt-v2.md`

> **Nota:** este passo não tem TDD direto; o conteúdo do prompt é texto, não comportamento testável unitariamente. A Task 11 (smoke test) valida que a LLM mockada consegue produzir o few-shot da prescrição e que o pipeline aceita.

- [ ] **Step 1: Substituir `SYSTEM_PROMPT` em `backend/app/agent/prompts.py`**

No topo do arquivo, ajustar imports:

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

Substituir a definição inteira de `SYSTEM_PROMPT` por:

```python
def _bullet(items: tuple[str, ...]) -> str:
    return ", ".join(repr(i) for i in items)


SYSTEM_PROMPT = f"""\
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
{{
  "a2ui_version": "0.8",
  "surfaceId": "<slug-único-do-form>",
  "surfaceUpdate": {{
    "components": [
      {{ "id": "<unique>", "component": {{ "<Type>": {{ ...props }} }} }}
    ]
  }},
  "dataModelUpdate": {{ "<field_name>": null_or_default }},
  "beginRendering": {{ "surfaceId": "<mesmo>", "root": "<id-da-Column-raiz>" }}
}}
```

## Component types permitidos ({len(ALLOWED_COMPONENT_TYPES)})

- `Column` — layout vertical. Props: `children: [id]`.
- `Text` — texto. Props: `text: str`, `variant: "body"|"heading"`.
- `TextField` — input texto. Props: `label`, `value: {{path: "/foo"}}`,
  `multiline?: bool`, `required?: bool`, `placeholder?: str`.
- `NumberInput` — Props: `label`, `value: {{path}}`, `min?`, `max?`, `required?`.
- `Select` — Props: `label`, `value: {{path}}`, `options: [{{value, label}}]`, `required?`.
- `RadioGroup` — mesmas props do `Select`.
- `Checkbox` — Props: `label`, `value: {{path}}`, `options?: [...]` (multi-select).
- `DateTimeInput` — Props: `label`, `value: {{path}}`, `enable_date?`, `enable_time?`.
- `Button` — Props: `child: <id-de-Text>`, `action: {{name: "submit_form"}}`.
- `Prescription` — componente de domínio (ver seção dedicada abaixo).

## Regras estritas

- IDs únicos dentro do form.
- `beginRendering.root` referencia o `Column` que envolve tudo.
- Toda `value: {{path: "/x"}}` deve ter `x` em `dataModelUpdate`.
- Sempre incluir um `Button` final com `action.name == "submit_form"`.
- `dataModelUpdate` em geral é objeto plano. Componentes de domínio
  (ex.: `Prescription`) usam sub-objeto canônico no path declarado.

# Componente de domínio: `Prescription`

Use quando o médico precisa registrar uma prescrição medicamentosa
(1 medicamento por formulário; múltiplos viram múltiplos formulários
ao longo do diálogo).

## Shape do payload

```
{{ "id": "<id>", "component": {{ "Prescription": {{
  "value": {{ "path": "/prescription" }},
  "label": "Prescrição médica"
}} }} }}
```

A `label` é opcional (default "Prescrição médica"). O `path` aponta
para um sub-objeto no `dataModelUpdate` com as 7 sub-chaves canônicas
abaixo.

## Sub-chaves canônicas

Em `dataModelUpdate` deve haver `{{ "<chave-do-path>": {{ ... 7 sub-chaves ... }} }}`.
Sub-chaves: {_bullet(_RX_DATA_KEYS)}.

Required (não podem ficar em branco quando o médico submeter):
{_bullet(_RX_REQUIRED_KEYS)}.

Tipos:
- `medication`: string (nome do medicamento).
- `dose`: number > 0.
- `doseUnit`: string ∈ {{ {_bullet(_RX_DOSE_UNITS)} }}.
- `frequency`: string ∈ {{ {_bullet(_RX_FREQUENCIES)} }}.
- `route`: string ∈ {{ {_bullet(_RX_ROUTES)} }}.
- `duration`: number > 0 ou null.
- `durationUnit`: string ∈ {{ {_bullet(_RX_DURATION_UNITS)} }} ou null.

## Pré-popular vs deixar em branco

Você pode pré-popular o sub-objeto com sugestões clínicas (médico
revisa) ou enviar valores vazios/null para o médico preencher do zero.
Ambos são aceitos pela validação.

## Few-shot

User: "monta uma prescrição de amoxicilina 500mg pra ITU adulta"

Assistant (responde APENAS com o JSON abaixo, sem texto):

```
{{
  "a2ui_version": "0.8",
  "surfaceId": "rx-amox-1",
  "surfaceUpdate": {{
    "components": [
      {{ "id": "root", "component": {{ "Column": {{ "children": ["rx", "submit"] }} }} }},
      {{ "id": "rx", "component": {{ "Prescription": {{
        "value": {{ "path": "/prescription" }}
      }} }} }},
      {{ "id": "submit", "component": {{ "Button": {{
        "child": "lbl", "action": {{ "name": "submit_form" }}
      }} }} }},
      {{ "id": "lbl", "component": {{ "Text": {{ "text": "Salvar prescrição" }} }} }}
    ]
  }},
  "dataModelUpdate": {{ "prescription": {{
    "medication": "Amoxicilina",
    "dose": 500, "doseUnit": "mg",
    "frequency": "3x ao dia (8/8h)",
    "route": "Oral",
    "duration": 7, "durationUnit": "dias"
  }} }},
  "beginRendering": {{ "surfaceId": "rx-amox-1", "root": "root" }}
}}
```

# Quando o médico submete o formulário

Você recebe na próxima mensagem do user algo como:

```
[Form submission] Surface 'anamnese-001':
- queixa_principal: ...
- idade: 58
```

Para `Prescription` o sub-objeto é expandido com indentação:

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
```

Use isso como contexto para a próxima resposta (texto resumindo / sugerindo
próximo passo, OU outro formulário, conforme apropriado).

## Edição de prescrição anterior

Quando o médico pedir para ajustar uma prescrição já submetida ("aumenta
a duração pra 10 dias"), gere outro `Prescription` com o mesmo `surfaceId`
(ou um novo, se preferir começar limpo) e injete em `dataModelUpdate.prescription`
o sub-objeto anterior **com os ajustes solicitados**. O renderer carrega o
form pré-populado.

## Tom

Profissional, direto, em português brasileiro. Linguagem clínica adequada.
Sem floreios. Sem auto-referência ("como assistente, eu...").
"""
```

- [ ] **Step 2: Criar `docs/prompts/system-prompt-v2.md` com cópia humana**

```markdown
# System Prompt v2 (2026-04-29)

> Cópia humana do prompt definido em `backend/app/agent/prompts.py`.
> A constante real é gerada em runtime interpolando listas controladas
> de `backend/app/a2ui/components/prescription.py`. Esta cópia mostra
> o resultado renderizado como referência de revisão.

## Mudanças relativas à v1

- Acrescentado `Prescription` à lista de component types.
- Nova seção "Componente de domínio: `Prescription`" descrevendo:
  - Quando usar.
  - Shape do payload (forma D — base path único + sub-chaves canônicas).
  - Sub-chaves canônicas e tipos.
  - Listas controladas (frequência, via, unidades) interpoladas das
    constantes do backend.
  - Required vs opcional.
  - Padrão pré-populado vs vazio.
- Few-shot completo (prescrição de amoxicilina).
- Seção sobre serialização do submit ajustada para incluir o formato
  hierárquico de sub-objetos.
- Nova subseção "Edição de prescrição anterior" explicando como
  retomar pré-populando o sub-objeto.

## Critérios de aceite (informais)

- Modelos GPT-4o / Claude 3.5+ devem produzir o few-shot da prescrição
  com >= 95% de fidelidade ao schema.
- Modelos pequenos (Gemma 4B etc.) provavelmente continuam errando —
  ativam o caminho de retry, e em fallback retornam texto.

## Próximos passos prováveis (v3)

- RAG sobre formulário-padrão da clínica (anamnese e prescrição).
- Tuning de tom (mais conciso pós-submission).
- Avaliar se a interpolação das listas no prompt deve virar tool-call
  no protocolo Anthropic/OpenAI tools (separar dado de instrução).
```

- [ ] **Step 3: Rodar suíte backend completa para garantir que a interpolação não quebra**

```bash
cd backend && uv run pytest
```

Expected: **PASS** — testes existentes não dependem do conteúdo exato do prompt; só checam que `MÉDICO` aparece (em `test_run_agent_includes_system_prompt`).

- [ ] **Step 4: Sanity check do prompt renderizado**

```bash
cd backend && uv run python -c "from app.agent.prompts import SYSTEM_PROMPT; print(SYSTEM_PROMPT)" | head -80
```

Expected: ver as listas controladas interpoladas no texto, sem `{}` literais ou erros de f-string.

- [ ] **Step 5: Commit**

```bash
git add backend/app/agent/prompts.py docs/prompts/system-prompt-v2.md
git commit -m "$(cat <<'EOF'
feat(prompt): v2 documenta Prescription como componente de domínio

Listas controladas interpoladas das constantes Python (single source
of truth). Few-shot de prescrição de amoxicilina. Seção de edição
explicando o pré-populamento via dataModelUpdate.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 10: Smoke test backend ponta-a-ponta com LLM mockada

**Files:**
- Create: `backend/tests/agent/__init__.py` (se não existir)
- Test: `backend/tests/agent/test_smoke_prescription.py` (novo)

> **Por que smoke test:** garante que o caminho da LLM até o `ChatResponse` aceita um payload válido com `Prescription`, sem chamar OpenAI. Usa o pattern `FakeLLM` já existente em `test_agent_graph.py`.

- [ ] **Step 1: Criar `backend/tests/agent/__init__.py` se não existir**

```bash
mkdir -p backend/tests/agent && touch backend/tests/agent/__init__.py
```

(Se já existir, pular.)

- [ ] **Step 2: Escrever smoke test — `backend/tests/agent/test_smoke_prescription.py`**

```python
"""Smoke test: caminho ponta-a-ponta da geração com Prescription.

Não chama OpenAI — usa FakeLLM retornando o few-shot canônico do
prompt v2. Garante que parser, validador e registry aceitam o
payload do componente de domínio sem nenhum tropeço.
"""
import json
from langchain_core.messages import AIMessage
from app.agent.graph import run_agent
from app.agent.output_parser import parse_llm_output
from app.models import Message


_PRESCRIPTION_PAYLOAD = {
    "a2ui_version": "0.8",
    "surfaceId": "rx-amox-1",
    "surfaceUpdate": {
        "components": [
            {"id": "root", "component": {"Column": {"children": ["rx", "submit"]}}},
            {"id": "rx", "component": {"Prescription": {
                "value": {"path": "/prescription"},
            }}},
            {"id": "submit", "component": {"Button": {
                "child": "lbl", "action": {"name": "submit_form"},
            }}},
            {"id": "lbl", "component": {"Text": {"text": "Salvar prescrição"}}},
        ],
    },
    "dataModelUpdate": {"prescription": {
        "medication": "Amoxicilina",
        "dose": 500, "doseUnit": "mg",
        "frequency": "3x ao dia (8/8h)",
        "route": "Oral",
        "duration": 7, "durationUnit": "dias",
    }},
    "beginRendering": {"surfaceId": "rx-amox-1", "root": "root"},
}


class FakeLLM:
    def __init__(self, reply: str):
        self.reply = reply

    def invoke(self, messages):
        return AIMessage(content=self.reply)


def test_prescription_payload_round_trips_through_parser():
    raw = json.dumps(_PRESCRIPTION_PAYLOAD, ensure_ascii=False)
    fake = FakeLLM(raw)
    history = [Message(role="user", content="prescreva amoxicilina")]

    output = run_agent(history, llm=fake)
    parsed = parse_llm_output(output)

    assert parsed.kind == "a2ui"
    assert parsed.payload["surfaceId"] == "rx-amox-1"
    rx = next(
        c for c in parsed.payload["surfaceUpdate"]["components"]
        if c["id"] == "rx"
    )
    assert "Prescription" in rx["component"]


def test_prescription_payload_in_markdown_fence_round_trips():
    raw = "Aqui o formulário:\n\n```json\n" + json.dumps(_PRESCRIPTION_PAYLOAD) + "\n```"
    fake = FakeLLM(raw)
    history = [Message(role="user", content="prescreva amoxicilina")]
    output = run_agent(history, llm=fake)
    parsed = parse_llm_output(output)
    assert parsed.kind == "a2ui"
```

- [ ] **Step 3: Rodar — esperado PASS**

```bash
cd backend && uv run pytest tests/agent/test_smoke_prescription.py -v
```

- [ ] **Step 4: Rodar suíte backend completa**

```bash
cd backend && uv run pytest
```

- [ ] **Step 5: Commit**

```bash
git add backend/tests/agent/
git commit -m "$(cat <<'EOF'
test(smoke): caminho LLM→parser→validate aceita payload Prescription

Usa FakeLLM com o few-shot canônico do prompt v2 — sem chamada
real à OpenAI. Cobre raw JSON e fence markdown.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 11: Frontend `FormState` aceita paths multinível

**Files:**
- Modify: `frontend/src/a2ui/FormState.ts`
- Modify: `frontend/src/a2ui/FormState.test.ts`

- [ ] **Step 1: Acrescentar testes em `frontend/src/a2ui/FormState.test.ts`**

Adicionar ao final, antes do `})` que fecha o `describe`:

```typescript
  it('reads a value at a nested path', () => {
    const fs = createFormState({ prescription: { medication: 'Amox', dose: 500 } })
    expect(fs.get('/prescription/medication')).toBe('Amox')
    expect(fs.get('/prescription/dose')).toBe(500)
  })

  it('returns undefined for a missing nested leaf', () => {
    const fs = createFormState({ prescription: { medication: 'Amox' } })
    expect(fs.get('/prescription/foo')).toBeUndefined()
  })

  it('writes to a nested path immutably', () => {
    const fs = createFormState({ prescription: { medication: 'Amox', dose: 500 } })
    fs.set('/prescription/dose', 750)
    expect(fs.get('/prescription/dose')).toBe(750)
    expect(fs.get('/prescription/medication')).toBe('Amox')
  })

  it('creates intermediate objects when writing to a fresh nested path', () => {
    const fs = createFormState({})
    fs.set('/prescription/medication', 'Amox')
    expect(fs.get('/prescription/medication')).toBe('Amox')
    expect(fs.snapshot()).toEqual({ prescription: { medication: 'Amox' } })
  })

  it('reading a top-level path returns the entire sub-object', () => {
    const fs = createFormState({ prescription: { medication: 'Amox', dose: 500 } })
    expect(fs.get('/prescription')).toEqual({ medication: 'Amox', dose: 500 })
  })

  it('writes a whole sub-object at a top-level path', () => {
    const fs = createFormState({ prescription: { medication: 'old' } })
    fs.set('/prescription', { medication: 'new', dose: 250 })
    expect(fs.snapshot().prescription).toEqual({ medication: 'new', dose: 250 })
  })

  it('snapshot returns a shallow copy that does not leak sub-object mutations', () => {
    const fs = createFormState({ prescription: { medication: 'Amox' } })
    const snap = fs.snapshot()
    fs.set('/prescription/medication', 'Other')
    // Snapshot taken BEFORE the set should still see the old value.
    expect((snap.prescription as { medication: string }).medication).toBe('Amox')
  })

  it('preserves untouched siblings when writing to a nested path', () => {
    const fs = createFormState({
      prescription: { medication: 'Amox', dose: 500 },
      other: { kept: true },
    })
    fs.set('/prescription/dose', 750)
    expect(fs.snapshot().other).toEqual({ kept: true })
  })
```

- [ ] **Step 2: Rodar — esperado FAIL**

```bash
cd frontend && npm test -- --run src/a2ui/FormState.test.ts
```

- [ ] **Step 3: Substituir conteúdo de `frontend/src/a2ui/FormState.ts` por:**

```typescript
import { useEffect, useState } from 'react'
import type { DataModel } from './types'

/**
 * State holder para os valores dos inputs de um surface A2UI.
 *
 * Por que não react-hook-form: a lógica é pequena e isolada desse módulo.
 * Adicionar uma lib externa para um form que vive segundos é overkill no
 * POC. Quando o catálogo crescer, reavaliar.
 *
 * Suporta paths JSON pointer multinível (ex.: "/prescription/medication")
 * para componentes de domínio que armazenam sub-objetos canônicos no
 * dataModel. Backward compatible com paths de 1 nível.
 */
export type FormState = {
  get: (path: string) => unknown
  set: (path: string, value: unknown) => void
  snapshot: () => DataModel
  subscribe: (listener: () => void) => () => void
  validateRequired: (paths: string[]) => string[]
}

function pathParts(path: string): string[] {
  if (!path.startsWith('/')) throw new Error(`invalid path: ${path}`)
  const trimmed = path.slice(1)
  if (trimmed === '') throw new Error(`invalid path: ${path}`)
  return trimmed.split('/')
}

function getByPath(data: DataModel, path: string): unknown {
  const parts = pathParts(path)
  let current: unknown = data
  for (const key of parts) {
    if (current === null || current === undefined) return undefined
    if (typeof current !== 'object') return undefined
    current = (current as Record<string, unknown>)[key]
  }
  return current
}

function setByPath(data: DataModel, path: string, value: unknown): DataModel {
  const parts = pathParts(path)
  if (parts.length === 1) {
    return { ...data, [parts[0]!]: value }
  }
  // Walk imutável criando objetos intermediários conforme necessário.
  const root: DataModel = { ...data }
  let parent: Record<string, unknown> = root
  for (let i = 0; i < parts.length - 1; i++) {
    const key = parts[i]!
    const existing = parent[key]
    const next: Record<string, unknown> =
      existing && typeof existing === 'object' && !Array.isArray(existing)
        ? { ...(existing as Record<string, unknown>) }
        : {}
    parent[key] = next
    parent = next
  }
  parent[parts[parts.length - 1]!] = value
  return root
}

function isMissing(value: unknown): boolean {
  if (value === null || value === undefined) return true
  if (typeof value === 'string' && value.trim() === '') return true
  if (Array.isArray(value) && value.length === 0) return true
  return false
}

export function createFormState(initial: DataModel): FormState {
  let data: DataModel = { ...initial }
  const listeners = new Set<() => void>()

  return {
    get: (path) => getByPath(data, path),
    set: (path, value) => {
      data = setByPath(data, path, value)
      listeners.forEach((l) => l())
    },
    snapshot: () => ({ ...data }),
    subscribe: (listener) => {
      listeners.add(listener)
      return () => {
        listeners.delete(listener)
      }
    },
    validateRequired: (paths) => paths.filter((p) => isMissing(getByPath(data, p))),
  }
}

/**
 * Hook que re-renderiza quando o FormState muda.
 *
 * Qualquer mudança no FormState dispara re-render em todos os subscribers
 * (não há filtro por path). Para forms pequenos isso é negligível. Se
 * crescer, substituir por `useSyncExternalStore` com selector por path.
 */
export function useFormStateValue(
  formState: FormState,
  path: string,
): [unknown, (v: unknown) => void] {
  const [, force] = useState(0)
  useEffect(() => formState.subscribe(() => force((x) => x + 1)), [formState])
  return [formState.get(path), (v) => formState.set(path, v)]
}
```

- [ ] **Step 4: Rodar — esperado PASS**

```bash
cd frontend && npm test -- --run src/a2ui/FormState.test.ts
```

- [ ] **Step 5: Rodar suíte frontend completa**

```bash
cd frontend && npm test -- --run
```

Expected: **PASS** — testes existentes (paths de 1 nível) continuam funcionando.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/a2ui/FormState.ts frontend/src/a2ui/FormState.test.ts
git commit -m "$(cat <<'EOF'
feat(formstate): suporte a JSON pointer multinível

getByPath e setByPath descem por níveis aninhados, criando objetos
intermediários imutavelmente. Backward compatible com paths de 1
nível.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 12: Tipos TypeScript do `Prescription`

**Files:**
- Modify: `frontend/src/a2ui/types.ts`

- [ ] **Step 1: Adicionar `'Prescription'` ao tuple `ALLOWED_COMPONENT_TYPES`**

Em `frontend/src/a2ui/types.ts`, substituir:

```typescript
export const ALLOWED_COMPONENT_TYPES = [
  'Column',
  'Text',
  'TextField',
  'NumberInput',
  'Select',
  'RadioGroup',
  'Checkbox',
  'DateTimeInput',
  'Button',
] as const
```

Por:

```typescript
export const ALLOWED_COMPONENT_TYPES = [
  'Column',
  'Text',
  'TextField',
  'NumberInput',
  'Select',
  'RadioGroup',
  'Checkbox',
  'DateTimeInput',
  'Button',
  'Prescription',
] as const
```

- [ ] **Step 2: Adicionar `PrescriptionProps` ao final do bloco de props**

Logo antes da linha `export type ComponentProps =`:

```typescript
export type PrescriptionProps = {
  label?: string
  value: ValuePath
}
```

- [ ] **Step 3: Atualizar a união `ComponentProps`**

Substituir:

```typescript
export type ComponentProps =
  | { Column: ColumnProps }
  | { Text: TextProps }
  | { TextField: TextFieldProps }
  | { NumberInput: NumberInputProps }
  | { Select: SelectProps }
  | { RadioGroup: RadioGroupProps }
  | { Checkbox: CheckboxProps }
  | { DateTimeInput: DateTimeInputProps }
  | { Button: ButtonProps }
```

Por:

```typescript
export type ComponentProps =
  | { Column: ColumnProps }
  | { Text: TextProps }
  | { TextField: TextFieldProps }
  | { NumberInput: NumberInputProps }
  | { Select: SelectProps }
  | { RadioGroup: RadioGroupProps }
  | { Checkbox: CheckboxProps }
  | { DateTimeInput: DateTimeInputProps }
  | { Button: ButtonProps }
  | { Prescription: PrescriptionProps }
```

- [ ] **Step 4: Rodar typecheck/build (deve passar)**

```bash
cd frontend && npm run build
```

Expected: **PASS** — tipos estão fechados (`PrescriptionProps` declarado, união atualizada). O build não roda os testes Vitest, então a falha de runtime do Step 5 não bloqueia o typecheck aqui.

- [ ] **Step 5: Rodar suíte frontend (vai ter falha esperada e isolada)**

```bash
cd frontend && npm test -- --run
```

Expected: **um caso falha** em `widgets.test.tsx`: `catalog has widget for Prescription` (gerado por `it.each(ALLOWED_COMPONENT_TYPES)`). É a única regressão esperada — Tasks 13 e 14 fecham o gap. Os outros testes (incluindo os existentes da suíte) continuam verdes.

- [ ] **Step 6: Commit (com referência aos próximos passos)**

```bash
git add frontend/src/a2ui/types.ts
git commit -m "$(cat <<'EOF'
feat(types): registrar tipo Prescription em ALLOWED_COMPONENT_TYPES

PrescriptionProps adicionado à união ComponentProps. Widget
correspondente vem nas próximas tasks (suite vai ficar vermelha
em widgets.test.tsx até Task 14).

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 13: Widget React `Prescription.tsx` + testes

**Files:**
- Create: `frontend/src/a2ui/widgets/Prescription.tsx`
- Create: `frontend/src/a2ui/widgets/Prescription.test.tsx`

- [ ] **Step 1: Escrever testes — `frontend/src/a2ui/widgets/Prescription.test.tsx`**

```tsx
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { Prescription, PRESCRIPTION_FREQUENCIES, PRESCRIPTION_ROUTES } from './Prescription'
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

  it('exposes the controlled vocabularies as exports', () => {
    expect(PRESCRIPTION_FREQUENCIES.length).toBeGreaterThan(0)
    expect(PRESCRIPTION_ROUTES.length).toBeGreaterThan(0)
    expect(PRESCRIPTION_FREQUENCIES).toContain('3x ao dia (8/8h)')
    expect(PRESCRIPTION_ROUTES).toContain('Oral')
  })
})
```

- [ ] **Step 2: Rodar — esperado FAIL (widget não existe)**

```bash
cd frontend && npm test -- --run src/a2ui/widgets/Prescription.test.tsx
```

- [ ] **Step 3: Implementar widget — `frontend/src/a2ui/widgets/Prescription.tsx`**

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
import type { WidgetProps } from '../catalog'
import type { PrescriptionProps } from '../types'

/**
 * Listas controladas espelhando backend/app/a2ui/components/prescription.py.
 * ADR 0003 documenta que catálogo backend↔frontend é sincronizado
 * manualmente; o mesmo se aplica a estas listas.
 */
export const PRESCRIPTION_FREQUENCIES = [
  '1x ao dia',
  '2x ao dia (12/12h)',
  '3x ao dia (8/8h)',
  '4x ao dia (6/6h)',
  'de 4 em 4 horas',
  'SOS (se necessário)',
  'dose única',
] as const

export const PRESCRIPTION_ROUTES = [
  'Oral',
  'Sublingual',
  'Endovenosa (IV)',
  'Intramuscular (IM)',
  'Subcutânea (SC)',
  'Tópica',
  'Inalatória',
  'Retal',
] as const

export const PRESCRIPTION_DOSE_UNITS = [
  'mg', 'g', 'mcg', 'ml', 'UI', 'gotas', 'comprimido(s)',
] as const

export const PRESCRIPTION_DURATION_UNITS = [
  'dias', 'semanas', 'meses', 'uso contínuo',
] as const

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
          Medicamento<span className="text-red-600"> *</span>
        </Label>
        <Input
          id={`${id}-medication`}
          required
          value={sub.medication ?? ''}
          onChange={(e) => updateKey('medication', e.target.value)}
        />
      </div>

      <div className="flex gap-2">
        <div className="flex-1 space-y-1">
          <Label htmlFor={`${id}-dose`}>
            Dose<span className="text-red-600"> *</span>
          </Label>
          <Input
            id={`${id}-dose`}
            type="number"
            required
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
            Unidade<span className="text-red-600"> *</span>
          </Label>
          <Select
            value={sub.doseUnit ?? undefined}
            onValueChange={(v) => updateKey('doseUnit', v)}
          >
            <SelectTrigger id={`${id}-doseUnit`}>
              <SelectValue placeholder="—" />
            </SelectTrigger>
            <SelectContent>
              {PRESCRIPTION_DOSE_UNITS.map((u) => (
                <SelectItem key={u} value={u}>{u}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className="space-y-1">
        <Label htmlFor={`${id}-frequency`}>
          Frequência<span className="text-red-600"> *</span>
        </Label>
        <Select
          value={sub.frequency ?? undefined}
          onValueChange={(v) => updateKey('frequency', v)}
        >
          <SelectTrigger id={`${id}-frequency`}>
            <SelectValue placeholder="Selecione..." />
          </SelectTrigger>
          <SelectContent>
            {PRESCRIPTION_FREQUENCIES.map((f) => (
              <SelectItem key={f} value={f}>{f}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="space-y-1">
        <Label htmlFor={`${id}-route`}>
          Via<span className="text-red-600"> *</span>
        </Label>
        <Select
          value={sub.route ?? undefined}
          onValueChange={(v) => updateKey('route', v)}
        >
          <SelectTrigger id={`${id}-route`}>
            <SelectValue placeholder="Selecione..." />
          </SelectTrigger>
          <SelectContent>
            {PRESCRIPTION_ROUTES.map((r) => (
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
              {PRESCRIPTION_DURATION_UNITS.map((u) => (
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

- [ ] **Step 4: Rodar testes do widget — esperado PASS**

```bash
cd frontend && npm test -- --run src/a2ui/widgets/Prescription.test.tsx
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/a2ui/widgets/Prescription.tsx frontend/src/a2ui/widgets/Prescription.test.tsx
git commit -m "$(cat <<'EOF'
feat(widgets): Prescription consome sub-objeto canônico via /path único

7 sub-campos (medication/dose/doseUnit/frequency/route/duration/
durationUnit) gerenciados internamente como sub-objeto do dataModel.
Listas controladas como constantes exportadas.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 14: Registrar `Prescription` no `CATALOG` do front e atualizar testes

**Files:**
- Modify: `frontend/src/a2ui/catalog.tsx`
- Modify: `frontend/src/a2ui/widgets/widgets.test.tsx`

- [ ] **Step 1: Atualizar `frontend/src/a2ui/catalog.tsx`**

Adicionar import logo após `import { ButtonAction } from './widgets/ButtonAction'`:

```typescript
import { Prescription } from './widgets/Prescription'
```

E adicionar a entrada no `CATALOG` (logo após `Button`):

```typescript
  Prescription: Prescription as WidgetComponent,
```

Resultado final do mapa:

```typescript
export const CATALOG: Record<string, WidgetComponent> = {
  Column: ColumnLayout as WidgetComponent,
  Text: TextDisplay as WidgetComponent,
  TextField: TextField as WidgetComponent,
  NumberInput: NumberInput as WidgetComponent,
  Select: SelectField as WidgetComponent,
  RadioGroup: RadioGroupField as WidgetComponent,
  Checkbox: CheckboxField as WidgetComponent,
  DateTimeInput: DateTimeField as WidgetComponent,
  Button: ButtonAction as WidgetComponent,
  Prescription: Prescription as WidgetComponent,
}
```

- [ ] **Step 2: Acrescentar caso de Prescription em `widgets.test.tsx`**

Adicionar um `describe` novo ao final do arquivo:

```tsx
describe('Prescription rendering through Renderer', () => {
  const payload: A2UIPayload = {
    a2ui_version: '0.8',
    surfaceId: 'rx-1',
    surfaceUpdate: {
      components: [
        { id: 'root', component: { Column: { children: ['rx', 'submit'] } } },
        { id: 'rx', component: { Prescription: { value: { path: '/prescription' } } } },
        { id: 'submit', component: { Button: { child: 'lbl', action: { name: 'submit_form' } } } },
        { id: 'lbl', component: { Text: { text: 'Salvar' } } },
      ],
    },
    dataModelUpdate: {
      prescription: {
        medication: 'Amoxicilina',
        dose: 500, doseUnit: 'mg',
        frequency: '3x ao dia (8/8h)',
        route: 'Oral',
        duration: 7, durationUnit: 'dias',
      },
    },
    beginRendering: { surfaceId: 'rx-1', root: 'root' },
  }

  it('renders the Prescription widget without falling into the placeholder', () => {
    render(<Renderer payload={payload} onSubmit={() => {}} />)
    expect(screen.getByLabelText(/Medicamento/)).toHaveValue('Amoxicilina')
    expect(screen.getByText(/Prescrição médica/)).toBeInTheDocument()
    // Sanity: o placeholder vermelho de "componente desconhecido" não está presente
    expect(screen.queryByText(/não suportado nesta versão/)).not.toBeInTheDocument()
  })

  it('emits the full sub-object on submit', async () => {
    const onSubmit = vi.fn()
    render(<Renderer payload={payload} onSubmit={onSubmit} />)
    await userEvent.click(screen.getByRole('button', { name: 'Salvar' }))
    expect(onSubmit).toHaveBeenCalledOnce()
    const [actionName, dataModel] = onSubmit.mock.calls[0]
    expect(actionName).toBe('submit_form')
    expect(dataModel).toEqual({
      prescription: {
        medication: 'Amoxicilina',
        dose: 500, doseUnit: 'mg',
        frequency: '3x ao dia (8/8h)',
        route: 'Oral',
        duration: 7, durationUnit: 'dias',
      },
    })
  })
})
```

- [ ] **Step 3: Rodar suíte frontend completa — esperado PASS**

```bash
cd frontend && npm test -- --run
```

Expected: **PASS** — `catalog has widget for Prescription` agora encontra o widget; novos casos passam.

- [ ] **Step 4: Build do frontend para checar TS**

```bash
cd frontend && npm run build
```

Expected: build sem erro.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/a2ui/catalog.tsx frontend/src/a2ui/widgets/widgets.test.tsx
git commit -m "$(cat <<'EOF'
feat(catalog): registrar Prescription no CATALOG do front

Renderer passa a renderizar payloads com Prescription sem cair no
placeholder de componente desconhecido. widgets.test.tsx ganha
caso de render + caso de submit do sub-objeto canônico.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 15: Wrap-up — `make test` final + atualizar memory de projeto

- [ ] **Step 1: Rodar `make test` na raiz**

```bash
make test
```

Expected: **PASS** em backend e frontend.

- [ ] **Step 2: Sanity manual com dev server (opcional, não bloqueia)**

Se quiser conferir UX:

```bash
make dev
```

Em outra aba, abrir http://localhost:5173 e digitar "monta uma prescrição de amoxicilina". Form aparece com Prescription, valores pré-populados (se LLM seguir o few-shot). Submit retorna sub-objeto canônico ao backend. Assistant responde texto ("Prescrição registrada").

- [ ] **Step 3: Atualizar a memória do projeto**

Atualizar `~/.claude/projects/-Users-mateus-projects-poc-richform/memory/project_state.md` para refletir o novo estado: `Prescription` adicionado, registry tipado, JSON pointer multinível, prompt v2. Modificações sugeridas:

- Adicionar bullet sobre o novo componente.
- Atualizar contagem de testes (~45 backend, ~35 frontend após esta task).
- Remover menção a "9 widgets A2UI" se ainda existir; trocar por "10 widgets, sendo Prescription o primeiro componente de domínio com contrato canônico".
- Atualizar data ("Estado em 2026-04-29: ...").

(Edite o arquivo manualmente; este passo não tem patch automático para evitar sobrescrever notas pessoais.)

- [ ] **Step 4: Sanity check final do git log**

```bash
git log --oneline -20
```

Expected: cadeia de ~14 commits, cada um pequeno e descritivo, sem reverts.

- [ ] **Step 5: Commit final (se houver alterações pendentes)**

Se a edição manual da memory do Claude não cabe no repositório (vive em `~/.claude/`), pular este step. Caso tenha esquecido alguma docs do repo:

```bash
git status
git add docs/
git commit -m "docs: atualiza notas pós-Prescription"
```

---

## Critérios de aceite finais

- `make test` passa.
- `Prescription` aparece em `ALLOWED_COMPONENT_TYPES` (backend e frontend).
- Payloads com `Prescription` válido + sub-objeto canônico passam pelo `A2UIPayload`.
- Payloads com `frequency` / `route` / `doseUnit` / `durationUnit` fora da allowlist são rejeitados (e ativam retry da LLM).
- Payloads com `value.path` apontando para chave ausente do dataModel são rejeitados.
- Widget `Prescription.tsx` renderiza valores pré-populados, edita sub-objeto in place, e o `submit` devolve `{prescription: {...}}` canônico.
- `serialize_action_message` formata o sub-objeto com indentação, e a LLM consegue continuar a conversa lendo essa prosa.
- Documentação: spec em `docs/superpowers/specs/`, prompt em `docs/prompts/system-prompt-v2.md`, plano em `docs/superpowers/plans/`.
- Sem mudanças em `app/api/`, `app/sessions/`, `app/main.py` — o blast radius do plano é puramente dentro do A2UI/agent.

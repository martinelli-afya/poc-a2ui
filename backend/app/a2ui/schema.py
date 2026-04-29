"""Pydantic schema do subset A2UI v0.8 implementado no POC.

Spec base: https://a2ui.org/ (v0.8 stable)

Diferenças do v0.8 oficial:
- Apenas 9 component types (ver `catalog.py`).
- `dataModelUpdate` aceita só objeto plano (sem JSON pointer aninhado).
- Sem `dataModelUpdate` parcial — sempre full state.
"""
from typing import Any, Literal
from pydantic import BaseModel, Field, model_validator


class ValuePath(BaseModel):
    """Referência a um valor do dataModel via JSON pointer.

    Aceita pointers de um ou mais segmentos separados por ``/``. Cada
    segmento começa por letra ou underscore e contém letras, dígitos
    ou underscores.

    Exemplos:
    - ``{"path": "/queixa_principal"}`` aponta para
      ``dataModel["queixa_principal"]``.
    - ``{"path": "/prescription/medication"}`` aponta para
      ``dataModel["prescription"]["medication"]`` — usado por componentes
      de domínio que armazenam sub-objetos canônicos.
    """
    path: str = Field(pattern=r"^/[a-zA-Z_][a-zA-Z0-9_]*(/[a-zA-Z_][a-zA-Z0-9_]*)*$")


class Component(BaseModel):
    """Wrapper de um nó do grafo de componentes.

    Shape do v0.8: ``{ "id": "...", "component": { "<Type>": {...props} } }``.
    Validação fina por tipo é feita em `A2UIPayload.validate_graph`.
    """
    id: str = Field(min_length=1)
    component: dict[str, Any]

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


class SurfaceUpdate(BaseModel):
    components: list[Component]


class BeginRendering(BaseModel):
    surfaceId: str
    root: str


def _resolve_path(data: dict, path: str) -> Any:
    """Caminha pelo dataModel seguindo um JSON pointer multinível.

    Retorna o valor encontrado, ou ``None`` se algum nível final não existir.
    Levanta ``ValueError`` se um nível intermediário não for ``dict`` (ou for
    ``None``) — paths quebrados estruturalmente são erro, não ausência.
    """
    if not path.startswith("/"):
        raise ValueError(f"invalid path {path!r}: must start with '/'")
    parts = path.lstrip("/").split("/")
    current: Any = data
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
    current: Any = data
    for i, key in enumerate(parts):
        if not isinstance(current, dict):
            traversed = "/" + "/".join(parts[:i])
            raise ValueError(
                f"path {path!r}: cannot descend into non-dict at {traversed!r}"
            )
        if key not in current:
            raise ValueError(f"path {path!r}: not found in dataModel")
        current = current[key]


class A2UIPayload(BaseModel):
    # NOTE: keep the Literal in sync with A2UI_VERSION in catalog.py.
    # We can't use Literal[A2UI_VERSION] directly because Pydantic needs
    # a literal value at type-check time, not a runtime constant.
    a2ui_version: Literal["0.8"]
    surfaceId: str
    surfaceUpdate: SurfaceUpdate
    dataModelUpdate: dict[str, Any] = Field(default_factory=dict)
    beginRendering: BeginRendering

    @model_validator(mode="after")
    def validate_graph(self):
        if self.surfaceId != self.beginRendering.surfaceId:
            raise ValueError(
                f"surfaceId {self.surfaceId!r} does not match "
                f"beginRendering.surfaceId {self.beginRendering.surfaceId!r}"
            )

        from collections import Counter
        components = self.surfaceUpdate.components
        ids = [c.id for c in components]
        counts = Counter(ids)
        duplicates = sorted(k for k, v in counts.items() if v > 1)
        if duplicates:
            raise ValueError(f"duplicate component ids: {duplicates}")

        id_set = set(ids)
        if self.beginRendering.root not in id_set:
            raise ValueError(
                f"beginRendering.root {self.beginRendering.root!r} not in components"
            )

        # Build adjacency: parent_id -> [child_id]
        adjacency: dict[str, list[str]] = {}
        for c in components:
            type_name, props = next(iter(c.component.items()))
            children: list[str] = []
            # In the v0.8 subset only Column (children) and Button (child)
            # carry references to other components. If a future task adds a
            # composite component (e.g. Row), update this branch — otherwise
            # broken references and cycles through the new type will silently
            # pass validation. Keep this list in sync with catalog.py.
            if type_name == "Column":
                children = props.get("children", []) or []
            elif type_name == "Button":
                child = props.get("child")
                if child:
                    children = [child]
            for child_id in children:
                if child_id not in id_set:
                    raise ValueError(
                        f"component {c.id!r}: child reference {child_id!r} not found"
                    )
            adjacency[c.id] = children

        # DFS from root to detect cycles. Iterative (not recursive) to avoid
        # RecursionError on deep chains, which would escape Pydantic's
        # error machinery and surface as HTTP 500.
        WHITE, GRAY, BLACK = 0, 1, 2
        color: dict[str, int] = {i: WHITE for i in id_set}

        stack: list[tuple[str, bool]] = [(self.beginRendering.root, False)]
        while stack:
            node, returning = stack.pop()
            if returning:
                color[node] = BLACK
                continue
            if color[node] == GRAY:
                # Already on the stack, would be a self-cycle re-entry; skip.
                continue
            color[node] = GRAY
            stack.append((node, True))  # schedule BLACK marking on return
            for nbr in reversed(adjacency.get(node, [])):
                if color[nbr] == GRAY:
                    raise ValueError(
                        f"cycle detected involving components {node!r} -> {nbr!r}"
                    )
                if color[nbr] == WHITE:
                    stack.append((nbr, False))

        # Validação por componente (delegada ao ComponentSpec).
        # Sprint 2: usa jsonschema.validate em vez de Pydantic/validate_data.
        # Roda só no caminho de geração (LLM → A2UIPayload.model_validate);
        # submissões do médico não passam por aqui.
        # A validação de presença de path (_validate_path_exists) aplica
        # a TODOS os componentes com `value: {path}`, incluindo primitivos.
        import jsonschema  # local import: lib pesada, evita custo no boot
        from app.a2ui.catalog import CATALOG, COMPONENT_REGISTRY  # local: evita ciclo

        # $defs do catalog.json (p.ex. ValuePath) devem estar disponíveis
        # durante a validação dos schemas de componente que usam $ref.
        # Criamos um validator com o catalog como root schema para que
        # $ref "#/$defs/…" seja resolvível.
        _catalog_defs = CATALOG.get("$defs", {})

        def _make_schema_with_defs(sub_schema: dict) -> dict:
            """Envolve sub_schema com $defs do catalog para resolução de $ref."""
            return {"$defs": _catalog_defs, **sub_schema}

        data_model = self.dataModelUpdate
        for c in components:
            type_name, props = next(iter(c.component.items()))
            spec = COMPONENT_REGISTRY.get(type_name)
            if spec is None:
                continue  # tipo desconhecido — já bloqueado em Component.validate

            # 1. Props validation
            if spec.props_schema is not None:
                try:
                    jsonschema.validate(props, _make_schema_with_defs(spec.props_schema))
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
                        # Include the JSON path to the offending field so error
                        # messages like "frequency: 'x' is not valid" are readable.
                        field_path = "/".join(str(p) for p in e.absolute_path)
                        location = f"[{field_path}] " if field_path else ""
                        raise ValueError(
                            f"component {c.id!r} ({type_name}) at {path!r}: "
                            f"{location}{e.message}"
                        ) from e
        return self

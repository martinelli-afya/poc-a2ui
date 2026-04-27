"""Pydantic schema do subset A2UI v0.8 implementado no POC.

Spec base: https://a2ui.org/ (v0.8 stable)

Diferenças do v0.8 oficial:
- Apenas 9 component types (ver `catalog.py`).
- `dataModelUpdate` aceita só objeto plano (sem JSON pointer aninhado).
- Sem `dataModelUpdate` parcial — sempre full state.
"""
from typing import Any, Literal
from pydantic import BaseModel, Field, model_validator
from app.a2ui.catalog import ALLOWED_COMPONENT_TYPES, A2UI_VERSION


class ValuePath(BaseModel):
    """Referência a uma chave do dataModel via JSON pointer.

    Exemplo: ``{"path": "/queixa_principal"}`` aponta para
    ``dataModel["queixa_principal"]``.
    """
    path: str = Field(pattern=r"^/[a-zA-Z_][a-zA-Z0-9_]*$")


class Component(BaseModel):
    """Wrapper de um nó do grafo de componentes.

    Shape do v0.8: ``{ "id": "...", "component": { "<Type>": {...props} } }``.
    Validação fina por tipo é feita em `A2UIPayload.validate_graph`.
    """
    id: str = Field(min_length=1)
    component: dict[str, Any]

    @model_validator(mode="after")
    def validate_component_shape(self):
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


class A2UIPayload(BaseModel):
    a2ui_version: Literal["0.8"]
    surfaceId: str
    surfaceUpdate: SurfaceUpdate
    dataModelUpdate: dict[str, Any] = Field(default_factory=dict)
    beginRendering: BeginRendering

    @model_validator(mode="after")
    def validate_graph(self):
        components = self.surfaceUpdate.components
        ids = [c.id for c in components]
        if len(ids) != len(set(ids)):
            duplicates = {x for x in ids if ids.count(x) > 1}
            raise ValueError(f"duplicate component ids: {sorted(duplicates)}")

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

        # DFS from root to detect cycles
        WHITE, GRAY, BLACK = 0, 1, 2
        color: dict[str, int] = {i: WHITE for i in id_set}

        def dfs(node: str):
            color[node] = GRAY
            for nbr in adjacency.get(node, []):
                if color[nbr] == GRAY:
                    raise ValueError(
                        f"cycle detected involving components {node!r} -> {nbr!r}"
                    )
                if color[nbr] == WHITE:
                    dfs(nbr)
            color[node] = BLACK

        dfs(self.beginRendering.root)
        return self

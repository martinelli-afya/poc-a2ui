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

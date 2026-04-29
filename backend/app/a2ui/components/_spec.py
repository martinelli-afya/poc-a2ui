"""Definição da estrutura ``ComponentSpec``.

Mantida em módulo dedicado para que tanto ``__init__`` quanto
``_primitives``, ``prescription`` etc. possam importar sem depender
do namespace parcial do package — evita pegadinhas de ordem de
import.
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

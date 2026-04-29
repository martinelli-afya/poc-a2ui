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

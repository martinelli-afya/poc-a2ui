"""Catálogo único de tipos A2UI permitidos no POC.

Toda decisão de "qual componente é válido" passa por aqui. O frontend
tem um arquivo equivalente (`frontend/src/a2ui/catalog.tsx`) que **deve
ficar em sincronia** com este — ver ADR 0003.
"""
from typing import Final

ALLOWED_COMPONENT_TYPES: Final[frozenset[str]] = frozenset({
    "Column",
    "Text",
    "TextField",
    "NumberInput",
    "Select",
    "RadioGroup",
    "Checkbox",
    "DateTimeInput",
    "Button",
})

A2UI_VERSION: Final[str] = "0.8"

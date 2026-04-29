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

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
from app.a2ui.components._spec import ComponentSpec
from app.a2ui.components._primitives import PRIMITIVE_SPECS


REGISTRY: dict[str, ComponentSpec] = {spec.type_name: spec for spec in PRIMITIVE_SPECS}


__all__ = ["ComponentSpec", "REGISTRY"]

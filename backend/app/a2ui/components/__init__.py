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


# Componentes de domínio. Importados depois do REGISTRY com primitivos
# para deixar claro que é uma adição posterior; prescription importa
# ComponentSpec via app.a2ui.components (re-exportado deste módulo).
from app.a2ui.components.prescription import SPEC as _PRESCRIPTION_SPEC  # noqa: E402

REGISTRY[_PRESCRIPTION_SPEC.type_name] = _PRESCRIPTION_SPEC


__all__ = ["ComponentSpec", "REGISTRY"]

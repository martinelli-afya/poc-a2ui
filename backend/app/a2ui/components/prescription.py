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
from typing import Any  # noqa: F401  # usado em Task 5 (validate_data)
from pydantic import BaseModel, ConfigDict

from app.a2ui.components import ComponentSpec  # noqa: F401  # usado em Task 6 (SPEC)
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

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
import math
from typing import Any
from pydantic import BaseModel, ConfigDict

from app.a2ui.components import ComponentSpec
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


# === Validação semântica do sub-objeto ===

def validate_data(submodel: Any) -> None:
    """Valida o sub-objeto canônico de uma prescrição.

    Aceita ``{}`` (geração inicial) e qualquer combinação parcial de
    chaves canônicas com valores escalares válidos. Rejeita:
    - tipo diferente de dict;
    - chaves fora de DATA_KEYS;
    - valores fora das allowlists;
    - dose ou duration <= 0 quando presentes.
    """
    if not isinstance(submodel, dict):
        raise ValueError(
            f"Prescription submodel must be a dict, got {type(submodel).__name__}"
        )

    unknown = set(submodel.keys()) - _DATA_KEY_SET
    if unknown:
        raise ValueError(
            f"Prescription submodel has unknown keys: {sorted(unknown)}. "
            f"Allowed: {list(DATA_KEYS)}"
        )

    # frequency
    freq = submodel.get("frequency")
    if freq is not None and freq != "" and freq not in _FREQUENCY_SET:
        raise ValueError(
            f"Prescription.frequency {freq!r} not in allowlist {list(FREQUENCIES)}"
        )

    # route
    route = submodel.get("route")
    if route is not None and route != "" and route not in _ROUTE_SET:
        raise ValueError(
            f"Prescription.route {route!r} not in allowlist {list(ROUTES)}"
        )

    # doseUnit
    dose_unit = submodel.get("doseUnit")
    if dose_unit is not None and dose_unit != "" and dose_unit not in _DOSE_UNIT_SET:
        raise ValueError(
            f"Prescription.doseUnit {dose_unit!r} not in allowlist {list(DOSE_UNITS)}"
        )

    # durationUnit
    dur_unit = submodel.get("durationUnit")
    if dur_unit is not None and dur_unit != "" and dur_unit not in _DURATION_UNIT_SET:
        raise ValueError(
            f"Prescription.durationUnit {dur_unit!r} not in allowlist {list(DURATION_UNITS)}"
        )

    # dose
    dose = submodel.get("dose")
    if dose is not None:
        if isinstance(dose, bool) or not isinstance(dose, (int, float)):
            raise ValueError(f"Prescription.dose must be a number, got {dose!r}")
        if not math.isfinite(dose):
            raise ValueError(f"Prescription.dose must be a finite number, got {dose!r}")
        if dose <= 0:
            raise ValueError(f"Prescription.dose must be > 0, got {dose}")

    # duration
    duration = submodel.get("duration")
    if duration is not None:
        if isinstance(duration, bool) or not isinstance(duration, (int, float)):
            raise ValueError(
                f"Prescription.duration must be a number, got {duration!r}"
            )
        if not math.isfinite(duration):
            raise ValueError(
                f"Prescription.duration must be a finite number, got {duration!r}"
            )
        if duration <= 0:
            raise ValueError(f"Prescription.duration must be > 0, got {duration}")


# === Spec exportado ===

SPEC = ComponentSpec(
    type_name="Prescription",
    props_model=PrescriptionProps,
    data_keys=DATA_KEYS,
    validate_data=validate_data,
)

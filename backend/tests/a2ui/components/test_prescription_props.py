import pytest
from pydantic import ValidationError
from app.a2ui.components.prescription import (
    PrescriptionProps,
    FREQUENCIES, ROUTES, DOSE_UNITS, DURATION_UNITS,
    DATA_KEYS, REQUIRED_KEYS,
)


def test_props_accepts_minimal():
    p = PrescriptionProps.model_validate({"value": {"path": "/prescription"}})
    assert p.value.path == "/prescription"
    assert p.label == "Prescrição médica"


def test_props_accepts_custom_label():
    p = PrescriptionProps.model_validate({
        "value": {"path": "/p"},
        "label": "Receita controlada",
    })
    assert p.label == "Receita controlada"


def test_props_rejects_missing_value():
    with pytest.raises(ValidationError):
        PrescriptionProps.model_validate({"label": "x"})


def test_props_rejects_extra_fields():
    with pytest.raises(ValidationError):
        PrescriptionProps.model_validate({
            "value": {"path": "/p"},
            "label": "x",
            "foo": "bar",
        })


def test_props_rejects_value_not_object():
    with pytest.raises(ValidationError):
        PrescriptionProps.model_validate({"value": "/p"})


def test_constants_are_non_empty_tuples_of_strings():
    for const in (FREQUENCIES, ROUTES, DOSE_UNITS, DURATION_UNITS):
        assert isinstance(const, tuple)
        assert len(const) > 0
        assert len(const) == len(set(const)), f"duplicates in {const!r}"
        for item in const:
            assert isinstance(item, str)
            assert item.strip() == item
            assert len(item) > 0


def test_data_keys_canonical_shape():
    assert DATA_KEYS == (
        "medication", "dose", "doseUnit", "frequency",
        "route", "duration", "durationUnit",
    )


def test_required_keys_subset_of_data_keys():
    assert set(REQUIRED_KEYS).issubset(set(DATA_KEYS))
    assert "duration" not in REQUIRED_KEYS
    assert "durationUnit" not in REQUIRED_KEYS
    for k in ("medication", "dose", "doseUnit", "frequency", "route"):
        assert k in REQUIRED_KEYS


def test_vocabularies_snapshot():
    """Pinning literal das listas controladas.

    Defesa contra drift backend↔frontend: o widget React em
    `frontend/src/a2ui/widgets/Prescription.tsx` espelha esses valores
    manualmente (ADR 0003). Quando alterar este snapshot, atualize
    também o widget e o `system-prompt-v2.md` se necessário.
    """
    assert FREQUENCIES == (
        "1x ao dia",
        "2x ao dia (12/12h)",
        "3x ao dia (8/8h)",
        "4x ao dia (6/6h)",
        "de 4 em 4 horas",
        "SOS (se necessário)",
        "dose única",
    )
    assert ROUTES == (
        "Oral",
        "Sublingual",
        "Endovenosa (IV)",
        "Intramuscular (IM)",
        "Subcutânea (SC)",
        "Tópica",
        "Inalatória",
        "Retal",
    )
    assert DOSE_UNITS == ("mg", "g", "mcg", "ml", "UI", "gotas", "comprimido(s)")
    assert DURATION_UNITS == ("dias", "semanas", "meses", "uso contínuo")

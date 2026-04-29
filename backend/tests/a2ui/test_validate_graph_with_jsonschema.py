"""Validação ponta-a-ponta de Prescription via jsonschema lib
embutida no validate_graph. Substitui os tests apagados de
test_prescription_props.py e test_prescription_data.py.
"""
import pytest
from pydantic import ValidationError
from app.a2ui.schema import A2UIPayload


def _make_payload(*, data_model=None, prescription_props=None):
    """Builds a minimal valid payload com um Prescription."""
    return {
        "a2ui_version": "0.8",
        "surfaceId": "rx-1",
        "surfaceUpdate": {
            "components": [
                {"id": "root", "component": {"Column": {"children": ["rx", "submit"]}}},
                {"id": "rx", "component": {"Prescription": prescription_props if prescription_props is not None else {
                    "value": {"path": "/prescription"},
                }}},
                {"id": "submit", "component": {"Button": {
                    "child": "lbl", "action": {"name": "submit_form"},
                }}},
                {"id": "lbl", "component": {"Text": {"text": "Salvar"}}},
            ],
        },
        "dataModelUpdate": data_model if data_model is not None else {
            "prescription": {
                "medication": "Amoxicilina",
                "dose": 500, "doseUnit": "mg",
                "frequency": "3x ao dia (8/8h)",
                "route": "Oral",
                "duration": 7, "durationUnit": "dias",
            },
        },
        "beginRendering": {"surfaceId": "rx-1", "root": "root"},
    }


# === Aceitação ===

def test_accepts_full_prescription_payload():
    A2UIPayload.model_validate(_make_payload())


def test_accepts_empty_prescription_subobject():
    A2UIPayload.model_validate(_make_payload(data_model={"prescription": {}}))


def test_accepts_required_only_with_optional_null():
    A2UIPayload.model_validate(_make_payload(data_model={"prescription": {
        "medication": "Losartana",
        "dose": 50, "doseUnit": "mg",
        "frequency": "1x ao dia", "route": "Oral",
        "duration": None, "durationUnit": None,
    }}))


def test_accepts_dose_as_float():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["dose"] = 0.5
    A2UIPayload.model_validate(payload)


def test_accepts_custom_label_in_props():
    A2UIPayload.model_validate(_make_payload(prescription_props={
        "value": {"path": "/prescription"},
        "label": "Receita controlada",
    }))


# === Rejeição: data ===

def test_rejects_invalid_frequency():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["frequency"] = "a cada lua cheia"
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "frequency" in str(exc.value).lower()


def test_rejects_invalid_route():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["route"] = "Teleporte"
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "route" in str(exc.value).lower()


def test_rejects_invalid_dose_unit():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["doseUnit"] = "litros"
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


def test_rejects_invalid_duration_unit():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["durationUnit"] = "anos"
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


def test_rejects_dose_zero_or_negative():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["dose"] = 0
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)
    payload["dataModelUpdate"]["prescription"]["dose"] = -1
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


def test_rejects_dose_as_bool():
    """jsonschema lib distingue boolean de number."""
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["dose"] = True
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


def test_rejects_dose_as_string():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["dose"] = "500mg"
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


def test_rejects_duration_zero_or_negative_when_present():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["duration"] = 0
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


def test_rejects_unknown_subkey():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["foo"] = "bar"
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "foo" in str(exc.value)


# === Rejeição: props ===

def test_rejects_prescription_without_value_prop():
    payload = _make_payload(prescription_props={})
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "value" in str(exc.value).lower()


def test_rejects_prescription_with_extra_prop():
    payload = _make_payload(prescription_props={
        "value": {"path": "/prescription"},
        "label": "x",
        "fooBar": "extra",
    })
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(payload)


# === Rejeição: path ===

def test_rejects_when_path_missing_from_data_model():
    payload = _make_payload(data_model={})
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "/prescription" in str(exc.value)


def test_rejects_textfield_with_missing_path():
    """Path-existence check aplica a primitivos também (regression)."""
    payload = {
        "a2ui_version": "0.8",
        "surfaceId": "tf-1",
        "surfaceUpdate": {
            "components": [
                {"id": "root", "component": {"Column": {"children": ["tf"]}}},
                {"id": "tf", "component": {"TextField": {
                    "label": "Q", "value": {"path": "/inexistente"},
                }}},
            ],
        },
        "dataModelUpdate": {},
        "beginRendering": {"surfaceId": "tf-1", "root": "root"},
    }
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    msg = str(exc.value)
    assert "/inexistente" in msg
    assert "tf" in msg

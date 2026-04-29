import pytest
from pydantic import ValidationError
from app.a2ui.schema import A2UIPayload


def _make_payload(*, data_model=None, prescription_path="/prescription"):
    """Builds a minimal valid payload com um Prescription."""
    return {
        "a2ui_version": "0.8",
        "surfaceId": "rx-1",
        "surfaceUpdate": {
            "components": [
                {"id": "root", "component": {"Column": {"children": ["rx", "submit"]}}},
                {"id": "rx", "component": {"Prescription": {
                    "value": {"path": prescription_path},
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


def test_accepts_full_prescription_payload():
    A2UIPayload.model_validate(_make_payload())


def test_accepts_empty_prescription_subobject():
    payload = _make_payload(data_model={"prescription": {}})
    A2UIPayload.model_validate(payload)


def test_rejects_when_path_missing_from_data_model():
    payload = _make_payload(data_model={})  # sem chave "prescription"
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "/prescription" in str(exc.value)


def test_rejects_invalid_frequency_in_payload():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["frequency"] = "a cada lua cheia"
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "frequency" in str(exc.value)


def test_rejects_negative_dose_in_payload():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["dose"] = -1
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "dose" in str(exc.value)


def test_rejects_unknown_subkey_in_payload():
    payload = _make_payload()
    payload["dataModelUpdate"]["prescription"]["foo"] = "bar"
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "foo" in str(exc.value)


def test_rejects_prescription_without_value_prop():
    payload = _make_payload()
    payload["surfaceUpdate"]["components"][1] = {
        "id": "rx", "component": {"Prescription": {}},
    }
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    assert "value" in str(exc.value).lower()


def test_rejects_textfield_with_missing_path():
    """A validação de presença de path agora aplica a primitivos também."""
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
        "dataModelUpdate": {},  # /inexistente não existe
        "beginRendering": {"surfaceId": "tf-1", "root": "root"},
    }
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(payload)
    msg = str(exc.value)
    assert "/inexistente" in msg
    assert "tf" in msg  # mensagem inclui o ID do componente

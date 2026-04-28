import pytest
from pydantic import ValidationError
from app.a2ui.schema import A2UIPayload


VALID_PAYLOAD = {
    "a2ui_version": "0.8",
    "surfaceId": "anamnese-001",
    "surfaceUpdate": {
        "components": [
            {"id": "root", "component": {"Column": {"children": ["title", "queixa", "submit"]}}},
            {"id": "title", "component": {"Text": {"text": "Anamnese", "variant": "heading"}}},
            {"id": "queixa", "component": {"TextField": {
                "label": "Queixa", "value": {"path": "/queixa"}, "multiline": True, "required": True
            }}},
            {"id": "submit", "component": {"Button": {
                "child": "submit-label", "action": {"name": "submit_form"}
            }}},
            {"id": "submit-label", "component": {"Text": {"text": "Enviar"}}},
        ]
    },
    "dataModelUpdate": {"queixa": ""},
    "beginRendering": {"surfaceId": "anamnese-001", "root": "root"},
}


def test_accepts_valid_payload():
    A2UIPayload.model_validate(VALID_PAYLOAD)  # should not raise


def test_rejects_wrong_version():
    bad = {**VALID_PAYLOAD, "a2ui_version": "0.9"}
    with pytest.raises(ValidationError):
        A2UIPayload.model_validate(bad)


def test_rejects_unknown_component_type():
    bad = {**VALID_PAYLOAD}
    bad["surfaceUpdate"] = {
        "components": [
            {"id": "root", "component": {"FooBar": {"x": 1}}},
        ]
    }
    bad["beginRendering"] = {"surfaceId": "anamnese-001", "root": "root"}
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(bad)
    assert "FooBar" in str(exc.value)


def test_rejects_duplicate_ids():
    bad = {
        **VALID_PAYLOAD,
        "surfaceUpdate": {
            "components": [
                {"id": "root", "component": {"Column": {"children": ["dup"]}}},
                {"id": "dup", "component": {"Text": {"text": "a"}}},
                {"id": "dup", "component": {"Text": {"text": "b"}}},
            ]
        },
    }
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(bad)
    assert "duplicate" in str(exc.value).lower()


def test_rejects_broken_child_reference():
    bad = {
        **VALID_PAYLOAD,
        "surfaceUpdate": {
            "components": [
                {"id": "root", "component": {"Column": {"children": ["does-not-exist"]}}},
            ]
        },
        "beginRendering": {"surfaceId": "anamnese-001", "root": "root"},
    }
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(bad)
    assert "does-not-exist" in str(exc.value)


def test_rejects_root_not_in_components():
    bad = {
        **VALID_PAYLOAD,
        "beginRendering": {"surfaceId": "anamnese-001", "root": "ghost"},
    }
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(bad)
    assert "ghost" in str(exc.value)


def test_rejects_cycle_in_graph():
    bad = {
        "a2ui_version": "0.8",
        "surfaceId": "x",
        "surfaceUpdate": {
            "components": [
                {"id": "a", "component": {"Column": {"children": ["b"]}}},
                {"id": "b", "component": {"Column": {"children": ["a"]}}},
            ]
        },
        "dataModelUpdate": {},
        "beginRendering": {"surfaceId": "x", "root": "a"},
    }
    with pytest.raises(ValidationError) as exc:
        A2UIPayload.model_validate(bad)
    assert "cycle" in str(exc.value).lower()

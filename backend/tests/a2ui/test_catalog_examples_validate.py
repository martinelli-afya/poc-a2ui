"""Garante que cada examples[].payload no JSON valida contra o
schema do próprio componente. Defesa contra regressão silenciosa
do few-shot.
"""
from app.a2ui.catalog_loader import CATALOG
from app.a2ui.schema import A2UIPayload


def test_each_example_payload_is_valid_a2ui_envelope():
    """Examples passam pela validação completa do envelope (Pydantic +
    structural + per-component via jsonschema)."""
    for component_name, defn in CATALOG["components"].items():
        for i, example in enumerate(defn.get("examples", [])):
            payload = example["payload"]
            try:
                A2UIPayload.model_validate(payload)
            except Exception as e:
                raise AssertionError(
                    f"{component_name}.examples[{i}].payload failed envelope validation: {e}"
                ) from e


def test_each_example_user_message_is_string():
    for component_name, defn in CATALOG["components"].items():
        for i, example in enumerate(defn.get("examples", [])):
            assert isinstance(example.get("userMessage"), str), (
                f"{component_name}.examples[{i}].userMessage must be string"
            )
            assert example["userMessage"].strip(), (
                f"{component_name}.examples[{i}].userMessage must be non-empty"
            )

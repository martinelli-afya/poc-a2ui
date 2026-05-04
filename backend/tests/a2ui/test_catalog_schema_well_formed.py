"""Garante que o catálogo JSON é JSON Schema 2020-12 válido.

Pega typos como `"type": "objet"` no boot, antes de qualquer payload.
"""
import jsonschema
from jsonschema import Draft202012Validator
from app.a2ui.catalog_loader import CATALOG


def test_each_props_schema_is_valid_jsonschema():
    for name, defn in CATALOG["components"].items():
        if "props" in defn:
            try:
                Draft202012Validator.check_schema(defn["props"])
            except jsonschema.SchemaError as e:
                raise AssertionError(
                    f"props schema of {name!r} is not valid JSON Schema 2020-12: {e}"
                ) from e


def test_each_data_schema_is_valid_jsonschema():
    for name, defn in CATALOG["components"].items():
        if "data" in defn:
            try:
                Draft202012Validator.check_schema(defn["data"])
            except jsonschema.SchemaError as e:
                raise AssertionError(
                    f"data schema of {name!r} is not valid JSON Schema 2020-12: {e}"
                ) from e


def test_defs_are_valid_jsonschema():
    for name, schema in CATALOG.get("$defs", {}).items():
        try:
            Draft202012Validator.check_schema(schema)
        except jsonschema.SchemaError as e:
            raise AssertionError(
                f"$defs.{name} is not valid JSON Schema 2020-12: {e}"
            ) from e

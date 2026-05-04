"""Loader do catálogo A2UI a partir de catalog/v0_8/catalog.json.

Source of truth única do POC para nomes de componentes, schemas de
props/data, listas controladas, examples e descriptions. Substitui
as constantes Python que viviam em ``components/_primitives.py`` e
``components/prescription.py``.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Final

import jsonschema
from app.a2ui.components._spec import ComponentSpec


# catalog/v0_8/catalog.json fica no root do repo. Este arquivo está
# em backend/app/a2ui/, então sobe 4 níveis.
_CATALOG_PATH: Final[Path] = (
    Path(__file__).resolve().parents[3] / "catalog" / "v0_8" / "catalog.json"
)


def _load() -> dict:
    return json.loads(_CATALOG_PATH.read_text(encoding="utf-8"))


CATALOG: Final[dict] = _load()
A2UI_VERSION: Final[str] = CATALOG["version"]


def _make_validator(sub_schema: dict | None, defs: dict) -> jsonschema.Draft202012Validator | None:
    """Wrappa um sub-schema com ``$defs`` e pré-constrói o validator.

    Sub-schemas no catálogo usam ``$ref: "#/$defs/ValuePath"`` que só
    resolve quando ``$defs`` está no mesmo documento. Como passamos
    sub-schemas isolados ao validate, injetamos os ``$defs`` aqui.
    Pré-construir evita o ``check_schema`` que ``jsonschema.validate``
    faz a cada chamada.
    """
    if sub_schema is None:
        return None
    schema_with_defs = {"$defs": defs, **sub_schema}
    return jsonschema.Draft202012Validator(schema_with_defs)


def _build_registry() -> dict[str, ComponentSpec]:
    out: dict[str, ComponentSpec] = {}
    defs = CATALOG.get("$defs", {})
    for name, defn in CATALOG["components"].items():
        props_schema = defn.get("props")
        data_schema = defn.get("data")
        out[name] = ComponentSpec(
            type_name=name,
            props_schema=props_schema,
            data_schema=data_schema,
            props_validator=_make_validator(props_schema, defs),
            data_validator=_make_validator(data_schema, defs),
            required_on_submit=tuple(defn.get("requiredOnSubmit", ())),
            examples=tuple(defn.get("examples", ())),
            description=defn.get("description"),
        )
    return out


COMPONENT_REGISTRY: Final[dict[str, ComponentSpec]] = _build_registry()
ALLOWED_COMPONENT_TYPES: Final[frozenset[str]] = frozenset(COMPONENT_REGISTRY.keys())

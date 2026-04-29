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


def _build_registry() -> dict[str, ComponentSpec]:
    out: dict[str, ComponentSpec] = {}
    for name, defn in CATALOG["components"].items():
        out[name] = ComponentSpec(
            type_name=name,
            props_schema=defn.get("props"),
            data_schema=defn.get("data"),
            required_on_submit=tuple(defn.get("requiredOnSubmit", ())),
            examples=tuple(defn.get("examples", ())),
            description=defn.get("description"),
        )
    return out


COMPONENT_REGISTRY: Final[dict[str, ComponentSpec]] = _build_registry()
ALLOWED_COMPONENT_TYPES: Final[frozenset[str]] = frozenset(COMPONENT_REGISTRY.keys())

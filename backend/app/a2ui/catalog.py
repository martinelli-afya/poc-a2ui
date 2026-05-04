"""Catálogo único de tipos A2UI permitidos no POC.

Source of truth: ``catalog/v0_8/catalog.json``. Este módulo é shim
preservando os imports antigos (``from app.a2ui.catalog import
ALLOWED_COMPONENT_TYPES, COMPONENT_REGISTRY, A2UI_VERSION``).

Frontend tem o equivalente em ``frontend/src/a2ui/catalog_loader.ts``
que lê o **mesmo arquivo JSON** — drift entre back e front é
impossível por construção.
"""
from app.a2ui.catalog_loader import (
    A2UI_VERSION,
    ALLOWED_COMPONENT_TYPES,
    CATALOG,
    COMPONENT_REGISTRY,
)

__all__ = ["A2UI_VERSION", "ALLOWED_COMPONENT_TYPES", "CATALOG", "COMPONENT_REGISTRY"]

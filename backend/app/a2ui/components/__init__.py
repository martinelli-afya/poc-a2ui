"""Re-exporta ``ComponentSpec`` e ``REGISTRY`` do loader.

Backward compat: imports `from app.a2ui.components import ComponentSpec, REGISTRY`
continuam funcionando.

Usa ``__getattr__`` para importar ``REGISTRY`` de forma lazy — evita
importação circular com ``catalog_loader``, que por sua vez importa
``ComponentSpec`` deste package.
"""
from app.a2ui.components._spec import ComponentSpec


def __getattr__(name: str):
    if name == "REGISTRY":
        from app.a2ui.catalog_loader import COMPONENT_REGISTRY
        return COMPONENT_REGISTRY
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["ComponentSpec", "REGISTRY"]

"""Re-exporta ``ComponentSpec`` do submódulo ``_spec``.

Para acessar o ``REGISTRY`` use ``from app.a2ui.catalog import COMPONENT_REGISTRY``
— a fonte é o loader (``catalog_loader``); este package só carrega o
dataclass do spec.
"""
from app.a2ui.components._spec import ComponentSpec

__all__ = ["ComponentSpec"]

"""Definição da estrutura ``ComponentSpec``.

A partir de Sprint 2 o spec carrega referências a JSON Schemas
(``props_schema``, ``data_schema``) construídos a partir de
``catalog/v0_8/catalog.json`` pelo loader. Não há mais
Pydantic models por componente nem validadores Python — a
validação é delegada à `jsonschema` lib.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class ComponentSpec:
    """Descreve um tipo de componente do catálogo do POC.

    ``props_schema``: JSON Schema 2020-12 (dict) que valida
        ``component[type]`` props.
    ``data_schema``: JSON Schema (dict) que valida o sub-objeto
        resolvido pelo ``value.path`` no dataModel. Presente apenas
        em componentes de domínio.
    ``required_on_submit``: tupla de chaves obrigatórias na
        submissão (UX no frontend; backend não bloqueia).
    ``examples``: tupla de ``{"userMessage": str, "payload": dict}``
        usados como few-shots no system prompt.
    ``description``: texto descritivo usado pelo prompt builder.
    """
    type_name: str
    props_schema: dict | None = None
    data_schema: dict | None = None
    required_on_submit: tuple[str, ...] = ()
    examples: tuple[dict, ...] = ()
    description: str | None = None

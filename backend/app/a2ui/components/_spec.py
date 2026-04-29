"""Definição da estrutura ``ComponentSpec``.

A partir de Sprint 2 o spec carrega referências a JSON Schemas
(``props_schema``, ``data_schema``) construídos a partir de
``catalog/v0_8/catalog.json`` pelo loader, e validators
pré-construídos (``props_validator``, ``data_validator``) para uso
direto no caminho de validação. Não há mais Pydantic models por
componente nem validadores Python — a validação é delegada à
`jsonschema` lib.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ComponentSpec:
    """Descreve um tipo de componente do catálogo do POC.

    ``props_schema``: JSON Schema 2020-12 (dict) que valida
        ``component[type]`` props. Útil para introspecção (ex.: prompt
        builder lendo enums dos campos).
    ``data_schema``: JSON Schema (dict) que valida o sub-objeto
        resolvido pelo ``value.path`` no dataModel. Presente apenas
        em componentes de domínio.
    ``props_validator``: instância de ``jsonschema.Draft202012Validator``
        pré-construída a partir de ``props_schema`` com ``$defs``
        injetados. Pré-construir evita ``check_schema`` em cada
        chamada.
    ``data_validator``: idem para ``data_schema``.
    ``required_on_submit``: tupla de chaves obrigatórias na
        submissão (UX no frontend; backend não bloqueia).
    ``examples``: tupla de ``{"userMessage": str, "payload": dict}``
        usados como few-shots no system prompt.
    ``description``: texto descritivo usado pelo prompt builder.
    """
    type_name: str
    props_schema: dict | None = None
    data_schema: dict | None = None
    props_validator: Any = None  # jsonschema.Draft202012Validator | None
    data_validator: Any = None
    required_on_submit: tuple[str, ...] = ()
    examples: tuple[dict, ...] = ()
    description: str | None = None

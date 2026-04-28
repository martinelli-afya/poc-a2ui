"""Discrimina entre texto livre e payload A2UI vindo da LLM.

Heurística simples (ADR 0005):
- Tenta extrair JSON de um bloco markdown ```json ... ``` se houver.
- Caso contrário tenta parse direto.
- Se parse OK e tem chave "a2ui_version" → é A2UI; valida via Pydantic.
- Se parse OK mas sem "a2ui_version" → é texto.
- Se parse falha → é texto puro.

Em caso de A2UI inválido, levanta ParseError com o output cru anexado
(o backend usa isso para 1 retry com instrução de correção).
"""
import json
import re
from dataclasses import dataclass
from typing import Any, Literal
from pydantic import ValidationError
from app.a2ui.schema import A2UIPayload


@dataclass
class ParseResult:
    kind: Literal["text", "a2ui"]
    text: str | None = None
    payload: dict[str, Any] | None = None


class ParseError(Exception):
    """Levantada quando o JSON parece A2UI mas falha na validação.

    Carrega o output cru para que o caller possa logar e re-promptar.
    """
    def __init__(self, message: str, raw_output: str, validation_error: Exception | None = None):
        super().__init__(message)
        self.raw_output = raw_output
        self.validation_error = validation_error


_FENCE_RE = re.compile(r"```(?:json)?\s*(.+?)\s*```", re.DOTALL)


def _extract_json_candidate(raw: str) -> str | None:
    """Devolve string JSON candidata, ou None se nada parece JSON."""
    stripped = raw.strip()
    fence_match = _FENCE_RE.search(stripped)
    if fence_match:
        return fence_match.group(1).strip()
    if stripped.startswith("{"):
        return stripped
    return None


def parse_llm_output(raw: str) -> ParseResult:
    candidate = _extract_json_candidate(raw)
    if candidate is None:
        return ParseResult(kind="text", text=raw)

    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError as e:
        # Started with `{` (or fenced) but malformed — likely a half-formed
        # A2UI attempt. Surface as ParseError so the agent can retry.
        if candidate.lstrip().startswith("{") and "a2ui_version" in candidate:
            raise ParseError("malformed JSON in candidate A2UI payload", raw, e) from e
        return ParseResult(kind="text", text=raw)

    if not isinstance(parsed, dict) or "a2ui_version" not in parsed:
        return ParseResult(kind="text", text=raw)

    try:
        A2UIPayload.model_validate(parsed)
    except ValidationError as e:
        raise ParseError("A2UI payload failed schema validation", raw, e) from e

    return ParseResult(kind="a2ui", payload=parsed)

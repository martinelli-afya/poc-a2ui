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
    """Devolve string JSON candidata, ou None se nada parece JSON.

    Procura, em ordem:
    1. Bloco markdown ```json ... ``` (mais explícito).
    2. Primeira '{' em qualquer posição do texto, deixando que o decoder
       JSON ignore trailing chars via raw_decode (tolera texto após o JSON).

    Se a LLM escreve "Aqui o formulário: {...}" (texto antes do JSON, sem
    fence), caímos no caso (2) e funciona.
    """
    stripped = raw.strip()
    fence_match = _FENCE_RE.search(stripped)
    if fence_match:
        return fence_match.group(1).strip()
    brace_pos = stripped.find("{")
    if brace_pos != -1:
        return stripped[brace_pos:]
    return None


def parse_llm_output(raw: str) -> ParseResult:
    candidate = _extract_json_candidate(raw)
    if candidate is None:
        return ParseResult(kind="text", text=raw)

    try:
        parsed, _end_idx = json.JSONDecoder().raw_decode(candidate)
    except json.JSONDecodeError as e:
        # Candidato continha `{` (ou estava em fence) mas o JSON é malformado —
        # provavelmente A2UI parcial. Levanta ParseError para retry.
        # Procuramos a chave entre aspas (`"a2ui_version"`) para reduzir
        # falso positivo em prosa que apenas mencione "a2ui_version" como palavra.
        if '"a2ui_version"' in candidate:
            raise ParseError("malformed JSON in candidate A2UI payload", raw, e) from e
        return ParseResult(kind="text", text=raw)

    if not isinstance(parsed, dict) or "a2ui_version" not in parsed:
        return ParseResult(kind="text", text=raw)

    try:
        A2UIPayload.model_validate(parsed)
    except (ValidationError, TypeError, ValueError) as e:
        # TypeError can escape Pydantic when the LLM emits wrong structural
        # types (e.g. Column.children as list[dict] instead of list[str]),
        # causing unhashable-type errors inside model validators before
        # Pydantic can wrap them.  Treat those the same as a ValidationError.
        # ValueError é levantado por validators custom (ex.: Prescription.validate_data
        # quando frequency está fora da allowlist). Pydantic v2 normalmente
        # embrulha esses em ValidationError, mas adicionamos ao tuple por
        # defesa — também cobre helpers fora de validators (ex.: _validate_path_exists).
        raise ParseError("A2UI payload failed schema validation", raw, e) from e

    return ParseResult(kind="a2ui", payload=parsed)

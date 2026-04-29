import pytest
from app.agent.output_parser import parse_llm_output, ParseResult, ParseError


def test_plain_text_returns_text():
    result = parse_llm_output("Olá, posso ajudar?")
    assert isinstance(result, ParseResult)
    assert result.kind == "text"
    assert result.text == "Olá, posso ajudar?"


def test_valid_a2ui_json_returns_a2ui():
    raw = '''{
      "a2ui_version": "0.8",
      "surfaceId": "s1",
      "surfaceUpdate": {"components": [
        {"id": "root", "component": {"Text": {"text": "hi"}}}
      ]},
      "dataModelUpdate": {},
      "beginRendering": {"surfaceId": "s1", "root": "root"}
    }'''
    result = parse_llm_output(raw)
    assert result.kind == "a2ui"
    assert result.payload["a2ui_version"] == "0.8"


def test_a2ui_inside_markdown_fence_is_extracted():
    raw = '''Aqui o formulário:

```json
{
  "a2ui_version": "0.8",
  "surfaceId": "s1",
  "surfaceUpdate": {"components": [
    {"id": "root", "component": {"Text": {"text": "hi"}}}
  ]},
  "dataModelUpdate": {},
  "beginRendering": {"surfaceId": "s1", "root": "root"}
}
```'''
    result = parse_llm_output(raw)
    assert result.kind == "a2ui"


def test_invalid_a2ui_json_raises():
    raw = '{"a2ui_version": "0.8", "surfaceId": "s1", "surfaceUpdate": {"components": []}, "dataModelUpdate": {}, "beginRendering": {"surfaceId": "s1", "root": "ghost"}}'
    with pytest.raises(ParseError) as exc:
        parse_llm_output(raw)
    assert exc.value.raw_output == raw  # raw kept for logging/retry


def test_malformed_json_starting_with_brace_raises():
    raw = '{ "a2ui_version": "0.8", broken'
    with pytest.raises(ParseError):
        parse_llm_output(raw)


def test_text_starting_with_brace_but_not_json_treated_as_text():
    # if there's no a2ui_version key, treat as text
    raw = '{"foo": "bar"}'
    result = parse_llm_output(raw)
    assert result.kind == "text"
    assert result.text == raw


def test_empty_string_treated_as_text():
    result = parse_llm_output("")
    assert result.kind == "text"
    assert result.text == ""


def test_whitespace_only_treated_as_text():
    result = parse_llm_output("   \n  \n  ")
    assert result.kind == "text"
    assert result.text == "   \n  \n  "


def test_text_before_unfenced_json_extracts_a2ui():
    raw = '''Aqui o formulário:

{"a2ui_version":"0.8","surfaceId":"s","surfaceUpdate":{"components":[{"id":"r","component":{"Text":{"text":"hi"}}}]},"dataModelUpdate":{},"beginRendering":{"surfaceId":"s","root":"r"}}'''
    result = parse_llm_output(raw)
    assert result.kind == "a2ui"


def test_text_after_unfenced_json_still_extracts_a2ui():
    raw = '''{"a2ui_version":"0.8","surfaceId":"s","surfaceUpdate":{"components":[{"id":"r","component":{"Text":{"text":"hi"}}}]},"dataModelUpdate":{},"beginRendering":{"surfaceId":"s","root":"r"}} Espero que ajude!'''
    result = parse_llm_output(raw)
    assert result.kind == "a2ui"


def test_prose_mentioning_braces_but_no_json_treated_as_text():
    raw = "O preço final ficou em {valor}, ok?"
    result = parse_llm_output(raw)
    assert result.kind == "text"
    assert result.text == raw


def test_value_error_from_validator_raises_parse_error():
    """Regression: validate_data levanta ValueError para erros semânticos.
    O parser deve capturar e converter em ParseError (caminho de retry).
    """
    raw = '''{
      "a2ui_version": "0.8",
      "surfaceId": "rx-1",
      "surfaceUpdate": {"components": [
        {"id": "root", "component": {"Column": {"children": ["rx", "submit"]}}},
        {"id": "rx", "component": {"Prescription": {"value": {"path": "/prescription"}}}},
        {"id": "submit", "component": {"Button": {"child": "lbl", "action": {"name": "submit_form"}}}},
        {"id": "lbl", "component": {"Text": {"text": "ok"}}}
      ]},
      "dataModelUpdate": {"prescription": {"frequency": "a cada lua cheia"}},
      "beginRendering": {"surfaceId": "rx-1", "root": "root"}
    }'''
    with pytest.raises(ParseError):
        parse_llm_output(raw)


def test_column_children_as_dicts_raises_parse_error():
    """Regression: Gemma 4B emits Column.children as list[dict] (full component
    objects) instead of list[str] (id references).  This triggers a TypeError
    ('unhashable type: dict') inside the Pydantic model_validator when checking
    `child_id not in id_set`.  The parser must catch TypeError the same way it
    catches ValidationError and raise a ParseError so the retry path is taken.
    """
    raw = """{
      "a2ui_version": "0.8",
      "surfaceId": "s1",
      "surfaceUpdate": {"components": [
        {
          "id": "root",
          "component": {
            "Column": {
              "children": [
                {"id": "child1", "component": {"Text": {"text": "hello"}}}
              ]
            }
          }
        }
      ]},
      "dataModelUpdate": {},
      "beginRendering": {"surfaceId": "s1", "root": "root"}
    }"""
    with pytest.raises(ParseError):
        parse_llm_output(raw)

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

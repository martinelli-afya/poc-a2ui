from app.a2ui.catalog_loader import CATALOG
from app.agent.prompt_builder import (
    build_system_prompt,
    _render_component_types,
    _render_domain_section,
    _render_field_type,
    _extract_enum,
    _render_few_shot,
)


# === Smoke do builder completo ===

def test_build_system_prompt_returns_non_empty_string():
    prompt = build_system_prompt(CATALOG)
    assert isinstance(prompt, str)
    assert len(prompt) > 500


def test_build_system_prompt_contains_role_keyword():
    """Preserva a invariante do test_run_agent_includes_system_prompt."""
    prompt = build_system_prompt(CATALOG)
    assert "MÉDICO" in prompt


def test_build_system_prompt_lists_all_component_types():
    prompt = build_system_prompt(CATALOG)
    for name in CATALOG["components"].keys():
        assert f"`{name}`" in prompt, f"missing component reference: {name}"


def test_build_system_prompt_includes_domain_section_for_prescription():
    prompt = build_system_prompt(CATALOG)
    assert "Componente de domínio: `Prescription`" in prompt


def test_build_system_prompt_does_not_include_domain_section_for_primitives():
    prompt = build_system_prompt(CATALOG)
    assert "Componente de domínio: `Column`" not in prompt
    assert "Componente de domínio: `TextField`" not in prompt


def test_build_system_prompt_interpolates_frequency_enum():
    prompt = build_system_prompt(CATALOG)
    assert "3x ao dia (8/8h)" in prompt
    assert "1x ao dia" in prompt


def test_build_system_prompt_interpolates_route_enum():
    prompt = build_system_prompt(CATALOG)
    assert "Oral" in prompt
    assert "Endovenosa (IV)" in prompt


def test_build_system_prompt_includes_few_shot_user_message():
    prompt = build_system_prompt(CATALOG)
    assert "amoxicilina" in prompt.lower()


def test_build_system_prompt_includes_few_shot_payload():
    prompt = build_system_prompt(CATALOG)
    assert '"a2ui_version": "0.8"' in prompt
    assert '"surfaceId": "rx-amox-1"' in prompt


# === Helpers em isolamento ===

def test_extract_enum_from_direct_property():
    prop = {"type": "string", "enum": ["a", "b", "c"]}
    assert _extract_enum(prop) == ["a", "b", "c"]


def test_extract_enum_from_oneof_with_null():
    prop = {"oneOf": [{"type": "string", "enum": ["x", "y"]}, {"type": "null"}]}
    assert _extract_enum(prop) == ["x", "y"]


def test_extract_enum_returns_none_for_plain_type():
    prop = {"type": "string"}
    assert _extract_enum(prop) is None


def test_render_field_type_for_enum():
    line = _render_field_type("frequency", {"type": "string", "enum": ["a", "b"]}, optional=False)
    assert "frequency" in line
    assert "'a'" in line
    assert "'b'" in line


def test_render_field_type_for_optional_oneof_null():
    prop = {"oneOf": [{"type": "number", "exclusiveMinimum": 0}, {"type": "null"}]}
    line = _render_field_type("duration", prop, optional=True)
    assert "duration" in line
    assert "ou null" in line


def test_render_field_type_for_number_with_constraint():
    line = _render_field_type("dose", {"type": "number", "exclusiveMinimum": 0}, optional=False)
    assert "> 0" in line


def test_render_component_types_lists_domain_with_marker():
    catalog = {"components": {
        "Foo": {"props": {}},
        "Bar": {"props": {}, "data": {}},
    }}
    out = _render_component_types(catalog)
    assert "`Foo`" in out
    assert "`Bar`" in out
    assert "componente de domínio" in out  # Bar é domínio
    assert "primitivo" in out               # Foo é primitivo


def test_render_domain_section_includes_required_keys():
    component = CATALOG["components"]["Prescription"]
    section = _render_domain_section("Prescription", component)
    # Header literal — defende contra remoção/reformatação do bloco required.
    assert "Required (não podem ficar em branco quando o médico submeter):" in section
    # Cada chave required aparece em algum lugar.
    for key in component["requiredOnSubmit"]:
        assert key in section


def test_render_domain_section_payload_braces_are_balanced():
    """Defende contra a regressão do bloco 'Shape do payload' onde abre e
    fecha {} podem ficar dessincronizados (3 abre vs 4 fecha foi um bug)."""
    component = CATALOG["components"]["Prescription"]
    section = _render_domain_section("Prescription", component)
    # Pega o bloco em código entre o primeiro ``` e o próximo ``` após
    # 'Shape do payload'.
    start = section.find("## Shape do payload")
    fence_open = section.find("```", start)
    fence_close = section.find("```", fence_open + 3)
    assert fence_open != -1 and fence_close != -1, "fence pair not found"
    block = section[fence_open + 3:fence_close]
    assert block.count("{") == block.count("}"), (
        f"unbalanced braces in Shape do payload block: "
        f"{block.count('{')} opens vs {block.count('}')} closes\n{block}"
    )


def test_render_few_shot_includes_user_and_payload():
    example = {
        "userMessage": "test message",
        "payload": {"a2ui_version": "0.8", "x": 1},
    }
    out = _render_few_shot(example)
    assert "test message" in out
    assert '"a2ui_version": "0.8"' in out

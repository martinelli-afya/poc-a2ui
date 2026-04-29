from app.a2ui.catalog import COMPONENT_REGISTRY, ALLOWED_COMPONENT_TYPES
from app.a2ui.components import ComponentSpec


EXPECTED_PRIMITIVES = {
    "Column", "Text", "TextField", "NumberInput", "Select",
    "RadioGroup", "Checkbox", "DateTimeInput", "Button",
}


def test_registry_contains_all_primitives():
    for name in EXPECTED_PRIMITIVES:
        assert name in COMPONENT_REGISTRY, f"missing primitive spec: {name}"


def test_allowed_component_types_is_derived_from_registry():
    assert ALLOWED_COMPONENT_TYPES == frozenset(COMPONENT_REGISTRY.keys())


def test_each_spec_is_a_component_spec():
    for name, spec in COMPONENT_REGISTRY.items():
        assert isinstance(spec, ComponentSpec)
        assert spec.type_name == name


def test_primitive_specs_have_props_schema():
    # Sprint 2: primitivos têm props_schema (JSON Schema dict) lido do catalog.json.
    for name in EXPECTED_PRIMITIVES:
        spec = COMPONENT_REGISTRY[name]
        assert spec.props_schema is not None
        assert isinstance(spec.props_schema, dict)
        assert spec.data_schema is None  # primitivos não têm data schema


def test_registry_contains_prescription():
    assert "Prescription" in COMPONENT_REGISTRY


def test_prescription_spec_has_validation():
    spec = COMPONENT_REGISTRY["Prescription"]
    assert spec.props_schema is not None
    assert spec.data_schema is not None
    assert len(spec.required_on_submit) > 0

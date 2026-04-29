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


def test_primitive_specs_have_no_validation():
    # Primitivos não têm props_model nem validate_data por enquanto.
    # (Prescription terá em uma task posterior.)
    for name in EXPECTED_PRIMITIVES:
        spec = COMPONENT_REGISTRY[name]
        assert spec.props_model is None
        assert spec.validate_data is None


def test_registry_contains_prescription():
    assert "Prescription" in COMPONENT_REGISTRY


def test_prescription_spec_has_validation():
    spec = COMPONENT_REGISTRY["Prescription"]
    assert spec.props_model is not None
    assert spec.validate_data is not None
    assert spec.data_keys is not None

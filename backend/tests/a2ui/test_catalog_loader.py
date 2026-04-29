from app.a2ui.catalog_loader import (
    CATALOG,
    COMPONENT_REGISTRY,
    ALLOWED_COMPONENT_TYPES,
    A2UI_VERSION,
)
from app.a2ui.components._spec import ComponentSpec


EXPECTED_TYPES = {
    "Column", "Text", "TextField", "NumberInput", "Select",
    "RadioGroup", "Checkbox", "DateTimeInput", "Button",
    "Prescription",
}


def test_a2ui_version_loaded_from_json():
    assert A2UI_VERSION == "0.8"


def test_allowed_component_types_matches_registry_keys():
    assert ALLOWED_COMPONENT_TYPES == frozenset(COMPONENT_REGISTRY.keys())


def test_registry_has_all_expected_types():
    assert set(COMPONENT_REGISTRY.keys()) == EXPECTED_TYPES


def test_each_spec_is_a_component_spec():
    for name, spec in COMPONENT_REGISTRY.items():
        assert isinstance(spec, ComponentSpec)
        assert spec.type_name == name


def test_primitives_have_no_data_schema():
    primitives = EXPECTED_TYPES - {"Prescription"}
    for name in primitives:
        spec = COMPONENT_REGISTRY[name]
        assert spec.data_schema is None
        assert spec.required_on_submit == ()
        assert spec.examples == ()


def test_prescription_spec_is_complete():
    spec = COMPONENT_REGISTRY["Prescription"]
    assert spec.props_schema is not None
    assert spec.data_schema is not None
    assert spec.description is not None
    assert "medication" in spec.required_on_submit
    assert "dose" in spec.required_on_submit
    assert "doseUnit" in spec.required_on_submit
    assert "frequency" in spec.required_on_submit
    assert "route" in spec.required_on_submit
    assert "duration" not in spec.required_on_submit
    assert "durationUnit" not in spec.required_on_submit
    assert len(spec.examples) >= 1
    example = spec.examples[0]
    assert "userMessage" in example
    assert "payload" in example
    assert example["payload"]["a2ui_version"] == "0.8"


def test_catalog_dict_exposed():
    # Direct dict acesso para o prompt_builder
    assert CATALOG["version"] == "0.8"
    assert "Prescription" in CATALOG["components"]


def test_required_on_submit_keys_exist_in_data_properties():
    """Defesa contra typo em requiredOnSubmit (ex.: 'medicaiton').

    requiredOnSubmit é metadata UX (frontend aplica como required HTML5).
    Se uma chave não existe em data.properties, o asterisco apareceria num
    campo inexistente — bug silencioso.
    """
    for name, defn in CATALOG["components"].items():
        required = defn.get("requiredOnSubmit", [])
        if not required:
            continue
        data_props = defn.get("data", {}).get("properties", {})
        unknown = [k for k in required if k not in data_props]
        assert not unknown, (
            f"{name}.requiredOnSubmit contains keys not in data.properties: "
            f"{unknown}"
        )

import pytest
from app.a2ui.components.prescription import validate_data, FREQUENCIES, ROUTES


def _full_valid() -> dict:
    return {
        "medication": "Amoxicilina",
        "dose": 500, "doseUnit": "mg",
        "frequency": "3x ao dia (8/8h)",
        "route": "Oral",
        "duration": 7, "durationUnit": "dias",
    }


def test_accepts_full_valid_submodel():
    validate_data(_full_valid())


def test_accepts_empty_submodel():
    # sub-objeto vazio é aceito na geração (médico vai preencher)
    validate_data({})


def test_accepts_required_only_with_optional_null():
    validate_data({
        "medication": "Losartana",
        "dose": 50, "doseUnit": "mg",
        "frequency": "1x ao dia",
        "route": "Oral",
        "duration": None, "durationUnit": None,
    })


def test_rejects_non_dict():
    with pytest.raises(ValueError):
        validate_data(None)
    with pytest.raises(ValueError):
        validate_data([])
    with pytest.raises(ValueError):
        validate_data("string")


def test_rejects_unknown_subkey():
    bad = _full_valid()
    bad["foo"] = "bar"
    with pytest.raises(ValueError) as exc:
        validate_data(bad)
    assert "foo" in str(exc.value)


def test_rejects_only_unknown_subkeys():
    with pytest.raises(ValueError):
        validate_data({"foo": "bar"})


def test_rejects_invalid_frequency():
    bad = _full_valid()
    bad["frequency"] = "a cada lua cheia"
    with pytest.raises(ValueError) as exc:
        validate_data(bad)
    assert "frequency" in str(exc.value)


def test_rejects_invalid_route():
    bad = _full_valid()
    bad["route"] = "Teleporte"
    with pytest.raises(ValueError) as exc:
        validate_data(bad)
    assert "route" in str(exc.value)


def test_rejects_invalid_dose_unit():
    bad = _full_valid()
    bad["doseUnit"] = "litros"
    with pytest.raises(ValueError) as exc:
        validate_data(bad)
    assert "doseUnit" in str(exc.value)


def test_rejects_invalid_duration_unit():
    bad = _full_valid()
    bad["durationUnit"] = "anos"
    with pytest.raises(ValueError) as exc:
        validate_data(bad)
    assert "durationUnit" in str(exc.value)


def test_rejects_dose_zero_or_negative():
    bad = _full_valid()
    bad["dose"] = 0
    with pytest.raises(ValueError) as exc:
        validate_data(bad)
    assert "dose" in str(exc.value)
    bad["dose"] = -1
    with pytest.raises(ValueError):
        validate_data(bad)


def test_rejects_duration_zero_or_negative_when_present():
    bad = _full_valid()
    bad["duration"] = 0
    with pytest.raises(ValueError):
        validate_data(bad)
    bad["duration"] = -3
    with pytest.raises(ValueError):
        validate_data(bad)


def test_accepts_all_listed_frequencies():
    base = _full_valid()
    for f in FREQUENCIES:
        base["frequency"] = f
        validate_data(base)


def test_accepts_all_listed_routes():
    base = _full_valid()
    for r in ROUTES:
        base["route"] = r
        validate_data(base)


def test_accepts_dose_as_float():
    bad = _full_valid()
    bad["dose"] = 0.5
    validate_data(bad)


def test_accepts_duration_as_float():
    bad = _full_valid()
    bad["duration"] = 1.5
    validate_data(bad)


def test_rejects_dose_bool():
    bad = _full_valid()
    bad["dose"] = True
    with pytest.raises(ValueError):
        validate_data(bad)


def test_rejects_duration_bool():
    bad = _full_valid()
    bad["duration"] = False
    with pytest.raises(ValueError):
        validate_data(bad)


def test_rejects_dose_nan_or_inf():
    bad = _full_valid()
    bad["dose"] = float("nan")
    with pytest.raises(ValueError) as exc:
        validate_data(bad)
    assert "dose" in str(exc.value)
    bad["dose"] = float("inf")
    with pytest.raises(ValueError):
        validate_data(bad)


def test_rejects_duration_nan_or_inf():
    bad = _full_valid()
    bad["duration"] = float("nan")
    with pytest.raises(ValueError):
        validate_data(bad)
    bad["duration"] = float("inf")
    with pytest.raises(ValueError):
        validate_data(bad)


def test_rejects_dose_non_number():
    bad = _full_valid()
    bad["dose"] = "500mg"
    with pytest.raises(ValueError):
        validate_data(bad)

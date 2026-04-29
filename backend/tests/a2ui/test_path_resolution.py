import pytest
from app.a2ui.schema import _resolve_path, _validate_path_exists


def test_resolve_one_level():
    assert _resolve_path({"foo": 1}, "/foo") == 1


def test_resolve_two_levels():
    assert _resolve_path({"a": {"b": 2}}, "/a/b") == 2


def test_resolve_three_levels():
    assert _resolve_path({"a": {"b": {"c": "x"}}}, "/a/b/c") == "x"


def test_resolve_returns_none_for_missing_leaf():
    assert _resolve_path({"a": {"b": 1}}, "/a/c") is None


def test_resolve_raises_when_intermediate_is_not_dict():
    with pytest.raises(ValueError) as exc:
        _resolve_path({"a": 1}, "/a/b")
    assert "/a/b" in str(exc.value) or "/a" in str(exc.value)


def test_resolve_raises_when_intermediate_is_none():
    with pytest.raises(ValueError):
        _resolve_path({"a": None}, "/a/b")


def test_validate_path_exists_accepts_existing_leaf():
    _validate_path_exists({"a": {"b": 1}}, "/a/b")  # should not raise


def test_validate_path_exists_accepts_null_leaf():
    # null in leaf é aceitável (campo opcional/vazio)
    _validate_path_exists({"a": {"b": None}}, "/a/b")  # should not raise


def test_validate_path_exists_rejects_missing_leaf():
    with pytest.raises(ValueError) as exc:
        _validate_path_exists({"a": {"b": 1}}, "/a/c")
    assert "/a/c" in str(exc.value)


def test_validate_path_exists_rejects_missing_top_level():
    with pytest.raises(ValueError):
        _validate_path_exists({}, "/foo")


def test_validate_path_exists_accepts_object_leaf():
    # path apontando para sub-objeto inteiro (caso do Prescription)
    _validate_path_exists({"prescription": {"medication": ""}}, "/prescription")


def test_resolve_rejects_path_without_leading_slash():
    with pytest.raises(ValueError, match="must start with"):
        _resolve_path({"a": 1}, "a")


def test_validate_rejects_path_without_leading_slash():
    with pytest.raises(ValueError, match="must start with"):
        _validate_path_exists({"a": 1}, "a")

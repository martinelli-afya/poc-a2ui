import pytest
from pydantic import ValidationError
from app.a2ui.schema import ValuePath


@pytest.mark.parametrize("path", [
    "/foo",
    "/foo_bar",
    "/_priv",
    "/a/b",
    "/prescription/medication",
    "/a/b/c/d/e",
])
def test_accepts_valid_paths(path: str):
    ValuePath.model_validate({"path": path})


@pytest.mark.parametrize("path", [
    "",
    "/",
    "foo",
    "/foo/",
    "/123",
    "/foo//bar",
    "/foo/123",
    "//foo",
    "/foo bar",
])
def test_rejects_invalid_paths(path: str):
    with pytest.raises(ValidationError):
        ValuePath.model_validate({"path": path})

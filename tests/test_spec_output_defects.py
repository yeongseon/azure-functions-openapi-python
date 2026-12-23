"""Regression tests for spec output defects (#1058, #1059, #1060, #1062, #1066)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel
import pytest

from azure_functions_openapi._warnings import WarningCode
from azure_functions_openapi.decorator import register_openapi_metadata
from azure_functions_openapi.exceptions import OpenAPISpecConfigError
from azure_functions_openapi.registry import OpenAPIRegistry
from azure_functions_openapi.spec import generate_openapi_report, generate_openapi_spec


class Item(BaseModel):
    name: str


@pytest.mark.parametrize("method", ["query", "propfind"])
def test_path_left_without_operations_is_removed(method: str) -> None:
    registry = OpenAPIRegistry()
    registry.set("search", {"route": "search", "method": method})

    spec = generate_openapi_spec(registry=registry, openapi_version="3.1.0")

    assert spec["paths"] == {}


def test_inferred_key_scheme_collision_is_rejected() -> None:
    registry = OpenAPIRegistry()
    registry.set("secured", {"route": "secured", "method": "get", "_auth_level": "function"})

    with pytest.raises(OpenAPISpecConfigError, match="AzureFunctionKey"):
        generate_openapi_spec(
            registry=registry,
            infer_auth_level=True,
            security_schemes={"AzureFunctionKey": {"type": "http", "scheme": "bearer"}},
        )


@pytest.mark.parametrize(
    ("declared", "with_content"),
    [((204,), None), ((205,), None), ((204, 201), "201")],
)
def test_response_model_skips_no_content_statuses(
    declared: tuple[int, ...], with_content: str | None
) -> None:
    registry = OpenAPIRegistry()
    register_openapi_metadata(
        "/items",
        "post",
        response_model=Item,
        response={status: {"description": "d"} for status in declared},
        registry=registry,
    )

    spec = generate_openapi_spec(registry=registry, route_prefix="")

    responses: dict[str, Any] = spec["paths"]["/items"]["post"]["responses"]
    assert set(responses) == {str(status) for status in declared}
    assert [code for code, body in responses.items() if "content" in body] == (
        [with_content] if with_content else []
    )


def test_raw_request_body_on_bodyless_method_is_reported() -> None:
    registry = OpenAPIRegistry()
    registry.set("read", {"route": "read", "method": "get", "request_body": {"type": "object"}})

    report = generate_openapi_report(registry=registry)
    assert [w.code for w in report.warnings] == [WarningCode.SCHEMA_SUBSTITUTION]
    assert "request body dropped" in report.warnings[0].message
    with pytest.raises(OpenAPISpecConfigError, match="request body dropped"):
        generate_openapi_spec(registry=registry, strict=True)


def test_path_constraint_conflict_is_a_structured_warning() -> None:
    registry = OpenAPIRegistry()
    register_openapi_metadata(
        "/items/{id:int}",
        "get",
        parameters=[{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
        registry=registry,
    )

    report = generate_openapi_report(registry=registry)

    assert [(w.code, w.location) for w in report.warnings] == [
        (WarningCode.SCHEMA_SUBSTITUTION, "path parameter 'id'")
    ]

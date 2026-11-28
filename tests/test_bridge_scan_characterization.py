from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import azure.functions as func
import pytest

from azure_functions_openapi import adapters, openapi
from azure_functions_openapi.bridge import scan_endpoint_metadata
from azure_functions_openapi.decorator import clear_openapi_registry
from azure_functions_openapi.exceptions import SDKIncompatibleError
from azure_functions_openapi.registry import OpenAPIRegistry
from azure_functions_openapi.registry import registry as global_registry
from azure_functions_openapi.spec import generate_openapi_report


@pytest.fixture(autouse=True)
def clean_registry() -> Iterator[None]:
    clear_openapi_registry()
    yield
    clear_openapi_registry()


@pytest.mark.parametrize("version", [1, 2])
def test_real_blueprint_rescan_preserves_methods_names_and_isolation(version: int) -> None:
    blueprint_factory: Any = func.Blueprint
    blueprint = blueprint_factory()

    @openapi(summary="Explicit summary", infer_return_types=False)
    def handler(req: func.HttpRequest) -> func.HttpResponse:
        return func.HttpResponse("ok")

    bound = blueprint.route(route="api/items", methods=["GET", "POST"])(handler)
    blueprint.function_name(name="bound_name")(bound)

    schema = {"type": "string"}
    detail = (
        {"schema": schema}
        if version == 1
        else {"content": {"application/json": {"schema": schema}}}
    )
    user_handler = adapters.get_user_handler(adapters.iter_functions(blueprint)[0])
    setattr(
        user_handler,
        "_azure_functions_metadata",
        {"endpoint": {"version": version, "responses": {"200": detail}}},
    )
    app = func.FunctionApp()
    app.register_functions(blueprint)
    selected = OpenAPIRegistry()
    global_before = global_registry.snapshot()
    scan_endpoint_metadata(blueprint, registry=selected)
    before = generate_openapi_report(registry=selected)
    entries_before = selected.snapshot()

    scan_endpoint_metadata(app, registry=selected)
    after = generate_openapi_report(registry=selected)

    # Registering a raw Blueprint supplies the app's default auth level on its next build.
    expected = entries_before
    expected["get::/api/api/items"]["_binding_methods"] = ["get", "post"]
    for entry in expected.values():
        entry["_auth_level"] = "function"
    assert selected.snapshot() == expected
    assert global_registry.snapshot() == global_before
    assert after.spec == before.spec
    assert after.warnings == before.warnings == ()
    assert set(after.spec["paths"]) == {"/api/api/items"}
    operations = after.spec["paths"]["/api/api/items"]
    assert set(operations) == {"get", "post"}
    assert all(operation["summary"] == "Explicit summary" for operation in operations.values())
    assert all(
        operation["responses"]["200"]["content"]["application/json"]["schema"] == schema
        for operation in operations.values()
    )
    assert {entry["function_name"] for entry in selected.snapshot().values()} == {"handler"}


def test_sdk_incompatibility_propagates_without_empty_discovery() -> None:
    app = func.FunctionApp()

    @app.route(route="broken")
    def broken(req: func.HttpRequest) -> func.HttpResponse:
        return func.HttpResponse("ok")

    selected = OpenAPIRegistry()
    with patch.object(
        adapters, "iter_functions", side_effect=SDKIncompatibleError("incompatible SDK")
    ):
        with pytest.raises(SDKIncompatibleError, match="incompatible SDK"):
            scan_endpoint_metadata(app, registry=selected)

    assert selected.snapshot() == {}
    assert selected.discovery_warnings == []
    assert selected.empty_discoveries == []


@pytest.mark.parametrize("openapi_version", ["3.0.0", "3.1.0", "3.2.0"])
def test_installed_validation_rescan_keeps_spec_and_warnings(openapi_version: str) -> None:
    validation = pytest.importorskip("azure_functions_validation")
    from pydantic import BaseModel

    class Body(BaseModel):
        name: str

    app = func.FunctionApp()

    @app.route(route="validated", methods=["POST"])
    def validated(req: func.HttpRequest) -> func.HttpResponse:
        return func.HttpResponse("ok")

    user_handler = adapters.get_user_handler(adapters.iter_functions(app)[0])
    enriched = validation.validate_http(body=Body)(user_handler)
    setattr(user_handler, "_azure_functions_metadata", enriched._azure_functions_metadata)

    selected = OpenAPIRegistry()
    scan_endpoint_metadata(app, registry=selected)
    before = generate_openapi_report(registry=selected, openapi_version=openapi_version)

    scan_endpoint_metadata(app, registry=selected)
    after = generate_openapi_report(registry=selected, openapi_version=openapi_version)

    assert after.spec == before.spec
    assert after.warnings == before.warnings == ()
    operation = after.spec["paths"]["/api/validated"]["post"]
    assert operation["requestBody"]["content"]["application/json"]["schema"]["required"] == ["name"]
    assert "422" in operation["responses"]

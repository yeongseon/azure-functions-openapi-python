from __future__ import annotations

import copy

from pydantic import BaseModel
import pytest

from azure_functions_openapi.registry import OpenAPIRegistry
from azure_functions_openapi.spec import generate_openapi_spec


class Payload(BaseModel):
    value: str | None


@pytest.mark.parametrize("version", ["3.0.0", "3.1.0", "3.2.0"])
@pytest.mark.parametrize("strict", [False, True])
def test_response_components_survive_when_later_entry_stage_is_skipped(
    version: str, strict: bool
) -> None:
    registry = OpenAPIRegistry()
    registry.set(
        "broken",
        {"route": "broken", "response_model": Payload, "parameters": 123},
    )
    before = registry.snapshot()

    if strict:
        with pytest.raises(TypeError):
            generate_openapi_spec(registry=registry, openapi_version=version, strict=True)
    else:
        spec = generate_openapi_spec(registry=registry, openapi_version=version)
        assert spec["paths"] == {}
        assert "Payload" in spec["components"]["schemas"]
        assert len(registry.skipped_operations) == 1
    assert registry.snapshot() == before


@pytest.mark.parametrize("version", ["3.0.0", "3.1.0", "3.2.0"])
def test_component_name_selection_uses_response_before_request(version: str) -> None:
    registry = OpenAPIRegistry()
    response = {
        "title": "Shared",
        "type": "object",
        "properties": {"response": {"type": "string"}},
    }
    request = {
        "title": "Shared",
        "type": "object",
        "properties": {"request": {"type": "integer"}},
    }
    registry.set(
        "entry",
        {
            "route": "entry",
            "method": "post",
            "request_body": copy.deepcopy(request),
            "response": {200: {"content": {"application/json": {"schema": response}}}},
        },
    )

    spec = generate_openapi_spec(
        registry=registry, openapi_version=version, hoist_flat_schemas=True, strict=True
    )

    operation = spec["paths"]["/api/entry"]["post"]
    response_ref = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    request_ref = operation["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    assert response_ref == "#/components/schemas/Shared"
    assert request_ref != response_ref
    schemas = spec["components"]["schemas"]
    assert schemas["Shared"]["properties"] == response["properties"]
    assert schemas[request_ref.rsplit("/", 1)[1]]["properties"] == request["properties"]

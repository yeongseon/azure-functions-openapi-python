from __future__ import annotations

import json

import azure.functions as func
from pydantic import BaseModel
import yaml

from azure_functions_openapi import (
    generate_openapi_spec,
    get_openapi_json,
    get_openapi_yaml,
    openapi,
    register_openapi_metadata,
)
from azure_functions_openapi.registry import OpenAPIRegistry


class CandidateResponse(BaseModel):
    message: str


def test_pydantic_schema_generation_from_sdk_discovery() -> None:
    app = func.FunctionApp()

    @app.route(route="candidate", methods=["GET"])
    @openapi(responses=CandidateResponse)
    def candidate(req: func.HttpRequest) -> func.HttpResponse:
        return func.HttpResponse("ok")

    spec = generate_openapi_spec(app=app)

    response = spec["paths"]["/api/candidate"]["get"]["responses"]["200"]
    assert response["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/CandidateResponse"
    }
    assert spec["components"]["schemas"]["CandidateResponse"]["properties"]["message"] == {
        "title": "Message",
        "type": "string",
    }


def test_sdk_free_registry_serializes_json_and_yaml() -> None:
    registry = OpenAPIRegistry()

    register_openapi_metadata(
        "/api/raw", "get", response={200: {"description": "OK"}}, registry=registry
    )

    document = json.loads(get_openapi_json(registry=registry))
    yaml_document = yaml.safe_load(get_openapi_yaml(registry=registry))

    assert document["paths"]["/api/raw"]["get"]["responses"]["200"]["description"] == "OK"
    assert yaml_document == document

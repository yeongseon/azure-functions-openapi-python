from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import TypeAlias

import azure.functions as func
from jsonschema import Draft202012Validator
import pytest

from azure_functions_openapi import generate_openapi_report, generate_openapi_spec

JSONValue: TypeAlias = "None | bool | int | float | str | list[JSONValue] | dict[str, JSONValue]"
FIXTURES = Path(__file__).parent / "fixtures" / "endpoint_contract"
SCHEMA = json.loads((FIXTURES / "endpoint-v1-v2.schema.json").read_text())
VALIDATOR = Draft202012Validator(SCHEMA)


def make_app(payload: dict[str, JSONValue]) -> func.FunctionApp:
    app = func.FunctionApp()

    def handler(req: func.HttpRequest) -> func.HttpResponse:
        return func.HttpResponse()

    setattr(handler, "_azure_functions_metadata", {"endpoint": payload})
    app.route(route="contracts", methods=["POST"])(handler)
    return app


def test_conformance_schema_is_valid() -> None:
    Draft202012Validator.check_schema(SCHEMA)


@pytest.mark.parametrize(
    ("fixture", "route", "status"),
    [
        ("validation-v1.json", "contracts", "200"),
        ("validation-v2.json", "contracts", "409"),
        ("langgraph-v1.json", "contracts/{thread_id}", None),
    ],
)
def test_independent_producer_fixture_replays_through_public_consumer(
    fixture: str, route: str, status: str | None
) -> None:
    payload = json.loads((FIXTURES / fixture).read_text())
    original = copy.deepcopy(payload)
    app = func.FunctionApp()

    def handler(req: func.HttpRequest) -> func.HttpResponse:
        return func.HttpResponse()

    setattr(handler, "_azure_functions_metadata", {"endpoint": payload})
    app.route(route=route, methods=["POST"])(handler)

    report = generate_openapi_report(app=app, strict=True)

    VALIDATOR.validate(payload)
    assert report.warnings == ()
    assert set(report.spec["paths"]) == {f"/api/{route}"}
    operation = report.spec["paths"][f"/api/{route}"]["post"]
    assert "requestBody" not in operation
    assert operation.get("parameters", []) == payload["parameters"]
    if status is not None:
        response = operation["responses"][status]
        detail = payload["responses"][status]
        expected = detail.get("content", {"application/json": {"schema": detail.get("schema")}})
        assert response == {"description": "", "content": expected}
        assert set(operation["responses"]) == {status}
    else:
        assert set(operation["responses"]) == {"200"}
        assert operation["responses"]["200"]["content"] == {
            "application/json": {"schema": {"type": "object"}}
        }
    assert payload == original


@pytest.mark.parametrize(
    "payload",
    [
        {"version": 1, "request_body": {}, "request_body_required": True, "responses": None},
        {"version": 2, "responses": None},
        {
            "version": 2,
            "request_body": {"type": "string"},
            "request_body_required": True,
            "responses": {
                "201": {
                    "description": "Created",
                    "content": {"text/plain": {"schema": {"type": "string"}}},
                    "headers": {"Location": {"schema": {"type": "string"}}},
                }
            },
        },
    ],
)
def test_conformance_covers_optional_request_and_response_shapes(payload: JSONValue) -> None:
    VALIDATOR.validate(payload)


@pytest.mark.parametrize(
    "detail",
    [
        {},
        {"schema": {}, "content": {}},
        {"content": {"application/json": {}}},
        {"content": {"application/json": {"schema": None}}},
        {"content": {}, "headers": {"ETag": {"schema": {}, "description": 1}}},
        {"content": {}, "headers": {"Content-Type": {"schema": {}}}},
        {"content": {"invalid": {"schema": {}}}},
    ],
)
def test_conformance_rejects_invalid_v2_response_shapes(detail: JSONValue) -> None:
    assert list(VALIDATOR.iter_errors({"version": 2, "responses": {"200": detail}}))


@pytest.mark.parametrize("version", [1, 2])
@pytest.mark.parametrize("status", ["default", "100", "199"])
def test_status_keys_keep_producer_validation_separate_from_consumer_tolerance(
    version: int, status: str, caplog: pytest.LogCaptureFixture
) -> None:
    detail: dict[str, JSONValue] = {"schema": {"type": "string"}}
    if version == 2:
        detail = {"content": {"text/plain": {"schema": {"type": "string"}}}}
    payload: dict[str, JSONValue] = {
        "version": version,
        "responses": {"200": detail, status: detail},
    }

    report = generate_openapi_report(app=make_app(payload))

    assert list(VALIDATOR.iter_errors(payload))
    responses = report.spec["paths"]["/api/contracts"]["post"]["responses"]
    assert "200" in responses
    if version == 1 and status != "default":
        assert status in responses
        assert responses[status]["content"] == {"application/json": {"schema": {"type": "string"}}}
    else:
        assert status not in responses
    if version == 1 and status == "default":
        assert any(record.levelname == "WARNING" for record in caplog.records)
    if version == 2:
        assert any(w.code.value == "discovery-skipped" for w in report.warnings)


@pytest.mark.parametrize("version", [999, None, True, "2"])
def test_unknown_versions_skip_metadata_without_inventing_producer_responses(
    version: JSONValue, caplog: pytest.LogCaptureFixture
) -> None:
    payload: dict[str, JSONValue] = {
        "version": version,
        "request_body": {"type": "string"},
        "responses": {"201": {"content": {"text/plain": {"schema": {"type": "string"}}}}},
    }

    report = generate_openapi_report(app=make_app(payload))

    assert list(VALIDATOR.iter_errors(payload))
    operation = report.spec["paths"]["/api/contracts"]["post"]
    assert "201" not in operation["responses"]
    assert "requestBody" not in operation
    assert any(w.code.value == "version-skew" for w in report.warnings)
    assert any(record.levelname == "WARNING" for record in caplog.records)


@pytest.mark.parametrize("status", ["204", "205", "304"])
@pytest.mark.parametrize("version", [1, 2])
def test_body_absence_requires_v2_even_for_bodyless_statuses(version: int, status: str) -> None:
    detail: dict[str, JSONValue] = {} if version == 1 else {"content": {}}
    payload: dict[str, JSONValue] = {"version": version, "responses": {status: detail}}

    spec = generate_openapi_spec(app=make_app(payload))

    VALIDATOR.validate(payload)
    response = spec["paths"]["/api/contracts"]["post"]["responses"][status]
    expected = {"description": ""}
    if version == 1:
        assert response == {**expected, "content": {"application/json": {"schema": None}}}
    else:
        assert response == expected


@pytest.mark.parametrize("status", ["204", "205", "304"])
def test_v2_rejects_body_on_bodyless_status_but_preserves_valid_siblings(status: str) -> None:
    detail: dict[str, JSONValue] = {"content": {"application/json": {"schema": {}}}}
    payload: dict[str, JSONValue] = {
        "version": 2,
        "responses": {status: detail, "201": detail},
    }

    report = generate_openapi_report(app=make_app(payload))

    assert list(VALIDATOR.iter_errors(payload))
    responses = report.spec["paths"]["/api/contracts"]["post"]["responses"]
    assert status not in responses
    assert responses["201"]["content"] == detail["content"]
    assert any(w.code.value == "discovery-skipped" for w in report.warnings)


@pytest.mark.parametrize("field", ["future", "x-producer"])
@pytest.mark.parametrize("location", ["payload", "response", "media", "header"])
def test_forward_fields_are_not_forwarded_or_promoted_to_runtime_validation(
    field: str, location: str
) -> None:
    media: dict[str, JSONValue] = {"schema": {"type": "null"}}
    header: dict[str, JSONValue] = {"schema": {"type": "string"}, "description": "Token"}
    response: dict[str, JSONValue] = {
        "content": {"application/json": media},
        "headers": {"ETag": header},
    }
    payload: dict[str, JSONValue] = {"version": 2, "responses": {"200": response}}
    targets = {"payload": payload, "response": response, "media": media, "header": header}
    targets[location][field] = "producer value"
    original = copy.deepcopy(payload)

    report = generate_openapi_report(app=make_app(payload))

    assert list(VALIDATOR.iter_errors(payload))
    assert report.spec["paths"]["/api/contracts"]["post"]["responses"]["200"] == {
        "description": "",
        "content": {"application/json": {"schema": {"type": "null"}}},
        "headers": {"ETag": {"schema": {"type": "string"}, "description": "Token"}},
    }
    discovery = [w for w in report.warnings if w.code.value == "discovery-skipped"]
    assert bool(discovery) == (field == "future")
    assert payload == original

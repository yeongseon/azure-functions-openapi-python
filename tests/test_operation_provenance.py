from contextlib import nullcontext

import pytest

from azure_functions_openapi import generate_openapi_report, generate_openapi_spec
from azure_functions_openapi._operation_provenance import OperationProvenance, RouteOrigin
from azure_functions_openapi.bridge import _merge_into_existing
from azure_functions_openapi.registry import OpenAPIRegistry
from azure_functions_openapi.routes import ALL_HTTP_METHODS


@pytest.mark.parametrize("expanded", [None, False, True])
def test_scan_verdict_overrides_legacy_all_methods_hint(expanded: bool | None) -> None:
    registry = OpenAPIRegistry()
    registry.set(
        "handler",
        {
            "route": "items",
            "method": None,
            "operation_id": "items",
            "_expand_all_methods": True,
        },
    )
    if expanded is not None:
        registry.entries["handler"]["_methods_expanded"] = expanded

    document = generate_openapi_spec(registry=registry)

    operations = document["paths"]["/api/items"]
    assert set(operations) == (set(ALL_HTTP_METHODS) if expanded is None else {"get"})
    assert operations["get"]["operationId"] == ("items" if expanded is False else "items_get")


@pytest.mark.parametrize("method", [None, "POST"])
def test_legacy_entry_without_expansion_keys_emits_one_method(method: str | None) -> None:
    registry = OpenAPIRegistry()
    registry.set("handler", {"route": "items", "method": method, "operation_id": "items"})

    document = generate_openapi_spec(registry=registry)

    operations = document["paths"]["/api/items"]
    assert set(operations) == {"post" if method else "get"}
    assert next(iter(operations.values()))["operationId"] == "items"


@pytest.mark.parametrize("host_relative", [False, True])
def test_route_provenance_preserves_prefix_compatibility(host_relative: bool) -> None:
    registry = OpenAPIRegistry()
    registry.set(
        "handler",
        {"route": "api/items", "method": "get", "_route_host_relative": host_relative},
    )

    document = generate_openapi_spec(registry=registry)

    assert set(document["paths"]) == {"/api/api/items" if host_relative else "/api/items"}


@pytest.mark.parametrize("evidence", [None, False, True])
def test_implicit_route_warning_requires_binding_evidence(evidence: bool | None) -> None:
    registry = OpenAPIRegistry()
    registry.set("handler", {"method": "get"})
    if evidence is not None:
        registry.entries["handler"]["_route_evidence"] = evidence

    with pytest.warns(RuntimeWarning) if not evidence else nullcontext():
        report = generate_openapi_report(registry=registry)

    assert set(report.spec["paths"]) == {"/api/handler"}
    assert [warning.code.value for warning in report.warnings] == (
        [] if evidence else ["unresolved-route"]
    )


@pytest.mark.parametrize("inferred", [None, False, True])
def test_only_inferred_responses_yield_to_discovered_responses(inferred: bool | None) -> None:
    registry = OpenAPIRegistry()
    registry.set("handler", {"response": {200: {"description": "original"}}})
    existing = registry.entries["handler"]
    if inferred is not None:
        existing["_response_inferred"] = inferred

    _merge_into_existing(existing, {"response": {201: {"description": "discovered"}}})

    assert set(existing["response"]) == ({201} if inferred else {200, 201})
    assert ("_response_inferred" in existing) is (inferred is False)


def test_provenance_read_keeps_dictionary_identity_and_observes_later_mutation() -> None:
    registry = OpenAPIRegistry()
    registry.set("handler", {"route": "items", "method": "post"})
    entry = registry.entries["handler"]
    original = registry.snapshot()

    first = OperationProvenance.from_entry(entry)
    entry["_route_host_relative"] = True
    second = OperationProvenance.from_entry(entry)

    assert registry.get("handler") is entry
    assert first.route_origin is RouteOrigin.EXPLICIT
    assert second.route_origin is RouteOrigin.BINDING
    assert original == {"handler": {"route": "items", "method": "post"}}


def test_binding_with_implicit_route_is_host_relative() -> None:
    registry = OpenAPIRegistry()
    registry.set("handler", {"_route_evidence": True})

    provenance = OperationProvenance.from_entry(registry.entries["handler"])

    assert provenance.route_origin is RouteOrigin.BINDING
    assert provenance.host_relative is True

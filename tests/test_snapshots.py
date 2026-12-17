# tests/test_snapshots.py
"""Golden-file snapshot tests for generated OpenAPI specs.

Run with UPDATE_SNAPSHOTS=1 pytest tests/test_snapshots.py to regenerate.
"""

from __future__ import annotations

import copy
import importlib
import json
import os
from pathlib import Path
import sys
from typing import Any

import pytest

import azure_functions_openapi.decorator as decorator_module
from azure_functions_openapi.decorator import register_openapi_metadata
from azure_functions_openapi.registry import OpenAPIRegistry
from azure_functions_openapi.spec import generate_openapi_spec

SNAPSHOTS_DIR = Path(__file__).parent / "snapshots"
UPDATE = os.environ.get("UPDATE_SNAPSHOTS", "").strip() not in ("", "0", "false", "no")


@pytest.fixture(autouse=True)
def _clean_registry() -> Any:
    """Ensure the OpenAPI registry is empty before and after every snapshot test.

    Without this, routes registered by other test modules (test_openapi.py, etc.)
    bleed into snapshot tests run later in the same session, causing false mismatches.
    """
    with decorator_module._registry_lock:
        decorator_module._openapi_registry.clear()
    yield
    with decorator_module._registry_lock:
        decorator_module._openapi_registry.clear()


def _reload_example(module_path: str) -> None:
    """Clear registry and reload an example module to repopulate it.

    Skips only when the optional ``azure-functions-validation`` companion is absent.
    """
    with decorator_module._registry_lock:
        decorator_module._openapi_registry.clear()
    try:
        # Execute the module exactly once against the clean registry.
        loaded = sys.modules.get(module_path)
        if loaded is None:
            importlib.import_module(module_path)
        else:
            importlib.reload(loaded)
    except ModuleNotFoundError as exc:
        if exc.name != "azure_functions_validation":
            raise
        pytest.skip("azure-functions-validation not installed")


def _assert_snapshot(spec: dict[str, Any], snapshot_name: str) -> None:
    """Compare *spec* against the golden file, or write it when UPDATE=1."""
    snapshot_path = SNAPSHOTS_DIR / snapshot_name
    actual = json.dumps(spec, indent=2, ensure_ascii=False) + "\n"

    if UPDATE:
        snapshot_path.write_text(actual, encoding="utf-8")
        pytest.skip(f"Snapshot updated: {snapshot_path.name}")
        return

    if not snapshot_path.exists():
        pytest.fail(
            f"Snapshot file missing: {snapshot_path}. Run with UPDATE_SNAPSHOTS=1 to create it."
        )

    expected = snapshot_path.read_text(encoding="utf-8")
    if actual != expected:
        # Provide a useful diff in the failure message.
        actual_obj = json.loads(actual)
        expected_obj = json.loads(expected)
        pytest.fail(
            f"Snapshot mismatch for {snapshot_name}.\n"
            f"Expected paths: {sorted(expected_obj.get('paths', {}).keys())}\n"
            f"Actual   paths: {sorted(actual_obj.get('paths', {}).keys())}\n"
            "Re-run with UPDATE_SNAPSHOTS=1 if this change is intentional.",
        )


_ERROR_FORMAT_VERSION_SCHEMAS = (
    {"type": "integer", "enum": [1]},  # OpenAPI 3.0
    {"type": "integer", "const": 1},  # OpenAPI 3.1
)


def _without_validation_envelope_additions(spec: dict[str, Any]) -> dict[str, Any]:
    """Return *spec* in the shape published by azure-functions-validation 0.18.0.

    Validation 0.18.1 additively documents ``error_format_version`` in the 422 envelope
    and the same envelope under ``400`` (malformed JSON). Both are checked here and then
    dropped, so the golden file matches every supported Validation release while a wrong
    422/400 envelope still fails.
    """
    normalized = copy.deepcopy(spec)
    for path_item in normalized["paths"].values():
        for operation in path_item.values():
            responses = operation["responses"]
            envelope = responses.get("422")
            if envelope is None:
                continue
            malformed_json = responses.pop("400", None)
            assert malformed_json in (None, envelope)
            properties = envelope["content"]["application/json"]["schema"]["properties"]
            version = properties.pop("error_format_version", None)
            assert version is None or version in _ERROR_FORMAT_VERSION_SCHEMAS
    return normalized


class TestWebhookReceiverSnapshot:
    """Snapshot tests for the webhook_receiver example spec."""

    def test_openapi_3_0_spec(self) -> None:
        """webhook_receiver OpenAPI 3.0 spec matches golden file."""
        _reload_example("examples.webhook_receiver.function_app")
        spec = generate_openapi_spec("Webhook Receiver API", "1.0.0", openapi_version="3.0.0")
        _assert_snapshot(spec, "webhook_receiver_openapi.json")

    def test_paths_are_deterministically_ordered(self) -> None:
        """Paths must be in sorted order (deterministic output)."""
        _reload_example("examples.webhook_receiver.function_app")
        spec = generate_openapi_spec("Webhook Receiver API", "1.0.0")
        path_keys = list(spec["paths"].keys())
        assert path_keys == sorted(path_keys), f"Paths are not sorted: {path_keys}"

    def test_schemas_are_deterministically_ordered(self) -> None:
        """Component schemas must be in sorted order."""
        _reload_example("examples.webhook_receiver.function_app")
        spec = generate_openapi_spec("Webhook Receiver API", "1.0.0")
        schema_keys = list(spec.get("components", {}).get("schemas", {}).keys())
        assert schema_keys == sorted(schema_keys), f"Schemas are not sorted: {schema_keys}"


class TestReportJobsSnapshot:
    """Snapshot tests for the report_jobs example spec."""

    def test_openapi_3_0_spec(self) -> None:
        """report_jobs OpenAPI 3.0 spec matches golden file."""
        _reload_example("examples.report_jobs.function_app")
        spec = generate_openapi_spec("Report Jobs API", "1.0.0", openapi_version="3.0.0")
        _assert_snapshot(spec, "report_jobs_openapi.json")

    def test_paths_are_deterministically_ordered(self) -> None:
        """Paths must be in sorted order."""
        _reload_example("examples.report_jobs.function_app")
        spec = generate_openapi_spec("Report Jobs API", "1.0.0")
        path_keys = list(spec["paths"].keys())
        assert path_keys == sorted(path_keys), f"Paths are not sorted: {path_keys}"

    def test_schemas_are_deterministically_ordered(self) -> None:
        """Component schemas must be in sorted order."""
        _reload_example("examples.report_jobs.function_app")
        spec = generate_openapi_spec("Report Jobs API", "1.0.0")
        schema_keys = list(spec.get("components", {}).get("schemas", {}).keys())
        assert schema_keys == sorted(schema_keys), f"Schemas are not sorted: {schema_keys}"


class TestNotificationRequestSnapshot:
    """Snapshot tests for the notification_request example spec."""

    def test_openapi_3_0_spec(self) -> None:
        """notification_request OpenAPI 3.0 spec matches golden file."""
        _reload_example("examples.notification_request.function_app")
        spec = generate_openapi_spec("Notification API", "1.0.0", openapi_version="3.0.0")
        _assert_snapshot(
            _without_validation_envelope_additions(spec), "notification_request_openapi.json"
        )

    def test_paths_are_deterministically_ordered(self) -> None:
        """Paths must be in sorted order."""
        _reload_example("examples.notification_request.function_app")
        spec = generate_openapi_spec("Notification API", "1.0.0")
        path_keys = list(spec["paths"].keys())
        assert path_keys == sorted(path_keys), f"Paths are not sorted: {path_keys}"


class TestWebhookReceiverSnapshot31:
    """Snapshot tests for the webhook_receiver example spec (OpenAPI 3.1.0)."""

    def test_openapi_3_1_spec(self) -> None:
        """webhook_receiver OpenAPI 3.1 spec matches golden file."""
        _reload_example("examples.webhook_receiver.function_app")
        spec = generate_openapi_spec("Webhook Receiver API", "1.0.0", openapi_version="3.1.0")
        _assert_snapshot(spec, "webhook_receiver_openapi_31.json")

    def test_openapi_version_field_is_3_1(self) -> None:
        """Emitted 'openapi' field must be '3.1.0'."""
        _reload_example("examples.webhook_receiver.function_app")
        spec = generate_openapi_spec("Webhook Receiver API", "1.0.0", openapi_version="3.1.0")
        assert spec["openapi"] == "3.1.0"


class TestReportJobsSnapshot31:
    """Snapshot tests for the report_jobs example spec (OpenAPI 3.1.0)."""

    def test_openapi_3_1_spec(self) -> None:
        """report_jobs OpenAPI 3.1 spec matches golden file."""
        _reload_example("examples.report_jobs.function_app")
        spec = generate_openapi_spec("Report Jobs API", "1.0.0", openapi_version="3.1.0")
        _assert_snapshot(spec, "report_jobs_openapi_31.json")

    def test_openapi_version_field_is_3_1(self) -> None:
        """Emitted 'openapi' field must be '3.1.0'."""
        _reload_example("examples.report_jobs.function_app")
        spec = generate_openapi_spec("Report Jobs API", "1.0.0", openapi_version="3.1.0")
        assert spec["openapi"] == "3.1.0"


class TestNotificationRequestSnapshot31:
    """Snapshot tests for the notification_request example spec (OpenAPI 3.1.0)."""

    def test_openapi_3_1_spec(self) -> None:
        """notification_request OpenAPI 3.1 spec matches golden file."""
        _reload_example("examples.notification_request.function_app")
        spec = generate_openapi_spec("Notification API", "1.0.0", openapi_version="3.1.0")
        _assert_snapshot(
            _without_validation_envelope_additions(spec), "notification_request_openapi_31.json"
        )

    def test_openapi_version_field_is_3_1(self) -> None:
        """Emitted 'openapi' field must be '3.1.0'."""
        _reload_example("examples.notification_request.function_app")
        spec = generate_openapi_spec("Notification API", "1.0.0", openapi_version="3.1.0")
        assert spec["openapi"] == "3.1.0"


class TestPartnerImportBridgeSnapshot:
    """Snapshot tests for the partner_import_bridge example spec."""

    def test_openapi_3_0_spec(self) -> None:
        """partner_import_bridge OpenAPI 3.0 spec matches golden file."""
        _reload_example("examples.partner_import_bridge.function_app")
        spec = generate_openapi_spec("Partner Import API", "1.0.0", openapi_version="3.0.0")
        _assert_snapshot(spec, "partner_import_bridge_openapi.json")

    def test_paths_are_deterministically_ordered(self) -> None:
        """Paths must be in sorted order."""
        _reload_example("examples.partner_import_bridge.function_app")
        spec = generate_openapi_spec("Partner Import API", "1.0.0")
        path_keys = list(spec["paths"].keys())
        assert path_keys == sorted(path_keys), f"Paths are not sorted: {path_keys}"

    def test_schemas_are_deterministically_ordered(self) -> None:
        """Component schemas must be in sorted order."""
        _reload_example("examples.partner_import_bridge.function_app")
        spec = generate_openapi_spec("Partner Import API", "1.0.0")
        schema_keys = list(spec.get("components", {}).get("schemas", {}).keys())
        assert schema_keys == sorted(schema_keys), f"Schemas are not sorted: {schema_keys}"


class TestPartnerImportBridgeSnapshot31:
    """Snapshot tests for the partner_import_bridge example spec (OpenAPI 3.1.0)."""

    def test_openapi_3_1_spec(self) -> None:
        """partner_import_bridge OpenAPI 3.1 spec matches golden file."""
        _reload_example("examples.partner_import_bridge.function_app")
        spec = generate_openapi_spec("Partner Import API", "1.0.0", openapi_version="3.1.0")
        _assert_snapshot(spec, "partner_import_bridge_openapi_31.json")

    def test_openapi_version_field_is_3_1(self) -> None:
        """Emitted 'openapi' field must be '3.1.0'."""
        _reload_example("examples.partner_import_bridge.function_app")
        spec = generate_openapi_spec("Partner Import API", "1.0.0", openapi_version="3.1.0")
        assert spec["openapi"] == "3.1.0"


def test_openapi_3_2_operations_snapshot() -> None:
    # Given
    registry = OpenAPIRegistry()
    register_openapi_metadata("/cache/{id}", "PURGE", summary="Purge cache", registry=registry)
    register_openapi_metadata(
        "/search",
        "QUERY",
        summary="Search with a body",
        request_body={"type": "object", "properties": {"q": {"type": "string"}}},
        registry=registry,
    )
    register_openapi_metadata(
        "/events",
        "GET",
        summary="Stream events",
        querystring={
            "type": "object",
            "properties": {
                "cursor": {
                    "type": "string",
                    "nullable": True,
                    "example": "start",
                }
            },
        },
        response={
            200: {
                "description": "Event stream",
                "content": {
                    "text/event-stream": {"itemSchema": {"type": "string", "nullable": True}},
                },
            }
        },
        registry=registry,
    )
    # When
    spec = generate_openapi_spec(
        "OpenAPI 3.2 contracts", openapi_version="3.2.0", registry=registry, strict=True
    )
    # Then
    _assert_snapshot(spec, "version_features_openapi_32.json")

from __future__ import annotations

import argparse
import json
from pathlib import Path
from unittest.mock import patch

import azure.functions as func
import pytest

from azure_functions_openapi import cli, openapi
from azure_functions_openapi import spec as compiler
from azure_functions_openapi._warnings import WarningCode
from azure_functions_openapi.bridge import scan_endpoint_metadata
from azure_functions_openapi.exceptions import OpenAPISpecConfigError
from azure_functions_openapi.registry import OpenAPIRegistry


class EmptyApp(func.FunctionApp):
    pass


def test_interleaved_scans_keep_prior_report_and_additive_metadata() -> None:
    registry = OpenAPIRegistry()
    app = func.FunctionApp()

    @openapi(summary="Original endpoint")
    @app.route(route="original", methods=["GET"])
    def original(req: func.HttpRequest) -> func.HttpResponse:
        return func.HttpResponse("ok")

    scan_endpoint_metadata(app, registry=registry)
    registry.set("custom", {"route": "custom", "method": "purge"})
    first = compiler.generate_openapi_report(registry=registry)
    first_warnings = first.warnings

    scan_endpoint_metadata(func.FunctionApp(), registry=registry)
    second = compiler.generate_openapi_report(registry=registry, openapi_version="3.2.0")

    assert "/api/original" in second.spec["paths"]
    assert [w.code for w in second.warnings] == [WarningCode.EMPTY_DISCOVERY]
    assert first.warnings == first_warnings
    assert [w.code for w in first.warnings] == [WarningCode.VERSION_DOWNGRADE_DROP]
    assert [w.code for w in compiler.collect_spec_warnings(first.spec, registry)] == [
        WarningCode.EMPTY_DISCOVERY
    ]
    assert registry.empty_discoveries == ["FunctionApp"]
    assert registry.downgrade_drops == []


def test_strict_failure_publishes_partial_run_without_clearing_scan_facts() -> None:
    registry = OpenAPIRegistry()
    scan_endpoint_metadata(func.FunctionApp(), registry=registry)
    registry.set("custom", {"route": "custom", "method": "purge"})
    previous = compiler.generate_openapi_report(registry=registry, openapi_version="3.2.0")
    registry.set("second", {"route": "custom", "method": "purge"})

    with pytest.raises(OpenAPISpecConfigError, match="Duplicate operation"):
        compiler.generate_openapi_report(registry=registry, strict=True)

    assert registry.duplicate_operations == []
    assert registry.downgrade_drops == []
    assert registry.empty_discoveries == ["FunctionApp"]
    assert [w.code for w in previous.warnings] == [WarningCode.EMPTY_DISCOVERY]


def test_strict_downgrade_failure_replaces_last_run_then_recovery_clears_it() -> None:
    registry = OpenAPIRegistry()
    scan_endpoint_metadata(func.FunctionApp(), registry=registry)
    registry.set("custom", {"route": "custom", "method": "purge"})

    with pytest.raises(OpenAPISpecConfigError, match="Strict mode"):
        compiler.generate_openapi_report(registry=registry, strict=True)

    assert len(registry.downgrade_drops) == 1
    recovered = compiler.generate_openapi_report(registry=registry, openapi_version="3.2.0")
    assert registry.downgrade_drops == []
    assert [w.code for w in recovered.warnings] == [WarningCode.EMPTY_DISCOVERY]


def test_generation_uses_originating_entry_snapshot_for_scan_warnings() -> None:
    registry = OpenAPIRegistry()
    registry.set("original", {"route": "original", "method": "get"})
    snapshot = registry.snapshot()

    def interleaved_snapshot() -> dict[str, dict[str, str | list[str]]]:
        registry.set(
            "later",
            {
                "route": "later",
                "method": "post",
                "_skew_flags": ["version-skew"],
                "_binding_methods": ["get"],
            },
        )
        return snapshot

    with patch.object(registry, "snapshot", side_effect=interleaved_snapshot):
        report = compiler.generate_openapi_report(registry=registry)

    assert set(report.spec["paths"]) == {"/api/original"}
    assert report.warnings == ()
    assert [w.code for w in compiler.collect_spec_warnings(report.spec, registry)] == [
        WarningCode.VERSION_SKEW,
        WarningCode.METHOD_BINDING_MISMATCH,
    ]


def test_scan_snapshot_is_detached_and_repeated_scans_are_deduplicated() -> None:
    registry = OpenAPIRegistry()
    scan_endpoint_metadata(func.FunctionApp(), registry=registry)
    with registry.lock:
        entries = registry.snapshot()
        skips = tuple(registry.discovery_warnings)
        empty = tuple(registry.empty_discoveries)

    scan_endpoint_metadata(EmptyApp(), registry=registry)
    scan_endpoint_metadata(func.FunctionApp(), registry=registry)

    assert entries == {}
    assert skips == ()
    assert empty == ("FunctionApp",)
    assert registry.empty_discoveries == ["EmptyApp", "FunctionApp"]
    isolated = compiler.generate_openapi_report(registry=OpenAPIRegistry())
    assert isolated.warnings == ()


def test_failed_metadata_snapshot_preserves_last_generation_publication() -> None:
    registry = OpenAPIRegistry()
    registry.set("custom", {"route": "custom", "method": "purge"})
    compiler.generate_openapi_report(registry=registry)
    previous = registry.downgrade_drops

    with patch.object(registry, "snapshot", side_effect=TypeError("snapshot failed")):
        with pytest.raises(TypeError, match="snapshot failed"):
            compiler.generate_openapi_report(registry=registry, strict=True)

    assert registry.downgrade_drops == previous


def test_report_and_cli_warning_order_survive_later_scan_and_generation(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    registry = OpenAPIRegistry()
    registry.add_discovery_warning("zeta", "missing trigger")
    registry.add_discovery_warning("alpha", "missing trigger")
    scan_endpoint_metadata(func.FunctionApp(), registry=registry)
    registry.set("custom", {"route": "custom", "method": "purge"})
    # Keep one emitted route so stderr contains only the structured warnings under test.
    registry.set("kept", {"route": "kept", "method": "get"})
    report = compiler.generate_openapi_report(registry=registry)
    scan_endpoint_metadata(EmptyApp(), registry=registry)
    compiler.generate_openapi_report(registry=registry, openapi_version="3.2.0")
    args = argparse.Namespace(
        title="API",
        version="1",
        openapi_version="3.1",
        app=None,
        format="json",
        output=str(tmp_path / "spec.json"),
        fail_on_warnings=True,
    )

    with (
        patch.object(cli, "generate_openapi_report", return_value=report),
        patch.object(cli, "_prepare_generation", return_value=()),
    ):
        code = cli.handle_generate(args)

    records = [json.loads(line) for line in capsys.readouterr().err.splitlines()]
    assert code == 2
    assert records == [warning.to_dict() for warning in report.warnings]
    assert [(w.code, w.function_name) for w in report.warnings] == [
        (WarningCode.DISCOVERY_SKIPPED, "alpha"),
        (WarningCode.DISCOVERY_SKIPPED, "zeta"),
        (WarningCode.EMPTY_DISCOVERY, None),
        (WarningCode.VERSION_DOWNGRADE_DROP, None),
    ]

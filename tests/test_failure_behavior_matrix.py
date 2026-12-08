"""Characterize failure behavior across the public generation entry points (#950)."""

from __future__ import annotations

from collections.abc import Callable
import logging
from typing import Any
from unittest import mock

import azure.functions as func
import pytest

from azure_functions_openapi import (
    generate_openapi_report,
    generate_openapi_spec,
    get_openapi_json,
    get_openapi_yaml,
    openapi,
)
from azure_functions_openapi.cli import handle_generate
from azure_functions_openapi.exceptions import (
    OpenAPISpecConfigError,
    UnsupportedRouteTemplateError,
)
from azure_functions_openapi.registry import OpenAPIRegistry

Entry = Callable[..., Any]
ENTRY_POINTS: list[Entry] = [
    generate_openapi_spec,
    generate_openapi_report,
    get_openapi_json,
    get_openapi_yaml,
]
ENTRY_IDS = ["dict", "report", "json", "yaml"]


def _registry_with_unprocessable_entry() -> OpenAPIRegistry:
    registry = OpenAPIRegistry()
    registry.set("broken", {"route": "broken", "parameters": 123})
    return registry


@pytest.mark.parametrize("entry", ENTRY_POINTS, ids=ENTRY_IDS)
def test_unsupported_openapi_version_raises_unwrapped_config_error(
    entry: Entry, caplog: pytest.LogCaptureFixture
) -> None:
    # Given: an unsupported OpenAPI version.
    with caplog.at_level(logging.DEBUG, logger="azure_functions_openapi"):
        # When: any entry point generates.
        with pytest.raises(OpenAPISpecConfigError, match="Unsupported OpenAPI version") as info:
            entry(openapi_version="9.9", registry=OpenAPIRegistry())

    # Then: the config error is a ValueError, carries no wrapping cause and logs nothing.
    assert isinstance(info.value, ValueError)
    assert info.value.__cause__ is None
    assert [r for r in caplog.records if r.levelno >= logging.ERROR] == []


@pytest.mark.parametrize("entry", ENTRY_POINTS, ids=ENTRY_IDS)
def test_non_strict_generation_skips_unprocessable_entry_and_logs_once(
    entry: Entry, caplog: pytest.LogCaptureFixture
) -> None:
    # Given: a registry entry that cannot be processed.
    with caplog.at_level(logging.ERROR, logger="azure_functions_openapi"):
        # When: generating without strict mode.
        entry(registry=_registry_with_unprocessable_entry())

    # Then: generation succeeds and the failure is logged exactly once.
    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert [r.getMessage() for r in errors] == ["Failed to process function broken"]


@pytest.mark.parametrize(
    ("entry", "expected_type", "has_cause"),
    [
        (generate_openapi_spec, TypeError, False),
        (generate_openapi_report, TypeError, False),
        (get_openapi_json, RuntimeError, True),
        (get_openapi_yaml, RuntimeError, True),
    ],
    ids=ENTRY_IDS,
)
def test_strict_generation_surfaces_entry_failure_per_entry_point(
    entry: Entry,
    expected_type: type[Exception],
    has_cause: bool,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Given: a strict run over an unprocessable entry.
    with caplog.at_level(logging.ERROR, logger="azure_functions_openapi"):
        # When/Then: dict/report re-raise the original error; JSON/YAML wrap it
        # in RuntimeError with the original as cause.
        with pytest.raises(expected_type) as info:
            entry(strict=True, registry=_registry_with_unprocessable_entry())

    assert isinstance(info.value.__cause__, TypeError) is has_cause
    assert not isinstance(info.value, OpenAPISpecConfigError)
    # And: the failure is reported once.
    errors = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert errors == ["Failed to process function broken (strict mode)"]


@pytest.mark.parametrize(
    ("decorator_kwargs", "expected_type"),
    [
        ({"parameters": "not-a-list"}, ValueError),
        ({"route": "/a/{x:guid}", "method": "get"}, UnsupportedRouteTemplateError),
    ],
    ids=["invalid-input", "unsupported-route"],
)
def test_decorator_registration_failure_propagates_original_and_logs_once(
    decorator_kwargs: dict[str, Any],
    expected_type: type[Exception],
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Given: invalid decorator arguments.
    def handler() -> None: ...

    with caplog.at_level(logging.ERROR, logger="azure_functions_openapi"):
        # When: decorating.
        with pytest.raises(expected_type) as info:
            openapi(**decorator_kwargs)(handler)

    # Then: the original exception type propagates unwrapped (ValueError contract)
    # and the failure is logged exactly once.
    assert isinstance(info.value, ValueError)
    assert info.value.__cause__ is None
    errors = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(errors) == 1
    assert errors[0].startswith("Failed to register OpenAPI metadata for ")


def test_decorator_config_error_is_logged_once_and_reraised(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Given: an ambiguous multi-method route without an explicit method.
    app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

    with caplog.at_level(logging.ERROR, logger="azure_functions_openapi"):
        # When/Then: the config error propagates unchanged.
        with pytest.raises(OpenAPISpecConfigError, match="multiple methods") as info:

            @openapi(summary="Ambiguous")
            @app.route(route="matrix-items", methods=["GET", "POST"])
            def items(req: func.HttpRequest) -> func.HttpResponse:
                return func.HttpResponse("OK")

    assert info.value.__cause__ is None
    errors = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(errors) == 1


def test_cli_reports_config_error_without_generic_prefix(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Given: generation fails with a configuration error.
    args = mock.Mock(
        title="API",
        version="1.0.0",
        format="json",
        output=None,
        pretty=False,
        openapi_version="3.0",
        app=None,
        fail_on_empty_paths=False,
    )
    with mock.patch(
        "azure_functions_openapi.cli.generate_openapi_report",
        side_effect=OpenAPISpecConfigError("bad config"),
    ):
        # When: the CLI handles the generate command.
        result = handle_generate(args)

    # Then: exit code 1 and the message uses the "Error:" prefix on stderr.
    assert result == 1
    assert capsys.readouterr().err == "Error: bad config\n"

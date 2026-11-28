from collections.abc import Iterator
import importlib
import json
from pathlib import Path
import subprocess
import sys

import pytest
import yaml

from azure_functions_openapi import clear_openapi_registry, get_openapi_json
from azure_functions_openapi.cli import main

APP_SOURCE = """import azure.functions as func
from azure_functions_openapi import openapi
app = func.FunctionApp()
other = func.FunctionApp()
@app.route(route='widgets', methods=['GET'])
@openapi(responses={200: {'description': 'OK', 'content': {'application/json': {
    'schema': {'type': 'object', 'properties': {'id': {'type': 'string'}}}
}}}})
def widgets(req): ...
@other.route(route='unrelated', methods=['GET'])
@openapi()
def unrelated(req): ...
"""

SETTINGS = """[tool.azure-functions-openapi]
app = "settings_app:app"
title = "Configured API"
version = "2.4.0"
description = "Project description"
route_prefix = "/v2"
hoist_flat_schemas = true
isolate_app = true
servers = [{url = "https://api.example.com", description = "Production"}]
contact = {name = "Support", email = "support@example.com"}
license = {name = "MIT", url = "https://example.com/license"}
security_schemes = {BearerAuth = {type = "http", scheme = "bearer"}}
external_docs = {url = "https://example.com/docs"}
tags = [{name = "Widgets", description = "Widget operations"}]
"""


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.delenv("AzureFunctionsJobHost__extensions__http__routePrefix", raising=False)
    monkeypatch.delitem(sys.modules, "settings_app", raising=False)
    clear_openapi_registry()
    (tmp_path / "settings_app.py").write_text(APP_SOURCE, encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(SETTINGS, encoding="utf-8")
    yield tmp_path
    sys.modules.pop("settings_app", None)
    clear_openapi_registry()


@pytest.mark.parametrize("output_format", ["json", "yaml"])
@pytest.mark.parametrize("pretty", [False, True])
def test_configured_console_output_matches_python_api(
    project: Path, output_format: str, pretty: bool
) -> None:
    result = subprocess.run(
        [
            "azure-functions-openapi",
            "generate",
            "--config",
            "pyproject.toml",
            "--format",
            output_format,
            "--pretty" if pretty else "--no-pretty",
        ],
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )
    app = importlib.import_module("settings_app").app
    expected = json.loads(
        get_openapi_json(
            title="Configured API",
            version="2.4.0",
            description="Project description",
            route_prefix="/v2",
            app=app,
            hoist_flat_schemas=True,
            servers=[{"url": "https://api.example.com", "description": "Production"}],
            contact={"name": "Support", "email": "support@example.com"},
            license={"name": "MIT", "url": "https://example.com/license"},
            security_schemes={"BearerAuth": {"type": "http", "scheme": "bearer"}},
            external_docs={"url": "https://example.com/docs"},
            tags=[{"name": "Widgets", "description": "Widget operations"}],
        )
    )
    assert result.returncode == 0, result.stderr
    actual = json.loads(result.stdout) if output_format == "json" else yaml.safe_load(result.stdout)
    assert actual == expected
    assert "/v2/unrelated" not in actual["paths"]
    if output_format == "json":
        assert ("\n  " in result.stdout) == pretty
        assert ": " in result.stdout


def test_explicit_flags_override_settings_including_defaults_and_empty_strings(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (project / "pyproject.toml").write_text(
        SETTINGS + 'pretty = true\nstrict = true\noutput = "configured.json"\nformat = "yaml"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "azure-functions-openapi",
            "generate",
            "--config",
            "pyproject.toml",
            "--title",
            "API",
            "--version",
            "1.0.0",
            "--description",
            "",
            "--route-prefix",
            "",
            "--format",
            "json",
            "--output",
            "",
            "--no-pretty",
            "--no-strict",
            "--no-hoist-flat-schemas",
            "--openapi-version",
            "3.0",
        ],
    )
    code = main()
    output = capsys.readouterr().out
    spec = json.loads(output)
    assert code == 0
    assert spec["info"] == {
        "title": "API",
        "version": "1.0.0",
        "description": "",
        "contact": {"name": "Support", "email": "support@example.com"},
        "license": {"name": "MIT", "url": "https://example.com/license"},
    }
    assert spec["openapi"] == "3.0.0"
    assert set(spec["paths"]) == {"/widgets"}
    assert "schemas" not in spec["components"] or not spec["components"]["schemas"]
    assert "\n  " not in output
    assert not (project / "configured.json").exists()


@pytest.mark.parametrize(
    "settings",
    [
        "invalid = [",
        "[tool.other]\ntitle = 'Wrong table'",
        "tool = 42",
        "[tool.azure-functions-openapi]\nunknown = true",
        "[tool.azure-functions-openapi]\npretty = 'false'",
        "[tool.azure-functions-openapi]\nopenapi_version = '4.0'",
        "[tool.azure-functions-openapi]\nformat = 'xml'",
        "[tool.azure-functions-openapi]\nservers = ['https://example.com']",
        "[tool.azure-functions-openapi]\ncontact = 'Support'",
        "[tool.azure-functions-openapi]\nsecurity_schemes = {BearerAuth = 'bearer'}",
        "[tool.azure-functions-openapi]\ntitle = 12",
        "[tool.azure-functions-openapi]\nservers = [{url = 1979-05-27}]",
    ],
)
@pytest.mark.parametrize("existing", [False, True])
def test_invalid_settings_fail_before_import_or_output(
    project: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    settings: str,
    existing: bool,
) -> None:
    (project / "pyproject.toml").write_text(settings, encoding="utf-8")
    output = project / "openapi.json"
    if existing:
        output.write_text("trusted artifact", encoding="utf-8")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "azure-functions-openapi",
            "generate",
            "--config",
            "pyproject.toml",
            "--app",
            "settings_app:app",
            "--output",
            str(output),
        ],
    )
    code = main()
    captured = capsys.readouterr()
    assert code == 1
    assert "pyproject.toml" in captured.err
    assert captured.out == ""
    assert "settings_app" not in sys.modules
    assert (
        output.read_text(encoding="utf-8") == "trusted artifact"
        if existing
        else not output.exists()
    )


@pytest.mark.parametrize("path", ["missing.toml", "."])
def test_unreadable_settings_fail(project: Path, path: str) -> None:
    result = subprocess.run(
        ["azure-functions-openapi", "generate", "--config", path, "--output", "openapi.json"],
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert not (project / "openapi.json").exists()


@pytest.mark.parametrize(
    "app", [None, "settings_app", "settings_app:missing", "settings_app:other_bad"]
)
def test_configured_isolation_fails_closed(project: Path, app: str | None) -> None:
    config = '[tool.azure-functions-openapi]\nisolate_app = true\noutput = "openapi.json"\n'
    if app is not None:
        config += f'app = "{app}"\n'
    (project / "pyproject.toml").write_text(config, encoding="utf-8")
    result = subprocess.run(
        ["azure-functions-openapi", "generate", "--config", "pyproject.toml"],
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert not (project / "openapi.json").exists()


def test_settings_are_not_discovered_implicitly(project: Path) -> None:
    result = subprocess.run(
        ["azure-functions-openapi", "generate"],
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert json.loads(result.stdout)["info"]["title"] == "API"


def test_report_jobs_settings_example_generates_nonempty_spec(tmp_path: Path) -> None:
    source = Path(__file__).resolve().parents[1] / "examples" / "report_jobs"
    result = subprocess.run(
        ["azure-functions-openapi", "generate", "--config", str(source / "openapi.toml")],
        cwd=source,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    spec = json.loads(result.stdout)
    assert spec["paths"]
    assert spec["servers"] == [{"url": "https://api.example.com"}]
    assert spec["info"]["contact"] == {"name": "API Support"}

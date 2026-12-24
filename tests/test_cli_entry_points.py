import json
from pathlib import Path
import subprocess
import sys

import pytest

from azure_functions_openapi import __version__
from azure_functions_openapi.cli import main


@pytest.mark.parametrize("flag", ["-V", "--version"])
def test_tool_version_flag(flag: str, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main([flag])
    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip().endswith(__version__)


@pytest.mark.parametrize("option", ["--api-version", "--version"])
def test_api_version_option_sets_info_version(option: str, tmp_path: Path) -> None:
    output = tmp_path / "openapi.json"
    assert main(["generate", option, "9.9.9", "-o", str(output)]) == 0
    assert json.loads(output.read_text(encoding="utf-8"))["info"]["version"] == "9.9.9"


def test_module_invocation(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "azure_functions_openapi", "--version"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert result.stdout.strip() == f"azure-functions-openapi {__version__}"


def test_no_arguments_prints_help(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 1
    assert "generate" in capsys.readouterr().out

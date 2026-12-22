from __future__ import annotations

import os
from pathlib import Path
import stat
from unittest import mock

import pytest

from azure_functions_openapi._atomic import write_text_atomic


@pytest.mark.parametrize("failure_point", ["fsync", "replace"])
def test_write_failure_preserves_output_and_removes_temp_file(
    tmp_path: Path, failure_point: str
) -> None:
    output_path = tmp_path / "openapi.json"
    output_path.write_text("trusted specification", encoding="utf-8")

    with mock.patch(f"os.{failure_point}", side_effect=OSError("disk full")):
        with pytest.raises(OSError, match="disk full"):
            write_text_atomic(output_path, "replacement specification")

    assert output_path.read_text(encoding="utf-8") == "trusted specification"
    assert list(tmp_path.glob(f".{output_path.name}.*")) == []


def test_write_preserves_existing_output_mode(tmp_path: Path) -> None:
    output_path = tmp_path / "openapi.json"
    output_path.write_text("stale specification", encoding="utf-8")
    output_path.chmod(0o640)

    write_text_atomic(output_path, "replacement specification")

    assert stat.S_IMODE(output_path.stat().st_mode) == 0o640


def test_new_output_uses_process_default_mode(tmp_path: Path) -> None:
    output_path = tmp_path / "openapi.json"
    previous_umask = os.umask(0o027)

    try:
        write_text_atomic(output_path, "new specification")
    finally:
        os.umask(previous_umask)

    assert stat.S_IMODE(output_path.stat().st_mode) == 0o640


def test_overwrite_works_without_fchmod(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Windows has no ``os.fchmod``; overwriting must still replace the file."""
    output_path = tmp_path / "openapi.json"
    output_path.write_text("stale specification", encoding="utf-8")
    monkeypatch.delattr(os, "fchmod", raising=False)

    write_text_atomic(output_path, "replacement specification")

    assert output_path.read_text(encoding="utf-8") == "replacement specification"
    assert list(tmp_path.glob(f".{output_path.name}.*")) == []

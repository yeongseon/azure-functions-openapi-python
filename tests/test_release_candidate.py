from __future__ import annotations

import hashlib
import http.client
import json
from pathlib import Path
import time
from types import SimpleNamespace

import pytest
import yaml

from tools import release_candidate as candidate
from tools.release_audit import AuditError, Client, Config, LiveSources
from tools.release_notes import GitHubApi

ROOT = Path(__file__).resolve().parents[1]
SHA = "a" * 40


@pytest.fixture
def publication(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    dist = tmp_path / "dist"
    dist.mkdir()
    files = []
    for name in (
        "azure_functions_openapi-1.2.3-py3-none-any.whl",
        "azure_functions_openapi-1.2.3.tar.gz",
    ):
        (dist / name).write_bytes(name.encode())
        files.append(
            {
                "filename": name,
                "yanked": False,
                "digests": {"sha256": hashlib.sha256(name.encode()).hexdigest()},
                "url": f"https://files.pythonhosted.org/{name}",
            }
        )
    release = {
        "id": 7,
        "tag_name": "v1.2.3",
        "prerelease": True,
        "draft": False,
        "body": "#972 upgrade notes and contributor credits",
    }
    event = {
        "repository": {"full_name": "acme/pkg"},
        "workflow_run": {
            "head_repository": {"full_name": "acme/pkg"},
            "path": ".github/workflows/publish-pypi.yml",
            "event": "push",
            "status": "completed",
            "conclusion": "success",
            "head_sha": SHA,
        },
    }
    state = SimpleNamespace(
        dist=dist,
        files=files,
        release=release,
        event=event,
        event_path=tmp_path / "event.json",
        patches=[],
        sha=SHA,
    )
    state.event_path.write_text(json.dumps(event))
    monkeypatch.setattr(Config, "load", lambda: SimpleNamespace(repo="acme/pkg", package="pkg"))
    monkeypatch.setattr(Client, "json", lambda *a, **kw: {"urls": files})
    monkeypatch.setattr(
        candidate,
        "served_digest",
        lambda url: hashlib.sha256(url.rsplit("/", 1)[1].encode()).hexdigest(),
    )
    monkeypatch.setattr(GitHubApi, "_all_releases", lambda self: [release])

    def patch(self: GitHubApi, method: str, path: str, payload: dict[str, str | bool]) -> None:
        state.patches.append((method, path, payload))
        release.update(payload)

    monkeypatch.setattr(GitHubApi, "_request", patch)
    monkeypatch.setattr(LiveSources, "tag", lambda *a: SimpleNamespace(commit=state.sha))
    monkeypatch.setattr(candidate, "check_tag", lambda *a: [])
    monkeypatch.setattr(
        Client,
        "text",
        lambda *a: 'python3 -m tools.release_candidate check-files "$RELEASE_TAG"',
    )
    return state


def test_success_verifies_original_files_before_promoting(publication: SimpleNamespace) -> None:
    candidate.check_files("v1.2.3", publication.dist, 0)
    candidate.promote(publication.event_path)
    assert publication.patches == [
        ("PATCH", "/repos/acme/pkg/releases/7", {"prerelease": False, "make_latest": "legacy"})
    ]
    assert publication.release["body"] == "#972 upgrade notes and contributor credits"


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "skipped"])
def test_failed_gate_or_upload_never_promotes(
    publication: SimpleNamespace, conclusion: str
) -> None:
    publication.event["workflow_run"]["conclusion"] = conclusion
    publication.event_path.write_text(json.dumps(publication.event))
    with pytest.raises(AuditError):
        candidate.promote(publication.event_path)
    assert publication.release["prerelease"] is True
    assert publication.patches == []


def test_same_tag_dispatch_recovery_promotes_original_sha(publication: SimpleNamespace) -> None:
    publication.event["workflow_run"]["event"] = "workflow_dispatch"
    publication.event_path.write_text(json.dumps(publication.event))
    candidate.check_files("v1.2.3", publication.dist, 0)
    candidate.promote(publication.event_path)
    assert publication.release["prerelease"] is False
    assert publication.sha == SHA


@pytest.mark.parametrize("failure", ["missing", "extra", "digest", "yanked", "bytes"])
def test_unverified_pypi_files_fail_closed(
    publication: SimpleNamespace, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    if failure == "missing":
        publication.files.pop()
    elif failure == "extra":
        publication.files.append({"filename": "other.whl"})
    elif failure == "digest":
        publication.files[0]["digests"]["sha256"] = "b" * 64
    elif failure == "yanked":
        publication.files[0]["yanked"] = True
    else:
        monkeypatch.setattr(candidate, "served_digest", lambda url: "b" * 64)
    with pytest.raises(AuditError):
        candidate.check_files("v1.2.3", publication.dist, 0)
    assert publication.patches == []


def test_missing_version_waits_then_verifies(
    publication: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    responses = iter([None, {"urls": publication.files}])
    monkeypatch.setattr(Client, "json", lambda *a, **kw: next(responses))
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    candidate.check_files("v1.2.3", publication.dist, 1)


@pytest.mark.parametrize("tag", ["main", "v1.2.3-rc.1"])
def test_branch_or_prerelease_version_is_not_a_candidate(
    publication: SimpleNamespace, tag: str
) -> None:
    with pytest.raises(AuditError):
        candidate.check_files(tag, publication.dist, 0)


def test_missing_local_sdist_fails(publication: SimpleNamespace) -> None:
    next(publication.dist.glob("*.tar.gz")).unlink()
    with pytest.raises(AuditError):
        candidate.check_files("v1.2.3", publication.dist, 0)


@pytest.mark.parametrize(
    "field,value",
    [
        ("path", ".github/workflows/ci-test.yml"),
        ("event", "pull_request"),
        ("head_sha", "invalid"),
        ("status", "in_progress"),
    ],
)
def test_other_workflow_or_invalid_run_cannot_promote(
    publication: SimpleNamespace, field: str, value: str
) -> None:
    publication.event["workflow_run"][field] = value
    publication.event_path.write_text(json.dumps(publication.event))
    with pytest.raises(AuditError):
        candidate.promote(publication.event_path)
    assert publication.patches == []


def test_fork_run_cannot_promote(publication: SimpleNamespace) -> None:
    publication.event["workflow_run"]["head_repository"]["full_name"] = "fork/pkg"
    publication.event_path.write_text(json.dumps(publication.event))
    with pytest.raises(AuditError):
        candidate.promote(publication.event_path)
    assert publication.patches == []


def test_different_tag_sha_is_not_promoted(publication: SimpleNamespace) -> None:
    publication.sha = "b" * 40
    candidate.promote(publication.event_path)
    assert publication.patches == []


def test_promotion_is_idempotent(publication: SimpleNamespace) -> None:
    publication.release["prerelease"] = False
    candidate.promote(publication.event_path)
    assert publication.patches == []


def test_ambiguous_candidates_fail(
    publication: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        GitHubApi,
        "_all_releases",
        lambda self: [publication.release, dict(publication.release, id=8)],
    )
    with pytest.raises(AuditError):
        candidate.promote(publication.event_path)


def test_unsound_tag_fails(publication: SimpleNamespace, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(candidate, "check_tag", lambda *a: ["not on main"])
    with pytest.raises(AuditError):
        candidate.promote(publication.event_path)
    assert publication.patches == []


def test_old_publish_contract_cannot_promote(
    publication: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Client, "text", lambda *a: "old workflow")
    with pytest.raises(AuditError):
        candidate.promote(publication.event_path)


def test_yanked_publication_cannot_promote(publication: SimpleNamespace) -> None:
    publication.files[0]["yanked"] = True
    with pytest.raises(AuditError):
        candidate.promote(publication.event_path)


@pytest.mark.parametrize("url", ["http://files.pythonhosted.org/file", "https://evil.example/file"])
def test_download_rejects_other_origins(url: str) -> None:
    with pytest.raises(AuditError):
        candidate.served_digest(url)


@pytest.mark.parametrize("status,size", [(200, 4), (404, 4), (200, 101 * 1024 * 1024)])
def test_download_hashes_served_bytes_and_bounds_response(
    monkeypatch: pytest.MonkeyPatch, status: int, size: int
) -> None:
    from io import BytesIO

    class Response(BytesIO):
        def __init__(self) -> None:
            super().__init__(b"data")
            self.status = status

        def read(self, count: int | None = -1) -> bytes:
            if size > 100 * 1024 * 1024:
                return b"x" * (count or 0)
            return super().read(count)

    response = Response()
    connection = SimpleNamespace(
        request=lambda *a: None, getresponse=lambda: response, close=lambda: None
    )
    monkeypatch.setattr(http.client, "HTTPSConnection", lambda *a, **kw: connection)
    if status != 200 or size > 100 * 1024 * 1024:
        with pytest.raises(AuditError):
            candidate.served_digest("https://files.pythonhosted.org/file")
    else:
        assert (
            candidate.served_digest("https://files.pythonhosted.org/file")
            == hashlib.sha256(b"data").hexdigest()
        )


def test_cli_reports_failure_without_promotion(publication: SimpleNamespace) -> None:
    assert candidate.main(["check-files", "main", "--dist", str(publication.dist)]) == 1
    assert publication.patches == []


def test_cli_runs_file_verification(publication: SimpleNamespace) -> None:
    assert candidate.main(["check-files", "v1.2.3", "--dist", str(publication.dist)]) == 0


def test_cli_promotes_from_event(publication: SimpleNamespace) -> None:
    assert candidate.main(["promote", "--event", str(publication.event_path)]) == 0
    assert publication.release["prerelease"] is False


def test_candidate_state_keeps_tag_trigger_and_existing_permissions() -> None:
    config = json.loads((ROOT / "release-please-config.json").read_text())
    release = yaml.safe_load((ROOT / ".github/workflows/release-please.yml").read_text())
    publish = yaml.safe_load((ROOT / ".github/workflows/publish-pypi.yml").read_text())
    assert config["prerelease"] is True
    assert not config.get("draft", False)
    assert publish[True]["push"]["tags"] == ["v*"]
    assert release[True]["workflow_run"] == {
        "workflows": ["Publish to PyPI"],
        "types": ["completed"],
    }
    assert release["permissions"] == {}
    job = release["jobs"]["standardize-release-notes"]
    assert job["permissions"] == {"contents": "write"}
    assert release["jobs"]["release-please"]["if"] == "github.event_name != 'workflow_run'"
    assert publish["jobs"]["verify-pypi"]["permissions"] == {"contents": "read"}
    assert publish["jobs"]["notify-cookbook"]["continue-on-error"] is True
    steps = publish["jobs"]["verify-pypi"]["steps"]
    assert steps[-2]["with"] == {"name": "dist", "path": "dist"}
    assert steps[-1]["run"] == 'python3 -m tools.release_candidate check-files "$RELEASE_TAG"'
    assert job["steps"][0]["with"] == {
        "ref": "${{ github.event.repository.default_branch }}",
        "persist-credentials": False,
    }

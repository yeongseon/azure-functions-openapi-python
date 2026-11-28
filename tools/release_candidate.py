"""Verify candidate bytes on PyPI and promote only a successful tagged publication."""

from __future__ import annotations

import argparse
from contextlib import closing
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import quote, urlsplit

from tools.release_audit import AuditError, Client, Config, LiveSources, check_tag
from tools.release_notes import GitHubApi, GitHubError


def served_digest(url: str) -> str:
    target = urlsplit(url)
    if target.scheme != "https" or target.netloc != "files.pythonhosted.org":
        raise AuditError("unexpected PyPI file origin")
    digest = hashlib.sha256()
    with closing(http.client.HTTPSConnection(target.netloc, timeout=30)) as connection:
        connection.request("GET", target.path)
        with connection.getresponse() as response:
            if response.status != 200:
                raise AuditError(f"PyPI file returned HTTP {response.status}")
            size = 0
            while chunk := response.read(1024 * 1024):
                size += len(chunk)
                if size > 100 * 1024 * 1024:
                    raise AuditError("PyPI file exceeds the candidate size limit")
                digest.update(chunk)
    return digest.hexdigest()


def check_files(tag: str, directory: Path, wait_minutes: float) -> None:
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise AuditError("expected a stable vX.Y.Z candidate tag")
    paths = sorted(directory.iterdir())
    if (
        len(paths) != 2
        or sum(p.suffix == ".whl" for p in paths) != 1
        or sum(p.name.endswith(".tar.gz") for p in paths) != 1
    ):
        raise AuditError("candidate must contain exactly one wheel and one sdist")
    expected = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    cfg = Config.load()
    client = Client("pypi.org")
    deadline = time.monotonic() + wait_minutes * 60
    while True:
        data = client.json(f"/pypi/{quote(cfg.package, safe='')}/{tag[1:]}/json", optional=True)
        if data is not None:
            files = data["urls"]
            if {f["filename"] for f in files} == expected.keys():
                for record in files:
                    digest = expected[record["filename"]]
                    if record["yanked"] or record["digests"]["sha256"] != digest:
                        raise AuditError("PyPI metadata does not match the tested candidate")
                    if served_digest(record["url"]) != digest:
                        raise AuditError("PyPI serves different bytes from the tested candidate")
                print(f"{tag}: PyPI serves the tested wheel and sdist (SHA-256 verified)")
                return
        if time.monotonic() >= deadline:
            raise AuditError("PyPI does not serve the complete candidate file set")
        time.sleep(min(30, max(0, deadline - time.monotonic())))


def promote(event_path: Path) -> None:
    event = json.loads(event_path.read_text(encoding="utf-8"))
    cfg = Config.load()
    run = event["workflow_run"]
    if (
        event["repository"]["full_name"] != cfg.repo
        or run["head_repository"]["full_name"] != cfg.repo
        or run["path"] != ".github/workflows/publish-pypi.yml"
        or run["event"] not in {"push", "workflow_dispatch"}
        or run["status"] != "completed"
        or run["conclusion"] != "success"
        or not re.fullmatch(r"[0-9a-f]{40}", run["head_sha"])
    ):
        raise AuditError("not a successful publication run from this repository")
    gh = GitHubApi(cfg.repo)
    sources = LiveSources(cfg, os.environ.get("GH_TOKEN", ""))
    matches = []
    for release in gh._all_releases():
        tag = release["tag_name"]
        if (
            release["draft"]
            or not release["prerelease"]
            or not re.fullmatch(r"v\d+\.\d+\.\d+", tag)
        ):
            continue
        fact = sources.tag(tag)
        if fact is not None and fact.commit == run["head_sha"]:
            matches.append(release)
    if not matches:
        print("No candidate release matches this publication SHA; nothing to promote")
        return
    if len(matches) != 1:
        raise AuditError("publication SHA matches multiple candidate releases")
    release = matches[0]
    tag = release["tag_name"]
    problems = check_tag(tag, cfg, sources)
    if problems:
        raise AuditError("; ".join(problems))
    # Old successful runs are not evidence for the new byte-verification contract.
    workflow = sources._github.text(
        f"/repos/{cfg.repo}/contents/.github/workflows/publish-pypi.yml?ref={run['head_sha']}"
    )
    if workflow is None or 'tools.release_candidate check-files "$RELEASE_TAG"' not in workflow:
        raise AuditError("publication run predates candidate file verification")
    data = Client("pypi.org").json(f"/pypi/{quote(cfg.package, safe='')}/{tag[1:]}/json")
    if len(data["urls"]) != 2 or any(f["yanked"] for f in data["urls"]):
        raise AuditError("candidate files are no longer available on PyPI")
    # Preserve #972's notes and credits verbatim; only the GitHub candidate flag changes.
    gh._request(
        "PATCH",
        f"/repos/{cfg.repo}/releases/{release['id']}",
        {"prerelease": False, "make_latest": "legacy"},
    )
    print(f"{tag}: promoted after verified PyPI publication at {run['head_sha']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    files = commands.add_parser("check-files")
    files.add_argument("tag")
    files.add_argument("--dist", type=Path, default=Path("dist"))
    files.add_argument("--wait-minutes", type=float, default=10)
    promotion = commands.add_parser("promote")
    promotion.add_argument(
        "--event", type=Path, default=Path(os.environ.get("GITHUB_EVENT_PATH", "event.json"))
    )
    args = parser.parse_args(argv)
    try:
        if args.command == "check-files":
            check_files(args.tag, args.dist, args.wait_minutes)
        else:
            promote(args.event)
        return 0
    except (
        AuditError,
        GitHubError,
        OSError,
        ValueError,
        KeyError,
        TypeError,
        http.client.HTTPException,
    ) as error:
        print(f"candidate verification failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

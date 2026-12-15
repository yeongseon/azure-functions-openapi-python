# Contributing Guide

We welcome contributions to the `azure-functions-openapi` project.


## Contributor-reserved issues

Issues labeled `good first issue` or `help wanted`, and issues assigned to or actively claimed by an external contributor, are **reserved for outside human-led contributors** (including code prepared with AI tools under a contributor's direction and review).

- You may start an **unclaimed** issue and submit a PR without advance maintainer approval or GitHub Assignee permission. First check the issue, Assignees, discussion and open PRs. A comment expressing interest is encouraged but optional; coordinate rather than duplicate someone else's work.
- The owner, maintainer-operated coding agents, and automated backlog-clearing jobs must not take these issues away, implement competing solutions, silently change their labels/scope or close them. A generic instruction to clear the backlog is **not** an exception.
- Maintainers are available to answer questions, confirm assignments, run protected verification, review and merge contributor PRs. They may change a reservation only through a **documented, issue-specific decision**, after coordinating any active contributor handoff; claims are not automatically expired.
- See [AGENTS.md — Contributor-reserved issues](AGENTS.md#contributor-reserved-issues) for the full owner/agent workflow. Required CI, review and release rules remain unchanged.

## Branch Strategy

Use GitHub Flow and branch from `main`.

Recommended branch prefixes:

- `feat/` for new features
- `fix/` for bug fixes
- `docs/` for documentation-only changes
- `chore/` for tooling and maintenance
- `ci/` for workflow updates

## PR review outcomes

Use the same decision labels for every PR, whether human-authored or AI-assisted:

- **`APPROVE`** a reviewed, non-blocking change; optional suggestions can accompany approval instead of delaying it.
- **`REQUEST_CHANGES`** for an actionable must-fix defect, with the affected code and required correction clearly identified.
- **`COMMENT`** when asking a question or when a review is not yet decisive. The author cannot approve their own PR; never imply an AI review is an independent human approval.
- Code approval and GitHub Actions **run approval** are separate. `action_required`, pending, failed or stale required CI checks do not permit merge, even if a code review is approved. Confirm final-head CI, resolved blocking findings, applicable independent/security/integration requirements and the maintainer's merge decision before merging.

See [AGENTS.md — PR review outcomes](AGENTS.md#pr-review-outcomes-common-decision-rules). Existing repository-specific branch, release, security and required-review safeguards continue to apply.

## Pull Request Review and Merge Policy

Apply identical acceptance criteria regardless of whether changes were
written by a person or with OpenCode, Codex, Claude Code, ChatGPT,
Copilot or another tool. No specific AI review stage is required.

- Create a focused PR linked to the relevant issue, with tests, affected
  docs, and clear reporting of local checks not run.
- Use **required GitHub CI status checks at the final PR head** as the
  authoritative validation outcome. Run `make check-all` locally when
  practical, but local execution is a recommendation rather than a separate
  merge requirement. GitHub CI does not imply a particular runner type.
- Review behavior, tests, compatibility, security and maintainability.
  Oracle and other AI review outputs are optional advisory context.
- Resolve or disposition blocking findings, respect existing coverage,
  Azure integration and release protection, and have the responsible
  maintainer make the final merge decision. Security/CI permission and
  release/publishing changes require explicit independent scrutiny.

## Development Workflow

1. Create a branch from `main`.
   ```bash
   git checkout main
   git pull origin main
   git checkout -b feat/your-feature-name
   ```
2. Write code and tests.
3. Run the local quality gate when practical; required GitHub CI is authoritative.
   ```bash
   make check-all
   ```
4. Push and create a pull request.
   ```bash
   git push origin feat/your-feature-name
   ```

## Local development quickstart

The package supports Python `>=3.11,<3.15` (currently Python 3.11 through 3.14).
The default Hatch development environment is intentionally provisioned with
Python 3.11, so `make install` may download or select Python 3.11 even when
your machine's default interpreter is newer. From the repository root, run:

```bash
make install
```

This creates the repository's `.venv` when needed, installs Hatch, creates the
Hatch environment, and installs the development dependencies. No Azure account
or deployed Function App is required for the standard local checks.

[uv](https://docs.astral.sh/uv/getting-started/installation/) must be on your
`PATH` for the first `make install` (and for `make bootstrap` and `make install-ci`):
the Makefile uses it to create `.venv`, install Hatch and install the development
extra. Hatch keeps managing the environment, scripts and builds, and uses uv to
install into its own environments (`installer = "uv"`).

The Makefile needs POSIX `make` and a POSIX shell, so use Linux, macOS or WSL 2
(clone inside the Linux filesystem). Native PowerShell normally has no `make`;
use the repository-local `.venv` and Hatch executable to run the scripts directly,
for example `.venv\Scripts\hatch.exe run test` and `.venv\Scripts\hatch.exe run style`
(see [Development Guide](docs/development.md#windows-native-powershell)). The full
lint/typecheck and Makefile-dependent targets still need WSL 2. That route
has not been exercised on Windows for this repository.

Run the same checks used by the project locally:

```bash
make test
make lint
make typecheck
make build
```

The default test command excludes real-Azure end-to-end tests. Those tests need
an `E2E_BASE_URL`; use `make e2e-azure` only when that environment is available.

## Project Commands

```bash
make format      # Format code with ruff
make lint        # Lint and type check (ruff + mypy)
make typecheck   # Type check with mypy
make test        # Run tests
make cov         # Run tests with coverage
make perf        # Check spec-generation performance budgets
make check       # Static gate: lint (format + mypy once) + Bandit + workflow lints
make check-all   # Offline gate: check + test, each gate exactly once
make integration # Real Functions host + Azurite smoke, using free ports
make docs        # Strict documentation build, matching CI
make wheel-smoke # Build and test an installed wheel outside the checkout
make verify      # Full local gate: check + test + integration + docs + wheel-smoke
```

`make verify` runs these lanes in order and stops on the first failure, even with
parallel make enabled. `make check-all` retains its offline scope; it does not
start services or build docs. Install dependencies before running offline checks.
For integration prerequisites and the one-time smoke venv setup, see the
[Development Guide](docs/development.md#local-smoke-prerequisites).

Before opening a PR, run `ruff format --check <changed-python-files>` (or
`ruff format <changed-python-files>` to fix them). `make format-check` checks
`src` and `tests` without changing files. CI checks those same trees and also
reports formatting failures on changed Python files in a dedicated step.

## GitHub Actions Pinning

All external `uses:` references in `.github/workflows/` MUST pin to a
full 40-character commit SHA with a trailing comment documenting the
released version or channel. Example:

```yaml
- uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6
```

This applies to first-party (`actions/*`, `github/*`, `azure/*`) and
third-party Actions alike.

**Rationale.** Mutable tags (including immutable-looking version tags
like `@v6.0.1`) can be retroactively moved by an attacker who gains
write access to the upstream repository. The
[`tj-actions/changed-files` compromise (CVE-2025-30066, March 2025)](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3)
demonstrated this exact failure mode: ~23,000 repositories had their CI
secrets exfiltrated, and only workflows that pinned to a commit SHA were
safe. GitHub's own guidance now identifies SHA pinning as
[the only way to use an Action as an immutable release](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions#using-third-party-actions),
and OpenSSF Scorecard's
[`Pinned-Dependencies` check](https://github.com/ossf/scorecard/blob/main/docs/checks.md#pinned-dependencies)
flags anything weaker as Medium-risk.

Dependabot updates SHA-pinned references on the configured schedule and
keeps the trailing version comment in sync, so the human-readable
context never drifts from the pinned commit.

**Approved exceptions.** The following mutable refs are the only ones
permitted in this repository and are flagged with an inline comment at
the call site:

- `pypa/gh-action-pypi-publish@release/v1` — PyPA-maintained stable
  release channel; this pinning style is explicitly recommended upstream.
- Local composite actions (`uses: ./...`) — versioned with the repo.

When adding a new external Action, resolve the SHA with
`git ls-remote <repo-url> 'refs/tags/<tag>^{}'`. The trailing `^{}`
**dereferences** the ref to its target commit; without it, an
*annotated* tag returns the tag-object SHA instead of the commit SHA,
and the tag-object SHA is **not** a valid `uses:` target.

```bash
# Annotated tag — the two forms return *different* SHAs:
git ls-remote https://github.com/Azure/login 'refs/tags/v3.0.0' 'refs/tags/v3.0.0^{}'
# 93381592...   refs/tags/v3.0.0       <- tag object, do NOT pin to this
# 532459ea...   refs/tags/v3.0.0^{}    <- commit, pin to this one

# Lightweight tag — only the non-deref form returns a row, and it is
# already the commit SHA. Always include the `^{}` form anyway so the
# same command works for both tag types:
git ls-remote https://github.com/actions/setup-python 'refs/tags/v6' 'refs/tags/v6^{}'
```

Single-quote the `refs/...^{}` argument so the `{}` and `^` are not
interpreted by your shell (notably zsh with `EXTENDED_GLOB`).

## Comments and Docstrings

Ruff (`line-length = 100`) and `ruff format` already decide *formatting*. This section is the
contributor-facing policy for *what to write*. Write everything in English and choose the lightest
form that fits:

| Where | Convention |
|---|---|
| Public API (exported from `azure_functions_openapi`, e.g. `@openapi`, `scan_validation_metadata`) | A docstring. Start with a one-line summary, then add parameter, return, or raised-exception contracts **only where they are useful** (non-obvious defaults, opt-in flags, which inputs raise). Keep examples runnable and in line with actual behavior; update them in the same PR as the behavior. |
| Complex internal function (ordering, security boundary, OpenAPI-compatibility workaround) | A short docstring or a `#` comment stating **why** it exists and which invariant it protects. Link the issue (`#123`) when the reason is a past defect. |
| Small, obvious function or private helper | No docstring. A clear name and type hints are the documentation. |
| Inline `#` comment | Explain **why**: security, OpenAPI compatibility, non-obvious ordering, or an intentional exception to a rule. Do not restate **what** the next line does. Delete or fix a comment when the code it describes changes. |
| Tests | A descriptive `test_...` name is the default. Add a one-line comment only for a surprising invariant or a regression's cause (e.g. which issue it guards). No Given/When/Then boilerplate, and no comment-count quotas. |
| Test fixtures and shared helpers | A one-line docstring when the fixture's contract is not obvious from its name (what it yields, what it isolates). |

Do not add docstrings to every private function and do not reformat existing files only to apply
this policy; touch a comment when you touch the code it describes.

Docstring lint (pydocstyle `D` rules) is deliberately **not** enabled. Measured against `src/` with
Ruff's `D` rules and no convention, 124 existing violations would be reported (12 for missing
docstrings alone), mostly section-formatting style in existing NumPy-style docstrings. Enabling the
rules would force mass churn without improving accuracy. Revisit only as a targeted rule set with a
baseline, not a blanket `D`.

## Example Coverage Policy

Examples are part of the supported API experience and should stay verified.

- Keep one representative example for the minimal OpenAPI workflow.
- Keep one complex example for multi-endpoint and schema-heavy behavior.
- Add or update smoke tests whenever an example changes.
- Prefer lightweight smoke coverage over infrastructure-heavy end-to-end tests.

## Documentation Propagation Checklist

Documentation is multi-surfaced (English README, translated READMEs, `docs/`,
and generated changelog). When you change a user-facing fact, propagate it
across every surface so the docs do not drift:

- [ ] Update `README.md`. It is the canonical source of truth.
- [ ] Optionally mirror the change into the translations (`README.ko.md`,
      `README.ja.md`, `README.zh-CN.md`). Translations are best-effort and
      community-maintained: updating them is **not** required in the same pull
      request, and translation drift never blocks a merge. Each translated
      README carries a staleness banner pointing back to the English source.
- [ ] Update the matching page under `docs/` (e.g. `docs/cli.md` when CLI
      defaults or flags change).
- [ ] Keep changelog single-sourced: edit the root `CHANGELOG.md` only.
      `docs/changelog.md` includes it via the `--8<-- "CHANGELOG.md"` snippet,
      so never hand-edit `docs/changelog.md`.
- [ ] Run `make docs` (mkdocs build) and confirm it completes without warnings.


## Issue Scope

Follow the [repository-scope rules in AGENTS.md](AGENTS.md#repository-scope)
when opening or editing an issue, including the checks before and after saving.
Explain this repository's problem, evidence, user impact, and completion criteria,
and state why any external project or source is relevant.

## Title Convention

This section is the single source of truth for issue, pull request, and commit titles in this repository. `AGENTS.md`, the pull request template, the issue forms, and the documentation site point here instead of restating the rules.

Issues, pull requests, and the final squash commit on the default branch all use:

```text
type: description
type(scope): description
```

- Write titles in English.
- `type` and `scope` are lowercase. Put exactly one space after the colon.
- `scope` is optional. Add it only when it narrows the area; do not add one just for uniformity.
- `description` states what changes and why, concisely. Start with a lowercase word, but keep the spelling of API names, acronyms, error codes, and proper nouns.
- No trailing period.
- No priority, size, status, or owner markers, and no bracket prefixes such as `[Bug]`, `[Feature]`, or `[WIP]`. Use labels and Draft pull requests instead.
- An issue title may describe the problem; the pull request title describes the change that resolves it. Keep them aligned when they cover the same work, without forcing identical wording when the scope differs.
- Do not put issue numbers in pull request titles. Link issues in the pull request body with `Closes #123` or `Refs #123`.

| type | use for |
|---|---|
| `feat` | a user-facing feature or capability |
| `fix` | a bug fix in product behavior |
| `docs` | documentation only |
| `test` | adding or changing tests |
| `perf` | a performance improvement |
| `refactor` | internal restructuring that keeps external behavior |
| `ci` | CI and automation workflows |
| `build` | build, packaging, and dependency changes |
| `chore` | maintenance that fits none of the above |
| `style` | formatting only, no behavior change |
| `revert` | reverting an earlier change |

A breaking change adds `!` before the colon: `type!: description` or `type(scope)!: description`. Whether a change is breaking, and how it is released, is decided by the Release Process in [AGENTS.md](AGENTS.md), not by the title alone. Release Please reads these titles from the squash commits on `main`: `feat`, `fix`, `perf` and `revert` are treated as user-facing, so they appear in `CHANGELOG.md` and drive the version bump. The remaining types are marked hidden — they neither appear in the changelog nor cut a release, unless the commit carries a breaking change.

Examples:

```text
fix: preserve explicit response descriptions
feat(schema): add a response example
docs(readme): clarify the local setup steps
refactor!: rename the public configuration keys
```

Not accepted: `[Bug] crash on save` (bracket prefix, no type), `Fix: crash on save` (uppercase type), `feature: add export` (type not in the table), `fix: crash on save.` (trailing period), `fix: preserve explicit response descriptions (#503)` (the pull request number belongs in the body).

Pull requests are squash-merged and the pull request title becomes the final commit title. GitHub appends the pull request number by itself, so `fix: preserve explicit response descriptions` lands on `main` as `fix: preserve explicit response descriptions (#503)`. Do not write that number into the title yourself — the check rejects a title ending in `(#123)`, because it would be doubled. Link the issue from the pull request body instead, for example `Closes #503`. The **PR title** check validates the format whenever a pull request is opened, edited, reopened, or updated. Individual commits on a branch are not checked.

Issue titles are not enforced. Anyone can open an issue without knowing this convention; maintainers adjust the title during triage.

### Breaking-change classification

Use `!` in a Conventional Commit/PR title, or a `BREAKING CHANGE:` footer in the **final squash commit**, only when a change makes an existing supported consumer usage incompatible or changes a supported observable contract incompatibly. Base the decision on verified behavior before and after the change, not on size, risk, security motivation, or which tool authored it. Public APIs, required configuration, authentication defaults, supported runtimes, published output formats, and generated application behavior may all be contracts. A security fix can be breaking if it changes a supported calling pattern; a refactor, dependency bump, CI scan, test change, or performance fix is not automatically breaking. When unsure, verify the affected contract before applying the marker. The existing PR-title check validates **syntax**, not compatibility. A squash commit marker influences Release Please; a Markdown `## BREAKING CHANGE` heading in a PR body alone does **not** guarantee that the final commit is marked breaking.

Examples specific to this repository (illustrative; verify the actual contract before classifying):

- **Breaking:** removing an explicitly supported API parameter, or changing a previously guaranteed emitted OpenAPI document format in a way that breaks consumers.
- **Non-breaking:** refactoring internal schema construction, or adding optional examples while preserving existing valid spec output.

## Releases

Merging to `main` does not publish a release.

Release Please keeps an open **Release PR** showing what the next version would
be; merging that PR is what cuts the release, and it is what creates the `v*`
tag that starts the publish workflow. Publishing happens only after the release
verification requirements have been satisfied. Contributors never need to bump a
version or tag anything in an ordinary pull request.

For this primarily solo-maintained project, routine changes are batched into
at most one planned release per week **when meaningful changes are ready**.
A quiet week does not require a release. The maintainer may ship urgent
security, production-regression, or failed-candidate recovery fixes sooner,
with the exceptional reason recorded in the Release PR. The open Release PR
is not automatically merged simply because it exists.

See [the release cadence and recovery procedure](docs/release_process.md#release-cadence)
and `AGENTS.md` for maintainer-only decisions.

## Code of Conduct

Be respectful and inclusive. See our [Code of Conduct](CODE_OF_CONDUCT.md) for details.

---
description: "Generate and export OpenAPI JSON or YAML from decorated Azure Functions handlers with the azure-functions-openapi command line."
---

# CLI Guide

`azure-functions-openapi` ships with a CLI entry point for generating OpenAPI output from decorated handlers.

## Install

```bash
pip install azure-functions-openapi
```

Then verify:

```bash
azure-functions-openapi --help
```

## Command overview

Current command set:

- `generate`: build OpenAPI spec in JSON or YAML

## Tool version and module invocation

`azure-functions-openapi -V` (or `--version`) before a subcommand prints the installed package
version. `generate --api-version` sets the version of your API document; `generate --version` keeps
working. `python -m azure_functions_openapi` accepts the same arguments as the console script.

## `generate` command

### Basic usage

```bash
azure-functions-openapi generate
```

By default this prints JSON to stdout using:

- title: `API`
- version: `1.0.0`
- OpenAPI version: `3.1.0`

### Common examples

Generate JSON to stdout:

```bash
azure-functions-openapi generate --title "Todo API" --version "1.2.0"
```

Generate YAML to stdout:

```bash
azure-functions-openapi generate --format yaml --title "Todo API"
```

Write JSON to file:

```bash
azure-functions-openapi generate --output openapi.json --format json
```

Write YAML to file:

```bash
azure-functions-openapi generate --output openapi.yaml --format yaml
```

File output is written atomically, so a failed serialization or write leaves an
existing specification unchanged. `--fail-on-warnings` exits before file output
and therefore neither creates nor modifies the requested artifact.

Generate OpenAPI 3.1 output:

```bash
azure-functions-openapi generate --openapi-version 3.1 --output openapi-3.1.json
```

Import and scan your function app so decorator routes use their real bindings:

```bash
azure-functions-openapi generate --app function_app:app --title "Todo API"
```

Infer each operation's security requirement from its Azure Functions
`auth_level` binding:

```bash
azure-functions-openapi generate \
  --app function_app:app \
  --infer-auth-level \
  --output openapi.json
```

`--infer-auth-level` is opt-in and requires the scan-capable
`--app module:variable` form. `ANONYMOUS` routes remain public, while
`FUNCTION` and `ADMIN` routes use the `AzureFunctionKey` `x-functions-key`
scheme. Explicit operation `security=` metadata keeps precedence.

Pretty-print JSON output:

```bash
azure-functions-openapi generate --app function_app:app --pretty --output openapi.json
```

### Endpoint-metadata discovery (`module:variable`)

`@openapi`-decorated routes register themselves when the module is imported,
but an innermost `@openapi` (below `@app.route`) runs before its route binding
exists. Therefore `--app module:variable` is required to recover the real route.
It is also required for producers that register **only** through the shared
endpoint-metadata namespace — `@validate_http`
(azure-functions-validation), `azure-functions-langgraph`, and others — because
their metadata is attached to the live `FunctionApp` object and discovered by
scanning it.

To include those endpoints, pass an explicit `module:variable` so the CLI can
resolve the `FunctionApp` instance and run discovery on it:

```bash
# Imports function_app, resolves `app`, then discovers BOTH decorator-
# registered and endpoint-metadata routes into a single spec.
azure-functions-openapi generate --app function_app:app --output openapi.json
```

!!! warning "`--app` executes module-level code"
    The CLI **imports** every `--app` module target, so all module-level code
    runs, not only decorators. Use only trusted modules. Import-time effects can
    include creating network clients or connections, environment-variable
    validation that raises, file writes, global initialization, and
    telemetry or logging side effects.

    There is no sandbox: decorator registration and binding discovery require
    executing normal Python imports, and the CLI does not isolate or restrict
    them. Keep module-level code free of destructive side effects and provide
    build-time-safe defaults, for example by guarding external initialization
    with an environment flag when generating a spec in CI.

For example, guard the initialization that needs live credentials or network
access behind a flag that only the spec-generation job sets:

```python
# function_app.py
import os

import azure.functions as func
from azure.servicebus import ServiceBusClient

app = func.FunctionApp()

if not os.environ.get("SKIP_EXTERNAL_INIT"):
    service_bus = ServiceBusClient.from_connection_string(os.environ["SERVICE_BUS_CONNECTION"])
```

```bash
SKIP_EXTERNAL_INIT=1 azure-functions-openapi generate --app function_app:app --output openapi.json
```

If the module still raises while it is imported, the CLI exits with code `1` and
names the `--app` target and the exception type, for example
`Error: Could not import module from --app 'function_app:app': KeyError: 'SERVICE_BUS_CONNECTION'`.

Discovery semantics:

- **`--app function_app`** (module only): decorators fire, but binding discovery
  is **not** run. An innermost `@openapi` therefore emits an `unresolved-route`
  warning and uses the historical function-name fallback. This warning remains
  non-fatal with `--strict`, because the fallback can be Azure's correct default
  route. The CLI never guesses the `FunctionApp` variable name.
- **`--app function_app:app`** (module + variable): the named `FunctionApp`
  attribute is resolved and scanned, merging endpoint-metadata routes into the
  same registry as the decorator routes.
- Discovery is **one-shot** per run and uses the idempotent
  `FunctionBuilder.build()` path. The CLI never calls
  `FunctionApp.get_functions()`, which is non-idempotent on all supported SDK
  versions (1.21–1.25): it accumulates into `functions_bindings` and raises on
  a second call.
- **Blueprints** (raw or registered via `register_functions` /
  `register_blueprint`) are enumerated through the same path — no special
  casing is required.
- Re-running discovery on the same app is safe: the registry merges by
  function id, so no duplicate paths or operations are produced.

### Options reference

| Option | Alias | Values | Default | Description |
| --- | --- | --- | --- | --- |
| `--config` | - | TOML file path | none | Read explicit project defaults from `[tool.azure-functions-openapi]`; no automatic discovery |
| `--app` | - | `module` or `module:var` | - | Import the module; use `module:var` to scan route bindings (required for innermost `@openapi`) and endpoint metadata |
| `--title` | - | any string | `API` | OpenAPI `info.title` |
| `--api-version` | `--version` | any string | `1.0.0` | OpenAPI `info.version` |
| `--description` | - | any string | library default | OpenAPI `info.description` (Markdown / CommonMark supported) |
| `--output` | `-o` | file path | stdout | Write generated content to file |
| `--format` | `-f` | `json`, `yaml` | `json` | Output serialization format |
| `--openapi-version` | - | `3.0`, `3.1`, `3.2` | `3.1` | OpenAPI schema version. See [version selection guidance](faq.md#openapi-30-vs-31-vs-32-which-one-should-i-use). |
| `--pretty` | `-p` | flag | `false` | Pretty-print JSON output (adds indentation); no effect on YAML |
| `--route-prefix` | - | `auto`, any literal prefix (or `""`) | `/api` | Opt into app-setting / `host.json` resolution with `auto`; the file is beside the imported app module, otherwise cwd. Write `/auto` for a literal prefix named auto. See [Route Prefix](route-prefix.md). |
| `--fail-on-empty-paths` | - | flag | `false` | Exit with code 1 if the generated spec has no paths, including when every operation needs OpenAPI 3.2 but an older version is targeted |
| `--strict` | - | flag | `false` | Fail on any malformed registry entry instead of skipping it. Recommended for CI where a missing path should break the build |
| `--fail-on-warnings` | - | flag | `false` | Exit with code 2 if the generator emits any structured warnings (version skew, namespace fallback, spec-validation issues, or a `route-prefix-mismatch`; the advisory `unresolved-route` warning never fails). Use in CI to stop a wrong-but-plausible spec from being published |
| `--infer-auth-level` | - | flag | `false` | Infer operation security from scanned Azure Functions `auth_level` bindings. Requires `--app module:variable`; explicit operation security wins |
| `--isolate-app` | - | flag | `false` | Compatibility flag requiring `--app module:variable`; selecting a variable now always uses a fresh, app-scoped registry, even without this flag |
| `--hoist-flat-schemas` | - | flag | `false` | Hoist flat schemas into `components.schemas`, matching the Python API's `hoist_flat_schemas=True` |

### Project settings file

Use `--config pyproject.toml` (or any explicitly named TOML file) to keep
generation reproducible. The file must contain `[tool.azure-functions-openapi]`.
Other project tables are ignored; unknown settings inside this table, invalid
types, unsupported versions/formats, missing files, and malformed TOML exit `1`
before importing the app or creating/modifying an output artifact. Invalid file
values are rejected even when an explicit flag would override them.

```toml
[tool.azure-functions-openapi]
app = "function_app:app"
title = "Project API"
version = "1.0.0"
description = "Project API documentation"
output = "openapi.json"
pretty = true
isolate_app = true
hoist_flat_schemas = true
servers = [{url = "https://api.example.com"}]
contact = {name = "API Support", email = "support@example.com"}
license = {name = "MIT"}
security_schemes = {BearerAuth = {type = "http", scheme = "bearer"}}
```

```bash
azure-functions-openapi generate --config pyproject.toml
azure-functions-openapi generate --config pyproject.toml --title "CI API" --no-pretty
```

Precedence is **explicit CLI flags > settings file > existing CLI defaults**.
Flags replace the corresponding value, including values equal to defaults and
empty strings (`--description ""`, `--route-prefix ""`, or `--output ""` for
stdout). Every boolean option supports `--no-...` to override a configured `true`,
for example `--no-strict` or `--no-hoist-flat-schemas`; `-p` still enables pretty
printing. Without `--config`, no settings file is read and defaults are unchanged.

Settings keys use underscores and correspond to the options above: `app`,
`title`, `version`, `description`, `output`, `format`, `openapi_version` (the
short version string `"3.0"`, `"3.1"`, or `"3.2"`), `route_prefix`, `pretty`,
`strict`, `fail_on_empty_paths`, `fail_on_warnings`, `infer_auth_level`,
`isolate_app`, and `hoist_flat_schemas`. Boolean values must be TOML booleans,
not strings. The additional `servers`, `contact`, `license`, `security_schemes`,
`external_docs`, and `tags` keys accept the same JSON-compatible object/list
shapes as the Python generation API; OpenAPI validity remains subject to the
normal generation diagnostics and `strict` / `fail_on_warnings` gates.

File paths (including `output`) and app imports remain relative to the invocation
directory, **not** the settings file's directory. No environment interpolation,
app-module search, or settings-file discovery is performed. `route_prefix = "auto"`
retains the existing app-setting-before-`host.json` precedence. An `isolate_app = true`
request still fails closed unless a usable `module:variable` target is supplied;
it is registry scoping, not a sandbox for module-level code. A file-supplied `app`
has the same [import-execution risks](#endpoint-metadata-discovery-modulevariable)
as `--app`.

JSON without `--pretty` remains the historical **single-line, unindented**
`json.dumps` output, including spaces after commas and colons (not a new
whitespace-minimized encoding). Pretty output uses two-space indentation.
Both retain Unicode characters and produce the same parsed document as the
Python API. YAML ignores `pretty`. Compare parsed documents, not byte strings;
the Python JSON facade has its own formatting defaults.

A runnable settings example lives in `examples/report_jobs/openapi.toml`:
from that example directory, run
`azure-functions-openapi generate --config openapi.toml`.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Success |
| `1` | Configuration, runtime or generation error (including unusable `host.json` in `--route-prefix auto`, `--fail-on-empty-paths` with no paths, or an `--isolate-app` that cannot be honored) |
| `2` | Either invalid CLI arguments (argparse parse error) **or** gating structured warnings (including `route-prefix-mismatch`) were emitted while `--fail-on-warnings` is set |

### Route-prefix errors and warnings

`route-prefix-mismatch` is printed as a structured JSON line on stderr when a
file's normalized `extensions.http.routePrefix` differs from the effective
default or explicit CLI prefix. Fix it with `--route-prefix <value>` or opt into
`--route-prefix auto`. Equal values, `auto`, missing keys/files, and malformed or
unreadable files do not produce this warning. The comparison ignores environment
overrides; `auto` honors them.

With `--route-prefix auto`, a present app-setting override
`AzureFunctionsJobHost__extensions__http__routePrefix`, including an empty value,
is used before any file is read. Without that override, an unreadable file,
invalid JSON (including comments or trailing commas), or a non-string
`extensions.http.routePrefix` causes exit `1`, with the file path and reason on
stderr. This configuration error prevents output from being created or modified
and does not depend on `--fail-on-warnings`; the app module has already been imported
by then, so its import-time side effects have run. Fix the file or pass a literal
`--route-prefix`. Missing files or keys still silently use `/api`. This stricter
behavior applies only to CLI `auto`; the Python helper `resolve_route_prefix()`
retains its `RuntimeWarning` and `/api` fallback for unusable files.
See [Route Prefix](route-prefix.md) for precedence and file location.

## Validate generated output

`generate --strict` runs this package's built-in generation checks; it is not a
complete OpenAPI conformance validator. Neither it nor an external validator
parses live requests or checks handler responses. See
[specification versus runtime validation](configuration.md#validation-and-safety-rules)
for the boundaries.

Use an external validator that supports your chosen OpenAPI version in local
checks and CI:

```bash
pip install openapi-spec-validator
openapi-spec-validator openapi.json
```

For YAML:

```bash
openapi-spec-validator openapi.yaml
```

## Check that JSON and YAML outputs are equivalent

JSON and YAML are two serializations of the same specification. Compare them by
**parsing both and comparing the data**, never the text: YAML whitespace, quoting
and key order are not meaningful. The recipe below uses `examples/report_jobs`
(three operations with a Bearer security scheme); copy its `function_app.py` into an
empty directory first. It runs offline and needs no Azure resources.

```bash
azure-functions-openapi generate --app function_app:app --format json --output openapi.json --strict --fail-on-warnings
azure-functions-openapi generate --app function_app:app --format yaml --output openapi.yaml --strict --fail-on-warnings
python compare_specs.py
```

Save this as `compare_specs.py` (PyYAML is already installed with the package):

```python
# compare_specs.py
import json
import sys

import yaml

with open("openapi.json", encoding="utf-8") as handle:
    from_json = json.load(handle)
with open("openapi.yaml", encoding="utf-8") as handle:
    from_yaml = yaml.safe_load(handle)


def operations(spec):
    return {
        (path, method): operation
        for path, item in spec["paths"].items()
        for method, operation in item.items()
    }


problems = []
json_ops, yaml_ops = operations(from_json), operations(from_yaml)
if json_ops.keys() != yaml_ops.keys():
    problems.append("paths or methods differ")
for key in json_ops.keys() & yaml_ops.keys():
    for field in ("responses", "security"):
        if json_ops[key].get(field) != yaml_ops[key].get(field):
            problems.append(f"{key[1].upper()} {key[0]}: {field} differ")
schemes = "securitySchemes"
if from_json["components"].get(schemes) != from_yaml["components"].get(schemes):
    problems.append("security schemes differ")
if not problems and from_json != from_yaml:
    problems.append("documents differ outside paths, responses and security")

if problems:
    sys.exit("JSON and YAML specifications differ: " + "; ".join(problems))
print(f"OK: {len(json_ops)} operations are equivalent in JSON and YAML")
```

Exit code `0` and the `OK:` line mean the two files carry the same data; a non-zero
exit lists which part differs. `--strict` and `--fail-on-warnings` (see the [Options reference](#options-reference))
fail before any file is written, and file output stays atomic, so a failed run never
leaves a half-written `openapi.json` or `openapi.yaml` to be compared by mistake.
Equivalence of the two serializations does not validate the specification itself; use
[a validator](#validate-generated-output) for that.

## Walkthrough: strict validation of custom HTTP methods

This walkthrough uses two tiny local projects to show what `--strict` and
`--fail-on-warnings` do with a custom HTTP method (for example `PROPFIND`), which
only OpenAPI 3.2 can describe (under `additionalOperations`). It runs offline and
needs no Azure resources. Create the two files in an empty directory:

```python
# ok_methods.py
from azure_functions_openapi import openapi


@openapi(route="files/{id}", method="PROPFIND")
def propfind() -> None: ...
```

```python
# bad_methods.py
from azure_functions_openapi import openapi


@openapi(
    route="files/{id}",
    method="PROPFIND",
    parameters=[{"name": "file", "in": "path", "required": True, "schema": {"type": "string"}}],
)
def propfind() -> None: ...
```

`bad_methods.py` declares a path parameter `file`, but the route template only
contains `{id}`.

**1. The valid declaration passes.**

```bash
azure-functions-openapi generate --app ok_methods --openapi-version 3.2 \
  --strict --fail-on-warnings --output ok.json
echo $?   # 0, and ok.json contains paths["/api/files/{id}"]["additionalOperations"]["PROPFIND"]
```

**2. The invalid declaration is rejected.**

```bash
azure-functions-openapi generate --app bad_methods --openapi-version 3.2 \
  --strict --fail-on-warnings --output bad.json
echo $?   # 1, and bad.json is not written
```

stderr includes `Strict mode: generated spec has validation errors:` followed by a
line like `Path parameter 'file' in PROPFIND /api/files/{id} is not present in route
template`. Match on that message prefix and the exit code in scripts, not on
tracebacks or the exact full text.

**3. The flags are the gate.** With neither flag, the same command prints the
validation message and a `spec-validation` warning on stderr, but exits `0` and
writes `bad.json`, so a CI job that omits the flags would publish the wrong
document. `--strict` alone exits `1` and `--fail-on-warnings` alone exits `2`; in
both cases no output file is written. The walkthrough uses both so that either kind
of problem stops the build.

**4. The version matters.** A custom method needs `--openapi-version 3.2`. Running
step 1 with `--openapi-version 3.1` exits `1` under `--strict`, because the generator
drops `PROPFIND` from a 3.1 document and reports that it requires 3.2.

Return codes follow [Exit codes](#exit-codes): `1` is a generation or validation error,
and `2` is returned for invalid CLI arguments or when `--fail-on-warnings` is set
and gating warnings were emitted.

!!! note "What this check does not do"
    CLI validation only checks the generated OpenAPI document. It does not add
    authentication to your routes and is not a certification of behavior on a real
    Azure Functions host; custom HTTP methods still need to be accepted by your
    hosting and gateway setup.

## CI example

Two different things can be checked in CI, and they are not the same recipe:

- **[Basic usage](#basic-usage)** (above) has no `--app` target. It is useful
  for trying the tool, but with no application imported the registry is
  empty: `generate` succeeds with `paths: {}`, and a schema validator accepts
  that empty document too. Neither command on its own proves anything about
  your actual API.
- **Application validation** (below) imports your real `FunctionApp`, fails
  the build on generation diagnostics, and fails the build if no paths were
  discovered — the recipe to use for CI that is meant to catch regressions in
  your documented API surface.

When passing `--app` in CI, first review the
[`--app` import-execution warning](#endpoint-metadata-discovery-modulevariable):
import-time side effects (network clients, environment validation that
raises, and so on) must be build-time-safe, guarded behind an environment
flag if necessary.

```yaml
name: OpenAPI Validation

on: [push, pull_request]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Install tools and application dependencies
        # Generating with --app imports your application module, so its own
        # dependencies (azure-functions, any requirements.txt, etc.) must
        # already be importable before the next step runs.
        run: |
          pip install azure-functions-openapi openapi-spec-validator
          pip install -r requirements.txt
      - name: Generate spec
        # --app function_app:app: substitute your actual module path and
        # FunctionApp variable name. Run from the directory function_app is
        # importable from (or set PYTHONPATH), matching normal Python import
        # resolution -- the CLI does not search for it.
        #
        # --strict --fail-on-warnings surface generation diagnostics (a
        # malformed registry entry, version skew, a namespace fallback, a
        # spec-validation issue) as a build failure. This is a different
        # concern from the next step: these flags check how the spec was
        # generated, not whether the resulting document is schema-valid.
        #
        # --fail-on-empty-paths is the guard this recipe depends on: without
        # it, a forgotten --app target (or wrong module:variable) silently
        # produces an empty-but-schema-valid document, and the next step
        # (openapi-spec-validator) reports success on it.
        run: |
          azure-functions-openapi generate \
            --app function_app:app \
            --openapi-version 3.1 \
            --strict \
            --fail-on-warnings \
            --fail-on-empty-paths \
            --output openapi.json
      - name: Validate spec
        # Checks that the document is schema-valid OpenAPI -- it does not
        # check that the document describes your application's endpoints;
        # that is what --fail-on-empty-paths above is for.
        run: openapi-spec-validator openapi.json
```

To deliberately generate (and validate) an empty document — for example, to
smoke-test the toolchain itself before any routes exist yet — omit `--app`
and `--fail-on-empty-paths`, matching the [basic usage](#basic-usage) example.

## Troubleshooting

### `command not found`

- Confirm package installed in active environment
- Use `python -m azure_functions_openapi.cli --help` as fallback

### Empty `paths` in output

- Ensure app handlers are decorated with `@openapi`
- Pass `--app <module>:<variable>` so decorated routes and bindings are reconciled:

  ```bash
  azure-functions-openapi generate --app function_app:app --title "My API"
  ```

- Use `module:variable` syntax when the `FunctionApp` instance is not named `app`:

  ```bash
  azure-functions-openapi generate --app function_app:my_app --title "My API"
  ```

- In CI, add `--fail-on-empty-paths` so a forgotten `--app` target or a wrong
  `module:variable` fails the build instead of silently producing (and
  validating) an empty document — see the [CI example](#ci-example).

### Unsupported version error

- Use only `--openapi-version 3.0`, `--openapi-version 3.1`, or `--openapi-version 3.2`

## Related docs

- [Usage](usage.md)
- [Configuration](configuration.md)
- [API Reference](api.md)
- [Troubleshooting](troubleshooting.md)

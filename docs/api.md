---
description: "Public runtime API reference for azure-functions-openapi: decorators, spec generation functions and route registration helpers."
---

# API Reference

This page documents the public runtime API exposed by `azure-functions-openapi`.

!!! info "Import from package root"
    All symbols below are exported from `azure_functions_openapi.__init__`, so you can import from `azure_functions_openapi` directly.

```python
from azure_functions_openapi import (
    OPENAPI_VERSION_3_0,
    OPENAPI_VERSION_3_1,
    OPENAPI_VERSION_3_2,
    DocsRoutes,
    OpenAPIOperationMetadata,
    OpenAPIRegistry,
    OpenAPISpecConfigError,
    SDKIncompatibleError,
    SpecReport,
    SpecWarning,
    WarningCode,
    clear_openapi_registry,
    generate_openapi_report,
    generate_openapi_spec,
    get_openapi_json,
    get_openapi_yaml,
    openapi,
    register_openapi_metadata,
    register_openapi_routes,
    render_swagger_ui,
    resolve_route_prefix,
    scan_endpoint_metadata,
    scan_validation_metadata,
)
```

## Public API surface

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `__version__` | constant | Installed package version string |
| `DocsRoutes` | dataclass | Registered handlers, optional OAuth callback and cache invalidation callable |
| `openapi` | decorator | Attach operation metadata to function handlers |
| `register_openapi_metadata` | function | Register metadata for dynamically-created endpoints |
| `register_openapi_routes` | function | Explicitly register JSON, YAML, and Swagger UI routes on a supplied app |
| `clear_openapi_registry` | function | Remove all entries from the registry |
| `scan_endpoint_metadata` | function | Reconcile HTTP bindings, versioned endpoint metadata and supported inference |
| `scan_validation_metadata` | function | **Deprecated** alias for `scan_endpoint_metadata` (emits `DeprecationWarning`; removed in a future minor release) |
| `generate_openapi_spec` | function | Build OpenAPI dictionary from decorator registry |
| `generate_openapi_report` | function | Build the spec plus a deterministic tuple of structured warnings (returns `SpecReport`) |
| `get_openapi_json` | function | Build OpenAPI and serialize to JSON string |
| `get_openapi_yaml` | function | Build OpenAPI and serialize to YAML string |
| `render_swagger_ui` | function | Return Swagger UI `HttpResponse` |
| `resolve_route_prefix` | function | Opt into normalized app-setting / host.json prefix resolution |
| `OpenAPIOperationMetadata` | dataclass | Frozen dataclass for operation metadata |
| `OpenAPIRegistry` | class | Thread-safe registry backing the decorator; pass an instance for isolated (test-friendly) registration |
| `SpecReport` | dataclass | Result of `generate_openapi_report`: the `spec` dict plus a `warnings` tuple |
| `SpecWarning` | dataclass | A single structured warning (`code`, `message`, `function_name`, and optional operation `path`, `method`, `location`) emitted during generation |
| `WarningCode` | enum | Stable string identifiers for warning categories (e.g. `version-skew`, `ambiguous-namespace`) |
| `OpenAPISpecConfigError` | exception | Raised for configuration errors |
| `SDKIncompatibleError` | exception | Subclass of `OpenAPISpecConfigError`; raised when the installed Functions SDK is incompatible |
| `OPENAPI_VERSION_3_0` | constant | OpenAPI version string `"3.0.0"` |
| `OPENAPI_VERSION_3_1` | constant | OpenAPI version string `"3.1.0"` |
| `OPENAPI_VERSION_3_2` | constant | OpenAPI version string `"3.2.0"` |

This inventory matches the 24 root `__all__` exports in the audited 0.32.1
release. Other documented submodule APIs, such as
[`SwaggerOAuthConfig`](swagger-oauth.md), are not root exports. Generated
signatures below come from the checkout being built; check your installed
version when reading development documentation.

## Route-prefix resolution

```python
def resolve_route_prefix(host_json: str | os.PathLike[str] | None = None) -> str: ...
```

Reads the present `AzureFunctionsJobHost__extensions__http__routePrefix`
environment variable first, then `extensions.http.routePrefix` from the supplied
file (default `./host.json`), then `/api`. Empty strings are honored and the
result is normalized for any `route_prefix=` parameter. Missing files/keys are
silent; unreadable files, malformed JSON, or a non-string prefix cause a
`RuntimeWarning` and fallback. No application code is imported or executed.
Existing Python defaults stay `/api`; this helper is explicitly opt-in.
See [Route Prefix](route-prefix.md) for a `function_app.py` example.

## Documentation route registration

```python
routes = register_openapi_routes(
    app,
    title="Orders API",
    version="1.0.0",
    route_prefix="/api",
    auth_level=func.AuthLevel.ANONYMOUS,
)
```

`register_openapi_routes()` is an explicit, opt-in convenience over three
ordinary `app.route(...)` registrations. It does not replace Azure Functions
routing and performs no import-time registration. The returned frozen
`DocsRoutes` exposes JSON, YAML and docs handlers, `invalidate_cache`, and the
optional `oauth_redirect` handler. When `enabled=False`, handler fields are
`None`; `invalidate_cache` remains a no-op callable.

The YAML route responds with `Content-Type: application/yaml`, the media type
registered by RFC 9512. Earlier releases sent the unregistered
`application/x-yaml`; a client that compares the header against that literal
must accept `application/yaml` (or both). Handlers you write yourself keep
whatever `mimetype` you pass to `func.HttpResponse`.

Customize `json_route`, `yaml_route`, `docs_route`, and `name_prefix` when the
defaults conflict with existing functions. `route_prefix` controls both the
generated spec paths and the URL fetched by Swagger UI. Additional generation
arguments such as `description`, `strict`, or `servers` can be supplied through
`spec_options`.

The keyword-only `docs_key_forwarding: Literal["header", "query", "none"] | None = None`
controls protected documentation keys:

| Value | Behavior |
| --- | --- |
| `"header"` | Recommended: no server-side key echo; the browser removes `code` from its page URL and sends `x-functions-key` only on the exact same-origin spec download, never Try-it-out |
| `"query"` | Legacy: copies the page request's `code` into the served spec URL |
| `"none"` | No forwarding; suitable for edge authentication or an anonymous spec |
| `None` (default) | Legacy query behavior with a caller-facing `DeprecationWarning` for protected registrations |

Anonymous routes never forward keys or warn. Explicit values suppress the warning.
The default will become `"header"` no earlier than the minor release after the one
that first warns, and before 1.0; see the
[migration boundary](security.md#protecting-documentation-routes). The
initial page navigation can still expose the key in access logs before browser
URL replacement. A function-scoped key authorizes only its own function; the
key must authorize both the docs and JSON functions. Prefer production edge auth.
See [the protected-docs threat model](security.md#protecting-documentation-routes).

The low-level `render_swagger_ui(..., *, forward_page_key_header=False)` preserves
existing output by default. Opting in reads the page query in the browser, not
on the server. Only root-relative spec URLs are eligible for header forwarding;
absolute HTTPS URLs remain supported but never receive the key, and
protocol-relative URLs are rejected. Custom CSP policies need `{nonce}` in
`script-src` for the inline scripts.

## Decorator behavior model

`@openapi` stores metadata in a thread-safe registry and the spec functions read from that registry to generate output.

Decorator and discovered endpoint metadata feed the registry, which feeds the
spec compiler and JSON/YAML serializers. `render_swagger_ui` independently
returns HTML; the browser downloads JSON from the configured spec URL.

!!! note
    `get_openapi_json()` and `get_openapi_yaml()` return strings, not `HttpResponse`. Wrap the returned value in `func.HttpResponse` in your Azure Function route.

!!! warning
    If `@openapi` is the innermost decorator (below `@app.route`), it runs before
    the route binding exists. Pass the completed app to the package-root
    `generate_openapi_spec(app=app)`, `get_openapi_json(app=app)`,
    `get_openapi_yaml(app=app)`, or `generate_openapi_report(app=app)`. Without
    binding evidence, generation emits a non-fatal `unresolved-route` warning
    before falling back to the function name. The warning remains non-fatal
    under `strict=True`, because the fallback can be Azure's correct default
    route. The low-level functions in
    `azure_functions_openapi.spec` intentionally remain SDK-free registry compilers.

## Registry lifetimes in tests

The `@openapi` decorator and `register_openapi_metadata()` without a
`registry` argument write to the process-wide default registry.
`generate_openapi_spec()` without an app or registry reads that same state.
Generating a spec does not clear the registered operations.

Prefer a fresh `OpenAPIRegistry` when testing multiple independent specs in
one process. Pass the same instance both when registering metadata and when
generating the spec. For example, these registries can coexist without
sharing operations:

```python
from azure_functions_openapi import (
    OpenAPIRegistry,
    generate_openapi_spec,
    register_openapi_metadata,
)

first = OpenAPIRegistry()
second = OpenAPIRegistry()

register_openapi_metadata("/api/first", "get", registry=first)
register_openapi_metadata("/api/second", "get", registry=second)

first_spec = generate_openapi_spec(registry=first)
second_spec = generate_openapi_spec(registry=second)

assert set(first_spec["paths"]) == {"/api/first"}
assert set(second_spec["paths"]) == {"/api/second"}
```

When a test exercises the default registry (including `@openapi`), use
the public `clear_openapi_registry()` helper before registration and during
cleanup. It clears the default entries and their diagnostics, not any
private registry. Register the endpoints again after each reset; clearing
the registry does not re-run decorators on functions that were already
defined or imported.

```python
from azure_functions_openapi import (
    clear_openapi_registry,
    generate_openapi_spec,
    register_openapi_metadata,
)

clear_openapi_registry()
try:
    register_openapi_metadata("/api/first", "get")
    assert set(generate_openapi_spec()["paths"]) == {"/api/first"}

    clear_openapi_registry()
    register_openapi_metadata("/api/second", "get")
    assert set(generate_openapi_spec()["paths"]) == {"/api/second"}
finally:
    clear_openapi_registry()
```

In pytest, the initial reset and the cleanup can be placed in a
`yield` fixture around each test. The default is shared within the process,
so prefer separate registries for concurrently running scenarios; resetting
the default is intended for tests that own that state. Neither example
needs a running Functions host, Azure credentials, or network access.


## Diagnostic lifetimes on a reused registry

`scan_endpoint_metadata()` mutates its target registry and returns `None`.
Scans are additive: previously discovered operations remain available, even
after a later scan finds zero endpoints. Discovery skips and empty-app facts
are deduplicated and persist until `clear_diagnostics()` or `clear()`.
Skew and binding-mismatch facts live on metadata entries; clearing diagnostics
does not remove those entries or their facts.

For a stable view at a scan boundary, capture the existing detached accessors
while holding the registry lock. This is a cumulative view through that scan,
not a list of only the new facts from its call:

```python
registry = OpenAPIRegistry()
with registry.lock:
    scan_endpoint_metadata(app, registry=registry)
    scan_entries = registry.snapshot()
    scan_skips = tuple(registry.discovery_warnings)
    scan_empty_apps = tuple(registry.empty_discoveries)
```

Later scans or generations cannot mutate these saved values. Use a fresh
registry per app when a scan-specific, rather than cumulative, view is needed.

Duplicate operations, downgrade drops, schema substitutions, and skipped
operations have a different lifetime: their registry accessors expose the
**last published generation**, not a history. Every compilation that successfully
snapshots metadata replaces these channels when it exits, including on strict
failure with only the events recorded before the exception. A failed snapshot
leaves the previous publication intact. With overlapping calls, publication
order, not start order, determines this last-generation view.

`SpecReport.warnings` and the CLI's normal JSON-line warnings instead belong to
their originating generation. They retain the scan facts captured at its start
and that call's generation events in deterministic order, even if another call
later changes the shared registry. Strict failure raises instead of returning a
report. The low-level `azure_functions_openapi.spec.collect_spec_warnings()`
compatibility accessor validates the supplied document against **current**
metadata, cumulative scan facts, and the last-generation channels. It cannot
reconstruct an earlier call's warnings; save its `SpecReport` for that purpose.
The CLI's legacy plain-document seam uses this compatibility accessor too.

## Common usage patterns

### Minimal endpoint

```python
@openapi(summary="Ping", description="Health check endpoint")
@app.route(route="ping", methods=["GET"])
def ping(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse("ok", status_code=200)
```

### With Pydantic request and response

See [Pydantic schema examples](usage.md#style-a-pydantic-models) for
`requests=Model`, `responses=Model` and response shorthand. For a model on a
non-`200` status with an explicit description, use the Response Object form in
[unified-parameter migration guide](migration/unified-params.md).

### With raw schema dictionaries

See [Raw schema dictionaries](usage.md#style-b-raw-schema-dictionaries) for the
request-schema and status-keyed response forms. These are documentation inputs,
not runtime validators; see [Validation and safety rules](configuration.md#validation-and-safety-rules).

### Querystring parameter (OpenAPI 3.2)

Use `querystring=` to describe the entire query string with one schema. The
[querystring configuration reference](configuration.md#querystring-parameters-32-only)
owns the example, media-type default, version requirements and coexistence rules.

### Expose OpenAPI + Swagger routes

Start with [`register_openapi_routes`](#documentation-route-registration).
For explicit JSON, YAML and Swagger UI handlers, use the complete
[manual baseline](usage.md#end-to-end-baseline). Rendering options are maintained
in [Swagger UI customization](configuration.md#swagger-ui-customization).

## mkdocstrings reference

The sections below are generated directly from source docstrings.

### `openapi`

::: azure_functions_openapi.decorator.openapi

### `generate_openapi_spec`

::: azure_functions_openapi.generate_openapi_spec

### `get_openapi_json`

::: azure_functions_openapi.get_openapi_json

### `get_openapi_yaml`

::: azure_functions_openapi.get_openapi_yaml

### `render_swagger_ui`

::: azure_functions_openapi.render_swagger_ui

### `resolve_route_prefix`

::: azure_functions_openapi.host_config.resolve_route_prefix

### Route registration and result

::: azure_functions_openapi.register_openapi_routes

::: azure_functions_openapi.DocsRoutes

### Metadata registration and types

::: azure_functions_openapi.register_openapi_metadata

::: azure_functions_openapi.clear_openapi_registry

::: azure_functions_openapi.OpenAPIOperationMetadata

::: azure_functions_openapi.OpenAPIRegistry

### Reports and errors

::: azure_functions_openapi.generate_openapi_report

::: azure_functions_openapi.SpecReport

::: azure_functions_openapi.SpecWarning

::: azure_functions_openapi.WarningCode

::: azure_functions_openapi.OpenAPISpecConfigError

::: azure_functions_openapi.SDKIncompatibleError

## Bridge: Auto-discover validation metadata

### `scan_endpoint_metadata`

::: azure_functions_openapi.scan_endpoint_metadata

Scans a `FunctionApp` for HTTP-triggered functions decorated with `@validate_http`
and auto-registers their Pydantic models in the OpenAPI registry.

```python
from azure_functions_openapi import scan_endpoint_metadata

# Call after all routes are registered
scan_endpoint_metadata(app)
```

!!! info "No extra dependencies required"
    `scan_endpoint_metadata()` reads the convention-based metadata attribute
    written by `@validate_http`.  No import from `azure-functions-validation` is needed —
    just install both packages in your project.

#### Merge rules

| Scenario | Behavior |
| --- | --- |
| Only `@validate_http` | Auto-registers discovered models |
| Only `@openapi` | Existing behavior unchanged |
| Both with same models | Merges additional OpenAPI fields |
| Both with different models | Raises `OpenAPISpecConfigError` |
| Explicit `@openapi` | Always takes precedence |

Response compatibility is determined from resolved JSON Schema, so a Pydantic
model in `@openapi` is equivalent to the same schema emitted by
`@validate_http`. For an equivalent status, the merged operation contains one
response entry and keeps the explicit summary and description (a blank
discovered description never replaces explicit text). Different schemas for a
shared status, request body, or parameter raise `OpenAPISpecConfigError` with
the method, route or function name, conflicting item, and the `@openapi` and
`@validate_http` source names.

!!! warning "`scan_validation_metadata` is deprecated"
    `scan_validation_metadata()` is a deprecated alias for `scan_endpoint_metadata()`.
    The scanner consumes only the namespace-neutral `"endpoint"` contract;
    the legacy `"validation"` namespace is not a fallback.
    Calling it forwards unchanged but emits a `DeprecationWarning`, and it will be
    removed in a future minor release. Switch to `scan_endpoint_metadata()`.

## Failure behavior

Verified by running each entry point against the failure (`tests/test_failure_behavior_matrix.py`).
"JSON/YAML" means `get_openapi_json` and `get_openapi_yaml`; "dict/report" means
`generate_openapi_spec` and `generate_openapi_report`.

| Failure | Dict / report | JSON / YAML | Decorator `@openapi` | CLI `generate` |
| --- | --- | --- | --- | --- |
| Invalid configuration (e.g. unsupported `openapi_version`, strict-mode validation errors) | `OpenAPISpecConfigError` (a `ValueError`), no cause, no error log | same exception, unwrapped | `OpenAPISpecConfigError`, logged once, re-raised | `Error: <message>` on stderr, exit `1` |
| Invalid decorator input (bad `parameters`, `method`, unsupported route token) | n/a | n/a | original `ValueError` / `TypeError` / `UnsupportedRouteTemplateError`, logged once, re-raised unwrapped | n/a |
| SDK incompatibility | `SDKIncompatibleError` (subclass of `OpenAPISpecConfigError`) propagates unchanged | same | same, logged once | `Error: <message>` on stderr, exit `1` |
| Registry entry cannot be processed, `strict=False` | entry omitted, logged once (`Failed to process function <name>`), reported as a skipped-operation warning | same | n/a | n/a (not exercised) |
| Registry entry cannot be processed, `strict=True` | original `KeyError` / `TypeError` / `ValueError` re-raised, logged once | `RuntimeError("Failed to generate OpenAPI JSON"/"YAML")` with the original as `__cause__` | n/a | n/a (not exercised) |
| Any other unexpected error | `RuntimeError("Failed to generate OpenAPI specification")` with `__cause__` | `RuntimeError("Failed to generate OpenAPI JSON"/"YAML")` with `__cause__` | `RuntimeError("Failed to register OpenAPI metadata ...")` with `__cause__` | `Failed to generate OpenAPI specification: <message>`, exit `1` |

Catch contracts: `SDKIncompatibleError` is an `OpenAPISpecConfigError`, which is a
`ValueError`, so `except ValueError` and `except OpenAPISpecConfigError` keep catching
configuration and SDK failures. The wrapped failures are `RuntimeError`.

Known quirks, preserved for compatibility: `generate_openapi_spec(route_prefix=5)`
raises a raw `AttributeError` (the argument is not validated), while the JSON/YAML
facades wrap the same failure in `RuntimeError`; and strict-mode entry failures are
raised raw by dict/report but wrapped by JSON/YAML.

## Structured warnings

`generate_openapi_report()` mirrors `generate_openapi_spec()` but returns a
`SpecReport` — the identical `spec` mapping plus a deterministic `warnings` tuple.
This lets CI gate a build on API drift without parsing log output.

It accepts the same document options as `generate_openapi_spec()`, including
`infer_auth_level`, `servers`, `contact`, `license`, `external_docs`, and
top-level `tags`:

```python
report = generate_openapi_report(
    title="My API",
    servers=[{"url": "https://api.example.com"}],
    tags=[{"name": "users"}],
)
```

```python
from azure_functions_openapi import generate_openapi_report

report = generate_openapi_report(title="My API", version="1.0.0")
if report.warnings:
    for w in report.warnings:
        print(w.code, w.message, w.function_name, w.method, w.path, w.location)
    raise SystemExit(1)  # fail the build on any warning
spec = report.spec
```

| Symbol | Purpose |
| --- | --- |
| `SpecReport` | Dataclass with `spec: dict` and `warnings: tuple[SpecWarning, ...]` |
| `SpecWarning` | Frozen dataclass: `code: WarningCode`, `message: str`, `function_name: str \| None`, plus optional `path`, `method`, and `location`; `to_dict()` includes every field for JSON |
| `WarningCode` | `str`-based enum of stable codes: `version-skew`, `ambiguous-namespace`, `duplicate-operation`, `spec-validation`, `discovery-skipped`, `empty-discovery`, `method-binding-mismatch` |

Additional codes are `version-downgrade-drop`, `schema-substitution`,
`operation-skipped`, `unresolved-route`, and `route-prefix-mismatch`.

The CLI also emits `route-prefix-mismatch` for a file prefix differing from its
effective prefix; it gates `--fail-on-warnings`. Python generation does not
perform this mismatch check. `unresolved-route` remains advisory in the CLI.

When conversion of an explicit request or response model fails, strict generation
raises an error naming the HTTP method, normalized emitted path, function or
registry identity, and failure location (`request body` or `response <status>`).
Non-strict generation preserves the fallback behavior and emits a
`schema-substitution` warning with the same context in its structured fields.

## Related internals

While not part of the top-level runtime import list for app code, these internals are useful when debugging:

- Registry accessor: `azure_functions_openapi.decorator.get_openapi_registry`
- Route sanitizer: `azure_functions_openapi.utils.validate_route_path`
- Operation ID sanitizer: `azure_functions_openapi.utils.sanitize_operation_id`

## Version constants

Use these constants for explicit version selection:

```python
from azure_functions_openapi import OPENAPI_VERSION_3_0, OPENAPI_VERSION_3_1

spec_30 = get_openapi_json(openapi_version=OPENAPI_VERSION_3_0)
spec_31 = get_openapi_json(openapi_version=OPENAPI_VERSION_3_1)
```

!!! tip
    Prefer constants over hardcoded strings to avoid typos and keep version intent explicit in code review.

## Cross-links

- [Usage Guide](usage.md)
- [Configuration](configuration.md)
- [CLI](cli.md)
- [Architecture](architecture.md)
- [Troubleshooting](troubleshooting.md)

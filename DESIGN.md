# DESIGN.md

Design Principles for `azure-functions-openapi`

## Purpose

This document defines the architectural boundaries and design principles of the project.

## Design Goals

- Generate OpenAPI documents for Azure Functions Python v2 handlers.
- Keep the decorator model explicit and predictable.
- Preserve Azure Functions runtime behavior instead of abstracting it away.
- Provide Swagger UI and CLI tooling without turning the package into a framework.

## Non-Goals

This project does not aim to:

- Replace Azure Functions routing or hosting behavior
- Hide the `func.FunctionApp()` programming model
- Become a general web framework
- Own deployment, infrastructure, or application lifecycle concerns

## Design Principles

- Explicit metadata is preferred over magic inference.
- Decorators should collect metadata, not change core handler semantics.
- OpenAPI generation and UI rendering should remain separate concerns.
- Public APIs should evolve conservatively.
- Example applications should demonstrate supported patterns, not internal shortcuts.

## Architecture

### Core Mechanism: Import-Time Registration + On-Demand Compilation

The architecture separates metadata capture (import-time) from document generation (request-time or CLI-time). The `@openapi` decorator collects metadata into a thread-safe registry; the spec compiler and CLI read the registry to produce OpenAPI documents. Swagger UI rendering is a separate concern that does not access the registry.

```mermaid
flowchart TD
    subgraph Registration ["Import-Time Registration"]
        DEC["@openapi(...) decorator"] --> REG["Thread-safe OpenAPIRegistry<br/>registry.py"]
    end

    subgraph Consumers ["On-Demand Consumers"]
        REG --> GEN["spec.generate_openapi_spec()"]
        GEN --> JSON["get_openapi_json()<br/>get_openapi_yaml()"]
        GEN --> CLI["azure-functions-openapi generate<br/>→ File / stdout"]
    end

    UI["render_swagger_ui()<br/>→ HTML + Security Headers"] -.->|Browser fetches spec| JSON
```

Note: `render_swagger_ui()` does not embed or generate the OpenAPI spec. It returns HTML that instructs the browser to fetch the spec from a configured URL.

Swagger UI defaults to pinned jsDelivr assets. `asset_base_url` allows caller-hosted
same-origin files or an HTTPS mirror, retaining the exact pinned SRI hashes and
deriving the default asset CSP from the selected origin. Neither the renderer nor
the route helper downloads assets or registers static-file routes. The wheel
contains no Swagger UI distribution. Bundling was evaluated for #952 but not
selected: it would enlarge distributions and require Apache-2.0 license/notice
packaging plus a coordinated JavaScript upgrade lifecycle. Caller-hosted assets
must preserve upstream notices and match this package's version and hashes.

Opt-in Swagger OAuth configuration is separate from OpenAPI security metadata.
`swagger_oauth.py` owns the public-client configuration and authorization-code
popup callback; Swagger owns PKCE generation and token redemption. The callback
rejects mismatched state before redemption (unlike the stock upstream callback),
consumes the pending attempt once and never renders request parameters. The route
helper registers an anonymous callback only for OAuth-enabled docs; an explicit
external HTTPS redirect URI avoids trusting proxy headers. Token CSP permissions
are limited to the configured endpoint origin. Runtime authentication, consent,
SPA registration and proxy exposure remain caller responsibilities.

An explicit Python `app=` or CLI `module:variable` selects an app-scoped registry.
Discovery reuses the existing seed-on-scan mechanism, copying decorator metadata
by canonical handler identity and reconciling only the selected app's bindings.
The default global registry is not mutated. Module-only CLI generation and Python
generation without `app` retain global aggregation. An explicitly injected Python
registry retains caller-owned additive behavior, including programmatic entries.

### Operation provenance

Registry entries remain ordinary dictionaries: `entries` exposes the live mapping,
`get()` and `setdefault()` retain stored entry identity, and `snapshot()` makes a
detached deep copy with insertion order preserved. Programmatic registrations and
legacy entries do not need new fields.

`_operation_provenance.py` interprets the existing private flags into a frozen
internal view for the facade, compiler and response-merging bridge. Route origins
distinguish explicit routes, verified bindings and unresolved function-name
fallbacks. A missing `_methods_expanded` verdict permits legacy pre-scan method
inference; an explicit false verdict overrides `_expand_all_methods`. Inferred
responses still yield to discovered declarations. The view is derived when read,
not cached or stored, so live dictionary mutations remain visible and no new keys
or types appear in registry snapshots.

### Diagnostic ownership

Scan metadata and discovery facts are caller-owned, additive registry state.
Generation captures metadata and scan diagnostics under the registry lock and
derives entry-based warnings from that same detached metadata snapshot.
`GenerationEvents` owns the four mutable compilation-event lists; its publication
replaces only last-generation diagnostic channels under one lock, including the
partial events from a strict failure. Publication remains separate from the
invocation-owned `GenerationResult` used by reports and the CLI. Existing registry
accessors retain their cumulative-scan or last-publication meaning; no scan return
type or public generation signature changes. Callers needing a stable scan view
retain detached accessor values under the lock (see `docs/api.md`).

### Endpoint scan boundaries

`bridge.py` preserves the public scanner signature and deprecated forwarding alias.
It coordinates one handler at a time through three private modules:

- `_bridge_discovery` enumerates through the existing SDK adapter, attributes
  builder failures to the selected registry, distinguishes failed builders from
  empty discovery, and captures binding facts in a frozen `BoundEndpoint`.
- `_bridge_metadata` retains the versioned hint reader, schema compatibility and
  merge rules, route normalization, provenance stamping and isolated seeding.
  Existing private imports from `bridge` remain re-exported; retiring test-only
  helpers or aliases is not part of this extraction.
- `_bridge_registration` resolves the canonical entry and effective path, gates
  bare-handler inference, reconciles concrete methods, registers standalone
  operations and finalizes auth evidence and canonical-entry removal.

These are private call seams, not a plugin pipeline or a new registry format.
Frozen records carry invocation-local binding and inference facts; their canonical
target remains the original live registry dictionary. Registry locking, detached
seed copies, endpoint-key-before-method-aware-identity lookup, explicit prose
precedence, inferred-response replacement and scan diagnostic lifetimes are
unchanged. Method expansion provenance is stamped only on newly created entries.
Auth stamping and canonical removal still occur after all methods complete, so a
merge failure retains the same partial scan state. SDK incompatibility propagates
without manufacturing an empty-discovery diagnostic. Logger attribution remains
`azure_functions_openapi.bridge` after extraction.

Characterization uses real Blueprints and registered apps with different bound and
handler names, both endpoint versions and multiple methods, plus actual installed
Validation responses and warnings at OpenAPI 3.0, 3.1 and 3.2. A raw Blueprint's
first build lacks the app-default auth level; a later registered-app scan supplies
that level and binding-method evidence without changing the default generated
specification. All nine existing golden files remain unchanged.

### Schema Version Conversion

The compiler now delegates operation resolution to `_spec_operation_resolution`
using the private provenance view. Response, parameter and request-body builders
share an invocation-local `BuildContext` and hoist components in that order.
`_spec_operation_emission` deep-copies the prepared parts per method and preserves
last-registration-wins collisions. `_spec_security` merges explicit and inferred
schemes, including schemes from entries skipped later in operation compilation.
No registry representation, public options model or plugin pipeline is added.

`_spec_version_stages` keeps inline and named-component conversion separate.
Inline conversion still sees the complete original component map; named schemas
are replaced afterwards. Normalization, pre-relocation validation, strict gating,
report-only final validation and `GenerationEvents` publication remain in `spec.py`.
The `model_to_schema` and validation seams in `spec.py` remain usable by existing
consumers and tests. Scanner, recursive leaf conversion, decorator and CLI
implementation changes are outside this extraction.

Measured with Ruff 0.17.6 C901 (`lint.mccabe.max-complexity=0`),
`_generate_openapi_result` decreases from 91 to 20. Its inclusive source span
decreases from 706 lines to 216. Extracted function complexities are:
resolution 3; responses 18; media-schema resolution 3; default response 2;
parameters 13; querystring validation 8; request body 4; schema-failure policy 3;
operation emission 10; operation ID 2; security inference 2; security schemes 9;
inline conversion 2; component conversion 4. These are the same metric applied
to the fresh main baseline and extracted helpers, not the earlier review estimate.
All nine versioned golden files are retained unchanged, including the optional
Validation companion baseline and the 3.2 feature fixture. Characterization also
preserves partial component accumulation after a skipped operation and component
name precedence between response and request schemas.

Before #819: `spec.py` assembled operations, recursively translated schemas,
audited 3.0 compatibility, and maintained generation diagnostics in the registry;
reports and the CLI reconstructed those events from mutable registry channels.

After #819: `spec.py` owns document compilation and diagnostic policy;
`_schema_version_conversion.py` owns the intact schema conversion family behind
a schema-only seam. Its inputs are schema data, the original complete component
map, recursion guards, and optional loss accumulators. It has no registry,
discovery, logging, or CLI dependency. Private imports from `spec` remain available
as compatibility re-exports. No plugin or pipeline abstraction is introduced.

The final call-flow is:

1. Snapshot metadata and scan-lifetime warnings; assemble operations and hoist
   definitions into the complete component map. Compilation events accumulate
   locally rather than updating the registry during the walk. For targets before
   3.2, omit response `itemSchema` before hoisting models and record a downgrade
   warning so the omitted schema leaves no unused component.
2. Convert inline request, response (including `itemSchema` and headers), and
   parameter schemas: 3.1 and 3.2 use `_convert_operation_schemas_to_3_1` for legacy
   nullable/example syntax; 3.0 uses `_convert_operation_schemas_to_3_0` for nullable
   unions, refs, and other downgrade forms, recording losses in encounter order.
   Inline nullable refs resolve against the **original complete component map**,
   before replacement. A nullable union keeps the `nullable` idiom only where it
   accepts `null` exactly as the original did; otherwise it is written as a union
   that keeps every `null` member as its own branch, preserving the union keyword and
   its match count. A `null` member can only match `null`, so its branch is its answer for
   `null` (`nullable` with `enum: [null]` when it accepts it, with `not: {}` added when it
   does not) and the annotations that describe it; nothing else of it is written, so
   nothing 3.0 does not allow can come with it. Only when that answer depends on a
   reference that cannot be resolved is the branch made of what decides it, and a
   reference in it that is neither a component nor an absolute URI the member does not
   declare as its own `$id` is dropped and reported, because it can point into what the
   branch does not keep. A non-null branch whose `null` answer 3.0 tools read
   differently gets the original answer back. The output is judged in both readings of
   the keys beside a `$ref` (the specification ignores them, JSON Schema validators apply
   them), with a `discriminator` beside a combinator enforced in both; a disagreement
   counts as a different answer. A nullable union that is the sole other member of a
   nullable union stays a member instead of being merged up, and a `const` or `not`
   that arrives with a merged member is converted or kept, not dropped. A
   `discriminator` on a null-only schema is dropped.
   A `discriminator` is annotation-only in 3.1 but enforced by 3.0 validators, so it
   is carried only with at least two non-null members, none of which accepts `null`:
   it stays with them and the null branches sit outside its scope. Otherwise it
   discriminates nothing and is not carried, including one beside a reference moved
   into an `allOf`. Keys beside the union that reject null make the null branches dead, but
   only when that rejection does not rest on a reference the evaluator cannot resolve
   (the evaluator reports each one; `#/components/schemas/<Name>` and pointers into a
   component resolve, percent-decoded like validators read them, an external reference or
   a missing target does not). An answer that consulted one is a guess: the `nullable`
   idiom is not trusted on it, a discriminator is not carried on it, and a branch is not
   restored from it but loses its discriminators.
   Numeric bounds and their exclusivity flags, and the object keys `properties` and
   `additionalProperties`, are kept together when merging inlined content with field
   constraints, using separate `allOf` conjuncts when both sides declare a family; if the inlined schema carries a `discriminator`,
   the conjuncts sit in an outer `allOf` so that 3.0 validators do not start
   enforcing it. An input `nullable: true` is read as the 3.1 conversion reads it
   (accepting `null`), and the acceptance of that reading is what is preserved.
3. Convert named components separately with `_convert_schemas_to_3_1` or
   `_convert_schemas_to_3_0`: inline schemas and components are distinct locations,
   not duplicate passes. The 3.0 component conversion also resolves refs against
   the original map, replacing it only after all converted components are returned.
4. For 3.0, retain the residual compatibility audit after conversion:
   `_check_operation_schemas_3_0_compatible` for inline operation schemas and
   `_check_schemas_3_0_compatible` for components. Each rejects (strict) or reports
   a `type` array or null-`anyOf` that conversion could not normalize, naming the
   construct and where it was found. Conversion rewrites non-null `type` arrays to
   `anyOf` except a multi-type array beside a `discriminator`, which a combinator
   would activate, and faithfully converted schemas must not trigger the audit.
   Inline schemas include response header schemas. A null-only schema converts to
   `enum: [null]` with `nullable`, which keeps it exact beneath `not`. Non-strict
   findings join the schema-loss findings below rather than being logged on their own.
   Before conversion reshapes schemas, a schema-only preparation traversal drops
   and reports each occurrence of `propertyNames`, `if`/`then`/`else`, `contains`,
   `minContains`/`maxContains`, `unevaluatedProperties`/`unevaluatedItems`,
   `dependentRequired` and `dependentSchemas`. Removal and reporting share the
   same visit, retaining original escaped schema paths and component names or
   inline operation-slot labels; occurrences nested inside a dropped keyword are
   reported as well. A component expanded for a nullable reference is prepared once
   per batch, or on demand when a caller passes a raw component map. These losses use `version-downgrade-drop` and
   the existing strict error wrapper, not the residual audit. Legacy array-valued
   `items` is instead normalized to `prefixItems`, with `additionalItems` becoming
   the tail `items` (schema, false or absent preserved), before the existing tuple
   conversion handles homogeneous matching, positional loss and closed-prefix
   caps. The preparation covers properties, items, prefix items, additional and
   pattern-property schemas, combinators, `not` and `$defs`; 3.1/3.2 bypass it.
   Keywords outside this list are not generally audited.
   Reachable open tuple tails contribute an unconstrained schema: constrained
   prefixes then become `items: {}` with the existing positional-loss channel,
   while a tail excluded by `maxItems` does not widen prefix positions. The
   recursive 3.0 converter normalizes boolean `items` to schema objects (`true`
   to `{}`, standalone `false` to `{not: {}}`), does the same for a boolean schema in
   `allOf`, `anyOf`, `oneOf`, `not`, `properties` and `$defs`, writes every `enum` with
   unique members (an empty one as `not: {}`), and fills missing `items` only on
   converted `type: array` nodes, including nullable arrays; a schema inlined for a
   nullable reference gets the fill and an open tuple tail's `items` only after it
   has been merged with its surroundings, while an `items` it declares itself
   (including a boolean) follows the existing merge. Existing closed-prefix caps stay as they were, and an `items` schema
   that is already present is kept apart from the tuple conversions above;
   3.1/3.2 bypass these rules.
5. Normalize and validate the document before custom-method relocation and QUERY
   removal. Relocate custom methods for 3.2; record unsupported method/QUERY drops
   before 3.2. Append schema-loss findings, log findings, and enforce strict mode.
6. Publish the compatibility diagnostic snapshot, including on compilation failure.
   Runtime serialization stops here; reports and the CLI consume invocation-local
   results and only repeat validation when operation traversal changed. Standalone
   warning collection always validates its supplied document.

The boundary removes recursive conversion details from the compiler's policy
surface and prevents conversion from acquiring registry/CLI state dependencies.
It does not claim fewer schema walks: referenced subtrees and pattern-property
approximations can still be revisited. Exact output and loss-message-order
equivalence has not been established for removing those visits, so they remain.
Both nullable-combinator collapse calls also remain: the pre-recursion call sees
null sentinel types that recursive conversion removes, while the post-recursion
call processes the resulting structure. The family is deliberately kept in one
module rather than split again merely to reduce line count.

### Generation Diagnostics

Compilation accumulates duplicate operations, downgrade drops, schema substitutions,
and skipped operations in invocation-local lists. On exit, a single registry-locked
publication replaces all four compatibility channels using the existing clear/add
methods. This keeps `generate_openapi_spec(registry=reg)` followed by
`collect_spec_warnings(spec, registry=reg)` compatible, including registry-owned
deduplication and sorting, without using the registry as a live compiler accumulator.

Publication also runs after compilation raises: the snapshot contains only events
recorded before the failure, preserving the previous exception-state contract.
Invalid configuration or an entry-snapshot failure before compilation starts leaves
the previous diagnostics unchanged. Discovery warnings and empty discoveries retain
their scan lifetime and are never cleared by this publication.

Reports and the CLI consume an internal generation result containing the document,
invocation-local diagnostic tuple, pre-transform validation messages and an
operation-traversal change flag. They do not reconstruct generation events from the
registry's mutable compatibility snapshot. Scan-lifetime warnings are captured at
the start of that invocation; unresolved-route warnings still come from facade/CLI
preparation and remain advisory.

Before: compile -> validate -> relocate/drop -> publish -> report/CLI reads registry
channels -> validate final document again.

After: compile -> validate -> relocate/drop -> publish -> report/CLI consumes local
result -> reuse validation only when operation traversal is unchanged. Custom-method
relocation (including 3.2) and pre-3.2 QUERY removal require final-document validation:
relocation can change duplicate-operation-id encounter order. Generation logs and
strict-mode failures retain pre-transform messages plus downgrade findings. Plain
runtime JSON/YAML generation never performs this final report-only validation walk.
Standalone `collect_spec_warnings(spec, registry)` always validates its supplied
document, including one modified after generation or supplied by a mock.

Protected docs can opt into browser-owned key forwarding: the library's header-mode
handler does not read or echo the query value, while the Functions host necessarily
receives the initial URL. A nonce-protected script removes `code` from the
page URL before loading Swagger UI and adds `x-functions-key` only to the exact
same-origin spec download (`loadSpec`), never API operations. Absolute HTTPS
spec URLs are non-forwardable; protocol-relative URLs are rejected. Legacy query
forwarding remains the default with a protected-registration deprecation warning.
Key-bearing specification fetches use `redirect: 'error'`: a redirect fails closed
with Swagger UI's normal load error and no request to its destination. Address-bar
cleanup cannot erase earlier logs/history or page-lifetime browser memory:
`performance.getEntriesByType("navigation")[0].name` retains the original `?code=`
URL after `history.replaceState`.

## Integration Boundaries

- The bridge reads only the versioned plain-dictionary `endpoint` namespace using
  this package's independent read-side mirror, without producer imports or runtime
  dependencies. Producers and consumers release independently; there is no legacy
  `validation` namespace fallback. Supported versions are explicitly `{1, 2}`.
- V1 retains JSON-for-every-status semantics. V2 requires per-response `content`
  mappings of media types to schema dictionaries, with optional header schemas;
  empty content means body absence. Richer response semantics require a distinct
  payload version because old consumers could not safely ignore them in v1.
- Allowlisted v2 parsing deep-copies schemas, diagnoses ignored unknown fields and
  skips malformed response entries while preserving valid siblings. Unsupported
  versions retain observable degraded binding discovery. Neither path fabricates
  producer response hints. Schema conversion remains a separate compiler concern.
- Response headers use the same schema-resolution helper as response media for
  definition hoisting and collision resolution before target-version conversion.
- Runtime validation belongs to `azure-functions-validation`.
- Diagnostics belong to `azure-functions-doctor`.
- This repository owns OpenAPI metadata capture, document generation, and documentation UI helpers.
- When explicit `@openapi` metadata and validation-discovered metadata describe
  the same operation, explicit prose wins while schemas must be compatible.
  Response model classes are resolved through the shared schema compiler before
  comparison, so duplicate declarations of the same model collapse to one
  response; incompatible response, request-body, or parameter schemas fail with
  endpoint- and source-aware diagnostics.
- Compatible shared statuses union media and case-insensitive headers, preserving
  explicit prose/examples and header spelling. Disjoint statuses merge; nonempty
  media maps with no overlap, conflicting overlapping schemas, and body-less versus
  body-bearing declarations fail with endpoint/status/media/header context.
  Return-type inference remains lower precedence than discovered responses.

## Compatibility Policy

Route-prefix configuration detection is opt-in: existing Python parameters and
the CLI's effective default remain `/api`. `resolve_route_prefix` reads only the
explicitly located host file (cwd by default), with a present Azure app-setting
override taking precedence, and returns a normalized string for existing APIs.
The Python helper deliberately retains its `RuntimeWarning` and `/api` fallback
for unusable files. The CLI's `auto` mode locates the file beside the imported
app module (cwd when no module file is available). A present app-setting override,
even empty, short-circuits before any file is read. Without that override, an
unreadable file, invalid strict JSON (including comments or trailing commas), or
a non-string `extensions.http.routePrefix` raises a configuration error: exit `1`,
file path and reason on stderr, no specification written, independent of
`--fail-on-warnings`. Missing files or keys silently use `/api` in both APIs.
Non-auto CLI generation still diagnoses file-prefix mismatches through structured
warnings that gate `--fail-on-warnings`; unusable files produce no mismatch
warning. Python APIs do not infer caller intent or warn about mismatches.
Reading the file never executes application code, but the CLI imports the app module
before it resolves the prefix, so import-time side effects precede a configuration error.

- Minimum supported Python version: `3.11`
- Supported runtime target: Azure Functions Python v2 programming model
- Public APIs follow semantic versioning expectations

## Change Discipline

### Documentation discovery surface

Use the existing Material for MkDocs components and palette rather than custom
frontend assets. The landing page's primary action is the Quickstart; its reading
order is audience/value, first run, observed output, then scope and deeper guides.
Cards navigate to distinct tasks, not repeated feature claims. Contributor and
release-process material remains under Contributing, with existing URLs intact.

Layout: documentation landing — task navigation within readable prose → card-grid
(https://github.com/changeroa/StyleGallery/blob/main/patterns/grid-repetition/card-grid.md);
scroll owner: document; preserve source order and avoid fixed-width cards or
nested scroll containers. Code and API tables may scroll within their own blocks,
but must not widen the page. Verify 1440px and 390px in both Material palettes.

- Changes to decorator behavior require strong regression coverage.
- Changes to generated spec defaults must be treated as user-facing behavior changes.
- Experimental APIs must be clearly labeled in code and docs.

## Sources

- [Azure Functions Python developer reference](https://learn.microsoft.com/en-us/azure/azure-functions/functions-reference-python)
- [Azure Functions HTTP trigger](https://learn.microsoft.com/en-us/azure/azure-functions/functions-bindings-http-webhook-trigger)
- [Supported languages in Azure Functions](https://learn.microsoft.com/en-us/azure/azure-functions/supported-languages)

## See Also

- [azure-functions-validation — Architecture](https://github.com/yeongseon/azure-functions-validation-python) — Request/response validation pipeline
- [azure-functions-logging — Architecture](https://github.com/yeongseon/azure-functions-logging-python) — Structured logging with contextvars
- [azure-functions-doctor — Architecture](https://github.com/yeongseon/azure-functions-doctor-python) — Pre-deploy diagnostic CLI
- [azure-functions-scaffold — Architecture](https://github.com/yeongseon/azure-functions-scaffold-python) — Project scaffolding CLI
- [azure-functions-langgraph — Architecture](https://github.com/yeongseon/azure-functions-langgraph-python) — LangGraph agent deployment

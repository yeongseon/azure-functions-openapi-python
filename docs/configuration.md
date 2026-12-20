---
description: "Configure azure-functions-openapi: OpenAPI version, metadata, documentation routes, security schemes and optional Swagger UI sign-in."
---

# Configuration

For opt-in public-client Entra authorization-code sign-in, see
[Swagger OAuth setup](swagger-oauth.md), including PKCE, scopes and callback routing.

This guide covers configuration points across:

- `@openapi` decorator parameters
- OpenAPI version selection (`3.0.0` vs `3.1.0`)
- spec generation options
- Swagger UI rendering options
- security scheme setup

## `@openapi` parameters

`@openapi(...)` is the primary configuration surface.

### Metadata fields

| Parameter | Type | Purpose |
| --- | --- | --- |
| `summary` | `str` | Short operation summary in Swagger UI |
| `description` | `str` | Long operation description (Markdown supported) |
| `tags` | `list[str] \| None` | Group operations in docs; defaults to `['default']` |
| `operation_id` | `str \| None` | Custom operation ID; sanitized to safe identifier |

### Routing and protocol fields

| Parameter | Type | Purpose |
| --- | --- | --- |
| `route` | `str \| None` | Override documented path (for example `/api/items/{id}`) |
| `method` | `str \| None` | Force HTTP method used in spec (`get`, `post`, etc.) |
| `parameters` | `list[dict] \| None` | OpenAPI Parameter Objects for path/query/header/cookie |

### Security fields

| Parameter | Type | Purpose |
| --- | --- | --- |
| `security` | `list[dict[str, list[str]]] \| None` | Operation-level security requirements |
| `security_scheme` | `dict[str, dict] \| None` | Security schemes merged into `components.securitySchemes` |

### Body and response fields

Prefer the **unified** `requests` / `responses` parameters. Each accepts either
a Pydantic model class or a raw schema dict.

| Parameter | Type | Purpose |
| --- | --- | --- |
| `requests` | `type[BaseModel] \| dict \| None` | Unified request body — model (like `request_model`) or raw schema dict (like `request_body`) |
| `request_body_required` | `bool` | Whether the request body is required; defaults to `True` |
| `responses` | `type[BaseModel] \| dict[int, dict] \| None` | Unified responses — model (typed `200` schema) or a status-code map (like `response`) |

#### Removed from `@openapi` (issue #285)

These discrete parameters were **removed** from `@openapi`. Use the unified
`requests` / `responses` parameters instead. They remain available on
`register_openapi_metadata()` for programmatic registration.

| Removed parameter | Type | Replacement |
| --- | --- | --- |
| `request_model` | `type[BaseModel] \| None` | `requests=Model` |
| `request_body` | `dict \| None` | `requests={...}` |
| `response_model` | `type[BaseModel] \| None` | `responses=Model` |
| `response` | `dict[int, dict] \| None` | `responses={...}` |

!!! warning
    A model passed to `requests` / `responses` must be a Pydantic `BaseModel`
    class; pass a `dict` for raw schemas.

!!! note "Typed success body plus extra status codes"
    A model-derived success schema *and* extra status codes are expressed with a
    single `responses=` map: give each status either a Pydantic model or an
    explicit Response Object (with `content.schema`). See the
    [migration guide](migration/unified-params.md).

## Parameter examples

### Metadata and route

```python
@openapi(
    summary="Get product",
    description="Returns one product by id.",
    tags=["Products"],
    operation_id="getProduct",
    route="/api/products/{id}",
    method="get",
)
```

### Parameters

```python
@openapi(
    summary="Get product",
    method="get",
    parameters=[
        {
            "name": "id",
            "in": "path",
            "required": True,
            "schema": {"type": "integer"},
        },
        {
            "name": "locale",
            "in": "query",
            "required": False,
            "schema": {"type": "string", "default": "en-US"},
        },
    ],
)
```

### Route inline constraints

Azure route templates may constrain a segment inline. A constrained segment is
normalized into the OpenAPI path plus a required path parameter, because OpenAPI
matches a template variable to a parameter **by name** — leaving `{id:int}` in
the path would describe a different endpoint than the one the runtime serves.

```python
@openapi(summary="Get item", method="get", route="items/{id:int}")
```

produces the path `/api/items/{id}` and this parameter:

```json
{ "name": "id", "in": "path", "required": true, "schema": { "type": "integer" } }
```

The supported Azure route-template subset is:

- literal segments, including dotted static segments such as `v1.0/items`
- required variables such as `{id}`
- required `int` and `alpha` constraints

| constraint | schema | notes |
| --- | --- | --- |
| `:int` | `{"type": "integer"}` | |
| `:alpha` | `{"type": "string"}` | No `pattern` is emitted. `alpha` constrains Azure's routing, not the value's format, so a pattern would assert a payload contract the runtime does not enforce. |

All other Azure route-template syntax is unsupported. This includes optional
parameters (`{id?}`, `{id:int?}`), catch-all parameters (`{*rest}`), and every
other constraint, including `guid`, `bool`, `datetime`, `long`, `float`,
`double`, `decimal`, `min`, `max`, `range`, `length`, `minlength`, `maxlength`,
and `regex(...)`. These forms are rejected instead of being weakened to a
required plain string.

An authored route that is visible to `@openapi` raises `ValueError` immediately.
If the route is resolved later from a scanned `FunctionApp` binding,
`strict=True` raises during generation; non-strict generation follows the
existing malformed-operation convention by skipping that operation and
recording an `operation-skipped` structured warning.

**Precedence.** An explicit `parameters` entry always wins. If it declares a
schema that disagrees with the route constraint, the explicit schema is kept and
the disagreement is reported — as a warning normally, and as an error under
`strict=True`. An explicit entry with no `schema` adopts the constraint's.

### Request/response models

For model declarations, raw-schema alternatives and status-code maps, use
[Request and response schema styles](usage.md#request-and-response-schema-styles).
The [migration guide](migration/unified-params.md) covers replacing the removed
decorator arguments with `requests=` and `responses=`.

If you explicitly register a bodyless method such as GET or HEAD with a request
model or raw request schema, generation omits the body and reports a
`schema-substitution` warning. With `strict=True`, it raises
`OpenAPISpecConfigError`. When a route automatically expands to multiple methods,
omitting the body for bodyless methods is expected and produces no such warning.

Explicit model conversion failures are operation-attributed. With
`strict=True`, generation raises and preserves the conversion exception as the
cause; the error identifies the method, normalized emitted path (including the
configured route prefix), function or registry identity, and whether the failure
occurred in the request body or a response status. In non-strict mode, generation
keeps the existing generic-schema/default-response fallback and records a
`schema-substitution` `SpecWarning` whose optional `method`, `path`, and
`location` fields carry the same context.

## OpenAPI version selection

Supported versions:

- `OPENAPI_VERSION_3_0` (`"3.0.0"`)
- `OPENAPI_VERSION_3_1` (`"3.1.0"`)
- `OPENAPI_VERSION_3_2` (`"3.2.0"`)

For guidance on choosing a version for downstream consumers such as Azure API
Management, see the [OpenAPI version FAQ](faq.md#openapi-30-vs-31-vs-32-which-one-should-i-use).

```python
from azure_functions_openapi import OPENAPI_VERSION_3_1, get_openapi_json

json_spec = get_openapi_json(
    title="Catalog API",
    version="2026.03",
    openapi_version=OPENAPI_VERSION_3_1,
)
```

### What changes in 3.0 mode

OpenAPI 3.0 predates JSON Schema 2020-12 and cannot express `type: [T, "null"]`
or a bare nullable `$ref`/union the way 3.1/3.2 can, so generation rewrites
nullable fields to the 3.0 `nullable: true` idiom — inlining a nullable
model reference's own content (rather than `allOf`-wrapping the `$ref`) and
attaching `nullable` directly to one branch of a nullable multi-type union,
so the result is not just structurally valid but actually accepts a `null`
value under real OpenAPI 3.0 tooling.

The `nullable` idiom is used only where it accepts `null` exactly as the original
did. A nullable union it cannot reach (a union of references, a `oneOf`, an `allOf`
conjunct), one where it would exempt a `type` or constraint that sits beside the
union, or one whose null members would answer differently for `null` (a null member
with constraints of its own, or several null members under a `oneOf`), is written
instead as a union that keeps every null member as its own branch. A null member can only
ever match `null`, so the branch is what it says about `null`: `nullable: true` with
`enum: [null]` when it accepts `null`, the same with `not: {}` when it does not (it then
matches nothing, and still holds its place in the count), and the annotations that describe
the member (`title`, `description`, a `default` of `null`, `example(s)`, `x-` extensions);
nothing else of it needs to be written, so nothing that 3.0 does not allow can come
with it. Only when what it says about `null` depends on a reference that cannot be resolved
(an external reference, a missing component) is that answer a guess, and the branch is made
of what decides it instead (its `enum`, `const`, `allOf`, `anyOf`, `oneOf` and `not`). A
reference in such a branch keeps its place only when it is a component (read from its
percent-decoded pointer, so an encoded `%2F` makes it a pointer) or an absolute URI that the
member does not declare as one of its own `$id` values; any other (a pointer into a schema,
a fragment that is relative to an `$id`, a relative path, a URI that an `$id` of the member
declares) could point into what the branch does not keep, and is dropped and reported as a
`version-downgrade-drop`, which strict generation refuses. The fallback keeps the union
keyword, so `oneOf` still requires exactly one match, however many branches accept null. A
non-null branch that 3.0 tools read differently for
`null` than 2020-12 does (a referenced schema with a `discriminator`, which 3.0
validators enforce, or a nested reference whose sibling keys the specification
ignores and validators built on JSON Schema apply) is joined with the `null` schema,
or with a conjunct that rules `null` out, so it answers as it did in every reading.
A `discriminator` on a schema that accepts only `null` is dropped, because it
discriminates nothing and 3.0 would enforce it. A nullable union that is the only other member of
a nullable union stays a member, and is rewritten on its own, rather than being
merged into the outer union. Keys beside the union that reject null make the null
branches unreachable. Pointers into a component (`#/components/schemas/Meta/properties/p`,
percent-escapes and `~0`/`~1` included) are followed. An answer that depends on a
reference the conversion cannot resolve (an external reference, a missing component) is
a guess, because `not` and `oneOf` turn an assumption around, and the conversion never
builds on one: a rejection that rests on it does not drop the null branches, a union that
consulted it is written with every branch kept instead of with the `nullable` idiom, a
discriminator is not carried on its strength, and a branch that consulted it is not
joined with a null schema but loses the discriminators that 3.0 enforces and 2020-12
ignores, so that it answers as the original does whatever the reference leads to.
A boolean schema (`true` or `false`) in `allOf`, `anyOf`, `oneOf`, `not`, `properties` or
`$defs` is written as `{}` or `{"not": {}}`, because 3.0 has no boolean schemas, and an
`enum` is written without repeated members (an empty one as `not: {}`), because 3.0 requires
its members to be unique and at least one.
A `discriminator` is annotation-only in 3.1 but enforced by 3.0 validators (they reject
`null` and any object without the property), so it is only carried where it cannot
change what is accepted: with at least two non-null members, none of which accepts
null, it stays with them and the null branches sit outside its scope. Otherwise it
discriminates nothing and is not carried, which includes a `discriminator` beside a
reference that is moved into an `allOf`. A reference with sibling constraints stays
in an `allOf` branch rather than mixing its raw constraints with converted, inlined
content.
When a field's own keys meet those of an inlined bare reference, annotations such
as `description` describe the field, size bounds keep the tighter value, and other
shared constraints are kept in `allOf`. Numeric bounds and their exclusivity flags
are kept together: when both sides declare a lower or upper bound family, the
field's family is retained as a separate `allOf` conjunct, so neither side is lost.
`additionalProperties` means "the properties this schema does not declare", so the
object keys (`properties`, `additionalProperties`) stay with the declarations they were
written beside in the same way, unless both sides declare them alike.
If the referenced schema carries a `discriminator`, those conjuncts go in an outer
`allOf` beside the merged schema, because 3.0 validators enforce a discriminator that
sits beside an `allOf`.

A `nullable: true` in an input schema is read the way the 3.1 conversion reads it, as
accepting `null`, not the way a 3.1 validator ignores an unknown keyword; the
conversion keeps what that reading accepts, so a `oneOf` of a `nullable` member and
an explicit null member rejects `null` in every version.

A `type` array without `null` (for example `type: [string, integer]`, which
validation producers use for error locations) is rewritten to an `anyOf` of
single-type schemas, and sibling keywords stay on the schema. An `array` branch
gains an empty `items`, because OpenAPI 3.0 requires one; a nullable union
carries `nullable` on its first branch, so `null` is still accepted; and a
`$ref` beside the array moves into `allOf`, because OpenAPI 3.0 ignores the
siblings of a reference. A multi-type `type` array that conversion cannot
rewrite faithfully, such as one beside a `discriminator`, stays in the document.
Like an `anyOf` with a `null` branch that conversion could not normalize, it is
reported as a structured `version-downgrade-drop`
warning (visible via `generate_openapi_report()` or the CLI's
`--fail-on-warnings`) and raises `OpenAPISpecConfigError` under `strict=True`.
These rewrites and the check cover every inline schema, including the schemas
of response headers.

Conversion drops the following keywords that OpenAPI 3.0 does not define and
reports each occurrence through `version-downgrade-drop` (or raises through the
same strict-mode error above):

| Dropped keywords | Constraint lost |
| --- | --- |
| `propertyNames` | Restrictions on object key names, including constrained Pydantic dict keys |
| `if`, `then`, `else` | Conditional constraints |
| `contains`, `minContains`, `maxContains` | Requirements and counts for matching array elements |
| `unevaluatedProperties`, `unevaluatedItems` | Restrictions on unevaluated properties or elements |
| `dependentRequired`, `dependentSchemas` | Dependent property requirements and object constraints |

Each message names the keyword and its original JSON-pointer-like schema path
(escaping `~` as `~0` and `/` as `~1`). Components include `Schema 'Name':`;
inline schemas include the method, emitted route and operation slot, for example
`POST /api/config requestBody.content.application/json.schema/properties/flags/propertyNames`.
A dropped keyword that holds schemas of its own (for example a `propertyNames`
with an `if` inside) is reported together with the occurrences nested in it.
Removal and reporting use one preparation traversal before nullable collapsing or
tuple approximation can relocate or revisit predicates. It covers properties,
items, prefix items, additional properties, pattern-property values, combinator
members, `not` and `$defs`, for both components and inline operation schemas.
This is a scoped conversion policy, not a general audit of all JSON Schema keywords.
OpenAPI 3.1 and 3.2 output is unchanged.

A schema that accepts only `null` (`type: "null"`, or a union of nothing but null
members) becomes `enum: [null]` with `nullable: true`. A type-less `nullable`
schema would accept every value in OpenAPI 3.0, and a `not` over it would then
reject every value. An `enum` or `const` beside it is intersected with that: a
list that includes `null` narrows to it, and one that excludes `null` leaves a
schema that accepts nothing, as the original does.

Numeric exclusive bounds become boolean modifiers of `minimum` or `maximum`.
When both forms are present, conversion keeps the stricter bound; equal bounds
stay exclusive. An `enum` beside `const` is intersected using JSON Schema equality
(booleans are distinct from numbers). A conflicting pair remains unsatisfiable
by retaining both predicates with `allOf`. When the `enum` it meets is empty, which
OpenAPI 3.0 does not allow, the contradiction is written as `not: {}` instead.

A heterogeneous `tuple[...]` (differing item types per position) has no
positional representation in OpenAPI 3.0 at all: it is approximated as
`items.anyOf`, which accepts the right set of values but can no longer
enforce *which* type belongs at *which* position. `strict=True` raises
`OpenAPISpecConfigError` instead of silently shipping that approximation;
non-strict generation emits the best-effort schema plus a structured
`version-downgrade-drop` warning (visible via `generate_openapi_report()` or
the CLI's `--fail-on-warnings`). A tuple whose positions all share the
identical type (e.g. `tuple[int, int]`) is unaffected — a plain `items`
schema already describes it faithfully. A tuple with a reachable open tail is
the exception described below: its tail is unconstrained, so a constrained
prefix is approximated as `items: {}` and reported.

For `prefixItems` with `items: false`, conversion caps `maxItems` at the prefix
length, retaining a tighter existing cap. When `items` is a schema, it also
constrains additional positions: plain `items` is exact when every prefix schema
matches that tail schema. Otherwise, the tail joins `items.anyOf` and the same
positional-loss warning (or strict error) applies. A tail that a `maxItems` at or
below the prefix length makes unreachable is ignored. An absent or `true` tail is
open: when reachable, it contributes an unconstrained schema. If any prefix
position is constrained, conversion emits `items: {}` and reports the same
positional loss (or raises in strict mode), because retaining a uniform prefix
schema would incorrectly restrict the tail. An empty prefix, or one whose schemas
constrain nothing (`true`, `{}`, or only annotations such as `title`), with an open
tail remains unconstrained without a positional-loss warning.

Boolean `items: true` becomes `items: {}`. Without a prefix, `items: false`
becomes `items: {not: {}}`, preserving its rejection of every array element;
closed prefixes retain the cap logic above. Every converted schema with
`type: array` and no `items` gains `items: {}`, including nullable arrays and
arrays left item-less after dropping `contains`. Filling a missing `items` adds
no restriction and no warning; dropping `contains` still reports its own loss.
These rules apply recursively to inline operation schemas and components.
Non-array schemas do not gain `items`, and an `items` schema that is already
present is kept, apart from the tuple conversions above (a typed tail still joins
`items.anyOf`). When a nullable union refers to an array, an `items` that this
conversion would synthesize for it (the fill for a missing `items`, or an open tuple
tail) never displaces an `items` that the surrounding schema declares; an `items`
that the referenced schema itself declares, including `true`, keeps following the
existing merge of the two schemas' keys.
OpenAPI 3.1 and 3.2 output is unchanged.

Legacy array-valued `items` is normalized to `prefixItems` before this same tuple
conversion runs. Its sibling `additionalItems`, when present, becomes `items`:
a schema remains a schema, `false` remains `false`, and an absent tail remains
absent. Thus homogeneous matching, positional-loss warnings and closed-prefix
`maxItems` caps follow exactly the same rules as authored `prefixItems`.

A nullable field that refers back to its own model, directly or through
another model (e.g. a tree/linked-list node whose "next" is
`Optional[SameModel]`), has one level of the self-reference inlined, and the
recursive edge one level deeper keeps the reference inside a union with a
`null`-only branch. OpenAPI 3.0 cannot mark a bare `$ref` nullable, but it can
express that union, so `null` is accepted at every level exactly as in 3.1 and
nothing is reported.

### What changes in 3.1 / 3.2 mode

- nullable schemas are converted from `nullable: true` to `type: [<type>, "null"]`
- `example` values are normalized to `examples`

3.2.0 is a backward-compatible superset of 3.1.0 and reuses the same JSON
Schema 2020-12 conversions. This library emits a valid 3.2.0 document and
supports 3.2-only constructs (the **querystring** parameter — see below —
non-standard HTTP methods via `additionalOperations`, the `query` HTTP method,
and streaming media types via `itemSchema`). Note that some
viewers — including the bundled Swagger UI — may not yet render 3.2.0 documents.

### Nullable fields side by side (3.0 vs 3.1/3.2)

One Pydantic model with an optional scalar and an optional nested model,
generated for each target version:

```python
class Address(BaseModel):
    city: str


class Profile(BaseModel):
    user_id: int
    nickname: str | None = None
    address: Address | None = None
```

Pydantic itself always emits the JSON Schema 2020-12 form (`anyOf` with a
`{"type": "null"}` branch). `generate_openapi_spec()` keeps that form for 3.1 and
3.2, and rewrites it for 3.0 through the same conversion path described above. The
`Profile.properties` excerpt for each version (the `Address` component is the same
plain object schema in all three):

**OpenAPI 3.0.0** (`nullable: true`, nested model inlined):

```json
{
  "nickname": {"default": null, "title": "Nickname", "nullable": true, "type": "string"},
  "address": {
    "properties": {"city": {"title": "City", "type": "string"}},
    "required": ["city"],
    "title": "Address",
    "type": "object",
    "nullable": true,
    "default": null
  }
}
```

**OpenAPI 3.1.0 and 3.2.0** (JSON Schema 2020-12 union with a `null` branch):

```json
{
  "nickname": {"anyOf": [{"type": "string"}, {"type": "null"}], "default": null, "title": "Nickname"},
  "address": {"anyOf": [{"$ref": "#/components/schemas/Address"}, {"type": "null"}], "default": null}
}
```

Intentional differences — they are different schema dialects, not a bug in either:

- 3.0 uses the OpenAPI Schema Object's own `nullable` keyword and has no
  `{"type": "null"}`; 3.1 and 3.2 use JSON Schema 2020-12 and have no `nullable`.
- A bare `$ref` cannot carry `nullable` in 3.0, so the optional `Address` is
  inlined there (`nullable: true` sits beside its `type`); 3.1/3.2 keep the shared
  `$ref` inside `anyOf`.
- The 3.2.0 output is identical to 3.1.0 for these schemas, which is what the
  "superset of 3.1" statement predicts; the regression test asserts this for the model above
  rather than for every possible schema.
- Both forms accept `null` and the populated value under the matching validator
  (OAS 3.0 or OAS 3.1), which the test also checks.

Verified offline by `tests/test_nullable_version_comparison.py`, which regenerates
these excerpts and fails if this page drifts from the real output.

### Querystring parameters (3.2 only)

OpenAPI 3.2 introduces the `querystring` parameter location, which describes the
**entire** query string as a single schema-backed value instead of enumerating
individual `query` parameters. Pass a Pydantic model or a raw JSON Schema dict
via `querystring=`:

```python
from pydantic import BaseModel


class SearchQuery(BaseModel):
    q: str
    limit: int = 10


@openapi(
    method="get",
    querystring=SearchQuery,
    # querystring_media_type defaults to application/x-www-form-urlencoded
)
@app.route(route="search", methods=["GET"])
def search(req): ...
```

This emits a single `in: querystring` parameter whose content schema is derived
from the model. Constraints enforced at generation time:

- `querystring` is only valid when `openapi_version="3.2.0"`; using it under
  3.0/3.1 raises `OpenAPISpecConfigError`.
- An operation may declare **at most one** querystring parameter.
- A querystring parameter **must not** coexist with any `in: query` parameter
  in the same operation.

The raw `parameters=[{"in": "querystring", "content": {...}}]` escape hatch is
also supported for callers who need full control over the media type or schema.

For the exact generated parameter object and the query string a client should send,
see the [Querystring Encoding example](examples/querystring_encoding.md).

## Spec generation options

### `generate_openapi_spec(...)`

Use this when you need an in-memory dict:

```python
spec = generate_openapi_spec(
    title="Catalog API",
    version="2026.03",
    description="Catalog service",
    security_schemes={"BearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}},
)
```

### `get_openapi_json(...)` and `get_openapi_yaml(...)`

Use these for endpoint responses or file output:

```python
json_text = get_openapi_json(title="Catalog API", version="2026.03")
yaml_text = get_openapi_yaml(title="Catalog API", version="2026.03")
```

!!! note
    Both functions return strings. Create `func.HttpResponse` yourself when serving them from Azure Functions routes.

## Swagger UI customization

`render_swagger_ui(...)` parameters:

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `title` | `str` | `API Documentation` | Browser tab title |
| `openapi_url` | `str` | `/api/openapi.json` | URL to the OpenAPI endpoint |
| `custom_csp` | `str \| None` | `None` | Replace default Content Security Policy |
| `enable_client_logging` | `bool` | `False` | Log API responses in browser console |
| `asset_base_url` | `str` | Pinned jsDelivr directory | Caller-hosted directory for the pinned CSS and JavaScript; root-relative or absolute HTTPS |

Example:

```python
return render_swagger_ui(
    title="Catalog API Docs",
    openapi_url="/api/openapi.json",
    enable_client_logging=True,
)
```

Custom CSP example:

```python
custom_csp = "default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net"
return render_swagger_ui(custom_csp=custom_csp)
```

### Documentation without public CDN access

Host the exact `swagger-ui.css` and `swagger-ui-bundle.js` files from
`swagger-ui-dist@5.32.4` on your application's origin (for example through your
reverse proxy or a static-file handler). Then configure either public facade:

```python
register_openapi_routes(app, title="Catalog API", version="1.0.0", asset_base_url="/static/swagger")
# Or inside a manually registered docs handler:
return render_swagger_ui(asset_base_url="/static/swagger")
```

The directory is used independently of `route_prefix`; include any host prefix
in the asset path yourself. No asset routes are automatically registered, no
assets are bundled in the wheel, and the server never downloads them on a
documentation request. Browser access to the app is still required: this is
CDN-independent documentation, not a fully disconnected application.

The default CSP removes jsDelivr when a same-origin directory is selected.
An HTTPS mirror such as `https://assets.example/swagger` is also supported;
only its origin is added to script/style/font sources, not to `connect-src`.
Cross-origin assets must send a CORS header permitting your docs origin because
the tags retain `crossorigin="anonymous"`. A `custom_csp` remains caller-owned;
allow the chosen asset origin and use `{nonce}` for the inline initializer.
Invalid sources (including HTTP, protocol-relative URLs, credentials, query
strings, fragments and whitespace) raise `ValueError`, before route registration.

Both files retain SHA-384 Subresource Integrity checks, including on the same
origin. Copy bytes unchanged: minification, injected banners or a different
Swagger UI version will cause the browser to refuse the asset. Obtain the
versioned npm tarball in a network-enabled build environment and publish only
these two files at the configured directory. See the official
[self-hosting instructions](https://swagger.io/docs/open-source-tools/swagger-ui/usage/installation/).
Retain the upstream Apache-2.0 license and applicable notices when redistributing
the files. Coordinate upgrades with this package's pinned version and hashes;
do not point at `latest` or independently upgrade just one file.

## Security scheme configuration

You can define schemes in two places.

### Per-operation in decorator

```python
@openapi(
    summary="Get profile",
    method="get",
    security=[{"BearerAuth": []}],
    security_scheme={
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
    },
)
```

### Global in spec generator

```python
global_schemes = {"ApiKeyAuth": {"type": "apiKey", "in": "header", "name": "X-API-Key"}}

json_spec = get_openapi_json(security_schemes=global_schemes)
```

The generated spec merges global and decorator-defined schemes into `components.securitySchemes`.

## Validation and safety rules

**Specification validation is not runtime request validation.** These checks
run when metadata is registered or a document is generated, not when a client
calls your business endpoint.

| Check | What it checks | What it does not prove |
| --- | --- | --- |
| Metadata registration | Route syntax, operation-ID sanitization, parameter shape and security requirement types | That an incoming request matches a declared model |
| Generation diagnostics (`strict=True`, CLI `--strict`) | Processing failures and built-in consistency checks, such as duplicate operation IDs, path-parameter mismatches and lossy version conversion | Complete OpenAPI conformance or agreement with handler behavior |
| External specification validator | The exported document against the validator's supported OpenAPI version | That the deployed API accepts or returns the documented payloads |
| Runtime validation | Actual request values and handler results, when your handler or an optional validation layer checks them | Enabled merely by passing models to `@openapi` |

During registration, the library validates and sanitizes:

- route paths (`validate_route_path`)
- operation IDs (`sanitize_operation_id`)
- parameter shape (`name` and `in` required)
- security requirement object types

Invalid values raise `ValueError` during decorator registration.

At generation time, built-in spec consistency findings are logged in non-strict
mode and raise `OpenAPISpecConfigError` in strict mode. Not every diagnostic is
a strict-mode error; for example, `unresolved-route` remains non-fatal. The CLI's
`--fail-on-warnings` applies its separate warning gate. See
[structured warnings](api.md#structured-warnings) and
[failure behavior](api.md#failure-behavior) for the exact contracts.

Passing `requests=Model`, `responses=Model`, `path=Model` or `headers=Model`
describes schemas only. It does not call the model on incoming data, serialize
the handler's return value, or install automatic `400`/`422` responses. For
example, a required field in the spec does not make a handler reject a missing
field. Keep parsing and error handling in your handler, or use the optional
[runtime Validation integration](integrations.md#validation). Discovering that
companion's metadata describes its existing behavior; the scan does not install
runtime validation either.

For document-conformance commands, see
[Validate generated output](cli.md#validate-generated-output). For evidence of
runtime behavior, invoke the actual handler and test the hosted endpoint;
a valid specification alone is not that evidence.

## Cross-links

- [Usage](usage.md)
- [API Reference](api.md)
- [CLI](cli.md)
- [FAQ](faq.md)
- [Troubleshooting](troubleshooting.md)

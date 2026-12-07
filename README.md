# Azure Functions OpenAPI

[![PyPI](https://img.shields.io/pypi/v/azure-functions-openapi.svg)](https://pypi.org/project/azure-functions-openapi/)
[![CI](https://github.com/yeongseon/azure-functions-openapi-python/actions/workflows/ci-test.yml/badge.svg)](https://github.com/yeongseon/azure-functions-openapi-python/actions/workflows/ci-test.yml)
[![Docs](https://img.shields.io/badge/docs-yeongseon.dev-blue)](https://yeongseon.dev/azure-functions-python/openapi/)

Read this in: [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

**Make native Azure Functions HTTP APIs discoverable.** Add OpenAPI documentation
and Swagger UI to Python v2 `func.FunctionApp` handlers without replacing Azure
routing or input/output bindings. For teams maintaining native Functions APIs,
the contract lives next to the handler instead of in a separate handwritten spec.

Part of the **Azure Functions Python DX Toolkit**, with downstream recipes in
[azure-functions-cookbook-python](https://github.com/yeongseon/azure-functions-cookbook-python).

## Why this exists

Consumers need to discover routes, payloads and responses before calling your
API. This library combines registered metadata with discovered Azure bindings
to generate a document they can browse or use with client-generation tools.
It does **not** check whether a handler obeys that document at runtime.

## Installation

Use Python **3.11–3.14** in an activated virtual environment:

```bash
pip install azure-functions-openapi
```

Azure Functions and Pydantic v2 install as required dependencies. Keep
`azure-functions-openapi` in your Function App's `requirements.txt`.

## Quick Start

Save this complete example as `function_app.py`:

```python
import json

import azure.functions as func
from pydantic import BaseModel

from azure_functions_openapi import (
    openapi,
    register_openapi_routes,
)

app = func.FunctionApp()


class HelloResponse(BaseModel):
    message: str


@openapi(summary="Say hello", responses=HelloResponse)
@app.route(route="http_trigger", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
def http_trigger(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse(
        json.dumps({"message": "Hello, Azure!"}),
        mimetype="application/json",
    )


register_openapi_routes(app, title="Sample API", version="1.0.0")
```

Route and method are inferred from `@app.route`; do not repeat them in `@openapi`.
The explicit helper registers ordinary JSON, YAML and Swagger UI GET routes.

Save `host.json` in the same directory:

```json
{"version": "2.0"}
```

Save `local.settings.json` for local development:

```json
{"IsEncrypted": false, "Values": {"FUNCTIONS_WORKER_RUNTIME": "python"}}
```

With [Azure Functions Core Tools v4](https://learn.microsoft.com/en-us/azure/azure-functions/functions-run-local)
installed and your virtual environment activated, run:

```bash
func start
```

Open **http://localhost:7071/api/docs** to see `POST /api/http_trigger` in Swagger UI.
In another terminal:

```bash
curl -s -X POST http://localhost:7071/api/http_trigger
curl -s http://localhost:7071/api/openapi.json
```

The handler returns:

```json
{"message": "Hello, Azure!"}
```

The real generated document contains this operation (excerpt):

```json
{
  "summary": "Say hello",
  "description": "",
  "operationId": "post_http_trigger",
  "tags": ["default"],
  "responses": {
    "200": {
      "description": "Successful Response",
      "content": {
        "application/json": {
          "schema": {"$ref": "#/components/schemas/HelloResponse"}
        }
      }
    }
  }
}
```

It appears under `paths["/api/http_trigger"]["post"]`; the full document includes the
model schema and OpenAPI version `3.1.0`. YAML is at `/api/openapi.yaml`.

**Verification:** this exact app ran locally with Python 3.11, PyPI **0.32.1**,
and Core Tools **4.8.0**. JSON/YAML/HTML routes returned successfully and the
browser rendered the operation. The audited `main` was also 0.32.1. No Azure
deployment or authentication enforcement was tested in this documentation pass.

Anonymous documentation is for local demonstration. Review
[production exposure](docs/security.md#protecting-documentation-routes) before deployment.
For manual routes, multiple response codes and troubleshooting, continue with
the [full Quickstart](docs/getting-started.md).

## What it does

- `@openapi` metadata next to handlers, with optional return-type/docstring inference
- Generated OpenAPI **3.0.0**, **3.1.0**, or **3.2.0** in JSON and YAML
- Swagger UI with browser security headers and configurable assets
- Pydantic v2 and raw JSON Schema request, response and parameter descriptions
- Build-time specification export with the CLI
- Optional discovery of companion endpoint metadata; see [verified integrations](docs/integrations.md)

### How it fits together

App bindings and endpoint metadata → discovery → `OpenAPIRegistry` → schema
compilation → JSON/YAML. Swagger UI downloads the spec in the browser; it does
not read the registry. See [Core Concepts](docs/concepts.md) and
[Architecture](docs/architecture.md).

## FastAPI comparison

Choose this package for **native `FunctionApp` handlers and bindings**. Keep
FastAPI's own routing, validation and OpenAPI generator for a FastAPI app hosted
through Azure's `AsgiFunctionApp`. This package is **not a FastAPI compatibility
layer** and does not inspect its nested router or add middleware/dependency
injection. Native binding arguments do not automatically become FastAPI endpoint
arguments. No comparative cold-start or import-time benchmark is claimed.

See the [official ASGI sample](https://github.com/Azure-Samples/fastapi-on-azure-functions)
(archived) and [`AsgiFunctionApp` reference](https://learn.microsoft.com/en-us/python/api/azure-functions/azure.functions.asgifunctionapp).

## Scope

Python v2 decorator-model HTTP handlers, including registered Blueprints, are
the target. The legacy `function.json` v1 model is not supported.

## What this package does not do

It does not parse/validate incoming payloads, serialize handler results,
authenticate callers, scaffold projects or own deployment. OpenAPI security
declarations **never enforce authentication**. Optional
[Validation and Scaffold integrations](docs/integrations.md) have separate roles.

## SDK Compatibility

The interpreter-aware SDK constraints are `azure-functions>=1.21.0,<2.0.0`
on Python 3.11–3.12 and `>=1.21.0,<3.0.0` on Python 3.13–3.14.
CI exercises 1.21.0, 1.24.0 and the latest supported 1.x on Python 3.11,
latest 1.x on 3.12, and 2.x on 3.13/3.14. See
[installation](docs/installation.md), [discovery boundaries](docs/architecture.md#how-route-discovery-works),
and [CI configuration](.github/workflows/ci-test.yml).

## CLI Quick Start

After saving the app above, export without starting a host:

```bash
azure-functions-openapi generate --app function_app:app --title "Hello API" --pretty --output openapi.json
```

The [CLI Guide](docs/cli.md) covers YAML, project TOML settings, explicit flag
precedence, isolation and warning policy. Importing an app executes its module
code. See [Route Prefix](docs/route-prefix.md) for custom/empty prefixes and opt-in
host configuration resolution; changing a spec prefix does not configure Azure.

## Before / After

The [Usage Guide](docs/usage.md) shows model and raw-schema alternatives,
metadata inference and multiple response codes. No handwritten duplicate spec
is needed, but the handler must still implement the documented behavior.

### Verify locally and on Azure

The local check above is reproducible without a cloud account. For deployment
and remote verification, follow the [Deployment Guide](docs/deployment.md).
Past deployment evidence is not a claim that this documentation pass called Azure.

## Demo

These existing captures come from the representative **webhook_receiver**
example, not the hello Quickstart:

### Generated Spec Result

![Generated webhook receiver specification](docs/assets/webhook_receiver_openapi_spec_preview.png)

### Swagger UI Result

![Webhook receiver in Swagger UI](docs/assets/webhook_receiver_openapi_swagger_ui_preview.png)

## When to use

Use it to document existing native Functions APIs, expose a browser explorer,
or export specs for downstream tooling. Do not use it as runtime validation or
an authentication gateway, or to replace an ASGI application's own generator.

## Documentation

- [Documentation site](https://yeongseon.dev/azure-functions-python/openapi/)
- [Installation](docs/installation.md) · [Quickstart](docs/getting-started.md) · [Core Concepts](docs/concepts.md)
- [Usage](docs/usage.md) · [API Reference](docs/api.md) · [CLI](docs/cli.md)
- [Configuration](docs/configuration.md): caller-hosted Swagger assets and raw schema options
- [Security](docs/security.md): documentation access and function-key forwarding
- [Swagger OAuth](docs/swagger-oauth.md): PKCE sign-in configuration, not API auth enforcement
- [Producer Guide](docs/extending/producer-guide.md) · [Examples](examples/README.md)

## Ecosystem

Each package has a separate responsibility and release cadence:

| Package | Role |
| --- | --- |
| **azure-functions-openapi** | OpenAPI generation and Swagger UI |
| [azure-functions-validation](https://github.com/yeongseon/azure-functions-validation-python) | Runtime request/response validation and serialization |
| [azure-functions-db](https://github.com/yeongseon/azure-functions-db-python) | SQLAlchemy integration helpers |
| [azure-functions-langgraph](https://github.com/yeongseon/azure-functions-langgraph-python) | LangGraph deployment adapter |
| [azure-functions-scaffold](https://github.com/yeongseon/azure-functions-scaffold-python) | Project scaffolding CLI |
| [azure-functions-logging](https://github.com/yeongseon/azure-functions-logging-python) | Structured logging |
| [azure-functions-doctor](https://github.com/yeongseon/azure-functions-doctor-python) | Pre-deploy diagnostics |
| [azure-functions-cookbook](https://github.com/yeongseon/azure-functions-cookbook-python) | Runnable downstream recipes |

## For AI Coding Assistants

[llms.txt](llms.txt) and [llms-full.txt](llms-full.txt) summarize the package.
Use [AGENTS.md](AGENTS.md) for contribution rules and
[browser testing prerequisites](BROWSER_TESTING.md) for contributor checks.

## Contributing

Follow the [Contributing Guide](CONTRIBUTING.md) and reference an issue before
opening a PR. Check assignments, discussion and existing PRs before starting.
Unclaimed issues may be started without prior approval; a coordination comment
is welcome, not required. Issues labeled
[good first issue](https://github.com/yeongseon/azure-functions-openapi-python/labels/good%20first%20issue)
or [help wanted](https://github.com/yeongseon/azure-functions-openapi-python/labels/help%20wanted)
are reserved for outside human-led contributions.

## Disclaimer

Independent community project; not affiliated with, endorsed by or maintained
by Microsoft. Azure and Azure Functions are Microsoft trademarks.

## License

[MIT](LICENSE)

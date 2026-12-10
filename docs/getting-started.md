---
description: "Quickstart: decorate an Azure Functions Python HTTP handler, serve the OpenAPI JSON, YAML and Swagger UI, and export the spec from the CLI."
---

# Getting Started

This quickstart takes you from zero to a working Azure Functions API with:

- a documented HTTP endpoint (`@openapi`)
- generated OpenAPI JSON and YAML routes
- Swagger UI route

## Prerequisites

Before you begin, make sure you have:

- Python 3.11–3.14 and an activated virtual environment
- Azure Functions Core Tools v4
- A new local directory (no Azure account needed)

!!! warning
    `azure-functions-openapi` targets the Azure Functions Python v2 decorator model. It does not support the legacy `function.json` model.

## Install dependencies

```bash
pip install azure-functions-openapi
```

Azure Functions and Pydantic v2 are required dependencies and install with the
package. This first run was verified with PyPI **0.32.1**, Python **3.11** and
Core Tools **4.8.0**, using only a local host. The audited `main` was also 0.32.1.

## Create your first documented endpoint

Add a file like `function_app.py`:

```python
import json

import azure.functions as func
from pydantic import BaseModel

from azure_functions_openapi import openapi, register_openapi_routes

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
```

!!! note "Response parameters here"
    `responses=HelloResponse` describes the `200` JSON schema; the handler still
    constructs its own response. The decorator does not validate or serialize it.
    See [schema styles](usage.md#request-and-response-schema-styles) for additional
    statuses, raw schemas and request models.

## Add spec endpoints

The opt-in helper registers the JSON, YAML, and Swagger UI routes on your
existing `FunctionApp`:

```python
register_openapi_routes(app, title="Sample API", version="1.0.0")
```

Pass the same `route_prefix` configured in `host.json` when it differs from
the default `/api`, or read it without duplicating it by opting into
`route_prefix=resolve_route_prefix(Path(__file__).with_name("host.json"))`.
Import `Path` from `pathlib` and `resolve_route_prefix` from the package root;
see [Resolving the prefix](route-prefix.md#resolving-the-prefix-from-hostjson-opt-in)
for precedence and the app-setting override. The default remains `/api`.
Use `enabled=False` to register nothing where runtime documentation must stay unavailable.

### Manual alternative

You can instead add JSON and YAML routes directly:

Import `get_openapi_json`, `get_openapi_yaml`, and `render_swagger_ui` from
`azure_functions_openapi` for this alternative. Choose either manual routes or
the helper, not both; they register the same paths.

!!! warning "Choose documentation-route access deliberately"
    The `AuthLevel.ANONYMOUS` routes below expose the OpenAPI JSON/YAML and
    Swagger UI publicly after deployment. The spec discloses endpoint shapes,
    schemas, and security scheme names. Anonymous access is convenient for
    local development, but production exposure should be a deliberate decision;
    see [Protecting documentation routes](security.md#protecting-documentation-routes).

```python
@app.function_name(name="openapi_json")
@app.route(route="openapi.json", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def openapi_json(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse(
        get_openapi_json(
            title="Hello API",
            version="1.0.0",
            description="OpenAPI spec for Hello API",
            app=app,
        ),
        mimetype="application/json",
    )


@app.function_name(name="openapi_yaml")
@app.route(route="openapi.yaml", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def openapi_yaml(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse(
        get_openapi_yaml(
            title="Hello API",
            version="1.0.0",
            description="OpenAPI spec for Hello API",
            app=app,
        ),
        mimetype="application/yaml",
    )
```

!!! note
    `get_openapi_json()` and `get_openapi_yaml()` return strings. Wrap them in `func.HttpResponse` as shown above.

## Add Swagger UI endpoint

When using the manual alternative, add the UI route too:

```python
@app.function_name(name="swagger_ui")
@app.route(route="docs", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def swagger_ui(req: func.HttpRequest) -> func.HttpResponse:
    return render_swagger_ui(
        title="Hello API Docs",
        openapi_url="/api/openapi.json",
    )
```

## Run locally

In the same directory, save `host.json`:

```json
{"version": "2.0"}
```

Save `local.settings.json` (local settings must not be committed with secrets):

```json
{"IsEncrypted": false, "Values": {"FUNCTIONS_WORKER_RUNTIME": "python"}}
```

Keep `azure-functions-openapi` in `requirements.txt` for deployment. Start the
host with the virtual environment activated:

```bash
func start
```

When startup succeeds, test all routes.

## Test with `curl`

Call your endpoint:

```bash
curl -s -X POST http://localhost:7071/api/http_trigger
```

Expected response:

```json
{"message": "Hello, Azure!"}
```

Fetch JSON spec:

```bash
curl "http://localhost:7071/api/openapi.json"
```

Captured excerpt from the generated document (other top-level fields omitted):

```json
{
  "paths": {
    "/api/http_trigger": {
      "post": {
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
    }
  }
}
```

The full document identifies OpenAPI `3.1.0` and includes `HelloResponse` in
`components.schemas`. JSON, YAML and HTML routes were fetched successfully;
Swagger UI loaded the spec and displayed `POST /api/http_trigger`. No Azure deployment,
function-key enforcement or external identity provider was tested.

Fetch YAML spec:

```bash
curl "http://localhost:7071/api/openapi.yaml"
```

The generated spec is served as a JSON document — the same format a client generator reads to produce SDKs. The preview below is captured from the representative `webhook_receiver` example, which documents a richer API than this walkthrough:

![OpenAPI spec preview generated from the representative webhook_receiver example](assets/webhook_receiver_openapi_spec_preview.png)

## View Swagger UI

Open:

`http://localhost:7071/api/docs`

You should see your operation with its summary, description, parameters, and response schema. The Swagger UI preview below is captured from the representative `webhook_receiver` example:

![Swagger UI preview generated from the representative webhook_receiver example](assets/webhook_receiver_openapi_swagger_ui_preview.png)

## Next steps

1. Add richer models ([Usage](usage.md)) or optional runtime [Validation](integrations.md#validation)
2. Configure security schemes and OpenAPI versions ([Configuration](configuration.md))
3. Explore complete examples ([Webhook Receiver](examples/webhook_receiver.md), [Report Jobs](examples/report_jobs.md), [Notification Request](examples/notification_request.md), [Partner Import Bridge](examples/partner_import_bridge.md))

## Troubleshooting quick checks

If docs are blank:

- confirm endpoint functions are imported during app startup
- confirm target handlers are decorated with `@openapi`
- confirm `openapi_url` in `render_swagger_ui()` points to a valid route

For deeper issues, see [Troubleshooting](troubleshooting.md).

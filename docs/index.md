---
description: "Generate OpenAPI documents and Swagger UI for native Azure Functions Python v2 HTTP handlers with the @openapi decorator, without replacing func.FunctionApp routing."
---

# Azure Functions OpenAPI

**Make native Azure Functions HTTP APIs discoverable.** Describe handlers with
`@openapi`, generate an OpenAPI document, and let consumers explore it in Swagger
UI—without replacing `func.FunctionApp` routing or Azure bindings.
{ #why-teams-use-it }

[Build your first documented API](getting-started.md){ .md-button .md-button--primary }

<div class="grid cards" markdown>

- **Understand the model**

    Follow metadata from your handler to a specification and browser UI.

    [Core Concepts](concepts.md)

- **Describe an API**

    Document parameters, Pydantic models, response codes and security schemes.

    [Usage Guide](usage.md)

- **Export a specification**

    Generate JSON or YAML without starting an HTTP server.

    [CLI Guide](cli.md)

- **Find an answer**

    Check signatures and defaults, or diagnose an empty spec or blank UI.

    [API Reference](api.md) · [Troubleshooting](troubleshooting.md)

</div>

## Install

Use Python 3.11–3.14 in an activated virtual environment:

```bash
pip install azure-functions-openapi
```

Azure Functions and Pydantic v2 are installed as dependencies. The first run below
was tested with **azure-functions-openapi 0.32.1 from PyPI**.

## 5-second working example

Save as `function_app.py`:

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


register_openapi_routes(app, title="Sample API", version="1.0.0")
```

Route and method come from `@app.route`; there is no second route definition.
Add `host.json` containing `{"version": "2.0"}`, then run `func start` in the
activated environment with Core Tools v4. Open `/api/docs` on localhost:7071 and
fetch `/api/openapi.json`. The [Quickstart](getting-started.md) gives complete setup.

## Real output

The handler returned this JSON under the local Functions host:

```json
{"message": "Hello, Azure!"}
```

The generated spec contains `/api/http_trigger`, the `post_http_trigger` operation, and a
`#/components/schemas/HelloResponse` response reference. These are generated
values, not manually maintained routes. See the
[captured document excerpt](getting-started.md#test-with-curl).

## Core capabilities

### Decorator-first documentation

Describe summaries, tags, request/response models and typed parameters next to
the handler. See [Usage](usage.md).

### OpenAPI generation

Compile dictionaries or serialize JSON/YAML for OpenAPI 3.0.0, 3.1.0 or 3.2.0.
Export with the [CLI](cli.md) or serve registered documentation routes.

### Swagger UI rendering

The browser downloads the generated spec and displays interactive operations.
The existing representative example shows the result:

![Swagger UI for the representative webhook receiver, not the hello example](assets/webhook_receiver_openapi_swagger_ui_preview.png)

## Compatibility

| Component | Scope |
| --- | --- |
| Python | 3.11–3.14 |
| Azure Functions model | Native Python v2 `FunctionApp` and Blueprint bindings |
| Schema models | Pydantic v2; raw JSON Schema dictionaries also accepted |
| Output | OpenAPI 3.0.0, 3.1.0 and 3.2.0 |

This is a documentation library, **not** a request validator, serializer,
authentication gateway, or FastAPI compatibility layer. Keep FastAPI's own
OpenAPI generator for ASGI applications. The legacy `function.json` v1 model is
not supported. OpenAPI security declarations never enforce authentication;
review [documentation exposure](security.md#protecting-documentation-routes)
before deploying anonymous examples.

## Continue reading

- [Installation](installation.md) and [Quickstart](getting-started.md)
- [Configuration](configuration.md), [Usage](usage.md), and [CLI](cli.md)
- [Published companion integrations](integrations.md)
- [Examples](examples/webhook_receiver.md), [API Reference](api.md), and [FAQ](faq.md)

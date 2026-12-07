# Published companion integrations

These local checks used Python 3.11, PyPI `azure-functions-openapi` **0.32.1**,
`azure-functions-validation` **0.18.0**, and `azure-functions-scaffold` **0.9.1**.
They verify imports, handler invocation and generated paths—not Azure deployment
or authentication enforcement. No companion is required for the [Quickstart](getting-started.md).

## Validation

Install the optional companion in the same environment:

```bash
pip install azure-functions-openapi azure-functions-validation
```

`@validate_http` owns runtime parsing, validation and serialization; `@openapi`
adds descriptive metadata. Do not repeat schemas or error responses already
declared by the validation decorator.

```python
import azure.functions as func
from azure_functions_validation import validate_http
from pydantic import BaseModel

from azure_functions_openapi import openapi, register_openapi_routes

app = func.FunctionApp()


class Message(BaseModel):
    message: str


@openapi(summary="Echo a message", tags=["Messages"])
@app.route(route="echo", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
@validate_http(body=Message, response_model=Message)
def echo(req: func.HttpRequest, body: Message) -> Message:
    return body


register_openapi_routes(app, title="Echo API", version="1.0.0")
```

Verified by invoking the decorated handler with an Azure `HttpRequest`: a valid
message returned `200`, and `{}` returned `422`. App-scoped generation with
`route_prefix="/v1"` emitted `/v1/echo` with responses `200` and `422`.
For a deployed custom prefix, configure the host too; see [Route Prefix](route-prefix.md).
The [automatic bridge](usage.md#automatic-bridge-zero-duplication) explains merge rules.

!!! warning "Existing notification example"
    The [Notification Request example](examples/notification_request.md) explicitly
    declares a body-less `422`. With this published pair, app-scoped generation
    rejects its conflict with Validation's body-bearing `422`; direct invocation
    still returns `202`/`422`. The example correction is tracked in
    [#1021](https://github.com/yeongseon/azure-functions-openapi-python/issues/1021).
    Use the non-duplicating composition above for a first integration.

## Scaffold

Scaffold generates application files; it is not a runtime dependency of this
library. Its published API preset was exercised in a temporary directory:

```bash
pip install azure-functions-scaffold
azure-functions-scaffold api new scaffold-smoke --python-version 3.11 \
  --no-git --no-github-actions --no-azd
```

The generated project uses Blueprints and `/api` in `host.json`. Its decorators
place `@openapi` below the route decorator. After installing its generated
dependencies, importing `function_app` and calling the package-root
`generate_openapi_spec(app=app)` emitted `/api/health` and
`/api/webhooks/inbound`.

The generated `function_app.py` instead imports the low-level compiler from
`azure_functions_openapi.spec` without an app scan. For reliable binding
reconciliation, use the package-root generation function with `app=app`, or the
route helper as in the Quickstart. This check did not modify Scaffold templates
or certify its generated deployment; review the generated files before use.

# Core Concepts

Start with the [Quickstart](getting-started.md), then use this map to find the
guide for each part of a documented API. The [architecture](architecture.md)
explains the implementation behind these concepts.

## FunctionApp and Blueprint

Your `func.FunctionApp` owns Azure route registrations. A `func.Blueprint`
groups functions that the application registers; it is not a separate HTTP
server. Documentation discovery reads those bindings, not a second router.
See [How Route Discovery Works](architecture.md#how-route-discovery-works).

## Endpoint metadata

`@openapi` supplies summaries, schemas, tags and other operation descriptions.
Compatible decorators can supply the versioned `endpoint` metadata contract.
Neither changes what Azure routes. See [Understanding @openapi](usage.md#understanding-openapi)
and the [automatic bridge](usage.md#automatic-bridge-zero-duplication).

## OpenAPIRegistry

`OpenAPIRegistry` holds operation metadata in process memory for compilation.
It is not a request router or a persistent specification store. For its existing
contract, see [the API reference](api.md#public-api-surface); for the data flow,
see [Module Boundaries](architecture.md#module-boundaries).

## Schema generation

Models and raw schema dictionaries describe requests, parameters and responses.
Generating a schema does not parse a request or serialize a handler response.
See [schema styles](usage.md#request-and-response-schema-styles) and
[runtime validation integration](integrations.md#validation).

## Specification and Swagger UI

The specification is a dictionary serialized as JSON or YAML. Swagger UI is a
browser application that downloads that document and displays its operations.
Registering the UI alone does not serve a spec. See
[spec generation options](usage.md#spec-generation-options) and
[Swagger UI configuration](configuration.md).

## Decorator order

Python applies decorators from the bottom up. Put `@openapi` above `@app.route`
for immediate binding discovery, and pass the completed app when generating.
See the runnable [Decorator Order example](examples/decorator_order.md).

## Route prefix

Azure's host prefix and the generated document must agree. The default is
`/api`; setting a generator prefix does not reconfigure the Functions host.
See [Route Prefix](route-prefix.md) for custom and empty prefixes.

## Security schemes

Security schemes describe client authentication in the document; OpenAPI
declarations never enforce it. See [security documentation](usage.md#security-documentation)
for declarations and [Security](security.md#protecting-documentation-routes)
for protecting the actual endpoints.

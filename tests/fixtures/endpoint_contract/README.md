# Endpoint conformance fixtures

`endpoint-v1-v2.schema.json` is a local, test-only JSON Schema Draft 2020-12
snapshot, revision 1. It is deliberately stricter than runtime discovery. It is
not a hosted schema or a new runtime dependency. Schema dictionaries embedded
by producers are opaque here; the existing OpenAPI compiler validates them.
JSON property names are necessarily strings, and JSON Schema cannot reject
case-insensitive duplicate media/header names. The consumer's existing tests
cover that additional rule.

These source-derived fixtures reproduce payloads asserted by independent
producers, without importing their packages in the consumer test process:

- `validation-v1.json`: Validation commit
  `b55676bf8b4311c37412e409dc11b54bb492738c`,
  `tests/test_endpoint_write.py`,
  `TestCanonicalization.test_response_uses_serialization_mode`.
  `UserResponse` has `id: int` and
  `name: str = Field(serialization_alias="displayName")`.
  `validate_http(response_model=UserResponse)` emits the serialization schema.
- `validation-v2.json`: the same commit and test file,
  `test_fixed_without_model_uses_unknown_custom_shape`.
  `ListQuery` has `limit: int = 10` and `cursor: str | None = None`.
  `validate_http(query=ListQuery, error_formatter=lambda exc, status: {},
  validation_error_response=ValidationErrorResponse(status_code=409))`
  emits an explicit, unknown JSON error schema rather than a fabricated envelope.
- `langgraph-v1.json`: LangGraph commit
  `b68abc7888b5e5988f6b517f621d4850a16e789f`,
  `tests/test_endpoint_metadata.py`, state endpoint case (lines 119-135).
  The state handler has a required `thread_id` path parameter and no response
  schema. LangGraph emits endpoint v1 only at this pin; its request-envelope
  `version` field is unrelated to endpoint metadata versioning.

Source links:

- [Validation tests](https://github.com/yeongseon/azure-functions-validation-python/blob/b55676bf8b4311c37412e409dc11b54bb492738c/tests/test_endpoint_write.py)
- [LangGraph tests](https://github.com/yeongseon/azure-functions-langgraph-python/blob/b68abc7888b5e5988f6b517f621d4850a16e789f/tests/test_endpoint_metadata.py)

To certify a producer change, generate the plain `endpoint` dict in that
producer's own environment, validate it against this pinned schema, then replay
it through the public consumer facade in a separate test environment. Attach
the producer commit, model declarations, and schema revision to the fixture.
Do not rename v2 metadata to v1 to satisfy an older consumer. Updating this
snapshot is a deliberate local review, not coordination of upstream releases.

`tests/test_endpoint_contract_conformance.py` replays each fixture independently
and also compares strict conformance with tolerant consumer discovery. Boundary
cases are synthetic, not claims about what either producer currently emits.

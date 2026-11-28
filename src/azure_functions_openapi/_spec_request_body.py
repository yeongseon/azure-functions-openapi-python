from __future__ import annotations

from typing import Any

from azure_functions_openapi._spec_build_context import BuildContext
from azure_functions_openapi._spec_operation_resolution import ResolvedOperation
from azure_functions_openapi.utils import hoist_inline_defs


def build_request_body(
    entry: tuple[str, dict[str, Any]], operation: ResolvedOperation, context: BuildContext
) -> dict[str, Any] | None:
    func_name, meta = entry
    required = meta.get("request_body_required", True)
    if meta.get("request_body"):
        return {
            "required": required,
            "content": {
                "application/json": {
                    "schema": hoist_inline_defs(
                        meta["request_body"],
                        context.components,
                        hoist_flat=context.hoist_flat_schemas,
                    )
                }
            },
        }
    if not meta.get("request_model"):
        return None
    try:
        return {
            "required": required,
            "content": {
                "application/json": {
                    "schema": context.model_to_schema(
                        meta["request_model"], context.components, mode="validation"
                    )
                }
            },
        }
    except Exception as error:
        # User model hooks have arbitrary exception types; preserve substitution
        # and strict propagation at the same schema boundary as before extraction.
        context.schema_failure(operation, (func_name, "request body", error))
        return {
            "required": required,
            "content": {"application/json": {"schema": {"type": "object"}}},
        }

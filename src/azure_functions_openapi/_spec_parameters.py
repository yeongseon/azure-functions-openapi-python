from __future__ import annotations

import logging
import re
from typing import Any

from azure_functions_openapi._spec_build_context import BuildContext
from azure_functions_openapi._spec_operation_resolution import ResolvedOperation
from azure_functions_openapi._warnings import SpecWarning, WarningCode
from azure_functions_openapi.exceptions import OpenAPISpecConfigError
from azure_functions_openapi.utils import SUPPORTED_ROUTE_CONSTRAINTS, hoist_inline_defs

logger = logging.getLogger("azure_functions_openapi.spec")


def build_parameters(
    entry: tuple[str, dict[str, Any]], operation: ResolvedOperation, context: BuildContext
) -> list[dict[str, Any]] | None:
    func_name, meta = entry
    parameters: list[dict[str, Any]] = meta.get("parameters", [])
    result: list[dict[str, Any]] | None = None
    if parameters:
        result = [
            {
                **param,
                "schema": hoist_inline_defs(
                    param["schema"], context.components, hoist_flat=context.hoist_flat_schemas
                ),
            }
            if isinstance(param, dict) and "schema" in param
            else param
            for param in parameters
        ]
    route_variables = re.findall(r"\{([^{}]+)\}", operation.raw_path)
    if route_variables:
        declared = {
            p["name"]: p
            for p in (result or [])
            if isinstance(p, dict) and p.get("in") == "path" and "name" in p
        }
        for name in route_variables:
            constraint = operation.route_constraints.get(name)
            schema = dict(
                SUPPORTED_ROUTE_CONSTRAINTS.get(constraint, {"type": "string"})
                if constraint is not None
                else {"type": "string"}
            )
            existing = declared.get(name)
            if existing is None:
                if result is None:
                    result = []
                result.append({"name": name, "in": "path", "required": True, "schema": schema})
                continue
            if constraint is not None and existing.get("schema") not in (None, schema):
                conflict = (
                    f"Path parameter '{name}' in {func_name} declares "
                    f"{existing.get('schema')!r} but the route constrains it "
                    f"to ':{constraint}' ({schema!r}); keeping the explicit schema"
                )
                if context.strict:
                    raise OpenAPISpecConfigError(conflict)
                logger.warning(conflict)
                for method in operation.methods:
                    context.events.schema_substitutions.append(
                        SpecWarning(
                            code=WarningCode.SCHEMA_SUBSTITUTION,
                            message=conflict,
                            function_name=str(operation.logical_name),
                            path=operation.path,
                            method=method.upper(),
                            location=f"path parameter '{name}'",
                        )
                    )
            elif existing.get("schema") is None:
                existing["schema"] = schema

    qs_model = meta.get("querystring_model")
    qs_schema = meta.get("querystring_schema")
    has_querystring = qs_model is not None or qs_schema is not None
    raw_count = sum(
        1 for p in (result or []) if isinstance(p, dict) and p.get("in") == "querystring"
    )
    if raw_count + (1 if has_querystring else 0) and context.openapi_version != "3.2.0":
        raise OpenAPISpecConfigError(
            f"querystring parameters require openapi_version="
            f"'3.2.0', got '{context.openapi_version}' "
            f"(function '{operation.logical_name}')."
        )
    if has_querystring:
        media_type = meta.get("querystring_media_type", "application/x-www-form-urlencoded")
        resolved = (
            context.model_to_schema(qs_model, context.components, mode="validation")
            if qs_model is not None
            else hoist_inline_defs(
                qs_schema, context.components, hoist_flat=context.hoist_flat_schemas
            )
        )
        if result is None:
            result = []
        result.append(
            {
                "name": "querystring",
                "in": "querystring",
                "content": {media_type: {"schema": resolved}},
            }
        )
    if result:
        validate_querystring(result, operation.logical_name)
    return result


def validate_querystring(parameters: list[dict[str, Any]], logical_name: str) -> None:
    has_query = any(isinstance(p, dict) and p.get("in") == "query" for p in parameters)
    total = sum(1 for p in parameters if isinstance(p, dict) and p.get("in") == "querystring")
    if total > 1:
        raise OpenAPISpecConfigError(
            f"Operation for '{logical_name}' declares multiple "
            f"'querystring' parameters; at most one is allowed."
        )
    if total and has_query:
        raise OpenAPISpecConfigError(
            f"Operation for '{logical_name}' mixes 'query' and "
            f"'querystring' parameters, which OpenAPI 3.2 forbids."
        )
    for param in parameters:
        if not (isinstance(param, dict) and param.get("in") == "querystring"):
            continue
        where = f"Operation for '{logical_name}'"
        if not param.get("name"):
            raise OpenAPISpecConfigError(
                f"{where} declares a 'querystring' parameter without a "
                f"non-empty 'name'; OpenAPI 3.2 requires one on every Parameter Object."
            )
        if "schema" in param:
            raise OpenAPISpecConfigError(
                f"{where} declares 'querystring' parameter "
                f"'{param['name']}' with 'schema'; OpenAPI 3.2 requires "
                "'content' for this location."
            )
        content = param.get("content")
        if not isinstance(content, dict) or len(content) != 1:
            raise OpenAPISpecConfigError(
                f"{where} declares 'querystring' parameter "
                f"'{param['name']}' whose 'content' must carry exactly one "
                f"media type (found {len(content) if isinstance(content, dict) else 0})."
            )

from __future__ import annotations

import copy
from dataclasses import dataclass
import logging
from typing import Any

from azure_functions_openapi._generation_events import GenerationEvents
from azure_functions_openapi._spec_operation_resolution import ResolvedOperation
from azure_functions_openapi._warnings import SpecWarning, WarningCode
from azure_functions_openapi.exceptions import OpenAPISpecConfigError
from azure_functions_openapi.routes import BODYLESS_HTTP_METHODS


@dataclass(frozen=True, slots=True)
class OperationParts:
    responses: dict[str, Any]
    parameters: list[dict[str, Any]] | None
    security: list[dict[str, list[str]]]
    security_declared: bool
    request_body: dict[str, Any] | None


def operation_id_for(
    provided_id: str | None, method: str, logical_name: str, methods_expanded: bool
) -> str:
    if provided_id:
        return f"{provided_id}_{method}" if methods_expanded else provided_id
    return f"{method}_{logical_name}"


def emit_operations(
    entry: tuple[str, dict[str, Any]],
    operation: ResolvedOperation,
    parts: OperationParts,
    *,
    paths: dict[str, dict[str, Any]],
    events: GenerationEvents,
    strict: bool,
    logger: logging.Logger,
) -> None:
    """Copy method-independent parts before per-method mutation or conversion."""
    func_name, meta = entry
    has_request_model = meta.get("request_model") is not None
    for method in operation.methods:
        body_methods = {"post", "put", "patch", "delete", "query"}
        if (
            not operation.methods_expanded
            and (has_request_model or meta.get("request_body") is not None)
            and method not in body_methods
        ):
            declaration = "request model" if has_request_model else "request body"
            message = (
                f"{func_name}: explicit {declaration} dropped from bodyless "
                f"operation {method.upper()} {operation.path}"
            )
            if strict:
                raise OpenAPISpecConfigError(message)
            events.schema_substitutions.append(
                SpecWarning(
                    code=WarningCode.SCHEMA_SUBSTITUTION,
                    message=message,
                    function_name=str(operation.logical_name),
                    path=operation.path,
                    method=method.upper(),
                    location="request body",
                )
            )
        op: dict[str, Any] = {
            "summary": meta.get("summary", ""),
            "description": meta.get("description", ""),
            "operationId": operation_id_for(
                meta.get("operation_id"), method, operation.logical_name, operation.methods_expanded
            ),
            "tags": copy.deepcopy(meta["tags"]) if meta.get("tags") else ["default"],
            "responses": copy.deepcopy(parts.responses),
        }
        if parts.parameters is not None:
            op["parameters"] = copy.deepcopy(parts.parameters)
        if parts.security_declared or parts.security:
            op["security"] = copy.deepcopy(parts.security)
        if operation.methods_expanded:
            body_methods -= BODYLESS_HTTP_METHODS
        if parts.request_body is not None and method in body_methods:
            op["requestBody"] = copy.deepcopy(parts.request_body)
        path_item = paths.setdefault(operation.path, {})
        if method in path_item:
            message = (
                f"Duplicate operation: {method.upper()} {operation.path} \u2014 "
                "only the last @openapi registration will appear in the spec"
            )
            if strict:
                raise OpenAPISpecConfigError(message)
            logger.warning("OpenAPI spec: %s", message)
            events.duplicate_operations.append((method, operation.path))
        path_item[method] = op

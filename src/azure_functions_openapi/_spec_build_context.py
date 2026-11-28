from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any, Literal, Protocol

from azure_functions_openapi._generation_events import GenerationEvents
from azure_functions_openapi._spec_operation_resolution import ResolvedOperation
from azure_functions_openapi._warnings import SpecWarning, WarningCode
from azure_functions_openapi.exceptions import OpenAPISpecConfigError

logger = logging.getLogger("azure_functions_openapi.spec")


class ModelSchemaResolver(Protocol):
    def __call__(
        self,
        model_cls: Any,
        components: dict[str, Any],
        *,
        mode: Literal["validation", "serialization"] = "validation",
    ) -> dict[str, Any]: ...


@dataclass(frozen=True, slots=True)
class BuildContext:
    """Shared component accumulator and policy for one compilation invocation."""

    components: dict[str, Any]
    events: GenerationEvents
    openapi_version: str
    strict: bool
    hoist_flat_schemas: bool
    model_to_schema: ModelSchemaResolver
    warning_stacklevel: int

    def schema_failure(
        self, operation: ResolvedOperation, failure: tuple[str, str, Exception]
    ) -> None:
        func_name, location, error = failure
        affected_methods = [
            method.upper()
            for method in operation.methods
            if location != "request body" or method in {"post", "put", "patch", "query"}
        ]
        message = (
            f"Failed to generate schema for {','.join(affected_methods)} {operation.path}, "
            f"function '{operation.logical_name}' (registry key '{func_name}'), "
            f"{location}: {error}"
        )
        if self.strict:
            raise OpenAPISpecConfigError(message) from error
        logger.warning(message)
        substitution = (
            f"Explicit request model replaced by a generic object schema ({error})"
            if location == "request body"
            else f"Explicit response model replaced by the default response ({error})"
        )
        for method in affected_methods:
            self.events.schema_substitutions.append(
                SpecWarning(
                    code=WarningCode.SCHEMA_SUBSTITUTION,
                    message=substitution,
                    function_name=str(operation.logical_name),
                    path=operation.path,
                    method=method,
                    location=location,
                )
            )

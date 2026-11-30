from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from azure_functions_openapi import adapters
from azure_functions_openapi._bridge_metadata import (
    _extract_http_binding,
    _extract_methods,
    _has_endpoint_namespace,
    _read_endpoint_hints,
)
from azure_functions_openapi.registry import OpenAPIRegistry, canonical_function_id

logger = logging.getLogger("azure_functions_openapi.bridge")


def discover_functions(app: Any, reg: OpenAPIRegistry) -> list[Any]:
    skipped = False

    def on_skip(name: str | None, reason: str) -> None:
        nonlocal skipped
        skipped = True
        reg.add_discovery_warning(name, reason)

    functions = adapters.iter_functions(app, on_skip=on_skip)
    if not functions:
        logger.debug("No function builders found on app; skipping validation scan")
        if not skipped:
            reg.add_empty_discovery(type(app).__name__)
    return functions


@dataclass(frozen=True, slots=True)
class BoundEndpoint:
    function_name: str
    handler: Any
    hints: dict[str, Any] | None
    skew: bool
    methods: tuple[str, ...]
    methods_expanded: bool
    raw_route: str | None
    auth_level: str | None
    canonical_id: str


def read_bound_endpoint(function: Any) -> BoundEndpoint | None:
    function_name = adapters.get_function_name(function)
    handler = adapters.get_user_handler(function)
    if handler is None:
        return None
    hints = _read_endpoint_hints(handler)
    skew = hints is None and _has_endpoint_namespace(handler)
    binding = _extract_http_binding(function)
    if binding is None:
        if hints is not None:
            logger.debug(
                "Function '%s' has validation metadata but is not HTTP triggered", function_name
            )
        return None
    methods, expanded = _extract_methods(binding)
    return BoundEndpoint(
        function_name,
        handler,
        hints,
        skew,
        tuple(methods),
        expanded,
        getattr(binding, "route", None),
        adapters.extract_auth_level(binding),
        canonical_function_id(handler),
    )

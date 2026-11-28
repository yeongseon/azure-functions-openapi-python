from __future__ import annotations

from typing import Any
import warnings

from azure_functions_openapi._bridge_discovery import discover_functions, read_bound_endpoint
from azure_functions_openapi._bridge_metadata import (
    _HANDLER_METADATA_ATTR as _HANDLER_METADATA_ATTR,
)
from azure_functions_openapi._bridge_metadata import (
    _MAX_WRAPPED_DEPTH as _MAX_WRAPPED_DEPTH,
)
from azure_functions_openapi._bridge_metadata import (
    _content_schemas as _content_schemas,
)
from azure_functions_openapi._bridge_metadata import (
    _discovered_operation_from_endpoint as _discovered_operation_from_endpoint,
)
from azure_functions_openapi._bridge_metadata import (
    _effective_request_schema as _effective_request_schema,
)
from azure_functions_openapi._bridge_metadata import (
    _effective_response_details as _effective_response_details,
)
from azure_functions_openapi._bridge_metadata import (
    _extract_http_binding as _extract_http_binding,
)
from azure_functions_openapi._bridge_metadata import (
    _extract_methods as _extract_methods,
)
from azure_functions_openapi._bridge_metadata import (
    _field_type_to_schema as _field_type_to_schema,
)
from azure_functions_openapi._bridge_metadata import (
    _find_model_conflict as _find_model_conflict,
)
from azure_functions_openapi._bridge_metadata import (
    _has_endpoint_namespace as _has_endpoint_namespace,
)
from azure_functions_openapi._bridge_metadata import (
    _header_map as _header_map,
)
from azure_functions_openapi._bridge_metadata import (
    _header_schema as _header_schema,
)
from azure_functions_openapi._bridge_metadata import (
    _media_key as _media_key,
)
from azure_functions_openapi._bridge_metadata import (
    _merge_into_existing as _merge_into_existing,
)
from azure_functions_openapi._bridge_metadata import (
    _merge_parameters as _merge_parameters,
)
from azure_functions_openapi._bridge_metadata import (
    _merge_response_detail as _merge_response_detail,
)
from azure_functions_openapi._bridge_metadata import (
    _model_to_parameters as _model_to_parameters,
)
from azure_functions_openapi._bridge_metadata import (
    _models_conflict as _models_conflict,
)
from azure_functions_openapi._bridge_metadata import (
    _normalize_method as _normalize_method,
)
from azure_functions_openapi._bridge_metadata import (
    _normalize_path as _normalize_path,
)
from azure_functions_openapi._bridge_metadata import (
    _read_endpoint_hints as _read_endpoint_hints,
)
from azure_functions_openapi._bridge_metadata import (
    _resolved_schema as _resolved_schema,
)
from azure_functions_openapi._bridge_metadata import (
    _response_conflict_location as _response_conflict_location,
)
from azure_functions_openapi._bridge_metadata import (
    _response_details_conflict as _response_details_conflict,
)
from azure_functions_openapi._bridge_metadata import (
    _response_status_keys as _response_status_keys,
)
from azure_functions_openapi._bridge_metadata import (
    _seed_canonical_entry as _seed_canonical_entry,
)
from azure_functions_openapi._bridge_metadata import (
    _stamp_auth_level as _stamp_auth_level,
)
from azure_functions_openapi._bridge_metadata import (
    _stamp_methods_expanded as _stamp_methods_expanded,
)
from azure_functions_openapi._bridge_metadata import (
    _tag_skew as _tag_skew,
)
from azure_functions_openapi._bridge_metadata import (
    logger as logger,
)
from azure_functions_openapi._bridge_registration import (
    finalize_binding,
    infer_bare_metadata,
    prepare_canonical_binding,
    reconcile_methods,
)
from azure_functions_openapi.registry import OpenAPIRegistry
from azure_functions_openapi.registry import registry as _global_registry
from azure_functions_openapi.routes import DEFAULT_ROUTE_PREFIX


def scan_endpoint_metadata(
    app: Any,
    route_prefix: str = DEFAULT_ROUTE_PREFIX,
    registry: OpenAPIRegistry | None = None,
    infer_docstring: bool = False,
    infer_return_types: bool = True,
) -> None:
    """Scan function builders for toolkit metadata and register OpenAPI operations.

    Reads only the versioned ``endpoint`` namespace from each handler's
    ``_azure_functions_metadata`` attribute, without importing producer packages.
    ``route_prefix`` mirrors the host's HTTP prefix (default ``/api``).

    An explicit registry is caller-owned and additive. Decorator entries for the
    selected app's handlers are deep-copied from the global registry before
    reconciliation; unbound programmatic entries are not copied. Without an
    explicit registry, registration targets the process-wide global registry.

    ``infer_docstring`` opts into gap-filling bare-handler summary/description.
    ``infer_return_types`` enables bare-handler response inference by default.
    Explicit metadata and accepted endpoint hints take precedence over inference.
    """
    reg = registry if registry is not None else _global_registry
    for function in discover_functions(app, reg):
        endpoint = read_bound_endpoint(function)
        if endpoint is None:
            continue
        canonical = prepare_canonical_binding(endpoint, reg, route_prefix)
        inferred = infer_bare_metadata(
            endpoint,
            canonical,
            infer_docstring=infer_docstring,
            infer_return_types=infer_return_types,
        )
        reconcile_methods(endpoint, canonical, inferred, reg)
        finalize_binding(endpoint, canonical, reg)


def scan_validation_metadata(
    app: Any,
    route_prefix: str = DEFAULT_ROUTE_PREFIX,
    registry: OpenAPIRegistry | None = None,
    infer_docstring: bool = False,
    infer_return_types: bool = True,
) -> None:
    """Deprecated alias for :func:`scan_endpoint_metadata`, forwarding all options."""
    warnings.warn(
        "scan_validation_metadata() is deprecated; use scan_endpoint_metadata() "
        "instead. It will be removed in a future minor release.",
        DeprecationWarning,
        stacklevel=2,
    )
    scan_endpoint_metadata(
        app,
        route_prefix,
        registry=registry,
        infer_docstring=infer_docstring,
        infer_return_types=infer_return_types,
    )

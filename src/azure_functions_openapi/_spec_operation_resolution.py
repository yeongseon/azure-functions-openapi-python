from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from azure_functions_openapi._operation_provenance import OperationProvenance
from azure_functions_openapi.routes import ALL_HTTP_METHODS, apply_host_prefix, apply_route_prefix
from azure_functions_openapi.utils import parse_route_template


@dataclass(frozen=True, slots=True)
class ResolvedOperation:
    logical_name: str
    path: str
    raw_path: str
    route_constraints: dict[str, str]
    methods: tuple[str, ...]
    methods_expanded: bool


def resolve_operation(
    func_name: str, meta: dict[str, Any], normalized_prefix: str
) -> ResolvedOperation:
    logical_name = meta.get("function_name") or func_name
    provenance = OperationProvenance.from_entry(meta)
    raw_route = (meta.get("route") or logical_name).lstrip("/")
    raw_path, route_constraints = parse_route_template(
        f"/{raw_route}", function_name=str(logical_name)
    )
    # Bindings and Azure's function-name fallback are host-relative. Explicit
    # routes alone retain the legacy prefix-deduplication behavior.
    path = (
        apply_host_prefix(raw_path, normalized_prefix)
        if provenance.host_relative
        else apply_route_prefix(raw_path, normalized_prefix)
    )
    raw_method = meta.get("method")
    methods: tuple[str, ...]
    # A recorded false scan verdict overrides the pre-scan expansion hint.
    if provenance.methods_expanded is not None:
        methods = (str(raw_method).lower(),) if raw_method else ("get",)
        methods_expanded = provenance.methods_expanded
    elif raw_method is None:
        methods = tuple(ALL_HTTP_METHODS) if provenance.expand_all_methods else ("get",)
        methods_expanded = provenance.expand_all_methods
    else:
        methods = (str(raw_method).lower(),)
        methods_expanded = False
    return ResolvedOperation(
        logical_name, path, raw_path, route_constraints, methods, methods_expanded
    )

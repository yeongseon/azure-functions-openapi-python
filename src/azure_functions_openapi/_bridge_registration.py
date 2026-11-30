from __future__ import annotations

import copy
from dataclasses import dataclass
import logging
from typing import Any

from azure_functions_openapi._bridge_discovery import BoundEndpoint
from azure_functions_openapi._bridge_metadata import (
    _discovered_operation_from_endpoint,
    _merge_into_existing,
    _normalize_path,
    _seed_canonical_entry,
    _stamp_auth_level,
    _stamp_methods_expanded,
    _tag_skew,
)
from azure_functions_openapi._warnings import WarningCode
from azure_functions_openapi.decorator import (
    _infer_doc_metadata,
    _infer_response_from_return,
    register_openapi_metadata,
)
from azure_functions_openapi.registry import OpenAPIRegistry
from azure_functions_openapi.registry import registry as global_registry
from azure_functions_openapi.routes import BODYLESS_HTTP_METHODS

logger = logging.getLogger("azure_functions_openapi.bridge")


@dataclass(frozen=True, slots=True)
class CanonicalBinding:
    target: dict[str, Any] | None
    explode: bool
    path: str


def prepare_canonical_binding(
    endpoint: BoundEndpoint, reg: OpenAPIRegistry, route_prefix: str
) -> CanonicalBinding:
    if reg is not global_registry:
        _seed_canonical_entry(reg, endpoint.canonical_id)
    with reg.lock:
        target = reg.find_by_function_id(endpoint.canonical_id)
        explode = target is not None and target.get("method") is None
        if target is not None:
            target["_route_evidence"] = True
        if (
            not explode
            and target is not None
            and target.get("method") is not None
            and not endpoint.methods_expanded
        ):
            target["_binding_methods"] = list(endpoint.methods)

    if endpoint.hints is not None:
        path = _normalize_path(endpoint.raw_route, endpoint.function_name, route_prefix)
    else:
        entry_route = target.get("route") if target is not None else None
        entry_name = (target.get("function_name") if target is not None else None) or (
            endpoint.function_name
        )
        host_relative = (
            entry_route is None or bool(target.get("_route_host_relative"))
            if target is not None
            else True
        )
        path = _normalize_path(
            entry_route or endpoint.raw_route,
            entry_name,
            route_prefix,
            host_relative=host_relative,
        )
    return CanonicalBinding(target, explode, path)


@dataclass(frozen=True, slots=True)
class InferredMetadata:
    response_model: Any = None
    response: dict[int, dict[str, Any]] | None = None
    summary: str = ""
    description: str = ""

    @property
    def has_response(self) -> bool:
        return self.response_model is not None or self.response is not None

    @property
    def present(self) -> bool:
        return self.has_response or bool(self.summary or self.description)


def infer_bare_metadata(
    endpoint: BoundEndpoint,
    canonical: CanonicalBinding,
    *,
    infer_docstring: bool,
    infer_return_types: bool,
) -> InferredMetadata:
    if canonical.target is not None or endpoint.hints is not None or endpoint.skew:
        return InferredMetadata()
    model, response = (
        _infer_response_from_return(endpoint.handler) if infer_return_types else (None, None)
    )
    summary, description = _infer_doc_metadata(endpoint.handler) if infer_docstring else ("", "")
    return InferredMetadata(
        model,
        {int(status): detail for status, detail in response.items()}
        if response is not None
        else None,
        summary,
        description,
    )


def _backfill_binding_route(entry: dict[str, Any], raw_route: str | None) -> None:
    if entry.get("route") is None and raw_route:
        entry["route"] = raw_route
        entry["_route_host_relative"] = True


def _resolve_enrichment_target(
    reg: OpenAPIRegistry, endpoint: BoundEndpoint, endpoint_key: str, method: str
) -> tuple[dict[str, Any] | None, str, set[WarningCode]]:
    target = reg.get(endpoint_key)
    match_kind = "OpenAPI endpoint"
    skew: set[WarningCode] = set()
    if target is None:
        target = reg.find_by_function_id(endpoint.canonical_id, method=method)
        match_kind = "canonical @openapi id"
    if target is None:
        if reg.count_by_function_name(endpoint.function_name) > 1:
            logger.warning(
                "Refusing to merge endpoint metadata by ambiguous short name '%s': "
                "multiple @openapi entries share this name across modules. "
                "Registering a standalone endpoint instead.",
                endpoint.function_name,
            )
            skew.add(WarningCode.AMBIGUOUS_NAMESPACE)
        else:
            target = reg.get(endpoint.function_name)
            match_kind = "short-name fallback"
    return target, match_kind, skew


def _register_standalone_operation(
    reg: OpenAPIRegistry,
    path: str,
    method: str,
    discovered: dict[str, Any] | None,
    inferred: InferredMetadata,
) -> None:
    if discovered is not None:
        register_openapi_metadata(
            path=path,
            method=method,
            request_body=discovered.get("request_body"),
            request_body_required=discovered.get("request_body_required", True),
            response=discovered.get("response") or None,
            parameters=discovered.get("parameters") or None,
            registry=reg,
        )
    elif inferred.present:
        register_openapi_metadata(
            path=path,
            method=method,
            summary=inferred.summary,
            description=inferred.description,
            response_model=inferred.response_model,
            response=inferred.response or None,
            registry=reg,
        )
        if inferred.has_response:
            with reg.lock:
                entry = reg.get(f"{method}::{path}")
                if entry is not None:
                    entry["_response_inferred"] = True
    else:
        register_openapi_metadata(path=path, method=method, registry=reg)


def reconcile_methods(
    endpoint: BoundEndpoint,
    canonical: CanonicalBinding,
    inferred: InferredMetadata,
    reg: OpenAPIRegistry,
) -> None:
    for method in endpoint.methods:
        endpoint_key = f"{method}::{canonical.path}"
        skew = {WarningCode.VERSION_SKEW} if endpoint.skew else set()
        discovered = (
            _discovered_operation_from_endpoint(
                endpoint.function_name, endpoint.hints, canonical.path, method
            )
            if endpoint.hints is not None
            else None
        )
        if discovered is not None:
            for diagnostic in discovered["_endpoint_warnings"]:
                reg.add_discovery_warning(endpoint.function_name, diagnostic)
            if endpoint.methods_expanded and method in BODYLESS_HTTP_METHODS:
                discovered["request_body"] = None

        with reg.lock:
            if canonical.explode and canonical.target is not None:
                clone = copy.deepcopy(canonical.target)
                clone["method"] = method
                _backfill_binding_route(clone, endpoint.raw_route)
                if discovered is not None:
                    _merge_into_existing(clone, discovered)
                if endpoint.methods_expanded and method in BODYLESS_HTTP_METHODS:
                    clone["request_body"] = None
                _tag_skew(clone, skew)
                _stamp_methods_expanded(clone, endpoint.methods_expanded)
                reg.set(endpoint_key, clone)
                continue
            if discovered is None:
                if canonical.target is not None:
                    _backfill_binding_route(canonical.target, endpoint.raw_route)
                    _tag_skew(canonical.target, skew)
                    continue
                if not skew and not inferred.present:
                    continue
            else:
                target, match_kind, match_skew = _resolve_enrichment_target(
                    reg, endpoint, endpoint_key, method
                )
                skew.update(match_skew)
                if target is not None:
                    _merge_into_existing(target, discovered)
                    _tag_skew(target, skew)
                    logger.debug(
                        "Merged endpoint metadata via %s into endpoint '%s'",
                        match_kind,
                        endpoint_key,
                    )
                    continue

        _register_standalone_operation(reg, canonical.path, method, discovered, inferred)
        logger.debug("Registered endpoint metadata for endpoint '%s'", endpoint_key)
        with reg.lock:
            new_entry = reg.get(endpoint_key)
            if new_entry is not None:
                _stamp_methods_expanded(new_entry, endpoint.methods_expanded)
        with reg.lock:
            registered = reg.get(endpoint_key)
            if registered is not None:
                _tag_skew(registered, skew)


def finalize_binding(
    endpoint: BoundEndpoint, canonical: CanonicalBinding, reg: OpenAPIRegistry
) -> None:
    if endpoint.auth_level is not None:
        with reg.lock:
            if canonical.target is not None:
                _stamp_auth_level(canonical.target, endpoint.auth_level)
            for method in endpoint.methods:
                entry = reg.get(f"{method}::{canonical.path}")
                if entry is not None:
                    _stamp_auth_level(entry, endpoint.auth_level)
    if canonical.explode:
        with reg.lock:
            for key, entry in list(reg.entries.items()):
                if entry is canonical.target:
                    del reg.entries[key]
                    break

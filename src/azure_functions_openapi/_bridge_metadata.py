from __future__ import annotations

from collections.abc import Iterable
import copy
import logging
from typing import Any, get_origin

from azure_functions_openapi import adapters
from azure_functions_openapi._endpoint_contract import (
    ENDPOINT_NAMESPACE,
    HANDLER_METADATA_ATTR,
    SUPPORTED_ENDPOINT_VERSIONS,
    read_v2_responses,
)
from azure_functions_openapi._operation_provenance import OperationProvenance
from azure_functions_openapi._warnings import WarningCode
from azure_functions_openapi.exceptions import OpenAPISpecConfigError
from azure_functions_openapi.registry import (
    OpenAPIRegistry,
)
from azure_functions_openapi.registry import (
    registry as _global_registry,
)
from azure_functions_openapi.routes import (
    ALL_HTTP_METHODS,
    DEFAULT_ROUTE_PREFIX,
    apply_host_prefix,
    apply_route_prefix,
    normalize_route_prefix,
)
from azure_functions_openapi.utils import type_to_schema

logger = logging.getLogger("azure_functions_openapi.bridge")


def _tag_skew(entry: dict[str, Any], codes: Iterable[WarningCode]) -> None:
    """Attach structured skew codes to a registry entry (deterministic order).

    Stores the codes under the private ``_skew_flags`` key as a sorted list of
    string values so :func:`generate_openapi_report` can re-derive structured
    :class:`~azure_functions_openapi._warnings.SpecWarning` objects from the
    registry snapshot without any global accumulator.
    """
    codes = list(codes)
    if not codes:
        return
    merged: set[str] = {str(flag) for flag in entry.get("_skew_flags", ())}
    merged.update(code.value for code in codes)
    entry["_skew_flags"] = sorted(merged)


def _stamp_auth_level(entry: dict[str, Any], auth_level: str | None) -> None:
    """Record the binding's normalized ``auth_level`` on a registry entry.

    Stored under the private ``_auth_level`` key (lowercase ``AuthLevel`` value)
    so :func:`azure_functions_openapi.spec.generate_openapi_spec` can optionally
    derive an OpenAPI security requirement from it when ``infer_auth_level`` is
    enabled. A ``None`` level (non-HTTP binding, or an SDK that does not expose
    ``auth_level``) is not stamped, leaving the entry untouched.
    """
    if auth_level is None:
        return
    entry["_auth_level"] = auth_level


def _stamp_methods_expanded(entry: dict[str, Any], methods_expanded: bool) -> None:
    """Record whether this operation's now-concrete ``method`` came from
    auto-expanding an unspecified-``methods=`` binding.

    A canonical ``@openapi`` entry registered with ``method=None`` is exploded
    into one concrete per-method entry during an app scan (see
    ``explode_canonical`` below), and a bare binding-derived operation is
    registered with a concrete ``method`` directly. Either way, the entry's
    own ``method`` field can no longer tell
    :func:`azure_functions_openapi.spec.generate_openapi_spec` whether this
    operation is one of several auto-expanded siblings (needing a suffixed
    ``operationId`` and the automatic bodyless-method rules) or a genuinely
    explicit single-method operation. Stamping the scan's own
    ``methods_expanded`` verdict under the private ``_methods_expanded`` key
    preserves that provenance independently of the concrete method value.
    """
    entry["_methods_expanded"] = methods_expanded


def _normalize_method(method: Any) -> str:
    if method is None:
        return "get"
    value = getattr(method, "value", method)
    return str(value).lower()


def _normalize_path(
    route: str | None,
    function_name: str,
    route_prefix: str = DEFAULT_ROUTE_PREFIX,
    *,
    host_relative: bool = True,
) -> str:
    """Compose a path key for the OpenAPI registry from a binding route.

    ``route_prefix`` mirrors ``host.json`` ``extensions.http.routePrefix`` so
    that scans stay consistent with the runtime URLs Azure Functions actually
    serves. Pass ``""`` for hosts that disable the prefix and any other
    value (e.g. ``"/v1"``) for custom prefixes.

    ``host_relative`` must mirror the SAME provenance spec.py's own path
    construction uses (``_route_host_relative`` / ``route is None``): when
    ``True`` (the default -- a binding route, or a caller-supplied fallback
    standing in for one), the prefix is always prepended via
    :func:`~azure_functions_openapi.routes.apply_host_prefix`, never
    deduplicated against a route whose own first segment happens to match it
    (#784). When ``False`` -- an explicit ``@openapi(route=...)`` override
    passed through as ``route`` -- the prefix is applied with the
    dedup-aware :func:`~azure_functions_openapi.routes.apply_route_prefix`
    instead, so the registry key this produces always agrees with the final
    documented path spec.py computes for the SAME entry. Disagreeing between
    the two let an explicit override and an unrelated discovered binding
    route collide on the same registry key and silently overwrite one
    another, even though their documented paths were meant to be distinct
    (#797).
    """
    prefix = normalize_route_prefix(route_prefix)
    raw = (route or function_name or "").strip()
    if not raw:
        raw = function_name
    if not raw.startswith("/"):
        raw = f"/{raw}"
    if host_relative:
        return apply_host_prefix(raw, prefix)
    return apply_route_prefix(raw, prefix)


def _extract_http_binding(function: Any) -> Any | None:
    return adapters.extract_http_binding(function)


def _extract_methods(binding: Any) -> tuple[list[str], bool]:
    """Return ``(methods, expanded)`` for an HTTP binding.

    ``expanded`` is ``True`` only when ``methods=`` was *unspecified* (``None``)
    and we therefore expanded to the full :data:`ALL_HTTP_METHODS` set to match
    Azure runtime semantics (unspecified methods respond to every HTTP method).
    An explicit ``methods=[]`` is a *different* signal from omitting ``methods=``
    entirely: it is an explicit (non-expanded) choice, so it is not expanded and
    falls back to a single ``get`` operation for a usable spec.
    """
    methods = getattr(binding, "methods", None)
    if methods is None:
        return list(ALL_HTTP_METHODS), True
    if isinstance(methods, str):
        return [_normalize_method(methods)], False
    if isinstance(methods, Iterable):
        normalized = [_normalize_method(item) for item in methods]
        return (normalized or ["get"]), False
    return ["get"], False


def _merge_parameters(
    existing: list[dict[str, Any]],
    discovered: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = list(existing)
    index_by_key: dict[tuple[str, str], int] = {
        (str(item.get("in", "")), str(item.get("name", ""))): i
        for i, item in enumerate(existing)
        if isinstance(item, dict)
    }
    for param in discovered:
        key = (str(param.get("in", "")), str(param.get("name", "")))
        if key not in index_by_key:
            index_by_key[key] = len(merged)
            merged.append(param)
            continue
        current = merged[index_by_key[key]]
        if current != param:
            raise OpenAPISpecConfigError(
                "Conflicting parameter schema for "
                f"'{key[0]}:{key[1]}' discovered from validation metadata"
            )
    return merged


def _resolved_schema(schema: Any) -> Any:
    if isinstance(schema, dict) or schema is None:
        return schema
    return type_to_schema(schema)


def _media_key(media_type: Any) -> str:
    """Media types are case-insensitive, so compare and merge on the lower-cased name."""
    return str(media_type).lower()


def _response_details_conflict(existing: Any, discovered: Any) -> bool:
    return _response_conflict_location(existing, discovered) is not None


def _header_map(detail: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    """A response's headers by lower-cased name, and a defect when one name has two schemas."""
    headers = detail.get("headers")
    if not isinstance(headers, dict):
        return {}, None
    by_name: dict[str, Any] = {}
    for name, header in headers.items():
        key = str(name).lower()
        if key in by_name and _header_schema(by_name[key]) != _header_schema(header):
            return by_name, f"header {key} declared with different schemas"
        by_name[key] = header
    return by_name, None


def _header_schema(header: Any) -> Any:
    return _resolved_schema(header.get("schema")) if isinstance(header, dict) else None


def _content_schemas(detail: dict[str, Any]) -> tuple[bool, dict[str, Any], str | None]:
    """Whether a response has a body, the schema of each media type that has one, and a defect.

    The defect names a declaration that cannot be reconciled: a media entry that is not
    a mapping, or one media type declared with different schemas under case variants.
    """
    schemas: dict[str, Any] = {}
    content = detail.get("content")
    if not isinstance(content, dict):
        return False, schemas, None
    for media_type, media in content.items():
        if not isinstance(media, dict):
            return True, schemas, f"malformed media entry {media_type!r}"
        if "schema" in media:
            key = _media_key(media_type)
            resolved = _resolved_schema(media["schema"])
            if key in schemas and schemas[key] != resolved:
                return True, schemas, f"media {key} declared with different schemas"
            schemas[key] = resolved
    return bool(content), schemas, None


def _response_conflict_location(existing: Any, discovered: Any) -> str | None:
    if not isinstance(existing, dict) or not isinstance(discovered, dict):
        return "response" if existing != discovered else None

    existing_body, existing_schemas, existing_defect = _content_schemas(existing)
    discovered_body, discovered_schemas, discovered_defect = _content_schemas(discovered)
    if existing_defect or discovered_defect:
        return existing_defect or discovered_defect
    if existing_body != discovered_body:
        return "body-less versus body-bearing response"
    if not existing_body and any(
        key not in {"description", "headers", "content"} for key in existing | discovered
    ):
        return "response" if existing != discovered else None
    existing_media = {_media_key(name) for name in existing.get("content") or {}}
    discovered_media = {_media_key(name) for name in discovered.get("content") or {}}
    if existing_media and not existing_media & discovered_media:
        return f"media types {sorted(existing_media)} versus {sorted(discovered_media)}"
    for media_type in sorted(set(existing_schemas) & set(discovered_schemas)):
        if existing_schemas[media_type] != discovered_schemas[media_type]:
            return f"media {media_type}"
    existing_headers, existing_header_defect = _header_map(existing)
    _, discovered_header_defect = _header_map(discovered)
    if existing_header_defect or discovered_header_defect:
        return existing_header_defect or discovered_header_defect
    discovered_headers = discovered.get("headers")
    for name, header in discovered_headers.items() if isinstance(discovered_headers, dict) else ():
        current = existing_headers.get(str(name).lower())
        if current is not None and _header_schema(current) != _header_schema(header):
            return f"header {name}"
    return None


def _merge_response_detail(existing: dict[str, Any], discovered: dict[str, Any]) -> dict[str, Any]:
    """Union compatible representations, preserving explicit prose and header spelling."""
    merged = copy.deepcopy(existing)
    for key, value in discovered.items():
        merged.setdefault(key, copy.deepcopy(value))
    for field in ("content", "headers"):
        incoming = discovered.get(field)
        if not isinstance(incoming, dict):
            continue
        existing_entries = merged.get(field)
        current = (
            {
                name: dict(entry) if isinstance(entry, dict) else entry
                for name, entry in existing_entries.items()
            }
            if isinstance(existing_entries, dict)
            else {}
        )
        names = {str(name).lower(): name for name in current}
        for name, detail in incoming.items():
            target_name = names.get(str(name).lower(), name)
            if target_name not in current:
                current[target_name] = copy.deepcopy(detail)
            elif isinstance(current[target_name], dict) and isinstance(detail, dict):
                for key, value in detail.items():
                    current[target_name].setdefault(key, copy.deepcopy(value))
        if current:
            merged[field] = current
    return merged


def _effective_request_schema(entry: dict[str, Any]) -> Any:
    """Return the schema generation will actually use for the request body.

    Mirrors ``generate_openapi_spec``'s own precedence: an explicit raw
    ``request_body`` always wins over ``request_model`` (``if
    meta.get("request_body"): ... elif meta.get("request_model"): ...``).
    Resolving both representations to the same comparable JSON Schema form
    lets one conflict check cover every spelling of "the request body",
    instead of only comparing two ``request_body`` entries against each other.
    """
    request_body = entry.get("request_body")
    if request_body is not None:
        return request_body
    request_model = entry.get("request_model")
    if request_model is not None:
        return _resolved_schema(request_model)
    return None


def _response_status_keys(entry: dict[str, Any]) -> list[str]:
    response = entry.get("response")
    if not isinstance(response, dict):
        return []
    return [str(status) for status in response]


def _effective_response_details(
    entry: dict[str, Any], known_statuses: Iterable[str]
) -> dict[str, dict[str, Any]]:
    """Return a ``{status: response_object}`` map covering both representations.

    ``response_model`` has no per-status structure of its own: generation
    targets it at the first 2xx status already declared *anywhere* for this
    operation, or ``"200"`` when none exists yet -- ``known_statuses`` carries
    that cross-representation context in (the union of both sides' raw
    ``response`` keys), so a bare ``response_model`` compares against the
    status the *other* side actually declares instead of always defaulting to
    "200" and silently missing the comparison. Folding it into a synthetic
    entry in the same shape as a raw ``response`` detail lets a
    cross-representation comparison reuse :func:`_response_details_conflict`
    unchanged, including its media-type-aware handling, instead of only ever
    comparing two ``response_model`` entries or two raw ``response`` maps
    against themselves.
    """
    details: dict[str, dict[str, Any]] = {}
    response = entry.get("response")
    if isinstance(response, dict):
        for status, detail in response.items():
            if isinstance(detail, dict):
                details[str(status)] = detail

    response_model = entry.get("response_model")
    if response_model is not None:
        target_status = "200"
        for status_key in known_statuses:
            if status_key.isdigit() and 200 <= int(status_key) < 300:
                target_status = status_key
                break
        # Store the raw model reference, not its compiled schema: setdefault()
        # discards this dict entirely when target_status already has a raw
        # response entry, and even when it is used, _response_details_conflict()
        # only ever looks at a status that is actually SHARED with the other
        # side. Resolving here unconditionally meant an unpaired model with no
        # overlapping status -- or no conflict to compare at all -- could still
        # abort scanning on a schema-conversion failure for no reason.
        # _content_schemas() below already calls _resolved_schema() lazily, at
        # the point a status is genuinely compared.
        details.setdefault(
            target_status,
            {
                "description": "Successful Response",
                "content": {"application/json": {"schema": response_model}},
            },
        )
    return details


def _find_model_conflict(
    existing: dict[str, Any], discovered: dict[str, Any], *, detailed: bool = False
) -> str | None:
    # An inferred response (P1-A return-type inference) is the lowest-precedence
    # source, so it never conflicts with discovered validation metadata — the
    # latter simply supersedes it in :func:`_merge_into_existing`.
    response_inferred = OperationProvenance.from_entry(existing).response_inferred

    # Check both sides declare SOME request contract before resolving either
    # schema: with only one side declaring request_body/request_model (e.g.
    # the other is query-only or response-only validation), there is no
    # request contract to compare against, so resolving the lone side's model
    # (which may fail during schema conversion) would abort scanning for a
    # comparison that could never happen anyway.
    existing_has_request = (
        existing.get("request_body") is not None or existing.get("request_model") is not None
    )
    discovered_has_request = (
        discovered.get("request_body") is not None or discovered.get("request_model") is not None
    )
    if existing_has_request and discovered_has_request:
        existing_request = _effective_request_schema(existing)
        discovered_request = _effective_request_schema(discovered)
        if existing_request != discovered_request:
            return "request body"

    existing_parameters = {
        (str(item.get("in", "")), str(item.get("name", ""))): item
        for item in existing.get("parameters", [])
        if isinstance(item, dict)
    }
    for parameter in discovered.get("parameters", []):
        if not isinstance(parameter, dict):
            continue
        key = (str(parameter.get("in", "")), str(parameter.get("name", "")))
        if key in existing_parameters and existing_parameters[key] != parameter:
            return f"parameter {key[1]}"

    if not response_inferred:
        known_statuses = [*_response_status_keys(existing), *_response_status_keys(discovered)]
        existing_responses = _effective_response_details(existing, known_statuses)
        discovered_responses = _effective_response_details(discovered, known_statuses)
        for status, detail in discovered_responses.items():
            if status in existing_responses:
                location = _response_conflict_location(existing_responses[status], detail)
                if location is not None:
                    return f"status {status} {location}" if detailed else f"status {status}"

    return None


def _models_conflict(existing: dict[str, Any], discovered: dict[str, Any]) -> bool:
    return _find_model_conflict(existing, discovered) is not None


def _merge_into_existing(existing: dict[str, Any], discovered: dict[str, Any]) -> None:
    conflict = _find_model_conflict(existing, discovered, detailed=True)
    if conflict is not None:
        method = str(discovered.get("method", existing.get("method", ""))).upper()
        route = str(discovered.get("route", existing.get("route", "")))
        function_name = str(
            discovered.get("function_name", existing.get("function_name", "unknown"))
        )
        raise OpenAPISpecConfigError(
            f"Conflicting {conflict} for endpoint {method} {route} "
            f"(function '{function_name}') from @openapi vs @validate_http"
        )

    # Return-type inference (P1-A) is the lowest-precedence response source. When
    # discovered validation/explicit metadata carries any response, it supersedes
    # the inferred one entirely rather than gap-filling around it.
    if OperationProvenance.from_entry(existing).response_inferred and (
        discovered.get("response_model") or discovered.get("response")
    ):
        existing["response_model"] = None
        existing["response"] = {}
        existing.pop("_response_inferred", None)

    if not existing.get("request_body") and discovered.get("request_body"):
        existing["request_body"] = discovered["request_body"]
        if "request_body_required" in discovered:
            existing["request_body_required"] = discovered["request_body_required"]

    if not existing.get("response_model") and discovered.get("response_model"):
        existing["response_model"] = discovered["response_model"]

    discovered_response = discovered.get("response")
    if isinstance(discovered_response, dict) and discovered_response:
        existing_response = existing.get("response")
        # One explicit declaration can be registered in several registries, so write to a
        # detached copy of its map instead of through it.
        existing_response = dict(existing_response) if isinstance(existing_response, dict) else {}
        for status, detail in discovered_response.items():
            target_status = next(
                (key for key in existing_response if str(key) == str(status)), status
            )
            if target_status not in existing_response:
                existing_response[target_status] = copy.deepcopy(detail)
            elif isinstance(existing_response[target_status], dict) and isinstance(detail, dict):
                existing_response[target_status] = _merge_response_detail(
                    existing_response[target_status], detail
                )
        existing["response"] = existing_response

    existing_params = existing.get("parameters", [])
    discovered_params = discovered.get("parameters", [])
    existing["parameters"] = _merge_parameters(existing_params, discovered_params)


def _field_type_to_schema(annotation: Any) -> dict[str, Any]:
    origin = get_origin(annotation)
    if annotation is str:
        return {"type": "string"}
    if annotation is int:
        return {"type": "integer"}
    if annotation is float:
        return {"type": "number"}
    if annotation is bool:
        return {"type": "boolean"}
    if origin in (list, tuple, set):
        return {"type": "array"}
    schema = type_to_schema(annotation)
    if "$defs" in schema:
        schema = dict(schema)
        schema.pop("$defs", None)
    return schema


def _model_to_parameters(model_cls: type, location: str) -> list[dict[str, Any]]:
    if not hasattr(model_cls, "model_fields"):
        raise TypeError(
            f"Expected Pydantic model with model_fields, got {type(model_cls).__name__}"
        )

    required_fields = getattr(model_cls, "model_fields", {})
    required_names = {
        name
        for name, field in required_fields.items()
        if getattr(field, "is_required", lambda: False)()
    }
    params: list[dict[str, Any]] = []
    for name, field in required_fields.items():
        schema = _field_type_to_schema(getattr(field, "annotation", Any))
        params.append(
            {
                "name": name,
                "in": location,
                "required": location == "path" or name in required_names,
                "schema": schema,
            }
        )
    return params


def _discovered_operation_from_endpoint(
    function_name: str, endpoint: dict[str, Any], path: str, method: str
) -> dict[str, Any]:
    """Build a discovered-operation dict from the self-contained ``endpoint`` payload.

    Every schema field here is already a
    JSON Schema dict authored by the producer, so no Pydantic model access is
    needed. V1 response schemas become JSON media objects; v2 responses use
    allowlisted content and header schema maps, with diagnostics for skipped hints.
    """
    raw_request_body = endpoint.get("request_body")
    request_body = raw_request_body if isinstance(raw_request_body, dict) else None

    raw_parameters = endpoint.get("parameters")
    parameters = (
        [p for p in raw_parameters if isinstance(p, dict)]
        if isinstance(raw_parameters, list)
        else []
    )

    response: dict[int, dict[str, Any]] = {}
    raw_responses = endpoint.get("responses")
    diagnostics: list[str] = []
    if endpoint.get("version") == 2:
        response, diagnostics = read_v2_responses(endpoint)
    elif isinstance(raw_responses, dict):
        for status, detail in raw_responses.items():
            if not isinstance(detail, dict):
                continue
            try:
                # Reject booleans explicitly: ``bool`` is a subclass of ``int``,
                # so ``int(True)``/``int(False)`` would silently become 1/0.
                if isinstance(status, bool):
                    raise TypeError
                status_code = int(status)
            except (TypeError, ValueError):
                logger.warning(
                    "Skipping endpoint response with non-integer status %r on %r",
                    status,
                    function_name,
                )
                continue
            schema = detail.get("schema")
            response[status_code] = {
                "description": detail.get("description", ""),
                "content": {"application/json": {"schema": schema}},
            }

    return {
        "function_name": function_name,
        "route": path,
        "method": method,
        "request_body": request_body,
        "request_body_required": (
            endpoint["request_body_required"]
            if isinstance(endpoint.get("request_body_required"), bool)
            else True
        ),
        "parameters": parameters,
        "response": response,
        "_endpoint_warnings": diagnostics,
    }


# Maximum decorator depth to walk when chasing ``__wrapped__``.
_MAX_WRAPPED_DEPTH = 16

# Backward-compatible alias for the convention attribute name.
_HANDLER_METADATA_ATTR = HANDLER_METADATA_ATTR


def _read_endpoint_hints(handler: Any) -> dict[str, Any] | None:
    """Read shared ``endpoint`` namespace metadata from a handler.

    Reads the self-contained ``endpoint`` namespace (pure JSON Schema, no model
    classes). Walks the
    ``__wrapped__`` chain (outer -> inner) for the first handler carrying
    ``_azure_functions_metadata["endpoint"]``.

    Version policy (``version`` is a required key on the endpoint payload):
    * Present and supported -> accepted.
    * Missing, malformed, or unsupported -> ``logger.warning()`` + continue walking.

    Returns a *deep copy* so callers cannot mutate the handler attribute.
    """
    current: Any = handler
    for _ in range(_MAX_WRAPPED_DEPTH):
        toolkit_meta = getattr(current, HANDLER_METADATA_ATTR, None)
        if isinstance(toolkit_meta, dict):
            hints = toolkit_meta.get(ENDPOINT_NAMESPACE)
            if isinstance(hints, dict):
                raw_version = hints.get("version")
                if type(raw_version) is not int or raw_version not in SUPPORTED_ENDPOINT_VERSIONS:
                    logger.warning(
                        "Skipping endpoint metadata on %r: unsupported version %r (supported: %s)",
                        current,
                        raw_version,
                        ", ".join(str(v) for v in sorted(SUPPORTED_ENDPOINT_VERSIONS)),
                    )
                    wrapped = getattr(current, "__wrapped__", None)
                    if wrapped is None or wrapped is current:
                        break
                    current = wrapped
                    continue
                return copy.deepcopy(hints)

        wrapped = getattr(current, "__wrapped__", None)
        if wrapped is None or wrapped is current:
            break
        current = wrapped

    return None


def _has_endpoint_namespace(handler: Any) -> bool:
    """Return whether *any* handler in the wrapped chain carries an ``endpoint`` namespace.

    Unlike :func:`_read_endpoint_hints`, this ignores version validity: it reports
    mere *presence* of ``_azure_functions_metadata["endpoint"]`` as a dict. It lets
    the scan loop distinguish absent metadata from rejected metadata, so degraded
    binding discovery remains observable without legacy namespace fallback.
    """
    current: Any = handler
    for _ in range(_MAX_WRAPPED_DEPTH):
        toolkit_meta = getattr(current, HANDLER_METADATA_ATTR, None)
        if isinstance(toolkit_meta, dict) and isinstance(
            toolkit_meta.get(ENDPOINT_NAMESPACE), dict
        ):
            return True
        wrapped = getattr(current, "__wrapped__", None)
        if wrapped is None or wrapped is current:
            break
        current = wrapped
    return False


def _seed_canonical_entry(reg: OpenAPIRegistry, function_id: str) -> None:
    """Copy a handler's canonical ``@openapi`` entries into an isolated registry.

    In isolated mode (#381) the target ``reg`` starts empty, but a handler's
    ``@openapi`` metadata was recorded into the *global* registry at import time.
    This copies every global entry whose ``_function_id`` matches *function_id*
    (deep-copied so later reconciliation cannot mutate the global) into ``reg``
    under its original key, so the reconciliation logic resolves it exactly as it
    would against the global registry.

    Programmatic ``register_openapi_metadata`` entries carry a
    ``"programmatic.*"`` ``_function_id`` and are not tied to any scanned app
    object, so they are never seeded into an isolated app-scoped spec. A handler
    already reconciled into ``reg`` is left untouched: idempotency is judged by
    ``_function_id`` identity, not registry-key presence, because reconciliation
    rewrites the seeded ``method=None`` canonical into per-method ``method::path``
    keys and deletes the original key (#358). Re-seeding on a later scan solely
    because that original key vanished would resurrect a stale ``route=None``
    ghost entry that spec.py then documents as a phantom endpoint (#388 regression).
    """
    if function_id.startswith("programmatic."):
        return
    # Acquire the two registry locks sequentially, never nested. Snapshot the
    # matching global entries (deep-copied eagerly) under the global lock only,
    # then release it before writing into ``reg`` under its own lock. Holding
    # both locks at once risked deadlock for future call paths and lengthened
    # contention across the deepcopy/iteration; splitting the phases avoids both.
    with _global_registry.lock:
        seeds = {
            key: copy.deepcopy(entry)
            for key, entry in _global_registry.entries.items()
            if entry.get("_function_id") == function_id
        }
    with reg.lock:
        # Idempotency guard keyed on identity, not key presence: if ANY entry for
        # this handler already lives in ``reg`` (including an exploded
        # ``method::path`` entry whose original ``method=None`` key was deleted
        # during reconciliation) the handler is already seeded. Re-seeding would
        # reintroduce the stale canonical as a phantom endpoint on re-scan (#388).
        if reg.find_by_function_id(function_id) is not None:
            return
        for key, entry in seeds.items():
            reg.set(key, entry)

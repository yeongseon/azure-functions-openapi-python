# src/azure_functions_openapi/spec.py
from __future__ import annotations

from collections.abc import Iterator
import copy
from dataclasses import dataclass, field
import json
import logging
import re
from typing import Any

import yaml

from azure_functions_openapi._generation_events import GenerationEvents
from azure_functions_openapi._generation_result import GenerationResult
from azure_functions_openapi._schema_version_conversion import (
    _MEDIA_SCHEMA_KEYS as _MEDIA_SCHEMA_KEYS,
)
from azure_functions_openapi._schema_version_conversion import (
    _STRUCTURAL_MERGE_KEYS as _STRUCTURAL_MERGE_KEYS,
)
from azure_functions_openapi._schema_version_conversion import (
    _check_operation_schemas_3_0_compatible as _check_operation_schemas_3_0_compatible,
)
from azure_functions_openapi._schema_version_conversion import (
    _check_schemas_3_0_compatible as _check_schemas_3_0_compatible,
)
from azure_functions_openapi._schema_version_conversion import (
    _collapse_nullable_combinator as _collapse_nullable_combinator,
)
from azure_functions_openapi._schema_version_conversion import (
    _convert_nullable_to_type_array as _convert_nullable_to_type_array,
)
from azure_functions_openapi._schema_version_conversion import (
    _convert_operation_schemas as _convert_operation_schemas,
)
from azure_functions_openapi._schema_version_conversion import (
    _convert_operation_schemas_to_3_0 as _convert_operation_schemas_to_3_0,
)
from azure_functions_openapi._schema_version_conversion import (
    _convert_operation_schemas_to_3_1 as _convert_operation_schemas_to_3_1,
)
from azure_functions_openapi._schema_version_conversion import (
    _convert_schema_to_3_0 as _convert_schema_to_3_0,
)
from azure_functions_openapi._schema_version_conversion import (
    _convert_schema_to_3_1 as _convert_schema_to_3_1,
)
from azure_functions_openapi._schema_version_conversion import (
    _convert_schemas_to_3_0 as _convert_schemas_to_3_0,
)
from azure_functions_openapi._schema_version_conversion import (
    _convert_schemas_to_3_1 as _convert_schemas_to_3_1,
)
from azure_functions_openapi._schema_version_conversion import (
    _ensure_null_accepting as _ensure_null_accepting,
)
from azure_functions_openapi._schema_version_conversion import (
    _has_3_1_only_constructs as _has_3_1_only_constructs,
)
from azure_functions_openapi._schema_version_conversion import (
    _inline_ref_nullable as _inline_ref_nullable,
)
from azure_functions_openapi._schema_version_conversion import (
    _tighter_bound as _tighter_bound,
)
from azure_functions_openapi._spec_build_context import BuildContext
from azure_functions_openapi._spec_operation_emission import (
    OperationParts,
    emit_operations,
    operation_id_for,
)
from azure_functions_openapi._spec_operation_resolution import resolve_operation
from azure_functions_openapi._spec_parameters import build_parameters
from azure_functions_openapi._spec_request_body import build_request_body
from azure_functions_openapi._spec_responses import (
    build_responses,
    ensure_default_response,
    resolve_media_schema,
)
from azure_functions_openapi._spec_security import (
    _AZURE_FUNCTION_KEY_SCHEME as _AZURE_FUNCTION_KEY_SCHEME,
)
from azure_functions_openapi._spec_security import (
    AZURE_FUNCTION_KEY_SCHEME_NAME as AZURE_FUNCTION_KEY_SCHEME_NAME,
)
from azure_functions_openapi._spec_security import build_security_schemes, infer_auth_security
from azure_functions_openapi._spec_version_stages import convert_components, convert_inline_schemas
from azure_functions_openapi._warnings import SpecWarning, WarningCode
from azure_functions_openapi.exceptions import OpenAPISpecConfigError
from azure_functions_openapi.registry import OpenAPIRegistry
from azure_functions_openapi.registry import registry as _default_registry
from azure_functions_openapi.routes import (
    DEFAULT_ROUTE_PREFIX,
    STANDARD_OPENAPI_METHODS,
    normalize_route_prefix,
)
from azure_functions_openapi.utils import model_to_schema

logger = logging.getLogger(__name__)

_operation_id_for = operation_id_for
_ensure_default_response = ensure_default_response
_infer_auth_security = infer_auth_security


OPENAPI_VERSION_3_0 = "3.0.0"
OPENAPI_VERSION_3_1 = "3.1.0"
OPENAPI_VERSION_3_2 = "3.2.0"
DEFAULT_OPENAPI_INFO_DESCRIPTION = (
    "Auto-generated OpenAPI documentation. Markdown supported in descriptions (CommonMark)."
)


def get_openapi_registry() -> dict[str, dict[str, Any]]:
    """Return a snapshot of the process-wide OpenAPI metadata registry.

    This is the default source consulted by :func:`generate_openapi_spec` when no
    explicit ``registry`` is injected. It delegates to the registry module's
    singleton so that the spec generator never has to import the decorator (and,
    transitively, the Azure Functions SDK); callers wanting isolation should pass
    an explicit :class:`~azure_functions_openapi.registry.OpenAPIRegistry` instead.
    """
    return _default_registry.snapshot()


def _resolve_media_schema(
    raw_schema: Any,
    components: dict[str, Any],
    hoist_flat_schemas: bool,
) -> Any:
    return resolve_media_schema(
        raw_schema,
        BuildContext(
            components,
            GenerationEvents(),
            OPENAPI_VERSION_3_1,
            False,
            hoist_flat_schemas,
            model_to_schema,
            2,
        ),
    )


def generate_openapi_spec(
    title: str = "API",
    version: str = "1.0.0",
    openapi_version: str = OPENAPI_VERSION_3_1,
    description: str = DEFAULT_OPENAPI_INFO_DESCRIPTION,
    security_schemes: dict[str, dict[str, Any]] | None = None,
    route_prefix: str = DEFAULT_ROUTE_PREFIX,
    strict: bool = False,
    registry: OpenAPIRegistry | None = None,
    hoist_flat_schemas: bool = False,
    infer_auth_level: bool = False,
    servers: list[dict[str, Any]] | None = None,
    contact: dict[str, Any] | None = None,
    license: dict[str, Any] | None = None,
    external_docs: dict[str, Any] | None = None,
    tags: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Compile an OpenAPI specification from the registry.

    Parameters:
        title: API title
        version: API version
        openapi_version: OpenAPI specification version ("3.0.0", "3.1.0", or "3.2.0")
        description: Description for the OpenAPI info object
        security_schemes: Security scheme definitions for components.securitySchemes.
            Example: {"BearerAuth": {"type": "http", "scheme": "bearer"}}
        route_prefix: HTTP route prefix from ``host.json``
            (``extensions.http.routePrefix``). Defaults to ``"/api"``. Pass
            ``""`` for hosts that disable the prefix or a custom value such
            as ``"/v1"``. Routes that already start with the prefix are not
            re-prefixed.
        strict: When ``True``, raise on any registry entry processing failure
            instead of logging and skipping. Useful for CI/build-time
            validation where a missing path should fail the build.
        hoist_flat_schemas: When ``True`` (opt-in, #375), structured flat
            schemas (objects/arrays with no inline ``$defs``) are promoted into
            ``components.schemas`` under their ``title`` and replaced with a
            ``$ref``, deduplicating schemas reused across endpoints. Defaults to
            ``False`` to preserve the verbatim inline-schema behaviour.
        infer_auth_level: When ``True`` (opt-in, #482), derive an OpenAPI
            security requirement from each operation's Azure Functions
            ``auth_level`` (captured on the binding during the metadata scan).
            ``FUNCTION``/``ADMIN`` map to an ``apiKey`` ``x-functions-key``
            scheme named ``AzureFunctionKey``; ``ANONYMOUS`` injects nothing.
            Inference is only applied to operations that supply no explicit
            ``@openapi(security=...)`` — user-declared security always wins.
            Requires the FunctionApp-scan path (e.g. CLI ``module:variable``);
            a plain ``@openapi``-only registry carries no ``auth_level``.
            Defaults to ``False`` for full backward compatibility.
        servers: Optional list of OpenAPI Server Objects emitted at the
            document's top-level ``servers`` field (#494). When ``None``, no
            ``servers`` key is added.
        contact: Optional Contact Object merged into ``info.contact`` (#494).
        license: Optional License Object merged into ``info.license`` (#494).
        external_docs: Optional External Documentation Object emitted at the
            document's top-level ``externalDocs`` field (#494).
        tags: Optional list of top-level Tag Objects emitted at the document's
            ``tags`` field (#494). Distinct from per-operation ``tags``.

    Returns:
        OpenAPI specification dictionary
    """
    return _generate_openapi_result(
        title,
        version,
        openapi_version,
        description,
        security_schemes,
        route_prefix,
        strict,
        registry,
        hoist_flat_schemas,
        infer_auth_level,
        servers,
        contact,
        license,
        external_docs,
        tags,
        collect_diagnostics=False,
    ).spec


def _generate_openapi_result(
    title: str = "API",
    version: str = "1.0.0",
    openapi_version: str = OPENAPI_VERSION_3_1,
    description: str = DEFAULT_OPENAPI_INFO_DESCRIPTION,
    security_schemes: dict[str, dict[str, Any]] | None = None,
    route_prefix: str = DEFAULT_ROUTE_PREFIX,
    strict: bool = False,
    registry: OpenAPIRegistry | None = None,
    hoist_flat_schemas: bool = False,
    infer_auth_level: bool = False,
    servers: list[dict[str, Any]] | None = None,
    contact: dict[str, Any] | None = None,
    license: dict[str, Any] | None = None,
    external_docs: dict[str, Any] | None = None,
    tags: list[dict[str, Any]] | None = None,
    *,
    collect_diagnostics: bool = True,
) -> GenerationResult:
    if openapi_version not in (OPENAPI_VERSION_3_0, OPENAPI_VERSION_3_1, OPENAPI_VERSION_3_2):
        raise OpenAPISpecConfigError(
            f"Unsupported OpenAPI version: {openapi_version}. Supported: "
            f"{OPENAPI_VERSION_3_0}, {OPENAPI_VERSION_3_1}, {OPENAPI_VERSION_3_2}"
        )

    normalized_prefix = normalize_route_prefix(route_prefix)

    events = GenerationEvents()
    duplicate_operations = events.duplicate_operations
    generation_drops = events.downgrade_drops
    schema_substitutions = events.schema_substitutions
    skipped_operations = events.skipped_operations
    diagnostics_ready = False
    _diag_registry = registry if registry is not None else _default_registry
    try:
        with _diag_registry.lock:
            registry_entries = _entry_snapshot(registry)
            diagnostics_ready = True
            scan_warnings = (
                (
                    *_collect_skew_warnings(entries=registry_entries),
                    *_collect_discovery_warnings(registry),
                    *_collect_empty_discovery_warnings(registry),
                )
                if collect_diagnostics
                else ()
            )
        binding_warnings = (
            tuple(_collect_binding_mismatch_warnings(entries=registry_entries))
            if collect_diagnostics
            else ()
        )
        paths: dict[str, dict[str, Any]] = {}
        components: dict[str, Any] = {"schemas": {}}
        build_context = BuildContext(
            components,
            events,
            openapi_version,
            strict,
            hoist_flat_schemas,
            model_to_schema,
            3 if collect_diagnostics else 4,
        )

        for func_name, meta in registry_entries.items():
            try:
                logical_name = meta.get("function_name") or func_name
                resolved = resolve_operation(func_name, meta, normalized_prefix)

                responses = build_responses((func_name, meta), resolved, build_context)

                op_parameters = build_parameters((func_name, meta), resolved, build_context)

                # security --------------------------------------------------------
                security: list[dict[str, list[str]]] = meta.get("security", [])
                security_declared = bool(meta.get("_security_declared"))
                # Infer from auth_level only when the operation declares no
                # explicit security (user-declared security always wins) and the
                # opt-in flag is set (#482). The binding-captured ``_auth_level``
                # is only present on the FunctionApp-scan path.
                if infer_auth_level and not security_declared:
                    _inferred = _infer_auth_security(meta.get("_auth_level"))
                    if _inferred is not None:
                        security = _inferred[0]

                request_body_obj = build_request_body((func_name, meta), resolved, build_context)

                emit_operations(
                    (func_name, meta),
                    resolved,
                    OperationParts(
                        responses, op_parameters, security, security_declared, request_body_obj
                    ),
                    paths=paths,
                    events=events,
                    strict=strict,
                    logger=logger,
                )

            except OpenAPISpecConfigError:
                # Configuration contract violations (e.g. querystring misuse)
                # must always surface, regardless of strict mode.
                raise
            except (KeyError, TypeError, ValueError) as exc:
                if strict:
                    logger.error("Failed to process function %s (strict mode)", func_name)
                    raise
                logger.exception("Failed to process function %s", func_name)
                skipped_operations.append(
                    f"{logical_name}: operation omitted from the spec ({exc!r})"
                )
                continue

        spec: dict[str, Any] = {
            "openapi": openapi_version,
            "info": {
                "title": title,
                "version": version,
                "description": description,
            },
            "paths": paths,
        }

        lossy_conversion_warnings = convert_inline_schemas(spec, components, strict)

        # Top-level and info metadata passthrough (#494). Each field is emitted
        # only when supplied; contact/license nest under ``info`` while
        # servers/externalDocs/tags sit at the document root.
        if contact is not None:
            spec["info"]["contact"] = copy.deepcopy(contact)
        if license is not None:
            spec["info"]["license"] = copy.deepcopy(license)
        if servers is not None:
            spec["servers"] = copy.deepcopy(servers)
        if external_docs is not None:
            spec["externalDocs"] = copy.deepcopy(external_docs)
        if tags is not None:
            spec["tags"] = copy.deepcopy(tags)

        all_security_schemes = build_security_schemes(
            registry_entries, security_schemes, infer_auth_level
        )

        if all_security_schemes:
            components["securitySchemes"] = all_security_schemes

        lossy_conversion_warnings.extend(convert_components(spec, components, strict))

        spec = _normalize_spec_output(spec)

        validation_warnings = _validate_spec(spec)
        pre_transform_validation = tuple(validation_warnings)
        traversal_changed = collect_diagnostics and any(
            method not in STANDARD_OPENAPI_METHODS
            and method not in _RESERVED_PATH_ITEM_FIELDS
            or (method == "query" and openapi_version != OPENAPI_VERSION_3_2)
            for path_item in spec["paths"].values()
            for method in path_item
        )
        # Custom (non-standard) HTTP methods are validated above as ordinary
        # operations, then relocated: under 3.2 into each path item's
        # ``additionalOperations`` map, and under 3.0/3.1 dropped (the format has
        # no way to express them) with a warning.
        # Custom-method restructuring and query removal are the two constructs
        # that vanish on a pre-3.2 downgrade. Record them on the registry's
        # downgrade-drop channel so ``collect_spec_warnings`` / ``--fail-on-warnings``
        # can observe silent API-contract loss (#479), in addition to logging.
        downgrade_drops = _restructure_additional_operations(spec, openapi_version)
        downgrade_drops.extend(_drop_unsupported_query(spec, openapi_version))
        # Lossy OpenAPI 3.0 schema approximations (#782, e.g. a heterogeneous
        # tuple down-converted to items.anyOf) and residual 3.1-only constructs
        # the conversion could not normalize (#858) share the same silent-loss
        # shape as a custom-method/query drop, so they are reported through
        # the identical downgrade-drop channel and strict/non-strict gate.
        downgrade_drops.extend(lossy_conversion_warnings)
        validation_warnings.extend(downgrade_drops)
        generation_drops.extend(downgrade_drops)
        for warning in validation_warnings:
            logger.warning("OpenAPI spec validation: %s", warning)

        if strict and validation_warnings:
            raise OpenAPISpecConfigError(
                "Strict mode: generated spec has validation errors:\n"
                + "\n".join(f"  - {w}" for w in validation_warnings)
            )

        logger.info(
            f"Generated OpenAPI {openapi_version} spec with {len(paths)} paths "
            f"for {len(registry_entries)} functions"
        )
        diagnostics = (
            (
                *scan_warnings,
                *_collect_duplicate_operation_warnings(registry, duplicate_operations),
                *_collect_downgrade_drop_warnings(registry, generation_drops),
                *_collect_schema_substitution_warnings(registry, schema_substitutions),
                *_collect_skipped_operation_warnings(registry, skipped_operations),
                *binding_warnings,
            )
            if collect_diagnostics
            else ()
        )
        return GenerationResult(spec, diagnostics, pre_transform_validation, traversal_changed)

    except OpenAPISpecConfigError:
        raise
    except Exception as e:
        if strict and isinstance(e, (KeyError, TypeError, ValueError)):
            raise
        logger.error(f"Failed to generate OpenAPI specification: {str(e)}")
        raise RuntimeError("Failed to generate OpenAPI specification") from e
    finally:
        # Publish even on failure: callers historically observed the events
        # recorded before an exception, but snapshot failures never reset them.
        if diagnostics_ready:
            events.publish(_diag_registry)


_PATH_PARAM_RE = re.compile(r"\{([^}]+)\}")

# Path Item Object fields (OpenAPI 3.x Path Item Object) that hold Path Item
# metadata rather than an operation. ``additionalOperations`` is listed too:
# it is a *map* of operations, not an operation itself, so it is unpacked
# into its own nested entries by ``_iter_path_operations`` below instead of
# being yielded as a single operation keyed "ADDITIONALOPERATIONS" (#785).
_PATH_ITEM_METADATA_FIELDS: frozenset[str] = frozenset(
    {"summary", "description", "servers", "parameters", "$ref", "additionalOperations"}
)


def _iter_path_operations(path_item: dict[str, Any]) -> Iterator[tuple[str, dict[str, Any]]]:
    """Yield every operation on a Path Item Object as ``(method_label, operation)``.

    Treats any directly-keyed, dict-valued field as an operation -- standard
    methods, ``query``, and (pre-#471-restructuring) a custom method still
    keyed directly -- except the Path Item Object's own metadata fields.
    ``additionalOperations`` is unpacked into its own nested entries instead
    of being yielded as one operation, so a custom method such as
    ``PROPFIND`` is validated against its own parameters rather than the map
    that contains it. Used consistently by ``_validate_spec`` so the
    pre-restructuring and final-document checks agree (#785).
    """
    for method, operation in path_item.items():
        if method == "additionalOperations":
            if isinstance(operation, dict):
                yield from operation.items()
            continue
        if method in _PATH_ITEM_METADATA_FIELDS or not isinstance(operation, dict):
            continue
        yield method.upper(), operation


def _validate_spec(spec: dict[str, Any]) -> list[str]:
    """Post-generation validation of the OpenAPI spec.

    Returns a list of warning messages.  The caller (``generate_openapi_spec``)
    logs them and raises ``OpenAPISpecConfigError`` when ``strict=True``.

    Checks performed:
    - ``operationId`` is unique across the whole spec.
    - ``operationId`` is not an empty string.
    - ``(name, in)`` pairs are unique within each operation.
    - ``parameter['in']`` is one of path / query / header / cookie.
    - Path parameters have ``required: true``.
    - Route template variables have matching ``in: 'path'`` parameters.
    - No extra ``in: 'path'`` parameters absent from the route template.
    - Response status keys are 100–599 or ``'default'``.
    """
    _VALID_PARAM_LOCATIONS = {"path", "query", "header", "cookie"}
    # ``querystring`` is a 3.2 location. Accept it only there, so a 3.0/3.1
    # document still reports it while a valid 3.2 one stops being flagged.
    if spec.get("openapi") == OPENAPI_VERSION_3_2:
        _VALID_PARAM_LOCATIONS = _VALID_PARAM_LOCATIONS | {"querystring"}

    def _valid_response_status(status: str) -> bool:
        if status == "default":
            return True
        # Wildcard range codes (OpenAPI 3.x §4.8.16): 1XX-5XX, case-insensitive
        upper = status.upper()
        if len(upper) == 3 and upper[0] in "12345" and upper[1:] == "XX":
            return True
        return status.isdigit() and 100 <= int(status) <= 599

    warnings: list[str] = []
    seen_operation_ids: dict[str, str] = {}  # operationId → "METHOD path"

    license_metadata = spec.get("info", {}).get("license")
    if isinstance(license_metadata, dict) and not license_metadata.get("name", "").strip():
        warnings.append("License Object must define a non-empty 'name'")

    for path, methods in spec.get("paths", {}).items():
        template_vars = set(_PATH_PARAM_RE.findall(path))

        for method_label, operation in _iter_path_operations(methods):
            op_label = f"{method_label} {path}"

            # --- operationId uniqueness + non-empty ---
            op_id = operation.get("operationId")
            if op_id is not None:
                if op_id == "":
                    warnings.append(f"Empty operationId in {op_label}")
                elif op_id in seen_operation_ids:
                    warnings.append(
                        f"Duplicate operationId '{op_id}': "
                        f"used by {seen_operation_ids[op_id]} and {op_label}"
                    )
                else:
                    seen_operation_ids[op_id] = op_label

            # --- parameter validation ---
            params = operation.get("parameters", [])
            path_param_names: set[str] = set()
            seen_param_keys: set[tuple[str, str]] = set()

            for param in params:
                name = param.get("name", "")
                location = param.get("in", "")
                key = (name, location)

                if key in seen_param_keys:
                    warnings.append(f"Duplicate parameter ({location}:{name}) in {op_label}")
                seen_param_keys.add(key)

                if location not in _VALID_PARAM_LOCATIONS:
                    warnings.append(
                        f"Invalid parameter location '{location}' for '{name}' in {op_label}; "
                        f"must be one of: {', '.join(sorted(_VALID_PARAM_LOCATIONS))}"
                    )

                has_schema = "schema" in param
                has_content = "content" in param
                if has_schema == has_content:
                    warnings.append(
                        f"Parameter '{name}' in {op_label} must define exactly one of "
                        "'schema' or 'content'"
                    )

                if location == "path":
                    path_param_names.add(name)
                    if not param.get("required", False):
                        warnings.append(f"Path parameter '{name}' in {op_label} must be required")

            # --- template var ↔ path parameter matching ---
            missing = template_vars - path_param_names
            for var in sorted(missing):
                warnings.append(
                    f"Route template variable '{{{var}}}' in {op_label} "
                    "has no matching path parameter definition"
                )

            extra = path_param_names - template_vars
            for var in sorted(extra):
                warnings.append(
                    f"Path parameter '{var}' in {op_label} is not present in route template"
                )

            # --- response status validation ---
            for status in operation.get("responses", {}):
                if not _valid_response_status(str(status)):
                    warnings.append(
                        f"Invalid response status '{status}' in {op_label}; "
                        "must be an integer 100–599 or 'default'"
                    )

    return warnings


def _normalize_spec_output(spec: dict[str, Any]) -> dict[str, Any]:
    """Sort paths, schemas, and securitySchemes for deterministic output."""
    components = spec.get("components") or {}
    if "schemas" in components:
        components["schemas"] = dict(sorted(components["schemas"].items()))
    if "securitySchemes" in components:
        components["securitySchemes"] = dict(sorted(components["securitySchemes"].items()))
    if components:
        spec["components"] = components
    if "paths" in spec:
        spec["paths"] = dict(sorted(spec["paths"].items()))
    return spec


def _drop_unsupported_query(spec: dict[str, Any], openapi_version: str) -> list[str]:
    """Drop ``query`` operations from pre-3.2 specs (#472).

    The ``query`` HTTP method is a first-class path-item operation field only in
    OpenAPI 3.2. Under 3.0/3.1 there is no way to represent it, so any ``query``
    operation is removed and a warning message is returned. Under 3.2 (and for
    paths without a ``query`` operation) nothing is changed and an empty list is
    returned.
    """
    if openapi_version == OPENAPI_VERSION_3_2:
        return []
    warnings: list[str] = []
    for path, path_item in spec.get("paths", {}).items():
        if isinstance(path_item, dict) and "query" in path_item:
            path_item.pop("query")
            warnings.append(
                f"The 'query' HTTP method on {path} requires OpenAPI 3.2; "
                f"dropped from the {openapi_version} spec"
            )
    return warnings


# Path-item fields that are NOT non-standard operations and therefore must never
# be moved into ``additionalOperations``. ``query`` is a first-class OpenAPI 3.2
# operation field, so it is never treated as an additionalOperations candidate;
# its removal on pre-3.2 targets is owned by the dedicated query-compat step
# (``_drop_unsupported_query``, #472), keeping that concern in one place. The
# remaining entries are the OpenAPI path-item metadata fields.
_RESERVED_PATH_ITEM_FIELDS: frozenset[str] = frozenset(
    {"summary", "description", "servers", "parameters", "$ref", "query", "additionalOperations"}
)


def _restructure_additional_operations(spec: dict[str, Any], openapi_version: str) -> list[str]:
    """Relocate non-standard HTTP method operations (#471).

    Operations keyed by a method outside :data:`STANDARD_OPENAPI_METHODS`
    cannot appear as ordinary path-item fields. Under OpenAPI 3.2 they are moved
    into the path item's ``additionalOperations`` map (keyed by the uppercased
    method name); under 3.0/3.1 they are removed because the format cannot
    represent them.

    Returns a list of human-readable warning messages for methods dropped from a
    pre-3.2 spec (empty for 3.2, and for specs with only standard methods).
    """
    warnings: list[str] = []
    for path, path_item in spec.get("paths", {}).items():
        if not isinstance(path_item, dict):
            continue
        custom_methods = sorted(
            method
            for method, operation in path_item.items()
            if method not in STANDARD_OPENAPI_METHODS
            and method not in _RESERVED_PATH_ITEM_FIELDS
            and isinstance(operation, dict)
        )
        if not custom_methods:
            continue

        if openapi_version == OPENAPI_VERSION_3_2:
            additional = path_item.setdefault("additionalOperations", {})
            for method in custom_methods:
                additional[method.upper()] = path_item.pop(method)
            path_item["additionalOperations"] = dict(sorted(additional.items()))
        else:
            for method in custom_methods:
                path_item.pop(method)
                warnings.append(
                    f"Non-standard HTTP method '{method.upper()}' on {path} requires "
                    f"OpenAPI 3.2 (additionalOperations); dropped from the "
                    f"{openapi_version} spec"
                )

    return warnings


def get_openapi_json(
    title: str = "API",
    version: str = "1.0.0",
    openapi_version: str = OPENAPI_VERSION_3_1,
    description: str = DEFAULT_OPENAPI_INFO_DESCRIPTION,
    security_schemes: dict[str, dict[str, Any]] | None = None,
    route_prefix: str = DEFAULT_ROUTE_PREFIX,
    strict: bool = False,
    registry: OpenAPIRegistry | None = None,
    hoist_flat_schemas: bool = False,
    infer_auth_level: bool = False,
    servers: list[dict[str, Any]] | None = None,
    contact: dict[str, Any] | None = None,
    license: dict[str, Any] | None = None,
    external_docs: dict[str, Any] | None = None,
    tags: list[dict[str, Any]] | None = None,
) -> str:
    """Return the spec as pretty-printed JSON (UTF-8).

    Parameters:
        title: API title
        version: API version
        openapi_version: OpenAPI specification version ("3.0.0", "3.1.0", or "3.2.0")
        description: Description for the OpenAPI info object
        security_schemes: Security scheme definitions for components.securitySchemes.
        route_prefix: HTTP route prefix from ``host.json``
            (``extensions.http.routePrefix``). Defaults to ``"/api"``. Pass
            ``""`` for hosts that disable the prefix or a custom value such
            as ``"/v1"``.
        strict: When ``True``, raise on any registry entry processing failure.
        registry: Inject a custom :class:`OpenAPIRegistry` instead of the shared
            global one. Defaults to ``None`` (the process-wide registry).
        hoist_flat_schemas: When ``True`` (opt-in, #375), structured flat
            schemas are promoted into ``components.schemas``. Defaults to
            ``False`` to preserve the existing generated spec shape.
        infer_auth_level: When ``True`` (opt-in, #482), derive OpenAPI security
            from each operation's Azure Functions ``auth_level``. Defaults to
            ``False``. See :func:`generate_openapi_spec` for details.

    Returns:
        OpenAPI spec in JSON format.
    """
    try:
        metadata: dict[str, Any] = {
            key: value
            for key, value in {
                "servers": servers,
                "contact": contact,
                "license": license,
                "external_docs": external_docs,
                "tags": tags,
            }.items()
            if value is not None
        }
        spec = generate_openapi_spec(
            title,
            version,
            openapi_version,
            description=description,
            security_schemes=security_schemes,
            route_prefix=route_prefix,
            strict=strict,
            hoist_flat_schemas=hoist_flat_schemas,
            infer_auth_level=infer_auth_level,
            registry=registry,
            **metadata,
        )
        return json.dumps(spec, indent=2, ensure_ascii=False)
    except OpenAPISpecConfigError:
        raise
    except Exception as e:
        logger.error(f"Failed to generate OpenAPI JSON: {str(e)}")
        raise RuntimeError("Failed to generate OpenAPI JSON") from e


def get_openapi_yaml(
    title: str = "API",
    version: str = "1.0.0",
    openapi_version: str = OPENAPI_VERSION_3_1,
    description: str = DEFAULT_OPENAPI_INFO_DESCRIPTION,
    security_schemes: dict[str, dict[str, Any]] | None = None,
    route_prefix: str = DEFAULT_ROUTE_PREFIX,
    strict: bool = False,
    registry: OpenAPIRegistry | None = None,
    hoist_flat_schemas: bool = False,
    infer_auth_level: bool = False,
    servers: list[dict[str, Any]] | None = None,
    contact: dict[str, Any] | None = None,
    license: dict[str, Any] | None = None,
    external_docs: dict[str, Any] | None = None,
    tags: list[dict[str, Any]] | None = None,
) -> str:
    """Return the spec as YAML.

    Parameters:
        title: API title
        version: API version
        openapi_version: OpenAPI specification version ("3.0.0", "3.1.0", or "3.2.0")
        description: Description for the OpenAPI info object
        security_schemes: Security scheme definitions for components.securitySchemes.
        route_prefix: HTTP route prefix from ``host.json``
            (``extensions.http.routePrefix``). Defaults to ``"/api"``. Pass
            ``""`` for hosts that disable the prefix or a custom value such
            as ``"/v1"``.
        strict: When ``True``, raise on any registry entry processing failure.
        registry: Inject a custom :class:`OpenAPIRegistry` instead of the shared
            global one. Defaults to ``None`` (the process-wide registry).
        hoist_flat_schemas: When ``True`` (opt-in, #375), structured flat
            schemas are promoted into ``components.schemas``. Defaults to
            ``False`` to preserve the existing generated spec shape.
        infer_auth_level: When ``True`` (opt-in, #482), derive OpenAPI security
            from each operation's Azure Functions ``auth_level``. Defaults to
            ``False``. See :func:`generate_openapi_spec` for details.

    Returns:
        OpenAPI spec in YAML format.
    """
    try:
        metadata: dict[str, Any] = {
            key: value
            for key, value in {
                "servers": servers,
                "contact": contact,
                "license": license,
                "external_docs": external_docs,
                "tags": tags,
            }.items()
            if value is not None
        }
        spec = generate_openapi_spec(
            title,
            version,
            openapi_version,
            description=description,
            security_schemes=security_schemes,
            route_prefix=route_prefix,
            strict=strict,
            hoist_flat_schemas=hoist_flat_schemas,
            infer_auth_level=infer_auth_level,
            registry=registry,
            **metadata,
        )
        return yaml.safe_dump(spec, sort_keys=False, allow_unicode=True)
    except OpenAPISpecConfigError:
        raise
    except Exception as e:
        logger.error(f"Failed to generate OpenAPI YAML: {str(e)}")
        raise RuntimeError("Failed to generate OpenAPI YAML") from e


# Human-readable messages for each structured skew warning code. Kept here (not
# on the enum) so the wording can evolve without touching the stable code values.
_SKEW_MESSAGES: dict[WarningCode, str] = {
    WarningCode.VERSION_SKEW: (
        "Endpoint contract version is unsupported; the endpoint namespace was "
        "rejected and the operation was generated from the HTTP binding alone, "
        "so it may not match the intended contract."
    ),
    WarningCode.AMBIGUOUS_NAMESPACE: (
        "Validation metadata could not be merged: the short function name is "
        "shared across modules. Registered a standalone endpoint instead."
    ),
}

# Discovery-skipped is not a skew signal, so its message lives outside
# ``_SKEW_MESSAGES``. The recorded SDK ``reason`` (which itself names the
# function) is appended by :func:`_collect_discovery_warnings` for attribution.
_DISCOVERY_SKIPPED_MESSAGE = (
    "A function builder could not be built during discovery and was omitted from the spec"
)

# Empty-discovery is distinct from a builder-build failure (#380): the scanned
# application object exposed no builders at all, so no per-builder failure
# occurred. It carries its own message so ``--fail-on-warnings`` users are not
# told a builder "could not be built" when none was ever present.
_EMPTY_DISCOVERY_MESSAGE = "No function builders were discovered on the scanned application object"


# Duplicate-operation is a merge-time collision, not a skew signal: two
# registrations resolve to the same METHOD path and the last one silently
# overwrites the earlier operation. The recorded ``METHOD path`` is appended by
# :func:`_collect_duplicate_operation_warnings` for attribution.
_DUPLICATE_OPERATION_MESSAGE = (
    "A duplicate METHOD path collision dropped an operation; only the last "
    "@openapi registration appears in the spec"
)

# Method/binding mismatch is authored disagreement, not a skew signal: an
# explicit ``@openapi(method=...)`` names a verb the HTTP binding does not serve,
# so the generated operation cannot be reached at runtime.
_METHOD_BINDING_MISMATCH_MESSAGE = (
    "The explicit @openapi(method=...) is not served by the function's HTTP "
    "binding; the generated operation cannot be reached at runtime"
)


@dataclass(frozen=True)
class SpecReport:
    """An OpenAPI spec plus the structured warnings emitted while generating it.

    ``spec`` is byte-for-byte the same mapping :func:`generate_openapi_spec`
    returns; ``warnings`` surfaces version skew, namespace fallbacks, and
    post-generation validation issues that would otherwise only appear in logs.
    Consumers (notably CI) can inspect ``warnings`` to fail a build before a
    wrong-but-plausible spec is promoted to an artifact.
    """

    spec: dict[str, Any]
    warnings: tuple[SpecWarning, ...] = field(default_factory=tuple)


def _entry_snapshot(registry: OpenAPIRegistry | None) -> dict[str, dict[str, Any]]:
    """Return a detached copy of the entries for ``registry`` or the global registry."""
    return registry.snapshot() if registry is not None else get_openapi_registry()


def _collect_skew_warnings(
    registry: OpenAPIRegistry | None = None,
    *,
    entries: dict[str, dict[str, Any]] | None = None,
) -> list[SpecWarning]:
    """Derive skew warnings from ``_skew_flags`` recorded on registry entries.

    The bridge scanner tags entries at scan time; this re-derives structured
    warnings from a registry snapshot deterministically (entries sorted by key,
    codes already stored in sorted order) with no global accumulator. When
    ``registry`` is provided its snapshot is used instead of the global one, so
    warnings stay isolated to the same registry the spec was built from. A caller
    that already holds a detached ``entries`` snapshot may pass it to avoid
    copying the registry again.
    """
    collected: list[SpecWarning] = []
    snapshot = entries if entries is not None else _entry_snapshot(registry)
    for key, entry in sorted(snapshot.items()):
        flags = entry.get("_skew_flags") or []
        function_name = entry.get("function_name") or key
        for code_value in flags:
            code = WarningCode(code_value)
            collected.append(
                SpecWarning(
                    code=code,
                    message=_SKEW_MESSAGES.get(code, code.value),
                    function_name=function_name,
                )
            )
    return collected


def _collect_discovery_warnings(
    registry: OpenAPIRegistry | None = None,
) -> list[SpecWarning]:
    """Derive discovery-skipped warnings from the registry's recorded skips.

    The scan adapter records every function builder it could not build (see
    :meth:`OpenAPIRegistry.add_discovery_warning`); this turns each recorded
    ``(function_name, reason)`` into a structured :class:`SpecWarning` so a
    silently omitted endpoint is observable to CI. When ``registry`` is provided
    its skips are used, keeping warnings isolated to the same registry the spec
    was built from; otherwise the process-wide global registry is consulted.
    """
    reg = registry if registry is not None else _default_registry
    return [
        SpecWarning(
            code=WarningCode.DISCOVERY_SKIPPED,
            message=f"{_DISCOVERY_SKIPPED_MESSAGE}: {reason}",
            function_name=function_name,
        )
        for function_name, reason in reg.discovery_warnings
    ]


def _collect_empty_discovery_warnings(
    registry: OpenAPIRegistry | None = None,
) -> list[SpecWarning]:
    """Derive empty-discovery warnings from the registry's recorded empty scans.

    A scanned application object that exposes no function builders (#380) is a
    distinct condition from a builder-build failure, so it gets its own
    :class:`WarningCode.EMPTY_DISCOVERY` rather than reusing the builder-failure
    template. When ``registry`` is provided its records are used, keeping
    warnings isolated to the same registry the spec was built from.
    """
    reg = registry if registry is not None else _default_registry
    return [
        SpecWarning(
            code=WarningCode.EMPTY_DISCOVERY,
            message=f"{_EMPTY_DISCOVERY_MESSAGE} ({app_repr})",
            function_name=None,
        )
        for app_repr in reg.empty_discoveries
    ]


def _collect_duplicate_operation_warnings(
    registry: OpenAPIRegistry | None = None,
    events: list[tuple[str, str]] | None = None,
) -> list[SpecWarning]:
    """Derive duplicate-operation warnings from the registry's recorded collisions.

    When two ``@openapi`` registrations resolve to the same ``METHOD path`` the
    spec generator keeps only the last operation and drops the earlier one (#386);
    :meth:`OpenAPIRegistry.add_duplicate_operation` records each such collision
    during generation. This turns each recorded ``METHOD path`` into a structured
    :class:`WarningCode.DUPLICATE_OPERATION` so ``--fail-on-warnings`` can observe
    a silently dropped operation instead of it only appearing in the logs. When
    ``registry`` is provided its records are used, keeping warnings isolated to the
    same registry the spec was built from.
    """
    reg = registry if registry is not None else _default_registry
    return [
        SpecWarning(
            code=WarningCode.DUPLICATE_OPERATION,
            message=f"{_DUPLICATE_OPERATION_MESSAGE}: {operation}",
            function_name=None,
        )
        for operation in (
            reg.duplicate_operations
            if events is None
            else sorted({f"{method.upper()} {path}" for method, path in events})
        )
    ]


def _collect_downgrade_drop_warnings(
    registry: OpenAPIRegistry | None = None,
    events: list[str] | None = None,
) -> list[SpecWarning]:
    """Derive version-downgrade-drop warnings from the registry's recorded drops.

    When a spec is generated for a pre-3.2 target, custom-method operations and
    ``query`` operations cannot be represented and are removed (#471, #472);
    :meth:`OpenAPIRegistry.add_downgrade_drop` records each removal during
    generation. This turns each recorded drop into a structured
    :class:`WarningCode.VERSION_DOWNGRADE_DROP` so ``--fail-on-warnings`` can
    observe silently lost API contract instead of it only appearing in the logs
    (#479). When ``registry`` is provided its records are used, keeping warnings
    isolated to the same registry the spec was built from.
    """
    reg = registry if registry is not None else _default_registry
    return [
        SpecWarning(
            code=WarningCode.VERSION_DOWNGRADE_DROP,
            message=message,
            function_name=None,
        )
        for message in (reg.downgrade_drops if events is None else sorted(set(events)))
    ]


def _collect_schema_substitution_warnings(
    registry: OpenAPIRegistry | None = None,
    events: list[SpecWarning] | None = None,
) -> list[SpecWarning]:
    """Derive schema-substitution warnings from the registry's recorded failures.

    Non-strict generation keeps emitting a document when an explicitly supplied
    request/response model cannot be converted, substituting a generic object
    schema or the default response. The substitution leaves no trace in the
    finished spec, so :func:`collect_spec_warnings` cannot reconstruct it;
    :meth:`OpenAPIRegistry.add_schema_substitution` records it during generation
    instead (#610). Strict generation raises rather than substituting, so this
    channel is empty there.
    """
    reg = registry if registry is not None else _default_registry
    if events is None:
        return reg.schema_substitutions
    return sorted(
        set(events),
        key=lambda warning: (
            warning.path or "",
            warning.method or "",
            warning.location or "",
            warning.function_name or "",
            warning.message,
        ),
    )


def _collect_skipped_operation_warnings(
    registry: OpenAPIRegistry | None = None,
    events: list[str] | None = None,
) -> list[SpecWarning]:
    """Derive skipped-operation warnings from the registry's recorded omissions.

    Non-strict generation skips a registry entry that raises while being
    processed. The operation is simply absent from the result, so a consumer
    cannot tell it was ever expected; :meth:`OpenAPIRegistry.add_skipped_operation`
    records the omission during generation (#610). Strict generation re-raises,
    so this channel is empty there.
    """
    reg = registry if registry is not None else _default_registry
    return [
        SpecWarning(
            code=WarningCode.OPERATION_SKIPPED,
            message=message,
            function_name=message.split(":", 1)[0] or None,
        )
        for message in (reg.skipped_operations if events is None else sorted(set(events)))
    ]


def _collect_binding_mismatch_warnings(
    registry: OpenAPIRegistry | None = None,
    *,
    entries: dict[str, dict[str, Any]] | None = None,
) -> list[SpecWarning]:
    """Derive method/binding mismatch warnings from stamped registry entries.

    The bridge scanner stamps ``_binding_methods`` (the binding's method set) on
    entries whose method was set by an explicit ``@openapi(method=...)`` rather
    than inferred from the binding. When that explicit method is absent from the
    binding's served verbs the generated operation is unreachable at runtime, so
    a :class:`WarningCode.METHOD_BINDING_MISMATCH` is surfaced. Entries with an
    unspecified binding (no ``_binding_methods`` stamp) are never flagged: the
    runtime answers every verb, so nothing can contradict the authored method.
    Ordering is deterministic (entries sorted by registry key). A caller that
    already holds a detached ``entries`` snapshot may pass it to avoid copying the
    registry again.
    """
    collected: list[SpecWarning] = []
    snapshot = entries if entries is not None else _entry_snapshot(registry)
    for key, entry in sorted(snapshot.items()):
        binding_methods = entry.get("_binding_methods")
        if not binding_methods:
            continue
        method = entry.get("method")
        if method is None:
            continue
        if str(method).lower() in {str(m).lower() for m in binding_methods}:
            continue
        collected.append(
            SpecWarning(
                code=WarningCode.METHOD_BINDING_MISMATCH,
                message=_METHOD_BINDING_MISMATCH_MESSAGE,
                function_name=entry.get("function_name") or key,
            )
        )
    return collected


def generate_openapi_report(
    title: str = "API",
    version: str = "1.0.0",
    openapi_version: str = OPENAPI_VERSION_3_1,
    description: str = DEFAULT_OPENAPI_INFO_DESCRIPTION,
    security_schemes: dict[str, dict[str, Any]] | None = None,
    route_prefix: str = DEFAULT_ROUTE_PREFIX,
    strict: bool = False,
    registry: OpenAPIRegistry | None = None,
    hoist_flat_schemas: bool = False,
    infer_auth_level: bool = False,
    servers: list[dict[str, Any]] | None = None,
    contact: dict[str, Any] | None = None,
    license: dict[str, Any] | None = None,
    external_docs: dict[str, Any] | None = None,
    tags: list[dict[str, Any]] | None = None,
) -> SpecReport:
    """Generate the spec together with structured, machine-readable warnings.

    Mirrors :func:`generate_openapi_spec` and returns the identical spec mapping
    alongside a tuple of :class:`~azure_functions_openapi._warnings.SpecWarning`.
    Warnings combine scan-time skew signals (version skew, namespace fallback,
    ambiguous namespace) with post-generation spec validation findings, so a
    caller can gate a build on their presence without parsing log output.

    Parameters mirror :func:`generate_openapi_spec`.

    Returns:
        A :class:`SpecReport` with ``spec`` and a deterministic ``warnings`` tuple.
    """
    result = _generate_openapi_result(
        title,
        version,
        openapi_version,
        description=description,
        security_schemes=security_schemes,
        route_prefix=route_prefix,
        strict=strict,
        hoist_flat_schemas=hoist_flat_schemas,
        infer_auth_level=infer_auth_level,
        servers=servers,
        contact=contact,
        license=license,
        external_docs=external_docs,
        tags=tags,
        registry=registry,
    )
    return _report_generation_result(result)


def _report_generation_result(result: GenerationResult) -> SpecReport:
    messages = (
        _validate_spec(result.spec) if result.traversal_changed else result.validation_messages
    )
    return SpecReport(
        spec=result.spec,
        warnings=(
            *result.diagnostics,
            *(
                SpecWarning(code=WarningCode.SPEC_VALIDATION, message=message)
                for message in messages
            ),
        ),
    )


def collect_spec_warnings(
    spec: dict[str, Any], registry: OpenAPIRegistry | None = None
) -> tuple[SpecWarning, ...]:
    """Derive the deterministic warning tuple for an already-generated spec.

    Combines scan-time skew signals (version skew, namespace fallback, ambiguous
    namespace) read from the registry with post-generation spec-validation
    findings. Exposed separately so the CLI can pair it with a spec it generated
    (or mocked) without regenerating.

    Parameters:
        spec: The generated OpenAPI document to validate.
        registry: Optional injected registry whose snapshot the skew warnings
            are derived from. Defaults to the process-wide global registry so
            the warnings match the spec built from that same registry.

    Returns:
        A deterministic tuple of :class:`SpecWarning`.
    """
    entries = _entry_snapshot(registry)
    warnings_list: list[SpecWarning] = _collect_skew_warnings(entries=entries)
    warnings_list.extend(_collect_discovery_warnings(registry))
    warnings_list.extend(_collect_empty_discovery_warnings(registry))
    warnings_list.extend(_collect_duplicate_operation_warnings(registry))
    warnings_list.extend(_collect_downgrade_drop_warnings(registry))
    warnings_list.extend(_collect_schema_substitution_warnings(registry))
    warnings_list.extend(_collect_skipped_operation_warnings(registry))
    warnings_list.extend(_collect_binding_mismatch_warnings(entries=entries))
    for message in _validate_spec(spec):
        warnings_list.append(SpecWarning(code=WarningCode.SPEC_VALIDATION, message=message))
    return tuple(warnings_list)

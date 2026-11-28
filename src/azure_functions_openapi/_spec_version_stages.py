from __future__ import annotations

from typing import Any

from azure_functions_openapi._schema_version_conversion import (
    _check_operation_schemas_3_0_compatible,
    _check_schemas_3_0_compatible,
    _convert_operation_schemas_to_3_0,
    _convert_operation_schemas_to_3_1,
    _convert_schemas_to_3_0,
    _convert_schemas_to_3_1,
)


def convert_inline_schemas(
    spec: dict[str, Any], components: dict[str, Any], strict: bool
) -> list[str]:
    """Convert operations against the complete, still-original component map."""
    if spec["openapi"] in ("3.1.0", "3.2.0"):
        spec["info"]["summary"] = spec["info"]["title"]
        _convert_operation_schemas_to_3_1(spec["paths"])
        return []
    losses = _convert_operation_schemas_to_3_0(spec["paths"], components.get("schemas"))
    losses.extend(_check_operation_schemas_3_0_compatible(spec["paths"], strict))
    return losses


def convert_components(spec: dict[str, Any], components: dict[str, Any], strict: bool) -> list[str]:
    """Replace named schemas only after inline conversion has resolved its refs."""
    losses: list[str] = []
    if components.get("schemas"):
        if spec["openapi"] in ("3.1.0", "3.2.0"):
            components["schemas"] = _convert_schemas_to_3_1(components["schemas"])
        else:
            components["schemas"], losses = _convert_schemas_to_3_0(components["schemas"])
            losses.extend(_check_schemas_3_0_compatible(components["schemas"], strict))
    if components.get("schemas") or components.get("securitySchemes"):
        spec["components"] = components
    return losses

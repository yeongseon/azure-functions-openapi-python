from __future__ import annotations

import copy
from typing import Any

from azure_functions_openapi.exceptions import OpenAPISpecConfigError

AZURE_FUNCTION_KEY_SCHEME_NAME = "AzureFunctionKey"
_AZURE_FUNCTION_KEY_SCHEME: dict[str, Any] = {
    "type": "apiKey",
    "in": "header",
    "name": "x-functions-key",
}


def infer_auth_security(
    auth_level: Any,
) -> tuple[list[dict[str, list[str]]], dict[str, dict[str, Any]]] | None:
    if auth_level in ("function", "admin"):
        return (
            [{AZURE_FUNCTION_KEY_SCHEME_NAME: []}],
            {AZURE_FUNCTION_KEY_SCHEME_NAME: dict(_AZURE_FUNCTION_KEY_SCHEME)},
        )
    return None


def build_security_schemes(
    entries: dict[str, dict[str, Any]],
    security_schemes: dict[str, dict[str, Any]] | None,
    infer_auth_level: bool,
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if security_schemes:
        result.update(copy.deepcopy(security_schemes))
    for meta in entries.values():
        scheme = meta.get("security_scheme")
        if isinstance(scheme, dict):
            for name, definition in scheme.items():
                if name in result and result[name] != definition:
                    raise OpenAPISpecConfigError(
                        f"Conflicting security scheme definition for '{name}': "
                        f"existing={result[name]!r}, new={definition!r}"
                    )
                result[name] = copy.deepcopy(definition)
        if infer_auth_level and not meta.get("_security_declared") and not scheme:
            inferred = infer_auth_security(meta.get("_auth_level"))
            if inferred is not None:
                for name, definition in inferred[1].items():
                    if name in result and result[name] != definition:
                        raise OpenAPISpecConfigError(
                            f"Conflicting security scheme definition for '{name}': "
                            f"existing={result[name]!r}, inferred={definition!r}"
                        )
                    result[name] = definition
    return result

from __future__ import annotations

from pathlib import Path
import tomllib
from typing import Literal

from pydantic import BaseModel, ConfigDict, JsonValue, ValidationError

from azure_functions_openapi.exceptions import OpenAPISpecConfigError


class GenerationSettings(BaseModel):
    """Validated defaults for the CLI's generation command."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    app: str | None = None
    title: str = "API"
    version: str = "1.0.0"
    description: str | None = None
    output: str | None = None
    format: Literal["json", "yaml"] = "json"
    openapi_version: Literal["3.0", "3.1", "3.2"] = "3.1"
    route_prefix: str | None = None
    pretty: bool = False
    strict: bool = False
    fail_on_empty_paths: bool = False
    fail_on_warnings: bool = False
    infer_auth_level: bool = False
    isolate_app: bool = False
    hoist_flat_schemas: bool = False
    servers: list[dict[str, JsonValue]] | None = None
    contact: dict[str, JsonValue] | None = None
    license: dict[str, JsonValue] | None = None
    security_schemes: dict[str, dict[str, JsonValue]] | None = None
    external_docs: dict[str, JsonValue] | None = None
    tags: list[dict[str, JsonValue]] | None = None


def load_generation_settings(path: Path) -> GenerationSettings:
    """Read an explicitly selected TOML file; unrelated project tables are ignored."""
    try:
        with path.open("rb") as stream:
            document = tomllib.load(stream)
        # Requiring the table catches a wrong file or misspelled section instead
        # of silently generating a default (potentially public) specification.
        return GenerationSettings.model_validate(document["tool"]["azure-functions-openapi"])
    except (OSError, ValueError, KeyError, TypeError, ValidationError) as exc:
        raise OpenAPISpecConfigError(f"Cannot use settings file {path}: {exc}") from exc

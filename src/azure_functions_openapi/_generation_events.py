from __future__ import annotations

from dataclasses import dataclass, field

from azure_functions_openapi._warnings import SpecWarning
from azure_functions_openapi.registry import OpenAPIRegistry


@dataclass(slots=True)
class GenerationEvents:
    """Mutable events owned by one compilation, not by its shared registry.

    Publication replaces only last-generation channels, including on strict
    failure. Scan facts and metadata remain additive until explicitly cleared.
    Reports consume these local events rather than the published compatibility
    view, which another invocation may replace immediately.
    """

    duplicate_operations: list[tuple[str, str]] = field(default_factory=list)
    downgrade_drops: list[str] = field(default_factory=list)
    schema_substitutions: list[SpecWarning] = field(default_factory=list)
    skipped_operations: list[str] = field(default_factory=list)

    def publish(self, registry: OpenAPIRegistry) -> None:
        """Replace the historical last-generation view under one registry lock."""
        with registry.lock:
            registry.clear_duplicate_operations()
            registry.clear_downgrade_drops()
            registry.clear_generation_degradations()
            for method, path in self.duplicate_operations:
                registry.add_duplicate_operation(method, path)
            for drop in self.downgrade_drops:
                registry.add_downgrade_drop(drop)
            for substitution in self.schema_substitutions:
                registry.add_schema_substitution(substitution)
            for skipped in self.skipped_operations:
                registry.add_skipped_operation(skipped)

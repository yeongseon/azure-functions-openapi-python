from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum, auto
from typing import TypeVar, assert_never

_Value = TypeVar("_Value")


class RouteOrigin(Enum):
    EXPLICIT = auto()
    BINDING = auto()
    FALLBACK = auto()


@dataclass(frozen=True, slots=True)
class OperationProvenance:
    """Detached interpretation of legacy flags, without rewriting the live entry.

    A missing scan verdict must remain distinct from an explicit false verdict:
    only the former permits method inference from the pre-scan binding hint.
    """

    route_origin: RouteOrigin
    methods_expanded: bool | None
    expand_all_methods: bool
    response_inferred: bool

    @classmethod
    def from_entry(cls, entry: Mapping[str, _Value]) -> OperationProvenance:
        if entry.get("route") is None:
            origin = RouteOrigin.BINDING if entry.get("_route_evidence") else RouteOrigin.FALLBACK
        else:
            origin = (
                RouteOrigin.BINDING if entry.get("_route_host_relative") else RouteOrigin.EXPLICIT
            )
        return cls(
            route_origin=origin,
            methods_expanded=(
                bool(entry["_methods_expanded"]) if "_methods_expanded" in entry else None
            ),
            expand_all_methods=bool(entry.get("_expand_all_methods")),
            response_inferred=bool(entry.get("_response_inferred")),
        )

    @property
    def host_relative(self) -> bool:
        match self.route_origin:
            case RouteOrigin.BINDING | RouteOrigin.FALLBACK:
                return True
            case RouteOrigin.EXPLICIT:
                return False
            case unreachable:
                assert_never(unreachable)

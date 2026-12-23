# src/azure_functions_openapi/cli.py
from __future__ import annotations

import argparse
from collections.abc import Sequence
import importlib
from pathlib import Path
import sys

from azure_functions_openapi import _prepare_generation
from azure_functions_openapi._atomic import write_text_atomic
from azure_functions_openapi._cli_arguments import build_parser
from azure_functions_openapi._cli_route_prefix import _resolve_cli_route_prefix
from azure_functions_openapi._cli_settings import load_generation_settings
from azure_functions_openapi._warnings import WarningCode
from azure_functions_openapi.bridge import scan_endpoint_metadata
from azure_functions_openapi.exceptions import OpenAPISpecConfigError
from azure_functions_openapi.registry import OpenAPIRegistry
from azure_functions_openapi.registry import registry as default_registry
from azure_functions_openapi.spec import (
    DEFAULT_OPENAPI_INFO_DESCRIPTION,
    OPENAPI_VERSION_3_0,
    OPENAPI_VERSION_3_1,
    OPENAPI_VERSION_3_2,
    generate_openapi_report,
)


def _import_app_module(app: str) -> tuple[object | None, bool]:
    """Import a user module to trigger @openapi decorator registration.

    Accepts either ``module_name`` or ``module_name:variable`` format.
    When the ``variable`` part is provided it is resolved on the imported
    module and returned so the caller can run endpoint-metadata discovery on
    the live ``FunctionApp`` object. No variable-name guessing is performed:
    metadata discovery only runs when an explicit ``:variable`` is supplied.

    Parameters:
        app: Module import path, optionally with a ``:variable`` suffix.

    Returns:
        A ``(resolved_app, variable_given)`` tuple. ``resolved_app`` is the
        named attribute when a ``:variable`` suffix is present, otherwise
        ``None``. ``variable_given`` records whether a ``:variable`` suffix
        was supplied so the caller can emit an accurate discovery note.

    Raises:
        ValueError: If the ``--app`` value is malformed (empty module, a
            trailing ``:`` with no variable name, or a ``:variable`` that
            resolves to ``None``).
        ImportError: If the module cannot be found or fails to import.
        AttributeError: If the named variable does not exist on the module.
    """
    invocation_dir = str(Path.cwd())
    if invocation_dir not in sys.path:
        sys.path.insert(0, invocation_dir)

    module_name, sep, variable = app.partition(":")
    module_name = module_name.strip()
    if not module_name:
        raise ValueError(f"Invalid --app value: {app!r}. Expected 'module' or 'module:variable'.")
    if not sep:
        # No ``:variable`` suffix supplied — module-only import.
        importlib.import_module(module_name)
        return None, False
    variable = variable.strip()
    if not variable:
        raise ValueError(
            f"Invalid --app value: {app!r}. Expected a non-empty variable name after "
            "the ':' (e.g. 'function_app:app')."
        )
    mod = importlib.import_module(module_name)
    if not hasattr(mod, variable):
        raise AttributeError(
            f"Module '{module_name}' has no attribute '{variable}'. "
            f"Check the variable name after the colon in --app {app!r}."
        )
    resolved = getattr(mod, variable)
    if resolved is None:
        raise ValueError(
            f"Variable '{variable}' resolved to None in --app {app!r}; expected a "
            "FunctionApp object for endpoint-metadata discovery."
        )
    return resolved, True


def main(argv: Sequence[str] | None = None) -> int:
    """Main CLI entry point.

    Args:
        argv: Arguments without the program name; defaults to ``sys.argv[1:]``.
    """
    parser, generate_parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "generate" and args.config is not None:
        try:
            settings = load_generation_settings(args.config)
        except OpenAPISpecConfigError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        generate_parser.set_defaults(**settings.model_dump())
        args = parser.parse_args(argv)

    app_target = getattr(args, "app", None)
    if (
        args.command == "generate"
        and getattr(args, "infer_auth_level", False) is True
        and (
            not isinstance(app_target, str)
            or app_target.count(":") != 1
            or any(not part.strip() for part in app_target.split(":"))
        )
    ):
        generate_parser.error(
            "--infer-auth-level requires --app module:variable so the FunctionApp bindings "
            "can be scanned (for example, --app function_app:app)"
        )

    if not args.command:
        parser.print_help()
        return 1

    try:
        if args.command == "generate":
            return handle_generate(args)
        else:
            print(f"Unknown command: {args.command}", file=sys.stderr)
            return 1
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def handle_generate(args: argparse.Namespace) -> int:
    """Handle generate command."""
    try:
        active_registry: OpenAPIRegistry | None = None
        isolate = getattr(args, "isolate_app", False) is True
        # Fail closed: an explicit --isolate-app that cannot be honored must not
        # silently produce a non-isolated spec with a success exit code (#391).
        if isolate and not getattr(args, "app", None):
            print(
                "Error: --isolate-app requires --app 'module:variable' to scope "
                "the spec to a single FunctionApp, but no --app was given.",
                file=sys.stderr,
            )
            return 1
        # Import user module first so @openapi decorators populate the registry.
        # When an explicit ``module:variable`` is given, resolve the FunctionApp
        # object and run endpoint-metadata discovery so producers that register
        # only via the ``endpoint`` namespace (e.g. @validate_http) are included.
        if getattr(args, "app", None):
            try:
                resolved_app, variable_given = _import_app_module(args.app)
            except Exception as e:
                # Module-level user code runs on import and can raise anything, so
                # report the failure with the --app target and the exception type.
                print(
                    f"Error: Could not import module from --app {args.app!r}: "
                    f"{type(e).__name__}: {e}",
                    file=sys.stderr,
                )
                return 1

            route_prefix, prefix_warnings = _resolve_cli_route_prefix(args)
            if variable_given and resolved_app is not None:
                active_registry = OpenAPIRegistry()
                # One-shot discovery through the #325 adapter. `build()` is
                # idempotent; we never call the non-idempotent `get_functions()`.
                scan_endpoint_metadata(
                    resolved_app,
                    route_prefix=route_prefix,
                    registry=active_registry,
                )
            else:
                if isolate:
                    # Fail closed: honoring --isolate-app is impossible without a
                    # resolvable FunctionApp variable, and silently falling back
                    # to the shared global registry would emit a non-isolated
                    # spec with a success exit code (#391).
                    print(
                        "Error: --isolate-app cannot be honored — it requires "
                        f"--app 'module:variable', but {args.app!r} has no "
                        "':variable'. Refusing to fall back to the shared global "
                        "registry (pass e.g. 'function_app:app').",
                        file=sys.stderr,
                    )
                    return 1
                print(
                    "Note: metadata discovery skipped — no ':variable' given in "
                    f"--app {args.app!r}. Only @openapi-decorated routes were "
                    "registered on import. Pass 'module:variable' (e.g. "
                    "function_app:app) to also discover endpoint-metadata routes.",
                    file=sys.stderr,
                )
        else:
            route_prefix, prefix_warnings = _resolve_cli_route_prefix(args)

        if args.openapi_version == "3.2":
            openapi_version = OPENAPI_VERSION_3_2
        elif args.openapi_version == "3.1":
            openapi_version = OPENAPI_VERSION_3_1
        else:
            openapi_version = OPENAPI_VERSION_3_0

        description = getattr(args, "description", None)
        if not isinstance(description, str):
            description = DEFAULT_OPENAPI_INFO_DESCRIPTION

        unresolved = _prepare_generation(
            None,
            route_prefix,
            active_registry,
        )
        report = generate_openapi_report(
            args.title,
            args.version,
            openapi_version,
            description=description,
            route_prefix=route_prefix,
            strict=getattr(args, "strict", False),
            registry=active_registry,
            infer_auth_level=getattr(args, "infer_auth_level", False) is True,
            hoist_flat_schemas=vars(args).get("hoist_flat_schemas", False),
            servers=vars(args).get("servers"),
            contact=vars(args).get("contact"),
            license=vars(args).get("license"),
            security_schemes=vars(args).get("security_schemes"),
            external_docs=vars(args).get("external_docs"),
            tags=vars(args).get("tags"),
        )
        spec = report.spec
        warnings = (*report.warnings, *unresolved, *prefix_warnings)
        # Surface structured warnings (version skew / namespace fallback /
        # spec-validation) as JSON lines on stderr so CI can parse them, and
        # gate the exit code on them when --fail-on-warnings is set.
        if warnings:
            import json as _json

            for warning in warnings:
                print(
                    _json.dumps(warning.to_dict(), ensure_ascii=False),
                    file=sys.stderr,
                )
        if getattr(args, "infer_auth_level", False) is True:
            discovery_failed = any(
                warning.code in {WarningCode.EMPTY_DISCOVERY, WarningCode.DISCOVERY_SKIPPED}
                for warning in warnings
            )
            entries = (active_registry or default_registry).snapshot()
            unresolved_auth = sorted(
                str(entry.get("function_name") or key)
                for key, entry in entries.items()
                if not entry.get("_security_declared") and "_auth_level" not in entry
            )
            if discovery_failed or unresolved_auth:
                details = (
                    f" Unresolved operations: {', '.join(unresolved_auth)}."
                    if unresolved_auth
                    else ""
                )
                print(
                    "Error: auth-level inference could not resolve every emitted operation; "
                    "refusing to write a potentially public specification." + details,
                    file=sys.stderr,
                )
                return 1
        # Check for empty paths before serialising — gives a clear signal
        # instead of silently producing a spec with no routes.
        if not spec.get("paths"):
            hint = (
                "Hint: your function app imported cleanly but exposes no "
                "@openapi-decorated routes, so there is nothing to document."
                if getattr(args, "app", None)
                else (
                    "Hint: use --app <module> to import your function app before "
                    "generating (e.g. --app function_app or --app function_app:app)."
                )
            )
            print(
                "Warning: No routes found in the OpenAPI registry. "
                "The generated spec contains no paths.\n" + hint,
                file=sys.stderr,
            )
            if getattr(args, "fail_on_empty_paths", False) is True:
                return 1

        # --fail-on-warnings gate: short-circuit BEFORE writing any artifact,
        # so a wrong-but-plausible spec is never emitted (warnings were already
        # surfaced to stderr above for CI to parse). Placed AFTER the empty-paths
        # block so its diagnostic hint still prints and --fail-on-empty-paths
        # (exit 1) stays reachable when warnings and empty paths coincide.
        # unresolved-route is advisory: the implicit function-name route is often
        # correct, so it never fails --fail-on-warnings.
        gating_warnings = [w for w in warnings if w.code != WarningCode.UNRESOLVED_ROUTE]
        if getattr(args, "fail_on_warnings", False) is True and gating_warnings:
            return 2

        if args.format == "json":
            import json

            indent = 2 if getattr(args, "pretty", False) else None
            content = json.dumps(spec, indent=indent, ensure_ascii=False)
        else:
            import yaml

            content = yaml.safe_dump(spec, sort_keys=False, allow_unicode=True)

        if args.output:
            output_path = Path(args.output)
            write_text_atomic(output_path, content)
            print(f"OpenAPI specification written to {output_path}")
        else:
            # safe_dump already ends with a newline; JSON does not.
            print(content, end="" if content.endswith("\n") else "\n")

        return 0
    except OpenAPISpecConfigError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Failed to generate OpenAPI specification: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

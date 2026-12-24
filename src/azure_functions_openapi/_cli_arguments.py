import argparse
from pathlib import Path

from azure_functions_openapi import __version__


def build_parser() -> tuple[argparse.ArgumentParser, argparse.ArgumentParser]:
    parser = argparse.ArgumentParser(
        prog="azure-functions-openapi", description="Azure Functions OpenAPI CLI Tool"
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    generate = subparsers.add_parser("generate", help="Generate OpenAPI specification")
    generate.add_argument("--config", type=Path, help="TOML project settings file")
    generate.add_argument(
        "--app",
        metavar="MODULE[:VARIABLE]",
        help="Python module to import before generating the spec (module or module:variable). "
        "Warning: importing executes all module-level code; use only trusted modules.",
    )
    generate.add_argument("--title", default="API", help="API title (default: API)")
    generate.add_argument(
        "--api-version",
        "--version",
        dest="version",
        default="1.0.0",
        help="API version (default: 1.0.0)",
    )
    generate.add_argument("--description", help="API description (Markdown / CommonMark supported)")
    generate.add_argument("--output", "-o", help="Output file path")
    generate.add_argument(
        "--format",
        "-f",
        choices=["json", "yaml"],
        default="json",
        help="Output format (default: json)",
    )
    generate.add_argument(
        "--openapi-version",
        choices=["3.0", "3.1", "3.2"],
        default="3.1",
        help="OpenAPI version (default: 3.1)",
    )
    generate.add_argument(
        "--route-prefix",
        help="HTTP route prefix (default: /api). Use auto to resolve the app-setting override "
        "or host.json beside the imported app module (otherwise cwd). Pass an empty string "
        "for no prefix, or /auto for a literal auto prefix.",
    )
    generate.add_argument(
        "--pretty",
        "-p",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Pretty print output",
    )
    generate.add_argument(
        "--fail-on-empty-paths",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Exit with code 1 if the generated spec contains no paths",
    )
    generate.add_argument(
        "--strict",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Fail on malformed registry entries instead of skipping them",
    )
    generate.add_argument(
        "--fail-on-warnings",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Exit with code 2 on gating structured warnings; unresolved-route is advisory",
    )
    generate.add_argument(
        "--infer-auth-level",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Infer security from auth_level; requires --app module:variable",
    )
    generate.add_argument(
        "--isolate-app",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Require a fresh app-scoped registry via --app module:variable. Fails closed: "
        "an isolation request that cannot be honored exits non-zero rather than "
        "emitting a non-isolated spec.",
    )
    generate.add_argument(
        "--hoist-flat-schemas",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Hoist flat schemas into components.schemas",
    )
    return parser, generate

from __future__ import annotations

import re

import azure.functions as func
import pytest

from azure_functions_openapi import register_openapi_routes, render_swagger_ui
from azure_functions_openapi.swagger_ui import _SWAGGER_UI_BUNDLE_SRI, _SWAGGER_UI_CSS_SRI


@pytest.mark.parametrize(
    ("base", "origin"),
    [
        ("/static/swagger/", None),
        ("https://assets.example:8443/swagger/", "https://assets.example:8443"),
    ],
)
def test_asset_source_controls_urls_and_default_csp(base: str, origin: str | None) -> None:
    response = render_swagger_ui(asset_base_url=base)

    body = response.get_body().decode()
    assert f'href="{base.rstrip("/")}/swagger-ui.css"' in body
    assert f'src="{base.rstrip("/")}/swagger-ui-bundle.js"' in body
    assert f'integrity="{_SWAGGER_UI_CSS_SRI}"' in body
    assert f'integrity="{_SWAGGER_UI_BUNDLE_SRI}"' in body
    csp = response.headers["Content-Security-Policy"]
    assert "cdn.jsdelivr.net" not in csp
    nonce = re.search(r'<script nonce="([^"]+)">', body)
    assert nonce is not None
    assert f"'nonce-{nonce.group(1)}'" in csp
    if origin is not None:
        assert origin in csp
        assert f"{origin}/swagger" not in csp
    assert "connect-src 'self';" in csp


@pytest.mark.parametrize(
    "base",
    [
        "",
        "static/swagger",
        "//evil.example",
        "http://example.test",
        "https://",
        "/bad path",
        "/bad\\path",
        "/bad\npath",
        "/assets?code=secret",
        "/assets#fragment",
        'https://example.test/" onload="alert(1)',
        "https://user:password@example.test/assets",
        "https://example.test:99999/assets",
        "https://example.test:0/assets",
        "https://[broken/assets",
    ],
)
def test_invalid_asset_source_fails_before_route_registration(base: str) -> None:
    app = func.FunctionApp()

    with pytest.raises(ValueError, match="asset_base_url"):
        register_openapi_routes(app, title="Assets", version="1", asset_base_url=base)

    assert app.get_functions() == []


def test_registered_docs_use_caller_hosted_assets() -> None:
    routes = register_openapi_routes(
        func.FunctionApp(), title="Assets", version="1", asset_base_url="/assets/swagger"
    )
    assert routes.docs is not None
    request = func.HttpRequest(method="GET", url="https://example.test/api/docs", body=b"")

    response = routes.docs(request)

    assert b'src="/assets/swagger/swagger-ui-bundle.js"' in response.get_body()
    assert "cdn.jsdelivr.net" not in response.headers["Content-Security-Policy"]


def test_custom_csp_remains_caller_owned_with_local_assets() -> None:
    response = render_swagger_ui(asset_base_url="/assets", custom_csp="script-src 'nonce-{nonce}'")

    assert response.headers["Content-Security-Policy"].startswith("script-src 'nonce-")
    assert "style-src" not in response.headers["Content-Security-Policy"]

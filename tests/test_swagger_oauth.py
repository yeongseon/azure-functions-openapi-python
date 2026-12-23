from __future__ import annotations

import inspect
import json
import re

import azure.functions as func
from pydantic import ValidationError
import pytest

from azure_functions_openapi import register_openapi_routes
from azure_functions_openapi.adapters.azure_functions import iter_functions
from azure_functions_openapi.swagger_oauth import (
    SwaggerOAuthConfig,
    render_swagger_oauth_redirect,
)
from azure_functions_openapi.swagger_ui import render_swagger_ui


def _config(**overrides: str) -> SwaggerOAuthConfig:
    return SwaggerOAuthConfig(
        client_id=overrides.get("client_id", "public-client"),
        redirect_uri=overrides.get(
            "redirect_uri", "https://docs.example/gateway/api/docs/callback"
        ),
        token_url=overrides.get("token_url", "https://login.microsoftonline.com/tenant/token"),
        scopes=("api://orders/read",),
    )


def test_oauth_initialization_uses_public_client_pkce_and_explicit_scopes() -> None:
    config = _config()
    response = render_swagger_ui(oauth=config, asset_base_url="/swagger")
    body = response.get_body().decode()
    settings = re.search(r"ui.initOAuth\((.*?)\);", body)
    assert settings is not None
    assert json.loads(settings[1]) == {
        "clientId": "public-client",
        "scopes": ["api://orders/read"],
        "usePkceWithAuthorizationCodeGrant": True,
        "useBasicAuthenticationWithAccessCodeGrant": False,
    }
    assert f'oauth2RedirectUrl: "{config.redirect_uri}"' in body
    assert (
        "connect-src 'self' https://login.microsoftonline.com;"
        in response.headers["Content-Security-Policy"]
    )
    assert "cdn.jsdelivr.net" not in body


def test_oauth_is_absent_by_default() -> None:
    response = render_swagger_ui()
    body = response.get_body().decode()
    assert "initOAuth" not in body
    assert "oauth2RedirectUrl" not in body
    assert "login.microsoftonline.com" not in response.headers["Content-Security-Policy"]


def test_oauth_client_id_is_safe_in_inline_javascript() -> None:
    response = render_swagger_ui(oauth=_config(client_id="</script><script>alert(1)</script>"))
    body = response.get_body().decode()
    assert "</script><script>alert" not in body
    assert "\\u003c/script>" in body


@pytest.mark.parametrize("field", ["redirect_uri", "token_url"])
@pytest.mark.parametrize(
    "value",
    [
        "http://example.com/callback",
        "//example.com/callback",
        "https://user:password@example.com/callback",
        "https://example.com:0/callback",
        "https://example.com:bad/callback",
        "https://example.com/callback?code=key",
        "https://example.com/callback#token",
        "https://example.com/<script>",
        "https://[invalid/callback",
        "https:///callback",
    ],
)
def test_oauth_rejects_unsafe_endpoint_urls(field: str, value: str) -> None:
    with pytest.raises(ValidationError):
        _config(**{field: value})


def test_oauth_rejects_empty_client_id() -> None:
    with pytest.raises(ValidationError):
        _config(client_id=" ")


@pytest.mark.parametrize("scopes", [("",), ("read write",)])
def test_oauth_rejects_ambiguous_scope_values(scopes: tuple[str, ...]) -> None:
    with pytest.raises(ValidationError):
        SwaggerOAuthConfig(
            client_id="client",
            redirect_uri="https://docs.example/callback",
            token_url="https://login.example/token",
            scopes=scopes,
        )


def test_oauth_rejects_secret_fields_at_configuration_boundary() -> None:
    with pytest.raises(ValidationError):
        SwaggerOAuthConfig.model_validate(
            {
                "client_id": "client",
                "redirect_uri": "https://docs.example/callback",
                "token_url": "https://login.example/token",
                "client_secret": "forbidden",
            }
        )


def test_registration_adds_anonymous_callback_with_matching_worker_binding() -> None:
    app = func.FunctionApp()
    routes = register_openapi_routes(
        app,
        title="Orders",
        version="1",
        oauth=_config(),
        route_prefix="api",
        oauth_redirect_route="docs/callback",
        auth_level=func.AuthLevel.FUNCTION,
        docs_key_forwarding="header",
    )
    functions = iter_functions(app)
    assert len(functions) == 4
    callback = functions[-1]
    binding = callback.get_bindings()[0]
    assert binding.get_dict_repr()["authLevel"] is func.AuthLevel.ANONYMOUS
    assert binding.get_dict_repr()["route"] == "docs/callback"
    assert routes.oauth_redirect is not None
    assert "req" in inspect.signature(routes.oauth_redirect).parameters
    response = routes.oauth_redirect(
        func.HttpRequest(method="GET", url="https://docs.example/callback?code=secret", body=b"")
    )
    assert "secret" not in response.get_body().decode()
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert routes.docs is not None
    docs = routes.docs(
        func.HttpRequest(method="GET", url="https://docs.example/api/docs", body=b"")
    )
    assert '"https://docs.example/gateway/api/docs/callback"' in docs.get_body().decode()


def test_registration_without_oauth_has_no_callback() -> None:
    app = func.FunctionApp()
    routes = register_openapi_routes(app, title="Orders", version="1")
    assert routes.oauth_redirect is None
    assert len(iter_functions(app)) == 3


def test_disabled_oauth_registration_does_not_mutate_app() -> None:
    app = func.FunctionApp()
    routes = register_openapi_routes(
        app, title="Orders", version="1", oauth=_config(), enabled=False
    )
    assert routes.oauth_redirect is None
    assert iter_functions(app) == []


@pytest.mark.parametrize("route", ["docs", "openapi.json", "/callback", " "])
def test_registration_rejects_invalid_callback_route(route: str) -> None:
    app = func.FunctionApp()
    with pytest.raises(ValueError):
        register_openapi_routes(
            app, title="Orders", version="1", oauth=_config(), oauth_redirect_route=route
        )


def test_callback_nonce_and_hsts_policy() -> None:
    response = render_swagger_oauth_redirect(hsts="max-age=60")
    nonce = re.search(r'<script nonce="([^"]+)"', response.get_body().decode())
    assert nonce is not None
    assert f"script-src 'nonce-{nonce[1]}'" in response.headers["Content-Security-Policy"]
    assert response.headers["Strict-Transport-Security"] == "max-age=60"
    assert "Strict-Transport-Security" not in render_swagger_oauth_redirect().headers


@pytest.mark.parametrize("custom", [None, "default-src 'none'; Frame-Ancestors 'none'"])
def test_meta_csp_omits_frame_ancestors_but_header_keeps_it(custom: str | None) -> None:
    for response in (
        render_swagger_ui(custom_csp=custom),
        render_swagger_oauth_redirect(),
    ):
        meta = re.search(
            r'http-equiv="Content-Security-Policy" content="([^"]*)"',
            response.get_body().decode(),
        )
        assert meta is not None
        assert "frame-ancestors" not in meta[1].lower()
        assert "default-src" in meta[1]
        assert "frame-ancestors" in response.headers["Content-Security-Policy"].lower()


def test_token_interceptor_compares_header_names_case_insensitively() -> None:
    script = _config().request_interceptor()

    assert "k.toLowerCase() === 'authorization'" in script
    assert "k.toLowerCase() === 'x-requested-with'" in script
    assert "request.headers.Authorization" not in script

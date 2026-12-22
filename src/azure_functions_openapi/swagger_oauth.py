from __future__ import annotations

import html
import json
import re
import secrets
from typing import Final
from urllib.parse import urlsplit

from azure.functions import HttpResponse
from pydantic import BaseModel, ConfigDict, field_validator


class SwaggerOAuthConfigError(ValueError):
    """OAuth configuration cannot safely be used in the browser."""

    def __init__(self, field: str) -> None:
        self.field = field
        super().__init__(f"Invalid Swagger OAuth {field}")


def _https_url(value: str) -> str:
    if not re.fullmatch(r"https://[a-zA-Z0-9/_\-.~:%@\[\]]+", value):
        raise SwaggerOAuthConfigError("URL (absolute HTTPS required)")
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError as error:
        raise SwaggerOAuthConfigError("URL host or port") from error
    if not parts.hostname or parts.username is not None or port == 0:
        raise SwaggerOAuthConfigError("URL host or port")
    return value


class SwaggerOAuthConfig(BaseModel):
    """Public-client sign-in settings; PKCE is mandatory and secrets are forbidden.

    ``redirect_uri`` is the exact externally registered HTTPS SPA callback URL.
    ``token_url`` supplies the narrowly scoped default CSP connection origin;
    the OpenAPI authorizationCode scheme must use the same token endpoint.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    client_id: str
    redirect_uri: str
    token_url: str
    scopes: tuple[str, ...] = ()

    @field_validator("redirect_uri", "token_url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        return _https_url(value)

    @field_validator("client_id")
    @classmethod
    def validate_client_id(cls, value: str) -> str:
        if not value.strip():
            raise SwaggerOAuthConfigError("client_id")
        return value

    @field_validator("scopes")
    @classmethod
    def validate_scopes(cls, values: tuple[str, ...]) -> tuple[str, ...]:
        if any(not value or any(character.isspace() for character in value) for value in values):
            raise SwaggerOAuthConfigError("scopes")
        return values

    def init_script(self) -> str:
        settings = json.dumps(
            {
                "clientId": self.client_id,
                "scopes": self.scopes,
                "usePkceWithAuthorizationCodeGrant": True,
                "useBasicAuthenticationWithAccessCodeGrant": False,
            }
        ).replace("<", "\\u003c")
        return f"ui.initOAuth({settings});"

    def request_interceptor(self) -> str:
        return f"""
              if (request.method?.toUpperCase() === 'POST' &&
                  typeof request.body === 'string' &&
                  new URLSearchParams(request.body).get('grant_type') === 'authorization_code') {{
                const form = new URLSearchParams(request.body);
                if (new URL(request.url, window.location.href).href !==
                      {json.dumps(self.token_url)} || form.get('client_secret') ||
                    Object.entries(request.headers).some(
                      ([k, v]) => k.toLowerCase() === 'authorization' && v) ||
                    !form.get('code_verifier')) {{
                  throw new Error('Swagger OAuth endpoint or public-client PKCE settings invalid');
                }}
                Object.keys(request.headers)
                  .filter(k => k.toLowerCase() === 'x-requested-with')
                  .forEach(k => delete request.headers[k]);
                request.redirect = 'error';
              }}"""

    @property
    def token_origin(self) -> str:
        parts = urlsplit(self.token_url)
        return f"{parts.scheme}://{parts.netloc}"


def meta_csp(policy: str) -> str:
    """Drop directives that browsers ignore in ``<meta>``; the HTTP header keeps them."""
    directives = (part.strip() for part in policy.split(";"))
    return "; ".join(
        part for part in directives if part and part.split()[0].lower() != "frame-ancestors"
    )


# Swagger's stock callback only warns about mismatched state before redeeming a code.
# This authorization-code-only callback rejects it and consumes the pending attempt once.
_CALLBACK_SCRIPT: Final = """
(() => {
  const query = new URLSearchParams(window.location.search);
  const fragment = new URLSearchParams(window.location.hash.slice(1));
  history.replaceState(history.state, '', window.location.pathname);
  const fail = () => {
    document.body.textContent = 'Authorization failed. Close this window and retry sign-in.';
  };
  if (!window.opener) { fail(); return; }
  let pending;
  try {
    if (window.opener.location.origin !== window.location.origin) { fail(); return; }
    pending = window.opener.swaggerUIRedirectOauth2;
  } catch (error) {
    if (!(error instanceof DOMException)) throw error;
    fail(); return;
  }
  if (!pending) { fail(); return; }
  const expected = new URL(pending.redirectUrl);
  const validLocation = expected.origin === window.location.origin &&
    expected.pathname === window.location.pathname;
  const params = fragment.has('code') || fragment.has('error') ? fragment : query;
  const validState = params.getAll('state').length === 1 &&
    typeof pending.state === 'string' && pending.state.length > 0 &&
    params.get('state') === pending.state;
  if (!validLocation || !validState) { fail(); return; }
  delete window.opener.swaggerUIRedirectOauth2;
  const reject = () => {
    pending.errCb({authId: pending.auth.name, source: 'auth', level: 'error',
      message: 'Authorization failed or canceled. Retry sign-in.'});
    fail();
  };
  if (params.has('error') || params.getAll('code').length !== 1 || !params.get('code') ||
      pending.auth.schema.get('flow') !== 'authorizationCode' || pending.auth.code) {
    reject(); return;
  }
  pending.auth.code = params.get('code');
  delete pending.state;
  pending.callback({auth: pending.auth, redirectUrl: pending.redirectUrl});
  window.close();
})();
"""


def render_swagger_oauth_redirect(*, hsts: str | None = None) -> HttpResponse:
    """Render a no-store, same-origin authorization-code popup callback.

    The callback reads codes only in the browser, never echoes request parameters,
    and fails closed for missing opener, invalid state, errors and duplicate codes.
    """
    nonce = secrets.token_urlsafe(16)
    csp = (
        f"default-src 'none'; script-src 'nonce-{nonce}'; "
        "base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
    )
    headers = {
        "Content-Security-Policy": csp,
        "Cache-Control": "no-store",
        "Referrer-Policy": "no-referrer",
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
    }
    if hsts is not None:
        headers["Strict-Transport-Security"] = hsts
    safe_meta_csp = html.escape(meta_csp(csp), quote=True)
    return HttpResponse(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta http-equiv="Content-Security-Policy" content="{safe_meta_csp}">'
        "<title>OAuth callback</title></head><body>"
        f'<script nonce="{nonce}">{_CALLBACK_SCRIPT}</script></body></html>',
        mimetype="text/html",
        headers=headers,
    )

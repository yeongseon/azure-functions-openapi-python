# Entra sign-in in Swagger UI

Swagger UI can opt into public-client OAuth authorization-code sign-in with PKCE.
This authorizes **Try-it-out API requests**, not access to the documentation page.
Runtime JWT validation remains your API or Azure authentication layer's responsibility.

## Configuration

Register a dedicated Microsoft Entra **Single-page application (SPA)** client.
Register the exact externally visible HTTPS callback URI, grant delegated access
to your API's exposed scope, and obtain consent as required by the tenant.
Do not create or supply a client secret. SPA registration enables browser token
endpoint CORS; a Web-platform redirect registration does not.

```python
from azure_functions_openapi import openapi, register_openapi_routes
from azure_functions_openapi.swagger_oauth import SwaggerOAuthConfig

tenant = "your-tenant-id"
scope = "api://your-api-client-id/Orders.Read"
token_url = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
oauth = SwaggerOAuthConfig(
    client_id="your-swagger-spa-client-id",
    redirect_uri="https://api.example.com/api/docs/oauth2-redirect",
    token_url=token_url,
    scopes=(scope,),
)

register_openapi_routes(
    app,
    title="Orders API",
    version="1.0.0",
    oauth=oauth,
    send_requested_with_header=False,
    spec_options={
        "security_schemes": {
            "entra": {
                "type": "oauth2",
                "flows": {
                    "authorizationCode": {
                        "authorizationUrl": (
                            f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize"
                        ),
                        "tokenUrl": token_url,
                        "scopes": {scope: "Read orders"},
                    }
                },
            }
        }
    },
)


@openapi(summary="List orders", security=[{"entra": [scope]}])
@app.route(route="orders", methods=["GET"])
def orders(req): ...
```

`app` is your existing FunctionApp. The helper registers a fourth anonymous GET
route, `docs/oauth2-redirect`, only when `oauth` is supplied. Customize it with
`oauth_redirect_route="reference/callback"`. Its anonymous binding is intentional:
the OAuth `code` query parameter is **not** an Azure Functions key. It must never
be sent through legacy docs-key query forwarding. Protect the docs and spec at
your edge separately; configure the edge to allow the callback without changing
the opener's origin. The callback grants no server-side API access.

The callback only supports OpenAPI 3 OAuth2 `authorizationCode`, not implicit,
password, client credentials or OIDC discovery. PKCE cannot be disabled and the
configuration model rejects unknown fields, including secrets. Swagger's dialog
still displays its upstream client-secret field: leave it empty. A secret-bearing
request to the configured token endpoint is rejected before transmission.
Authorization-code requests to a mismatched token endpoint are rejected too,
even if that endpoint is on the same permitted CSP origin.

## CSP, assets and prefixes

The default CSP adds only `oauth.token_url`'s HTTPS origin to `connect-src` for
browser code redemption. Use the same exact token URL in the OpenAPI scheme.
Authorization occurs in a popup, not an iframe. Nonces and pinned asset SRI remain
enabled; `asset_base_url` works unchanged with caller-hosted assets.
Token requests omit `X-Requested-With` and reject redirects. API CORS must allow
`Authorization`; `send_requested_with_header=False` avoids an unnecessary header
on other requests. For cross-origin APIs, manually render the docs with
`custom_csp` permitting the API origin as well, without broad wildcards.

For manual routing, pass `oauth=oauth` to `render_swagger_ui` and return
`render_swagger_oauth_redirect()` from a same-origin callback route. Both are in
`azure_functions_openapi.swagger_oauth` except the main renderer, exported at the
package root. A custom CSP must allow the token origin and the `{nonce}` script.

Azure prepends `route_prefix` to the callback binding just as for other routes.
An external reverse proxy might add another prefix: for a host prefix `/api` and
proxy prefix `/gateway`, register
`https://api.example.com/gateway/api/docs/oauth2-redirect` in Entra and set it as
`redirect_uri`. Route that public path to the host's `/api/docs/oauth2-redirect`.
The helper does not infer the external origin or proxy prefix from request headers.
The docs page and callback must have the same browser origin and retain
`window.opener`; incompatible Cross-Origin-Opener-Policy or popup blocking prevents
completion. HTTPS is required, including for local tests (use a local TLS proxy).

## Verification and limitations

`make test-browser` exercises the real pinned Swagger bundle in Chromium with
controlled authorization and token endpoints: successful sign-in, S256
challenge/verifier matching, registered redirect URI and scopes, state mismatch,
consent cancellation, token failure, popup closure, missing/duplicate codes,
endpoint mismatch and secret-bearing requests. It checks Bearer forwarding
only after success, no Functions-key leakage, and no persisted authorization.
These are browser protocol tests, **not live Entra tenant certification**. No live
tenant sign-in, consent, conditional-access policy or deployed proxy is certified
by these tests. Validate those on your tenant before production use.

To verify live: open docs, choose **Authorize**, sign in and consent, then execute
a protected operation and verify its API response. Also deny consent, close the
popup and try an invalid/expired code; no API Bearer authorization should result.
Record tenant/platform setup and deployment prefixes, but never codes, tokens,
headers, secrets or unredacted network traces.

Codes and tokens are processed in browser memory; Swagger does not persist
authorization by default. Callback responses are no-store and no-referrer and
remove query/fragment values from the address bar before processing. Original
query URLs may already exist in proxy/access logs and browser navigation timing;
configure redaction at the edge. The callback fails closed on missing opener,
wrong origin/path/state, duplicate/missing codes and OAuth errors. Reload the docs
to clear authorization or use Logout. This is not a token refresh/session manager.

References:

- [Swagger UI OAuth configuration](https://swagger.io/docs/open-source-tools/swagger-ui/usage/oauth2/)
- [Entra authorization-code and SPA requirements](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow)

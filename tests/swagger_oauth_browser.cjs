const assert = require('node:assert/strict');
const fs = require('node:fs');
const crypto = require('node:crypto');
const { chromium, request } = require(process.argv[2]);
const payload = JSON.parse(fs.readFileSync(0, 'utf8'));

(async () => {
  const client = await request.newContext({ timeout: 60000 });
  const assets = new Map();
  try {
    for (const file of ['swagger-ui.css', 'swagger-ui-bundle.js']) {
      const response = await client.get(`https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.32.4/${file}`);
      assert.ok(response.ok());
      assets.set(file, await response.body());
    }
  } finally { await client.dispose(); }
  const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'],
    executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH });
  try {
    const context = await browser.newContext();
    const tokens = [];
    const operations = [];
    let authorize;
    const spec = { openapi: '3.0.0', info: { title: 'OAuth', version: '1' },
      components: { securitySchemes: { entra: { type: 'oauth2', flows: {
        authorizationCode: { authorizationUrl: 'https://login.example/authorize',
          tokenUrl: payload.scenario === 'endpoint-mismatch' ? 'https://login.example/other-token' :
            'https://login.example/token', scopes: { 'api://orders/read': 'Read' } }
      } } } }, paths: { '/api/orders': { get: { security: [{ entra: ['api://orders/read'] }],
        responses: { 200: { description: 'OK' } } } } } };
    await context.route('**/*', async route => {
      const req = route.request();
      const url = new URL(req.url());
      const file = url.pathname.split('/').pop();
      if (assets.has(file)) return route.fulfill({ body: assets.get(file),
        contentType: file.endsWith('.css') ? 'text/css' : 'text/javascript' });
      if (url.href === 'https://docs.example/api/docs') return route.fulfill({
        body: payload.html, headers: payload.headers, contentType: 'text/html' });
      if (url.pathname === '/api/docs/callback') return route.fulfill({
        body: payload.callback, headers: payload.callbackHeaders, contentType: 'text/html' });
      if (url.pathname === '/api/openapi.json') return route.fulfill({ json: spec });
      if (url.pathname === '/authorize') {
        authorize = url;
        if (payload.scenario === 'popup-close') return route.fulfill({ body: '<html>Cancel</html>' });
        const state = payload.scenario === 'state-mismatch' ? 'wrong-state' : url.searchParams.get('state');
        const result = new URL(url.searchParams.get('redirect_uri'));
        result.searchParams.set('state', state);
        if (payload.scenario === 'cancel') result.searchParams.set('error', 'access_denied');
        else if (payload.scenario !== 'missing-code') result.searchParams.set('code', 'test-code');
        if (payload.scenario === 'duplicate-code') result.searchParams.append('code', 'second-code');
        return route.fulfill({ contentType: 'text/html',
          body: `<script>window.location.replace(${JSON.stringify(result.href)})</script>` });
      }
      if (url.pathname === '/token') {
        tokens.push({ body: new URLSearchParams(req.postData()), headers: req.headers() });
        return route.fulfill({ status: payload.scenario === 'token-error' ? 400 : 200,
          json: payload.scenario === 'token-error' ? { error: 'invalid_grant' } :
            { access_token: 'test-access-token', token_type: 'Bearer' } });
      }
      if (url.pathname === '/api/orders') {
        operations.push(req.headers());
        return route.fulfill({ json: [] });
      }
      return route.abort();
    });
    const page = await context.newPage();
    page.on('pageerror', error => process.stderr.write(`${error.message}\n`));
    page.on('console', message => {
      if (message.type() === 'error') process.stderr.write(`${message.text()}\n`);
    });
    await page.goto('https://docs.example/api/docs');
    await page.locator('.opblock-summary').waitFor();
    await page.getByRole('button', { name: 'Authorize' }).first().click();
    if (payload.scenario === 'secret') {
      await page.locator('input[data-name="clientSecret"]').fill('forbidden-secret');
    }
    const [popup] = await Promise.all([
      page.waitForEvent('popup'),
      page.locator('.auth-container button.authorize').click(),
    ]);
    popup.on('pageerror', error => process.stderr.write(`callback: ${error.message}\n`));
    assert.equal(authorize.searchParams.get('response_type'), 'code');
    assert.equal(authorize.searchParams.get('client_id'), 'public-client');
    assert.equal(authorize.searchParams.get('scope'), 'api://orders/read');
    assert.equal(authorize.searchParams.get('code_challenge_method'), 'S256');
    assert.equal(authorize.searchParams.get('redirect_uri'), 'https://docs.example/api/docs/callback');
    if (payload.scenario === 'popup-close') {
      await popup.close();
    } else if (['state-mismatch', 'cancel', 'missing-code', 'duplicate-code'].includes(payload.scenario)) {
      await popup.getByText('Authorization failed.', { exact: false }).waitFor();
      assert.equal(popup.url(), 'https://docs.example/api/docs/callback');
      await popup.close();
    } else {
      if (['token-error', 'endpoint-mismatch', 'secret'].includes(payload.scenario)) {
        await page.locator('.auth-container .errors').waitFor();
      }
      else await page.getByRole('button', { name: 'Remove authorization', exact: true }).waitFor();
      assert.equal(tokens.length, ['endpoint-mismatch', 'secret'].includes(payload.scenario) ? 0 : 1);
      if (tokens.length === 1) {
      const form = tokens[0].body;
      assert.equal(form.get('grant_type'), 'authorization_code');
      assert.equal(form.get('code'), 'test-code');
      assert.equal(form.get('redirect_uri'), 'https://docs.example/api/docs/callback');
      assert.ok(!form.get('client_secret'));
      assert.ok(!tokens[0].headers['x-functions-key']);
      assert.ok(!tokens[0].headers['x-requested-with']);
      assert.equal(crypto.createHash('sha256').update(form.get('code_verifier')).digest('base64url'),
        authorize.searchParams.get('code_challenge'));
      }
    }
    if (['cancel', 'state-mismatch', 'popup-close', 'missing-code', 'duplicate-code'].includes(payload.scenario)) {
      assert.equal(tokens.length, 0);
    }
    await page.getByRole('button', { name: 'Close', exact: true }).click();
    await page.locator('.opblock-summary').click();
    await page.getByRole('button', { name: 'Execute', exact: true }).click();
    await page.locator('.responses-inner .response-col_status').filter({ hasText: '200' }).first().waitFor();
    assert.equal(operations.length, 1);
    assert.equal(operations[0].authorization, payload.scenario === 'success' ? 'Bearer test-access-token' : undefined);
    assert.ok(!operations[0]['x-functions-key']);
    assert.equal(await page.evaluate(() => localStorage.getItem('authorized')), null);
    process.stdout.write(`PASS ${payload.scenario}: real Swagger PKCE flow and credential isolation\n`);
  } finally { await browser.close(); }
})().catch(error => {
  if (!(error instanceof Error)) throw error;
  process.stderr.write(error.stack);
  process.exitCode = 1;
});

const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs');
const { chromium, request } = require(process.argv[2]);
const payload = JSON.parse(fs.readFileSync(0, 'utf8'));
const cdn = 'https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.32.4';

(async () => {
  const client = await request.newContext({ timeout: 60000 });
  const assets = new Map();
  try {
    for (const file of ['swagger-ui.css', 'swagger-ui-bundle.js']) {
      const response = await client.get(`${cdn}/${file}`);
      assert.ok(response.ok(), `Asset download failed: ${file}`);
      assets.set(file, await response.body());
    }
  } finally {
    await client.dispose();
  }
  const spec = JSON.stringify({ openapi: '3.0.0', info: { title: 'Offline assets', version: '1' },
    paths: { '/api/ping': { get: { responses: { 200: { description: 'OK' } } } } } });
  const served = [];
  const server = http.createServer((req, res) => {
    served.push(req.url);
    if (req.url === '/api/docs') {
      res.writeHead(200, { ...payload.headers, 'Content-Type': 'text/html' }).end(payload.html);
    } else if (req.url.startsWith('/static/swagger/')) {
      const file = req.url.split('/').pop();
      const bytes = assets.get(file);
      assert.ok(bytes);
      const tampered = (payload.mode === 'tampered-js' && file.endsWith('.js')) ||
        (payload.mode === 'tampered-css' && file.endsWith('.css'));
      res.writeHead(200, { 'Content-Type': file.endsWith('.js') ? 'text/javascript' : 'text/css' })
        .end(tampered ? Buffer.concat([bytes, Buffer.from('\n/* altered */')]) : bytes);
    } else {
      res.writeHead(200, { 'Content-Type': 'application/json' }).end(spec);
    }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const origin = `http://127.0.0.1:${server.address().port}`;
  const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'],
    executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH });
  try {
    const page = await browser.newPage();
    const external = [];
    await page.route('**/*', route => {
      const url = route.request().url();
      if (new URL(url).origin === origin || payload.mode === 'cdn') return route.continue();
      external.push(url);
      return route.abort('blockedbyclient');
    });
    await page.goto(`${origin}/api/docs`);
    if (payload.mode === 'tampered-js') {
      assert.equal(await page.evaluate(() => typeof SwaggerUIBundle), 'undefined');
      assert.equal(await page.locator('.opblock').count(), 0);
    } else {
      await page.locator('.opblock-summary').waitFor();
      const hasStyles = await page.evaluate(() =>
        [...document.styleSheets].some(sheet => sheet.href?.endsWith('/swagger-ui.css')));
      assert.equal(hasStyles, payload.mode !== 'tampered-css');
      if (payload.mode !== 'tampered-css') {
        await page.locator('.opblock-summary').click();
        await page.getByRole('button', { name: 'Execute', exact: true }).click();
        await page.locator('.responses-inner .response-col_status').filter({ hasText: '200' })
          .first().waitFor();
        assert.ok(served.includes('/api/ping'));
      }
    }
    assert.deepEqual(external, []);
    if (payload.mode !== 'cdn') {
      assert.ok(served.includes('/static/swagger/swagger-ui.css'));
      assert.ok(served.includes('/static/swagger/swagger-ui-bundle.js'));
    }
    process.stdout.write(`PASS ${payload.mode}: real assets, CSP and SRI enforced\n`);
  } finally {
    await browser.close();
    await new Promise(resolve => server.close(resolve));
  }
})().catch(error => {
  if (!(error instanceof Error)) throw error;
  process.stderr.write(error.stack);
  process.exitCode = 1;
});

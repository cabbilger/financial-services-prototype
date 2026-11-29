import assert from 'node:assert/strict';

const host = 'http://127.0.0.1:5055';
const redirects = new Map([
  ['/demo/', '/cases/axon-restatement'],
  ['/demo/index.html', '/cases/axon-restatement'],
  ['/demo/amazon.html', '/cases/amazon'],
  ['/demo/apple.html', '/cases/apple-ltm'],
  ['/demo/malibu-review.html', '/cases/malibu-ebitda'],
]);

for (const [from, to] of redirects) {
  const response = await fetch(host + from, { redirect: 'manual' });
  assert.equal(response.status, 301, from);
  assert.equal(new URL(response.headers.get('location'), host).pathname, to);
}

let sharedNavigation;
for (const path of ['/', ...new Set(redirects.values()), '/demo/benchmarks.html',
  '/methodology.html', '/demo/explorer.html', '/privacy.html', '/demo/amazon-review.mjs']) {
  const response = await fetch(host + path);
  assert.equal(response.status, 200, path);
  assert.equal(response.headers.get('cache-control'), 'no-cache', path);
  assert.equal(response.headers.get('content-security-policy'), "script-src 'self'", path);
  if (path.endsWith('.mjs')) continue;

  const html = await response.text();
  const header = /<header class="wb-header">.*?<\/header>/s.exec(html)?.[0];
  assert.ok(header, path);
  assert.match(header, /aria-hidden="true" focusable="false"[\s\S]*?width="20"/, path);
  const normalized = header.replaceAll(' aria-current="page"', '');
  sharedNavigation ??= normalized;
  assert.equal(normalized, sharedNavigation, path);
  if (path.startsWith('/cases/')) {
    assert.deepEqual([...html.matchAll(/data-case-panel="([^"]+)"/g)].map(match => match[1]),
      ['source', 'finding', 'verification', 'trace'], path);
  }
}

console.log('Hosting redirects, shared navigation, ordered case panels, cache and CSP passed.');

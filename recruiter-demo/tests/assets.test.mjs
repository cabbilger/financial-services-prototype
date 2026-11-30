import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readdir, readFile } from 'node:fs/promises';
import { test } from 'node:test';

const publicRoot = new URL('../public/', import.meta.url);

test('every HTML page references only self-hosted content-hashed scripts', async () => {
  const pages = (await readdir(publicRoot, { recursive: true })).filter(path => path.endsWith('.html'));
  assert.ok(pages.length);
  for (const page of pages) {
    const html = await readFile(new URL(page, publicRoot), 'utf8');
    const scripts = [...html.matchAll(/<script\b[^>]*>/gi)];
    assert.ok(scripts.length, page);
    for (const [script] of scripts) {
      const src = /\s+src\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s>]+))/i.exec(script);
      const path = src?.[1] ?? src?.[2] ?? src?.[3];
      const asset = path && /^\/assets\/[a-z]+\.([0-9a-f]{16})\.js$/.exec(path);
      assert.ok(asset, `${page} has an inline or unhashed script: ${script}`);
      const data = await readFile(new URL(path.slice(1), publicRoot));
      assert.equal(createHash('sha256').update(data).digest('hex').slice(0, 16), asset[1], path);
    }
  }
});

test('every HTML page declares a self-only script CSP', async () => {
  const pages = (await readdir(publicRoot, { recursive: true })).filter(path => path.endsWith('.html'));
  for (const page of pages) {
    const html = await readFile(new URL(page, publicRoot), 'utf8');
    const policy = /<meta\b[^>]*http-equiv="Content-Security-Policy"[^>]*content="([^"]+)"/i.exec(html)?.[1];
    assert.ok(policy, page);
    const scripts = policy.split(';').map(part => part.trim()).filter(part => /^script-src(?:\s|-)/i.test(part));
    assert.deepEqual(scripts, ["script-src 'self'"], page);
  }
});

test('hosting revalidates HTML and all JavaScript', async () => {
  const config = JSON.parse(await readFile(new URL('../firebase.json', import.meta.url), 'utf8'));
  const headers = config.hosting.headers.find(rule => rule.regex === '^.*$').headers;
  assert.ok(headers.some(header => header.key.toLowerCase() === 'cache-control' && header.value === 'no-cache'));
  assert.ok(headers.some(header => header.key.toLowerCase() === 'content-security-policy' && header.value === "script-src 'self'"));
});

test('every HTML page is valid UTF-8 and has no corrupted punctuation', async () => {
  const pages = (await readdir(publicRoot, { recursive: true })).filter(path => path.endsWith('.html'));
  const utf8 = new TextDecoder('utf-8', { fatal: true });
  for (const page of pages) {
    const html = utf8.decode(await readFile(new URL(page, publicRoot)));
    assert.doesNotMatch(html, /\p{L}\?\p{L}|\uFFFD|&#(?:65533|xFFFD);/iu, page);
  }
});

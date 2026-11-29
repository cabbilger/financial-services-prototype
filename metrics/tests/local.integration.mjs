// Integration tests against the real Worker runtime (workerd) with local D1 and rate-limit
// bindings, using one Wrangler test harness on wrangler.dev.toml (localhost origins only).
// No network calls: everything runs locally, and CLOUDFLARE_CF_FETCH_ENABLED=false stops
// Miniflare downloading cf.json.
process.env.CLOUDFLARE_CF_FETCH_ENABLED = 'false';
process.env.WRANGLER_SEND_METRICS = 'false';
import {test, before, after} from 'node:test';
import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
import {readdir, readFile} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createTestHarness} from 'wrangler';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ORIGIN = 'http://localhost:5173';
const UA_MARKER = 'UniqueAgentMarker';
let server, worker, env, base;

async function sql(command) {
  return (await env.DB.prepare(command).all()).results;
}
function send(body, {origin = ORIGIN, ua = `Mozilla/5.0 (${UA_MARKER})`} = {}) {
  return fetch(`${base}v`, {method: 'POST', headers: {origin, 'content-type': 'text/plain', 'user-agent': ua}, body: typeof body === 'string' ? body : JSON.stringify(body)});
}
const page = {page: '/', device: 'desktop', referrer: 'example.org'};

before(async () => {
  // Throwaway value for this run only; production uses `wrangler secret put`.
  server = createTestHarness({root, workers: [{configPath: './wrangler.dev.toml', secrets: {RATE_SECRET: randomBytes(32).toString('hex')}}]});
  base = String((await server.listen()).url);
  worker = server.getWorker();
  env = await worker.getEnv();
  // Apply every migration through the real D1 binding, in order.
  for (const file of (await readdir(path.join(root, 'migrations'))).filter(f => f.endsWith('.sql')).sort()) {
    const text = (await readFile(path.join(root, 'migrations', file), 'utf8')).split(/\r?\n/).filter(l => !l.startsWith('--')).join('\n');
    await env.DB.batch(text.split(';').map(s => s.trim()).filter(Boolean).map(s => env.DB.prepare(s)));
  }
});

after(async () => { await server?.close(); });

test('tagged visit stores only tag, page and hour', async () => {
  assert.equal((await send({...page, tag: 'resume'})).status, 204);
  const rows = await sql('SELECT * FROM tagged');
  assert.equal(rows.length, 1);
  assert.deepEqual(Object.keys(rows[0]).sort(), ['hour', 'page', 'tag']);
  assert.equal(rows[0].tag, 'resume');
  assert.equal(rows[0].hour % 3600000, 0);
});

test('untagged visit stores the untagged fields, hour-rounded', async () => {
  assert.equal((await send(page)).status, 204);
  const rows = await sql('SELECT * FROM untagged');
  assert.equal(rows.length, 1);
  assert.equal(rows[0].site, 'stress');
  assert.equal(rows[0].referrer, 'example.org');
  assert.equal(rows[0].hour % 3600000, 0);
});

test('a tag not on the allowlist is stored as an untagged visit', async () => {
  assert.equal((await send({...page, tag: 'not-listed'})).status, 204);
  assert.equal((await sql('SELECT count(*) AS n FROM tagged'))[0].n, 1);
  assert.equal((await sql('SELECT count(*) AS n FROM untagged'))[0].n, 2);
});

test('disallowed origin, unlisted page and bad schema write nothing', async () => {
  const before = (await sql('SELECT (SELECT count(*) FROM tagged) + (SELECT count(*) FROM untagged) AS n'))[0].n;
  assert.equal((await send(page, {origin: 'https://evil.example'})).status, 403);
  assert.equal((await send(page, {origin: 'https://evals.burkebilger.com'})).status, 403, 'production origin is not in the dev config');
  assert.equal((await send({...page, page: '/private'})).status, 400);
  assert.equal((await send({...page, ip: '1.2.3.4'})).status, 400);
  assert.equal((await send('x'.repeat(600))).status, 400);
  assert.equal((await send(page, {ua: 'Googlebot/2.1'})).status, 204);
  const after = (await sql('SELECT (SELECT count(*) FROM tagged) + (SELECT count(*) FROM untagged) AS n'))[0].n;
  assert.equal(after, before);
});

test('CORS: preflight only for allowed origins', async () => {
  const ok = await fetch(`${base}v`, {method: 'OPTIONS', headers: {origin: ORIGIN}});
  assert.equal(ok.status, 204);
  assert.equal(ok.headers.get('access-control-allow-origin'), ORIGIN);
  const bad = await fetch(`${base}v`, {method: 'OPTIONS', headers: {origin: 'https://evil.example'}});
  assert.equal(bad.status, 403);
  assert.equal(bad.headers.get('access-control-allow-origin'), null);
});

test('no stored value contains an IP address or the user agent', async () => {
  const all = JSON.stringify([...await sql('SELECT * FROM tagged'), ...await sql('SELECT * FROM untagged')]);
  assert.ok(!all.includes(UA_MARKER));
  assert.doesNotMatch(all, /\b(?:\d{1,3}\.){3}\d{1,3}\b|::1|[0-9a-f]{1,4}(?::[0-9a-f]{1,4}){3,}/i);
});

test('hourly job deletes rows older than 90 days and keeps newer ones', async () => {
  const now = Date.now(), day = 86400000;
  await sql(`INSERT INTO tagged VALUES (${now - 91 * day}, '/', 'resume'), (${now - 89 * day}, '/', 'resume')`);
  await sql(`INSERT INTO untagged VALUES (${now - 91 * day}, 'stress', '/', '', NULL, NULL, 'mobile')`);
  const res = await worker.scheduled({scheduledTime: new Date(now), cron: '0 * * * *'});
  assert.equal(res.outcome, 'ok');
  assert.equal((await sql(`SELECT count(*) AS n FROM tagged WHERE hour < ${now - 90 * day}`))[0].n, 0);
  assert.equal((await sql(`SELECT count(*) AS n FROM untagged WHERE hour < ${now - 90 * day}`))[0].n, 0);
  assert.equal((await sql(`SELECT count(*) AS n FROM tagged WHERE hour = ${now - 89 * day}`))[0].n, 1);
});

test('rate limit binding returns 429 after the limit', async () => {
  let limited = false;
  for (let i = 0; i < 40 && !limited; i++) limited = (await send(page)).status === 429;
  assert.ok(limited);
});

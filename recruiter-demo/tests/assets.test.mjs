import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
const root=new URL('../',import.meta.url);
test('all HTML scripts use self-hosted content-hashed assets and script-src self',async()=>{
 const files=['index.html','demo/index.html','demo/amazon.html','demo/apple.html','demo/benchmarks.html','demo/explorer.html','demo/malibu-review.html'];
 for(const file of files){const html=await readFile(new URL('public/'+file,root),'utf8'); const scripts=[...html.matchAll(/<script\b[^>]*\bsrc="([^"]+)"/g)];if (file !== 'index.html') assert.ok(scripts.length,file);for(const [,src] of scripts){assert.match(src,/^\/assets\/[a-z]+\.[0-9a-f]{16}\.js$/);const expected=/\.([0-9a-f]{16})\.js$/.exec(src)[1];const data=await readFile(new URL('public'+src,root));assert.equal(createHash('sha256').update(data).digest('hex').slice(0,16),expected);}assert.match(html,/script-src 'self'\s*;/);}
});
test('hosting revalidates HTML and all JavaScript',async()=>{const config=JSON.parse(await readFile(new URL('firebase.json',root),'utf8'));const h=config.hosting.headers.find(h=>h.regex==='^.*$');assert.ok(h.headers.some(x=>x.key.toLowerCase()==='cache-control'&&x.value==='no-cache'));});

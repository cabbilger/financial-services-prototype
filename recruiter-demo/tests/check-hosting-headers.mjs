import assert from 'node:assert/strict';
for (const path of ['/', '/demo/amazon.html', '/demo/amazon-review.mjs']) {
 const response=await fetch('http://127.0.0.1:5055'+path);
 assert.equal(response.status,200,path);
 assert.equal(response.headers.get('cache-control'),'no-cache',path);
 assert.equal(response.headers.get('content-security-policy'),"script-src 'self'",path);
}
console.log('Hosting responses revalidate HTML and unhashed scripts and enforce self-only scripts.');

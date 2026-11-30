import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';

const source = new URL('https://liquidity.burkebilger.com/privacy');
const snapshot = new URL('./privacy-disclosure.json', import.meta.url);

export async function readPrivacyDisclosure() {
  return JSON.parse(await readFile(snapshot, 'utf8'));
}

if (process.argv.includes('--check') || process.argv.includes('--sync')) {
  const response = await fetch(source, { signal: AbortSignal.timeout(15000) });
  if (!response.ok) throw new Error('Shared privacy source returned HTTP ' + response.status);
  const html = new TextDecoder('utf-8', { fatal: true }).decode(await response.arrayBuffer());
  const main = /<main\b[^>]*>([\s\S]*?)<\/main>/i.exec(html)?.[1] ?? '';
  const copy = [...main.matchAll(/<p>([^<>]+)<\/p>/gi)].map(match => match[1].trim());
  // The stress site's financial-input sentence is specific to its calculator.
  if (copy.length !== 5 || !copy[0].startsWith('Page counts do not use cookies')) {
    throw new Error('The shared privacy source changed structure');
  }
  copy[0] = copy[0].replace(' Your financial inputs remain in your browser and are never sent.', '');
  if (process.argv.includes('--sync')) {
    await writeFile(snapshot, JSON.stringify(copy, null, 2) + '\n', 'utf8');
  } else {
    assert.deepEqual(await readPrivacyDisclosure(), copy, 'Sync the changed stress-site disclosure before publishing');
  }
}

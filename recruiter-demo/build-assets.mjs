import { caseHeader } from './case-headers.mjs';
import { readPrivacyDisclosure } from './privacy-disclosure.mjs';
import { build } from 'esbuild';
import { createHash } from 'node:crypto';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
const publicDir = path.resolve('public');
const entries = {analytics:'analytics.js',amazon:'demo/amazon-review.mjs',apple:'demo/apple-review.mjs',benchmarks:'demo/benchmarks.mjs',workbench:'demo/workbench.js',explorer:'demo/app.js',malibu:'demo/malibu-review.mjs'};
const htmlFiles = (await readdir(publicDir, {recursive: true})).filter(file => file.endsWith('.html'));
const iconNames = new Set(['arrow-up-right', 'arrow-right', 'download', 'calculator', 'chart-no-axes-column', 'file-pen-line',
  'file-search', 'file-text', 'history', 'list-tree', 'shield-alert']);
const navigation = new Map([
 ['/', 'Home'], ['/cases/amazon', 'Amazon'], ['/cases/apple-ltm', 'Apple LTM'],
 ['/cases/axon-restatement', 'Axon'], ['/cases/malibu-ebitda', 'Malibu'],
 ['/benchmarks', 'Benchmarks'], ['/methodology', 'Methodology'],
 ['/explorer', 'Filing explorer'],
]);
function headerFor(file) {
 const current = file === 'index.html' ? '/' : '/' + file.replaceAll(path.sep, '/')
   .replace(/^demo\//, '').replace(/\.html$/, '');
 const links = [...navigation].map(([url, label]) =>
  '<a href="' + url + '"' + (url === current ? ' aria-current="page"' : '') + '>' + label + '</a>');
 return '<header class="wb-header"><a class="wb-brand" href="/">' +
  '<span class="wb-icon" data-icon="chart-no-axes-column" data-size="20" aria-hidden="true"></span>' +
  ' Finance Eval Workbench</a><nav aria-label="Workbench">' + links.join('') + '</nav></header>';
}
const svgFor = async (name, size) => {
  if (!iconNames.has(name)) throw new Error('Unknown workbench icon: ' + name);
  const svg = await readFile(new URL('./node_modules/lucide-static/icons/' + name + '.svg', import.meta.url), 'utf8');
  return svg.trim()
    .replace('<svg', '<svg aria-hidden="true" focusable="false"')
    .replace(/(width|height)="24"/g, '$1="' + size + '"');
};
await mkdir(path.join(publicDir,'assets'),{recursive:true});
const outputs={};
for(const [name,input] of Object.entries(entries)) {
 const result=await build({entryPoints:[path.join(publicDir,input)],bundle:true,write:false,format:'esm',platform:'browser',target:'es2022',minify:true,legalComments:'inline',loader:{'.svg':'text'}});
 const code=result.outputFiles[0].contents;
 const hash=createHash('sha256').update(code).digest('hex').slice(0,16);
 const filename=`${name}.${hash}.js`; await writeFile(path.join(publicDir,'assets',filename),code); outputs[name]=filename;
}
const aliases={'analytics.js':'analytics','amazon-review.mjs':'amazon','apple-review.mjs':'apple','benchmarks.mjs':'benchmarks','workbench.js':'workbench','app.js':'explorer','malibu-review.mjs':'malibu'};
const utf8 = new TextDecoder('utf-8', { fatal: true });
const disclosure = await readPrivacyDisclosure();
const escapeText = text => text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
const iconMarkup = name => '<span class="wb-icon" data-icon="' + name + '" data-size="16" aria-hidden="true"></span>';
for (const file of htmlFiles) {
 let html = utf8.decode(await readFile(path.join(publicDir, file)));
 const relative = file.replaceAll(path.sep, '/');
 if (relative.startsWith('cases/')) {
  const slug = path.posix.basename(relative, '.html');
  html = html.replace(/<!-- case-header:start -->[\s\S]*?<!-- case-header:end -->/,
   '<!-- case-header:start -->' + caseHeader(slug) + '<!-- case-header:end -->');
 }
 if (relative === 'privacy.html') {
  html = html.replace(/(<div data-shared-privacy>)[\s\S]*?<\/div>/,
   (_, start) => start + disclosure.map(text => '<p>' + escapeText(text) + '</p>').join('') + '</div>');
 }
 html = html.replace(/\u2197|&nearr;/g, () => iconMarkup('arrow-up-right'))
  .replace(/\u2192|&rarr;/g, () => iconMarkup('arrow-right'));
 html=html.replace(/(<script\b[^>]*\bsrc=")([^"]+)(")/g,(all,start,src,end)=>{
  const old=path.posix.basename(src); const hashed=/^(analytics|amazon|apple|benchmarks|workbench|explorer|malibu)\.[0-9a-f]{16}\.js$/.exec(old);
  const name=aliases[old] || hashed?.[1]; if(!name) throw Error(`Unknown script ${src} in ${file}`); return start+'/assets/'+outputs[name]+end;
 });
 html=html.replaceAll("script-src 'self' https://www.gstatic.com", "script-src 'self'");
 if(!html.includes('Content-Security-Policy')) html=html.replace('<title>',`<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'"><title>`);
 html = html.replace(/<header class="wb-header">[\s\S]*?<\/header>/, headerFor(file));
 const iconPattern = /(<span class="wb-icon" data-icon="([a-z-]+)" data-size="(16|20)" aria-hidden="true">)[\s\S]*?(<\/span>)/g;
 for (const [markup, start, name, size, end] of [...html.matchAll(iconPattern)]) {
  html = html.replace(markup, start + await svgFor(name, size) + end);
 }
 await writeFile(path.join(publicDir,file), html, 'utf8');
}
await writeFile(path.join(publicDir,'assets/manifest.json'),JSON.stringify(outputs,null,2)+'\n');
console.log('Built pinned self-hosted, content-hashed scripts.');

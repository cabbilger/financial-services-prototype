import { build } from 'esbuild';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
const publicDir = path.resolve('public');
const entries = {analytics:'analytics.js',amazon:'demo/amazon-review.mjs',apple:'demo/apple-review.mjs',benchmarks:'demo/benchmarks.mjs',workbench:'demo/workbench.js',explorer:'demo/app.js',malibu:'demo/malibu-review.mjs'};
const htmlFiles = ['index.html','privacy.html','demo/index.html','demo/amazon.html','demo/apple.html','demo/benchmarks.html','demo/explorer.html','demo/malibu-review.html'];
await mkdir(path.join(publicDir,'assets'),{recursive:true});
const outputs={};
for(const [name,input] of Object.entries(entries)) {
 const result=await build({entryPoints:[path.join(publicDir,input)],bundle:true,write:false,format:'esm',platform:'browser',target:'es2022',minify:true,legalComments:'inline'});
 const code=result.outputFiles[0].contents;
 const hash=createHash('sha256').update(code).digest('hex').slice(0,16);
 const filename=`${name}.${hash}.js`; await writeFile(path.join(publicDir,'assets',filename),code); outputs[name]=filename;
}
const aliases={'analytics.js':'analytics','amazon-review.mjs':'amazon','apple-review.mjs':'apple','benchmarks.mjs':'benchmarks','workbench.js':'workbench','app.js':'explorer','malibu-review.mjs':'malibu'};
for(const file of htmlFiles){
 let html=await readFile(path.join(publicDir,file),'utf8');
 html=html.replace(/(<script\b[^>]*\bsrc=")([^"]+)(")/g,(all,start,src,end)=>{
  const old=path.posix.basename(src); const hashed=/^(analytics|amazon|apple|benchmarks|workbench|explorer|malibu)\.[0-9a-f]{16}\.js$/.exec(old);
  const name=aliases[old] || hashed?.[1]; if(!name) throw Error(`Unknown script ${src} in ${file}`); return start+'/assets/'+outputs[name]+end;
 });
 html=html.replaceAll("script-src 'self' https://www.gstatic.com", "script-src 'self'");
 if(!html.includes('Content-Security-Policy')) html=html.replace('<title>',`<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'"><title>`);
 await writeFile(path.join(publicDir,file),html);
}
await writeFile(path.join(publicDir,'assets/manifest.json'),JSON.stringify(outputs,null,2)+'\n');
console.log('Built pinned self-hosted, content-hashed scripts.');

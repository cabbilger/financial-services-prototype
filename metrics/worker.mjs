export function settingsFromEnv(env) {
  return {origins: JSON.parse(env.ALLOWED_ORIGINS), pages: JSON.parse(env.PAGE_PATHS), tags: JSON.parse(env.CAMPAIGN_TAGS)};
}
const MAX_BODY=512, TAG=/^[a-z0-9-]{1,20}$/, BOT_UA=/bot|crawler|spider/i;
const enc=new TextEncoder();
const response=(status,origin,body='')=>new Response(status===204?null:body,{status,headers:{...(origin?{'Access-Control-Allow-Origin':origin,'Vary':'Origin'}:{}),'Cache-Control':'no-store'}});
async function readBody(request){
 const length=request.headers.get('content-length'); if(length && (!/^\d+$/.test(length)||Number(length)>MAX_BODY)) throw Error('size');
 const reader=request.body?.getReader(); if(!reader)throw Error('body');let size=0,parts=[];
 while(true){const {value,done}=await reader.read();if(done)break;size+=value.length;if(size>MAX_BODY){await reader.cancel();throw Error('size')}parts.push(value)}
 const bytes=new Uint8Array(size);let offset=0;for(const part of parts){bytes.set(part,offset);offset+=part.length}return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
}
export function validate(input,origin,settings){
 if(!input||typeof input!=='object'||Array.isArray(input)||Object.keys(input).some(k=>!['page','tag','device','referrer'].includes(k)))throw Error('schema');
 const site=settings.origins[origin];if(!site||!settings.pages.includes(input.page))throw Error('page');
 if(input.tag!==undefined && typeof input.tag!=='string')throw Error('tag');
 const tag=typeof input.tag==='string' && TAG.test(input.tag) && settings.tags.includes(input.tag) ? input.tag : undefined;
 if(!['mobile','desktop'].includes(input.device))throw Error('device');
 if(typeof input.referrer==='string' && /^(?:\d{1,3}\.){3}\d{1,3}$/.test(input.referrer))throw Error('referrer');
 if(typeof input.referrer!=='string'||input.referrer.length>253||!/^$|^(?=.{1,253}$)[a-z0-9]+(?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9]+(?:[a-z0-9-]*[a-z0-9])?)*$/.test(input.referrer))throw Error('referrer');
 return {site,page:input.page,tag,device:input.device,referrer:input.referrer};
}
export async function handle(request,env,settings){
 const origin=request.headers.get('origin');const allowed=Object.hasOwn(settings.origins,origin||'');
 if(new URL(request.url).pathname!=='/v')return response(404);
 if(request.method==='OPTIONS')return allowed?new Response(null,{status:204,headers:{'Access-Control-Allow-Origin':origin,'Access-Control-Allow-Methods':'POST','Access-Control-Allow-Headers':'content-type','Access-Control-Max-Age':'600','Vary':'Origin'}}):response(403);
 if(request.method!=='POST'||new URL(request.url).pathname!=='/v')return response(404);
 if(!allowed)return response(403);
 // Best-effort bot filter (ADR-0010): the user agent is tested, never stored.
 if(BOT_UA.test(request.headers.get('user-agent')||''))return response(204,origin);
 if(!request.headers.get('cf-connecting-ip'))return response(403,origin);
 if(!env.RATE_SECRET || env.RATE_SECRET.length<32)return response(503,origin);
 const key=await crypto.subtle.importKey('raw',enc.encode(env.RATE_SECRET),{name:'HMAC',hash:'SHA-256'},false,['sign']);
 const mac=await crypto.subtle.sign('HMAC',key,enc.encode(Math.floor(Date.now()/86400000)+':'+request.headers.get('cf-connecting-ip')));
 const opaque=Array.from(new Uint8Array(mac),b=>b.toString(16).padStart(2,'0')).join('');
 const limit=await env.RATE.limit({key:opaque});if(!limit.success)return response(429,origin);
 let v;try{v=validate(await readBody(request),origin,settings)}catch{return response(400,origin)}
 const hour=Math.floor(Date.now()/3600000)*3600000;
 if(v.tag) await env.DB.prepare('INSERT INTO tagged (hour, page, tag) VALUES (?, ?, ?)').bind(hour,v.page,v.tag).run();
 else {
  const country=/^[A-Z]{2}$/.test(request.cf?.country||'')?request.cf.country:null;
  const org=typeof request.cf?.asOrganization==='string'?request.cf.asOrganization.slice(0,120):null;
  await env.DB.prepare('INSERT INTO untagged (hour, site, page, referrer, country, organization, device) VALUES (?, ?, ?, ?, ?, ?, ?)').bind(hour,v.site,v.page,v.referrer,country,org,v.device).run();
 }
 return response(204,origin);
}
export async function purge(env,now=Date.now()){const cutoff=now-90*24*3600000;await env.DB.batch([env.DB.prepare('DELETE FROM tagged WHERE hour <= ?').bind(cutoff),env.DB.prepare('DELETE FROM untagged WHERE hour <= ?').bind(cutoff)]);}
export default {fetch(request,env){return handle(request,env,settingsFromEnv(env))},async scheduled(controller,env,ctx){ctx.waitUntil(purge(env,controller.scheduledTime))}};

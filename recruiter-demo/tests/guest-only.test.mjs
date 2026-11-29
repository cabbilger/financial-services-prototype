import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
const root=new URL('../',import.meta.url);
test('landing has one Explore entry and no sign-in or visitor disclosure',async()=>{
 const html=await readFile(new URL('public/index.html',root),'utf8');
 assert.match(html,/href="demo\/amazon.html">Explore\s/);
 assert.doesNotMatch(html,/sign.?in|google|visitor|firestore/i);
});
test('public scripts contain no Firebase authentication or visitor-log implementation',async()=>{
 for(const dir of ['public','public/demo','public/assets'])for(const file of await readdir(new URL(dir+'/',root))){if(!/\.(js|mjs)$/.test(file))continue;const text=await readFile(new URL(dir+'/'+file,root),'utf8');assert.doesNotMatch(text,/firebasejs|signInWithPopup|recordGoogleVisit|firestore.googleapis.com/i,dir+'/'+file)}
});

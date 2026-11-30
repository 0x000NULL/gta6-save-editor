global.WBSIGN = require(__dirname+'/../wbsign.js');
const fs=require('fs'),C=require(__dirname+'/../savecore.js');
const [,,d,out]=process.argv;
const c=C.openContainer(new Uint8Array(fs.readFileSync(d+'/0')),new Uint8Array(fs.readFileSync(d+'/1')));
fs.writeFileSync(out+'.raw',c.raw);
const j=c.jsav; const blocks=j.entries.map((e,k)=>({k,hash:e.hash.toString(16).padStart(8,'0'),flag:e.flag,size:e.size,text:e.text}));
fs.writeFileSync(out+'.json',JSON.stringify({ver:j.ver,ncode:j.ncode,nscript:j.nscript,gaps:j.gaps,blocks},null,1));
console.log(j.ver,j.ncode,j.nscript,j.gaps.map(g=>JSON.stringify(g.slice(0,80))).slice(0,6));
for(const b of blocks) console.log(b.k,b.hash,b.flag,b.size,b.text.slice(0,100).replace(/\s+/g,' '));

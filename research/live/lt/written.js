// node written.js <container dir with 0,1,manifest> <out prefix>: the in-progress / finished ids a save holds, as lt_active.py baselines
const F = require('C:/src/gta6-save-editor/test/flowdiff.js'), fs = require('fs');
const [, , dir, out] = process.argv;
const r = F.read(F.openDir(dir));
fs.writeFileSync(out + '_active.txt', r.inp.map(e => e[0].toUpperCase()).sort().join(' '));
fs.writeFileSync(out + '_finished.txt', r.fin.map(h => h.toUpperCase()).sort().join(' '));
// header time (+0x20, the game opens the story save with the newest one) and the load-menu word (+0x154)
const dv = new DataView(r.hdr.buffer, r.hdr.byteOffset, 0x170), t = dv.getUint32(0x20, true), w = r.w154;
console.log(`${r.label} | slot ${r.slot} | in progress ${r.inp.length} | finished ${r.fin.length} | completions ${r.comp.length} | tokens ${r.tagCount} | guids ${r.guids.length} | +0x158 ${r.f158.toFixed(2)} | time ${new Date(t * 1000).toISOString().slice(0, 19)}Z | menu word: mission index ${(w >>> 8) & 255}, story ${Math.round(((w >>> 18) & 127) / 1.27)} %, total ${Math.round((w >>> 25) / 1.27)} %`);

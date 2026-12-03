// node rowscheck.js <container dir>... : the story % and total % stat rows of a save, and what they leave for "the rest"
const REPO = 'C:/src/gta6-save-editor';
global.WBSIGN = require(REPO + '/wbsign.js');
const fs = require('fs'), path = require('path'), C = require(REPO + '/savecore.js'), D = require(REPO + '/test/flowdiff.js');
for (const p of process.argv.slice(2)) {
  const r = D.read(C.openContainer(new Uint8Array(fs.readFileSync(path.join(p, '0'))), new Uint8Array(fs.readFileSync(path.join(p, '1')))));
  const st = r.stats instanceof Map ? r.stats : new Map(Object.entries(r.stats)), g = k => { const x = [...st.entries()].find(([n]) => n.startsWith('d3526971.' + k + '@')); return x ? x[1].v : undefined; };
  const story = g('ae6e9c22'), total = g('00000000'), type1 = r.comp.length, w = r.w154;
  console.log(`${r.label.padEnd(34)} records ${String(type1).padStart(3)} | story row ${story} | total row ${total} | rest = total - story/2 = ${(total - story / 2).toFixed(4)} | known terms ${(0.02 * (g('986f9d9b') || 0) + 0.01 * (g('7f85cc27') || 0) + 0.076508).toFixed(4)} | menu word story ${Math.round(((w >>> 18) & 127) / 1.27)} % total ${Math.round((w >>> 25) / 1.27)} % | +0x158 ${r.f158.toFixed(2)}`);
}

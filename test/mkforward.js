// node test/mkforward.js <story blob dir> <slot> <out saves dir> <mission id>...
// Forward test: marks missions completed (ScriptGameCompletion, sorted by signed hash), raises completion by 0.99 per
// mission (the Stats_2 story stat and header +0x158), and writes the result as a new slot.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js');
const [src, slot, out, ...missions] = process.argv.slice(2);
const joaat = s => { let h = 0; for (const ch of Buffer.from(s)) { const c = ch > 127 ? ch - 256 : ch; h = (h + c) >>> 0; h = (h + (h << 10)) >>> 0; h = (h ^ (h >>> 6)) >>> 0; }
  h = (h + (h << 3)) >>> 0; h = (h ^ (h >>> 11)) >>> 0; return (h + (h << 15)) >>> 0; };
const c = C.openContainer(new Uint8Array(fs.readFileSync(path.join(src, '0'))), new Uint8Array(fs.readFileSync(path.join(src, '1'))));
const E = h => c.jsav.entries.find(e => e.hash === h);
// completion list
const gc = E(0x5299e475), o = JSON.parse(gc.text), list = o['$0x24d043f2']['$0x5299e475']['$0x45a134ec']['$0x7ed0c5af'];
const have = new Set(list.map(x => parseInt(x['$0xea0ddfb4']['$data'], 16) | 0));
let added = 0;
for (const m of missions) { const h = joaat(m) | 0; if (have.has(h)) continue; have.add(h); added++;
  list.push({ '$0xea0ddfb4': { '$data': '0x' + (h >>> 0).toString(16).padStart(8, '0') }, '$0x56a4ee91': 1 }); }
list.sort((a, b) => (parseInt(a['$0xea0ddfb4']['$data'], 16) | 0) - (parseInt(b['$0xea0ddfb4']['$data'], 16) | 0));
gc.text = JSON.stringify(o);
// completion %: header float and the Stats_2 story stat (FloatData row whose value equals the header's)
const dv = new DataView(c.b0.buffer, c.b0.byteOffset), old = dv.getFloat32(0x158, true), pct = Math.round((old + 0.99 * added) * 100) / 100;
dv.setFloat32(0x158, pct, true); c.newCompletion = pct;
const st = E(0x0635cbd9), oldLit = old.toFixed(2).replace(/0$/, '') ;
const re = new RegExp('(?<=[\\[,])' + old.toFixed(6).replace('.', '\\.') + '(?=[,\\]])');
const before = st.text; st.text = st.text.replace(re, pct.toFixed(6));
const statChanged = before !== st.text;
c.b0.fill(0, 0x128, 0x150); c.b0.set(new TextEncoder().encode(slot), 0x128);
c.newLabel = 'Forward test';
const { b0, b1 } = C.buildContainer(c);
const back = C.openContainer(b0, b1);
if (back.slot !== slot) throw new Error('slot does not read back');
let h = 0xcbf29ce484222325n; for (const x of Buffer.from(slot)) h = ((h ^ BigInt(x)) * 0x100000001b3n) & 0xffffffffffffffffn;
const dir = path.join(out, `${slot}~${h.toString(16).padStart(16, '0')}`, 'v1');
if (fs.existsSync(path.dirname(dir))) throw new Error(dir + ' exists: not overwriting');
const str = s => { const b = Buffer.from(s); const n = Buffer.alloc(4); n.writeUInt32LE(b.length); return Buffer.concat([n, b]); };
fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(path.join(dir, '0'), b0); fs.writeFileSync(path.join(dir, '1'), b1);
fs.writeFileSync(path.join(dir, 'manifest'), Buffer.concat([str(slot), str(slot), str('Save Game Data'), str('Save Game Header')]));
console.log(`wrote ${dir} | +${added} completed (${list.length} now) | ${old.toFixed(2)}% -> ${pct}% | stat updated: ${statChanged}`);

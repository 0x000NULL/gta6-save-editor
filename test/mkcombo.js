// node test/mkcombo.js <story blob dir> <slot> <out saves dir>
// One-load test of three edits: pistol ammo 72 -> 250 (wallet inventory), Jason/Lucia relationship score -> 80,
// and stateFlags = 1 on the first 5 unique collectibles. Written as a new slot.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js');
const [src, slot, out] = process.argv.slice(2);
const joaat = s => { let h = 0; for (const ch of Buffer.from(s)) { h = (h + ch) >>> 0; h = (h + (h << 10)) >>> 0; h = (h ^ (h >>> 6)) >>> 0; }
  h = (h + (h << 3)) >>> 0; h = (h ^ (h >>> 11)) >>> 0; return (h + (h << 15)) >>> 0; };
const c = C.openContainer(new Uint8Array(fs.readFileSync(path.join(src, '0'))), new Uint8Array(fs.readFileSync(path.join(src, '1'))));
const E = h => c.jsav.entries.find(e => e.hash === h);
// Text edits only: these blocks hold int64 arrays that JSON.parse would round.
const H = s => '$0x' + joaat(s).toString(16).padStart(8, '0');
const setNth = (text, at, n, val) => {          // replace the n-th number of the array whose '[' is at text[at]
  const end = text.indexOf(']', at), nums = text.slice(at + 1, end).split(',');
  const old = nums[n]; nums[n] = String(val); return [text.slice(0, at + 1) + nums.join(',') + text.slice(end), old];
};
const arrAfter = (text, from, key) => { const k = text.indexOf('"' + key + '":', from); if (k < 0) throw new Error('no ' + key); return text.indexOf('[', k); };
{ // ammo: wallet inventory (c0000003 = -1073741821), item ammo_pistol
  const e = E(0xd3f59a5e); let t = e.text; const inv = t.indexOf('"$0x3e226822":-1073741821'); if (inv < 0) throw new Error('no wallet');
  const items = t.slice(arrAfter(t, inv, '$0xbe8e255c') + 1, t.indexOf(']', arrAfter(t, inv, '$0xbe8e255c'))).split(',').map(Number);
  const i = items.findIndex(v => (v >>> 0) === joaat('ammo_pistol')); if (i < 0) throw new Error('no ammo_pistol');
  let old; [t, old] = setNth(t, arrAfter(t, inv, H('Quantities')), i, 250); console.log('ammo_pistol', old, '-> 250'); e.text = t; }
{ // relationship score
  const e = E(0x22a87829), m = e.text.match(/"\$0xab1347a3":(\d+)/); if (!m) throw new Error('no score');
  e.text = e.text.replace(m[0], '"$0xab1347a3":80'); console.log('relationship', m[1], '-> 80'); }
{ // first 5 unique collectibles: stateFlags 0 -> 1
  const e = E(0xe4fcc5fa); let t = e.text; const u = t.indexOf('"$0xbc515b02"'), at = arrAfter(t, u, H('stateFlags'));
  for (let i = 0; i < 5; i++) { let old; [t, old] = setNth(t, at, i, 1); if (old !== '0') throw new Error('flag ' + i + ' was ' + old); }
  console.log('collectibles 0-4 flagged'); e.text = t; }
c.b0.fill(0, 0x128, 0x150); c.b0.set(new TextEncoder().encode(slot), 0x128);
c.newLabel = 'Combo test';
const { b0, b1 } = C.buildContainer(c);
const back = C.openContainer(b0, b1);
if (back.slot !== slot) throw new Error('slot does not read back');
for (const h of [0xd3f59a5e, 0x22a87829, 0xe4fcc5fa]) { const t = back.jsav.entries.find(e => e.hash === h).text; JSON.parse(t); if (t !== E(h).text) throw new Error('block does not read back'); }
let h = 0xcbf29ce484222325n; for (const x of Buffer.from(slot)) h = ((h ^ BigInt(x)) * 0x100000001b3n) & 0xffffffffffffffffn;
const dir = path.join(out, `${slot}~${h.toString(16).padStart(16, '0')}`, 'v1');
if (fs.existsSync(path.dirname(dir))) throw new Error(dir + ' exists: not overwriting');
const str = s => { const b = Buffer.from(s); const n = Buffer.alloc(4); n.writeUInt32LE(b.length); return Buffer.concat([n, b]); };
fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(path.join(dir, '0'), b0); fs.writeFileSync(path.join(dir, '1'), b1);
fs.writeFileSync(path.join(dir, 'manifest'), Buffer.concat([str(slot), str(slot), str('Save Game Data'), str('Save Game Header')]));
console.log('wrote', dir);

// node test/mkslot3.js <base blob dir> <donor blob dir> <slot> <label> <out saves dir>
// Story transplant: every block comes from the donor except the economy/vehicle blocks, which stay the base's; the
// header's save point (+0x154) and completion (+0x158) come from the donor. Written as a new slot.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js');
const [src, donor, slot, label, out, takeStats] = process.argv.slice(2);
const KEEP = new Set([0xd3f59a5e /* Inventory_2 */, 0x7e56d644 /* Vehicles */, 0x72194fcc /* Garages */, 0x39f9d084 /* ScriptVehicleTracking */,
  0x0635cbd9 /* Stats_2 */, 0x6296c122 /* ScriptBankLedger */]);
if (takeStats === 'stats') KEEP.delete(0x0635cbd9);   // test 4: the stats come from the donor too
const rd = d => C.openContainer(new Uint8Array(fs.readFileSync(path.join(d, '0'))), new Uint8Array(fs.readFileSync(path.join(d, '1'))));
const c = rd(src), d = rd(donor);
if (c.jsav.entries.length !== d.jsav.entries.length) throw new Error('block lists differ');
let taken = 0;
c.jsav.entries.forEach((e, k) => { const de = d.jsav.entries[k]; if (de.hash !== e.hash) throw new Error('block order differs at ' + k);
  if (!KEEP.has(e.hash)) { e.text = de.text; taken++; } });
c.b0.fill(0, 0x128, 0x150); c.b0.set(new TextEncoder().encode(slot), 0x128);
c.b0.set(d.b0.slice(0x154, 0x15c), 0x154);
c.newLabel = label;
const { b0, b1 } = C.buildContainer(c);
b1.set(b0.slice(0x154, 0x158), 0x18);
new DataView(b1.buffer, b1.byteOffset).setUint32(0xc, C.headerHash(b1), true);
const back = C.openContainer(b0, b1);
if (back.slot !== slot) throw new Error('slot does not read back');
let h = 0xcbf29ce484222325n; for (const x of Buffer.from(slot)) h = ((h ^ BigInt(x)) * 0x100000001b3n) & 0xffffffffffffffffn;
const dir = path.join(out, `${slot}~${h.toString(16).padStart(16, '0')}`, 'v1');
if (fs.existsSync(path.dirname(dir))) throw new Error(dir + ' exists: not overwriting');
const str = s => { const b = Buffer.from(s); const n = Buffer.alloc(4); n.writeUInt32LE(b.length); return Buffer.concat([n, b]); };
fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(path.join(dir, '0'), b0); fs.writeFileSync(path.join(dir, '1'), b1);
fs.writeFileSync(path.join(dir, 'manifest'), Buffer.concat([str(slot), str(slot), str('Save Game Data'), str('Save Game Header')]));
console.log('wrote', dir, '| took', taken, 'blocks from the donor, kept', KEEP.size);

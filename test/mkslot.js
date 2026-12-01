// node test/mkslot.js <story blob dir with 0 and 1> <slot name, e.g. SARC0001> <label> <out saves dir>
// Re-homes a story save into its own slot: sets the header's slot name and label, rebuilds (sizes, checksums, tag),
// and writes <out>/<slot>~<fnv1a64(slot)>/v1/{0,1,manifest} the way VIctory stores a container.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js');
const [src, slot, label, out] = process.argv.slice(2);
if (!/^SARC\d{4}$/.test(slot)) throw new Error('slot must look like SARC0001');
const c = C.openContainer(new Uint8Array(fs.readFileSync(path.join(src, '0'))), new Uint8Array(fs.readFileSync(path.join(src, '1'))));
const hdr = c.b0; hdr.fill(0, 0x128, 0x150); hdr.set(new TextEncoder().encode(slot), 0x128);
c.newLabel = label;
const { b0, b1 } = C.buildContainer(c);
const back = C.openContainer(b0, b1);
if (back.slot !== slot || back.label !== label || back.raw.length !== c.raw.length) throw new Error('rebuilt slot does not read back');
let h = 0xcbf29ce484222325n; for (const b of Buffer.from(slot)) h = ((h ^ BigInt(b)) * 0x100000001b3n) & 0xffffffffffffffffn;
const dir = path.join(out, `${slot}~${h.toString(16).padStart(16, '0')}`, 'v1');
if (fs.existsSync(path.dirname(dir))) throw new Error(dir + ' exists: not overwriting');
const str = s => { const b = Buffer.from(s); const n = Buffer.alloc(4); n.writeUInt32LE(b.length); return Buffer.concat([n, b]); };
fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(path.join(dir, '0'), b0); fs.writeFileSync(path.join(dir, '1'), b1);
fs.writeFileSync(path.join(dir, 'manifest'), Buffer.concat([str(slot), str(slot), str('Save Game Data'), str('Save Game Header')]));
console.log('wrote', dir, '| label', JSON.stringify(back.label), '| slot', back.slot);

// node stamp.js <container dir with 0,1,manifest> <out dir>: the same save with its time set to now (b0 +0x20, b1 +0x10),
// rebuilt by the editor's own core so the checksum and signature are right. Experiment: which save the game opens.
const REPO = 'C:/src/gta6-save-editor';
global.WBSIGN = require(REPO + '/wbsign.js');
const fs = require('fs'), path = require('path'), C = require(REPO + '/savecore.js');
const [, , dir, out] = process.argv;
const c = C.openContainer(new Uint8Array(fs.readFileSync(dir + '/0')), new Uint8Array(fs.readFileSync(dir + '/1')));
const now = Math.floor(Date.now() / 1000);
new DataView(c.b0.buffer, c.b0.byteOffset).setUint32(0x20, now, true);
new DataView(c.b1.buffer, c.b1.byteOffset).setUint32(0x10, now, true);
const { b0, b1 } = C.buildContainer(c);
fs.mkdirSync(out, { recursive: true });
fs.writeFileSync(out + '/0', b0); fs.writeFileSync(out + '/1', b1); fs.copyFileSync(dir + '/manifest', out + '/manifest');
const r = C.openContainer(b0, b1);
console.log('stamped', new Date(now * 1000).toISOString(), '| reads back:', r.label, '| b0+0x20', Buffer.from(b0).readUInt32LE(0x20).toString(16), '| b1+0x10', Buffer.from(b1).readUInt32LE(0x10).toString(16));

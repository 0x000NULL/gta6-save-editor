// node names/colkeys.js <story blob dir> <out.json>
// Dumps the Collectibles_2 lists (keys, ids, stateFlags and the extra arrays) from a story save.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js');
const [d, out] = process.argv.slice(2);
const joaat = s => { let h = 0; for (const ch of Buffer.from(s)) { h = (h + ch) >>> 0; h = (h + (h << 10)) >>> 0; h = (h ^ (h >>> 6)) >>> 0; }
  h = (h + (h << 3)) >>> 0; h = (h ^ (h >>> 11)) >>> 0; return (h + (h << 15)) >>> 0; };
const H = s => '$0x' + joaat(s).toString(16).padStart(8, '0');
const c = C.openContainer(new Uint8Array(fs.readFileSync(path.join(d, '0'))), new Uint8Array(fs.readFileSync(path.join(d, '1'))));
const t = c.jsav.entries.find(e => e.hash === 0xe4fcc5fa).text;
const grab = (sect, key) => { const i = t.indexOf('"' + sect + '"'), k = t.indexOf('"' + key + '":', i); if (k < 0) return null;
  const a = t.indexOf('[', k); return t.slice(a + 1, t.indexOf(']', a)).split(','); };
const res = { unique: { keys: grab('$0xbc515b02', H('keys')), ids: grab('$0xbc515b02', '$0xa7cc5745') },
  other: { keys: grab('$0xa474d047', H('keys')), ids: grab('$0xa474d047', '$0xa7cc5745'), a: grab('$0xa474d047', '$0x69e24cfe'), b: grab('$0xa474d047', '$0x9607f9af') } };
fs.writeFileSync(out, JSON.stringify(res));
console.log('unique', res.unique.keys.length, 'other', res.other.keys.length, res.unique.keys.slice(0, 3), res.unique.ids.slice(0, 3));

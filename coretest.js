// node coretest.js <saves root>: round-trips every container; story re-encode is checked by decoding it again,
// player/settings must rebuild byte-identical. Writes the re-encoded story to out-story-{0,1} for native checks.
global.WBSIGN = require('./wbsign.js');
const fs = require('fs'), path = require('path'), C = require('./savecore.js');
const root = process.argv[2];
const eq = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
const log = console.log; console.log = (...a) => { if (a.includes(false)) process.exitCode = 1; log(...a); };   // any false check fails the run
// the JSAV tail as the game writes it: one zero at least, then past the next multiple of 16 (text length -> total)
for (const [g, total] of [[14, 32], [15, 48], [16, 48], [17, 48]])
  if (C.buildJsav({ ver: 3, ncode: 0, nscript: 0, entries: [], order: [], gaps: ['x'.repeat(g)] }).length !== total) throw new Error('JSAV tail padding is wrong for a text of ' + (16 + g));
for (const dir of fs.readdirSync(root)) {
  const vdir = path.join(root, dir, fs.readdirSync(path.join(root, dir)).filter(v => /^v\d+$/.test(v)).sort((a, b) => b.slice(1) - a.slice(1))[0]);
  const b0 = new Uint8Array(fs.readFileSync(path.join(vdir, '0'))), b1 = new Uint8Array(fs.readFileSync(path.join(vdir, '1')));
  const c = C.openContainer(b0, b1);
  console.log(dir.split('~')[0], c.kind, JSON.stringify(c.label), c.slot, 'raw', c.raw.length, c.jsav ? `${c.jsav.entries.length} blocks` : '');
  if (c.jsav) console.log('  JSAV rebuild identical:', eq(C.buildJsav(c.jsav), c.raw));
  const t0 = Date.now(), out = C.buildContainer(c);
  if (c.kind === 'story') {
    const again = C.openContainer(out.b0, out.b1);
    console.log('  re-encoded story decodes to the same document:', eq(again.raw, c.raw), `(${out.b0.length} bytes, ${Date.now() - t0} ms)`);
    const u = (x, o) => new DataView(x.buffer, x.byteOffset).getUint32(o, true);   // no newTime / newMenuWord: header kept
    console.log('  header time and load-menu word kept:', [[0x20, 0x10], [0x154, 0x18]].every(([o, p]) => u(out.b0, o) === u(b0, o) && u(out.b1, p) === u(b1, p)));
    fs.writeFileSync('out-story-0', out.b0); fs.writeFileSync('out-story-1', out.b1);
  } else console.log('  rebuild byte-identical:', eq(out.b0, b0) && eq(out.b1, b1));
}

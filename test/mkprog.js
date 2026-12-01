// node test/mkprog.js <editor.html> <base saves dir> <donor saves dir> <out dir>
// Through the page: copies the donor's story progress into the base save's story, writes the rebuilt blobs 0 and 1.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js'), { launch } = require('./cdp.js');
const [page, base, donor, outDir] = process.argv.slice(2);
const read = root => { const o = {}; for (const d of fs.readdirSync(root)) for (const v of fs.readdirSync(path.join(root, d))) for (const f of fs.readdirSync(path.join(root, d, v))) o[`saves/${d}/${v}/${f}`] = fs.readFileSync(path.join(root, d, v, f)).toString('base64'); return o; };
const toMap = o => `new Map(Object.entries(${JSON.stringify(o)}).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))]))`;
(async () => {
  const b = await launch(9337);
  try {
    await b.send('Page.enable'); await b.send('Page.navigate', { url: 'file:///' + path.resolve(page).split(path.sep).join('/') });
    await new Promise(r => setTimeout(r, 2500));
    await b.evaluate(`load(${toMap(read(base))}); 1`);
    const r = await b.evaluate(`(async () => {
      const d = (await donorStory(${toMap(read(donor))}))[0], copied = copyProgress(d);
      const { out } = await buildOutputs(); const res = { copied, from: d.label, to: STORY.c.label, slot: STORY.c.slot };
      for (const [p, v] of out) if (p.includes(STORY.c.slot) && (p.endsWith('/0') || p.endsWith('/1'))) { let s = ''; for (const x of v) s += String.fromCharCode(x); res[p.slice(-1)] = btoa(s); }
      return res; })()`);
    console.log(`copied ${r.copied.join(', ')} from "${r.from}" into "${r.to}" (${r.slot})`);
    const b0 = Buffer.from(r['0'], 'base64'), b1 = Buffer.from(r['1'], 'base64');
    console.log('decodes:', C.openContainer(new Uint8Array(b0), new Uint8Array(b1)).jsav.entries.length, 'blocks');
    fs.mkdirSync(outDir, { recursive: true }); fs.writeFileSync(path.join(outDir, '0'), b0); fs.writeFileSync(path.join(outDir, '1'), b1);
  } finally { b.close(); }
})();

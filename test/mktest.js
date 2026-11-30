// node test/mktest.js <editor.html> <saves dir> <out dir>
// Through the page: in-game hour 20 -> 12 (SimpleVariables, a guessed field) and one structural change (FogOfWar:
// duplicate the last region entry). Writes the rebuilt story blobs 0 and 1 to <out dir>.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js'), { launch } = require('./cdp.js');
const [page, root, outDir] = process.argv.slice(2);
const files = {};
for (const d of fs.readdirSync(root)) for (const v of fs.readdirSync(path.join(root, d))) for (const f of fs.readdirSync(path.join(root, d, v)))
  files[`saves/${d}/${v}/${f}`] = fs.readFileSync(path.join(root, d, v, f)).toString('base64');
(async () => {
  const b = await launch(9335);
  try {
    await b.send('Page.enable'); await b.send('Page.navigate', { url: 'file:///' + path.resolve(page).replace(/\\/g, '/') });
    await new Promise(r => setTimeout(r, 2500));
    await b.evaluate(`window.__F = ${JSON.stringify(files)}; load(new Map(Object.entries(__F).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))]))); 1`);
    const r = await b.evaluate(`(async () => {
      let k = blockIndex('SimpleVariables'), d = STORY.docs[k], br = blockRoot(d, k);
      const hr = get(br.node, '$0xdbcb068b'); const before = d.literal(hr); d.set(hr, '12');
      k = blockIndex('FogOfWar'); d = STORY.docs[k]; br = blockRoot(d, k);
      const n0 = get(br.node, '$0x31bfd061').items.length;
      d.splice((text, root) => { const arr = walkPath(root, ['$0x7a47cb05', '$0x6ac593ca', '$0x31bfd061']), last = arr.items[arr.items.length - 1]; return text.slice(0, last.e) + ',' + text.slice(last.s, last.e) + text.slice(last.e); });
      const n1 = get(blockRoot(d, k).node, '$0x31bfd061').items.length;
      const { out } = await buildOutputs(); const res = { before, n0, n1 };
      for (const [p, v] of out) if (p.includes('SARC') && (p.endsWith('/0') || p.endsWith('/1'))) { let s = ''; for (const x of v) s += String.fromCharCode(x); res[p.slice(-1)] = btoa(s); }
      return res; })()`);
    console.log('hour was', r.before, 'fog entries', r.n0, '->', r.n1);
    const b0 = Buffer.from(r['0'], 'base64'), b1 = Buffer.from(r['1'], 'base64');
    const c = C.openContainer(new Uint8Array(b0), new Uint8Array(b1));
    console.log('decodes:', c.jsav.entries.length, 'blocks');
    fs.mkdirSync(outDir, { recursive: true }); fs.writeFileSync(path.join(outDir, '0'), b0); fs.writeFileSync(path.join(outDir, '1'), b1);
  } finally { b.close(); }
})();

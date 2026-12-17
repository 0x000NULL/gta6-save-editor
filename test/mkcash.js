// node test/mkcash.js <editor.html> <saves dir> <out dir> <jason> <lucia>
// Through the page: sets Jason's wallet to <jason>, and Lucia's wallet and Jason's home stash to <lucia> (and their stat copies). Writes the rebuilt story blobs 0 and 1.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js'), { launch } = require('./cdp.js');
const [page, root, outDir, jason, lucia] = process.argv.slice(2);
const files = {};
for (const d of fs.readdirSync(root)) for (const v of fs.readdirSync(path.join(root, d))) for (const f of fs.readdirSync(path.join(root, d, v)))
  files[`saves/${d}/${v}/${f}`] = fs.readFileSync(path.join(root, d, v, f)).toString('base64');
(async () => {
  const b = await launch(9336);
  try {
    await b.send('Page.enable'); await b.send('Page.navigate', { url: 'file:///' + path.resolve(page).split(path.sep).join('/') });
    await new Promise(r => setTimeout(r, 2500));
    await b.evaluate(`window.__F = ${JSON.stringify(files)}; load(new Map(Object.entries(__F).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))]))); 1`);
    const r = await b.evaluate(`(async () => {
      const before = pocketEntries().map(e => e.label + '=' + e.doc.literal(e.n));
      for (const e of pocketEntries()) setCash(e, e.label === 'jason' ? ${JSON.stringify(jason)} : ${JSON.stringify(lucia)});
      const after = pocketEntries().map(e => e.label + '=' + e.doc.literal(e.n));
      const { out } = await buildOutputs(); const res = { before, after };
      for (const [p, v] of out) if (p.includes('SARC') && (p.endsWith('/0') || p.endsWith('/1'))) { let s = ''; for (const x of v) s += String.fromCharCode(x); res[p.slice(-1)] = btoa(s); }
      return res; })()`);
    console.log('cash', r.before.join(' '), '->', r.after.join(' '));
    const b0 = Buffer.from(r['0'], 'base64'), b1 = Buffer.from(r['1'], 'base64');
    console.log('decodes:', C.openContainer(new Uint8Array(b0), new Uint8Array(b1)).jsav.entries.length, 'blocks');
    fs.mkdirSync(outDir, { recursive: true }); fs.writeFileSync(path.join(outDir, '0'), b0); fs.writeFileSync(path.join(outDir, '1'), b1);
  } finally { b.close(); }
})();

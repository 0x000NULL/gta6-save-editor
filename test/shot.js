// node test/shot.js <editor.html> <saves dir> <tab name> <out.png> [width] [script run in the page before the picture]
const fs = require('fs'), path = require('path'), { launch } = require('./cdp.js');
const [page, root, tab, outp, width, script] = process.argv.slice(2);
const files = {};
for (const d of fs.readdirSync(root)) for (const v of fs.readdirSync(path.join(root, d))) for (const f of fs.readdirSync(path.join(root, d, v)))
  files[`saves/${d}/${v}/${f}`] = fs.readFileSync(path.join(root, d, v, f)).toString('base64');
(async () => {
  const b = await launch(9334);
  try {
    await b.send('Emulation.setDeviceMetricsOverride', { width: +(width || 1280), height: 1800, deviceScaleFactor: 1, mobile: +(width || 1280) < 600 });
    await b.send('Page.enable'); await b.send('Page.navigate', { url: 'file:///' + path.resolve(page).replace(/\\/g, '/') });
    await new Promise(r => setTimeout(r, 2500));
    await b.evaluate(`window.__F = ${JSON.stringify(files)}; load(new Map(Object.entries(__F).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))]))); TAB = Math.max(0, [...GROUPS.map(g => g[0]), 'All blocks', 'Search'].indexOf(${JSON.stringify(tab)})); renderTabs(); document.getElementById('tabs').scrollIntoView(); 1`);
    if (script) await b.evaluate(script);
    await new Promise(r => setTimeout(r, 300));
    const s = await b.send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(outp, Buffer.from(s.data, 'base64'));
  } finally { b.close(); }
})();

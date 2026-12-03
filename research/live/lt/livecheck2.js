// node livecheck2.js <page url> <saves dir> : opens the DEPLOYED page in headless Chrome, loads a test save into it (the
// page keeps it in the browser, nothing is uploaded), previews "End of story" and reports. Nothing is written.
const REPO = 'C:/src/gta6-save-editor';
const fs = require('fs'), path = require('path'), { launch } = require(REPO + '/test/cdp.js');
const [url, root] = process.argv.slice(2), files = {};
for (const d of fs.readdirSync(root)) for (const v of fs.readdirSync(path.join(root, d))) for (const f of fs.readdirSync(path.join(root, d, v)))
  files[`saves/${d}/${v}/${f}`] = fs.readFileSync(path.join(root, d, v, f)).toString('base64');
(async () => {
  const b = await launch(9377); let code = 0;
  try {
    await b.send('Runtime.enable'); await b.send('Page.enable');
    await b.send('Page.navigate', { url }); await new Promise(r => setTimeout(r, 6000));
    await b.evaluate(`window.__errs = []; window.addEventListener('error', e => __errs.push(String(e.message))); 1`);
    await b.evaluate(`window.__F = ${JSON.stringify(files)}; load(new Map(Object.entries(__F).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))]))); 1`);
    const r = await b.evaluate(`(() => { setExpert(false);
      const tabs = [...document.querySelectorAll('#tabs button')].map(x => x.textContent);
      TAB = tabs.indexOf('Missions'); renderTabs();
      const where = [...document.querySelectorAll('#pane .leaf')].map(x => x.textContent).find(x => x.startsWith('Where'));
      const buttons = [...new Set([...document.querySelectorAll('#pane button')].map(x => x.textContent))].filter(x => /chapter|End of story/.test(x));
      const btn = [...document.querySelectorAll('#pane button')].find(x => x.textContent === 'End of story'); btn.click();
      const txt = $('skipbox').innerText, i = txt.indexOf('How far this is tested');
      return { title: document.title, href: location.href, tabs, where, buttons,
        preview: txt.split(String.fromCharCode(10)).filter(x => x.trim()).slice(0, 3), tested: i < 0 ? '' : txt.slice(i, i + 170), errs: __errs }; })()`);
    console.log(JSON.stringify(r, null, 1));
  } catch (e) { console.log('ERROR ' + (e && e.stack || e)); code = 1; }
  finally { try { await b.close(); } catch (e) {} process.exit(code); }
})();

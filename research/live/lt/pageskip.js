// node pageskip.js <built editor.html> <saves dir (.../0009.../<guid>)> "<button text>" <out dir> [outcome select value]
// Does a story skip THROUGH THE EDITOR PAGE in headless Chrome (the repo's own test/cdp.js): loads the saves, opens the
// Missions tab, clicks the button ("End of story", "Start of chapter 3", ...), reads the preview, clicks Apply, rebuilds,
// and writes the story save the page would download as <out>/<slot folder>/v1/{0,1,manifest} for a load test.
// Reads the saves only. Exit code 1 when the page refuses or errors.
const REPO = 'C:/src/gta6-save-editor';
global.WBSIGN = require(REPO + '/wbsign.js');
const fs = require('fs'), path = require('path'), { launch } = require(REPO + '/test/cdp.js');
const [page, root, button, outDir, outcome] = process.argv.slice(2);
const files = {};
for (const d of fs.readdirSync(root)) for (const v of fs.readdirSync(path.join(root, d))) for (const f of fs.readdirSync(path.join(root, d, v)))
  files[`saves/${d}/${v}/${f}`] = fs.readFileSync(path.join(root, d, v, f)).toString('base64');
(async () => {
  const b = await launch(9377); let code = 0;   // not 9333: the repo tests may be running on it
  try {
    await b.send('Runtime.enable'); await b.send('Page.enable');
    await b.send('Page.navigate', { url: 'file:///' + path.resolve(page).replace(/\\/g, '/') });
    await new Promise(r => setTimeout(r, 2500));
    await b.evaluate(`window.__F = ${JSON.stringify(files)}; load(new Map(Object.entries(__F).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))]))); 1`);
    const r = await b.evaluate(`(() => { setExpert(false);
      TAB = [...document.querySelectorAll('#tabs button')].findIndex(x => x.textContent === 'Missions'); renderTabs();
      const where = () => [...document.querySelectorAll('#pane .leaf')].map(x => x.textContent).find(x => x.startsWith('Where'));
      const before = where(), buttons = [...document.querySelectorAll('#pane button')].map(x => x.textContent);
      const sel = [...document.querySelectorAll('#pane select')].find(s => [...s.options].some(o => /outcome|ending|Protective/i.test(s.title + s.name + s.id + o.textContent)));
      if (sel && ${JSON.stringify(outcome || '')}) { sel.value = ${JSON.stringify(outcome || '')}; sel.dispatchEvent(new Event('change')); }
      const btn = [...document.querySelectorAll('#pane button')].find(x => x.textContent === ${JSON.stringify(button)});
      if (!btn) return { error: 'no button with that text', buttons: [...new Set(buttons)].slice(0, 40), before };
      btn.click(); const box = $('skipbox'), txt = box.innerText, apply = [...box.querySelectorAll('button')].find(x => x.textContent === 'Apply');
      if (!apply) return { refused: txt.slice(0, 600), before };
      apply.click();
      return { before, after: where(), preview: txt, dir: STORY.dir, label: STORY.c.newLabel, pct: STORY.c.newCompletion,
        dirty: STORY.docs.map((d, k) => d.dirty ? hx(STORY.c.jsav.entries[k].hash) : '').filter(Boolean) }; })()`);
    if (r.error || r.refused) { console.log(JSON.stringify(r, null, 1)); code = 1; }
    else {
      console.log('before: ' + r.before + '\nafter:  ' + r.after + '\nlabel: ' + r.label + ' | % ' + r.pct + ' | blocks changed: ' + r.dirty.join(' '));
      console.log('preview:\n  ' + r.preview.split('\n').filter(x => x.trim()).slice(0, 14).join('\n  ').slice(0, 1800));
      const built = await b.evaluate(`(async () => { const { out } = await buildOutputs(), r = {};
        for (const f of ['0', '1']) { let s = ''; for (const x of out.get(STORY.dir + '/' + f)) s += String.fromCharCode(x); r[f] = btoa(s); } return r; })()`);
      const rel = r.dir.replace(/^saves\//, ''), slot = rel.split('/')[0], dst = path.join(outDir, slot, 'v1');
      fs.mkdirSync(dst, { recursive: true });
      for (const f of ['0', '1']) fs.writeFileSync(path.join(dst, f), Buffer.from(built[f], 'base64'));
      fs.copyFileSync(path.join(root, rel, 'manifest'), path.join(dst, 'manifest'));
      console.log('wrote ' + dst + ' (0: ' + fs.statSync(path.join(dst, '0')).size + ' bytes)');
    }
  } catch (e) { console.log('ERROR ' + (e && e.stack || e)); code = 1; }
  finally { try { await b.close(); } catch (e) {} process.exit(code); }
})();

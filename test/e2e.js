// node test/e2e.js <built editor.html> <saves dir (…/0009…/<guid>)>
// Loads the save into the page, renders every tab and block, makes structural and leaf edits, rebuilds, and checks
// the rebuilt story decodes to exactly the edited documents. Leaves test/out-story-{0,1} for gamecheck.py.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js'), { launch } = require('./cdp.js');
const [page, root] = process.argv.slice(2);
const files = {};
for (const d of fs.readdirSync(root)) for (const v of fs.readdirSync(path.join(root, d))) for (const f of fs.readdirSync(path.join(root, d, v)))
  files[`saves/${d}/${v}/${f}`] = fs.readFileSync(path.join(root, d, v, f)).toString('base64');
(async () => {
  const b = await launch(); let fail = 0;
  const ok = (c, m) => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) fail++; };
  try {
    await b.send('Runtime.enable'); await b.send('Page.enable');
    await b.send('Page.navigate', { url: 'file:///' + path.resolve(page).replace(/\\/g, '/') });
    await new Promise(r => setTimeout(r, 2500));
    await b.evaluate(`window.__F = ${JSON.stringify(files)}; load(new Map(Object.entries(__F).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))]))); 1`);
    ok(await b.evaluate('!!STORY && STORY.docs.length === 82'), 'story loaded with 82 blocks');
    const ntabs = await b.evaluate('GROUPS.length + 2');
    for (let i = 0; i < ntabs; i++) {
      const r = await b.evaluate(`(() => { TAB = ${i}; renderTabs(); return [document.querySelectorAll('#pane details, #pane tr, #pane #blocks div').length, document.querySelector('#tabs .sel').textContent]; })()`);
      ok(r[0] > 0 || r[1] === 'Search', `tab ${r[1]} renders (${r[0]} nodes)`);
    }
    const nostruct = await b.evaluate(`(() => { const bad = []; STORY.docs.forEach((d, k) => { const h = document.createElement('div'); renderBlock(h, k);
      if (!blockRoot(d, k).sn) bad.push(k); }); return bad; })()`);
    ok(nostruct.length === 0, 'every block renders with a schema struct ' + nostruct.join(' '));
    const unknownKeys = await b.evaluate(`(() => { let n = 0; const seen = [];
      const walk = (d, node, sn) => { if (!node || node.t !== 'o') return; sn = typeOf(d, node, sn);
        node.keys.forEach((k, j) => { if (!k.startsWith('$0x')) return; const m = memberOf(sn, k); if (!m) { n++; if (seen.length < 5) seen.push(sn + k); return; } walkM(d, node.vals[j], m); }); };
      const walkM = (d, v, m) => {
        if (!m) return;
        if (m[1] === 12) walk(d, v, m[3]);
        if (m[1] === 13 && v.t === 'a') v.items.forEach(x => walkM(d, x, m[3]));
        if (m[1] === 16 && v.t === 'a') v.items.forEach(x => walkM(d, x, m[3] && m[3][1])); };
      STORY.docs.forEach((d, k) => { const br = blockRoot(d, k); walk(d, br.node, br.sn); }); return [n, seen]; })()`);
    ok(unknownKeys[0] === 0, `every key in the save matches its schema member (${unknownKeys[0]} unmatched ${unknownKeys[1].join(' ')})`);
    const badDefaults = await b.evaluate("Object.keys(SCHEMA.s).filter(s => { try { JSON.parse(structDefault(s, false)); return false; } catch { return true; } })");
    ok(badDefaults.length === 0, 'the default object of every struct is valid JSON ' + badDefaults.slice(0, 5));
    await b.evaluate("TAB = GROUPS.findIndex(g => g[0] === 'Vehicles'); renderTabs(); 1");
    const added = await b.evaluate("(() => { let n = 0; for (let i = 0; i < 6; i++) { const btn = [...document.querySelectorAll('#pane button')].filter(x => x.textContent === 'add')[i]; if (!btn) break; btn.click(); n++; } return n; })()");
    ok(added > 0, `clicked ${added} add buttons in Vehicles`);
    await b.evaluate("(() => { const k = blockIndex('PlayerCharacter'), d = STORY.docs[k], br = blockRoot(d, k); d.set(get(br.node, '$0x4dd72bd6'), '55'); return 1; })()");
    await b.evaluate("TAB = GROUPS.findIndex(g => g[0] === 'Collectables & map'); renderTabs(); 1");
    ok(await b.evaluate("(() => { const x = [...document.querySelectorAll('#pane button')].find(x => x.textContent === 'duplicate'); if (x) x.click(); return !!x; })()"), 'duplicate clicked');
    ok(await b.evaluate("(() => { const x = [...document.querySelectorAll('#pane button')].find(x => x.textContent === 'remove'); if (x) x.click(); return !!x; })()"), 'remove clicked');
    // settings and player profile tabs render and take an edit
    const other = await b.evaluate(`(() => { const r = [];
      const st = CONTS.find(c => c.c.kind === 'settings'), pl = CONTS.find(c => c.c.kind === 'player');
      const tabs = [...document.querySelectorAll('#tabs button')].map(x => x.textContent);
      for (const name of ['Settings', 'Player profile']) { TAB = tabs.indexOf(name); renderTabs(); r.push(name + ':' + document.querySelectorAll('#pane input').length); }
      if (st) { const leaf = (n => { const f = x => x.t === 'n' ? x : x.t === 'o' ? x.vals.map(f).find(Boolean) : x.t === 'a' ? x.items.map(f).find(Boolean) : null; return f(n); })(st.docs[0].root);
        st.docs[0].set(leaf, numLiteral(null, '1', st.docs[0].original(leaf))); }
      if (pl) pl.words[1] = pl.words[1] ^ 0;
      return r; })()`);
    ok(other.every(x => +x.split(':')[1] > 0), 'settings and player tabs render: ' + other.join(', '));
    const outs = await b.evaluate('(async () => { const o = await buildOutputs(); return [o.settingsOnly.size, o.changed.map(r => r.c.kind)]; })()');
    ok(outs[0] === 3 && outs[1].includes('settings'), 'edited settings rebuild into their own zip ' + JSON.stringify(outs));
    const want = await b.evaluate('Object.fromEntries(STORY.docs.map((d, k) => [k, d.dirty ? d.result() : null]).filter(x => x[1]))');
    ok(Object.keys(want).length >= 3, 'blocks changed: ' + Object.keys(want).join(','));
    for (const t of Object.values(want)) JSON.parse(t);
    const out = await b.evaluate(`(async () => { const { out } = await buildOutputs(); const r = {};
      for (const [k, v] of out) if (k.includes('SARC') && (k.endsWith('/0') || k.endsWith('/1'))) { let s = ''; for (const x of v) s += String.fromCharCode(x); r[k] = btoa(s); } return r; })()`);
    const k0 = Object.keys(out).find(k => k.endsWith('/0')), k1 = Object.keys(out).find(k => k.endsWith('/1'));
    const b0 = Buffer.from(out[k0], 'base64'), b1 = Buffer.from(out[k1], 'base64'), c = C.openContainer(new Uint8Array(b0), new Uint8Array(b1));
    ok(Object.entries(want).every(([k, t]) => c.jsav.entries[k].text === t), 'rebuilt story decodes to the edited blocks');
    fs.writeFileSync(path.join(__dirname, 'out-story-0'), b0); fs.writeFileSync(path.join(__dirname, 'out-story-1'), b1);
    for (const [k, t] of Object.entries(want)) console.log('     block', k, t.length, 'chars');
    const errs = b.events.filter(e => e.method === 'Runtime.exceptionThrown' || (e.method === 'Runtime.consoleAPICalled' && e.params.type === 'error'));
    ok(errs.length === 0, 'no page errors ' + errs.map(e => JSON.stringify(e.params).slice(0, 300)).join('\n'));
  } catch (e) { console.log('FAIL', e.message); fail++; } finally { b.close(); }
  process.exit(fail ? 1 : 0);
})();

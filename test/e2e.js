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
    ok(await b.evaluate("(() => { TAB = GROUPS.findIndex(g => g[0] === 'Vehicles'); RAW_OPEN.clear(); renderTabs(); return !document.querySelector('#pane details.adv[open]') && $('dl').disabled; })()"), 'advanced view starts folded and download starts disabled');
    await b.evaluate("RAW_OPEN.add('Vehicles'); renderTabs(); 1");
    const added = await b.evaluate("(() => { let n = 0; for (let i = 0; i < 6; i++) { const btn = [...document.querySelectorAll('#pane button')].filter(x => x.textContent === 'add')[i]; if (!btn) break; btn.click(); n++; } return n; })()");
    ok(added > 0, `clicked ${added} add buttons in Vehicles`);
    await b.evaluate("(() => { const k = blockIndex('PlayerCharacter'), d = STORY.docs[k], br = blockRoot(d, k); d.set(get(br.node, '$0x4dd72bd6'), '55'); return 1; })()");
    await b.evaluate("TAB = GROUPS.findIndex(g => g[0] === 'Collectables & map'); RAW_OPEN.add('Collectables & map'); renderTabs(); 1");
    ok(await b.evaluate("(() => { const x = [...document.querySelectorAll('#pane button')].find(x => x.textContent === 'duplicate'); if (x) x.click(); return !!x; })()"), 'duplicate clicked');
    ok(await b.evaluate("(() => { const x = [...document.querySelectorAll('#pane button')].find(x => x.textContent === 'remove'); if (x) x.click(); return !!x; })()"), 'remove clicked');
    const col = await b.evaluate(`(() => { TAB = GROUPS.findIndex(g => g[0] === 'Collectables & map'); renderTabs();
      const cb = document.querySelector('#pane details.colset input[type=checkbox]:not(:checked)'); if (!cb) return 'none unfound';
      const k = blockIndex('Collectibles_2'), d = STORY.docs[k], before = d.result(); cb.checked = true; cb.onchange();
      const named = [...document.querySelectorAll('#pane details.colset summary b')].filter(b => !/^Unnamed|^Not in/.test(b.textContent)).length;
      return [d.result() !== before && d.dirty, named]; })()`);
    ok(col === 'none unfound' || (col[0] === true && col[1] > 10), 'collectible tick sets its found flag; named sets: ' + col);
    // story: completion % through the Story tab; money: a ledger deposit; vehicles: a byte edit must refresh the crc
    const pct = await b.evaluate(`(() => { TAB = GROUPS.findIndex(g => g[0] === 'Story & missions'); renderTabs();
      const row = [...document.querySelectorAll('#pane .leaf')].find(x => x.textContent.startsWith('completion %')); if (!row) return null;
      const inp = row.querySelector('input'); inp.value = '5.5'; inp.onchange(); return STORY.c.newCompletion; })()`);
    ok(pct === 5.5 || pct === null, 'completion % edit sets the header too (' + pct + ')');
    const dep = await b.evaluate(`(() => { const k = blockIndex('ScriptBankLedger'), d = STORY.docs[k]; addLedgerEntry(d, k, '92a8e532', 1000n);
      const list = get(blockRoot(d, k).node, '$0x92a8e532'), last = list.items[list.items.length - 1]; return [list.items.length, d.literal(get(last, BALANCE)), d.literal(get(last, DELTA))]; })()`);
    ok(dep[1] === String(BigInt(dep[1])) && dep[2] === '1000', 'ledger deposit appends an entry with Delta 1000: ' + dep.join(' '));
    const crc = await b.evaluate(`(() => { const k = blockIndex('Vehicles'), d = STORY.docs[k], list = get(blockRoot(d, k).node, '$0x74b31be3');
      const it = list.items.find(x => get(get(x, '$0x08ccb621'), '$data')); if (!it) return 'no vehicles';
      const data = get(get(it, '$0x08ccb621'), '$data'), crc = get(it, '$0x5405a4f4');
      const before = d.literal(crc), was = SaveCore.crc32(Uint8Array.from(data.items.map(n => +d.literal(n))));
      d.set(data.items[64], String((+d.literal(data.items[64]) + 1) & 255)); fixVehicleCrcs();
      const now = SaveCore.crc32(Uint8Array.from(data.items.map(n => +d.literal(n))));
      return [before === String(was), d.literal(crc) === String(now)]; })()`);
    ok(crc === 'no vehicles' || (crc[0] && crc[1]), 'vehicle crc is CRC-32 of its bytes and is refreshed: ' + crc);
    const plate = await b.evaluate(`(() => { TAB = GROUPS.findIndex(g => g[0] === 'Vehicles'); renderTabs();
      const inp = [...document.querySelectorAll('#pane input')].find(x => x.maxLength === 8); if (!inp) return 'no vehicles';
      const was = inp.value; inp.value = 'VICE001'; inp.onchange();
      const k = blockIndex('Vehicles'), d = STORY.docs[k], it = get(blockRoot(d, k).node, '$0x74b31be3').items.find(x => get(get(x, '$0x08ccb621'), '$data'));
      const by = Uint8Array.from(get(get(it, '$0x08ccb621'), '$data').items.map(n => +d.literal(n))), c = vehChunks(by)[7];
      return [was, String.fromCharCode(...by.slice(c.data, c.data + 8)).replace(/\0+$/, '')]; })()`);
    ok(plate === 'no vehicles' || plate[1] === 'VICE001', 'plate edit writes the blob: ' + plate);
    const repair = await b.evaluate(`(() => { TAB = GROUPS.findIndex(g => g[0] === 'Vehicles'); renderTabs();
      const model = document.querySelector('#pane table.grid tr:nth-child(2) td:nth-child(2)'), model0 = model ? model.textContent : '';
      const btn = [...document.querySelectorAll('#pane button')].find(x => /^repair/.test(x.textContent)); if (!btn) return ['no damage', model0];
      btn.onclick();
      const k = blockIndex('Vehicles'), d = STORY.docs[k], it = get(blockRoot(d, k).node, '$0x74b31be3').items.find(x => get(get(x, '$0x08ccb621'), '$data'));
      const by = Uint8Array.from(get(get(it, '$0x08ccb621'), '$data').items.map(n => +d.literal(n))), ch = vehChunks(by);
      return [ch && ch[2].size === 16 && by[ch[2].data + 4] === 0 && new DataView(by.buffer).getUint32(0, true) === by.length && ch[7].size === 8, model0]; })()`);
    const look = await b.evaluate(`(() => { TAB = GROUPS.findIndex(g => g[0] === 'Vehicles'); renderTabs();
      const inp = [...document.querySelectorAll('#pane input')].find(x => /^01000000/.test(x.value)); if (!inp) return 'no vehicles';
      const k = blockIndex('Vehicles'), d = STORY.docs[k], blob = () => { const it = get(blockRoot(d, k).node, '$0x74b31be3').items.find(x => get(get(x, '$0x08ccb621'), '$data'));
        return Uint8Array.from(get(get(it, '$0x08ccb621'), '$data').items.map(n => +d.literal(n))); };
      const before = blob(), code = inp.value.match(/../g).map(x => parseInt(x, 16));
      // drop the last part id: count - 1, size - 4
      const n = code.slice(); n.length -= 4; const dv = new DataView(Uint8Array.from(n).buffer);
      const size = dv.getUint32(18, true) - 4, cnt = dv.getUint32(26, true) - 1;
      [18, 26].forEach((at, i) => { const v = i ? cnt : size; n.splice(at, 4, v & 255, v >> 8 & 255, v >> 16 & 255, v >>> 24); });
      inp.value = n.map(x => x.toString(16).padStart(2, '0')).join(''); inp.onchange();
      const after = blob(), ch = vehChunks(after);
      const bad = [...document.querySelectorAll('#pane input')].find(x => /^01000000/.test(x.value)); bad.value = 'zz'; bad.onchange();
      return [!!ch && after.length === before.length - 4 && ch[1].size === size && ch[7].size === 8, bad.classList.contains('badv')]; })()`);
    const part = await b.evaluate(`(() => { TAB = GROUPS.findIndex(g => g[0] === 'Vehicles'); renderTabs();
      const sels = [...document.querySelectorAll('#pane details select')]; if (!sels.length) return 'no parts';
      const sel = sels.find(s => s.options.length > 1), was = sel.value, row = +sel.closest('tr').firstChild.textContent;
      sel.value = [...sel.options].find(o => o.value !== was).value; sel.onchange();
      const k = blockIndex('Vehicles'), d = STORY.docs[k], it = get(blockRoot(d, k).node, '$0x74b31be3').items.find(x => get(get(x, '$0x08ccb621'), '$data'));
      const by = Uint8Array.from(get(get(it, '$0x08ccb621'), '$data').items.map(n => +d.literal(n))), ch = vehChunks(by), at = ch[1].data + 4 + 4 * row;
      const now = new DataView(by.buffer).getUint32(at, true).toString(16).padStart(8, '0');
      return [sels.length, now === sel.value && now !== was && PART_SLOT[now] === PART_SLOT[was]]; })()`);
    ok(part === 'no parts' || part[1], 'part picker swaps a part for one of the same slot: ' + part);
    ok(look === 'no vehicles' || (look[0] && look[1]),'look code pastes a part list and rejects junk: ' + look);
    ok(repair[0] === 'no damage' || repair[0] === true,'body repair empties chunk 2 and keeps the blob valid; model: ' + repair);
    const cash = await b.evaluate(`(() => { const c = cashEntries(); if (!c.length) return 'no cash';
      const w = c.find(e => e.label === 'wallet'); if (!w) return 'no wallet'; const old = w.doc.literal(w.n); setCash(w, String(BigInt(old) + 10000n));
      const sk = blockIndex('Stats_2'), st = statRows(STORY.docs[sk], sk).filter(r => r.a === 0x6cd9e9f2).map(r => STORY.docs[sk].literal(r.n));
      return [old, w.doc.literal(w.n), st.join('/')]; })()`);
    ok(cash === 'no cash' || (BigInt(cash[1]) === BigInt(cash[0]) + 10000n && (cash[2].split('/').includes(cash[1]) || !cash[2].split('/').includes(cash[0]))), 'wallet edit sets the item and its stat: ' + cash);
    const comp = await b.evaluate(`(() => { TAB = GROUPS.findIndex(g => g[0] === 'Story & missions'); renderTabs();
      const btn = document.querySelector('#pane table.missions button[data-h]'); if (!btn) return 'no missions';
      const h = parseInt(btn.dataset.h, 16) | 0, named = document.querySelectorAll('#pane table.missions tr').length, pct0 = STORY.c.newCompletion;
      const sk = blockIndex('Stats_2'), sr = statRows(STORY.docs[sk], sk).find(x => x.a === STORY_PCT.a && x.b === STORY_PCT.b && x.c === STORY_PCT.c), before = Number(STORY.docs[sk].literal(sr.n));
      btn.click();
      const k = blockIndex('ScriptGameCompletion'), d = STORY.docs[k], list = get(blockRoot(d, k).node, '$0x7ed0c5af');
      const hs = list.items.map(it => parseInt(JSON.parse(d.literal(get(get(it, '$0xea0ddfb4'), '$data'))).slice(2), 16) | 0);
      const after = Number(STORY.docs[sk].literal(statRows(STORY.docs[sk], sk).find(x => x.a === STORY_PCT.a && x.b === STORY_PCT.b && x.c === STORY_PCT.c).n));
      return [hs.includes(h), hs.every((x, i) => !i || hs[i - 1] < x), Math.abs(after - before - 0.99) < 0.005 && STORY.c.newCompletion === after, named > 100,
        (MISSION_TEXT[hx(joaat('int_chase'))] || [])[1]]; })()`);
    ok(comp[0] === true && comp[1] === true && comp[2] === true && comp[3] === true && comp[4] === 'Gone Fishing', 'mark done adds the mission in sorted order and raises completion: ' + comp);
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

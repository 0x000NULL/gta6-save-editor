// node test/e2e.js <built editor.html> <saves dir (…/0009…/<guid>)> [saves dir of a save made during the prologue]
// Loads the save into the page, renders every tab and block, makes structural and leaf edits, rebuilds, and checks
// the rebuilt story decodes to exactly the edited documents. Leaves test/out-story-{0,1} for gamecheck.py, and after a
// story skip to chapter 2 done through the Missions tab (when the save is before it) test/out-story-skip-{0,1}; the quick
// changes test/out-story-recipe-{0,1}, the presets test/out-story-preset-{0,1} (story complete + money + collectibles) and
// test/out-story-preset-ch-{0,1} (chapter 3 + money), and with the third folder test/out-story-preset-prologue-{0,1}.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js'), { launch } = require('./cdp.js');
const [page, root, proRoot] = process.argv.slice(2);
const filesOf = root => { const files = {};
  for (const d of fs.readdirSync(root)) for (const v of fs.readdirSync(path.join(root, d))) for (const f of fs.readdirSync(path.join(root, d, v)))
    files[`saves/${d}/${v}/${f}`] = fs.readFileSync(path.join(root, d, v, f)).toString('base64');
  return files; };
const files = filesOf(root);
(async () => {
  const b = await launch(); let fail = 0;
  const ok = (c, m) => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) fail++; };
  try {
    await b.send('Runtime.enable'); await b.send('Page.enable');
    await b.send('Page.navigate', { url: 'file:///' + path.resolve(page).replace(/\\/g, '/') });
    await new Promise(r => setTimeout(r, 2500));
    await b.evaluate(`window.__F = ${JSON.stringify(files)}; load(new Map(Object.entries(__F).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))]))); 1`);
    ok(await b.evaluate('!!STORY && STORY.docs.length === 82'), 'story loaded with 82 blocks');
    // D1b: the story save edited is the one the game opens, the newest by header time, and the Save files list says so
    const pick = await b.evaluate(`(() => { const st = CONTS.filter(r => r.c.kind === 'story'), t = r => new DataView(r.c.b0.buffer, r.c.b0.byteOffset).getUint32(0x20, true);
      return [st.length, st.every(r => t(r) <= t(STORY)), STORY.name.split('~')[0], $('conts').textContent.includes('This is the save being edited'),
        [...$('conts').querySelectorAll('button')].filter(x => x.textContent === 'Edit this save instead').length === st.length - 1]; })()`);
    ok(pick[1] && pick[3] && pick[4], `the newest of ${pick[0]} story save(s) is edited (${pick[2]}) and marked in Save files`);
    // D1: a changed story save that is not the one edited is stamped too, one second older, and Save files says so
    if (pick[0] > 1) {
      const oth = await b.evaluate(`(async () => { const r = CONTS.find(r => r.c.kind === 'story' && r !== STORY); r.c.newLabel = 'e2e'; renderConts();
        const note = $('conts').textContent.includes('This save has changes too'), { out } = await buildOutputs(), x = out.get(r.dir + '/0');
        const t = new DataView(x.buffer, x.byteOffset).getUint32(0x20, true); r.c.newLabel = undefined; renderConts(); return [note, t - Date.now() / 1000]; })()`);
      ok(oth[0] && oth[1] > -60 && oth[1] < 0, `another changed story save is noted and gets the current time less a second (${oth})`);
    }
    // simple view (the default): no hashes in what is shown
    const simple = await b.evaluate(`(() => { setExpert(false); const out = [];
      document.querySelectorAll('#tabs button').forEach((x, i) => { TAB = i; renderTabs(); const txt = $('pane').innerText;
        const hex = txt.match(/#[0-9a-f]{6,8}\\b|\\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*[0-9])[0-9a-f]{8}\\b/gi); out.push([document.querySelector('#tabs .sel').textContent, (hex || []).slice(0, 3).join(' ')]); });
      return out; })()`);
    ok(simple.length === 7 && simple.every(x => !x[1]), 'simple view shows 7 tabs and no hashes: ' + JSON.stringify(simple));
    // Missions tab: the story skip's flow list, by chapter (rows: [title, state class])
    const MTAB = "TAB = [...document.querySelectorAll('#tabs button')].findIndex(x => x.textContent === 'Missions'); renderTabs();";
    const LOAD = `load(new Map(Object.entries(__F).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))])));`;
    const ROWS = "[...document.querySelectorAll('#pane table.missions tr')].map(tr => [tr.children[1] && tr.children[1].firstChild && tr.children[1].firstChild.textContent, tr.className])";
    const order = await b.evaluate(`(() => { ${MTAB}
      const ch = [...document.querySelectorAll('#pane details.colset > summary b')].slice(0, 5).map(x => x.textContent), rows = ${ROWS};
      return [ch[0], ch[4], (rows.find(r => r[0] === 'Gone Fishing') || [])[1], rows.length]; })()`);
    ok(order[0].startsWith('Chapter 1') && order[1].startsWith('Chapter 5') && order[2] === 'done' && order[3] > 100, 'missions in flow order by chapter, Gone Fishing done: ' + order);
    // story skip through the page: Start of chapter 2, preview, Apply, rebuild; the result must be storyskip.js's own output
    const sk = await b.evaluate(`(() => { ${MTAB} GIVE = '';   // award cash to nobody: this skip is compared with the engine's own output
      const btn = [...document.querySelectorAll('#pane button')].find(x => x.textContent === 'Start of chapter 2'); if (!btn) return null;
      const before = ${ROWS}; btn.click(); let box = $('skipbox'); const txt = box.innerText, cb = box.querySelector('#dropahead');
      // D3: the checkbox for records ahead of the story starts ticked; unticking re-runs the preview without removing any
      let drop = null; if (cb) { const n = PREVIEW.r.report.completionsRemoved.length; cb.checked = false; cb.onchange(); const n0 = PREVIEW.r.report.completionsRemoved.length;
        box = $('skipbox'); const cb2 = box.querySelector('#dropahead'); cb2.checked = true; cb2.onchange(); box = $('skipbox');
        drop = [PREVIEW.r.report.aheadRecords.length, n, n0, PREVIEW.r.report.completionsRemoved.length, /added by hand, ahead of the story/.test(txt)]; }
      const apply = [...box.querySelectorAll('button')].find(x => x.textContent === 'Apply');
      if (!apply) return { refused: txt.slice(0, 300) }; apply.click();
      const rows = ${ROWS}, where = [...document.querySelectorAll('#pane .leaf')].map(x => x.textContent).find(x => x.startsWith('Where'));
      return { txt, where, dirty: STORY.docs.map((d, k) => d.dirty ? hx(STORY.c.jsav.entries[k].hash) : '').filter(Boolean), dir: STORY.dir,
        pipe: (before.find(r => r[0] === 'Pipework') || [])[1], wake: (rows.find(r => r[0] === "What's in the Bag?") || [])[1], label: STORY.c.newLabel, pct: STORY.c.newCompletion, drop }; })()`);
    if (!sk) console.log('skip  story skip case: this save has no "Start of chapter 2" (already in chapter 2 or later)');
    else if (sk.refused) ok(/already done/.test(sk.refused), 'story skip case not run: the engine refused, as it does when the records say chapter 2 is done: ' + sk.refused);
    else {
      const K = require('../storyskip.js'), D = require('./flowdiff.js'), hex = h => (h >>> 0).toString(16).padStart(8, '0');
      ok(sk.pipe !== 'done' && sk.wake === 'offer' && /Chapter 2/.test(sk.where), `skip to chapter 2: Pipework was not done, now What's in the Bag? is on offer (${sk.pipe}, ${sk.wake}); ${sk.where}`);
      ok(/does not give/.test(sk.txt) && /Keep a backup/.test(sk.txt) && /were loaded in the game/.test(sk.txt) && /earlier build/.test(sk.txt) && /one more mission result/.test(sk.txt) && /Saves made by this page were loaded/.test(sk.txt) && /Not tested yet: playing missions yourself/.test(sk.txt)
        && /starts by itself/.test(sk.txt) && /Skip past/.test(sk.txt) && !/\b(?=[0-9a-f]*[0-9])[0-9a-f]{8}\b/i.test(sk.txt), 'the preview (simple mode, no hex) says what a skip does not give, to keep a backup, how far it is tested, and that the chapter\'s first mission can start by itself');
      if (sk.drop) ok(sk.drop[0] > 0 && sk.drop[1] > 0 && sk.drop[2] === 0 && sk.drop[3] === sk.drop[1] && sk.drop[4], `records ahead of the story: ${sk.drop[0]} in the save, the ticked box removes ${sk.drop[1]}, unticked ${sk.drop[2]}`);
      else console.log('skip  no records ahead of the story in this save: no checkbox');
      ok(sk.dirty.length > 0 && sk.dirty.every(h => [...Object.values(K.BLOCK), ...K.PLACED].includes(h)), 'only the story blocks and the two player blocks (Lucia at the chapter start) changed: ' + sk.dirty.join(' '));
      const built = await b.evaluate(`(async () => { const { out } = await buildOutputs(), r = {};
        for (const f of ['0', '1']) { let s = ''; for (const x of out.get(STORY.dir + '/' + f)) s += String.fromCharCode(x); r[f] = btoa(s); } return r; })()`);
      const pb0 = new Uint8Array(Buffer.from(built['0'], 'base64')), pb1 = new Uint8Array(Buffer.from(built['1'], 'base64'));
      const srcDir = path.join(root, sk.dir.replace(/^saves\//, '')), open = () => C.openContainer(new Uint8Array(fs.readFileSync(path.join(srcDir, '0'))), new Uint8Array(fs.readFileSync(path.join(srcDir, '1'))));
      const src = open(), G = K.load(JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'storyflow.json'), 'utf8')));
      const r = K.skip(G, Object.fromEntries(src.jsav.entries.map(e => [hex(e.hash), e.text])), 'chapter 2', { ending: 'A', dropAhead: true, place: true });
      const ec = open(); for (const e of ec.jsav.entries) if (r.texts[hex(e.hash)] !== undefined) e.text = r.texts[hex(e.hash)];
      const u32 = (x, o) => new DataView(x.buffer, x.byteOffset).getUint32(o, true);
      ec.newCompletion = r.report.headerPct; ec.newLabel = r.report.label; ec.newMenuWord = K.menuWord(G, u32(src.b0, 0x154), r.report).word; ec.newTime = u32(pb0, 0x20);
      // D1: the page stamps the story save it rebuilds with the current time, in both blobs; D2: +0x154 is menuWord's, mirrored
      ok(Math.abs(u32(pb0, 0x20) - Date.now() / 1000) < 600 && u32(pb1, 0x10) === u32(pb0, 0x20) && u32(pb1, 0x18) === u32(pb0, 0x154) && u32(pb0, 0x154) === ec.newMenuWord,
        `the page's save has the current time (${new Date(u32(pb0, 0x20) * 1000).toISOString()}) and the load-menu word ${u32(pb0, 0x154).toString(16)} in both blobs`);
      const eb = C.buildContainer(ec), engine = C.openContainer(eb.b0, eb.b1), pagec = C.openContainer(pb0, pb1);
      const dd = D.diff(D.read(engine), D.read(pagec));
      ok(dd.length === 0, 'flowdiff: the page\'s chapter 2 save has the story fields of the engine\'s own output (' + dd.length + ' differences) ' + dd.slice(0, 5).map(x => x.s).join(' | '));
      ok(engine.jsav.entries.every((e, k) => pagec.jsav.entries[k].text === e.text) && sk.label === r.report.label && Math.abs(sk.pct - r.report.headerPct) < 1e-6, 'every block equal to the engine\'s output; label ' + sk.label + ', story % ' + sk.pct);
      const fields = [...new Set(D.diff(D.read(src), D.read(pagec)).map(x => x.f))];
      ok(fields.every(f => ['label', 'header +0x154', 'header +0x158', 'header time', 'in progress', 'finished', 'content GUIDs', 'completion', 'tokens', 'persistent flag', 'Discovery', 'DiscoveryOrder', 'stat 702d5a0c', 'stat 88b7a27f', 'stat story %', 'stat total %', ...K.PLACED.map(h => 'block ' + h)].includes(f)), 'against the source only story fields and the two player blocks differ: ' + fields.join(', '));
      fs.writeFileSync(path.join(__dirname, 'out-story-skip-0'), pb0); fs.writeFileSync(path.join(__dirname, 'out-story-skip-1'), pb1);
      // place: the chapter 2 preview offers Lucia at the chapter's own spot (ticked), Apply writes it, unticked leaves the player blocks
      // alone, Undo puts them back, and the chapter 3 preview has no such box
      const pl = await b.evaluate(`(() => { ${LOAD} ${MTAB} GIVE = ''; PLACE = true;
        const ped = () => JSON.parse(storyTexts()[StorySkip.PLACED[0]])['$0x7a47cb05']['$0xe528fe31']['$0x4e97df33'], m0 = ped(), go = n => [...document.querySelectorAll('#pane button')].find(x => x.textContent === 'Start of chapter ' + n);
        if (!go(2)) return null;
        go(2).click(); let cb = $('skipbox').querySelector('#placelead'); const shown = !!cb, ticked = shown && cb.checked, said = /Also make Lucia the character you play/.test($('skipbox').innerText) && /The save has \\w+ at x/.test($('skipbox').innerText);
        cb.checked = false; cb.onchange(); const off = StorySkip.PLACED.some(h => h in PREVIEW.r.texts), flagOff = PREVIEW.r.report.place.applied;
        cb = $('skipbox').querySelector('#placelead'); cb.checked = true; cb.onchange(); const on = StorySkip.PLACED.every(h => h in PREVIEW.r.texts);
        [...$('skipbox').querySelectorAll('button')].find(x => x.textContent === 'Apply').click(); const m1 = ped(), msg = $('status').textContent;
        [...document.querySelectorAll('#pane button')].find(x => x.textContent.startsWith('Undo')).click();
        const back = ped() === m0 && STORY.docs.filter(d => d.dirty).length === 0;
        go(3) && go(3).click(); const ch3 = !!PREVIEW && !$('skipbox').querySelector('#placelead'); PREVIEW = null; renderTabs();
        return { shown, ticked, said, off, flagOff, on, m0, m1, msg, back, ch3 }; })()`);
      if (!pl) console.log('skip  place case: this save has no "Start of chapter 2"');
      else ok(pl.shown && pl.ticked && pl.said && !pl.off && !pl.flagOff && pl.on && pl.m1 === 3495461279 && pl.m0 !== pl.m1 && /Lucia is the character you play now/.test(pl.msg) && pl.back && pl.ch3,
        'chapter 2 preview: Lucia at the start spot is offered and ticked, unticked it writes no player block, Apply makes Lucia the ped model (' + pl.m0 + ' -> ' + pl.m1 + '), Undo restores, chapter 3 has no such box: ' + JSON.stringify(pl));
      // Complete on an offered mission, then Undo: the blocks go back to the loaded text
      const cp = await b.evaluate(`(() => { ${LOAD} ${MTAB}
        const btn = [...document.querySelectorAll('#pane tr.offer button')].find(x => !/^an unnamed/.test(x.closest('tr').children[1].firstChild.textContent)), name = btn.closest('tr').children[1].firstChild.textContent; btn.click();
        const hdr = () => JSON.stringify([STORY.c.newLabel, STORY.c.newCompletion, STORY.c.newMenuWord]), h0 = hdr(), rec = PREVIEW.r.report.completionsAdded.length;
        [...$('skipbox').querySelectorAll('button')].find(x => x.textContent === 'Apply').click();
        const st = (${ROWS}.find(r => r[0] === name) || [])[1], n = STORY.docs.filter(d => d.dirty).length, word = STORY.c.newMenuWord;
        [...document.querySelectorAll('#pane button')].find(x => x.textContent.startsWith('Undo')).click();
        return [st, n, STORY.docs.filter(d => d.dirty).length, name, rec, word !== undefined, hdr() === h0]; })()`);
      ok(cp[0] === 'done' && cp[1] > 0 && cp[2] === 0 && (!cp[4] || cp[5]) && cp[6], 'Complete on the first named mission on offer marks it done (a new record sets the load-menu word); Undo restores the loaded blocks and the header fields: ' + cp);
      // the skip's award cash, given to the one with more room: that cash goes up by it (at most the cap), Undo takes it back
      const gc = await b.evaluate(`(() => { ${LOAD} ${MTAB} GIVE = undefined;
        [...document.querySelectorAll('#pane button')].find(x => x.textContent === 'Start of chapter 2').click();
        const cash = PREVIEW.r.report.cash, who = GIVE, e = () => pocketEntries().find(x => x.label === who), v0 = e() ? Number(e().doc.literal(e().n)) : null;
        const shown = /pay \\$[\\d,]+ from the story's own awards/.test($('skipbox').innerText);
        [...$('skipbox').querySelectorAll('button')].find(x => x.textContent === 'Apply').click(); const v1 = e() ? Number(e().doc.literal(e().n)) : null;
        [...document.querySelectorAll('#pane button')].find(x => x.textContent.startsWith('Undo')).click();
        return [cash, who, v0, v1, Number(e() ? e().doc.literal(e().n) : -1), shown, STORY.docs.filter(d => d.dirty).length]; })()`);
      ok(gc[0] > 0 && gc[1] && gc[3] === Math.min(20000, gc[2] + gc[0]) && gc[4] === gc[2] && gc[5] && gc[6] === 0, 'skip to chapter 2 pays the award cash into ' + gc[1] + ' (' + gc.join(', ') + '); Undo takes it back');
      // Go back: the last story step done goes back on offer, the preview says what going back keeps; Undo restores
      const gb = await b.evaluate(`(() => { ${LOAD} ${MTAB}
        const bs = [...document.querySelectorAll('#pane button[data-back]')]; let btn, name;   // the last one a replay from a new game reaches
        for (btn of bs.slice().reverse()) { name = btn.closest('tr').children[1].firstChild.textContent; btn.click(); if (PREVIEW.r) break; }
        const txt = $('skipbox').innerText, back = PREVIEW.r.report.rewind;
        [...$('skipbox').querySelectorAll('button')].find(x => x.textContent === 'Apply').click();
        const st = (${ROWS}.find(r => r[0] === name) || [])[1], n = STORY.docs.filter(d => d.dirty).length;
        [...document.querySelectorAll('#pane button')].find(x => x.textContent.startsWith('Undo')).click();
        return [bs.length, name, back, /Going back/.test(txt) && /not yet loaded in the game/.test(txt), st, n, STORY.docs.filter(d => d.dirty).length]; })()`);
      ok(gb[0] > 0 && gb[2] && gb[3] && gb[4] === 'offer' && gb[5] > 0 && gb[6] === 0, 'Go back to the last story step done puts it on offer again, the preview says what stays; Undo restores: ' + gb);
      // the same, with a completion % edit (Stats_2) after the skip: Undo must refuse rather than drop that edit
      const cu = await b.evaluate(`(() => { ${LOAD} ${MTAB}
        [...document.querySelectorAll('#pane tr.offer button')].find(x => !/^an unnamed/.test(x.closest('tr').children[1].firstChild.textContent)).click();
        [...$('skipbox').querySelectorAll('button')].find(x => x.textContent === 'Apply').click();
        bumpCompletion(1.23); const after = STORY.docs.map(d => d.result()).join('');
        [...document.querySelectorAll('#pane button')].find(x => x.textContent.startsWith('Undo')).click();
        return [STORY.docs.map(d => d.result()).join('') === after, UNDO === null]; })()`);
      ok(cu[0] && cu[1], 'Undo after a later story-block edit refuses and keeps the edit: ' + cu);
      // a chapter 5 preview whose completion reaches 100% before the end says why (records added by hand)
      const c5 = await b.evaluate(`(() => { ${LOAD} ${MTAB} const btn = [...document.querySelectorAll('#pane button')].find(x => x.textContent === 'Start of chapter 5'); if (!btn) return null;
        btn.click(); const R = PREVIEW.r && PREVIEW.r.report, t = $('skipbox').innerText; PREVIEW = null; renderTabs(); return R ? [R.storyPct, /Story completion is 100% before the end/.test(t)] : null; })()`);
      if (c5) ok((c5[0] >= 100) === c5[1], `chapter 5 preview: completion ${c5[0]}%, the 100%-before-the-end note ${c5[1] ? 'shown' : 'not shown'}`);
      await b.evaluate(LOAD + ' 1');   // fresh state for the rest
    }
    await b.evaluate('setExpert(true); 1');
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
    const cash = await b.evaluate(`(() => { const c = pocketEntries(); if (!c.length) return 'no cash';
      const w = c.find(e => e.label === 'jason'); if (!w) return 'no wallet'; const old = w.doc.literal(w.n); setCash(w, String(BigInt(old) + 10000n));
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
    // larp, VODKA: a folder opened above saves is cut down to saves/..., VODKA's saves-backup-* beside it is left out, a folder below
    // saves stays, and the way back names the place
    const larp = await b.evaluate(`(() => { const m = rootAtSaves(new Map([['7952987A/settings.ini', 1], ['7952987A/saves/u/g/A~0123456789abcdef/v1/0', 2], ['7952987A/temp/x', 3], ['7952987A/saves-backup-v1-1/saves/u/g/A~0123456789abcdef/v1/0', 4]])),
      d = new Map([['g/A~0123456789abcdef/v1/0', 1]]); return [[...m.keys()].join(), rootAtSaves(d) === d, unzipInto(), $('steps').textContent]; })()`);
    ok(larp[0] === 'saves/u/g/A~0123456789abcdef/v1/0' && larp[1] && larp[2].includes('Larp\\data\\7952987A') && larp[2].includes('vodka.exe') && /larp, VODKA: with the game closed, unzip/.test(larp[3]),
      'larp, VODKA: an opened folder is rooted at saves, backups left out, and the way back is to unzip into ' + larp[2]);
    // a PlayStation save image (Sony PFS, magic 20130315 at +8) is named as one, not as a damaged save
    const pfs = new Uint8Array(0x200); pfs[0] = 2; pfs.set([0x0b, 0x2a, 0x33, 0x01], 8);
    let pfsErr = ''; try { C.openContainer(pfs, null); } catch (e) { pfsErr = e.message; }
    ok(/encrypted PlayStation save image/.test(pfsErr), 'a PlayStation save image is named: ' + pfsErr);
    const want = await b.evaluate('Object.fromEntries(STORY.docs.map((d, k) => [k, d.dirty ? d.result() : null]).filter(x => x[1]))');
    ok(Object.keys(want).length >= 3, 'blocks changed: ' + Object.keys(want).join(','));
    for (const t of Object.values(want)) JSON.parse(t);
    const out = await b.evaluate(`(async () => { const { out } = await buildOutputs(); const r = {};
      for (const [k, v] of out) if (k === STORY.dir + '/0' || k === STORY.dir + '/1') { let s = ''; for (const x of v) s += String.fromCharCode(x); r[k] = btoa(s); } return r; })()`);
    const k0 = Object.keys(out).find(k => k.endsWith('/0')), k1 = Object.keys(out).find(k => k.endsWith('/1'));
    const b0 = Buffer.from(out[k0], 'base64'), b1 = Buffer.from(out[k1], 'base64'), c = C.openContainer(new Uint8Array(b0), new Uint8Array(b1));
    ok(Object.entries(want).every(([k, t]) => c.jsav.entries[k].text === t), 'rebuilt story decodes to the edited blocks');
    fs.writeFileSync(path.join(__dirname, 'out-story-0'), b0); fs.writeFileSync(path.join(__dirname, 'out-story-1'), b1);
    for (const [k, t] of Object.entries(want)) console.log('     block', k, t.length, 'chars');
    // build check: these saves are build 1.0.2.1's; a changed document version is named, and the review then needs a tick
    const bc = await b.evaluate(`(() => { const quiet = BUILDWARN.length === 0 && $('buildwarn').hidden; STORY.c.jsav.ver++; const w = checkBuild(); STORY.c.jsav.ver--;
      BUILDWARN = ['test']; renderReview(); const locked = [...$('review').querySelectorAll('button.primary')].every(x => x.disabled); BUILDWARN = []; $('review').hidden = true;
      return [quiet, w.join(';'), locked]; })()`);
    ok(bc[0] && /document version 4/.test(bc[1]) && bc[2], 'build check: quiet on these saves, names a changed version, locks the download: ' + bc[1]);
    // what will change: every dirty block is listed; two leaf edits in one block undo one at a time
    const rv = await b.evaluate(`(() => {
      const g = changeGroups(), text = g.flatMap(x => x.lines.map(l => l.text)).join('|'), dirty = STORY.docs.filter(d => d.dirty).length;
      const k = STORY.docs.findIndex(d => !d.dirty && (d.orig.match(/:-?\\d+[,}]/g) || []).length >= 2), d = STORY.docs[k], leaves = [];
      const walk = n => { if (n.t === 'o') n.vals.forEach(walk); else if (n.t === 'a') n.items.forEach(walk); else if (/^-?\\d+$/.test(d.original(n))) leaves.push(n); };
      walk(d.root); d.set(leaves[0], '7'); d.set(leaves[1], '8');
      const mine = changeGroups().find(x => x.who === 'Story save').lines.filter(l => l.text.includes('→ 7') || l.text.includes('→ 8') || (l.sub || []).some(s => /→ [78]$/.test(s.text)));
      const flat = mine.flatMap(l => l.sub || [l]), u = flat.find(l => /→ 7$/.test(l.text));
      u.undo(); const left = [d.edits.size, d.result().includes(':8') || /:\\s*8\\b/.test(d.result())]; d.reset();
      renderReview(); const shown = !$('review').hidden && $('review').querySelectorAll('li').length; $('review').hidden = true;
      return [g.length, dirty, text.length, flat.length, left, shown]; })()`);
    ok(rv[0] >= 1 && rv[2] > 0 && rv[3] === 2 && rv[4][0] === 1 && rv[4][1] && rv[5] > 0, 'review lists the changes, and one leaf undo keeps the other: ' + JSON.stringify(rv));
    // backup: a folder load is zipped from FILES, which edits never touch
    ok(await b.evaluate(`(async () => { const z = await SaveCore.readZip(new Uint8Array(await SaveCore.writeZip(FILES).arrayBuffer()));
      return z.size === FILES.size && [...FILES].every(([p, v]) => z.has(p) && z.get(p).length === v.length && z.get(p).every((x, i) => x === v[i]) && __F[p] !== undefined); })()`),
      'backup zip holds the files exactly as opened');
    // write back: files go over the same paths, are read back; a missing path writes nothing; a bad read-back is reported
    const wb = await b.evaluate(`(async () => {
      const store = new Map([['saves/a/0', new Uint8Array([1])], ['saves/a/1', new Uint8Array([2])]]);
      const fake = (p, spoil) => ({ createWritable: async () => ({ write: async x => { store.set(p, spoil ? x.map(v => v ^ 1) : x.slice()); }, close: async () => {} }),
        getFile: async () => new Blob([store.get(p)]) });
      const hs = new Map([['saves/a/0', fake('saves/a/0')], ['saves/a/1', fake('saves/a/1', true)]]);
      const r = await writeOutputs(hs, new Map([['saves/a/0', new Uint8Array([9, 9])], ['saves/a/1', new Uint8Array([5])]]));
      let refused = false; try { await writeOutputs(hs, new Map([['saves/a/0', new Uint8Array([3])], ['saves/b/0', new Uint8Array([4])]])); } catch (e) { refused = /not in the opened folder/.test(e.message); }
      return [r.map(x => x[1]).join(), [...store.get('saves/a/0')].join(), refused]; })()`);
    ok(wb[0] === 'true,false' && wb[1] === '9,9' && wb[2], 'write back: written and read back, a bad read-back reported, a missing path writes nothing: ' + JSON.stringify(wb));
    // backup before a write back: the real "Write into the folder" button over a folder kept in memory. A test can't click the
    // browser's save dialog, so showSaveFilePicker is a stand-in: cancel, full (the disk), spoil (reads back different) or ok.
    await b.evaluate(`window.__wb = async (mode, steps) => {
      const real = { pick: window.showSaveFilePicker, err: console.error, url: URL.createObjectURL, click: HTMLAnchorElement.prototype.click };
      const blobs = [], errs = [], t = { mode, asked: 0, inClick: true, picked: null, writes: 0, tries: 0, done: [], names: [] };
      const store = async x => new Uint8Array(await new Blob([x]).arrayBuffer());
      try {
        console.error = e => errs.push(e.message); HTMLAnchorElement.prototype.click = function () { t.names.push(this.download); };
        URL.createObjectURL = x => { blobs.push(x); return 'blob:test'; };
        let clicking = false;
        window.showSaveFilePicker = async o => { t.asked++; t.inClick = t.inClick && clicking; t.name = o.suggestedName;
          if (t.mode === 'cancel') throw new DOMException('The user aborted a request.', 'AbortError');
          if (t.during) t.during();
          let data = new Uint8Array(0);
          return { createWritable: async () => { let buf; return { write: async x => { if (t.mode === 'full') throw new DOMException('disk full', 'QuotaExceededError'); buf = await store(x); }, close: async () => { data = t.picked = buf; if (t.saving) t.saving(); } }; },
            getFile: async () => new Blob([t.mode === 'spoil' ? data.map((x, i) => i === 40 ? x ^ 1 : x) : data]) }; };
        t.open = () => { ${LOAD} t.disk = new Map([...FILES].map(([p, v]) => [p, v.slice()])); t.opened = new Map([...FILES].map(([p, v]) => [p, v.slice()]));
          const disk = t.disk; t.handle = p => ({ kind: 'file', createWritable: async () => { let buf; const n = ++t.tries, bad = how => { if (t.fail === how + n) throw new DOMException('disk full', 'QuotaExceededError'); };
              return { write: async x => { bad('write'); buf = await store(x); }, close: async () => { bad('close'); t.writes++; disk.set(p, t.fail === 'spoil' + n ? buf.map((x, i) => i === 40 ? x ^ 1 : x) : buf); t.done.push(p); if (t.writing) t.writing(); } }; }, getFile: async () => new Blob([disk.get(p)]) }); HANDLES = new Map([...disk.keys()].map(p => [p, t.handle(p)])); };
        // the same save opened through the real "Open saves folder to write back": the folder at.split('/')[0], with the save's files below at
        t.pick = async (at, only = '') => { t.leaf = null; t.open(); const top = { dirs: new Map(), files: new Map() }, name = at.split('/')[0], pick = window.showDirectoryPicker;
          for (const p of t.disk.keys()) { const own = p.replace(/^saves\\//, ''); if (!own.startsWith(only)) { t.opened.delete(p); continue; } let d = top; const way = [...at.split('/').slice(1), ...own.slice(only.length).split('/')], f = way.pop();
            for (const x of way) { if (!d.dirs.has(x)) d.dirs.set(x, { dirs: new Map(), files: new Map() }); d = d.dirs.get(x); } d.files.set(f, t.handle(p)); }
          const dir = d => ({ kind: 'directory', entries: async function* () { for (const [n, x] of d.dirs) yield [n, dir(x)]; yield* d.files; } });
          const open = async (top, f) => { window.showDirectoryPicker = async () => Object.assign(dir(top), { name }); try { await f(); } finally { window.showDirectoryPicker = pick; } };
          t.again = async empty => { await open(empty ? { dirs: new Map(), files: new Map() } : top, guard(fromFolderRW)); return $('status').textContent; };   // the same folder as it is now, or a wrong one
          await open(top, fromFolderRW); };
        t.edit = v => { for (const d of STORY.docs) { if (d.dirty && !t.leaf) continue; if (t.leaf && t.leaf[0] !== d) continue; let hit = t.leaf && t.leaf[1];
            const walk = n => { if (hit) return; if (n.t === 'o') n.vals.forEach(walk); else if (n.t === 'a') n.items.forEach(walk); else if (/^\\d+$/.test(d.original(n))) hit = n; };
            walk(d.root); if (hit) { t.leaf = [d, hit]; d.set(hit, String(v)); return; } } };
        t.press = async text => { renderReview(); const x = [...$('review').querySelectorAll('button')].find(x => x.textContent === text); clicking = true; x.click(); clicking = false;
          for (let i = 0; i < 1200; i++) { await new Promise(r => setTimeout(r, 25)); if (!$('review').inert && !/^(Reading|Rebuilding)/.test($('status').textContent)) break; } await new Promise(r => setTimeout(r, 50)); return $('status').textContent; };
        t.write = () => t.press('Write into the folder');
        t.same = (a, b) => a.size === b.size && [...a].every(([p, v]) => b.has(p) && b.get(p).length === v.length && v.every((x, i) => x === b.get(p)[i]));
        t.zipIsOpened = async z => !!z && t.same(await SaveCore.readZip(z), t.opened);
        t.lastDownload = async () => blobs.length ? new Uint8Array(await blobs[blobs.length - 1].arrayBuffer()) : null;
        t.blobs = blobs; t.errs = errs; t.open(); t.edit(7);
        return await steps(t);
      } catch (e) { return ['test stopped: ' + e.message]; }
      finally { window.showSaveFilePicker = real.pick; console.error = real.err; URL.createObjectURL = real.url; HTMLAnchorElement.prototype.click = real.click; }
    }; 1`);
    for (const [mode, what] of [['cancel', 'backup dialog cancelled'], ['full', 'backup fails, the disk is full'], ['spoil', 'backup reads back different']]) {
      const r = await b.evaluate(`__wb('${mode}', async t => { const s = await t.write(); return [t.same(t.disk, t.opened), t.writes, t.asked, s, STORY.docs.some(d => d.dirty) && !$('review').hidden && !$('review').inert]; })`);
      ok(r[0] === true && r[1] === 0 && r[2] === 1 && /nothing was written/.test(r[3]) && r[4], `write back, ${what}: the folder's files are untouched and the edits are still there: ` + JSON.stringify(r));
    }
    const kept = await b.evaluate(`__wb('ok', async t => { const s = await t.write(), changed = !t.same(t.disk, t.opened), first = await t.zipIsOpened(t.picked);
      t.blobs.length = 0; $('bk').click(); const again = await t.zipIsOpened(await t.lastDownload()), n = t.asked, w = t.writes;
      t.edit(9); await t.write(); const second = [t.asked - n, t.writes - w]; t.leaf = null; t.open(); t.edit(7); await t.write();
      return { s, changed, asked: n, inClick: t.inClick, name: t.name, first, again, second, afterOpen: t.asked - n }; })`);
    ok(kept.changed && kept.asked === 1 && kept.inClick && /ORIGINAL backup/.test(kept.name) && kept.first, 'write back: the dialog opens in the click, and the zip saved there is the save as opened: ' + JSON.stringify(kept));
    ok(kept.again === true, '"Back up original" after a write back downloads the save as opened');
    ok(kept.second && kept.second[0] === 0 && kept.second[1] > 0 && kept.afterOpen === 1, 'a second write back keeps the first backup and does not ask again; a save opened after it asks again');
    const dl = await b.evaluate(`__wb('cancel', async t => { await t.press('Download edited save'); const names = t.names.join('|'); renderReview(); const note = $('review').querySelector('.note').textContent; await t.write(); return [names, note, t.asked, t.writes]; })`);
    ok(/ORIGINAL backup.*edited/.test(dl[0]) && /check that you have the zip/.test(dl[1]) && dl[2] === 1 && dl[3] === 0, 'a download first, then a write back: it still asks for the backup: ' + JSON.stringify(dl));
    const swap = await b.evaluate(`__wb('ok', async t => { const first = t.disk; t.during = () => { t.during = null; t.open(); }; const s = await t.write(); return [t.same(first, t.opened), t.writes, s]; })`);
    ok(swap[0] === true && swap[1] === 0 && /another save was opened/.test(swap[2]), 'another save opened while the backup is made: nothing is written: ' + JSON.stringify(swap));
    for (const [when, what] of [['saving', 'while the backup is saved'], ['rebuilding', 'while the page rebuilds']]) {
      const r = await b.evaluate(`__wb('ok', async t => { const first = t.disk; let n = 0; const swap = () => { if (!n++) t.open(); };
        const seen = new MutationObserver(() => { if (/^Rebuilding/.test($('status').textContent)) swap(); });
        if ('${when}' === 'saving') t.saving = swap; else seen.observe($('status'), { childList: true, characterData: true, subtree: true });
        const s = await t.write(); seen.disconnect(); return [t.same(first, t.opened), t.writes, s, KEPT, n > 0]; })`);
      ok(r[0] === true && r[1] === 0 && /another save was opened/.test(r[2]) && r[3] === false && r[4], `another save opened ${what}: nothing is written, and the new save has no backup yet: ` + JSON.stringify(r));
    }
    const late = await b.evaluate(`__wb('ok', async t => { let n = 0; t.writing = () => { if (!n++) t.open(); }; const s = await t.write(); return [t.same(FILES, t.opened), n > 0, s]; })`);
    ok(late[0] === true && late[1] && /^Done/.test(late[2]), 'another save opened while the folder is written: the page holds the new save as it was opened: ' + JSON.stringify(late));
    // a write that fails: the page says what was replaced, and where the backup goes back in, whatever folder was opened
    const failed = (fail, at, more = '', only = '') => b.evaluate(`__wb('ok', async t => { await t.pick('${at}', '${only}'); t.edit(7); t.fail = '${fail}'; ${more}
      const disk = t.disk, opened = t.opened, s = await t.write(), zip = await SaveCore.readZip(t.picked);
      return { s, done: t.done.map(p => p.replace(/^saves\\//, '')), tries: t.tries, writes: t.writes, same: t.same(disk, opened), zip: [...zip.keys()][0], zipped: zip.size === opened.size }; })`);
    const wayBack = place => `The save may not load like this. Close the game, unzip the ORIGINAL backup zip into ${place}, and let it replace the files.`, live = /Larp|LOCALAPPDATA|vodka/i;
    const own = await b.evaluate(`__wb('ok', async t => STORY.dir.replace(/^saves\\//, '').split('/')[0])`);
    for (const [at, place, what, zip, only] of [['saves', 'the folder that holds the saves folder you opened', 'saves itself', 'saves/'], ['7952987A/saves', 'the 7952987A folder you opened', 'the folder above saves', 'saves/'],
      ['data/7952987A/saves', '7952987A, inside the data folder you opened', 'two folders above saves', 'saves/'], ['saves-backup-v1-9/saves', 'the saves-backup-v1-9 folder you opened', 'a backup folder', 'saves/'],
      ['00007952987a', 'the folder that holds the 00007952987a folder you opened', 'a folder below saves', '00007952987a/'], [own, `the folder that holds the ${own} folder you opened`, 'one container', own + '/', own + '/']]) {
      const half = await failed('write2', at, '', only);
      ok(half.tries === 2 && half.writes === 1 && half.zipped && half.zip.startsWith(zip) && /the write stopped partway \(disk full\)\. Already replaced: /.test(half.s) && half.s.includes(`${half.done[0].slice((only || '').length)}. ${wayBack(place)}`)
        && !/Maybe|Reads back/.test(half.s) && !live.test(half.s), `write back stops at the second file, opened ${what}: the replaced file and the way back are named: ` + JSON.stringify(half));
      const bad = await failed('spoil1', at, '', only);
      ok(/not every file reads back as it was written\. .*Reads back different: \S+\/0\. The save/.test(bad.s) && bad.s.includes(wayBack(place)) && !live.test(bad.s), `write back reads back different, opened ${what}: the way back is named: ` + JSON.stringify(bad.s));
    }
    const none = await failed('write1', 'saves');
    ok(none.writes === 0 && none.same && /nothing was written \(disk full\)$/.test(none.s), 'write back fails at the first file: nothing was written: ' + JSON.stringify(none.s));
    const closing = await failed('close1', 'saves');
    ok(!/nothing was written|Already replaced/.test(closing.s) && /Maybe replaced: saves\/.*\/0\. The save may not load/.test(closing.s), 'write back fails while the first file is closed: it may be replaced: ' + JSON.stringify(closing.s));
    const other2 = await failed('write2', 'saves', 'let n = 0; t.writing = () => { if (!n++) t.open(); };');
    ok(/stopped partway/.test(other2.s) && other2.s.includes(wayBack('the folder that holds the saves folder you opened')), 'another save opened before the write stops: the way back is still for the first one: ' + JSON.stringify(other2.s));
    // after a failed write: a retry that fails keeps the way back, and one that works leaves no half-new container, undone changes included
    for (const first of ['write2', 'spoil1']) {
      const again = await b.evaluate(`__wb('ok', async t => { await t.pick('saves'); t.edit(7); t.fail = '${first}'; await t.write(); const hit = t.done[0]; t.fail = 'write' + (t.tries + 1); const s = await t.write(), n = t.asked; t.fail = ''; const end = await t.write();
        const own = STORY.dir, c = SaveCore.openContainer(t.disk.get(own + '/0'), t.disk.get(own + '/1')); return { s, hit, n, end, good: c.jsav.entries.some((e, i) => e.text !== STORY.docs[i].orig), torn: TORN.size }; })`);
      ok(/nothing more was written \(disk full\)\. Already replaced|nothing more was written \(disk full\)\. .*Reads back different/.test(again.s) && again.s.includes(again.hit) && again.s.includes(wayBack('the folder that holds the saves folder you opened')) && again.n === 1
        && /^Done/.test(again.end) && again.good && again.torn === 0, `write back failed (${first}), and the next try fails at its first file: the way back is still there, and a third try puts it right: ` + JSON.stringify(again));
    }
    // the folder opened again after a write that stopped partway: it doesn't load, and the page keeps the save it had
    const reopen = await b.evaluate(`__wb('ok', async t => { await t.pick('saves'); t.edit(7); t.fail = 'write2'; await t.write(); t.fail = '';
      const box = $('review').textContent, bar = $('dlmsg').textContent, torn = await t.again(), wrong = await t.again(true), kept = STORY.docs.some(d => d.dirty) && TORN.size === 1;
      t.blobs.length = 0; $('bk').click(); const orig = await t.zipIsOpened(await t.lastDownload()), end = await t.write(), good = await t.again();
      return { box: /The last write into the folder failed/.test(box) && !/first asks where/.test(box), bar, torn, wrong, kept, orig, asked: t.asked, end, good, left: TORN.size, bar2: $('dlmsg').textContent }; })`);
    ok(reopen.box && /last write into the folder failed/.test(reopen.bar), 'a failed write: the review and the bar say so right away: ' + JSON.stringify(reopen.bar));
    for (const [s, why] of [[reopen.torn, /does not match/], [reopen.wrong, /no save containers found/]]) ok(why.test(s) && /still open on this page/.test(s) && s.includes(wayBack('the folder that holds the saves folder you opened')),
      'a failed write, then a folder that does not load: the way back is named again: ' + JSON.stringify(s));
    ok(reopen.kept && reopen.orig && reopen.asked === 1 && /^Done/.test(reopen.end) && /^Loaded/.test(reopen.good) && reopen.left === 0 && reopen.bar2 === 'no changes yet',
      'the edits and the original are still there, a new write puts the folder right, and it loads: ' + JSON.stringify(reopen));
    const undone = await b.evaluate(`__wb('ok', async t => { await t.pick('saves'); t.edit(7); t.fail = 'write2'; await t.write(); const broken = !t.same(t.disk, t.opened); t.fail = '';
      STORY.docs.forEach(d => d.dirty && d.reset()); renderReview(); const note = $('review').textContent, can = !$('dl').disabled && !$('review').hidden, s = await t.write(); return { broken, can, note: /The last write into the folder failed/.test(note), dl: /Download edited save/.test(note), s, same: t.same(t.disk, t.opened), after: $('dl').disabled }; })`);
    ok(undone.broken && undone.can && undone.note && !undone.dl && /^Done: the save .*Also put back: /.test(undone.s) && undone.same && undone.after, 'a failed write, then every change undone: a write puts the opened files back: ' + JSON.stringify(undone));
    const two = await b.evaluate(`__wb('ok', async t => { await t.pick('saves'); const o = CONTS.find(r => r !== STORY && r.docs && r.c.kind === 'settings'); if (!o) return null; t.edit(7);
      const d = o.docs[0]; let hit; const walk = n => { if (hit) return; if (n.t === 'o') n.vals.forEach(walk); else if (n.t === 'a') n.items.forEach(walk); else if (n.t === 'b') hit = n; }; walk(d.root); d.set(hit, d.literal(hit) === 'true' ? 'false' : 'true');
      t.fail = 'write2'; await t.write(); const p = t.done[0], r = CONTS.find(r => p.startsWith(r.dir + '/')); r.docs.forEach(d => d.dirty && d.reset()); t.fail = ''; const s = await t.write();
      const changed = [...t.disk].filter(([p, v]) => !(v.length === t.opened.get(p).length && v.every((x, i) => x === t.opened.get(p)[i]))).map(x => x[0]), other = r === o ? STORY : o; return { p, s, changed, want: [other.dir + '/0', other.dir + '/1'] }; })`);
    if (!two) console.log('skip  a failed write over two containers: no settings');
    else ok(/^Done/.test(two.s) && two.s.includes(`Also put back: ${two.p}.`) && two.changed.length && two.changed.every(p => two.want.includes(p)), 'a failed write, one of two changes undone, then a good write: the undone one is whole again: ' + JSON.stringify(two));
    // cars on two story saves: a copy of the story save is added under another name. Every changed save gets its car checksums,
    // not only the one on screen
    const cars = await b.evaluate(`(async () => { try {
      const run = async both => { ${LOAD} const at = STORY.dir, more = new Map(FILES); for (const f of ['0', '1', 'manifest']) if (FILES.has(at + '/' + f)) more.set(at.replace(/[^/~]+(?=~)/, 'SARC0099') + '/' + f, FILES.get(at + '/' + f));
        load(more); const A = CONTS.find(r => r.name.startsWith('SARC0099')), B = CONTS.find(r => r.dir === at);
        const show = r => { if (STORY !== r) [...$('conts').querySelectorAll('button')].filter(x => x.textContent === 'Edit this save instead')[CONTS.filter(x => x.c.kind === 'story' && x !== STORY).indexOf(r)].click(); if (STORY !== r) throw new Error('could not switch the save on screen'); };
        const car = r => { show(r); const k = blockIndex('Vehicles'), d = r.docs[k], it = get(blockRoot(d, k).node, '$0x74b31be3').items.find(x => get(get(x, '$0x08ccb621'), '$data')); if (!it) return false;
          const n = get(get(it, '$0x08ccb621'), '$data').items[64]; d.set(n, String((+d.literal(n) + 1) & 255)); return true; };
        if (!car(A)) return 'no vehicles'; show(B); if (both) car(B);
        const { out, changed } = await buildOutputs(), good = r => { const c = SaveCore.openContainer(out.get(r.dir + '/0'), out.get(r.dir + '/1')), e = c.jsav.entries.find(e => nameOf(hx(e.hash)) === 'Vehicles'), d = new Doc(e.text, () => {});
          const byts = []; const walk = n => { if (n.t === 'o') { if (get(n, '$0x5405a4f4') && get(n, '$0x08ccb621')) byts.push(n); else n.vals.forEach(walk); } else if (n.t === 'a') n.items.forEach(walk); }; walk(d.root);
          return byts.length > 0 && byts.every(n => { const data = get(get(n, '$0x08ccb621'), '$data'); return d.literal(get(n, '$0x5405a4f4')) === String(SaveCore.crc32(Uint8Array.from(data ? data.items.map(x => +d.literal(x)) : []))); }); };
        return [changed.length, good(A), good(B), STORY === B]; };
      return [await run(false), await run(true)]; } catch (e) { return ['test stopped: ' + e.message, '']; } })()`);
    if (cars[0] === 'no vehicles') console.log('skip  cars on two story saves: no vehicles');
    else {
      ok(cars[0].join() === '1,true,true,true', 'a car changed on save A while save B is on screen gets the right checksum (saves changed, A right, B right, B on screen): ' + cars[0]);
      ok(cars[1] && cars[1].join() === '2,true,true,true', 'cars changed on both saves: both checksums are right: ' + cars[1]);
    }
    // quick changes on a freshly loaded save: each recipe's button, then the rebuilt save for gamecheck (test/out-story-recipe-*)
    const rc = await b.evaluate(`(async () => { load(new Map(Object.entries(__F).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))]))); TAB = 0; renderTabs();
      const ids = [...document.querySelectorAll('#pane .quick button[data-recipe]')].map(x => x.dataset.recipe), msgs = {};
      for (const id of ids) { document.querySelector('#pane .quick button[data-recipe=' + id + ']').click(); msgs[id] = $('status').textContent; }
      const cash = pocketEntries().map(e => e.label + '=' + e.doc.literal(e.n)), cs = collectibleSets(), left = [...cs.sets.values()].flat().filter(x => cs.doc.literal(x.flag) === '0').length;
      const { out } = await buildOutputs(), r = {}; for (const f of ['0', '1']) { let s = ''; for (const x of out.get(STORY.dir + '/' + f)) s += String.fromCharCode(x); r[f] = btoa(s); }
      return { ids, msgs, cash, left, r }; })()`);
    ok(rc.ids.includes('money') && rc.ids.includes('collect') && rc.ids.includes('unlock') && rc.left === 0 && rc.cash.every(x => /=20000$/.test(x)) && Object.values(rc.msgs).every(m => !/: (this save|Could)/.test(m) || /no cash/.test(m)),
      'quick changes: max money and all collectibles applied (' + rc.cash.join(', ') + '; ' + Object.values(rc.msgs).join(' | ') + ')');
    for (const f of ['0', '1']) fs.writeFileSync(path.join(__dirname, 'out-story-recipe-' + f), Buffer.from(rc.r[f], 'base64'));
    // presets: the story part is the Missions tab's own skip (its preview, Apply and Undo); the quick changes run inside that Undo
    const HDR = 'JSON.stringify([STORY.c.newLabel, STORY.c.newCompletion, STORY.c.newMenuWord])';
    const SKIPB = "Object.values(StorySkip.BLOCK).filter(h => h !== StorySkip.BLOCK.stats).map(h => storyTexts()[h]).join('|')";
    const OUT = "(async () => { const { out } = await buildOutputs(), r = {}; for (const f of ['0', '1']) { let s = ''; for (const x of out.get(STORY.dir + '/' + f)) s += String.fromCharCode(x); r[f] = btoa(s); } return r; })()";
    const WHERE = "[...document.querySelectorAll('#pane .leaf')].map(x => x.textContent)";
    const PICK = (at, money) => `const q = document.querySelectorAll('#pane .quick')[1], sel = q.querySelector('select'), cb = q.querySelector('input[type=checkbox]');   // at, money: page expressions
      sel.value = ${at}; sel.onchange(); cb.checked = ${money}; cb.onchange(); q.querySelector('button[data-preset=chapter]').click();`;
    const maxed = (cash, msg) => cash.length ? cash.every(x => x === '20000') && !/Not applied/.test(msg) : /Not applied: max money \(this save has no cash items yet/.test(msg);
    await b.evaluate('setExpert(false); 1');
    const viaTab = await b.evaluate(`(() => { ${LOAD} ${MTAB} GIVE = ''; const btn = [...document.querySelectorAll('#pane button')].find(x => x.textContent === 'End of story'); if (!btn) return null;
      btn.click(); [...$('skipbox').querySelectorAll('button')].find(x => x.textContent === 'Apply').click(); return [${SKIPB}, ${HDR}]; })()`);
    if (!viaTab) console.log('skip  preset story complete: this save has no "End of story" (the story is complete)');
    else {
      const pe = await b.evaluate(`(async () => { ${LOAD} TAB = 0; renderTabs(); GIVE = ''; const h0 = ${HDR};
        document.querySelector('#pane .quick button[data-preset=end]').click();
        const txt = $('skipbox').innerText, tab = document.querySelector('#tabs .sel').textContent;
        [...$('skipbox').querySelectorAll('button')].find(x => x.textContent === 'Apply').click();
        const msg = $('status').textContent, cash = pocketEntries().map(e => e.doc.literal(e.n)), cs = collectibleSets(), left = [...cs.sets.values()].flat().filter(x => cs.doc.literal(x.flag) === '0').length;
        const got = [${SKIPB}, ${HDR}], where = ${WHERE}.find(x => x.startsWith('Where')), r = await ${OUT};
        renderReview(); const lis = [...$('review').querySelectorAll('li')], li = lis.find(x => x.textContent.startsWith('Story: Skip to the end of the story, then max money and all collectibles'));
        const solo = lis.filter(x => /^Money: /.test(x.textContent)).map(x => !!x.querySelector('button'));   // the money lines undo with the preset only
        if (li) li.querySelector('button').click();
        return { txt, tab, msg, cash, left, got, where, r, solo, listed: !!li, dirty: STORY.docs.filter(d => d.dirty).length, back: ${HDR} === h0 }; })()`);
      ok(pe.tab === 'Missions' && /Then, on Apply: max money and all collectibles/.test(pe.txt) && /as a whole is not checked in game yet/.test(pe.txt) && /35 categories/.test(pe.txt) && /does not give/.test(pe.txt),
        'preset story complete: the Missions tab\'s preview, saying what else it does, what is not checked in game, that it is not 100%, and what a skip does not give');
      ok(pe.got[0] === viaTab[0] && pe.got[1] === viaTab[1] && /story is complete/.test(pe.where), 'preset story complete: the story blocks and header equal Missions › End of story ' + pe.got[1]);
      ok(pe.left === 0 && maxed(pe.cash, pe.msg) && /^Done: Skip to the end of the story, then max money and all collectibles\..*all collectibles: /.test(pe.msg), 'preset story complete: max money and all collectibles too: ' + pe.msg);
      ok(pe.listed && (!pe.cash.length || pe.solo.length > 0) && !pe.solo.includes(true) && pe.dirty === 0 && pe.back,
        'preset story complete: one "Story:" line with an undo in the list before download (its money lines have none), and that undo restores every block and the header');
      for (const f of ['0', '1']) fs.writeFileSync(path.join(__dirname, 'out-story-preset-' + f), Buffer.from(pe.r[f], 'base64'));
    }
    // the chapter starts: each equals storyskip's own 'chapter N' (chapter 3 with max money, whose Stats_2 also holds the cash copies)
    const pc = await b.evaluate(`(async () => { const res = [];
      for (const n of ['2', '3', '4', '5']) { ${LOAD} TAB = 0; renderTabs(); GIVE = ''; const money = n === '3', h0 = ${HDR};
        let want; try { want = StorySkip.skip(skipG(), storyTexts(), 'chapter ' + n, { ending: ENDING, dropAhead: DROP, place: PLACE }); } catch (e) { res.push({ n, skip: e.message }); continue; }
        ${PICK('n', 'money')}
        const box = $('skipbox'), apply = [...box.querySelectorAll('button')].find(x => x.textContent === 'Apply');
        if (!apply) { res.push({ n, refused: box.innerText.slice(0, 200) }); continue; }
        const note = /not checked in game yet as one save/.test(box.innerText), ask = /Add it to/.test(box.innerText); apply.click();
        const t = storyTexts(), same = Object.entries(want.texts).every(([h, x]) => (money && h === StorySkip.BLOCK.stats) || t[h] === x);
        const where = ${WHERE}.find(x => x.startsWith('Where')), cash = pocketEntries().map(e => e.doc.literal(e.n)), msg = $('status').textContent;
        const r = money ? await ${OUT} : null, label = STORY.c.newLabel === want.report.label;
        [...document.querySelectorAll('#pane button')].find(x => x.textContent.startsWith('Undo')).click();
        res.push({ n, money, note, ask, same, label, where, cash, msg, r, dirty: STORY.docs.filter(d => d.dirty).length, back: ${HDR} === h0 });
      }
      PRESET = { at: '2', money: false }; return res; })()`);
    for (const c of pc) {
      if (c.skip) { console.log(`skip  preset start of chapter ${c.n}: the engine refuses on this save (${c.skip})`); continue; }
      if (c.refused) { ok(false, `preset start of chapter ${c.n}: refused: ${c.refused}`); continue; }
      ok(c.same && c.label && new RegExp('Chapter ' + c.n).test(c.where) && c.note === c.money && (!c.money || (maxed(c.cash, c.msg) && !c.ask)) && c.dirty === 0 && c.back,
        `preset start of chapter ${c.n}${c.money ? ' + max money' : ''}: the story blocks equal storyskip's own 'chapter ${c.n}' (${c.where})${c.money ? '; the award cash is not asked for' : ''}; Undo restores`);
      if (c.r) for (const f of ['0', '1']) fs.writeFileSync(path.join(__dirname, 'out-story-preset-ch-' + f), Buffer.from(c.r[f], 'base64'));
    }
    // right after the prologue, on a save past it: refused, nothing changed; the rest of the preset applies on its own and the status says what did not
    const pr = await b.evaluate(`(() => { ${LOAD} TAB = 0; renderTabs(); ${PICK("'prologue'", 'true')}
      const box = $('skipbox'), txt = box.innerText, btns = [...box.querySelectorAll('button')].map(x => x.textContent), d0 = STORY.docs.filter(d => d.dirty).length;
      const rest = [...box.querySelectorAll('button')].find(x => x.textContent === 'Apply max money only'); if (rest) rest.click();
      const msg = $('status').textContent, cash = pocketEntries().map(e => e.doc.literal(e.n)); PRESET = { at: '2', money: false };
      return { txt, btns, d0, msg, cash }; })()`);
    ok(/past the prologue already/.test(pr.txt) && /made during the prologue/.test(pr.txt) && !pr.btns.includes('Apply') && pr.btns.includes('Apply max money only') && pr.d0 === 0
      && /Not applied: the story skip \(the story is past the prologue already\)/.test(pr.msg) && (pr.cash.length ? pr.cash.every(x => x === '20000') : /max money \(this save has no cash/.test(pr.msg)),
      'preset right after the prologue on a save past it: refused, nothing changed; "Apply max money only" applies the rest and says what did not apply: ' + pr.msg);
    // right after the prologue, from a save made during it (the third folder)
    if (!proRoot) console.log('skip  preset right after the prologue: no save made during the prologue given (third argument)');
    else {
      const pp = await b.evaluate(`(async () => { window.__P = ${JSON.stringify(filesOf(proRoot))}; load(new Map(Object.entries(__P).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))])));
        TAB = 0; renderTabs(); GIVE = ''; const h0 = ${HDR}, hadCash = pocketEntries().length > 0, want = StorySkip.skip(skipG(), storyTexts(), 'chapter 1', { ending: ENDING, dropAhead: DROP });
        ${PICK("'prologue'", 'true')}
        const box = $('skipbox'), txt = box.innerText, passes = PREVIEW.r ? PREVIEW.r.report.passes.map(p => p.title).join(', ') : '';
        const apply = [...box.querySelectorAll('button')].find(x => x.textContent === 'Apply'); if (!apply) return { refused: txt.slice(0, 300) }; apply.click();
        const msg = $('status').textContent, t = storyTexts(), same = Object.entries(want.texts).every(([h, x]) => (hadCash && h === StorySkip.BLOCK.stats) || t[h] === x);
        const leaves = ${WHERE}, where = leaves.find(x => x.startsWith('Where')), offer = leaves.find(x => x.startsWith('On offer')), label = STORY.c.newLabel;
        const cash = pocketEntries().map(e => e.doc.literal(e.n)), r = await ${OUT};
        [...document.querySelectorAll('#pane button')].find(x => x.textContent.startsWith('Undo')).click(); PRESET = { at: '2', money: false };
        return { txt, hadCash, passes, msg, same, where, offer, label, cash, r, dirty: STORY.docs.filter(d => d.dirty).length, back: ${HDR} === h0 }; })()`);
      if (pp.refused) ok(false, 'preset right after the prologue: refused on the prologue save: ' + pp.refused);
      else {
        ok(/Not checked in game yet/.test(pp.txt) && /Gone Fishing/.test(pp.passes) && pp.same && pp.label === '(Autosave) Gone Fishing' && /Chapter 1/.test(pp.where) && /Unwanted Attention/.test(pp.offer),
          `preset right after the prologue: passes ${pp.passes}; equals storyskip's own 'chapter 1'; ${pp.where} ${pp.offer}`);
        ok(pp.hadCash ? !/no cash items yet/.test(pp.txt) : /no cash items yet/.test(pp.txt) && !/max money then sets|Add it to/.test(pp.txt),
          `preset right after the prologue + max money: the preview ${pp.hadCash ? 'does not say the save has no cash items' : 'says the save has no cash items, so neither the award nor max money is promised'}`);
        ok(maxed(pp.cash, pp.msg) && pp.dirty === 0 && pp.back, 'preset right after the prologue + max money: the money part applied or named as not applied; Undo restores: ' + pp.msg);
        for (const f of ['0', '1']) fs.writeFileSync(path.join(__dirname, 'out-story-preset-prologue-' + f), Buffer.from(pp.r[f], 'base64'));
      }
    }
    const errs = b.events.filter(e => e.method === 'Runtime.exceptionThrown' || (e.method === 'Runtime.consoleAPICalled' && e.params.type === 'error'));
    ok(errs.length === 0, 'no page errors ' + errs.map(e => JSON.stringify(e.params).slice(0, 300)).join('\n'));
  } catch (e) { console.log('FAIL', e.message); fail++; } finally { b.close(); }
  process.exit(fail ? 1 : 0);
})();

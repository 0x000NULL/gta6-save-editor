// node test/money.js <built editor.html> <saves dir with a chapter 1 save> [saves dir of a later save with tier stacks]
// The Money tab: wallets, the home stash, BuckMe checking and Family Savings as tier stacks (research/pso/findings/money.md),
// the stat copies and ledger entries an account change makes, the over-cap Fix, and "collapse all". Every rebuilt save
// must decode. The first dir is our keep-v127 (Recalibration); the second a player's chapter 2+ saves, if given (its
// fixed save is left in test/out-story-money-{0,1} for gamecheck.py).
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js'), { launch } = require('./cdp.js');
const [page, early, late] = process.argv.slice(2);
const filesOf = root => { const files = {};
  for (const d of fs.readdirSync(root)) for (const v of fs.readdirSync(path.join(root, d))) for (const f of fs.readdirSync(path.join(root, d, v)))
    files[`saves/${d}/${v}/${f}`] = fs.readFileSync(path.join(root, d, v, f)).toString('base64');
  return files; };
(async () => {
  const b = await launch(9337); let fail = 0;
  const ok = (c, m) => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) fail++; };
  const open = async root => {
    await b.send('Page.navigate', { url: 'file:///' + path.resolve(page).replace(/\\/g, '/') }); await new Promise(r => setTimeout(r, 2500));
    await b.evaluate(`window.__F = ${JSON.stringify(filesOf(root))}; load(new Map(Object.entries(__F).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))]))); setExpert(true); TAB = GROUPS.findIndex(g => g[0].startsWith('Money')); renderTabs(); 1`);
  };
  // the money as the page sees it, the stat copies and the ledger
  const state = `(() => { const c = cashEntries(), v = e => e.doc.literal(e.n), acc = k => { const a = account(k); return { total: a.total.toString(), stacks: a.stacks.map(e => e.slot + '=' + v(e)), over: a.over.length }; };
    const sk = blockIndex('Stats_2'), st = {}; for (const r of statRows(STORY.docs[sk], sk)) if ([0xf910bc27, 0x76ec53b8].includes(r.a) && !r.b) st[hx(r.a) + '@' + hx(r.c)] = STORY.docs[sk].literal(r.n);
    const k = blockIndex('ScriptBankLedger'), br = blockRoot(STORY.docs[k], k), led = {};
    for (const h of ['1e1e8a08', 'f4a14422']) { const l = get(br.node, '$0x' + h), last = l.items[l.items.length - 1]; led[h] = [l.items.length, STORY.docs[k].literal(get(last, DELTA)), STORY.docs[k].literal(get(last, BALANCE))]; }
    return { who: c.filter(e => CASH_WHO[e.label]).map(e => e.label + '=' + v(e)), checking: acc('checking'), savings: acc('savings'), st, led }; })()`;
  const rebuilt = async keep => { const r = await b.evaluate(`(async () => { const { out } = await buildOutputs(), res = {};
      for (const [p, v] of out) if (p.includes(STORY.name) && (p.endsWith('/0') || p.endsWith('/1'))) { let s = ''; for (const x of v) s += String.fromCharCode(x); res[p.slice(-1)] = btoa(s); }
      return res; })()`);
    const b0 = Buffer.from(r['0'], 'base64'), b1 = Buffer.from(r['1'], 'base64');
    if (keep) { fs.writeFileSync(keep + '-0', b0); fs.writeFileSync(keep + '-1', b1); }
    return C.openContainer(new Uint8Array(b0), new Uint8Array(b1)).jsav.entries.length; };
  try {
    await b.send('Runtime.enable'); await b.send('Page.enable');
    // chapter 1 (Recalibration): Jason 6,319, home stash 20,000, Lucia 67, checking 2,300 (one stack), savings 500
    await open(early);
    let s = await b.evaluate(state);
    ok(s.who.join(' ') === 'lucia=67 stash=20000 jason=6319' || s.who.sort().join(' ') === 'jason=6319 lucia=67 stash=20000', 'wallets and home stash named: ' + s.who.join(' '));
    ok(s.checking.total === '2300' && s.checking.stacks.join() === '006854cf=2300' && s.savings.total === '500' && s.savings.stacks.join() === '937a1270=500', `checking ${s.checking.total}, savings ${s.savings.total}`);
    ok(s.led['1e1e8a08'][2] === '2300' && s.led.f4a14422[2] === '500', 'ledger balances match the stacks');
    const pane = await b.evaluate(`$('pane').innerText`);
    ok(/BuckMe checking/.test(pane) && /Family Savings/.test(pane) && /Jason's home stash/.test(pane) && !/add deposit/.test(pane), 'the Money tab names every account and has no "add deposit"');
    // a checking change: fills its one stack up to 15,000 and says what's left out; one ledger entry; the stat copy follows
    const r1 = await b.evaluate(`(() => { const r = setAccount('checking', '20000'); return [r.total.toString(), r.left.toString()]; })()`);
    s = await b.evaluate(state);
    ok(r1[0] === '15000' && r1[1] === '5000' && s.checking.stacks.join() === '006854cf=15000', 'checking set to 20,000 keeps 15,000 (its only stack\'s cap) and reports 5,000 left out');
    ok(s.led['1e1e8a08'][0] === 5 && s.led['1e1e8a08'][1] === '12700' && s.led['1e1e8a08'][2] === '15000', 'one ledger entry: Delta 12,700, Balance 15,000 (' + s.led['1e1e8a08'].join(' ') + ')');
    ok(s.st['f910bc27@25350e5c'] === '15000', 'the stat copy moved: ' + JSON.stringify(s.st));
    ok(await rebuilt() === 82, 'rebuilt save decodes');
    // collapse all closes every open entry of a block
    const fold = await b.evaluate(`(() => { TAB = GROUPS.findIndex(g => g[0].startsWith('Money')); RAW_OPEN.add(GROUPS[TAB][0]); renderTabs();
      const ds = [...document.querySelectorAll('#pane .panel details')].slice(0, 6); ds.forEach(d => d.open = true);
      const btn = [...document.querySelectorAll('#pane button')].find(x => x.textContent === 'collapse all'); if (!btn) return 'no button';
      btn.closest('.panel').querySelectorAll('details').forEach(d => d.open = true); btn.click(); return btn.closest('.panel').querySelectorAll('details[open]').length; })()`);
    ok(fold === 0, 'collapse all leaves no open entry (' + fold + ')');
    // the red ! on the Money tab: checking or savings over their caps, and what its tooltip says
    await open(early);
    const flags = `(() => [...document.querySelectorAll('#tabs .flag')].map(f => [f.closest('button').textContent, f.getAttribute('role'), getComputedStyle(f).backgroundColor, f.offsetWidth, f.title]))()`;
    ok((await b.evaluate(flags)).length === 0, 'Money tab: no flag while checking and savings are under their caps');
    await b.evaluate(`(() => { const e = account('checking').stacks[0]; setCash(e, String(e.cap + 1000)); renderTabs(); return 1; })()`);
    let fl = await b.evaluate(flags);
    ok((await b.evaluate(`account('checking').over.length`)) === 1 && fl.length === 1 && /^Money/.test(fl[0][0]) && fl[0][1] === 'img' && fl[0][2] === 'rgb(220, 38, 38)' && fl[0][3] > 8 && fl[0][3] < 20 && /^Checking is over the cap/.test(fl[0][4]),
      'Money tab: checking over its cap shows one small red ! (' + JSON.stringify(fl) + ')');
    await b.evaluate(`(() => { const e = account('savings').stacks[0]; setCash(e, String(e.cap + 1000)); renderTabs(); return 1; })()`);
    fl = await b.evaluate(flags);
    ok(fl.length === 1 && /^Checking and savings are over their caps/.test(fl[0][4]), 'Money tab: both over their caps still show one flag, and the tooltip says both (' + fl[0][4] + ')');
    await b.evaluate(`setExpert(false); 1`);
    fl = await b.evaluate(flags);
    ok(fl.length === 1 && /^Money/.test(fl[0][0]), 'the flag is there in the simple view too (' + fl[0][0] + ')');
    await b.evaluate(`setExpert(true); TAB = GROUPS.findIndex(g => g[0].startsWith('Money')); renderTabs(); document.querySelector('#pane button[data-fix=savings]').click(); 1`);
    fl = await b.evaluate(flags);
    ok((await b.evaluate(`account('savings').over.length`)) === 0 && fl.length === 1 && /^Checking is over the cap/.test(fl[0][4]), 'Fix on savings leaves the flag for checking, and the tooltip follows (' + (fl[0] || [])[4] + ')');
    await b.evaluate(`document.querySelector('#pane button[data-fix=checking]').click(); 1`);
    ok((await b.evaluate(`account('checking').over.length`)) === 0 && (await b.evaluate(flags)).length === 0, 'Fix on checking takes the flag away');
    // savings over alone
    await open(early);
    await b.evaluate(`(() => { const e = account('savings').stacks[0]; setCash(e, String(e.cap + 1000)); renderTabs(); return 1; })()`);
    fl = await b.evaluate(flags);
    ok(fl.length === 1 && /^Savings are over the cap/.test(fl[0][4]) && (await b.evaluate(`account('checking').over.length`)) === 0, 'Money tab: savings over their cap alone show the flag, and the tooltip says savings (' + (fl[0] || [])[4] + ')');
    if (late && fs.existsSync(late)) {
      // a player's Safe Word: savings 120,000 in the 5,000 tier and 120,000 in the 95,000 tier, 260,000 in the 400,000 tier
      await open(late);
      s = await b.evaluate(state);
      ok(s.savings.total === '500000' && s.savings.over === 2, 'savings 500,000 with 2 stacks over their caps: ' + s.savings.stacks.join(' '));
      ok(s.checking.total === s.led['1e1e8a08'][2] && s.savings.total === s.led.f4a14422[2], 'stack sums equal the ledger balances');
      const shown = await b.evaluate(`!!document.querySelector('#pane button[data-fix=savings]') && /checking limit stays low/.test($('pane').innerText)`);
      ok(shown, 'the over-cap warning and its Fix button show');
      await b.evaluate(`document.querySelector('#pane button[data-fix=savings]').click(); 1`);
      const s2 = await b.evaluate(state);
      ok(s2.savings.stacks.join() === '937a1270=5000,788d0627=95000,a4373f43=400000' && s2.savings.total === '500000' && s2.savings.over === 0, 'Fix: ' + s2.savings.stacks.join(' '));
      ok(s2.led.f4a14422[0] === s.led.f4a14422[0], 'Fix keeps the total, so no ledger entry');
      ok(await rebuilt('test/out-story-money') === 82, 'rebuilt save decodes (test/out-story-money-{0,1} for gamecheck)');
    } else console.log('skip  no later save dir: the tier and Fix checks did not run');
  } catch (e) { ok(false, e.stack || String(e)); } finally { b.close(); }
  process.exit(fail ? 1 : 0);
})();

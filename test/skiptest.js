// node test/skiptest.js        storyskip.js against the game's own saves of the 2026-12-02 live skip (read only).
// (a) From each real save, deliver exactly the results the live run delivered before the next real save (each with the world
//     pushes it needs) and compare every story field with that save (flowdiff field model). Every remaining difference is
//     listed with its reason: a world node (timer, area, text, call...) or something behind one, a token written by a node
//     that ran in one run only, or a rule gap (UNEXPLAINED). Fails on any UNEXPLAINED difference in the fields the rules
//     cover exactly (completions, stat 702d5a0c, 88b7a27f) or a finished node the real save does not have.
//     The last step starts from candidate ch3 as the game loaded it at 17:54 (the live runner dump lt/ch3b_pre before the
//     pass is that candidate plus the load's own changes) and passes Dealer's Choice as that run did. Not from the 17:41
//     autosave of the earlier session (cand-ch3-autosave-174116): that session's world had finished more (B5627D2E,
//     08B6757F, 2CDE5522, 4DC977A2, 7B6AFE2D at 17:41:20, lt/ch3_later_finished_diff), the 17:54 session had not.
//     One rule accepts a node finished only in ours: it sits behind a world node the game's save has in progress (the
//     game finishes it too once that node fires); each accepted node is printed.
// (b) Lab Fees -> chapter 2 (mtl_wake on offer, and mtl_wake passed) against the real chapter 2 save, next to candidate
//     'play' (loaded live 2026-12-02): our Jaccard must be >= play's in progress, finished and tokens. The 'passed' run
//     has exactly the real save's 18 results, so it also fails as (a) does; the 'on offer' run lacks the last result, so
//     only the Jaccard applies to it.
// (d) Skip to the end from the three saves whose end candidates the game loaded (sources: the mkskip header diff of each
//     candidate is empty against exactly these): completions and stat 702d5a0c must equal
//     the game's autosave after the load, story % (100) and header +0x158 (total %) too where the source was game-written,
//     and every Discovery entry the skip writes must be what that autosave holds (the game drops or lowers the others).
//     GF: its candidate (17:54) trusted the hand-added records; since D3 the skip also plays the missions whose records are
//     ahead of the story, so it passes other nodes than that candidate. A difference there must belong to a mission passed
//     by one of the two only (the candidate's report.json lists its passes); each is printed.
// (f) the load menu word (+0x154): StorySkip.menuWord rebuilds the word of every game-written save under tests-20261202
//     whose last mission (stat 702d5a0c) is in the table, from that save's own percentages; blob 1 +0x18 and +0x10 mirror.
// (g) D3, records ahead of the story: none in the game's own saves except the Lab Fees save's 4 hand-added ones (Ocean Beach,
//     Party Hard, Adventures in Babysitting, Child's Play: added by the editor between 2026-11-30 and 12-01, inherited by
//     every later save of that playthrough); on the real Gone Fishing saves chapter 2 and 3 work, and the end with dropAhead
//     gives LF's type-1 set except the records named here with their reason.
// (e) The game's own saves: verify() finds nothing in each as it is, complete() takes every mission on offer in it, and a
//     skip to Caught Slipping (bil_red, its holder held by its components) works from Lab Fees and chapter 2.
// (h) Right after the prologue: 'chapter 1' from the game's (Autosave) Prologue of 2026-11-30 must leave the completion records
//     and finished steps of the game's own (Autosave) Gone Fishing of that playthrough (in progress differs; printed).
// (i) place: a skip to chapter 2 with opts.place also makes Lucia the active character at chapter 2's own start spot: PlayerPed and
//     ScriptInitialSpawn then equal (model, x, y, heading; z within 0.001) four game-written saves with FlowChapter2 in progress
//     right after Home Sweet Home, nothing else in those two blocks changes, no other block changes, writing it twice changes
//     nothing, and without opts.place, for other chapters and when going back, the two blocks are left alone.
const fs = require('fs'), path = require('path'), D = require('./flowdiff.js'), K = require('../storyskip.js');
const { textsOf, openDir, loadG } = require('./mkskip.js');
const SP = D.SP, B = 'H:/GTA6/save-backups/tests-20261202/';
const SAVE = { LF: SP + '/eg/editor/saves/0009000000000001/00000000-0000-0000-0000-00007952987a/SARC0015~f3ad35e1a05a7da0/v92',
  V94: SP + '/lt/v94', V117: B + 'keep-v117-8-missions', V127: B + 'keep-v127-14-missions', V128: B + 'keep-v128-16-missions',
  CH2: B + 'keep-CHAPTER2-v130', CH3A: B + 'cand-ch3-autosave-174116',
  CH3C: 'H:/GTA6/save-backups/skip-candidates/_prev-before-engine-fix/ch3/SARC0009~f3a9bde1a0577be1/v1', CH3DC: B + 'cand-ch3-pass-DealersChoice-autosave-175555',
  CH2b: B + 'keep-CHAPTER2-v132', GF: 'H:/GTA6/save-backups/real-saves-20261203-before-endgame/0009000000000001/00000000-0000-0000-0000-00007952987a/SARC0015~f3ad35e1a05a7da0/v21',
  ENDA: B + 'cand-end-autosave-173136',
  ENDLFA: B + 'cand-endlf-autosave-173655', ENDGFA: B + 'cand-endreal-autosave-175729',
  GFM: 'H:/GTA6/save-backups/real-saves-20261203-before-endgame/0009000000000001/00000000-0000-0000-0000-00007952987a/SARC0000~f3a9b4e1a0576c96/v1', play: 'H:/GTA6/save-backups/ch2-candidates/play/SARC0007~f3a9b7e1a05771af/v1',
  C2A: B + 'keep-CHAPTER2-v128-1543', C2B: 'H:/GTA6/save-backups/tests-20261210/keep-arm-chapter2-v93', C2C: 'H:/GTA6/save-backups/tests-20261210/skiploop1-ch2-v94', C2D: 'H:/GTA6/save-backups/tests-20261210/skiploop2-ch2-v94',
  PRO: 'H:/GTA6/save-backups/chapter1-2026-11-30/SARC0015~f3ad35e1a05a7da0/v2', OW: 'H:/GTA6/save-backups/openworld-2026-11-30/SARC0015~f3ad35e1a05a7da0/v3' };
// the results of each real step, in live order (findings/savetruth.md 1; V94's run passed Pipework only)
const STEPS = [['LF', 'V94', ['3A0F4AB6']],
  ['LF', 'V117', ['BE16EF50', '3A0F4AB6', '8D1D5CB9', 'CF59487D', '2BDCBCCF', '82F71C77', '286E9662', '018E507B']],
  ['V117', 'V127', ['EA7EAE22', '9958F01A', 'CD5BE500', '8A13EAEB', 'C0247E09', '25012A4D']],
  ['V127', 'V128', ['C86B8CD3', '9FD70CAD']],
  ['V127', 'CH2', ['C86B8CD3', '9FD70CAD', '553AED00', 'A03CE927']], ['CH3C', 'CH3DC', ['B2150F00'], 'nobus']];
// 'nobus': ViceHook did not know Dealer's Choice's content name, so it sent no stats-bus message (ViceConsole.log 17:54:48
// 'not sent: Discovery bit and stats-bus messages'): the game's 88b7a27f for it is no truth there
const G = loadG(), hex = n => (n >>> 0).toString(16).padStart(8, '0'), HX = n => hex(n).toUpperCase();
const cache = {}, fields = k => cache[k] || (cache[k] = D.read(openDir(SAVE[k])));
const texts = k => textsOf(openDir(SAVE[k]));
const jac = (a, b) => { const A = new Set(a), Bs = new Set(b), i = [...A].filter(x => Bs.has(x)).length; return i / (A.size + Bs.size - i || 1); };
const S = new K.Search(G, { finished: new Set(), active: new Map(), tokens: new Set(), flags: new Map() });
const worldish = x => G.n.has(x) && ['world', 'hold', 'branch'].includes(S.kind(x));

// Why does node x differ? diff = every node whose state differs (either way) between the two saves; F = our finished set.
// A world node (components, a wait / delivery mode) above x over list A that our run did not end can have fired in the game
// at any time (the skip pushes only what the next result needs; relays that fire leave no trace in either list).
function why(x, diff, A, R, F) {
  if (!G.n.has(x)) return 'UNEXPLAINED: not in the graph';
  if (worldish(x)) return 'world node (' + S.kind(x) + ' ' + G.n.get(x).type + (G.n.get(x).comps.length ? ' [' + G.n.get(x).comps.join(',') + ']' : '') + ')';
  const behind = y => {   // upstream over list A through non-content nodes
    const seen = new Set([y]); let q = [y];
    for (let d = 0; d < 40 && q.length; d++) {
      const nq = [];
      for (const z of q) for (const [s] of G.n.get(z).inc) {
        if (seen.has(s)) continue; seen.add(s);
        if (worldish(s) && !F.has(s)) return s;
        if (S.kind(s) !== 'content') nq.push(s);
      }
      q = nq;
    }
    return null;
  };
  const w = behind(x);
  if (w !== null) return `behind world node ${HX(w)} (${G.n.get(w).type})`;
  // list B: ended by a node that moved in one run only, or by a world node (or one behind a world node) our run did not end
  for (const y of diff) for (const [, [, b]] of G.n.get(y)?.ports || []) if (b.includes(x)) return `list-B end of ${HX(y)}, which moved in one run only`;
  for (const n of G.n.values()) {
    if (F.has(n.id) || ![...n.ports.values()].some(([, b]) => b.includes(x))) continue;
    if (worldish(n.id)) return `list-B end of world node ${HX(n.id)} (${n.type}), which fired in the game`;
    const v = S.kind(n.id) !== 'content' && behind(n.id);
    if (v) return `list-B end of ${HX(n.id)}, behind world node ${HX(v)} (${G.n.get(v).type}), which fired in the game`;
  }
  return 'UNEXPLAINED';
}

function compare(name, out, real) {
  const a = D.read(out), r = real, lines = [], bad = [];
  const ia = new Map(a.inp.map(e => [parseInt(e[0], 16), e])), ir = new Map(r.inp.map(e => [parseInt(e[0], 16), e]));
  const fa = new Set(a.fin.map(h => parseInt(h, 16))), fr = new Set(r.fin.map(h => parseInt(h, 16)));
  const diff = new Set([...ia.keys(), ...ir.keys(), ...fa, ...fr].filter(x => ia.has(x) !== ir.has(x) || fa.has(x) !== fr.has(x)));
  const A = new Set([...ia.keys()]), R = new Set([...ir.keys()]), kinds = {}, reason = new Map();
  for (const x of [...diff].sort((p, q) => p - q)) {
    const st = s => s.has(x);
    const w = why(x, diff, A, R, fa), k = (reason.set(x, w), w).replace(/ [0-9A-F]{8}.*| \(.*/, '');
    kinds[k] = (kinds[k] || 0) + 1;
    lines.push(`  node ${HX(x)} ${G.n.get(x)?.type}: ours ${st(A) ? 'active' : st(fa) ? 'finished' : '-'}, game ${st(R) ? 'active' : st(fr) ? 'finished' : '-'}: ${w}`);
    if (w.startsWith('UNEXPLAINED')) bad.push(`${name}: node ${HX(x)} ${w}`);
  }
  let cm = 0;
  for (const [x, e] of ia) if (ir.has(x) && (ir.get(x)[1] !== e[1] || ir.get(x)[2] !== e[2])) { cm++; lines.push(`  count/mask ${HX(x)} ${G.n.get(x).type}: ours (${e[1]}, ${e[2]}) game (${ir.get(x)[1]}, ${ir.get(x)[2]})`); }
  const extraFin = [...fa].filter(x => !fr.has(x) && !ir.has(x));
  // completions / stat 702d5a0c / 88b7a27f are exact rules
  const ca = a.comp.map(e => e[0]).join(), cr = r.comp.map(e => e[0]).join();
  if (ca !== cr) bad.push(`${name}: completion list differs: ours ${a.comp.length} game ${r.comp.length}`);
  const s702 = k => k.stats.get('702d5a0c.00000000@5b5eeffe').v;
  if (s702(a) !== s702(r)) bad.push(`${name}: stat 702d5a0c ours ${hex(s702(a))} game ${hex(s702(r))}`);
  for (const [k, v] of r.stats) if (k.startsWith('88b7a27f.') && a.stats.get(k)?.v !== v.v) bad.push(`${name}: ${k} ours ${a.stats.get(k)?.v} game ${v.v}`);
  // tokens: each difference with its writer
  const tw = t => { const h = [...G.holderTok].filter(([, u]) => u === t).map(([x]) => x); if (h.length) return 'holder ' + h.map(HX).join('/') + ' ' + (h.some(x => diff.has(x)) ? 'moved in one run only' : 'same in both');
    const f = [...G.n.values()].filter(n => n.type === 'fea4e5f0' && G.P['6e4a88bf'].get(n.id) === t).map(n => n.id);
    if (f.length) return 'fea4e5f0 writer ' + f.map(x => HX(x) + ': ' + why(x, diff, A, R, fa)).join(' / ');
    const res = [...G.tok].filter(([, m]) => [...m.values()].flat().includes(t)).map(([x]) => x);
    if (res.length) return 'result token of ' + res.map(HX).join('/');
    return 'no graph writer (a mission script writes it)'; };
  const tA = [...a.tags.keys()], tR = [...r.tags.keys()];
  for (const t of tA.filter(t => !r.tags.has(t))) lines.push(`  token ${t} ours only: ${tw(parseInt(t, 16))}`);
  for (const t of tR.filter(t => !a.tags.has(t))) lines.push(`  token ${t} game only: ${tw(parseInt(t, 16))}`);
  for (const l of lines.filter(l => l.includes('UNEXPLAINED') && l.startsWith('  token'))) bad.push(name + ':' + l);
  const dA = [...a.disc].filter(([k, v]) => r.disc.get(k) !== v), dR = [...r.disc].filter(([k]) => !a.disc.has(k));
  for (const [k, v] of dA) lines.push(`  Discovery ${k}: ours 0x${v.toString(16)} game ${r.disc.has(k) ? '0x' + r.disc.get(k).toString(16) : '-'}`);
  for (const [k, v] of dR) lines.push(`  Discovery ${k}: ours - game 0x${v.toString(16)}${v === 0x40 ? ' (side item the world showed)' : ''}`);
  const g = [jac(A, R), jac([...fa], [...fr]), jac(tA, tR)];
  console.log(`${name}: in progress ours ${A.size} game ${R.size} J=${g[0].toFixed(3)}; finished ours ${fa.size} game ${fr.size} J=${g[1].toFixed(3)}` +
    ` (ours-only finished ${extraFin.length}); count/mask differ on ${cm} common nodes; tokens J=${g[2].toFixed(3)}; completions ${ca === cr ? 'equal' : 'DIFFER'};` +
    ` stat 702d5a0c ${s702(a) === s702(r) ? 'equal' : 'DIFFERS'}; story % ours ${a.f158.toFixed(2)} game ${r.f158.toFixed(2)}`);
  console.log('  node differences by reason:', JSON.stringify(kinds));
  for (const l of lines) console.log(l);
  return { bad, g, extraFin, reason, R };
}
// the one accepted kind of node finished only in ours: behind a world node the game's save has in progress
const late = (c, x) => { const m = /^behind world node ([0-9A-F]{8})/.exec(c.reason.get(x) || ''); return !!m && c.R.has(parseInt(m[1], 16)); };
function finOnlyOurs(name, c) {
  const acc = c.extraFin.filter(x => late(c, x));
  console.log(`  finished only in ours: ${c.extraFin.length}; accepted (behind a world node in progress in the game): ${acc.length}`);
  for (const x of acc) console.log(`    accepted ${HX(x)} ${G.n.get(x).type}: ${c.reason.get(x)}, in progress in the game's save`);
  return c.extraFin.filter(x => !late(c, x)).map(x => `${name}: finished ${HX(x)} only in ours`);
}

function asContainer(src, res) {   // the skip's texts on a copy of the source container (no rebuild needed for reading)
  const c = openDir(SAVE[src]);
  for (const e of c.jsav.entries) { const t = res.texts[hex(e.hash)]; if (t !== undefined) e.text = t; }
  const dv = new DataView(c.b0.buffer, c.b0.byteOffset); dv.setFloat32(0x158, res.report.headerPct, true);
  return c;
}

let bad = [];
console.log('(a) the real steps');
for (const [from, to, res, nobus] of STEPS) {
  const t0 = Date.now(), r = K.replay(G, texts(from), res);
  console.log(`\n== ${from} -> ${to}: ${res.length} results, engine ${Date.now() - t0} ms, ${r.report.pushes.length} world pushes`);
  const c = compare(`${from}->${to}`, asContainer(from, r), fields(to));
  bad = bad.concat(c.bad.filter(l => !(nobus && l.includes(' 88b7a27f.'))), finOnlyOurs(`${from}->${to}`, c));
}
console.log('\n(b) Lab Fees -> chapter 2 against the real chapter 2 save (keep-CHAPTER2-v130)');
const real = fields('CH2'), pl = fields('play');
const jp = [jac(pl.inp.map(e => e[0]), real.inp.map(e => e[0])), jac(pl.fin, real.fin), jac([...pl.tags.keys()], [...real.tags.keys()])];
console.log(`candidate play: in progress J=${jp[0].toFixed(3)} finished J=${jp[1].toFixed(3)} tokens J=${jp[2].toFixed(3)}`);
for (const [label, f, exact] of [['skip to chapter 2 (mtl_wake on offer)', () => K.skip(G, texts('LF'), 'chapter 2'), false],
  ['skip to mtl_wake and pass it (= the real save\'s 18 results)', () => K.skip(G, texts('LF'), 'mtl_wake', { passTarget: true }), true]]) {
  const r = f(); console.log('\n-- ' + label + ': ' + r.report.passes.map(p => p.node).join(' '));
  const name = 'LF->CH2 ' + label.split(' (')[0], c = compare(name, asContainer('LF', r), real), g = c.g;
  if (exact) bad = bad.concat(c.bad, finOnlyOurs(name, c));
  const better = g.every((x, i) => x >= jp[i]);
  console.log(`  >= candidate play on in progress / finished / tokens: ${better}`);
  if (!better) bad.push(`LF->CH2 ${label}: not at least as close as candidate play`);
}
// (c) the Story tab's states on the real chapter 2 save: only the 18 chain results were delivered live, so a mission with no
//     completion record may read 'done' only if the live run listed it in progress before the chapter 2 save (15:47).
console.log('\n(c) mission states on the real chapter 2 save');
const L = JSON.parse(fs.readFileSync(SP + '/eg/savetruth/listings.json', 'utf8'));
const live = new Set(L.filter(l => l.kind === 'active' && l.t < '15:47').flatMap(l => l.ids));
const ms = K.missions(G, texts('CH2')), wrong = ms.filter(m => m.state === 'done' && !m.record && !live.has(m.node.toUpperCase()));
const counts = {}; for (const m of ms) counts[m.state] = (counts[m.state] || 0) + 1;
console.log('states', JSON.stringify(counts), '| record-less done never in progress live:', wrong.map(m => m.node + ' ' + m.title).join(', ') || 'none');
bad = bad.concat(wrong.map(m => `CH2 missions(): ${m.node} ${m.title} reads done but never ran`));
for (const h of ['3dbd93b8', 'ccd62768'])   // live: in progress, then finished with their result token absent = ended without a result
  if (ms.find(m => m.node.toLowerCase() === h).state !== 'cut off') bad.push(`CH2 missions(): ${h} should read cut off`);
// and the other way: after a skip to the end every mission the skip passed reads done (record-less ones included)
const er = K.skip(G, texts('LF'), 'end', { ending: 'A' }), em = new Map(K.missions(G, { ...texts('LF'), ...er.texts }).map(m => [m.node.toUpperCase(), m.state]));
const undone = er.report.passes.map(p => p.node.toUpperCase()).filter(h => em.has(h) && em.get(h) !== 'done');
console.log(`end skip: ${er.report.passes.length} passes; passed missions not reading done: ${undone.join(' ') || 'none'}`);
bad = bad.concat(undone.map(h => `end skip: passed ${h} reads ${em.get(h)}`));
console.log('\n(d) skip to the end against the game\'s autosave after loading that end candidate');
for (const [src, auto, own] of [['CH2b', 'ENDA', true], ['LF', 'ENDLFA', true], ['GF', 'ENDGFA', false]]) {
  const r = K.skip(G, texts(src), 'end'), a = D.read(asContainer(src, r)), g = fields(auto), st = (f, k) => f.stats.get(`d3526971.${k}@5b5eeffe`).v;
  const s702 = f => f.stats.get('702d5a0c.00000000@5b5eeffe').v, eq = a.comp.map(e => e.join(':')).join() === g.comp.map(e => e.join(':')).join();
  console.log(`${src} -> end vs ${auto}: completions ours ${a.comp.length} game ${g.comp.length} ${eq ? 'equal' : 'DIFFER'}; 702d5a0c ours ${hex(s702(a))} game ${hex(s702(g))};` +
    ` story % ours ${st(a, 'ae6e9c22')} game ${st(g, 'ae6e9c22')}; total % ours ${st(a, '00000000')} game ${st(g, '00000000')}; +0x158 ours ${a.f158.toFixed(4)} game ${g.f158.toFixed(4)}`);
  // GF: names of the missions only one of ours / the loaded candidate passed (see the header)
  const cand = own ? null : JSON.parse(fs.readFileSync('H:/GTA6/save-backups/skip-candidates/_prev-before-engine-fix/end-from-real-auto/report.json', 'utf8'));
  const pn = l => new Set(l.map(p => p.node)), po = cand && [...pn(r.report.passes)].filter(x => !pn(cand.passes).has(x)).concat([...pn(cand.passes)].filter(x => !pn(r.report.passes).has(x)));
  const why = new Set(po ? po.map(x => G.content.get(parseInt(x, 16))?.[0]) : []);
  if (po) console.log(`  passed by one only (ours / the candidate): ${po.map(x => x + ' ' + ((G.names[G.content.get(parseInt(x, 16))?.[0]] || [])[1] || '')).join(', ')}`);
  const cd = [...a.comp.map(e => e[0]).filter(c => !g.comp.some(f => f[0] === c)), ...g.comp.map(e => e[0]).filter(c => !a.comp.some(f => f[0] === c))];
  if (po) console.log(`  completion differences: ${cd.map(c => c + (why.has(c) ? ' (passed by one only)' : ' UNEXPLAINED')).join(', ') || 'none'}`);
  if (!eq && (own || cd.some(c => !why.has(c)) || !cd.length)) bad.push(`${src}->end: completion list differs from ${auto}`);
  if (s702(a) !== s702(g)) bad.push(`${src}->end: stat 702d5a0c differs from ${auto}`);
  // the GF candidate wrote story % 116.82, which the game then kept: its autosave is no truth for the percentages either
  if (own && (st(a, 'ae6e9c22') !== st(g, 'ae6e9c22') || Math.abs(a.f158 - g.f158) > 1e-3)) bad.push(`${src}->end: story % / header +0x158 differ from ${auto}`);
  if (!own && st(a, 'ae6e9c22') !== 100) bad.push(`${src}->end: story % ${st(a, 'ae6e9c22')}, not 100`);
  const s0 = fields(src), dw = [...a.disc].filter(([k, v]) => s0.disc.get(k) !== v && g.disc.get(k) !== v && !why.has(k));
  console.log(`  Discovery entries written: ${[...a.disc].filter(([k, v]) => s0.disc.get(k) !== v).length}, not as the game has them: ${dw.length}`);
  bad = bad.concat(dw.map(([k, v]) => `${src}->end: Discovery ${k} written 0x${v.toString(16)}, game ${g.disc.has(k) ? '0x' + g.disc.get(k).toString(16) : '-'}`));
}
console.log('\n(e) the game\'s own saves as they are');
for (const k of ['V117', 'V127', 'V128', 'CH2', 'CH2b', 'CH3A', 'CH3DC', 'GF', 'ENDA', 'ENDLFA', 'ENDGFA']) {
  const t = texts(k), v = K.verify(G, {}, t), on = K.missions(G, t).filter(m => m.state === 'on offer'), thr = [];
  for (const m of on) try { K.complete(G, t, m.node, 0); } catch (e) { thr.push(`${m.node}: ${e.message.slice(0, 120)}`); }
  console.log(`${k}: verify ${v.length ? v.join('; ') : 'ok'}; complete() on ${on.length} missions on offer: ${thr.length ? thr.join(' | ') : 'all ok'}`);
  bad = bad.concat(v.map(x => `${k}: verify: ${x}`), thr.map(x => `${k}: complete ${x}`));
}
for (const k of ['LF', 'CH2']) try { const r = K.skip(G, texts(k), 'bil_red'); console.log(`${k} -> bil_red: ${r.report.passes.length} results, on offer ${r.report.onOffer.filter(x => x.startsWith('6E99A861')).join()}`); }
  catch (e) { bad.push(`${k} -> bil_red: ${e.message.slice(0, 160)}`); }
console.log('\n(f) the load menu word against every game-written save');
{
  const u = (b, o) => new DataView(b.buffer, b.byteOffset).getUint32(o, true), saves = [];
  const walk = p => { for (const d of fs.readdirSync(p)) { const q = p + '/' + d; if (fs.statSync(q).isDirectory()) { if (fs.existsSync(q + '/0')) saves.push(q); else walk(q); } } };
  walk(B.slice(0, -1));
  let n = 0, skipped = 0;
  for (const p of saves) {
    const c = openDir(p); if (c.kind !== 'story' || c.slot !== 'SARC0015') continue;   // game-written: the autosave slot only
    const f = D.read(c), st = k => f.stats.get(`d3526971.${k}@5b5eeffe`).v, s702 = hex(f.stats.get('702d5a0c.00000000@5b5eeffe').v);
    if (!(s702 in G.menuIndex)) { skipped++; continue; }
    const w = K.menuWord(G, 0, { stat702: s702, storyPct: st('ae6e9c22'), totalPct: st('00000000') }).word; n++;
    if (w !== f.w154 || u(c.b1, 0x18) !== f.w154 || u(c.b1, 0x10) !== u(c.b0, 0x20)) bad.push(`menu word ${p.replace(B, '')}: ours ${hex(w)} game ${hex(f.w154)} (b1 +0x18 ${hex(u(c.b1, 0x18))})`);
  }
  console.log(`${n} autosaves rebuilt exactly${skipped ? `, ${skipped} with a mission outside the table` : ''}`);
  if (n < 20) bad.push(`menu word: only ${n} autosaves checked`);
}
console.log('\n(g) records ahead of the story (D3)');
{
  const HAND = '2625203a,766ee092,87ea06e1,f8869e20';
  for (const k of ['LF', 'V117', 'V127', 'V128', 'CH2', 'CH2b', 'CH3A', 'CH3DC', 'ENDA', 'ENDLFA', 'ENDGFA']) {
    const t = texts(k), S0 = K.read(G, t), A = [...K.aheadOf(G, S0)].sort().join(), want = S0.completions.includes('2625203a') && !['ENDA', 'ENDLFA', 'ENDGFA'].includes(k) ? HAND : '';
    console.log(`${k}: ahead ${A || '-'}`);
    if (A !== want) bad.push(`${k}: records ahead ${A || '-'}, want ${want || '-'}`);
  }
  const lf = K.skip(G, texts('LF'), 'end', { dropAhead: true }), t1 = (k, r) => { const S = K.read(G, { ...texts(k), ...r.texts }); return new Set(S.completions.filter(c => S.ctype.get(c) === 1)); };
  const L = t1('LF', lf);
  // GF's records the end with dropAhead keeps and LF's end has not, by reason (checked against the flow below)
  const NOT_TABLE = '0a2f20f8 1ad63200 2b29f7f1 37bf7e80 521e7862 5c00d590 6b92d0ba 8b35b6cc 97628e9f a3e62b5f b7c4c9dc b7e035f6 d3adb0c0'.split(' ');
  const NEVER_STARTED = ['8286bde8', '8acced29', '028f9e1c', '3d8b5d44', '490f4e0d', '69804b7d'];   // in GF, never started on the way
  const NOT_WHITELIST = ['43449fd5'];   // Ambulance Chaser: passed by the skip, an id the game never records (not in the whitelist)
  for (const k of ['GF', 'GFM']) {
    const t = texts(k);
    // with dropAhead a passed mission whose record was ahead writes its pass in full: the last mission is the chapter's (the menu name)
    for (const [tg, last] of [['chapter 2', 'f59bc26a'], ['chapter 3', '44457a80']]) try {
      const r = K.skip(G, t, tg, { dropAhead: true }); console.log(`${k} ${tg}: ${r.report.passes.length} results, removed ${r.report.completionsRemoved.length}, story % ${r.report.storyPct.toFixed(2)}, last mission ${r.report.stat702}`);
      if (r.report.stat702 !== last) bad.push(`${k} ${tg}: stat 702d5a0c ${r.report.stat702}, want ${last}`); }
      catch (e) { bad.push(`${k} ${tg}: ${e.message}`); }
    const r = K.skip(G, t, 'end', { dropAhead: true }), M = t1(k, r), S = K.read(G, { ...t, ...r.texts }), pass = new Set(r.report.passes.map(p => p.node));
    const extra = [...M].filter(c => !L.has(c)).sort(), miss = [...L].filter(c => !M.has(c)), other = S.completions.filter(c => S.ctype.get(c) !== 1);
    const reason = c => NOT_TABLE.includes(c) ? (G.missions.some(m => m.name === c) ? 'WRONG: in the mission table' : 'not in the mission table')
      : NEVER_STARTED.includes(c) ? (G.missions.filter(m => m.name === c).some(m => pass.has(m.node) || S.active.has(m.id32)) ? 'WRONG: started' : 'a side job the way to the end never starts')
      : NOT_WHITELIST.includes(c) ? (!G.filt.has(c) && G.missions.some(m => m.name === c && pass.has(m.node)) ? 'passed; the game never records this id' : 'WRONG')
      : 'UNEXPLAINED';
    console.log(`${k} end with dropAhead: type-1 ${M.size} vs LF ${L.size}, story % ${r.report.storyPct}; other types ${other.join(' ') || '-'}`);
    for (const c of extra) console.log(`  only ${k}: ${c} ${(G.names[c] || [])[1] || ''}: ${reason(c)}`);
    for (const c of miss) console.log(`  only LF: ${c} ${(G.names[c] || [])[1] || ''}: UNEXPLAINED`);
    bad = bad.concat(extra.filter(c => /WRONG|UNEXPLAINED/.test(reason(c))).map(c => `${k} end: record ${c} ${reason(c)}`), miss.map(c => `${k} end: LF's record ${c} missing`));
    if (r.report.storyPct !== 100) bad.push(`${k} end: story % ${r.report.storyPct}`);
    if (other.join() !== (k === 'GF' ? '610ac10e' : '')) bad.push(`${k} end: other-type records ${other.join()}`);
  }
  // missions(): a record ahead reads as the flow has it; a skip to chapter 2 puts What's in the Bag? on offer and keeps it flagged
  const m0 = K.missions(G, texts('GF')).find(m => m.node === 'A03CE927'), r2 = K.skip(G, texts('GF'), 'chapter 2'), m2 = K.missions(G, { ...texts('GF'), ...r2.texts }).find(m => m.node === 'A03CE927');
  console.log(`GF What's in the Bag?: ${m0.state} (record ahead ${m0.aheadRecord}); after chapter 2: ${m2.state} (${m2.aheadRecord})`);
  if (m0.state !== 'not yet' || !m0.aheadRecord || m2.state !== 'on offer' || !m2.aheadRecord) bad.push('GF missions(): What\'s in the Bag? state with its record ahead');
}
console.log('\n(h) right after the prologue: (Autosave) Prologue -> chapter 1, against (Autosave) Gone Fishing (2026-11-30)');
{
  const r = K.skip(G, texts('PRO'), 'chapter 1', { dropAhead: true }), S = K.read(G, { ...texts('PRO'), ...r.texts }), R = K.read(G, texts('OW'));
  const same = (a, b) => a.length === b.length && a.every(x => b.includes(x));
  console.log(`passed ${r.report.passes.map(p => p.title).join(', ')}; records ${S.completions.join(' ')}; finished ${S.finished.size}; in progress ${[...S.active.keys()].filter(x => !R.active.has(x)).length} only ours, ${[...R.active.keys()].filter(x => !S.active.has(x)).length} only the game's`);
  if (!same(S.completions, R.completions)) bad.push(`prologue: records ${S.completions.join(' ')}, the game's ${R.completions.join(' ')}`);
  if (!same([...S.finished], [...R.finished])) bad.push('prologue: finished steps differ from the game\'s');
}
console.log('\n(i) chapter 2 start: Lucia at the chapter\'s own spot');
{
  const PED = 'e528fe31', SPAWN = 'ec2a7ce9', num = v => Number(v.rawJSON ?? v);
  const parse = t => JSON.parse(t, (k, v, x) => typeof v === 'number' ? JSON.rawJSON(x.source) : v);
  const player = t => { const p = parse(t[PED])['$0x7a47cb05']['$0xe528fe31'], q = parse(t[SPAWN])['$0x24d043f2']['$0xec2a7ce9']['$0x45a134ec']['$0xdee94c27'];
    return { model: num(p['$0x4e97df33']) >>> 0, pos: ['$x', '$y', '$z'].map(k => num(p['$0x0c928991'][k])), heading: num(p['$0x0834e1d0']), spawnModel: num(q['$0x72f469e2']) >>> 0, spawnPos: ['$x', '$y', '$z'].map(k => num(q['$0x2118c848'][k])) }; };
  const want = ['C2A', 'C2B', 'C2C', 'C2D'].map(k => [k, player(texts(k))]);
  for (const [k, w] of want) if (w.model !== 0xd058819f || w.spawnModel !== w.model || w.spawnPos.some((v, i) => v !== w.pos[i])) bad.push(`${k}: the game's own save is not Lucia with both blocks equal`);
  for (const src of ['LF', 'V127', 'GF']) {
    const t = texts(src), was = player(t), r = K.skip(G, t, 'chapter 2', { dropAhead: true, place: true }), after = { ...t, ...r.texts }, got = player(after), P = r.report.place;
    const blocks = Object.keys(r.texts).filter(h => !Object.values(K.BLOCK).includes(h));
    console.log(`${src}: ${was.model === 0xd058819f ? 'Lucia' : 'Jason'} at ${was.pos.map(v => v.toFixed(1))} -> ${got.model === 0xd058819f ? 'Lucia' : 'Jason'} at ${got.pos.map(v => v.toFixed(3))} heading ${got.heading}; report: ${P.who} applied ${P.applied}, was ${P.was.who}`);
    if (was.model === 0xd058819f || blocks.sort().join() !== [PED, SPAWN].sort().join()) bad.push(`${src}: the source should be Jason, and exactly the two player blocks should change besides the six: ${blocks.join(' ')}`);
    for (const [k, w] of want) {
      const same = got.model === w.model && got.spawnModel === w.spawnModel && got.pos[0] === w.pos[0] && got.pos[1] === w.pos[1] && got.heading === w.heading && Math.abs(got.pos[2] - w.pos[2]) < 0.001
        && got.spawnPos.every((v, i) => v === got.pos[i]);
      if (!same) bad.push(`${src}: PlayerPed / ScriptInitialSpawn differ from the game's own chapter 2 save ${k}: ${JSON.stringify(got)} vs ${JSON.stringify(w)}`);
    }
    // only the model, position and heading change in the two blocks; the clocks, health and the rest stay as the source had them
    const walk = (a, b, at, out) => { if (a && b && typeof a === 'object' && typeof b === 'object' && !('rawJSON' in a)) for (const x of new Set([...Object.keys(a), ...Object.keys(b)])) walk(a[x], b[x], at + '/' + x, out); else if (JSON.stringify(a) !== JSON.stringify(b)) out.push(at); return out; };
    const moved = [...walk(parse(t[PED]), parse(after[PED]), '', []), ...walk(parse(t[SPAWN]), parse(after[SPAWN]), '', [])];
    const allowed = /0x4e97df33$|0x0c928991\/\$[xyz]$|0x0834e1d0$|0x72f469e2$|0x2118c848\/\$[xyz]$/;
    if (moved.some(x => !allowed.test(x))) bad.push(`${src}: fields other than model, position and heading changed: ${moved.filter(x => !allowed.test(x)).join(' ')}`);
    const again = K.place({ ...after }, K.START_PLACE[2]); if (Object.keys(again.texts).length) bad.push(`${src}: writing the spot twice changed ${Object.keys(again.texts).join(' ')}`);
    const off = K.skip(G, t, 'chapter 2', { dropAhead: true }); if (K.PLACED.some(h => h in off.texts) || off.report.place.applied || !off.report.place.was) bad.push(`${src}: without opts.place the player blocks changed or the report lacks who is there`);
  }
  const ch3 = K.skip(G, texts('LF'), 'chapter 3', { place: true }); if (ch3.report.place || K.PLACED.some(h => h in ch3.texts)) bad.push('chapter 3 start: place is only for chapter 2');
  const back = K.rewind(G, texts('CH3A'), 'chapter 2', { place: true }); if (back.report.place || K.PLACED.some(h => h in back.texts)) bad.push('going back to chapter 2: place must not apply');
  const lost = K.skip(G, Object.fromEntries(Object.entries(texts('LF')).filter(([h]) => h !== SPAWN)), 'chapter 2', { place: true });
  if (!lost.report.place.error || lost.report.place.applied || K.PLACED.some(h => h in lost.texts)) bad.push('a save without ScriptInitialSpawn: the skip should still run and report why it could not place');
}
console.log(bad.length ? `\nskiptest FAILED (${bad.length}):\n  ` + bad.join('\n  ') : '\nskiptest ok');
process.exitCode = bad.length ? 1 : 0;

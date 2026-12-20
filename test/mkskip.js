// node test/mkskip.js <source container dir> <target> <out root> [--slot SARC00NN] [--label TEXT] [--ending A|B] [--pass] [--no-epilogue] [--drop-ahead] [--place]
// node test/mkskip.js --selftest
//   Skips the story of a save with storyskip.js (target: a content node hex, a mission id, 'chapter N' or 'end') and writes
//   <out root>/<slot>~<fnv1a64(slot)>/v1/{0,1,manifest} the way VIctory stores a container. The out root must be a folder
//   directly under H:/GTA6/save-backups/skip-candidates; nothing is overwritten and the source is only read. The built
//   container is re-opened from its bytes and checked before anything is written: only the story fields may differ from
//   the source (flowdiff field model), storyskip's own invariants hold, and the files read back.
//   Header: label (--label, default 'Skip <target>'), +0x158 = story % (total % once the story is complete, as the game
//   writes it), +0x154 = StorySkip.menuWord (story and total %, the last mission's index where storyflow.json knows it),
//   +0x20 = now (the game opens the story save with the newest time). --drop-ahead removes completion records still
//   ahead of the story after the skip (the page's default). --place (target 'chapter 2'): also makes Lucia the active character at the
//   chapter's own start spot (PlayerPed and ScriptInitialSpawn, the page's default).
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), os = require('os'), C = require('../savecore.js'), D = require('./flowdiff.js');
const K = require('../storyskip.js');
const ROOT = path.resolve('H:/GTA6/save-backups/skip-candidates');
const hex = h => (h >>> 0).toString(16).padStart(8, '0');
const ALLOWED = ['label', 'slot', 'header +0x154', 'header +0x158', 'header time', 'in progress', 'finished', 'content GUIDs', 'completion', 'tokens',
  'persistent flag', 'Discovery', 'DiscoveryOrder', 'stat 702d5a0c', 'stat 88b7a27f', 'stat story %', 'stat total %'];

const loadG = () => K.load(JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'storyflow.json'), 'utf8')));
const openDir = d => C.openContainer(new Uint8Array(fs.readFileSync(path.join(d, '0'))), new Uint8Array(fs.readFileSync(path.join(d, '1'))));
const textsOf = c => Object.fromEntries(c.jsav.entries.map(e => [hex(e.hash), e.text]));

// Applies a skip result to a copy of the container and returns the built blobs.
function build(src, r, slot, label, G = loadG(), time = Math.floor(Date.now() / 1000)) {
  const c = openDir(src);
  for (const e of c.jsav.entries) { const t = r.texts[hex(e.hash)]; if (t !== undefined) e.text = t; }
  c.b0.fill(0, 0x128, 0x150); c.b0.set(new TextEncoder().encode(slot), 0x128);
  c.newLabel = label; c.newCompletion = r.report.headerPct; c.newTime = time;
  c.newMenuWord = K.menuWord(G, new DataView(c.b0.buffer, c.b0.byteOffset).getUint32(0x154, true), r.report).word;
  return C.buildContainer(c);
}

function check(G, src, r, b0, b1, slot, label) {
  const bad = [], ok = (c, m) => { if (!c) bad.push(m); };
  const back = C.openContainer(b0, b1), A = D.read(openDir(src)), B = D.read(back), d = D.diff(A, B);
  ok(back.slot === slot && back.label === label, 'slot / label do not read back');
  const u = (b, o) => new DataView(b.buffer, b.byteOffset).getUint32(o, true), w = K.menuWord(G, A.w154, r.report).word;
  ok(u(back.b1, 0x10) === u(back.b0, 0x20) && u(back.b0, 0x20) >= u(openDir(src).b0, 0x20), 'header time not mirrored in blob 1 or older than the source');
  ok(B.w154 === w && u(back.b1, 0x18) === w, 'header +0x154 is not StorySkip.menuWord or not mirrored in blob 1 +0x18');
  const allowed = ALLOWED.concat(r.report.place?.applied ? K.PLACED.map(h => 'block ' + h) : []);   // --place: the two player blocks
  for (const f of new Set(d.map(x => x.f))) ok(allowed.includes(f), 'unintended change: ' + d.filter(x => x.f === f).map(x => x.s).slice(0, 3).join(' | '));
  const t = textsOf(back);
  for (const [h, s] of Object.entries(r.texts)) ok(t[h] === s, `block ${h} is not what storyskip wrote`);
  for (const [h, s] of Object.entries(textsOf(openDir(src)))) if (!(h in r.texts)) ok(t[h] === s, `block ${h} changed`);
  for (const p of K.verify(G, t, textsOf(openDir(src)))) bad.push(p);
  return { bad, d };
}

function main(argv) {
  const a = [...argv], opt = (k, dflt) => { const i = a.indexOf(k); if (i < 0) return dflt; const v = a[i + 1]; a.splice(i, 2); return v; };
  const flag = k => { const i = a.indexOf(k); if (i >= 0) a.splice(i, 1); return i >= 0; };
  const slot = opt('--slot', 'SARC0009'), ending = opt('--ending', 'A'), pass = flag('--pass'), noEpi = flag('--no-epilogue'), drop = flag('--drop-ahead'), place = flag('--place');
  const [src, target, out] = a, label = opt('--label', undefined) ?? `Skip ${target}`;
  if (!src || !target || !out) { console.log('usage: node test/mkskip.js <source dir> <target> <out root> [--slot SARC00NN] [--label TEXT] [--ending A|B] [--pass] [--no-epilogue] [--drop-ahead] [--place] | --selftest'); process.exit(1); }
  if (!/^SARC\d{4}$/.test(slot)) throw new Error('slot must look like SARC0009');
  const outR = path.resolve(out);
  if (path.dirname(outR).toLowerCase() !== ROOT.toLowerCase()) throw new Error('out root must be a folder directly under ' + ROOT);
  if (path.resolve(src).toLowerCase().startsWith(outR.toLowerCase())) throw new Error('the source lies inside the out root');
  let h = 0xcbf29ce484222325n; for (const x of Buffer.from(slot)) h = ((h ^ BigInt(x)) * 0x100000001b3n) & 0xffffffffffffffffn;
  const cont = path.join(outR, `${slot}~${h.toString(16).padStart(16, '0')}`), dir = path.join(cont, 'v1');
  if (fs.existsSync(cont)) throw new Error(cont + ' exists: not overwriting');
  const G = loadG(), r = K.skip(G, textsOf(openDir(src)), target, { ending, passTarget: pass, epilogue: !noEpi, dropAhead: drop, place });
  const { b0, b1 } = build(src, r, slot, label, G), { bad, d } = check(G, src, r, b0, b1, slot, label);
  const R = r.report;
  console.log(`target: ${R.target}; chapter ${R.chapter}; ${R.passes.length} results, ${R.pushes.length} world pushes, ${R.holds.length} held`);
  console.log(`in progress ${R.active[0]} -> ${R.active[1]}, finished ${R.finished[0]} -> ${R.finished[1]}; completions +${R.completionsAdded.length} -${R.completionsRemoved.length}; story % ${R.storyPct.toFixed(2)}; stat 702d5a0c ${R.stat702}`);
  console.log('records ahead of the story in the source:', R.aheadRecords.join(' ') || '-', '| removed:', R.completionsRemoved.join(' ') || '-');
  console.log('results:', R.passes.map(p => `${p.node}:${p.code}`).join(' '));
  console.log('tokens +' + R.tokensAdded.length, '-' + R.tokensRemoved.join(' -'), '| flags', R.flags.join(' ') || '-', '| GUIDs +' + R.guidsAdded.length);
  console.log('on offer:', R.onOffer.join('; '));
  console.log('stateful gates pushed (their own save records not written):', R.statefulPushed.join(', ') || '-');
  console.log('stateful nodes in progress at the end:', R.statefulInProgress.join(', ') || '-');
  for (const x of d) if (!x.s.startsWith('  ')) console.log('  ' + x.s);
  if (bad.length) throw new Error('verification failed, nothing written:\n  ' + bad.slice(0, 40).join('\n  '));
  const str = s => { const b = Buffer.from(s), n = Buffer.alloc(4); n.writeUInt32LE(b.length); return Buffer.concat([n, b]); };
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, '0'), b0); fs.writeFileSync(path.join(dir, '1'), b1);
  fs.writeFileSync(path.join(dir, 'manifest'), Buffer.concat([str(slot), str(slot), str('Save Game Data'), str('Save Game Header')]));
  const back = openDir(dir);
  if (!Buffer.from(back.b0).equals(Buffer.from(b0)) || !Buffer.from(back.b1).equals(Buffer.from(b1))) throw new Error('written files do not read back');
  fs.writeFileSync(path.join(outR, 'report.json'), JSON.stringify(R, null, 1));
  console.log(`verified and wrote ${dir} (report: ${path.join(outR, 'report.json')})`);
}

// The checks must pass on a real skip and catch tampered copies; a skip to a target already reached changes nothing.
function selftest() {
  const LF = D.SP + '/eg/editor/saves/0009000000000001/00000000-0000-0000-0000-00007952987a/SARC0015~f3ad35e1a05a7da0/v92';
  const G = loadG(), T = textsOf(openDir(LF)); let fails = 0;
  const say = (pass, name, extra = '') => { fails += !pass; console.log(`${pass ? 'ok  ' : 'FAIL'} ${name}${extra}`); };
  const r = K.complete(G, T, '3A0F4AB6', 0), x = build(LF, r, 'SARC0009', 'selftest');
  say(!check(G, LF, r, x.b0, x.b1, 'SARC0009', 'selftest').bad.length, 'Pipework complete: built container passes every check');
  const tamper = (name, f) => {
    const c = C.openContainer(x.b0, x.b1), e = c.jsav.entries.find(e => hex(e.hash) === f[0]); e.text = f[1](e.text);
    const y = C.buildContainer(c), bad = check(G, LF, r, y.b0, y.b1, 'SARC0009', 'selftest').bad;
    say(bad.length > 0, name, ` (${bad.length} problems: ${bad.join(" | ")})`);
  };
  tamper('in-progress order swapped', ['d9851844', t => { const o = D.parse(t), l = D.unwrap(o)['$0xb1c573d9']['$0xaabfe8db']; [l[0], l[1]] = [l[1], l[0]]; return JSON.stringify(o); }]);
  tamper('holder token dropped', ['8496351d', t => { const o = D.parse(t), l = D.unwrap(o)['$0x87fcfc4b'];
    const S = K.read(G, textsOf(C.openContainer(x.b0, x.b1))), hold = [...S.active.keys()].map(n => G.holderTok.get(n)).find(Boolean);
    l.splice(l.findIndex(e => parseInt(e['$0x964561c1']['$data'], 16) === hold), 1); return JSON.stringify(o); }]);
  tamper('other block changed', ['029bbf82', t => t.replace(/:15\}/, ':16}')]);
  // D3: the Lab Fees save's 4 hand-added records (Ocean Beach, Party Hard, Adventures in Babysitting, Child's Play) are ahead of
  // the story; a chapter 2 skip with dropAhead removes exactly them, and the % follows the 23 records left
  const HAND = ['2625203a', '766ee092', '87ea06e1', 'f8869e20'], d = K.skip(G, T, 'chapter 2', { dropAhead: true }), dx = build(LF, d, 'SARC0009', 'selftest', G);
  say(d.report.completionsRemoved.slice().sort().join() === HAND.join() && d.report.aheadRecords.slice().sort().join() === HAND.join() &&
    Math.abs(d.report.storyPct - Math.fround(0.99 * 23)) < 1e-6 && !check(G, LF, d, dx.b0, dx.b1, 'SARC0009', 'selftest').bad.length,
    'chapter 2 with dropAhead removes exactly the 4 hand-added records', ` (${d.report.completionsRemoved.join(' ')}; story % ${d.report.storyPct})`);
  // D1 / D2: the time goes to blob 0 +0x20 and blob 1 +0x10; +0x154 bits 15-8 the last mission's index (Discharge Time = 21)
  const u = (b, o) => new DataView(b.buffer, b.byteOffset).getUint32(o, true), y = build(LF, d, 'SARC0009', 'selftest', G, 1234567890);
  say(u(y.b0, 0x20) === 1234567890 && u(y.b1, 0x10) === 1234567890 && (u(y.b0, 0x154) >>> 8 & 0xff) === 21 && u(y.b1, 0x18) === u(y.b0, 0x154),
    'header time and the load-menu word (Discharge Time = 21) written to both blobs', ` (${u(y.b0, 0x154).toString(16)})`);
  // place: chapter 2 with Lucia at the chapter's own spot builds, passes every check with the two player blocks allowed, and the same
  // container fails the check when it was made without place (those two blocks then count as an unintended change)
  const pl = K.skip(G, T, 'chapter 2', { dropAhead: true, place: true }), px = build(LF, pl, 'SARC0009', 'selftest', G), pc = check(G, LF, pl, px.b0, px.b1, 'SARC0009', 'selftest');
  say(pl.report.place.applied && K.PLACED.every(h => h in pl.texts) && !pc.bad.length, 'chapter 2 with place: Lucia at the start spot, every check passes', pc.bad.length ? ' (' + pc.bad.join(' | ') + ')' : '');
  say(check(G, LF, d, px.b0, px.b1, 'SARC0009', 'selftest').bad.some(m => /unintended change: block (e528fe31|ec2a7ce9)/.test(m)), 'a placed container is refused when the skip did not ask for it');
  let again; try { again = K.skip(G, T, '3A0F4AB6'); } catch (e) { again = e; }
  say(again && again.texts && !Object.keys(again.texts).length, 'skip to a mission already on offer changes nothing');
  let refused; try { K.skip(G, T, 'mtl_wake', { passTarget: false }); K.skip(G, T, 'int_prolo'); } catch (e) { refused = e.message; }
  say(/already done|can no longer/.test(refused || ''), 'a mission already done is refused', ` (${refused})`);
  console.log(fails ? `selftest FAILED (${fails})` : 'selftest ok'); process.exitCode = fails ? 1 : 0;
}

if (require.main === module) { if (process.argv[2] === '--selftest') selftest(); else main(process.argv.slice(2)); }
module.exports = { build, check, textsOf, openDir, loadG };

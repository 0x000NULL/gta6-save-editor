// node test/rewindtest.js: going back in the story (StorySkip.rewind). From saves the game wrote later in the story, a rewind
// to an earlier target must leave the same story state as the forward skip from the game's first autosave (larp's Prologue)
// to that target, in every part the story graph and the pass hook own; everything else in the six blocks stays as it was.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js'), S = require('../storyskip.js');
const G = S.load(JSON.parse(fs.readFileSync(path.join(__dirname, '../storyflow.json'), 'utf8')));
const BK = 'H:/GTA6/save-backups', hx = h => (h >>> 0).toString(16).padStart(8, '0');
const textsOf = dir => {
  const v = /[\\/]v\d+$/.test(dir) || fs.existsSync(path.join(dir, '0')) ? dir : path.join(dir, fs.readdirSync(dir).filter(x => /^v\d+$/.test(x)).sort((a, b) => b.slice(1) - a.slice(1))[0]);
  const c = C.openContainer(new Uint8Array(fs.readFileSync(path.join(v, '0'))), new Uint8Array(fs.readFileSync(path.join(v, '1'))));
  return { label: c.label, texts: Object.fromEntries(c.jsav.entries.map(e => [hx(e.hash), e.text])) };
};
const story = dir => { const f = fs.readdirSync(dir).find(x => /^SARC/.test(x)); return f ? path.join(dir, f) : dir; };
const PRO = textsOf(`${BK}/larp-saves-20261207-before-ch5/saves/0009000000000001/00000000-0000-0000-0000-00007952987a/SARC0015~f3ad35e1a05a7da0/v1`);
const LATER = [`${BK}/larp-ch5free-autosave-20261207`, `${BK}/tests-20261202/cand-final-ch3-real-autosave-010331`, `${BK}/tests-20261202/cand-end-autosave-173136`];
const owned = t => { const o = S.startOf(G, t); delete o.activeRaw; return o; };
let fail = 0;
const ok = (c, m) => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) fail++; };

for (const target of ['chapter 2', 'chapter 3', 'Lab Fees']) {
  const fwd = S.skip(G, PRO.texts, target), want = owned({ ...PRO.texts, ...fwd.texts });
  for (const dir of LATER) {
    const L = textsOf(story(dir));
    let r;
    try { r = S.rewind(G, L.texts, target); } catch (e) { ok(false, `${L.label} -> ${target}: ${e.message}`); continue; }
    const after = { ...L.texts, ...r.texts }, got = owned(after);
    const diff = Object.keys(want).filter(k => JSON.stringify(want[k]) !== JSON.stringify(got[k]));
    ok(!diff.length, `${L.label} -> ${target}: the story state equals the forward skip from the Prologue` + (diff.length ? ` (differs: ${diff.join(', ')})` : ''));
    // the parts nobody owns are untouched: the blocks outside the six, and within them what is not the story's
    const outside = Object.keys(L.texts).filter(h => !Object.values(S.BLOCK).includes(h) && after[h] !== L.texts[h]);
    ok(!outside.length && Object.keys(r.texts).every(h => Object.values(S.BLOCK).includes(h)), `${L.label} -> ${target}: only the six story blocks change`);
    const S0 = S.read(G, L.texts), S1 = S.read(G, after), filt = c => G.filt.has(c);
    const kept = S0.completions.filter(c => !filt(c) && !Object.values(G.backfill).flat().includes(c));
    ok(kept.every(c => S1.completions.includes(c)), `${L.label} -> ${target}: the ${kept.length} completion records that are not the story's stay`);
    ok(r.report.rewind && r.report.completionsRemoved.length > 0, `${L.label} -> ${target}: ${r.report.completionsRemoved.length} story records removed, ${r.report.passes.length} passes from the start`);
  }
}
// the end save gone back to chapter 2, rebuilt as the page does, for gamecheck.py (test/out-story-rewind-{0,1})
{
  const dir = story(LATER[2]), c = C.openContainer(new Uint8Array(fs.readFileSync(path.join(dir, '0'))), new Uint8Array(fs.readFileSync(path.join(dir, '1'))));
  const texts = Object.fromEntries(c.jsav.entries.map(e => [hx(e.hash), e.text])), r = S.rewind(G, texts, 'chapter 2');
  c.jsav.entries.forEach(e => { const t = r.texts[hx(e.hash)]; if (t !== undefined) e.text = t; });
  c.newTime = Math.floor(Date.now() / 1000); c.newLabel = r.report.label; c.newCompletion = r.report.headerPct;
  const out = C.buildContainer(c), back = C.openContainer(out.b0, out.b1);
  ok(back.jsav.entries.every(e => (r.texts[hx(e.hash)] ?? texts[hx(e.hash)]) === e.text), 'the rewound end save rebuilds and reads back as written');
  fs.writeFileSync(path.join(__dirname, 'out-story-rewind-0'), out.b0); fs.writeFileSync(path.join(__dirname, 'out-story-rewind-1'), out.b1);
}
console.log(fail ? `rewindtest FAILED (${fail})` : 'rewindtest ok');
process.exitCode = fail ? 1 : 0;

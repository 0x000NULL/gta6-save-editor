// node test/modded.js <built editor.html> <saves dir> [saves dir a modded game wrote]
// Saves where a mod put blobs of its own beside the game's two: the manifest says which files are the game's. The first dir's
// story and settings saves are copied (in memory) with made-up blobs before, between and after the game's; the page has to
// open them, write the edits back under the same numbers and leave every other file alone, as a zip and into a folder.
// A second dir is opened as it is. Leaves test/out-story-modded-{0,1} for gamecheck.py.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js'), { launch } = require('./cdp.js');
const [page, root, real] = process.argv.slice(2);
let fail = 0; const ok = (c, m) => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) fail++; };
const DATA = 'Save Game Data', HEADER = 'Save Game Header', num = n => { const b = Buffer.alloc(4); b.writeUInt32LE(n); return b; };
const manifest = (...names) => Buffer.concat(names.flatMap(s => [num(Buffer.byteLength(s)), Buffer.from(s)]));

// the manifest reader
const at = m => { const n = C.blobNumbers(m); return `${n.data},${n.header}`; }, good = manifest('S', 'S', 'mod a', 'mod b', DATA, HEADER, 'mod c');
for (const [m, want, what] of [[manifest('S', 'S', DATA, HEADER), '0,1', 'the game\'s own'], [good, '2,3', 'two blobs before, one after'], [manifest('S', 'S', HEADER, 'mod', DATA), '2,0', 'the header first'],
  [manifest('S', 'S', ...Array(10).fill('mod'), DATA, HEADER), '10,11', 'numbers with two digits'], [undefined, '0,1', 'no manifest'], [Buffer.alloc(0), '0,1', 'an empty one'],
  [good.subarray(0, -1), '0,1', 'cut off in a name'], [Buffer.concat([good, Buffer.from([1, 0])]), '0,1', 'cut off in a length'], [manifest('S', 'S', 'mod', DATA), '0,1', 'no header named'],
  [manifest('S', 'S', 'mod', DATA, HEADER, DATA), '0,1', 'the data named twice'], [manifest('S', 'T', 'mod', DATA, HEADER), '0,1', 'two container names'],
  [Buffer.concat([manifest('S', 'S', 'mod', DATA, HEADER), Buffer.from([255, 255, 255, 255])]), '0,1', 'a length past the end']])
  ok(at(m && new Uint8Array(m)) === want, `manifest, ${what}: ${at(m && new Uint8Array(m))}`);

const read = root => { const out = {};
  for (const d of fs.readdirSync(root)) for (const v of fs.readdirSync(path.join(root, d))) for (const f of fs.readdirSync(path.join(root, d, v))) out[`saves/${d}/${v}/${f}`] = fs.readFileSync(path.join(root, d, v, f));
  return out; };
const b64 = files => JSON.stringify(Object.fromEntries(Object.entries(files).map(([k, v]) => [k, v.toString('base64')])));
// every container gets 5 blobs: mod, mod, data, mod, header, and then 6 more, so there is a 10
const made = {}, plain = read(root), junk = k => Buffer.from(Array.from({ length: 40 + k }, (_, i) => (i * 7 + k * 13) & 255));
for (const [p, v] of Object.entries(plain)) { const dir = p.slice(0, p.lastIndexOf('/')), f = p.slice(dir.length + 1);
  if (f === '0') made[`${dir}/2`] = v; else if (f === '1') made[`${dir}/4`] = v; else if (f !== 'manifest') made[p] = v; else {
    const name = dir.split('/')[1].split('~')[0]; made[p] = manifest(name, name, 'mod 0', 'mod 1', DATA, 'mod 3', HEADER, ...[5, 6, 7, 8, 9, 10].map(k => 'mod ' + k));
    for (const k of [0, 1, 3, 5, 6, 7, 8, 9, 10]) made[`${dir}/${k}`] = junk(k); } }

(async () => {
  const b = await launch(9341);
  const open = async files => { await b.send('Page.navigate', { url: 'file:///' + path.resolve(page).replace(/\\/g, '/') });
    for (let i = 0; i < 100 && !await b.evaluate("typeof load === 'function' && document.readyState === 'complete'").catch(() => false); i++) await new Promise(r => setTimeout(r, 100));
    await b.evaluate(`window.__F = ${b64(files)}; window.__open = () => load(new Map(Object.entries(__F).map(([k, v]) => [k, Uint8Array.from(atob(v), c => c.charCodeAt(0))]))); __open(); 1`); };
  // changes one number in the story save, and one switch in the settings if there are any
  const EDIT = `const flip = (r, t, f) => { let hit; const walk = n => { if (hit) return; if (n.t === 'o') n.vals.forEach(walk); else if (n.t === 'a') n.items.forEach(walk); else if (f(n)) hit = n; };
      const d = r.docs.find(d => { hit = null; walk(d.root); return hit; }); d.set(hit, t(d.literal(hit))); };
    const same = (x, y) => x.length === y.length && x.every((v, i) => v === y[i]);
    flip(STORY, v => String((+v + 1) % 100), n => n.t === 'n'); const S = CONTS.find(r => r.c.kind === 'settings' && r.docs); if (S) flip(S, v => v === 'true' ? 'false' : 'true', n => n.t === 'b');`;
  const run = async (files, what, keep) => {
    await open(files);
    const r = await b.evaluate(`(async () => { ${EDIT}
      const { out, settingsOnly, changed } = await buildOutputs(), diff = m => [...m].filter(([p, v]) => !same(v, OPENED.get(p))).map(x => x[0]).sort();
      const text = STORY.docs.map(d => d.result()), again = new Map([...out, ...settingsOnly]), want = changed.flatMap(r => [r.p0, r.p1]).sort(), ownDir = p => S && p.startsWith(S.dir + '/');
      const res = { n: CONTS.length, story: [STORY.p0, STORY.p1], S: !!S, zip: diff(out), zipWant: want.filter(p => !ownDir(p)), zipAll: out.size === OPENED.size, set: diff(settingsOnly), setWant: want.filter(ownDir), setAll: settingsOnly.size === [...OPENED.keys()].filter(ownDir).length };
      const b = p => { let s = ''; for (const x of out.get(p)) s += String.fromCharCode(x); return btoa(s); }; res.b0 = b(STORY.p0); res.b1 = b(STORY.p1);
      load(again); res.back = STORY.docs.every((d, k) => d.orig === text[k]);
      // the same edit written into a folder, which is kept in memory
      __open(); { ${EDIT} const disk = new Map(OPENED), start = OPENED; HANDLES = new Map([...disk.keys()].map(p => [p, { createWritable: async () => ({ write: async x => { disk.set(p, x.slice()); }, close: async () => {} }), getFile: async () => new Blob([disk.get(p)]) }]));
        BACKED = KEPT = true; await writeEdited(true, OPENED, TORN); res.said = $('status').textContent; res.disk = [...disk].filter(([p, v]) => !same(v, start.get(p))).map(x => x[0]).sort(); res.diskWant = want; res.diskAll = disk.size === start.size; }
      return res; })()`);
    const j = JSON.stringify, own = x => j(x.map(p => p.split('/').slice(-3).join('/')));
    ok(r.n > 0, `${what}: opens, ${r.n} container(s), the story save is ${own(r.story)}`);
    ok(j(r.zip) === j(r.zipWant) && r.zip.length && r.zipAll, `${what}: the zip changes only the game's files: ${own(r.zip)}`);
    if (r.S) ok(j(r.set) === j(r.setWant) && r.set.length && r.setAll, `${what}: the settings zip has the whole container and changes only the game's files: ${own(r.set)}`);
    ok(r.back, `${what}: the result opens again with the edits`);
    ok(/^Done/.test(r.said) && j(r.disk) === j(r.diskWant) && r.diskAll, `${what}: a write into the folder changes only the game's files: ${own(r.disk)}`);
    if (keep) { fs.writeFileSync(keep + '-0', Buffer.from(r.b0, 'base64')); fs.writeFileSync(keep + '-1', Buffer.from(r.b1, 'base64')); }
    return r;
  };
  try {
    await b.send('Runtime.enable'); await b.send('Page.enable');
    const m = await run(made, 'made-up modded save', path.join(__dirname, 'out-story-modded'));
    ok(m.story[0].endsWith('/2') && m.story[1].endsWith('/4'), 'made-up modded save: the save is file 2, its header file 4');
    const p = await run(plain, 'the same save without a mod');
    ok(p.n === m.n && p.story[0].endsWith('/0') && p.story[1].endsWith('/1'), 'the same save without a mod: files 0 and 1');
    // no manifest: 0 and 1, and an error that names the file when 0 is a mod's
    await open(Object.fromEntries(Object.entries(plain).filter(([k]) => !k.endsWith('/manifest'))));
    ok(await b.evaluate('CONTS.length') === p.n, 'no manifest: files 0 and 1 open as before');
    const bad = await b.evaluate(`(() => { const m = new Map([['saves/SARC0000~0123456789abcdef/v1/0', new Uint8Array(500)], ['saves/SARC0000~0123456789abcdef/v1/1', new Uint8Array(500)]]); try { load(m); return ''; } catch (e) { return e.message; } })()`);
    ok(/v1\/0: this is not a save the game wrote/.test(bad), 'a file that is no save is named: ' + bad);
    if (real) await run(read(real), 'a save from a modded game');
  } catch (e) { ok(false, 'stopped: ' + e.message); } finally { b.close(); }
  process.exitCode = fail ? 1 : 0;
})();

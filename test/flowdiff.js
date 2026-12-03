// node test/flowdiff.js <dir A> <dir B>   field-level diff of two story saves (folders holding 0 and 1) for what a story
//   skip touches: ScriptFlow (header, in-progress Id / ActivationCount / mask, finished, ContentId GUIDs), completions,
//   ContentTags tokens, ScriptContentPersistent flags and ints, Discovery FlagState and order, the pass stats, header
//   +0x154 / +0x158; one line for every other block whose text differs. Fields: research/pso/findings/save.md 2-7, 10, 14.
// node test/flowdiff.js --selftest        the four real passes (Gone Fishing .. Lab Fees) must show what save.md documents.
// Also a module: read(container) -> fields, diff(fieldsA, fieldsB) -> [{f: field, s: line}] (item lines start with 2 spaces).
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../savecore.js');

// Lossless parse: numbers keep their source text (int64 stats, '0.000000' floats), so JSON.stringify gives the text back.
const parse = t => JSON.parse(t, (k, v, x) => typeof v === 'number' ? JSON.rawJSON(x.source) : v);
const num = v => v !== null && typeof v === 'object' && 'rawJSON' in v ? Number(v.rawJSON) : v;
const hex = v => (num(v) >>> 0).toString(16).padStart(8, '0');
const s32 = h => parseInt(h, 16) | 0;
const N = h => h.toUpperCase();                         // node ids are printed upper case, hashes lower case
const BLOCK = { flow: 0xd9851844, comp: 0x5299e475, tags: 0x8496351d, cp: 0xc5c89169, disc: 0x940e954d, stats: 0x0635cbd9 };
const NAME = { flow: 'ScriptFlow', comp: 'ScriptGameCompletion', tags: 'ContentTags', cp: 'ScriptContentPersistent', disc: 'Discovery', stats: 'Stats_2' };
const STORY = '5b5eeffe';                               // stat scope story000 = joaat('story000')
// keys of each block that the fields below cover; the rest of the block is compared whole
const COVERED = { comp: ['$0x7ed0c5af'], tags: ['$0x87fcfc4b'], cp: ['$0x7e28a2a9', '$0x0924889d'], disc: ['$0xe7c7e525', '$0x84a65919'] };
const FLOW_COVERED = ['$0x34a340f1', '$0xaabfe8db', '$0xe528edb8', '$0x93206268'];
const STAT_TABLES = ['$0x50983a95', '$0x592f1d24', '$0xe93457ea'];   // stat name, sub key and scope hash tables

const openDir = d => C.openContainer(new Uint8Array(fs.readFileSync(path.join(d, '0'))), new Uint8Array(fs.readFileSync(path.join(d, '1'))));
const entry = (c, h) => c.jsav.entries.find(e => e.hash === h);
// block text -> its body: strip the save-block wrapper and the block name, then the script block's $0x45a134ec
const unwrap = o => { const w = Object.values(Object.values(o)[0])[0]; return w['$0x45a134ec'] || w; };
const without = (o, keys) => { const r = { ...o }; for (const k of keys) delete r[k]; return r; };

// Stats_2: per value type a group of parallel arrays (name index, sub-key index, scope index, value) -> 'name.sub@scope'
function statRows(o) {
  const [A, B, S] = STAT_TABLES.map(k => (o[k]['$data'] || []).map(hex));
  const rows = new Map();
  for (const [g, v] of Object.entries(o)) {
    if (!v || !v['$0x92f37a48']) continue;
    const [a, b, s] = ['$0x92f37a48', '$0x4d20ff5b', '$0x46be9d78'].map(k => v[k]['$data'] || []);
    const val = v['$0x450ce2f0']['$data'] || v['$0x450ce2f0'];          // bool values are a plain array
    for (let i = 0; i < a.length; i++) {
      let key = `${A[num(a[i])]}.${B[num(b[i])]}@${S[num(s[i])]}`;
      if (rows.has(key)) key += '/' + g;
      rows.set(key, { g, i, v: num(val[i]), raw: String(val[i] && val[i].rawJSON !== undefined ? val[i].rawJSON : val[i]) });
    }
  }
  return rows;
}

function read(c) {
  const x = {}, rest = {};
  for (const [k, h] of Object.entries(BLOCK)) { const e = entry(c, h); if (!e) throw new Error('no block ' + NAME[k]); x[k] = unwrap(parse(e.text)); }
  const fl = x.flow['$0xb1c573d9'], dv = new DataView(c.b0.buffer, c.b0.byteOffset);
  for (const k in COVERED) rest[k] = JSON.stringify(without(x[k], COVERED[k]));
  rest.flow = JSON.stringify({ ...x.flow, '$0xb1c573d9': without(fl, FLOW_COVERED) });
  rest.stats = JSON.stringify(Object.fromEntries(Object.entries(x.stats).filter(([k, v]) => !STAT_TABLES.includes(k) && !(v && v['$0x92f37a48']))));
  const kv = (l, k, v) => new Map(l.map(e => [e[k]['$data'].slice(2), num(e[v])]));
  return {
    w154: dv.getUint32(0x154, true), f158: dv.getFloat32(0x158, true), time: dv.getUint32(0x20, true), label: c.label, slot: c.slot, hdr: c.b0.slice(0, 0x170),
    flowHeader: fl['$0x34a340f1'],
    inp: fl['$0xaabfe8db'].map(e => [hex(e['$0xe30a73b2']), num(e['$0xfd24cf9c']), num(e['$0x7c27f103'] ?? 0)]),
    fin: fl['$0xe528edb8'].map(e => hex(e['$0xe30a73b2'])).filter(h => h !== '00000000'),   // an empty list is saved as one zero entry
    guids: fl['$0x93206268'].map(g => g['$0x7ba4461c']['$data']),
    comp: x.comp['$0x7ed0c5af'].map(e => [e['$0xea0ddfb4']['$data'].slice(2), num(e['$0x56a4ee91'])]),
    tags: new Map(x.tags['$0x87fcfc4b'].map(e => [e['$0x964561c1']['$data'].slice(2), `${num(e['$0xc4a17a2d'])},${num(e['$0x75ccd129'])}`])),
    tagCount: x.tags['$0x87fcfc4b'].length,
    flags: kv(x.cp['$0x7e28a2a9'], '$0x6098a50e', '$0xf4e53011'), ints: kv(x.cp['$0x0924889d'], '$0x6098a50e', '$0xf4e53011'),
    disc: kv(x.disc['$0xe7c7e525'], '$0xacec22be', '$0x56df0684'), discCount: x.disc['$0xe7c7e525'].length,
    order: x.disc['$0x84a65919'].map(e => e['$data'].slice(2)),
    stats: statRows(x.stats), rest,
    texts: new Map(c.jsav.entries.map(e => [hex(e.hash), e.text])),
  };
}

// header words the rebuild rewrites (sizes, checksum) or that have their own line (time, label, slot, +0x154, +0x158)
const HDR_OWN = o => (o >= 0x18 && o <= 0x20) || (o >= 0x28 && o < 0x150) || o === 0x154 || o === 0x158 || o === 0x160 || o === 0x168;

function diff(A, B) {
  const out = [], put = (f, s) => out.push({ f, s });
  const h8 = v => (v >>> 0).toString(16).padStart(8, '0'), m = v => v === undefined ? '-' : '0x' + v.toString(16);
  if (A.w154 !== B.w154) put('header +0x154', `header +0x154: ${h8(A.w154)} -> ${h8(B.w154)}`);
  if (A.f158 !== B.f158) put('header +0x158', `header +0x158: ${A.f158.toFixed(3)} -> ${B.f158.toFixed(3)}`);
  if (A.time !== B.time) put('header time', `header time +0x20: ${new Date(A.time * 1000).toISOString()} -> ${new Date(B.time * 1000).toISOString()}`);
  if (A.label !== B.label) put('label', `label: '${A.label}' -> '${B.label}'`);
  if (A.slot !== B.slot) put('slot', `slot: ${A.slot} -> ${B.slot}`);
  const ho = [];
  for (let o = 0; o < 0x170; o += 4) if (!HDR_OWN(o) && !A.hdr.subarray(o, o + 4).every((b, i) => b === B.hdr[o + i])) ho.push('+0x' + o.toString(16));
  if (ho.length) put('header other', `header other words differ: ${ho.join(' ')}`);
  if (JSON.stringify(A.flowHeader) !== JSON.stringify(B.flowHeader)) put('flow header', `flow header: ${JSON.stringify(A.flowHeader)} -> ${JSON.stringify(B.flowHeader)}`);

  const ia = new Map(A.inp.map(([n, c, k]) => [n, [c, k]])), ib = new Map(B.inp.map(([n, c, k]) => [n, [c, k]])), lines = [];
  for (const [n, v] of ib) if (!ia.has(n)) lines.push(`  in progress + ${N(n)} (${v[0]}, ${m(v[1])})`);
  for (const [n, v] of ia) if (!ib.has(n)) lines.push(`  in progress - ${N(n)} (${v[0]}, ${m(v[1])})`);
  for (const [n, v] of ia) { const w = ib.get(n); if (w && (w[0] !== v[0] || w[1] !== v[1])) lines.push(`  in progress ~ ${N(n)} (${v[0]}, ${m(v[1])}) -> (${w[0]}, ${m(w[1])})`); }
  if (lines.length || A.inp.length !== B.inp.length) {
    const cnt = p => lines.filter(l => l.startsWith('  in progress ' + p)).length;
    put('in progress', `in progress: ${A.inp.length} -> ${B.inp.length} (+${cnt('+')} -${cnt('-')} ~${cnt('~')})`);
    for (const l of lines) put('in progress', l);
  }
  const setDiff = (f, a, b, show) => {
    const sa = new Set(a), sb = new Set(b), add = b.filter(x => !sa.has(x)), del = a.filter(x => !sb.has(x));
    if (!add.length && !del.length) return;
    put(f, `${f}: ${a.length} -> ${b.length} (+${add.length} -${del.length})`);
    for (const x of add) put(f, `  ${f} + ${show(x)}`);
    for (const x of del) put(f, `  ${f} - ${show(x)}`);
  };
  setDiff('finished', A.fin, B.fin, N);
  setDiff('content GUIDs', A.guids, B.guids, x => x);
  const ca = A.comp.map(e => e.join(':')), cb = B.comp.map(e => e.join(':'));
  setDiff('completion', ca, cb, x => x.replace(/:1$/, ''));
  if (ca.length === cb.length && ca.every(x => cb.includes(x)) && ca.join() !== cb.join()) put('completion', 'completion: same entries, order differs');
  setDiff('tokens', [...A.tags.keys()], [...B.tags.keys()], x => x);
  for (const [t, v] of A.tags) if (B.tags.has(t) && B.tags.get(t) !== v) put('tokens', `  tokens ~ ${t} (${v}) -> (${B.tags.get(t)})`);
  const mapDiff = (f, a, b, show) => {
    for (const k of new Set([...a.keys(), ...b.keys()])) if (a.get(k) !== b.get(k)) put(f, `${f} ${k}: ${show(a.get(k))} -> ${show(b.get(k))}`);
  };
  mapDiff('persistent flag', A.flags, B.flags, v => v === undefined ? '-' : String(v));
  mapDiff('persistent int', A.ints, B.ints, v => v === undefined ? '-' : String(v));
  mapDiff('Discovery', A.disc, B.disc, m);
  if (A.order.join() !== B.order.join()) put('DiscoveryOrder', `DiscoveryOrder: [${A.order}] -> [${B.order}]`);

  const other = [];
  for (const k of new Set([...A.stats.keys(), ...B.stats.keys()])) {
    const a = A.stats.get(k), b = B.stats.get(k);
    if (a && b && a.raw === b.raw) continue;
    const [name, rest] = k.split('.'), [sub, scope] = rest.split('@'), sv = r => r ? r.raw : '-';
    if (name === '702d5a0c' && sub === '00000000' && scope === STORY)
      put('stat 702d5a0c', `stat 702d5a0c@story000: ${a ? '0x' + h8(a.v) : '-'} -> ${b ? '0x' + h8(b.v) : '-'}`);
    else if ((name === '88b7a27f' || name === '6c7628d0') && sub === '00000000') put('stat ' + name, `stat ${name}@${scope}: ${sv(a)} -> ${sv(b)}`);
    else if (name === 'd3526971' && sub === 'ae6e9c22' && scope === STORY) put('stat story %', `stat story % (d3526971.story@story000): ${sv(a)} -> ${sv(b)}`);
    else if (name === 'd3526971' && sub === '00000000' && scope === STORY) put('stat total %', `stat total % (d3526971@story000): ${sv(a)} -> ${sv(b)}`);
    else other.push(k);
  }
  if (other.length) put('stats other', `stats other: ${other.length} rows differ (${other.slice(0, 4).join(', ')}${other.length > 4 ? ', ...' : ''})`);
  for (const k in A.rest) if (A.rest[k] !== B.rest[k]) put('block ' + NAME[k], `block ${NAME[k]}: fields outside the ones above differ`);
  const covered = new Set(Object.values(BLOCK).map(h8));
  for (const h of new Set([...A.texts.keys(), ...B.texts.keys()])) {
    if (covered.has(h) || A.texts.get(h) === B.texts.get(h)) continue;
    const ta = A.texts.get(h), tb = B.texts.get(h);
    put('block ' + h, `block ${h}: ${ta === undefined ? 'only in B' : tb === undefined ? 'only in A' : `text differs (${ta.length} -> ${tb.length} chars)`}`);
  }
  return out;
}

module.exports = { parse, num, hex, s32, unwrap, statRows, read, diff, openDir, BLOCK, STORY };

// Real passes of the player's line and what findings/save.md (8, 13.3, 13.5, 14) documents for each.
const SP = process.env.SP || 'H:/GTA6/research-scratch';
module.exports.SP = SP;
const NZ = SP + '/newzip/saves/0009000000000001/00000000-0000-0000-0000-00007952987a';
const SAVES = {
  ch1: 'H:/GTA6/save-backups/chapter1-2026-11-30/SARC0015~f3ad35e1a05a7da0/v2',
  ow: 'H:/GTA6/save-backups/openworld-2026-11-30/SARC0015~f3ad35e1a05a7da0/v3',
  fwd: 'H:/GTA6/save-backups/test-slots/SARC0005~f3a9b9e1a0577515/v1',
  gearup: SP + '/e2e-saves/SARC0015~f3ad35e1a05a7da0/v70',
  scratch: NZ + '/SARC0001~f3a9b5e1a0576e49/v3',
  labfees: SP + '/eg/editor/saves/0009000000000001/00000000-0000-0000-0000-00007952987a/SARC0015~f3ad35e1a05a7da0/v92',
};
const PASSES = [
  ['Gone Fishing', 'ch1', 'ow', ['completion + 03da4607', 'in progress - 8584206E', 'tokens + d5ca3351', 'tokens + 2249a5a0',
    'stat 702d5a0c@story000: ', '-> 0x03da4607', 'stat 88b7a27f@03da4607: 0 -> 1', 'Discovery 03da4607: 0x140 -> 0x1c0']],
  ['Gear Up', 'fwd', 'gearup', ['completion + 5cb7db5c', 'in progress - 941FF956', 'tokens + 41052e0c', 'tokens + 598568a8',
    'tokens + c7dabc96', 'persistent flag 5001e083: - -> true', 'in progress ~ 175BEB0B (1, 0x0) -> (1, 0x4)',
    'Discovery 5ae70594: 0x140 -> 0x100', 'Discovery d244cb70: 0x100 -> 0x140', 'stat 702d5a0c@story000: 0x03da4607 -> 0x5cb7db5c']],
  ['Just a Scratch', 'gearup', 'scratch', ['completion + d244cb70', 'in progress - 1F918674', 'tokens + 2e8e0a97', 'tokens - 1ef87d70',
    'persistent flag 1ba8a055', 'persistent flag 81400c19', 'persistent int 8568687f', 'stat 702d5a0c@story000: 0x5cb7db5c -> 0xd244cb70']],
  ['Lab Fees', 'scratch', 'labfees', ['completion + 2d7d2164', 'in progress - AA6777D0', 'in progress + 4FE665EC (18, 0x0)',
    'tokens + 827e616c', 'tokens + 6d955702', 'tokens + a9f1591f', 'tokens + 84d9fb5e', 'tokens - 0c6c428e',
    'stat 702d5a0c@story000: 0xd244cb70 -> 0x2d7d2164', 'stat 88b7a27f@2d7d2164: 0 -> 1', 'Discovery 2d7d2164: 0x140 -> 0x1c0',
    'Discovery c8513199: - -> 0x140', 'header +0x154: 0c2c7900 -> 0c340500', 'content GUIDs']],
];

function selftest() {
  let bad = 0;
  const r = {};
  for (const [name, a, b, want] of PASSES) {
    r[a] = r[a] || read(openDir(SAVES[a])); r[b] = r[b] || read(openDir(SAVES[b]));
    const d = diff(r[a], r[b]), text = d.map(x => x.s).join('\n');
    // 'content GUIDs' is listed to be ABSENT: no pass changed the set (save.md 13.1)
    const miss = want.filter(w => w === 'content GUIDs' ? d.some(x => x.f === w) : !text.includes(w));
    const sorted = [r[b].inp.map(e => e[0]), r[b].fin, r[b].comp.map(e => e[0])].every(l => l.every((x, i) => !i || s32(l[i - 1]) < s32(x)));
    console.log(`${name}: ${d.filter(x => !x.s.startsWith('  ')).length} field lines; ${want.length - miss.length}/${want.length} documented changes found;` +
      ` lists in signed-id order: ${sorted}${miss.length ? '; MISSING: ' + miss.join(' | ') : ''}`);
    bad += miss.length + !sorted;
  }
  console.log(bad ? `selftest FAILED (${bad})` : 'selftest ok');
  process.exitCode = bad ? 1 : 0;
}

if (require.main === module) {
  const [a, b] = process.argv.slice(2);
  if (a === '--selftest') selftest();
  else if (!b) console.log('usage: node test/flowdiff.js <dir A> <dir B> | --selftest');
  else for (const x of diff(read(openDir(a)), read(openDir(b)))) console.log(x.s);
}

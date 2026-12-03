// node test/mkch2.js <source save dir> <candidate> <out root>      node test/mkch2.js --selftest <Lab Fees save dir>
//   candidate one | play | jump; out root = H:/GTA6/save-backups/ch2-candidates (the only folder it writes to).
//   Writes <out root>/<candidate>/<slot>~<fnv1a64>/v1/{0,1,manifest}, label 'Ch2 test <candidate>', only after the built
//   container passed every check below. Source: the real Lab Fees save (play / jump need exactly it).
// one:  Pipework (3A0F4AB6) result 0 delivered: flow lists, completion, tokens from research/pso/save_apply.py.
// play: route P of findings/ch2entry.md 4 (17 results played; wf1/ch2entry/routes.json + the sim state, counts included).
// jump: the state after the game's own jump to A03CE927 (wf1/solverorder/state_A03CE927.json, after the runner's immediate
//       behaviours) + its content tokens + the chapter fan-out tokens (ch2entry.md 3).
// All three also get what a real pass writes and is derivable (save.md 14.1, passwriter.md 6): completion entries sorted by
// signed id, stat 702d5a0c@story000 = last new completion, 88b7a27f@C = 1 where the row exists, Discovery[C] |= 0x80 where
// the entry exists, C off DiscoveryOrder. Tokens then follow the dd87b432 holder rule (save.md 7) and the game's list order
// (token & 0x1ff). play / jump also put mtl_wake on offer, as the Lab Fees pass did for the next mission (save.md 13.5).
// Left at the source value (not derivable, ch2entry.md 4 table 'no'): header +0x154 / +0x158 and the story % stats,
// 6c7628d0 mission times, the 456ae73c/03708456 counter (+1 on Gone Fishing and Lab Fees but not on the Prologue pass,
// save_passdelta.md), mission-script flags / ints / tokens, Discovery entries of the other content without an entry.
global.WBSIGN = require('../wbsign.js');
const fs = require('fs'), path = require('path'), os = require('os'), cp = require('child_process'), C = require('../savecore.js');
const D = require('./flowdiff.js');
const R = path.join(__dirname, '..', 'research', 'pso');
const SP = D.SP;                              // scratch folder with a47.json, flow/, wf1/ (env SP overrides)
const SLOT = { one: 'SARC0006', play: 'SARC0007', jump: 'SARC0008' };
const LF = '97d0c460';                        // SP/flow/97d0c460.json = the Lab Fees dump both routes were computed from
const PIPEWORK = '3A0F4AB6';                  // content node of Pipework (completion c8513199), FLOW.md story chain step 2
const FANOUT_ADD = ['b09393b7', '63f7f2eb', 'f5ed0a5f', 'cea793f5', 'd1181256'];   // 0FE54419 fan-out tokens, ch2entry.md 3
const FANOUT_DEL = ['01612dbb', 'b580be59'];  // FlowChapter1 + b580be59: their dd87b432 holders end at 17089703, ch2entry.md 3
const DONE = 0x80;                            // Discovery StateFlags bit set by _0xF7049FB4CE6EA969(name, 7) on a pass (ch2entry.md 2.5)
const MASKBITS = 0x1fff;                      // the 13 port bits of the fired-port mask (save.md 3, 08d17348:f_38bb2b)
const FLOW_VERSION = 4099, FLOW_ID = 0x5b5eeffe;   // the definition's ScriptFlow header: loads as a resume, no migrator (loadpath C1)
const COUNTERS = ['1868b8dd', 'd65a6753'];    // joins / merges: the only types whose ActivationCount passes 1 (save.md 4)
const MESSAGES = ['49269997', 'cb534cdb'];    // message nodes keep mask 4 = received while in progress (save.md 3)
const TARGET = 'a03ce927', MTL_WAKE = '3c9b93b4';   // node A03CE927 = content joaat('mtl_wake'), storymission (ch2entry.md)
const OFFER = 0x140;                          // Discovery "registered + on offer"; Lab Fees pass gave Pipework c8513199 this (save.md 13.5)
const TAG_BUCKET = 0x1ff;                     // ContentTags list order: token & 0x1ff ascending, older first in a bucket (all 21 dumps)
const HOLDER = 'dd87b432', HOLD_TOKEN = '7bf6dc5f';   // dd87b432 holds its 7bf6dc5f token exactly while in progress (save.md 7)
const SET_TOKEN = ['6e4a88bf', '6b2d33c9', 'dffe57d6'];   // other token writers: fea4e5f0 / cda832e2 set, content results (save.md 7)

// route P (play) runs mapdata_deps' sim through ch2entry_delta.route_p; jump reads the solver's saved state. 587765de nodes
// that ran add their GUID to the content set (save.md 13.1); new 8ea8f71f objectives get mask 0x88 / 0x08 by e64e0807 (save.md 3).
const PY = String.raw`
import sys, os, json, uuid
R, SP, mode, out = sys.argv[1:5]
sys.path.insert(0, R); os.environ['SP'] = SP
import save_apply as A
G = A.Graph(SP); lf = A.load(os.path.join(SP, 'flow', '97d0c460.json'))
mask8ea = lambda n: (0x88 if G.prop('e64e0807', n) else 0x08) if G.ty(n) == '8ea8f71f' else 0
ran = []
if mode == 'play':
    sys.argv = [sys.argv[0], SP]                         # ch2entry_delta reads SP from argv[1] when imported
    import ch2entry_delta as CD, mapdata_deps as MD, structure_sim as S
    ef = S.Sim.exit_fire
    def exit_fire(self, n, finish=False):
        if G.ty(int(n)) == '587765de': ran.append(int(n))
        return ef(self, n, finish)
    S.Sim.exit_fire = exit_fire
    ok, P = CD.route_p(MD.G(SP)); assert ok, 'route P did not reach A03CE927'
    act = {n: (c, lf['inp'][n][1] if n in lf['inp'] else mask8ea(n)) for n, c in P['active'].items()}
    fin = P['finished'] - {0}
else:
    s = json.load(open(os.path.join(SP, 'wf1', 'solverorder', 'state_A03CE927.json')))
    a = s['after_initialize']
    act = {int(n, 16): (c, m or mask8ea(int(n, 16))) for n, (c, m) in a['active'].items()}
    ran = [int(n, 16) for n in s['active'] if int(n, 16) not in act and G.ty(int(n, 16)) == '587765de']
    # shortcut: whether the game's jump replaces or merges the finished list is not known (ch2entry.md 4); merged here,
    # minus anything the jump left in progress (none today). Upgrade when a live 'flow finished' after a jump shows it.
    fin = ({int(n, 16) for n in a['finished']} | lf['fin']) - set(act)
guids = [str(uuid.UUID(bytes_le=bytes.fromhex(G.prop('f22c0512', n)))) for n in ran if G.prop('f22c0512', n)]
json.dump(dict(active=[[n, c, m] for n, (c, m) in act.items()], finished=sorted(fin), guids=guids), open(out, 'w'))
`;

const hx = n => (n >>> 0).toString(16).padStart(8, '0');
const bySigned = (a, b) => D.s32(a) - D.s32(b);
const sameList = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const bucket = t => parseInt(t, 16) & TAG_BUCKET;
// token -> whether one of its dd87b432 holders is in the in-progress id list
function held(G, inp) {
  const live = new Set(inp.map(e => e[0])), m = new Map();
  for (const [n, t] of G.hold) m.set(t, m.get(t) || live.has(n));
  return m;
}
function python(args, tmp) {
  const r = cp.spawnSync('python', ['-I', ...args], { cwd: tmp, env: { ...process.env, SP }, encoding: 'utf8', maxBuffer: 1 << 28 });
  if (r.status !== 0) throw new Error('python failed:\n' + (r.stdout || '').slice(-2000) + (r.stderr || ''));
}

// The intended state: lists, completions, tokens and the names of the content that passed.
function target(mode, src, tmp, G) {
  const a = D.read(src), T = {};
  if (mode === 'one') {
    fs.writeFileSync(path.join(tmp, 'src.json'), JSON.stringify({ blocks: src.jsav.entries.map(e => ({ hash: hx(e.hash), text: e.text })) }));
    python([path.join(R, 'save_apply.py'), path.join(tmp, 'src.json'), PIPEWORK + ':0', '--out', path.join(tmp, 'one.json')], tmp);
    const p = JSON.parse(fs.readFileSync(path.join(tmp, 'one.json')));
    if (p.notes.length) throw new Error('save_apply notes: ' + p.notes.join('; '));
    const flags = new Map(Object.entries(p.flags));
    if (flags.size !== a.flags.size || [...flags].some(([k, v]) => a.flags.get(k) !== v)) throw new Error('flag writes are not implemented');
    T.inp = p.in_progress.map(e => [e.Id.toLowerCase(), e.ActivationCount, e.mask]);
    T.fin = p.finished.map(n => n.toLowerCase());
    T.guidsAdd = p.content_guids.filter(g => !a.guids.includes(g));
    T.comp = p.completions;
    T.played = p.completions.filter(h => !a.comp.some(e => e[0] === h));
    if (T.played.length !== 1) throw new Error('expected one new completion, got ' + T.played.length);
    T.stat702 = T.played[0];
    T.tokAdd = p.tokens.filter(t => !a.tags.has(t)); T.tokDel = [...a.tags.keys()].filter(t => !p.tokens.includes(t));
  } else {
    const lf = JSON.parse(fs.readFileSync(path.join(SP, 'flow', LF + '.json'), 'utf8')).blocks;
    for (const h of [D.BLOCK.flow, D.BLOCK.comp, D.BLOCK.tags])         // the routes start from that dump: the source must match it
      if (lf.find(b => b.hash === hx(h)).text !== src.jsav.entries.find(e => e.hash === h).text) throw new Error(`source is not the Lab Fees save ${LF}`);
    python(['-c', PY, R, SP, mode, path.join(tmp, mode + '.json')], tmp);
    const s = JSON.parse(fs.readFileSync(path.join(tmp, mode + '.json')));
    const rt = JSON.parse(fs.readFileSync(path.join(SP, 'wf1', 'ch2entry', 'routes.json')))[mode === 'play' ? 'P' : 'J'];
    if (!rt.target_active) throw new Error('route does not reach A03CE927');
    T.inp = s.active.map(([n, c, m]) => [hx(n), c, m]);
    T.fin = s.finished.map(hx);
    T.guidsAdd = [...new Set(s.guids)].filter(g => !a.guids.includes(g));
    T.comp = rt.completion_list;
    if (!sameList(T.comp, [...new Set([...a.comp.map(e => e[0]), ...rt.completion_added])].sort(bySigned))) throw new Error('routes.json completions do not fit the source');
    T.played = rt.discovery_or_0x80;            // every content the route passed (J: not filtered, passwriter.md 6.2)
    T.stat702 = rt.stat_702d5a0c;               // the hook T3985.v7 keeps the last newly added id (ch2entry.md 2.3)
    T.tokAdd = mode === 'play' ? rt.tokens_added : [...rt.tokens_added, ...FANOUT_ADD];
    T.tokDel = FANOUT_DEL;
    if (!T.inp.some(e => e[0] === TARGET)) throw new Error('A03CE927 is not in progress');
    if (a.disc.has(MTL_WAKE)) throw new Error('source already has a Discovery entry for mtl_wake');
    T.offer = MTL_WAKE;
  }
  // the route token specs ignore the holder rule, so it is applied last; a token another property also writes is kept
  const tok = new Set([...a.tags.keys()].filter(t => !T.tokDel.includes(t)).concat(T.tokAdd));
  for (const [t, on] of held(G, T.inp)) if (on) tok.add(t); else if (!G.setTok.has(t)) tok.delete(t);
  T.tokAdd = [...tok].filter(t => !a.tags.has(t)); T.tokDel = [...a.tags.keys()].filter(t => !tok.has(t));
  T.inp.sort((x, y) => bySigned(x[0], y[0])); T.fin.sort(bySigned);
  return T;
}

// Writes T into the opened container. Edited blocks go through the lossless parse, so untouched values keep their text.
function apply(c, T) {
  const roots = new Map(), body = h => {
    if (!roots.has(h)) {
      const t = c.jsav.entries.find(e => e.hash === h).text, o = D.parse(t);
      if (JSON.stringify(o) !== t) throw new Error(`block ${hx(h)} does not round-trip`);
      roots.set(h, o);
    }
    return D.unwrap(roots.get(h));
  };
  const fl = body(D.BLOCK.flow)['$0xb1c573d9'];
  fl['$0xaabfe8db'] = T.inp.map(([n, k, m]) => ({ '$0xe30a73b2': D.s32(n), '$0xfd24cf9c': k, '$0x7c27f103': m }));
  fl['$0xe528edb8'] = (T.fin.length ? T.fin : ['00000000']).map(n => ({ '$0xe30a73b2': D.s32(n) }));
  for (const g of T.guidsAdd) fl['$0x93206268'].push({ '$0x7ba4461c': { '$data': g } });
  const cl = body(D.BLOCK.comp), old = new Map(cl['$0x7ed0c5af'].map(e => [e['$0xea0ddfb4']['$data'].slice(2), e]));
  cl['$0x7ed0c5af'] = T.comp.map(h => old.get(h) || { '$0xea0ddfb4': { '$data': '0x' + h }, '$0x56a4ee91': 1 });
  const tg = body(D.BLOCK.tags), tid = e => e['$0x964561c1']['$data'].slice(2);
  tg['$0x87fcfc4b'] = tg['$0x87fcfc4b'].filter(e => !T.tokDel.includes(tid(e)));
  for (const t of T.tokAdd) if (!tg['$0x87fcfc4b'].some(e => tid(e) === t))
    tg['$0x87fcfc4b'].push({ '$0x964561c1': { '$data': '0x' + t }, '$0xc4a17a2d': 0, '$0x75ccd129': 0 });
  tg['$0x87fcfc4b'].sort((x, y) => bucket(tid(x)) - bucket(tid(y)));   // stable: new tokens land after the older ones of their bucket
  const ds = body(D.BLOCK.disc);
  for (const e of ds['$0xe7c7e525']) if (T.played.includes(e['$0xacec22be']['$data'].slice(2))) e['$0x56df0684'] = D.num(e['$0x56df0684']) | DONE;
  ds['$0x84a65919'] = ds['$0x84a65919'].filter(e => !T.played.includes(e['$data'].slice(2)));
  // shortcut: the new FlagState entry is appended; the game inserted c8513199 mid-list by a rule not known. Upgrade if it matters.
  if (T.offer) { ds['$0xe7c7e525'].push({ '$0xacec22be': { '$data': '0x' + T.offer }, '$0x56df0684': OFFER }); ds['$0x84a65919'].push({ '$data': '0x' + T.offer }); }
  const st = body(D.BLOCK.stats), rows = D.statRows(st);
  const set = (key, v) => { const r = rows.get(key); if (r) st[r.g]['$0x450ce2f0']['$data'][r.i] = v; return !!r; };
  if (!set(`702d5a0c.00000000@${D.STORY}`, D.s32(T.stat702))) throw new Error('no 702d5a0c row');   // IntData holds ids signed
  T.noStatRow = T.played.filter(h => !set(`88b7a27f.00000000@${h}`, 1));
  T.noDisc = T.played.filter(h => !ds['$0xe7c7e525'].some(e => e['$0xacec22be']['$data'] === '0x' + h));
  for (const [h, o] of roots) c.jsav.entries.find(e => e.hash === h).text = JSON.stringify(o);
  return [...roots.keys()];
}

// Every check of the task, on the container as re-opened from the built bytes. Returns the problems found.
function verify(src, cand, T, slot, label, edited, G) {
  const bad = [], ok = (c, m) => { if (!c) bad.push(m); };
  ok(cand.slot === slot, 'slot ' + cand.slot); ok(cand.label === label, 'label ' + cand.label);
  for (const h of edited) try { JSON.parse(cand.jsav.entries.find(e => e.hash === h).text); } catch (e) { bad.push(`block ${hx(h)} does not parse`); }
  const a = D.read(src), b = D.read(cand), d = D.diff(a, b), fields = new Set(d.map(x => x.f));
  const ALLOWED = ['label', 'slot', 'in progress', 'finished', 'content GUIDs', 'completion', 'tokens', 'Discovery', 'DiscoveryOrder', 'stat 702d5a0c', 'stat 88b7a27f'];
  for (const f of fields) ok(ALLOWED.includes(f), 'unintended change: ' + d.filter(x => x.f === f).map(x => x.s).slice(0, 3).join(' | '));
  for (const f of ['label', 'slot', 'in progress', 'completion', 'tokens', 'Discovery', 'stat 702d5a0c']) ok(fields.has(f), 'intended change missing: ' + f);
  // values equal the intended ones
  ok(sameList(b.inp, T.inp), 'in-progress list differs from the intended one');
  ok(sameList(b.fin, T.fin), 'finished list differs from the intended one');
  ok(sameList(b.guids, [...a.guids, ...T.guidsAdd]), 'content GUIDs differ from the intended ones');
  ok(sameList(b.comp.map(e => e[0]), T.comp) && b.comp.every(e => e[1] === 1), 'completion list differs from the intended one');
  const tags = new Set([...a.tags.keys()].filter(t => !T.tokDel.includes(t)).concat(T.tokAdd));
  ok(b.tags.size === tags.size && [...tags].every(t => b.tags.has(t)) && b.tagCount === b.tags.size, 'tokens differ from the intended ones');
  for (const [k, v] of b.disc) ok(v === (k === T.offer ? OFFER : T.played.includes(k) ? a.disc.get(k) | DONE : a.disc.get(k)), 'Discovery ' + k);
  const added = T.offer ? 1 : 0;
  ok(b.discCount === a.discCount + added && b.disc.size === a.disc.size + added, 'Discovery entries added, lost or doubled');
  ok(sameList(b.order, a.order.filter(h => !T.played.includes(h)).concat(T.offer ? [T.offer] : [])), 'DiscoveryOrder');
  const tl = [...b.tags.keys()];
  ok(tl.every((t, i) => !i || bucket(tl[i - 1]) <= bucket(t)), 'tokens not in bucket (token & 0x1ff) order');
  for (const [t, on] of held(G, b.inp)) ok(on ? b.tags.has(t) : !b.tags.has(t) || G.setTok.has(t), `token ${t} breaks the dd87b432 holder rule`);
  ok(b.stats.get(`702d5a0c.00000000@${D.STORY}`).v === D.s32(T.stat702), 'stat 702d5a0c');
  for (const x of d.filter(x => x.f === 'stat 88b7a27f')) ok(T.played.some(h => x.s.startsWith(`stat 88b7a27f@${h}: `) && x.s.endsWith('-> 1')), x.s);
  // order, duplicates, graph, load path
  const sorted = l => l.every((x, i) => !i || D.s32(l[i - 1]) < D.s32(x));   // strictly increasing = sorted and no duplicates
  ok(sorted(b.inp.map(e => e[0])), 'in-progress list not in signed-id order or has duplicates');
  ok(sorted(b.fin), 'finished list not in signed-id order or has duplicates');
  ok(sorted(b.comp.map(e => e[0])), 'completion list not in signed-id order or has duplicates');
  ok(new Set(b.guids).size === b.guids.length, 'duplicate content GUID');
  const fin = new Set(b.fin);
  for (const n of b.fin) ok(G.N[String(parseInt(n, 16))], `finished ${n} not in the graph`);
  ok(D.num(b.flowHeader['$0x53149a19']) === FLOW_VERSION && (D.num(b.flowHeader['$0xe30a73b2']) >>> 0) === FLOW_ID, 'ScriptFlow header is not 4099 / 5b5eeffe');
  // plausible (count, mask) per save.md 3-4
  for (const [n, k, m] of b.inp) {
    const x = G.N[String(parseInt(n, 16))];
    if (!x) { bad.push(`in progress ${n} not in the graph`); continue; }
    const t = x['#3165b05d'].slice(0, 8), max = x['#d9000d42']['#b5184450'], ports = Object.keys(x['#d9000d42']['#dfa67420']);
    ok(!fin.has(n), `${n} both in progress and finished`);
    ok(k >= 1 && k <= Math.max(max, 1) && (k === 1 || COUNTERS.includes(t)), `${n} (${t}) ActivationCount ${k}, ${max} inbound links`);
    const bits = [...Array(13).keys()].filter(i => m & (1 << i)).map(i => G.BIT[1 << i]);
    ok(!(m & ~MASKBITS) && (t === '8ea8f71f' ? m === (G.e64.get(parseInt(n, 16)) ? 0x88 : 0x08)
      : m === 0 || (MESSAGES.includes(t) && m === 4) || bits.every(p => ports.includes(p))), `${n} (${t}) mask 0x${m.toString(16)} implausible`);
  }
  return { bad, d };
}

function graph() {
  const N = JSON.parse(fs.readFileSync(path.join(SP, 'a47.json'), 'utf8'))['#e492ee45'], e64 = new Map(), hold = new Map(), setTok = new Set();
  for (const g of Object.values(JSON.parse(fs.readFileSync(path.join(SP, 'wf1', 'branch', 'props.json'), 'utf8')).node)) {
    for (const [n, v] of Object.entries(g.e64e0807 || {})) e64.set(+n, v);
    for (const [n, t] of Object.entries(g[HOLD_TOKEN] || {})) if (N[n]['#3165b05d'].startsWith(HOLDER)) hold.set(hx(+n), t);
    for (const p of SET_TOKEN) for (const t of Object.values(g[p] || {})) setTok.add(t);
  }
  const BIT = { 0x1: '44db7dcc', 0x2: '46dd3f46', 0x4: 'aa19692e', 0x8: '19759604', 0x10: '304d4edd', 0x20: '35749c75', 0x40: '362e5b2f',
    0x80: '84b14d71', 0x100: '894a7a12', 0x200: 'bc3baa01', 0x400: 'ce764e76', 0x800: 'e1c0e231', 0x1000: 'f9c1a50c' };   // save.md 3
  return { N, e64, BIT, hold, setTok };
}

// Builds the candidate in memory: returns the intended state, the edited block hashes and the two blobs.
function build(src, mode) {
  const read = () => C.openContainer(new Uint8Array(fs.readFileSync(path.join(src, '0'))), new Uint8Array(fs.readFileSync(path.join(src, '1'))));
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'mkch2-'));
  try {
    const G = graph(), T = target(mode, read(), tmp, G), c = read(), edited = apply(c, T);
    c.b0.fill(0, 0x128, 0x150); c.b0.set(new TextEncoder().encode(SLOT[mode]), 0x128);
    c.newLabel = 'Ch2 test ' + mode;
    return { T, G, edited, read, ...C.buildContainer(c) };
  } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
}

// The verifier must pass the real 'one' build and reject each tampered copy of it. Each case changes the container and
// the intended state alike, so only the check it targets can catch it.
function selftest(src) {
  const B = build(src, 'one'), G = B.G;
  const type = n => G.N[String(parseInt(n, 16))]['#3165b05d'].slice(0, 8);
  const flow = (c, f) => { const e = c.jsav.entries.find(e => e.hash === D.BLOCK.flow), o = D.parse(e.text); f(D.unwrap(o)['$0xb1c573d9']); e.text = JSON.stringify(o); };
  const tid = e => e['$0x964561c1']['$data'].slice(2);
  const tags = (c, f) => { const e = c.jsav.entries.find(e => e.hash === D.BLOCK.tags), o = D.parse(e.text); f(D.unwrap(o)['$0x87fcfc4b']); e.text = JSON.stringify(o); };
  const i = B.T.inp.findIndex(([n]) => !COUNTERS.includes(type(n)) && type(n) !== '8ea8f71f' && !MESSAGES.includes(type(n))
    && !Object.keys(G.N[String(parseInt(n, 16))]['#d9000d42']['#dfa67420']).includes(G.BIT[0x100]));   // a node without a 'fail' port
  const cases = [
    ['as built', 0, () => {}],
    ['in-progress order swapped', 1, (c, T) => { flow(c, f => { const l = f['$0xaabfe8db']; [l[0], l[1]] = [l[1], l[0]]; }); [T.inp[0], T.inp[1]] = [T.inp[1], T.inp[0]]; }],
    ['count 2 on a node that is no join', 1, (c, T) => { flow(c, f => { f['$0xaabfe8db'][i]['$0xfd24cf9c'] = 2; }); T.inp[i][1] = 2; }],
    ['mask bit of a port the node lacks', 1, (c, T) => { flow(c, f => { f['$0xaabfe8db'][i]['$0x7c27f103'] = 0x100; }); T.inp[i][2] = 0x100; }],
    ['finished id not in the graph', 1, (c, T) => { flow(c, f => { f['$0xe528edb8'].push({ '$0xe30a73b2': 0x7fffffff }); }); T.fin.push('7fffffff'); }],
    ['other block changed', 1, c => { const e = c.jsav.entries.find(e => e.hash === 0x029bbf82); e.text = e.text.replace(/:15\}/, ':16}'); }],
    ['tokens out of bucket order', 1, c => tags(c, l => { const k = l.findIndex((e, j) => j && bucket(tid(l[j - 1])) < bucket(tid(e))); [l[k - 1], l[k]] = [l[k], l[k - 1]]; })],
    ['token of an in-progress holder dropped', 1, (c, T) => { const t = [...held(G, T.inp)].find(([, on]) => on)[0];
      tags(c, l => l.splice(l.findIndex(e => tid(e) === t), 1)); T.tokDel.push(t); }],
    ['story % stat changed', 1, c => { const e = c.jsav.entries.find(e => e.hash === D.BLOCK.stats), o = D.parse(e.text), st = D.unwrap(o);
      const r = D.statRows(st).get(`d3526971.ae6e9c22@${D.STORY}`); st[r.g]['$0x450ce2f0']['$data'][r.i] = 1; e.text = JSON.stringify(o); }],
  ];
  let fails = 0;
  for (const [name, want, f] of cases) {
    const c = C.openContainer(B.b0, B.b1), T = structuredClone(B.T); f(c, T);
    const x = C.buildContainer(c), { bad } = verify(B.read(), C.openContainer(x.b0, x.b1), T, SLOT.one, 'Ch2 test one', B.edited, G);
    const pass = want ? bad.length > 0 : bad.length === 0; fails += !pass;
    console.log(`${pass ? 'ok  ' : 'FAIL'} ${name}: ${bad.length} problems${bad.length ? ' (' + bad.join('; ') + ')' : ''}`);
  }
  console.log(fails ? `selftest FAILED (${fails})` : 'selftest ok');
  process.exitCode = fails ? 1 : 0;
}

const [src, mode, out] = process.argv.slice(2);
if (src === '--selftest' && mode) return selftest(mode);
if (!SLOT[mode] || !out) { console.log('usage: node test/mkch2.js <source save dir> one|play|jump <out root = .../ch2-candidates> | --selftest <source save dir>'); process.exit(1); }
if (path.basename(path.resolve(out)) !== 'ch2-candidates') throw new Error('out root must be the ch2-candidates folder');
const slot = SLOT[mode], label = 'Ch2 test ' + mode;
let h = 0xcbf29ce484222325n; for (const x of Buffer.from(slot)) h = ((h ^ BigInt(x)) * 0x100000001b3n) & 0xffffffffffffffffn;
const dir = path.join(out, mode, `${slot}~${h.toString(16).padStart(16, '0')}`, 'v1');
if (fs.existsSync(path.join(out, mode))) throw new Error(path.join(out, mode) + ' exists: not overwriting');
const { T, G, edited, read, b0, b1 } = build(src, mode);
const { bad, d } = verify(read(), C.openContainer(b0, b1), T, slot, label, edited, G);
for (const x of d) if (!x.s.startsWith('  ')) console.log(x.s);
if (T.noStatRow.length) console.log('no 88b7a27f row (left alone):', T.noStatRow.join(' '));
if (T.noDisc.length) console.log('no Discovery entry (left alone):', T.noDisc.join(' '));
if (bad.length) throw new Error('verification failed, nothing written:\n  ' + bad.slice(0, 40).join('\n  '));
const str = s => { const b = Buffer.from(s); const n = Buffer.alloc(4); n.writeUInt32LE(b.length); return Buffer.concat([n, b]); };
fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(path.join(dir, '0'), b0); fs.writeFileSync(path.join(dir, '1'), b1);
fs.writeFileSync(path.join(dir, 'manifest'), Buffer.concat([str(slot), str(slot), str('Save Game Data'), str('Save Game Header')]));
const back = C.openContainer(new Uint8Array(fs.readFileSync(path.join(dir, '0'))), new Uint8Array(fs.readFileSync(path.join(dir, '1'))));
if (!Buffer.from(back.b0).equals(Buffer.from(b0)) || !Buffer.from(back.b1).equals(Buffer.from(b1)) || back.slot !== slot || back.label !== label)
  throw new Error('written files do not read back');
console.log(`verified and wrote ${dir}`);

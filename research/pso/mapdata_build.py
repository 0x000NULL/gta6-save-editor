# Maps completable content (missions and their parts) to story-flow nodes, derives the story order from the graph
# and checks both against the player's dumped saves. Writes missionmap.json and a few text reports.
#
# Inputs (all produced offline from extracted files):
#   <SP>/a47.json                      flow graph (psojson.py on story000.rpf/98b264c880a63667.rpf/a47ff4c987bc8103.zmt)
#   <SP>/m52.json                      phone message table (52fdc36226b76ab0.zmt)
#   <W>/cols.json                      property column stores, exact      (mapdata_cols.py on a47ff4c987bc8103.zmt)
#   <W>/zdatb.json                     content database object index      (mapdata_zdatb.py)
#   <W>/e951.json                      game-completion lists              (mapdata_pso.py on story000.rpf/e9512ea7a3eb8362.zmt)
#   <W>/alltext_fixed.pkl              English text, exact                (mapdata_text.py)
#   <SP>/flow/<hash>.json              dumped saves (names/dumpstory.js)  only for --check
#   ../../missions.txt, ../../missions-scripts.txt   known mission id strings
# where W = <SP>/wf1/mapdata.
#
# Run:  python mapdata_build.py <SP> [--out missionmap.json] [--gates] [--check] [--report dir]
#   --gates   also compute, for every mission node, the nodes that must fire before it (about 5 minutes; cached in W)
#   --check   replay the model against the dumped saves and print every disagreement
#
# Model used for the order (see findings/mapdata.md for the evidence):
#   - a node's link map has two lists per output port: activations (50c89589) and cancellations (d8cbfcd9);
#   - node type 1868b8dd becomes active when ALL its incoming activation links have fired, type d65a6753 when
#     `activationsrequired` of them have, every other type when any one has;
#   - a content node (35d4c724 / 5ccd7730 / 16a2ba4b / 3a48571f / b5dacfe6, property contentid = GUID of a content
#     database object) is active while its content is on offer or running and fires completed / optionN when it is done;
#   - node conditions and timers are ignored (assumed satisfiable), every output port of a node is assumed possible.
import json, os, pickle, sys
from collections import Counter, defaultdict, deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mapdata_text import joaat

M32 = 0xffffffff
def ext(h, s):
    """joaat(X + s) computed from joaat(X): the three final mixing steps of joaat are invertible."""
    h = (h * pow(1 + (1 << 15), -1, 1 << 32)) & M32
    x = h
    for _ in range(3): x = h ^ (x >> 11)
    h = (x * pow(1 + (1 << 3), -1, 1 << 32)) & M32
    for c in s.encode():
        h = (h + c) & M32; h = (h + (h << 10)) & M32; h ^= h >> 6
    h = (h + (h << 3)) & M32; h ^= h >> 11; return (h + (h << 15)) & M32
assert ext(joaat('com_kbos_shop'), '_desc') == joaat('com_kbos_shop_desc')

PORTS = {joaat(w): w for w in 'pass fail completed activated unlocked continue read received option1 option2 option3 option4 option5'.split()}
DBTYPES = {joaat(w): w for w in ('storymission charactermission contactmission flowtask activity shop switchscene spawnscene '
                                 'contacttip hangout contact region ambientactivity discoverable secret collectible partnerconversation').split()}
MISSION_TYPES = {joaat(w) for w in ('storymission', 'charactermission', 'contactmission', 'flowtask')}
CONTENT_NODES = {'35d4c724': 1, '5ccd7730': 2, '16a2ba4b': 3, '3a48571f': 4, 'b5dacfe6': 5}     # node type -> number of outcomes
PROP = {joaat(w): w for w in ('contentid contentids targetcontentid shopcontentid objective completiontag contenttag bodylabel messageid '
                              'oldmessagehash newmessagehash tipid taskid tasklabel taskdescription helplabel objectivelabel '
                              'activationsrequired').split()}
CONTENTID, CONTENTIDS, OBJECTIVE, ACTREQ = joaat('contentid'), joaat('contentids'), joaat('objective'), joaat('activationsrequired')
ROOT = 0x0F050DE2            # the only node without incoming activation links (rule kind 'isroot')


class Flow:
    def __init__(self, sp):
        w = os.path.join(sp, 'wf1', 'mapdata'); self.sp, self.w = sp, w
        self.T, self.S = pickle.load(open(os.path.join(w, 'alltext_fixed.pkl'), 'rb'))
        a = json.load(open(os.path.join(sp, 'a47.json'))); c = json.load(open(os.path.join(w, 'cols.json')))
        self.NT = {int(k): v['#3165b05d'][:8] for k, v in a['#e492ee45'].items()}
        self.OUT, self.INE = {}, defaultdict(set)
        for k, v in a['#e492ee45'].items():
            o = self.OUT[int(k)] = {}
            for p, l in v['#d9000d42']['#dfa67420'].items():
                o[int(p, 16)] = (l['#50c89589'], l['#d8cbfcd9'])
                for t in l['#50c89589']: self.INE[t].add((int(k), int(p, 16)))
        self.PROPS = defaultdict(dict)                      # node -> {property hash: value}; the hash store wins over its int twin
        for store in ('#b9d2406c', '#08be7788', '#3f48fef8', '#597d7f35', '#c217e50b', '#c90a8c94', '#b741c17d', '#ef922539',
                      '#16262cbf', '#b35dbac1', '#9da91182'):
            for p, per in c['nodes'].get(store, {}).items():
                for node, val in per.items(): self.PROPS[int(node)][int(p, 16)] = val
        self.CPROPS = defaultdict(dict)                     # (node, condition index) -> {property hash: value}
        for store, col in c['other'].items():
            for p, per in col.items():
                for k, val in per.items(): self.CPROPS[(int(k, 16) >> 32, int(k, 16) & M32)][int(p, 16)] = val
        z = json.load(open(os.path.join(w, 'zdatb.json')))
        self.ZG = {r['guid']: r for r in z}; self.ZN = {int(r['name'], 16): r for r in z}
        e = json.load(open(os.path.join(w, 'e951.json')))['#7953b1b8']
        self.STORY = [int(x, 16) for x in e['b95219d4']['#ef2037f0']]      # the game's own ordered main-story list (111)
        self.SIDE = [int(x, 16) for x in e['4f7ef576']['#ef2037f0']]       # side list (32)
        self.PARTS = {int(x['#26516057'], 16): [int(y, 16) for y in x['#68eb1b31']] for x in e['54f9a1be']['#d05707e4']}
        self.MSG = json.load(open(os.path.join(sp, 'm52.json')))['#cc1e1c91']
        root = os.path.join(HERE, '..', '..')
        ids = set(open(os.path.join(root, 'missions.txt')).read().split()) | set(open(os.path.join(root, 'missions-scripts.txt')).read().split())
        self.MID = {joaat(m): m for m in ids}
        n_in = {x: len(self.INE[x]) for x in self.NT}
        self.NEED = {x: n_in[x] if t == '1868b8dd' else min(n_in[x], self.PROPS[x].get(ACTREQ, 1)) if t == 'd65a6753' else min(n_in[x], 1)
                     for x, t in self.NT.items()}
        self.mnodes = sorted(x for x in self.NT if self.mission(x) is not None)

    # ---- naming
    def text(self, h): return self.T.get(h) or None
    def title(self, h): return self.text(h)
    def label(self, h):
        t = self.title(h); m = self.MID.get(h)
        return ' '.join(x for x in (m, '"%s"' % t if t else None) if x) or '%08x' % h
    def content(self, x):
        g = self.PROPS.get(x, {}).get(CONTENTID)
        return self.ZG.get(g) if isinstance(g, str) else None
    def mission(self, x):
        """content name hash when x is a content node of a mission-type object"""
        r = self.content(x)
        return int(r['name'], 16) if r and int(r['type'], 16) in MISSION_TYPES and self.NT[x] in CONTENT_NODES else None

    # ---- graph
    def fwd(self, x):
        for p, (a, b) in self.OUT[x].items():
            for t in a: yield p, t
    def reach(self, blocked=()):
        """nodes that can become active from ROOT when the nodes in `blocked` never fire a port"""
        blocked = set(blocked); got = defaultdict(int); act = {ROOT}; q = deque([ROOT])
        while q:
            x = q.popleft()
            if x in blocked: continue
            for p, t in self.fwd(x):
                got[t] += 1
                if t not in act and got[t] >= self.NEED[t]: act.add(t); q.append(t)
        return act
    def requirements(self):
        """mission node -> set of mission nodes that must be completed before it can become active"""
        full = self.reach(); assert len(full) == len(self.NT), 'every node should be reachable'
        req = {x: set() for x in self.mnodes}
        for y in self.mnodes:
            r = self.reach([y])
            for x in self.mnodes:
                if x != y and x not in r: req[x].add(y)
        return req
    def must(self):
        """mission node -> every node (any type) that must fire before it. Slow: one reach() per node."""
        cache = os.path.join(self.w, 'must.json')
        if os.path.exists(cache): return {int(k): set(v) for k, v in json.load(open(cache)).items()}
        out = {x: set() for x in self.mnodes}
        for y in self.NT:
            r = self.reach([y])
            for x in self.mnodes:
                if x != y and x not in r: out[x].add(y)
        json.dump({str(k): sorted(v) for k, v in out.items()}, open(cache, 'w'))
        return out
    def direct(self, req, x):
        r = req[x]
        return [y for y in r if not any(y in req[z] for z in r if z != y)]
    def brief(self, x):
        ps = self.PROPS.get(x, {}); out = []
        for p, v in ps.items():
            if p not in PROP or p == ACTREQ and v == 1: continue
            if isinstance(v, str) and len(v) == 32:
                r = self.ZG.get(v); v = '<%s %s>' % (DBTYPES.get(int(r['type'], 16), r['type']), self.label(int(r['name'], 16))) if r else v[:8]
            elif isinstance(v, list): v = '[%d]' % len(v)
            elif isinstance(v, int) and v > 0xffff: v = '%08x' % v + (' "%s"' % self.T[v][:50] if self.T.get(v) else '')
            out.append('%s=%s' % (PROP[p], v))
        cond = sum(1 for (n, i) in self.CPROPS if n == x)
        return '%08X %s%s%s' % (x, self.NT[x], ' ' + '; '.join(out) if out else '', ' [%d cond]' % cond if cond else '')

    # ---- saves
    def save(self, h):
        d = json.load(open(os.path.join(self.sp, 'flow', h + '.json')))
        blk = lambda k: json.loads([b for b in d['blocks'] if b['hash'] == k][0]['text'])
        def find(o, k):
            if isinstance(o, dict):
                if k in o: return o[k]
                for v in o.values():
                    r = find(v, k)
                    if r is not None: return r
        fl = find(blk('d9851844'), '$0xb1c573d9')
        return dict(steps={s['$0xe30a73b2'] & M32: s['$0xfd24cf9c'] for s in fl['$0xaabfe8db']},
                    finished=[s['$0xe30a73b2'] & M32 for s in fl['$0xe528edb8']],
                    comp={int(i['$0xea0ddfb4']['$data'], 16) for i in find(blk('5299e475'), '$0x7ed0c5af')})


def build(f, gates):
    T, req = f.T, f.requirements()
    story = {h: i + 1 for i, h in enumerate(f.STORY)}; part_of = {p: m for m, l in f.PARTS.items() for p in l}
    msgs = defaultdict(list)
    for k, e in f.MSG.items():
        if e['#a3a8a292'] != '00000000': msgs[int(e['#a3a8a292'], 16)].append(k)
    msgnode = defaultdict(list)                                  # message key -> [(node, property)]
    hashprops = defaultdict(list)                                # 32-bit value -> [(node, property)]
    objnode = defaultdict(list)
    bycontent = defaultdict(list)                                # content name hash -> [(node, how)]
    for x, ps in f.PROPS.items():
        for p, v in ps.items():
            if isinstance(v, str) and len(v) == 32 and v in f.ZG: bycontent[int(f.ZG[v]['name'], 16)].append((x, PROP.get(p, '%08x' % p)))
            elif isinstance(v, list):
                for g in v:
                    if isinstance(g, str) and g in f.ZG: bycontent[int(f.ZG[g]['name'], 16)].append((x, PROP.get(p, '%08x' % p) + '[]'))
            elif isinstance(v, int) and v > 0xffff:
                if p == OBJECTIVE: objnode[v].append(x)
                elif '%08x' % v in f.MSG and p in PROP: msgnode['%08x' % v].append((x, PROP[p]))
                hashprops[v].append((x, PROP.get(p, '%08x' % p)))
    for (x, i), ps in f.CPROPS.items():
        for p, v in ps.items():
            if isinstance(v, str) and len(v) == 32 and v in f.ZG: bycontent[int(f.ZG[v]['name'], 16)].append((x, 'condition[%d].%s' % (i, PROP.get(p, '%08x' % p))))
            elif p == OBJECTIVE: objnode[v].append(x)
    must = f.must() if gates else None
    ids = set(f.STORY) | set(f.SIDE) | set(f.PARTS) | set(part_of) | set(msgs) | {h for h, r in f.ZN.items() if int(r['type'], 16) in MISSION_TYPES}
    unlocks = defaultdict(set)
    for x in f.mnodes:
        for y in f.direct(req, x): unlocks[f.mission(y)].add(f.mission(x))
    out = {}
    for h in sorted(ids, key=lambda h: (story.get(h, story.get(part_of.get(h), 999)), h)):
        r = f.ZN.get(h); e = {}
        if f.title(h): e['title'] = f.title(h)
        if h in f.MID: e['mission_id'] = f.MID[h]
        for k, suf in (('offer_label', '_pm'), ('description', '_desc')):
            if T.get(ext(h, suf)): e[k] = T[ext(h, suf)]
        e['kind'] = DBTYPES.get(int(r['type'], 16), r['type']) if r else 'objective' if h in objnode else 'group' if h in f.PARTS else 'unknown'
        if r: e['guid'] = r['guid']
        if h in story: e['story_index'] = story[h]
        elif h in f.SIDE: e['side_index'] = f.SIDE.index(h) + 1
        if h in f.PARTS: e['parts'] = ['%08x' % p for p in f.PARTS[h]]
        if h in part_of: e['part_of'] = '%08x' % part_of[h]
        if not r and h not in f.PARTS and h not in objnode and f.title(h):          # same title on a content object
            same = ['%08x' % n for n, rr in f.ZN.items() if int(rr['type'], 16) in MISSION_TYPES and f.title(n) == f.title(h)]
            if same: e['same_title_as'] = same
        if h in msgs: e['registry_keys'] = sorted(msgs[h])
        nodes = []
        for x, how in bycontent.get(h, []):
            n = dict(id='%08X' % x, type=f.NT[x], how=how)
            if f.OUT[x]: n['ports'] = [PORTS.get(p, '%08x' % p) for p in f.OUT[x]]
            if f.mission(x) == h:
                n['role'] = 'content node'
                ct = f.PROPS[x].get(joaat('completiontag'))
                if ct: n['completiontag'] = '%08x' % ct
                n['needs'] = sorted('%08x' % f.mission(y) for y in f.direct(req, x))
                n['needs_total'] = len(req[x])
                if must is not None:
                    base = set()
                    for y in f.direct(req, x): base |= must[y] | {y}
                    n['gate'] = ['%08X:%s' % (y, f.NT[y]) for y in sorted(must[x] - base)]
            nodes.append(n)
        for x in objnode.get(h, []):
            nodes.append(dict(id='%08X' % x, type=f.NT[x], how='objective', ports=[PORTS.get(p, '%08x' % p) for p in f.OUT[x]]))
        for k in msgs.get(h, []):
            for x, p in msgnode.get(k, []): nodes.append(dict(id='%08X' % x, type=f.NT[x], how='%s -> message %s' % (p, k)))
        for x, p in hashprops.get(h, []):
            if p != 'objective': nodes.append(dict(id='%08X' % x, type=f.NT[x], how='%s == id' % p))
        e['nodes'] = nodes
        if h in unlocks: e['unlocks'] = sorted('%08x' % u for u in unlocks[h])
        if h in msgs:
            e['threads'] = sorted({f.MSG[k]['#8cb8773d'] for k in msgs[h]}); e['senders'] = sorted({f.MSG[k]['#9b39cadb'] for k in msgs[h]})
        out['%08x' % h] = e
    return out, req


def report_chain(f, req, must, fh):
    story = {h: i + 1 for i, h in enumerate(f.STORY)}; part_of = {p: m for m, l in f.PARTS.items() for p in l}
    idx = lambda x: story.get(f.mission(x), story.get(part_of.get(f.mission(x)), 999))
    lab = lambda x: '%s (%s, node %08X %s)' % (f.label(f.mission(x)), 'story #%d' % idx(x) if idx(x) < 999 else 'not in the story list', x,
                                               '/'.join(PORTS.get(p, '%08x' % p) for p in f.OUT[x]) or 'no ports')
    lab_fees, wake = 0xAA6777D0, 0xA03CE927
    ch2 = [x for x in f.mnodes if wake in req[x] and 24 <= idx(x) <= 38]
    print('Missions that must be passed before mtl_wake can be offered, by dependency depth:', file=fh)
    for y in sorted(req[wake], key=lambda y: (len(req[y]), idx(y))):
        print('  %s%s  <- %s' % ('DONE at Lab Fees save  ' if y in (0x5C26B547, 0x92396B93, 0x8584206E, 0x941FF956, 0x1F918674, lab_fees) else '', lab(y),
                                 ', '.join(f.label(f.mission(z)) for z in f.direct(req, y)) or 'game start'), file=fh)
    print('\nChapter 2 (nodes that need mtl_wake, story #24..#38):', file=fh)
    for x in sorted([wake] + ch2, key=lambda x: (len(req[x]), idx(x))):
        print('  %s  <- %s' % (lab(x), ', '.join(f.label(f.mission(z)) for z in f.direct(req, x))), file=fh)
    if must is None: return
    print('\nGating nodes between each mission and the missions it directly needs (every node that must fire in between):', file=fh)
    for x in sorted(set(req[wake]) | {wake} | set(ch2), key=lambda x: (len(req[x]), idx(x))):
        d = f.direct(req, x); base = set()
        for y in d: base |= must[y] | {y}
        g = must[x] - base
        dist = {y: 0 for y in d} if d else {ROOT: 0}; q = deque(dist)
        while q:
            y = q.popleft()
            for p, t in f.fwd(y):
                if t not in dist: dist[t] = dist[y] + 1; q.append(t)
        print('\n== %s\n   needs: %s\n   %d gating nodes:' % (lab(x), ', '.join(lab(y) for y in d) or 'game start', len(g)), file=fh)
        for y in sorted(g, key=lambda y: (dist.get(y, 9999), y)): print('      ' + f.brief(y), file=fh)


def check(f, req):
    """replay against the player's saves; prints every disagreement"""
    real = [('6b214962', 'Gone Fishing'), ('b22133b2', 'Gear Up'), ('65d0da8d', 'Just a Scratch'), ('97d0c460', 'Lab Fees')]
    test_marks = {0x87ea06e1, 0xf8869e20, 0x2625203a, 0x766ee092}      # completions added by a save-editor test, not played
    bad = 0; prev = None
    for h, name in real:
        s = f.save(h); p = set(s['steps']); r = f.reach(p)
        missing = [x for x in p if x not in r]
        offered = [x for x in p if f.mission(x) is not None]
        done = [x for x in f.mnodes if x in r and x not in p]
        print('\n%s save: %d nodes in progress, %d finished; completion ids %s' % (name, len(p), len(s['finished']),
              sorted(f.label(c) for c in s['comp'] - test_marks) if len(s['comp']) < 30 else '(%d, edited save)' % len(s['comp'])))
        print('  missions on offer (content nodes in progress):')
        for x in offered: print('     %08X %-10s %s  offer label: %r' % (x, f.NT[x], f.label(f.mission(x)), f.T.get(ext(f.mission(x), '_pm'))))
        print('  model: in-progress nodes not reachable from the root with the in-progress nodes unfired: %d (%s)' %
              (len(missing), dict(Counter(f.NT[x] for x in missing)) or 'none'))
        if any(f.NT[x] != '1868b8dd' for x in missing): bad += 1; print('  DISAGREEMENT: a non-join node is unexplained')
        for x in missing:
            if s['steps'][x] >= f.NEED[x]: bad += 1; print('  DISAGREEMENT: join %08X is full but did not fire' % x)
        print('  model: mission nodes already passed = %s' % sorted(f.label(f.mission(x)) for x in done))
        if len(s['comp']) < 30:
            unrec = [x for x in done if f.mission(x) not in s['comp']]
            if unrec: print('  passed in the flow but no completion id in the save: %s' % [f.label(f.mission(x)) for x in unrec])
        if prev is not None:
            print('  since the previous save: left in-progress %s' % sorted(f.brief(x) for x in prev - p if f.mission(x) is not None))
        prev = p
    print('\njoins in the Lab Fees save (ActivationCount / incoming links):')
    s = f.save('97d0c460')
    for x, c in s['steps'].items():
        if f.NT[x] in ('1868b8dd', 'd65a6753') or c > 1: print('   %08X %s count %d of %d' % (x, f.NT[x], c, len(f.INE[x])))
    # walkthrough order file against the graph
    order = []
    for l in open(os.path.join(HERE, '..', '..', 'missionorder.txt')):
        l = l.strip()
        if l.startswith('== side'): break
        if l and not l.startswith('#') and not l.startswith('=='): order += [joaat(m) for m in l.split()]
    part_of = {p: m for m, l in f.PARTS.items() for p in l}
    node_of = defaultdict(list)
    for x in f.mnodes: node_of[part_of.get(f.mission(x), f.mission(x))].append(x)
    pos = {h: i for i, h in enumerate(order)}
    print('\nmissionorder.txt against the graph (a line here = the file lists A before B but B must be passed before A):')
    n = 0
    for a in order:
        for xa in node_of.get(a, []):
            for y in req[xa]:
                b = part_of.get(f.mission(y), f.mission(y))
                if b in pos and pos[b] > pos[a]: n += 1; print('   %s is listed before %s' % (f.label(a), f.label(b)))
    print('   %d contradictions' % n)
    print('missionorder.txt story ids with no content node:', [f.label(h) for h in order if h not in node_of])
    print('game story list ids missing from missionorder.txt:', [f.label(h) for h in f.STORY if h not in pos])
    print('\n%d disagreements between the model and the saves' % bad)


if __name__ == '__main__':
    sp = sys.argv[1]; args = sys.argv[2:]
    f = Flow(sp)
    gates = '--gates' in args
    out, req = build(f, gates)
    dst = args[args.index('--out') + 1] if '--out' in args else os.path.join(HERE, 'missionmap.json')
    doc = dict(_about='completion id -> title, mission id, content kind, flow nodes. Built by mapdata_build.py; see findings/mapdata.md.',
               story_order=['%08x' % h for h in f.STORY], side_list=['%08x' % h for h in f.SIDE], content=out)
    json.dump(doc, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    kinds = Counter(e['kind'] for e in out.values())
    print('wrote', dst, len(out), 'entries', dict(kinds))
    print('entries with at least one flow node:', sum(1 for e in out.values() if e['nodes']), '| with a content node:',
          sum(1 for e in out.values() if any(n.get('role') for n in e['nodes'])))
    rep = args[args.index('--report') + 1] if '--report' in args else f.w
    with open(os.path.join(rep, 'chain.txt'), 'w', encoding='utf-8') as fh: report_chain(f, req, f.must() if gates else None, fh)
    print('wrote', os.path.join(rep, 'chain.txt'))
    if '--check' in args: check(f, req)

# Prints every node of the branch / condition family of the story flow graph as a readable line.
#
# What the families are (evidence: findings/branch.md):
#   CONTENT nodes  (behaviour 17ca1d94:T4883)  types 35d4c724 (1 result: completed), 5ccd7730 (2: option1/2),
#       16a2ba4b (3), 3a48571f (4), b5dacfe6 (5), 587765de (0: switch the content on and leave at once).
#       Property f22c0512 is a 16-byte content GUID. The record {GUID, u32 name hash, u32 kind hash} sits in
#       story000_script.rpf/7f57d08aa7bc5701.rpf/2df2f9204443fc32.zdatb; kind = joaat('storymission'),
#       'flowtask', ... ; name hash = joaat(mission id) for missions, often a text key.
#       The node switches the content on and waits; when the content ends with result code c (0..4) the node
#       posts port option(c+1) (type 35d4c724: 'completed' for code 0) with kind 0.
#   FLAG nodes     (17ca1d94:T2382) type 8bc1ed56: decided at once: bool flow flag e9806307 true -> option2,
#       false / unset -> option1. Flags are in save block c5c89169, list $0x7e28a2a9.
#   TOKEN nodes    (17ca1d94:T3216) type cda832e2: decided at once: token 6e4a88bf present -> option2, else
#       option1. Tokens are in save block 8496351d (content nodes add their 6b2d33c9 / dffe57d6.. tokens).
#   ACTIVITY nodes (17ca1d94:T5394) type 23bc0e20: waits until activity <GUID> has result 47cd519f for
#       370f752a, then posts 'continue'.
#
# Run:  python -I branch_conditions.py <scratch folder dir> [--save <flow dump .json>] [--only TYPE8[,TYPE8..]]
#   <scratch folder dir> holds a47.json, alltext.pkl, rpf-story000/..., rpf-story000_script/...
#   --save: a save dumped by names/dumpstory.js (scratch folder flow/<hash>.json): marks waiting / finished nodes
#           and evaluates the FLAG and TOKEN nodes against that save.
#   --missions: only the mission -> node table (content nodes of kind storymission / contactmission /
#           charactermission / flowtask, sorted by kind and mission id).
#   --completions (with --save): every ScriptGameCompletion id of the save with the content node(s) whose
#           content record has that name hash.
# Self-check: python -I branch_conditions.py <scratch folder dir> --check
import sys, os, json, struct, pickle, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import branch_props

def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11
    return (h + (h << 15)) & 0xffffffff

PORTS = {'%08x' % joaat(w): w for w in ('pass fail completed activated unlocked continue read received option1 option2 '
                                         'option3 option4 option5').split()}
KINDS = {'%08x' % joaat(w): w for w in ('storymission contactmission charactermission flowtask activity hangout contact '
                                         'contactinteraction contacttip secret discoverable puzzle aftermath '
                                         'switchopportunity switchscene').split()}
RESULT = {'%08x' % joaat(w): w for w in ('first third finished failed dnf').split()}
CONTENT = {'35d4c7240a9e5aac': ('wait1', ['completed']), '5ccd7730774944e5': ('branch2', ['option1', 'option2']),
           '16a2ba4ba3d0c830': ('branch3', ['option1', 'option2', 'option3']),
           '3a48571f839379a0': ('branch4', ['option1', 'option2', 'option3', 'option4']),
           'b5dacfe62a7d6ea8': ('branch5', ['option1', 'option2', 'option3', 'option4', 'option5']),
           '587765de85fce63c': ('switch-on', [])}
FLAG, TOKEN, ACTIVITY = '8bc1ed564994ce54', 'cda832e2e5e4bec6', '23bc0e2067bbcb8d'
ZMT = 'rpf-story000/story000.rpf/98b264c880a63667.rpf/a47ff4c987bc8103.zmt'
ZDATB = 'rpf-story000_script/story000_script.rpf/7f57d08aa7bc5701.rpf/2df2f9204443fc32.zdatb'
MTEXT = os.path.join(HERE, '..', '..', 'missiontext.json')

class Ctx:
    def __init__(self, sp):
        self.N = json.load(open(os.path.join(sp, 'a47.json')))['#e492ee45']
        st = branch_props.load(os.path.join(sp, ZMT))['node']
        self.P = collections.defaultdict(dict)
        for cols in st.values():
            for prop, per in cols.items():
                for node, v in per.items(): self.P[node][prop] = v
        self.z = open(os.path.join(sp, ZDATB), 'rb').read()
        self.T = pickle.load(open(os.path.join(sp, 'alltext.pkl'), 'rb'))[0]
        self.MT = json.load(open(MTEXT, encoding='utf-8')) if os.path.exists(MTEXT) else {}
        self.users = collections.defaultdict(list)          # hash value -> [(node, prop)]
        for node, pp in self.P.items():
            for prop, v in pp.items():
                if isinstance(v, str) and len(v) == 8: self.users[v].append((node, prop))
    def typ(self, node): return self.N[str(node)]['#3165b05d']
    def outs(self, node):
        """{port name: ([list A ids], [list B ids])}"""
        r = {}
        for p, l in self.N[str(node)]['#d9000d42']['#dfa67420'].items():
            r[PORTS.get(p, p)] = (l['#50c89589'], l['#d8cbfcd9'])
        return r
    def content(self, node):
        """(kind name or hash, name hash, title or None) of the node's content GUID, or None"""
        g = self.P[str(node)].get('f22c0512')
        if not g or not int(g, 16): return None
        o = self.z.find(bytes.fromhex(g))
        if o < 0: return ('?not in zdatb', g, None)
        a, k = struct.unpack_from('<II', self.z, o + 16)
        return (KINDS.get('%08x' % k, '%08x' % k), '%08x' % a, self.title('%08x' % a))
    def title(self, h):
        m = self.MT.get(h)
        if m: return '%s "%s"' % (m[0], m[1])
        t = self.T.get(int(h, 16))
        return '"%s"' % t.replace('\n', ' ')[:60] if t else None

def load_save(path):
    d = json.load(open(path, encoding='utf-8', errors='replace'))
    B = {b['hash']: json.loads(b['text']) for b in d['blocks'] if b.get('hash') in ('c5c89169', '8496351d', 'd9851844', '5299e475')}
    def find(o, k):
        if isinstance(o, dict):
            if k in o: return o[k]
            for v in o.values():
                r = find(v, k)
                if r is not None: return r
    fl = find(B['d9851844'], '$0xb1c573d9')
    U = lambda x: x & 0xffffffff
    return dict(comp=[it['$0xea0ddfb4']['$data'][2:].lower() for it in find(B['5299e475'], '$0x7ed0c5af')],
                active={U(s['$0xe30a73b2']) for s in fl['$0xaabfe8db']},
                finished={U(s['$0xe30a73b2']) for s in fl['$0xe528edb8']},
                flags={e['$0x6098a50e']['$data'][2:]: bool(e['$0xf4e53011']) for e in find(B['c5c89169'], '$0x7e28a2a9')},
                tokens={e['$0x964561c1']['$data'][2:] for e in find(B['8496351d'], '$0x87fcfc4b')})

def fmt_outs(C, node):
    parts = []
    for p, (a, b) in C.outs(node).items():
        parts.append('%s->%s%s' % (p, ','.join('%08X' % x for x in a) or '-', (' B:' + ','.join('%08X' % x for x in b)) if b else ''))
    return ' ; '.join(parts) if parts else 'no outputs'

def line(C, node, S=None):
    k = str(node); t = C.typ(k); pp = C.P[k]; st = ''
    if S: st = ' [WAITING in save]' if int(k) in S['active'] else ' [finished in save]' if int(k) in S['finished'] else ''
    if t in CONTENT:
        cls, ports = CONTENT[t]; c = C.content(k)
        cs = '%s:%s%s' % (c[0], c[1], ' ' + c[2] if c[2] else '') if c else 'no content id'
        extra = ''.join(' %s=%s' % (n, pp[p]) for p, n in (('fbd0ae3c', 'flag51'), ('833d9a19', 'req'), ('6b2d33c9', 'tok*'),
                        ('dffe57d6', 'tok1'), ('d8d93120', 'tok2'), ('320f66aa', 'tok3'), ('b071b9a5', 'tok4'), ('6f85d81e', 'tok5'))
                        if pp.get(p) not in (None, 0, '00000000'))
        return '%08X %-9s content %s%s%s | %s' % (int(k), cls, cs, extra, st, fmt_outs(C, k))
    if t == FLAG:
        f = pp.get('e9806307'); ans = ''
        if S: ans = ' => %s in save (flag %s)' % ('option2' if S['flags'].get(f) else 'option1', S['flags'].get(f, 'unset'))
        return '%08X flag      bool flag %s ? option2 : option1%s%s | %s' % (int(k), f, ans, st, fmt_outs(C, k))
    if t == TOKEN:
        f = pp.get('6e4a88bf'); ans = ''
        src = [n for n, p in C.users.get(f, []) if C.typ(n) in CONTENT]
        if S: ans = ' => %s in save' % ('option2 (present)' if f in S['tokens'] else 'option1 (absent)')
        why = (' (token of content node %s)' % ','.join('%08X' % int(n) for n in src[:3])) if src else ''
        return '%08X token     token %s present ? option2 : option1%s%s%s | %s' % (int(k), f, why, ans, st, fmt_outs(C, k))
    if t == ACTIVITY:
        c = C.content(k); r = pp.get('47cd519f')
        cs = '%s:%s%s' % (c[0], c[1], ' ' + c[2] if c[2] else '') if c else 'no content id'
        return '%08X activity  wait until %s has result %s for %s%s | %s' % (int(k), cs, RESULT.get(r, r), pp.get('370f752a'), st, fmt_outs(C, k))
    return None

def check(C):
    assert '%08x' % joaat('option3') == '35749c75' and '%08x' % joaat('option4') == '46dd3f46' and '%08x' % joaat('option5') == 'f9c1a50c'
    assert '%08x' % joaat('storymission') == '303b6e25' and '%08x' % joaat('flowtask') == 'cbde051f'
    n = collections.Counter(); miss = 0
    for k in C.N:
        t = C.typ(k)
        if t in CONTENT or t == ACTIVITY:
            n[t[:8]] += 1; c = C.content(k)
            assert c, k
            if c[0].startswith('?'): miss += 1
    assert n['5ccd7730'] == 141 and n['35d4c724'] == 402, n
    assert C.content(0xA03CE927)[:2] == ('storymission', '%08x' % joaat('mtl_wake'))
    assert C.content(0x941FF956)[:2] == ('flowtask', '5cb7db5c')
    print('self-check ok: content/activity nodes', dict(n), 'GUIDs not in zdatb', miss)

if __name__ == '__main__':
    sp = sys.argv[1]; C = Ctx(sp)
    if '--check' in sys.argv: check(C); sys.exit()
    S = load_save(sys.argv[sys.argv.index('--save') + 1]) if '--save' in sys.argv else None
    only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
    if '--missions' in sys.argv or '--completions' in sys.argv:
        rows = []
        for k in C.N:
            if C.typ(k) in CONTENT:
                c = C.content(k)
                if c: rows.append((c[0], (C.MT.get(c[1]) or [''])[0], c[1], int(k)))
        if '--completions' in sys.argv:
            for cid in S['comp']:
                hit = [r for r in rows if r[2] == cid]
                print(cid, (C.MT.get(cid) or ['?'])[0], '->', ['%08X %s %s' % (r[3], CONTENT[C.typ(r[3])][0], r[0]) for r in hit] or 'NO CONTENT NODE')
        else:
            for kind, mid, a, k in sorted(r for r in rows if r[0] in ('storymission', 'contactmission', 'charactermission', 'flowtask')):
                print('%-16s %-16s %s  %s' % (kind, mid or '-', a, line(C, k, S)))
        sys.exit()
    order = list(CONTENT) + [FLAG, TOKEN, ACTIVITY]
    for t in order:
        if only and t[:8] not in only: continue
        ids = sorted(int(k) for k in C.N if C.typ(k) == t)
        print('\n### type %s (%d nodes)' % (t, len(ids)))
        for k in ids: print(line(C, k, S))

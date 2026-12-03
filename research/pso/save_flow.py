# save_flow.py - reads the ScriptFlow block of story-save dumps against the flow graph (a47.json) and checks the facts
# in findings/save.md. Dumps are names/dumpstory.js output; a47.json is the graph written by psojson.py.
#
#   python save_flow.py lists    A47 DUMP [DUMP ...]   per dump: list sizes, fired-port mask and ActivationCount by node type
#   python save_flow.py delta    A47 OLD NEW           nodes that left / entered the in-progress list, new finished nodes
#   python save_flow.py finished A47 DUMP [DUMP ...]   every finished node: fired gate (d65a6753) or list-B target?
#   python save_flow.py indeg    A47                   node field #b5184450 against the number of inbound list-A links
#   python save_flow.py guids    A47 GUIDTAB DUMP      the ContentId GUIDs of a dump resolved through the content table
#                                                      (GUIDTAB = guidtab.json written by save_guidtab.py)
#   python save_flow.py content  A47 GUIDTAB ID [...]  content id / mission id -> GUID, type, nodes whose f22c0512 is that GUID
# stdlib only; needs save_diff.py beside it (block reader and names).
import sys, os, json
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import save_diff as S

# bit of the saved mask ($0x7c27f103) per output-port hash: script function 08d17348:f_38bb2b (big.asm line 1275155)
MASK = [(1, '44db7dcc', 'read'), (2, '46dd3f46', '?46dd3f46'), (4, 'aa19692e', 'received'), (8, '19759604', 'unlocked'),
        (0x10, '304d4edd', 'continue'), (0x20, '35749c75', '?35749c75'), (0x40, '362e5b2f', 'completed'),
        (0x80, '84b14d71', 'activated'), (0x100, '894a7a12', 'fail'), (0x200, 'bc3baa01', 'option1'),
        (0x400, 'ce764e76', 'option2'), (0x800, 'e1c0e231', 'pass'), (0x1000, 'f9c1a50c', '?f9c1a50c')]
PN = {h: n for _, h, n in MASK}
U = lambda x: x & 0xffffffff
def maskname(m): return '+'.join(n for b, _, n in MASK if m & b) or '-'

def find(o, k):
    if isinstance(o, dict):
        if k in o: return o[k]
        for v in o.values():
            r = find(v, k)
            if r is not None: return r

def flow(path):
    b = dict(S.blocks(path)); fl = find(b['d9851844'], '$0xb1c573d9')
    return dict(inp={U(s['$0xe30a73b2']): (s['$0xfd24cf9c'], s['$0x7c27f103']) for s in fl['$0xaabfe8db']},
                fin=[U(s['$0xe30a73b2']) for s in fl['$0xe528edb8']],
                guid=[g['$0x7ba4461c']['$data'] for g in fl['$0x93206268']],
                comp=[it['$0xea0ddfb4']['$data'][2:] for it in find(b['5299e475'], '$0x7ed0c5af')])

class Graph:
    def __init__(self, a47):
        A = json.load(open(a47)); self.N = A['#e492ee45']; self.props = defaultdict(dict)
        for g in A['#eab9e422'].values():
            if not isinstance(g, dict): continue
            for p, per in g.items():
                if isinstance(per, dict):
                    for n, v in per.items(): self.props[n][p] = v
        self.inA = Counter(); self.Bsrc = defaultdict(list)
        for k, n in self.N.items():
            for p, l in n['#d9000d42']['#dfa67420'].items():
                for t in l['#50c89589']: self.inA[t] += 1
                for t in l['#d8cbfcd9']: self.Bsrc[t].append((int(k), PN.get(p, p)))
    def ty(self, n): return self.N[str(n)]['#3165b05d'][:8] if str(n) in self.N else '????????'
    def desc(self, n):
        x = self.N.get(str(n))
        if not x: return '%08X (not in the graph)' % n
        ports = ' '.join('%s:%d/%d' % (PN.get(p, p), len(l['#50c89589']), len(l['#d8cbfcd9'])) for p, l in x['#d9000d42']['#dfa67420'].items())
        pr = ' '.join('%s=%s' % (p, '%08x' % v if isinstance(v, int) and v > 0xffff else v) for p, v in self.props.get(str(n), {}).items())
        return '%08X %s in=%d out[%s] %s' % (n, self.ty(n), x['#d9000d42']['#b5184450'], ports, pr[:110])

def cmd_lists(G, dumps):
    tot = Counter(); cnt = Counter(); n = 0
    for d in dumps:
        f = flow(d); n += len(f['inp'])
        print('%s: in progress %d, finished %d, ContentId GUIDs %d, completions %d' % (os.path.basename(d), len(f['inp']), len(f['fin']), len(f['guid']), len(f['comp'])))
        for node, (c, m) in f['inp'].items():
            tot[(m, G.ty(node))] += 1
            if c != 1: cnt[(c, '%08X' % node, G.ty(node), G.N[str(node)]['#d9000d42']['#b5184450'])] += 1
    print('in-progress entries over %d dumps: %d' % (len(dumps), n))
    for (m, t), v in sorted(tot.items()):
        if m: print('  mask %4d = %-20s node type %s: %d entries' % (m, maskname(m), t, v))
    print('  mask 0: %d entries' % sum(v for (m, t), v in tot.items() if not m))
    print('ActivationCount != 1 (count, node, type, inbound list-A links):', dict(cnt) or 'none')

def cmd_delta(G, a, b):
    A, B = flow(a), flow(b); fa, fb = set(A['fin']), set(B['fin'])
    print('completions added:', sorted(set(B['comp']) - set(A['comp'])), '| GUIDs added:', [g for g in B['guid'] if g not in A['guid']])
    for n in A['inp']:
        if n not in B['inp']: print(' - %s %s' % ('to FINISHED' if n in fb else 'gone       ', G.desc(n)), '' if A['inp'][n] == (1, 0) else '(count %d, mask %s)' % (A['inp'][n][0], maskname(A['inp'][n][1])))
    for n in sorted(fb - fa):
        if n not in A['inp']: print(' + FINISHED (never seen in progress) %s' % G.desc(n))
    for n in B['inp']:
        if n not in A['inp']: print(' + in progress %s' % G.desc(n), '' if B['inp'][n] == (1, 0) else '(count %d, mask %s)' % (B['inp'][n][0], maskname(B['inp'][n][1])))
        elif A['inp'][n] != B['inp'][n]: print(' ~ %s: (count, mask) %s -> %s' % (G.desc(n)[:60], A['inp'][n], B['inp'][n]))

def cmd_finished(G, dumps):
    fin = set()
    for d in dumps: fin |= set(flow(d)['fin'])
    fin.discard(0); c = Counter(); odd = []
    for n in fin:
        gate = G.ty(n) == 'd65a6753'
        k = ('gate d65a6753: ced85689=%s, inbound>1: %s' % (G.props[str(n)].get('ced85689'), G.inA[n] > 1)) if gate else \
            ('list-B target' if n in G.Bsrc else 'NEITHER')
        c[k] += 1
        if gate and n in G.Bsrc or k == 'NEITHER': odd.append(G.desc(n))
    print('finished nodes over %d dumps: %d' % (len(dumps), len(fin)))
    for k, v in c.most_common(): print('  %3d %s' % (v, k))
    print('  exceptions:', odd or 'none')
    print('  types of the list-B targets:', Counter(G.ty(n) for n in fin if G.ty(n) != 'd65a6753').most_common())

def cmd_indeg(G):
    bad = [k for k, n in G.N.items() if n['#d9000d42']['#b5184450'] != G.inA[int(k)]]
    print('nodes: %d; #b5184450 == inbound list-A links on %d; differs on %d' % (len(G.N), len(G.N) - len(bad), len(bad)))
    print('distribution of #b5184450:', sorted(Counter(n['#d9000d42']['#b5184450'] for n in G.N.values()).items())[:12])

def guidtab(path):
    T = json.load(open(path)); return {g: (a, t) for g, a, t, o in T}, {a: (g, t) for g, a, t, o in T}

def cmd_guids(G, tab, dump):
    byg, bya = guidtab(tab); pre = defaultdict(list)
    for n, ps in G.props.items():
        v = ps.get('f22c0512')
        if isinstance(v, int) and n in G.N: pre['%08x' % v].append(int(n))
    for i, g in enumerate(flow(dump)['guid']):
        a, t = byg.get(g, ('--------', 'not in the table'))
        print('%2d %s content id %s type %s  nodes with f22c0512 = first 4 bytes: %s' % (i, g, a, t, ['%08X %s' % (n, G.ty(n)) for n in pre.get(g[:8], [])]))

def cmd_content(G, tab, ids):
    byg, bya = guidtab(tab); MT = S.MT; pre = defaultdict(list)
    for n, ps in G.props.items():
        v = ps.get('f22c0512')
        if isinstance(v, int) and n in G.N: pre['%08x' % v].append(int(n))
    def jo(s):
        h = 0
        for c in s.lower().encode():
            h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
        h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return '%08x' % ((h + (h << 15)) & 0xffffffff)
    for x in ids:
        a = x.lower() if len(x) == 8 and all(c in '0123456789abcdefABCDEF' for c in x) else jo(x)
        r = bya.get(a)
        if not r: print('%-16s %s: not in the content table' % (x, a)); continue
        g, t = r
        print('%-16s %s type %s GUID %s mission %s nodes %s' % (x, a, t, g, MT.get(a, ['?'])[0], [G.desc(n)[:70] for n in pre.get(g[:8], [])]))

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    c, a = sys.argv[1], sys.argv[2:]
    G = Graph(a[0])
    if c == 'lists': cmd_lists(G, a[1:])
    elif c == 'delta': cmd_delta(G, a[1], a[2])
    elif c == 'finished': cmd_finished(G, a[1:])
    elif c == 'indeg': cmd_indeg(G)
    elif c == 'guids': cmd_guids(G, a[1], a[2])
    elif c == 'content': cmd_content(G, a[1], a[2:])
    else: sys.exit('unknown command ' + c)

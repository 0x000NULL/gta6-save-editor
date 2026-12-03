# save_recipe_test.py - tests the "consistent skipped mission" recipe ON PAPER: applies it to the save before a real
# mission pass and scores every predicted field against the save the game wrote after the pass. Nothing is written.
#
#   python save_recipe_test.py A47.json BEFORE.json AFTER.json CONTENT_ID NODE PORT [--scope ID] [--learn DUMP ...]
#   e.g. (Just a Scratch -> Lab Fees; run from the scratch folder):
#   python save_recipe_test.py a47.json flow/65d0da8d.json flow/97d0c460.json 2d7d2164 AA6777D0 option1 \
#          --learn wf1/save/dumps/gf-s0.json flow/b22133b2.json flow/65d0da8d.json
#
# Recipe under test (see findings/save.md):
#   R1 ScriptGameCompletion += {CONTENT_ID, type 1}, list kept sorted by signed id
#   R2 Stats_2: #702d5a0c@story000 = CONTENT_ID; #88b7a27f@SCOPE = 1; #6c7628d0@SCOPE > 0;
#               #d3526971.story@story000 += 0.99; #d3526971.#00000000@story000 += 0.495
#   R3 Discovery FlagState[CONTENT_ID].StateFlags |= 0x80
#   R4 ScriptFlow: fire PORT of NODE and run the graph forward:
#        list A target -> activate; list B target -> finished (and out of the in-progress list);
#        a finished node never activates; a46faa0e without components passes 'continue' on at once;
#        d65a6753 without components and with ced85689 <= 1 passes on at once and is finished when it has > 1 inbound
#        link; 1868b8dd counts activations and passes on when the count reaches its inbound link count;
#        a type never seen in progress in the --learn dumps (default: BEFORE only) is taken to run at once and to fire
#        its only port; every other node waits (in progress, ActivationCount 1, mask 0; an 8ea8f71f objective node gets
#        mask 0x88 when its property e64e0807 is 1, else 0x08).
# The game does more between the two saves than pass one mission (timers run out, messages are read), so R4 is scored
# only on nodes the fired port can reach.
# stdlib only; needs save_diff.py beside it.
import sys, os, json, argparse
from collections import Counter, deque
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import save_diff as S

PORT = {'read': '44db7dcc', '46dd3f46': '46dd3f46', 'received': 'aa19692e', 'unlocked': '19759604', 'continue': '304d4edd',
        '35749c75': '35749c75', 'completed': '362e5b2f', 'activated': '84b14d71', 'fail': '894a7a12', 'option1': 'bc3baa01',
        'option2': 'ce764e76', 'pass': 'e1c0e231', 'f9c1a50c': 'f9c1a50c'}
U = lambda x: x & 0xffffffff

def find(o, k):
    if isinstance(o, dict):
        if k in o: return o[k]
        for v in o.values():
            r = find(v, k)
            if r is not None: return r

def load(path):
    b = dict(S.blocks(path))
    fl = find(b['d9851844'], '$0xb1c573d9')
    return dict(b=b, inp={U(s['$0xe30a73b2']): (s['$0xfd24cf9c'], s['$0x7c27f103']) for s in fl['$0xaabfe8db']},
                fin={U(s['$0xe30a73b2']) for s in fl['$0xe528edb8']},
                comp=[it['$0xea0ddfb4']['$data'][2:] for it in find(b['5299e475'], '$0x7ed0c5af')],
                stats=S.stats_view(S.body('0635cbd9', b['0635cbd9'])),
                disc={int(e['$0xacec22be']['$data'], 16): e['$0x56df0684'] for e in find(b['940e954d'], '$0xe7c7e525')})

class Graph:
    def __init__(self, a47):
        A = json.load(open(a47)); self.N = A['#e492ee45']
        self.ced = {int(k): v for k, v in A['#eab9e422']['#b9d2406c'].get('ced85689', {}).items()}
        self.e64 = {}
        for g in A['#eab9e422'].values():
            if isinstance(g, dict) and 'e64e0807' in g: self.e64 = {int(k): v for k, v in g['e64e0807'].items()}
    def ty(self, n): return self.N[str(n)]['#3165b05d'][:8]
    def indeg(self, n): return self.N[str(n)]['#d9000d42']['#b5184450']
    def comps(self, n): return len(self.N[str(n)]['#e7a3009e'].get('#e7a3009e', []))
    def ports(self, n): return {p: (l['#50c89589'], l['#d8cbfcd9']) for p, l in self.N[str(n)]['#d9000d42']['#dfa67420'].items()}

def simulate(G, inp, fin, node, port, waits):
    """returns (in-progress dict, finished set, reached set, notes)"""
    inp = dict(inp); fin = set(fin); reached = set(); notes = []
    q = deque([(node, PORT[port])]); inp.pop(node, None)
    while q:
        n, p = q.popleft()
        la, lb = G.ports(n).get(p, ([], []))
        for t in la:                                    # activate
            reached.add(t)
            if t in fin: continue
            if t in inp:
                c, m = inp[t]
                if c < G.indeg(t): inp[t] = (c + 1, m)
                if G.ty(t) == '1868b8dd' and inp[t][0] >= G.indeg(t): inp.pop(t); q.append((t, PORT['continue']))
                continue
            ty = G.ty(t)
            if G.comps(t) == 0 and ty == 'a46faa0e': q.append((t, PORT['continue'])); continue
            if G.comps(t) == 0 and ty == 'd65a6753' and G.ced.get(t, 0) <= 1:
                if G.indeg(t) > 1: fin.add(t)
                q.append((t, PORT['continue'])); continue
            if ty == '1868b8dd' and G.indeg(t) <= 1: q.append((t, PORT['continue'])); continue
            if ty not in waits and ty != '1868b8dd':
                ps = list(G.ports(t))
                if len(ps) == 1: q.append((t, ps[0]))
                elif ps: notes.append('%08X %s runs at once but has %d ports: not followed' % (t, ty, len(ps)))
                continue
            inp[t] = (1, (0x88 if G.e64.get(t) else 0x08) if ty == '8ea8f71f' else 0)   # objective: unlocked (+ activated)
        for t in lb:                                    # terminate
            reached.add(t); inp.pop(t, None); fin.add(t)
    return inp, fin, reached, notes

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('a47'); ap.add_argument('before'); ap.add_argument('after'); ap.add_argument('content'); ap.add_argument('node'); ap.add_argument('port')
    ap.add_argument('--scope'); ap.add_argument('--learn', nargs='*')
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    G = Graph(a.a47); B, A = load(a.before), load(a.after)
    C = a.content.lower(); scope = (a.scope or C).lower(); node = int(a.node, 16)
    sc = S.NAMES.get(scope, '#' + scope)
    ok = lambda name, pred, real: print('  %-5s %-52s predicted %-12s game wrote %s' % ('RIGHT' if pred == real else 'WRONG', name, pred, real))
    print('R1 completion')
    ok('new ScriptGameCompletion entries', sorted(set(B['comp']) | {C}) == sorted(A['comp']), True)
    sg = lambda h: int(h, 16) - (1 << 32) if int(h, 16) >> 31 else int(h, 16)
    ok('list sorted by signed id after insert', sorted(B['comp'] + [C], key=sg) == A['comp'], True)
    print('R2 stats')
    g = lambda st, k: st.get(k)
    k1 = '?IntData/#702d5a0c.#00000000@story000'
    ok(k1, '%08x' % int(C, 16), '%08x' % U(g(A['stats'], k1)))
    k2 = '#456ae73c/#88b7a27f.#00000000@' + sc; ok(k2, 1, g(A['stats'], k2))
    k3 = '#97232209/#6c7628d0.#00000000@' + sc; ok(k3 + ' > 0', True, (g(A['stats'], k3) or 0) > 0)
    k4 = '?FloatData/#d3526971.story@story000'; ok(k4, round(g(B['stats'], k4) + 0.99, 2), round(g(A['stats'], k4), 2))
    k5 = '?FloatData/#d3526971.#00000000@story000'; ok(k5, round(g(B['stats'], k5) + 0.495, 3), round(g(A['stats'], k5), 3))
    n_other = sum(1 for k in set(A['stats']) | set(B['stats']) if A['stats'].get(k) != B['stats'].get(k)) - 5
    print('        %d other stats changed between the two saves (gameplay: distance, time, kills ...): not predicted' % n_other)
    print('R3 discovery')
    ok('FlagState[%s].StateFlags' % C, hex(B['disc'].get(int(C, 16), 0) | 0x80), hex(A['disc'].get(int(C, 16), 0)))
    print('        other FlagState changes not predicted:', {('%08x' % k): (hex(B['disc'].get(k, 0)), hex(v)) for k, v in A['disc'].items()
                                                              if B['disc'].get(k) != v and k != int(C, 16)})
    print('R4 flow: fire %s of %08X (%s)' % (a.port, node, G.ty(node)))
    waits = set()
    for f in (a.learn or [a.before]): waits |= {G.ty(n) for n in load(f)['inp']}
    inp, fin, reached, notes = simulate(G, B['inp'], B['fin'], node, a.port, waits)
    for x in notes[:4]: print('        note:', x)
    if len(notes) > 4: print('        ... %d more notes of that kind' % (len(notes) - 4))
    R = reached | {node}
    pn = {n for n in inp if n not in B['inp']}; an = {n for n in A['inp'] if n not in B['inp']} & R
    pf = fin - B['fin']; af = (A['fin'] - B['fin']) & R
    pg = {n for n in B['inp'] if n not in inp}; ag = {n for n in B['inp'] if n not in A['inp']} & R
    def score(name, p, r):
        print('  %-34s predicted %2d, game %2d (within reach of the fired port): right %2d, missed %2d, extra %2d' % (name, len(p), len(r), len(p & r), len(r - p), len(p - r)))
        for lab, ns in (('missed', sorted(r - p)), ('extra ', sorted(p - r))):
            for n in ns[:8]: print('        %s %08X %s' % (lab, n, G.ty(n)))
            if len(ns) > 8: print('        ... %d more %s' % (len(ns) - 8, lab.strip()))
    score('nodes newly in progress', pn, an); score('nodes newly finished', pf, af); score('nodes gone from in progress', pg, ag)
    cm = [(n, inp[n], A['inp'][n]) for n in inp if n in A['inp'] and n in R and inp[n] != A['inp'][n]]
    same = sum(1 for n in inp if n in A['inp'] and n in R and inp[n] == A['inp'][n])
    print('  ActivationCount / mask of reached nodes in progress in both: %d equal, %d differ' % (same, len(cm)))
    for n, p, r in cm: print('        %08X %s predicted (count, mask) %s, game %s' % (n, G.ty(n), p, r))
    out = {n for n in A['inp'] if n not in B['inp']} - R
    print('  not reachable from the fired port (other things happened between the saves): %d new in progress, %d new finished, %d gone'
          % (len(out), len((A['fin'] - B['fin']) - R), len({n for n in B['inp'] if n not in A['inp']} - R)))

if __name__ == '__main__': main()

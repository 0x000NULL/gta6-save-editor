# save_apply.py - predicts what the game writes to the story save when content nodes report a result.
# Works on decoded JSON dumps (names/dumpstory.js output, e.g. <SP>/flow/*.json), never on real save files;
# writes nothing except the optional --out JSON.
#
#   python save_apply.py DUMP NODE[:CODE] [NODE[:CODE] ...] [--event NODE:PORT ...] [--out pred.json] [--learn DUMP ...]
#       NODE = hex node id of a content node (types 35d4c724 / 5ccd7730 / 16a2ba4b / 3a48571f / b5dacfe6),
#       CODE = result code (default 0 = normal pass -> option1, or `completed` for 35d4c724).
#       --event NODE:PORT fires an extra port (port name or hash) after the posts, e.g. a message `received`.
#   python save_apply.py --test        predicts the 4 real passes of the player's line from their predecessor
#                                      and scores every field (run with SP = the scratch folder as working dir, or set SP).
#
# Model (sources: findings/save.md, findings/branch.md section 3 and 5, structure_sim.py runner rules):
#   result:  node leaves the in-progress list (kind 0, NOT finished); tokens 6b2d33c9 + per-result token added;
#            completion id = content name hash when the content kind is storymission / contactmission / flowtask;
#            port = option(code+1) (`completed` for 35d4c724) is fired.
#   fire:    list-A targets activated, then list-B targets terminated (finished + active list-A descendants dropped,
#            the cascade stops at d65a6753 merges; dropped 1868b8dd joins are finished).
#   activate: finished -> nothing; already active -> ActivationCount+1 up to #b5184450 (1868b8dd fires at the max);
#            a46faa0e / d65a6753(ced85689<=1) without components pass `continue` (the merge is finished if it has >1
#            inputs); 8bc1ed56 = flag test (option2 if flag true); cda832e2 = token test (option2 if present);
#            fea4e5f0 adds token 6e4a88bf; 933d1311 sets flag e9806307 = 1e720953; 587765de adds its GUID to the
#            content set and stops; dd87b432 holds token 7bf6dc5f while active; types seen in progress in the --learn
#            dumps wait (count 1, mask 0; 8ea8f71f mask 0x88 if e64e0807 else 0x08); other types fire their one port.
# shortcut: activity gates (23bc0e20) and timer / clock / area gates are taken as still waiting; mission-script
#           writes (its own tokens and flags, stats, rewards) are not modelled - see findings/save.md section 13.
# stdlib only; needs save_diff.py beside it and, under SP: a47.json, wf1/branch/props.json, wf1/save/guidtab.json.
import sys, os, json, uuid, argparse
from collections import deque
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import save_diff as S

SP = os.environ.get('SP') or r'H:\GTA6\research-scratch'
PORT = dict(read='44db7dcc', received='aa19692e', unlocked='19759604', cont='304d4edd', completed='362e5b2f',
            activated='84b14d71', fail='894a7a12', option1='bc3baa01', option2='ce764e76', option3='35749c75',
            option4='46dd3f46', option5='f9c1a50c', pass_='e1c0e231')
PORT['continue'] = PORT['cont']; PORT['pass'] = PORT['pass_']
OPT = [PORT['option%d' % i] for i in range(1, 6)]
RESULT_TOKEN = ['dffe57d6', 'd8d93120', '320f66aa', 'b071b9a5', '6f85d81e']
CONTENT = {'35d4c724', '5ccd7730', '16a2ba4b', '3a48571f', 'b5dacfe6', '587765de'}
COMPLETES = {'303b6e25': 'storymission', '98eb7fe1': 'contactmission', 'cbde051f': 'flowtask'}
FWD = {'8c92cd03', '7706f79a', 'c0d84a70', 'aa9ac97d', '887a8613', '62b83456', '0a09362e', '530aa6e3', '33112d05', 'a1726db3'}
# fired-port mask bits (08d17348:f_38bb2b), stored in the save as $0x7c27f103
MASK = {'44db7dcc': 0x1, '46dd3f46': 0x2, 'aa19692e': 0x4, '19759604': 0x8, '304d4edd': 0x10, '35749c75': 0x20, '362e5b2f': 0x40,
        '84b14d71': 0x80, '894a7a12': 0x100, 'bc3baa01': 0x200, 'ce764e76': 0x400, 'e1c0e231': 0x800, 'f9c1a50c': 0x1000}
U = lambda x: x & 0xffffffff
sg = lambda x: x - (1 << 32) if x >> 31 else x


class Graph:
    def __init__(self, sp=SP):
        A = json.load(open(os.path.join(sp, 'a47.json')))
        self.N = A['#e492ee45']
        self.ced = {int(k): v for k, v in A['#eab9e422']['#b9d2406c'].get('ced85689', {}).items()}
        self.P = {}                                       # property -> {node int: value}, correct widths
        for grp in json.load(open(os.path.join(sp, 'wf1', 'branch', 'props.json')))['node'].values():
            for p, m in grp.items(): self.P.setdefault(p, {}).update({int(k): v for k, v in m.items()})
        self.content = {uuid.UUID(g).bytes_le.hex(): (name, kind) for g, name, kind, _ in json.load(open(os.path.join(sp, 'wf1', 'save', 'guidtab.json')))}
    def ty(self, n): return self.N[str(n)]['#3165b05d'][:8] if str(n) in self.N else '????????'
    def maxact(self, n): return self.N[str(n)]['#d9000d42']['#b5184450']
    def comps(self, n): return len(self.N[str(n)]['#e7a3009e'].get('#e7a3009e', []))
    def links(self, n): return self.N[str(n)]['#d9000d42']['#dfa67420']
    def prop(self, p, n): return self.P.get(p, {}).get(n)
    def content_of(self, n):
        g = self.prop('f22c0512', n)
        return self.content.get(g, (None, None)) if g else (None, None)


def find(o, k):
    if isinstance(o, dict):
        if k in o: return o[k]
        for v in o.values():
            r = find(v, k)
            if r is not None: return r


def load(path):
    """the fields this tool predicts, read from a decoded dump"""
    b = dict(S.blocks(path))
    fl = find(b['d9851844'], '$0xb1c573d9')
    cp = b['c5c89169']['$0x24d043f2']['$0xc5c89169']['$0x45a134ec']
    return dict(
        inp={U(s['$0xe30a73b2']): (s['$0xfd24cf9c'], s['$0x7c27f103']) for s in fl['$0xaabfe8db'] if s['$0xe30a73b2']},
        fin={U(s['$0xe30a73b2']) for s in fl['$0xe528edb8']} - {0},   # an empty list is saved as one zero entry
        guids=[uuid.UUID(g['$0x7ba4461c']['$data']).bytes_le.hex() for g in fl['$0x93206268']],
        comp=[it['$0xea0ddfb4']['$data'][2:] for it in find(b['5299e475'], '$0x7ed0c5af')],
        tokens={e['$0x964561c1']['$data'][2:] for e in b['8496351d']['$0x7a47cb05']['$0x8496351d']['$0x87fcfc4b']},
        flags={e['$0x6098a50e']['$data'][2:]: e['$0xf4e53011'] for e in cp['$0x7e28a2a9']})


class Apply:
    def __init__(self, G, st, waits):
        self.G, self.waits = G, waits
        self.inp, self.fin = dict(st['inp']), set(st['fin'])
        self.guids, self.comp = [g for g in st['guids'] if int(g, 16)], list(st['comp'])
        self.tokens, self.flags = set(st['tokens']), dict(st['flags'])
        self.q, self.notes = deque(), []

    def result(self, n, code=0):
        G, t = self.G, self.G.ty(n)
        if t not in CONTENT - {'587765de'}: self.notes.append('%08X is type %s, not a waiting content node' % (n, t))
        if n not in self.inp: self.notes.append('%08X was not in progress; posted anyway' % n)
        self.inp.pop(n, None)
        for p in ('6b2d33c9', RESULT_TOKEN[code]):
            v = G.prop(p, n)
            if v and int(v, 16): self.tokens.add(v)
        name, kind = G.content_of(n)
        if kind in COMPLETES:
            if name not in self.comp: self.comp = sorted(self.comp + [name], key=lambda h: sg(int(h, 16)))
        elif name: self.notes.append('%08X content %s kind %s: no completion entry written (kind not seen completing)' % (n, name, kind))
        self.fire(n, PORT['completed'] if t == '35d4c724' else OPT[code]); self.run()

    def event(self, n, port, stay=False):
        """PostNodeEvent kind 0 (leave) or kind 1 (stay active, port bit ORed into the mask, f_7b7d8d)"""
        port = PORT.get(port, port)
        if stay and n in self.inp: self.inp[n] = (self.inp[n][0], self.inp[n][1] | MASK.get(port, 0))
        elif not stay: self.inp.pop(n, None)
        self.fire(n, port); self.run()

    def fire(self, n, port): self.q.append((n, port))

    def run(self):
        while self.q:
            n, port = self.q.popleft()
            l = self.G.links(n).get(port)
            if not l: continue
            for t in l['#50c89589']: self.activate(t)
            for t in l['#d8cbfcd9']:
                if t not in self.fin: self.terminate(t)

    def leave(self, n, port):
        self.inp.pop(n, None); self.fire(n, port)

    def activate(self, n):
        G, t = self.G, self.G.ty(n)
        if n in self.inp:                                     # f_31cca1: count inbound signals
            c, m = self.inp[n]
            if c < G.maxact(n): self.inp[n] = (c + 1, m)
            if t == '1868b8dd' and self.inp[n][0] >= G.maxact(n): self.leave(n, PORT['cont'])
            if t == 'd65a6753' and self.inp[n][0] >= G.ced.get(n, 1): self.fin.add(n); self.leave(n, PORT['cont'])
            return
        if n in self.fin: return
        if G.comps(n) == 0 and t == 'a46faa0e': return self.fire(n, PORT['cont'])
        if G.comps(n) == 0 and t == 'd65a6753' and G.ced.get(n, 1) <= 1:
            if G.maxact(n) > 1: self.fin.add(n)
            return self.fire(n, PORT['cont'])
        if t in FWD or (t == '1868b8dd' and G.maxact(n) <= 1): return self.fire(n, PORT['cont'])
        if t == '8bc1ed56': return self.fire(n, OPT[1] if self.flags.get(G.prop('e9806307', n)) is True else OPT[0])
        if t == 'cda832e2': return self.fire(n, OPT[1] if G.prop('6e4a88bf', n) in self.tokens else OPT[0])
        if t == 'fea4e5f0':
            v = G.prop('6e4a88bf', n)
            if v and int(v, 16): self.tokens.add(v)
            return self.fire(n, PORT['cont'])
        if t == '933d1311':
            self.flags[G.prop('e9806307', n)] = bool(G.prop('1e720953', n)); return self.fire(n, PORT['cont'])
        if t == '587765de':
            g = G.prop('f22c0512', n)
            if g and g not in self.guids: self.guids.append(g)
            return self.fire(n, OPT[0])                       # has no outputs in this graph
        if t == 'dd87b432':
            v = G.prop('7bf6dc5f', n)
            if v and int(v, 16): self.tokens.add(v)
        if t in self.waits or t in CONTENT or t in ('1868b8dd', 'dd87b432', '23bc0e20') or (t in ('a46faa0e', 'd65a6753') and G.comps(n)):
            self.inp[n] = (1, (0x88 if G.prop('e64e0807', n) else 0x08) if t == '8ea8f71f' else 0)
            return
        ps = [p for p, l in G.links(n).items() if l['#50c89589'] or l['#d8cbfcd9']]
        if len(ps) == 1: return self.fire(n, ps[0])
        if ps: self.notes.append('%08X type %s runs at once but has %d linked ports: not followed' % (n, t, len(ps)))

    def drop(self, n):
        self.inp.pop(n, None)
        if self.G.ty(n) == 'dd87b432': self.tokens.discard(self.G.prop('7bf6dc5f', n))

    def terminate(self, n):                                   # f_7b84ee + cascade (structure_sim.py)
        G = self.G
        self.drop(n); self.fin.add(n)
        seen, st = set(), [n]
        while st:
            x = st.pop()
            for l in G.links(x).values():
                for t in l['#50c89589']:
                    if G.ty(t) == 'd65a6753' or t in seen: continue
                    seen.add(t); st.append(t)
        for t in seen:
            if t in self.inp:
                self.drop(t)
                if G.ty(t) == '1868b8dd': self.fin.add(t)

    def state(self):
        return dict(inp=self.inp, fin=self.fin, guids=self.guids, comp=self.comp, tokens=self.tokens, flags=self.flags)


def learn(paths):
    G = GRAPH[0]
    return {G.ty(n) for p in paths for n in load(p)['inp']}


GRAPH = []


def predict(G, before, posts, events=(), waits=None):
    st = load(before) if isinstance(before, str) else before
    a = Apply(G, st, waits if waits is not None else {G.ty(n) for n in st['inp']})
    for n, c in posts: a.result(n, c)
    for n, p in events: a.event(n, p)
    return a.state(), a.notes


def score(B, P, A):
    """field-by-field: prediction P vs real save A, both relative to the save before (B)"""
    out = []
    def setscore(name, pb, pa, rb, ra):
        padd, pdel, radd, rdel = pa - pb, pb - pa, ra - rb, rb - ra
        out.append((name + ' added', len(padd & radd), len(radd - padd), len(padd - radd), sorted(radd - padd), sorted(padd - radd)))
        out.append((name + ' removed', len(pdel & rdel), len(rdel - pdel), len(pdel - rdel), sorted(rdel - pdel), sorted(pdel - rdel)))
    setscore('in-progress', set(B['inp']), set(P['inp']), set(B['inp']), set(A['inp']))
    both = [n for n in P['inp'] if n in A['inp'] and (n not in B['inp'] or P['inp'][n] != B['inp'][n] or A['inp'][n] != B['inp'][n])]
    ok = [n for n in both if P['inp'][n] == A['inp'][n]]
    out.append(('(count, mask) of new/changed entries', len(ok), len(both) - len(ok), 0, sorted(set(both) - set(ok)), []))
    setscore('finished', B['fin'], P['fin'], B['fin'], A['fin'])
    out.append(('completion list (exact, ordered)', int(P['comp'] == A['comp']), int(P['comp'] != A['comp']), 0,
                sorted(set(A['comp']) - set(P['comp'])), sorted(set(P['comp']) - set(A['comp']))))
    setscore('tokens', B['tokens'], P['tokens'], B['tokens'], A['tokens'])
    fk = lambda d: {(k, v) for k, v in d.items()}
    setscore('flags (key, value)', fk(B['flags']), fk(P['flags']), fk(B['flags']), fk(A['flags']))
    out.append(('content GUID set (exact)', int(set(P['guids']) == set(g for g in A['guids'] if int(g, 16))),
                int(set(P['guids']) != set(g for g in A['guids'] if int(g, 16))), 0, [], []))
    return out


TESTS = [  # (label, before, after, outcome node, code, completion id, dumps learnt from = saves up to `before`)
    ('Gone Fishing', 'wf1/save/dumps/ch1-v2.json', 'wf1/save/dumps/ow-v3.json', 0x8584206E, 0, '03da4607',
     ['flow/e87d9c01.json', 'wf1/save/dumps/ch1-v2.json']),
    ('Gear Up', 'flow/674e3004.json', 'flow/b22133b2.json', 0x941FF956, 0, '5cb7db5c',
     ['flow/e87d9c01.json', 'wf1/save/dumps/ch1-v2.json', 'wf1/save/dumps/ow-v3.json', 'wf1/save/dumps/gf-s0.json', 'wf1/save/dumps/v41.json', 'flow/674e3004.json']),
    ('Just a Scratch', 'flow/b22133b2.json', 'flow/65d0da8d.json', 0x1F918674, 0, 'd244cb70',
     ['flow/e87d9c01.json', 'wf1/save/dumps/ch1-v2.json', 'wf1/save/dumps/ow-v3.json', 'wf1/save/dumps/gf-s0.json', 'wf1/save/dumps/v41.json', 'flow/674e3004.json', 'flow/b22133b2.json']),
    ('Lab Fees', 'flow/65d0da8d.json', 'flow/97d0c460.json', 0xAA6777D0, 0, '2d7d2164',
     ['flow/e87d9c01.json', 'wf1/save/dumps/ch1-v2.json', 'wf1/save/dumps/ow-v3.json', 'wf1/save/dumps/gf-s0.json', 'wf1/save/dumps/v41.json', 'flow/674e3004.json', 'flow/b22133b2.json', 'flow/65d0da8d.json']),
    ('open-world unlock (no pass: oracle mode only)', 'wf1/save/dumps/ow-v3.json', 'wf1/save/dumps/gf-s0.json', None, 0, None,
     ['flow/e87d9c01.json', 'wf1/save/dumps/ch1-v2.json', 'wf1/save/dumps/ow-v3.json']),
]


def replay(G, ap, A, rounds=10):
    """ORACLE, for diagnosis only: fire what the later save A shows happened in the interval besides the pass
    (gates that opened, nodes that left through their only port, ports ORed into a mask) and run the rules on."""
    bit2port = {v: k for k, v in MASK.items()}
    done = []
    for _ in range(rounds):
        ev = []
        for n, (c, m) in list(ap.inp.items()):
            if n not in A['inp'] and n not in A['fin']:
                t = G.ty(n); ps = [p for p, l in G.links(n).items() if l['#50c89589'] or l['#d8cbfcd9']]
                if t in ('a46faa0e', 'd65a6753'): ev.append((n, PORT['cont'], False))
                elif len(ps) == 1: ev.append((n, ps[0], False))
            elif n in A['inp']:
                for b, p in bit2port.items():
                    if A['inp'][n][1] & b and not m & b: ev.append((n, p, True))
        if not ev: break
        for n, p, stay in ev:
            if n in ap.inp: ap.event(n, p, stay); done.append('%08X:%s%s' % (n, p, ':stay' if stay else ''))
    return done


def test(G, verbose):
    tot = {}
    for mode in ('pass only (the prediction)', 'pass + interval events read from the later save (oracle diagnosis)'):
      print('#### mode:', mode)
      tot = {}
      for label, b, a, node, code, cid, lrn in TESTS:
        B, A = load(os.path.join(SP, b)), load(os.path.join(SP, a))
        waits = {G.ty(n) for p in lrn for n in load(os.path.join(SP, p))['inp']}
        if node is None and not mode.startswith('pass +'): continue
        ap = Apply(G, B, waits)
        if node is not None: ap.result(node, code)
        done = replay(G, ap, A, 20) if mode.startswith('pass +') else []
        P, notes = ap.state(), ap.notes
        assert cid is None or cid in P['comp'], 'completion id not predicted'
        print('== %s: %s -> %s, post %s result %d' % (label, b, a, '%08X' % node if node else '-', code))
        if done: print('   oracle events (%d):' % len(done), ' '.join(done[:14]), '...' if len(done) > 14 else '')
        for x in notes: print('   note:', x)
        print('   %-40s %5s %6s %5s' % ('field', 'right', 'missed', 'extra'))
        for name, r, m, e, ml, el in score(B, P, A):
            print('   %-40s %5d %6d %5d' % (name, r, m, e))
            t = tot.setdefault(name, [0, 0, 0]); t[0] += r; t[1] += m; t[2] += e
            if verbose:
                h = lambda xs: ' '.join(('%08X %s' % (x, G.ty(x))) if isinstance(x, int) else str(x) for x in xs[:12]) + (' ...' if len(xs) > 12 else '')
                if ml: print('        missed:', h(ml))
                if el: print('        extra :', h(el))
      print('== total over the transitions above (%s)' % mode)
      for name, (r, m, e) in tot.items(): print('   %-40s %5d %6d %5d' % (name, r, m, e))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dump', nargs='?'); ap.add_argument('posts', nargs='*')
    ap.add_argument('--event', nargs='*', default=[]); ap.add_argument('--out'); ap.add_argument('--learn', nargs='*')
    ap.add_argument('--test', action='store_true'); ap.add_argument('-v', action='store_true')
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    G = Graph(); GRAPH.append(G)
    if a.test: return test(G, a.v)
    st = load(a.dump)
    waits = learn(a.learn) if a.learn else learn([a.dump])
    posts = [(int(x.split(':')[0], 16), int(x.split(':')[1]) if ':' in x else 0) for x in a.posts]
    events = [(int(x.split(':')[0], 16), x.split(':')[1]) for x in a.event]
    P, notes = predict(G, st, posts, events, waits)
    for x in notes: print('note:', x)
    print('in progress %d (+%d -%d), finished %d (+%d), completions %d, tokens %d (+%d -%d), flags %d, content GUIDs %d'
          % (len(P['inp']), len(set(P['inp']) - set(st['inp'])), len(set(st['inp']) - set(P['inp'])), len(P['fin']),
             len(P['fin'] - st['fin']), len(P['comp']), len(P['tokens']), len(P['tokens'] - st['tokens']),
             len(st['tokens'] - P['tokens']), len(P['flags']), len(P['guids'])))
    if a.out:
        json.dump({'in_progress': [{'Id': '%08X' % n, 'ActivationCount': c, 'mask': m} for n, (c, m) in sorted(P['inp'].items(), key=lambda x: sg(x[0]))],
                   'finished': ['%08X' % n for n in sorted(P['fin'], key=sg)], 'completions': P['comp'],
                   'tokens': sorted(P['tokens']), 'flags': P['flags'],
                   'content_guids': [str(uuid.UUID(bytes_le=bytes.fromhex(g))) for g in P['guids']], 'notes': notes},
                  open(a.out, 'w'), indent=1)


if __name__ == '__main__': main()

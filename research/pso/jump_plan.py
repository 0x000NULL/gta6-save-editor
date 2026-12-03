# jump_plan.py - offline re-implementation of the game's built-in flow jump ("put the story at these nodes"):
#   08d17348 T17881.v12 -> T3830.v15 -> solver T20072.v4 (f_6a3e7d) -> applier T3813.v8 (f_82c1d1) -> job T14500 (f_825967).
# Solver = re-implementation of runner_solver.solve with exact orders (see below). Added here (see findings/jump.md):
# plan enumeration (T3577.v5 f_85fefd, step enumerator T1087.v5 f_84a056, "last node per type" set f_3f8493),
# per-item options (f_ba434), link effects (f_77a00d + cancel closure T10966.v4 f_8bfad0), the auto-fire pass of
# flag bit 2 (state 1 f_80f83b, chooser T15386.v4 f_2ff2d4, block test T10966.v5 f_8bfbc1) and the final
# active-set rule (state 2 f_77947c). The job always starts from the ROOT: the current save state is not an input.
#
#   python jump_plan.py plan   [--flags N] [--sp DIR] [--quiet] [--af pass|restart] NODEHEX ...  plan + resulting active / finished sets
#   python jump_plan.py check  [--flags N] [--sp DIR]                        jump to each real save's waiting nodes, compare
#   python jump_plan.py selftest                                             synthetic graph, asserts
# SP default = $SP or the research scratch folder (needs a47.json, dada.json, flowsum.py, flow/<hash>.json). stdlib only.
# Solver (2026-12-02, findings/solverorder.md): own exact copy `solve` below (insertion-ordered port sets, the
# game's rule pick T17801.v4 incl. its unstable .NET IntroSort, step order f_3f8899, coverage test f_3f81c9).
import json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff
P = {w: joaat(w) for w in ('continue', 'option1', 'option2', 'option3', 'option4', 'option5', 'pass', 'fail',
                           'unlocked', 'activated', 'completed', 'read', 'received')}
PNAME = {v: k for k, v in P.items()}
F_A07E6 = [P[w] for w in ('continue', 'option1', 'option2', 'option3', 'pass', 'fail', 'unlocked', 'activated',
                          'completed', 'read', 'received')]          # f_a07e6 order; option4/5 are not in it
MASK = {P['read']: 1, P['option4']: 2, P['received']: 4, P['unlocked']: 8, P['continue']: 0x10, P['option3']: 0x20,
        P['completed']: 0x40, P['activated']: 0x80, P['fail']: 0x100, P['option1']: 0x200, P['option2']: 0x400,
        P['pass']: 0x800, P['option5']: 0x1000}                    # f_38bb2b
T_MERGE, T_AND = 0xd65a6753fd8fadc9, 0x1868b8dd8cac6a0d            # T24556 (the only T21780 type), T2819
T27477 = {0x49269997, 0x8ea8f71f, 0x92bae128, 0x9ecdb096, 0xa4a8db73, 0xcb534cdb, 0xfd6790df}
EXIT = {0x8ea8f71f: [P['completed'], P['fail']],                  # T1924.s4 (vtable 0x40a790 / 0x17a9a3 / 0x356fb4)
        0x49269997: [P['option1'], P['fail']],
        0xcb534cdb: [P['option1'], P['option2'], P['fail']]}
NO_AUTO = {0x23bc0e20, 0x35a6102b, 0xb0e83671}                      # T12912 implementers: never auto-fired
MAGIC = {0xd0bcac1c, 0x988c61cf, 0x7029d66b, 0xd766c0c6, 0x2ac4f9a7}  # f_85fefd constants (not story000 node ids)
DECLARED = {0x017110817110e700: (0x304d4edd, ), 0x0347376fefc0dbf8: (0x304d4edd, ), 0x037a2875562e102e: (0x304d4edd, ), 0x04d9f8ecb1ded448: (0x304d4edd, ), 0x06801be903da6e05: (0x304d4edd, ), 0x07228b6baa6c0f5e: (0x304d4edd, ), 0x0a09362ee26b1d60: (0x304d4edd, ), 0x0a1711459970f052: (0x304d4edd, ), 0x0ade31df78fdd98f: (0x362e5b2f, ), 0x0d9e2d1b0f798c9c: (0x304d4edd, ), 0x0e6afcf95a0e3219: (0x304d4edd, ), 0x16a2ba4ba3d0c830: (0xbc3baa01, 0xce764e76, 0x35749c75, ), 0x17ccc125edf2c9d2: (0x304d4edd, ), 0x17e6e1e00596be7a: (0x304d4edd, ), 0x1868b8dd8cac6a0d: (0x304d4edd, ), 0x199510138cab7541: (0x304d4edd, ), 0x1f4d7e69626f0507: (0x304d4edd, ), 0x23bc0e2067bbcb8d: (0x304d4edd, ), 0x2650618e953a03e6: (0x304d4edd, ), 0x27cb992f30bd0fdd: (0x304d4edd, ), 0x28450e1e0415de6e: (0x304d4edd, ), 0x2a6bd59d540c33f4: (0x304d4edd, ), 0x2b21ea5e26409d27: (0x304d4edd, ), 0x2f5a98ef235161ae: (0x304d4edd, ), 0x30e5236831dd0e51: (), 0x3110876715756af4: (), 0x35a6102bac061a71: (0x304d4edd, ), 0x35d4c7240a9e5aac: (0x362e5b2f, ), 0x372c532dfa52f076: (0x304d4edd, ), 0x37789ae5480e449c: (0x304d4edd, ), 0x3a48571f839379a0: (0xbc3baa01, 0xce764e76, 0x35749c75, 0x46dd3f46, ), 0x3b9bf9ead06717c1: (0x304d4edd, ), 0x3c22aef73c4bc138: (), 0x3d9916a23dde7511: (), 0x3e72c8b868bb5c02: (0x304d4edd, ), 0x3ebc1e63dcde6b8b: (0x304d4edd, ), 0x4036c152aa797b7e: (0x304d4edd, ), 0x40836152c8480d3c: (), 0x42f78b3d92a43db0: (0x304d4edd, ), 0x46a3aa4ee113f19b: (), 0x4920affcce4494d1: (0x362e5b2f, ), 0x49269997b11e4efd: (0xbc3baa01, 0x44db7dcc, 0xaa19692e, ), 0x4946951228caa367: (0x304d4edd, ), 0x4a8dd6936d6ae13f: (0x304d4edd, ), 0x4d0fcceeadfda4d5: (), 0x4d559aaefd9d3888: (0x304d4edd, ), 0x535f02c05cb9878d: (), 0x54f97fb418f87c3f: (), 0x587765de85fce63c: (), 0x58ac6609437beb76: (0x304d4edd, ), 0x599aa6bd74f08a8c: (0x304d4edd, ), 0x5a8957fac7b14108: (), 0x5b5fb3449de98c07: (0xe1c0e231, 0x894a7a12, ), 0x5b921995c8f9121c: (0x304d4edd, ), 0x5ccd7730774944e5: (0xbc3baa01, 0xce764e76, ), 0x61a532d5107267d4: (0x304d4edd, ), 0x62b83456dd233b68: (0x304d4edd, ), 0x62d73203c7c7b91f: (0x304d4edd, ), 0x632cc2376b5c2d64: (0x304d4edd, ), 0x652f76ed93bce205: (0x304d4edd, ), 0x66682881b38b08ad: (0x304d4edd, ), 0x67abefa7a6607599: (0x304d4edd, ), 0x6ed504043f38198d: (0x304d4edd, ), 0x72d5b19ecf23049c: (0x362e5b2f, ), 0x74a2f7b1a394e574: (0xbc3baa01, 0xce764e76, 0x35749c75, 0x46dd3f46, 0xf9c1a50c, ), 0x770aec342dceed5b: (0xbc3baa01, 0xce764e76, ), 0x791877bdb4e20e50: (0x304d4edd, ), 0x796697aa191abd2f: (0x304d4edd, ), 0x7d32751986a28c87: (0x304d4edd, ), 0x7d48e66e5b7ae975: (0x304d4edd, ), 0x80770cf1ceecb081: (0x304d4edd, ), 0x81c1de883ede8318: (0x304d4edd, ), 0x835d31c912d1f66e: (0x304d4edd, ), 0x8444885f2c749f81: (0x304d4edd, ), 0x84bca83bfe048109: (0x304d4edd, ), 0x8592a4d42582012c: (0x304d4edd, ), 0x86b0ea7c0abe3cf3: (), 0x86ea4bc735b566c9: (), 0x87876b39932b9263: (0x304d4edd, ), 0x887a861353a340a9: (0x304d4edd, ), 0x89dccab8274868ea: (0x304d4edd, ), 0x8b17245927575616: (0x304d4edd, ), 0x8bc1ed564994ce54: (0xbc3baa01, 0xce764e76, ), 0x8c2bd999e8f6253c: (0x304d4edd, ), 0x8c92cd03bf996c11: (0x304d4edd, ), 0x8ea8f71f7cf3a042: (0x894a7a12, 0x362e5b2f, 0x84b14d71, 0x19759604, ), 0x8f0807829de4d57f: (0x304d4edd, ), 0x910b5c0d65ab8947: (0x304d4edd, ), 0x9228d3caa21c5f54: (0x304d4edd, ), 0x92bae128e46cecef: (0x362e5b2f, 0x84b14d71, ), 0x933d1311f27245ff: (0x304d4edd, ), 0x96a8381300bb324e: (0x304d4edd, ), 0x97c56bbe95a9004f: (0xbc3baa01, 0xce764e76, ), 0x97d8d62d366fa0e8: (0x304d4edd, ), 0x9c1df6dd6daba7aa: (0x304d4edd, ), 0x9d0a8bb4aea6be69: (0x304d4edd, ), 0x9e78a8055536758e: (), 0x9ecdb0966c45bf68: (0x362e5b2f, ), 0x9fbbadd61552dc31: (0x304d4edd, ), 0xa026ad94cb081e8f: (0x304d4edd, ), 0xa1726db35ac09fc1: (0x304d4edd, ), 0xa46faa0e1aff04c3: (0x304d4edd, ), 0xa4a8db73c5e77119: (0x362e5b2f, 0x84b14d71, ), 0xa4b3475b4037491c: (0x304d4edd, ), 0xa52390c52368059a: (0x304d4edd, ), 0xa9d9d69823f04cc4: (0x304d4edd, ), 0xaa86b07e315365b1: (0x304d4edd, ), 0xaf3d1bb79dffec2f: (0x304d4edd, ), 0xb0e836712952005a: (0x304d4edd, ), 0xb194b164528baded: (0x304d4edd, ), 0xb23d20907371556a: (0x304d4edd, ), 0xb41c7b269b7295ea: (), 0xb4be0e40dcbd42fc: (0x304d4edd, ), 0xb4f21af3e5472f0e: (0x304d4edd, ), 0xb51a2b0f1584e1ce: (0x304d4edd, ), 0xb5522ff57101ca9e: (0x304d4edd, ), 0xb5dacfe62a7d6ea8: (0xbc3baa01, 0xce764e76, 0x35749c75, 0x46dd3f46, 0xf9c1a50c, ), 0xb6d12ced873f80a9: (0x304d4edd, ), 0xb72f3453a67d7d8a: (0x304d4edd, ), 0xb753a9936155a070: (0x304d4edd, ), 0xb891afdcc2dd5a3d: (), 0xbb9aaa1419475fd7: (0x304d4edd, ), 0xbc982eec4958ef9b: (0x304d4edd, ), 0xbcc729860242158e: (0x304d4edd, ), 0xbd4865ce24aaf798: (0x304d4edd, ), 0xc5f50286c8bca27f: (), 0xc673abb0216f7151: (0x304d4edd, ), 0xcb2e34cdc366e49a: (0x304d4edd, ), 0xcb534cdb70184ca5: (0xbc3baa01, 0xce764e76, 0x44db7dcc, 0xaa19692e, ), 0xcb62622b63524b29: (), 0xcb860fb089452b43: (), 0xcda832e2e5e4bec6: (0xbc3baa01, 0xce764e76, ), 0xce3f76348cf58517: (), 0xd07db4dc1a107df0: (0x362e5b2f, ), 0xd241308ac5472355: (0x304d4edd, ), 0xd65a6753fd8fadc9: (0x304d4edd, ), 0xd6a4221db182323a: (0x304d4edd, ), 0xd711b90ec67bf188: (0x304d4edd, ), 0xda783ed1c652dd46: (0x304d4edd, ), 0xdc63277907ca3439: (), 0xdd87b432a17b1797: (), 0xdd9259e492d89acc: (0x304d4edd, ), 0xe044d4f79dac45c3: (0x304d4edd, ), 0xe27bb851ff398241: (), 0xe3f0759d28b5f6a0: (), 0xe49121b971ae5889: (), 0xe823dd2a9a539af1: (0x304d4edd, ), 0xe9eb8af7845fcf13: (), 0xea5c4b15e37e8344: (0x304d4edd, ), 0xeaca5170d12ac2c5: (0x304d4edd, ), 0xef14bff9569d1dd9: (0xe1c0e231, 0x894a7a12, ), 0xf05743e8f22560af: (), 0xf4ba5a8b75c63cde: (0x304d4edd, ), 0xf5daaedb83ca79dd: (0x304d4edd, ), 0xf7d90ee0b8418288: (), 0xfb4e0fbb0cfba0a7: (0x304d4edd, ), 0xfc17e504b2685797: (0x304d4edd, ), 0xfc588bad7d923fff: (), 0xfd6790df848733a8: (0x362e5b2f, ), 0xfe2a2aafb37e2463: (0x304d4edd, ), 0xfe89aea0b3f8cc99: (0x304d4edd, ), 0xfe8bf44938d61daa: (0x304d4edd, ), 0xfea4e5f071cfda09: (0x304d4edd, ), 0xfecdd4056de434b2: (0x304d4edd, )}   # type -> ports its data class implements (port interfaces, f_a05e8)
NONE = 0xffffffff

def t32(t): return t >> 32

# ---------------------------------------------------------------------- exact solver orders (findings/solverorder.md)
# Every set/dictionary the solver iterates is a b6cb0ceb HashSet / Dictionary: slots appended at +4 (lastIndex) when
# the free list is empty (HashSet.Add f_161789), resize copies slots in place (f_1616a5), enumerators walk slots
# 0..lastIndex. Nothing is removed in the solver, so iteration order = insertion order: dicts below keep it.
def net_introsort(a, cmp, cap):                   # b6cb0ceb T5544.v4 f_21bcbd -> f_21bd39 / f_e05af (.NET 4.5 IntroSort)
    def swap_if_greater(i, j):
        if i != j and cmp(a[i], a[j]) > 0: a[i], a[j] = a[j], a[i]
    def part(lo, hi):                              # PickPivotAndPartition f_e05af
        mid = lo + (hi - lo) // 2
        swap_if_greater(lo, mid); swap_if_greater(lo, hi); swap_if_greater(mid, hi)
        piv = a[mid]; a[mid], a[hi - 1] = a[hi - 1], a[mid]
        l, r = lo, hi - 1
        while l < r:
            l += 1
            while cmp(a[l], piv) < 0: l += 1
            r -= 1
            while cmp(piv, a[r]) < 0: r -= 1
            if l >= r: break
            a[l], a[r] = a[r], a[l]
        a[l], a[hi - 1] = a[hi - 1], a[l]
        return l
    def intro(lo, hi, depth):
        while hi > lo:
            n = hi - lo + 1
            if n <= 16:
                if n == 2: swap_if_greater(lo, hi)
                elif n == 3: swap_if_greater(lo, hi - 1); swap_if_greater(lo, hi); swap_if_greater(hi - 1, hi)
                elif n > 3:                        # insertion sort
                    for i in range(lo, hi):
                        j, t = i, a[i + 1]
                        while j >= lo and cmp(t, a[j]) < 0: a[j + 1] = a[j]; j -= 1
                        a[j + 1] = t
                return
            # shortcut: heapsort branch (depth 0) not implemented; unreachable for lists < 2**(depth/2), asserted
            assert depth > 0, 'introsort depth limit reached: heapsort not implemented'
            depth -= 1
            p = part(lo, hi); intro(p + 1, hi, depth); hi = p - 1
    fl, c = 0, cap
    while c >= 1: fl += 1; c //= 2                 # FloorLog2 as coded (counts bits) on keys.Length = capacity
    if len(a) >= 2: intro(0, len(a) - 1, 2 * fl)
    return a

def pick_rules(m, x, cands, need):                 # T17801.v4 f_387482 (default strategy of a 7ff12a93 owner)
    cnt = lambda r: len(m.rule[(x, r)]['ands'])    # T5208.s10 = number of '#d066f3fe' chain members
    if need == 1:                                  # strict '<': the FIRST rule with the fewest members
        best, bc = NONE, 2147483647
        for r in cands:
            if cnt(r) < bc: best, bc = r, cnt(r)
        return [best]
    a = [(r, cnt(r)) for r in cands]               # List<(rule, count)>; capacity 0 -> 4 -> 8 -> 16 -> 32
    cap = 0
    while cap < len(a): cap = cap * 2 if cap else 4
    net_introsort(a, lambda u, v: (u[1] > v[1]) - (u[1] < v[1]), cap)   # comparison f_d89ea: count.CompareTo
    return [r for r, _ in a[:need]]                # Array.Copy(0..need) then Select(rule) (f_d89ff)

def solve(m, targets):
    """T20072.v4 f_6a3e7d with the game's iteration orders; returns the shape of runner_solver.solve plus
    steps = [(owner, ports in insertion order, chosen rules with chain members)] (f_3f8899, T1087)."""
    from runner_solver import Fail, K_ROOT, K_NOFM
    OD = collections.OrderedDict
    chosen, fired, forbidden = OD(), OD(), OD()    # solver +32, +40, +64
    queue = collections.deque(); inq = set(); root = None
    def excluded(owner, rid):                      # f_3f90c1
        for n, ports in forbidden.items():
            for p in ports:
                if (owner, rid) in m.byport.get((n, p), ()): return (n, p)
    def choose(owner, rid):                        # f_3f9591 -> f_3f92a6 (forbidden), f_3f94ad (fired)
        s = chosen.setdefault(owner, OD())
        if rid in s: return
        s[rid] = None
        r = m.rule.get((owner, rid))
        if r is None: return
        for n, ports in r['nots']:
            for p in ports: forbidden.setdefault(n, OD())[p] = None
        tn, tp = r['trig']
        fired.setdefault(tn, OD())[tp] = None
        if tn not in inq: queue.append(tn); inq.add(tn)
    for t in targets:
        if t not in m.node: raise Fail('target %08X has no metadata' % t)
        o, rid = m.node[t]
        if rid == NONE: queue.append(o); inq.add(o)
        else:
            x = excluded(o, rid)
            if x: raise Fail('target %08X: rule %d of %08X excluded by %08X.%08x' % (t, rid, o, x[0], x[1]))
            choose(o, rid)
    while queue:
        x = queue.popleft(); inq.discard(x)
        o = m.own.get(x)
        if o is None: raise Fail('%08X is not a rule owner' % x)
        if o['kind'] == K_ROOT: root = x
        elif o['kind'] == K_NOFM:
            cands = [r for r in o['rules'] if not excluded(x, r)]
            if len(cands) < o['need']: raise Fail('%08X: %d of %d alternatives left, %d needed' % (x, len(cands), len(o['rules']), o['need']))
            if len(cands) > o['need']: cands = pick_rules(m, x, cands, o['need'])
            for r in cands: choose(x, r)
        else:
            for r in o['rules']:
                e = excluded(x, r)
                if e: raise Fail('%08X: rule %d excluded by %08X.%08x' % (x, r, e[0], e[1]))
                choose(x, r)
    # f_3f8899: BFS from the root. The game re-enqueues already-emitted owners and rescans their successors; that
    # only adds duplicates AFTER each id's first occurrence (an owner is first enqueued when its last trigger is
    # first dequeued), so skipping duplicates gives the same step order.
    trig = lambda y: [m.rule[(y, r)]['trig'][0] for r in chosen[y] if (y, r) in m.rule]   # T5208.s8
    steps, seen, q = [], set(), collections.deque([root])
    while q:
        x = q.popleft()
        if x in seen: continue
        steps.append((x, list(fired.get(x, ())), [r for r in chosen.get(x, ()) if (x, r) in m.rule and m.rule[(x, r)]['ands']]))
        seen.add(x)
        cand = OD()                                # T10471 in 'chosen' order (the game scans every owner)
        for y in chosen:
            if x in trig(y): cand[y] = None
        for y in cand:
            if all(t in seen for t in trig(y)): q.append(y)
    if len(steps) != len(chosen) + 1: raise Fail('steps %d != owners %d + 1 (0x6a444c)' % (len(steps), len(chosen)))
    cov = OD((t, m.node[t]) for t in targets)      # f_3f81c9: (owner, rule) of every target must be some step's
    for owner, ports, rules in steps:              # owner (rule -1) or one of its listed rules
        for t, (o, rid) in list(cov.items()):
            if o == owner and (rid == NONE or rid in rules): del cov[t]
    if cov: raise Fail('targets not covered (f_3f81c9): ' + ' '.join('%08X' % t for t in cov))
    return dict(root=root, chosen=chosen, fired=fired, forbidden=forbidden, steps=steps, complete=True)

class Jump:
    def __init__(self, sp):
        from runner_solver import Meta
        from runner_sim import Graph
        self.sp = sp
        self.m = Meta(os.path.join(sp, 'dada.json'))
        self.g = Graph(os.path.join(sp, 'a47.json'))
        d = json.load(open(os.path.join(sp, 'dada.json')))['#2043f8dd']
        self.nofire = {int(k): bool(v.get('#730a7cfe')) for k, v in d.items()}            # T5208.s3
        self.default = {int(k): int(v['#ba74bd82'][0], 16) if v.get('#ba74bd82') else 0 for k, v in d.items()}  # T5208.s4
    def typ(self, n): return self.g.n[n]['type']
    def declared(self, n):
        dp = DECLARED.get(self.typ(n), ())
        return [p for p in F_A07E6 if p in dp]
    def below(self, b, out):              # T10966.v4: all nodes under b over list A (declared ports), merges not entered
        for q in self.declared(b):
            for t in self.g.A(b, q):
                if t not in self.g.n or self.typ(t) == T_MERGE or t in out: continue   # game has no visited test
                out[t] = None; self.below(t, out)
        return out
    # ------------------------------------------------------------------ plan (T3577 / T1087 / f_3f8493)
    def step_items(self, owner, ports, rules, targets):   # T1087.v5 f_84a056, quirks kept
        m = self.m; ri, mi = 0, -1
        while True:
            n0 = 0
            if rules:
                n0 = len(m.rule[(owner, rules[ri])]['ands'])
                if mi + 1 >= n0: ri += 1; mi = 0
                else: mi += 1
            if ri >= len(rules):
                yield owner, list(ports), 'owner'; return
            node, port = m.rule[(owner, rules[ri])]['ands'][mi]
            if node in targets and not ports:
                if ri + 1 >= len(rules): return            # step ends: the owner is NOT yielded
                mi = n0; continue
            yield node, [port], 'member'
    def last_of_type(self, steps, targets):               # f_3f8493 -> plan.+16 ("b17")
        m = self.m; tr = {}
        for t in targets:
            o, rid = m.node[t]
            tr.setdefault(o, rid)
        last = {}
        for owner, ports, rules in reversed(steps):
            if owner in tr:
                if tr[owner] == NONE: last.setdefault(self.typ(owner), owner)
                else:
                    for rid in rules:
                        found = False
                        for node, port in reversed(m.rule[(owner, rid)]['ands']):
                            if not found:
                                if node in targets:
                                    found = True; last.setdefault(self.typ(node), owner)   # the game stores the OWNER here
                            else: last.setdefault(self.typ(node), node)
            else:
                last.setdefault(self.typ(owner), owner)
                for rid in rules:
                    for node, port in reversed(m.rule[(owner, rid)]['ands']): last.setdefault(self.typ(node), node)
        return set(last.values())
    # ------------------------------------------------------------------ the job (T14500)
    af = 'pass'                                           # auto-fire timing model, see the auto-fire loop
    def run(self, targets, flags=30):
        targets = list(dict.fromkeys(targets))
        r = solve(self.m, targets)                            # raises runner_solver.Fail when the game gets no plan
        tset = set(targets)
        steps = r['steps']
        S1 = self.last_of_type(steps, tset)
        b16 = not (tset & MAGIC)
        fb = sum(1 << (k + 1) for k in range(3, 8) if flags & (1 << k))   # flag bits 3..7 -> option bits 4..8
        acts, counts, applied, finished, log = [], collections.OrderedDict(), collections.OrderedDict(), collections.OrderedDict(), []
        def apply(n, ports, how, opt):                        # f_6eed91 (ApplyPort) + f_77a00d (links)
            for p in ports:
                if p not in DECLARED.get(self.typ(n), ()): raise RuntimeError('port %08x not declared by %08X: f_a05e8 fails the job' % (p, n))
            for p in ports:
                acts.extend(self.g.A(n, p))
                for b in self.g.B(n, p):
                    for x in [b] + list(self.below(b, collections.OrderedDict())):
                        if x not in finished: finished[x] = n
            applied[n] = list(ports); log.append((n, list(ports), how, opt))
        def flush():                                          # +88 -> +104
            for t in acts: counts[t] = counts.get(t, 0) + 1
            del acts[:]
        # state 0: play the plan, item by item, steps in solver order
        for owner, ports, rules in steps:
            for n, prt, how in self.step_items(owner, ports, rules, tset):
                if n in tset and not prt: continue            # f_85fefd: a target without ports is not played
                opt = 1 | (2 if b16 else 0) | (4 if (n not in S1 or n in tset) else 0) | fb | (512 if flags & 256 else 0)
                apply(n, prt, how, opt)
        flush()
        # states 1 + 4: auto-fire (flag bit 1), passes repeated until one fires nothing
        if flags & 2:
            while True:
                flush(); fired = False
                for n, c in list(counts.items()):
                    if n in tset or n in applied or n in finished: continue
                    ports = self.choose(n)
                    if ports is None: continue
                    t = self.typ(n)
                    if t == T_MERGE and c < (self.g.n[n]['join_n'] or 0): continue
                    if t == T_AND and c < self.g.n[n]['max']: continue
                    if self.blocks(n, tset): continue
                    apply(n, ports, 'auto', 1 | 4 | 8 | fb); fired = True
                    # f_80f83b starts the item (e435bf6c f_e25ce runs it at once) and, if it is still pending at the
                    # next candidate, returns 255; the next call flushes +88 and rescans +104 from the start.
                    # 'pass' = every item completes synchronously, 'restart' = every item is pending. Which ApplyPort
                    # awaits really suspend is not decoded; check both (findings/solverorder.md section 4).
                    if self.af == 'restart': break
                if not fired: break
        flush()
        # state 2: build the active set
        active = collections.OrderedDict()
        for n, c in counts.items():
            if n in finished: continue
            ap = n in applied
            mask = 0
            for p in applied.get(n, ()): mask |= MASK.get(p, 0)
            fired = [p for p, b in MASK.items() if mask & b]
            keep = not ap; t = self.typ(n)
            if t32(t) in T27477:
                found = False
                for p in EXIT.get(t32(t), ()):                # quirk: 'found' is not reset per port
                    if p in fired: found = True
                    if not found: keep = True
            elif t == T_MERGE: keep = True
            if not keep: continue
            fl = 2 | (4 if (n not in tset and t == T_MERGE and c >= (self.g.n[n]['join_n'] or 0)) else 0)
            active[n] = dict(count=c, mask=mask, max=self.g.n[n]['max'], flags=fl)
        return dict(solver=r, steps=steps, log=log, active=active, finished=finished, applied=applied, S1=S1)
    def choose(self, n):                                  # T15386.v4 f_2ff2d4
        if self.nofire.get(n, True): return None
        t = self.typ(n)
        if t32(t) in NO_AUTO: return None
        dec = self.declared(n)
        if t32(t) in T27477:
            ex = EXIT.get(t32(t))
            if not ex: return dec
            out = [p for p in dec if p not in ex]
            out.append(self.default[n] if self.default[n] in ex else ex[0])
            return out
        if self.default[n]: return [self.default[n]]
        gp = list(self.g.n[n]['ports'])
        if gp: return [gp[0]]
        return [dec[0]] if dec else None
    def blocks(self, n, tset):                            # T10966.v5 f_8bfbc1 (the game ignores its port argument)
        for q in self.declared(n):
            for b in self.g.B(n, q):
                if b in tset or set(self.below(b, collections.OrderedDict())) & tset: return True
        return False

CONTENT = {0x35d4c724, 0x5ccd7730, 0x16a2ba4b, 0x3a48571f, 0xb5dacfe6}    # 17ca1d94:T4883 types that wait

def fmt(j, n):
    return '%08X(%08x)' % (n, t32(j.typ(n)) if n in j.g.n else 0)

def cmd_plan(j, targets, flags, quiet=False):
    res = j.run(targets, flags)
    r = res['solver']
    print('targets', ' '.join('%08X' % t for t in targets), 'flags', flags, 'root %08X' % r['root'],
          'owners', len(r['chosen']), 'steps', len(res['steps']))
    print('PLAN (played in this order; opt = f_ba434 value passed to ApplyPort):')
    for n, ports, how, opt in res['log']:
        if quiet and how == 'auto': continue
        print('  %-6s %s fires %s  opt=%d' % (how, fmt(j, n), ','.join(PNAME.get(p, '%08x' % p) for p in ports) or '-', opt))
    print('played', sum(1 for x in res['log'] if x[2] != 'auto'), 'auto-fired', sum(1 for x in res['log'] if x[2] == 'auto'),
          'ACTIVE', len(res['active']), 'FINISHED', len(res['finished']))
    return res

def cmd_check(j, flags):
    import importlib.util                                 # the scratch folder copy of flowsum.py knows where the dumps are
    spec = importlib.util.spec_from_file_location('flowsum_sp', os.path.join(j.sp, 'flowsum.py'))
    flowsum = importlib.util.module_from_spec(spec); spec.loader.exec_module(flowsum)
    for h, lab in (('6b214962', 'Gone Fishing'), ('b22133b2', 'Gear Up'), ('65d0da8d', 'Just a Scratch'), ('97d0c460', 'Lab Fees')):
        x = flowsum.load(h)
        prog = {s[0]: (s[1], s[2] or 0) for s in x['steps']}; fin = set(x['act'])
        for mode in ('content', 'all'):
            tg = [n for n in prog if n in j.m.node and (mode == 'all' or t32(j.typ(n)) in CONTENT)]
            try: res = j.run(tg, flags)
            except Exception as e: print(h, lab, mode, 'FAIL', e); continue
            act = set(res['active']); fn = set(res['finished']); sp_ = set(prog)
            both = act & sp_
            print('%s %-14s %-7s targets %3d | active %3d save %3d both %3d jump-only %3d save-only %3d '
                  '(count equal %d, mask equal %d) | finished %3d save %3d both %3d' % (
                  h, lab, mode, len(tg), len(act), len(sp_), len(both), len(act - sp_), len(sp_ - act),
                  sum(1 for n in both if res['active'][n]['count'] == prog[n][0]),
                  sum(1 for n in both if res['active'][n]['mask'] == prog[n][1]), len(fn), len(fin), len(fn & fin)))
            yield h, lab, mode, tg, res, prog, fin

def selftest():
    # R(1) -c-> X(2) -c-> T(3, content target); X also -> S(4, relay) -c-> U(5, content); S/U are side nodes
    class G: pass
    class M: pass
    A46, CT, c = 0xa46faa0e1aff04c3, 0x35d4c7240a9e5aac, P['continue']
    j = Jump.__new__(Jump); j.g = G(); j.m = M()
    j.g.n = {1: dict(type=A46, ports={c: ([2], [])}, max=0, join_n=None), 2: dict(type=A46, ports={c: ([3, 4], [])}, max=1, join_n=None),
             3: dict(type=CT, ports={}, max=1, join_n=None), 4: dict(type=A46, ports={c: ([5], [])}, max=1, join_n=None),
             5: dict(type=CT, ports={}, max=1, join_n=None)}
    j.g.A = lambda n, p: j.g.n[n]['ports'].get(p, ((), ()))[0]
    j.g.B = lambda n, p: j.g.n[n]['ports'].get(p, ((), ()))[1]
    j.m.node = {1: (1, NONE), 2: (3, 0), 3: (3, NONE), 4: (5, 0), 5: (5, NONE)}
    j.m.own = {1: dict(kind=0x021f098a, need=1, rules=[]), 3: dict(kind=0x4f485502, need=1, rules=[0]),
               5: dict(kind=0x4f485502, need=1, rules=[0])}
    j.m.rule = {(3, 0): dict(trig=(1, c), nots=[], ands=[(2, c)]), (5, 0): dict(trig=(2, c), nots=[], ands=[(4, c)])}
    j.m.byport = {}
    j.nofire = {1: False, 2: False, 3: True, 4: False, 5: True}; j.default = {k: 0 for k in range(1, 6)}
    r0 = j.run([3], flags=0); r2 = j.run([3], flags=2)
    assert list(r0['active']) == [3, 4], r0['active']          # no auto-fire: side relay 4 stays active
    assert list(r2['active']) == [3, 5], r2['active']          # flag 2: relay 4 auto-fired, content 5 waits
    assert r2['active'][3]['count'] == 1 and not r2['finished']
    assert [x[0] for x in r2['log']] == [1, 2, 4]
    # .NET IntroSort quirks (f_21bd39): size 3 is not stable, sizes 4..16 are (insertion sort), larger ones are sorted
    k = lambda u, v: (u[1] > v[1]) - (u[1] < v[1])
    assert net_introsort([('a', 1), ('b', 1), ('c', 0)], k, 4) == [('c', 0), ('b', 1), ('a', 1)]
    assert [x[0] for x in net_introsort([(i, i % 2) for i in range(6)], k, 8)] == [0, 2, 4, 1, 3, 5]
    big = net_introsort([(i, (i * 7) % 5) for i in range(19)], k, 32)
    assert [x[1] for x in big] == sorted(x[1] for x in big) and sorted(big) == [(i, (i * 7) % 5) for i in range(19)]
    print('selftest ok')

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == 'selftest': selftest(); sys.exit()
    cmd = a.pop(0); flags = 30; quiet = False
    SP = os.environ.get('SP') or r'H:\GTA6\research-scratch'
    while a and a[0].startswith('--'):
        k = a.pop(0)
        if k == '--flags': flags = int(a.pop(0), 0)
        elif k == '--sp': SP = a.pop(0)
        elif k == '--quiet': quiet = True
        elif k == '--af': Jump.af = a.pop(0)
    sys.path.insert(0, SP)
    j = Jump(SP)
    if cmd == 'plan':
        res = cmd_plan(j, [int(x, 16) for x in a], flags, quiet)
        print('active:', ' '.join('%s#%d/m%d' % (fmt(j, n), v['count'], v['mask']) for n, v in res['active'].items()))
        print('finished:', ' '.join('%08X' % n for n in res['finished']))
    elif cmd == 'check':
        for _ in cmd_check(j, flags): pass

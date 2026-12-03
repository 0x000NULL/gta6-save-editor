# structure_meta.py - checks what the flow METADATA file (dada.json) is, by re-deriving it from the flow GRAPH (a47.json).
# Prints one line per test with the counts that match / do not match.   python structure_meta.py
# Vocabulary used here (names are ours):
#   anchor  = node that is not a plain chain link (list-A in-degree != 1 or list-A out-degree != 1); has a rule entry
#   member  = chain link (exactly one list-A input and one list-A target); belongs to one alternative of an anchor
#   alternative (#e2ef1d25 entry) = one incoming segment of an anchor: trigger (upstream anchor, port) + chain members
# stdlib only.  SP = folder with a47.json / dada.json.
import json, os, sys, collections
SP = os.environ.get('SP') or r'H:\GTA6\research-scratch'
A = json.load(open(os.path.join(SP, 'a47.json'))); D = json.load(open(os.path.join(SP, 'dada.json')))
N = A['#e492ee45']; M = D['#2043f8dd']; T = D['#3ed8929d']; P = D['#80c1c929']
C = collections.Counter; dd = collections.defaultdict
MERGE, JOIN = 'd65a6753fd8fadc9', '1868b8dd8cac6a0d'
KIND = {'021f098a': 'root', '7fc5e913': 'leaf', '4f485502': 'fork', '506c1c9b': 'choice', '7ff12a93': 'merge'}
CED = A['#eab9e422']['#b9d2406c']['ced85689']
ty = lambda n: N[n]['#3165b05d']
inA, inB, outA, outB = dd(list), dd(list), {}, {}
for n, v in N.items():
    oa, ob = [], []
    for p, l in v['#d9000d42']['#dfa67420'].items():
        for t in map(str, l['#50c89589']): inA[t].append((n, p)); oa.append((p, t))
        for t in map(str, l['#d8cbfcd9']): inB[t].append((n, p)); ob.append((p, t))
    outA[n], outB[n] = oa, ob
def line(name, c): print('%-66s %s' % (name, dict(c)))

# 0. node fields
line('max activations (#b5184450) == list-A in-degree, join+merge', C(v['#d9000d42']['#b5184450'] == len(inA[n]) for n, v in N.items() if ty(n) in (MERGE, JOIN)))
line('max activations == 1, every other type', C(v['#d9000d42']['#b5184450'] == 1 for n, v in N.items() if ty(n) not in (MERGE, JOIN) and inA[n]))
line('types having a node with list-A in-degree >= 2', C(ty(n)[:8] for n in N if len(inA[n]) >= 2))
line('root id (#671d4ee2) is the only node without list-A input', C([str(A['#671d4ee2']) == n for n in N if not inA[n]]))

# 1. anchors / members
anch = {n for n in N if len(inA[n]) != 1 or len(outA[n]) != 1}
line('rule entries (#3ed8929d) == anchors', C([set(T) == anch]))
alt = {}
for n, t in T.items():
    for a in t['#e2ef1d25']: alt[a['id']] = (n, a)
def down(n):
    while n not in anch: n = outA[n][0][1]
    return n
def up(n):                      # -> (upstream anchor, its port, chain from the anchor down to n)
    chain = [n]
    while True:
        s, p = inA[chain[-1]][0]
        if s in anch: return s, p, chain[::-1]
        chain.append(s)
c = C(); memb = dd(set)
for n, m in M.items():
    r = m['#7263d15a']; ref, idx = str(r['#15c49498']), r['#fbb54295']
    if n in anch:
        c['anchor: ref self, index none' if (ref == n and idx == 0xFFFFFFFF) else 'anchor: OTHER'] += 1; continue
    a = alt[idx][1]; u, p, _ = up(n); memb[idx].add(n)
    ok = ref == down(n) == alt[idx][0] and (str(a['#2aed1825']['#dbbbd306']), a['#2aed1825']['#b3c87e6a']) == (u, p)
    c['member: ref = downstream anchor + alt, alt trigger = upstream anchor+port' if ok else 'member: OTHER'] += 1
line('per-node ref (#7263d15a)', c)

# 2. alternatives = incoming segments; "also" list = chain members; trigger = a real list-A link
c1, c2, c3, c4 = C(), C(), C(), C()
for x, t in T.items():
    segs = [up(s)[:2] if s not in anch else (s, p) for s, p in inA[x]]         # (upstream anchor, port) per input
    alts = t['#e2ef1d25']
    for a in alts:
        trig = (str(a['#2aed1825']['#dbbbd306']), a['#2aed1825']['#b3c87e6a'])
        andl = {(str(b['#11555451']), b['#47cd519f']) for b in a['#d066f3fe']}
        c1[andl == {(m, outA[m][0][0]) for m in memb[a['id']]}] += 1
        c2[trig in segs] += 1
    if ty(x) == JOIN and len(set(segs)) == 1 and len(segs) > 1: exp = 1        # fork -> join from one trigger
    else: exp = len(segs)
    k = KIND[t['#2210f816']]
    c3[(k, len(alts) == exp)] += 1
    want = CED.get(x) if k == 'merge' else (len(alts) if ty(x) == JOIN else 1)
    c4[(k, t['#ecc3919f'] == want)] += 1
line('"also" list (#d066f3fe) == chain members of the alternative', c1)
line('trigger (#2aed1825) == upstream anchor + port of an input segment', c2)
line('alternative count == input segments (1 for fork->join)', c3)
line('required count (#ecc3919f): merge=prop ced85689, join=n alts, else 1', c4)

# 3. kind.  "choice" = two or more linked ports inside one group of mutually exclusive ports
OPT = {'bc3baa01', 'ce764e76', '35749c75', '46dd3f46', 'f9c1a50c'}            # option1..option5
EXCL = [OPT, {'362e5b2f', '894a7a12'}, {'e1c0e231', '894a7a12'}]            # {completed, fail}, {pass, fail}
def kind(x):
    if not inA[x]: return 'root'
    if ty(x) == MERGE and len(inA[x]) >= 2: return 'merge'
    if not outA[x]: return 'leaf'
    ports = {p for p, t in outA[x]}
    if any(len(ports & g) >= 2 for g in EXCL): return 'choice'
    return 'fork'
line('kind (#2210f816) vs derived kind', C((KIND[t['#2210f816']], kind(x)) for x, t in T.items()))
line('per-port lists hold only ports of an exclusive group', C(any(set(v['#b3c8fa58']) <= g for g in EXCL) for v in P.values()))
line('per-port lists (#80c1c929) exist exactly for kind choice', C([set(P) == {x for x, t in T.items() if KIND[t['#2210f816']] == 'choice'}]))

# 4. "not" list vs per-port dependents: alt in P[C][p]  <=>  alt has a not-entry for C that does not list p
RP, RN = dd(set), dd(set)
for cn, v in P.items():
    for p, lst in v['#b3c8fa58'].items():
        for e in lst: RP[e['#fbb54295']].add((cn, p))
for i, (x, a) in alt.items():
    for b in a['#b5e276ad']:
        cn = str(b['#8b1ca56c']); S = set(b['#5e05011e'])
        for p in P.get(cn, {'#b3c8fa58': {}})['#b3c8fa58']:
            if p not in S: RN[i].add((cn, p))
line('"not" list (#b5e276ad) <=> per-port dependents (#80c1c929)', C(('equal' if RP[i] == RN[i] else 'differ') for i in alt))
# 4b. derive the dependents relation from the graph (choice ports that dominate an alternative)
dep = {}
for _ in range(80):
    changed = False
    for i, (x, a) in alt.items():
        u, p = str(a['#2aed1825']['#dbbbd306']), a['#2aed1825']['#b3c87e6a']
        s = set()
        if u in P and p in P[u]['#b3c8fa58']: s.add((u, p))
        known = [dep[b['id']] for b in T[u]['#e2ef1d25'] if b['id'] in dep]
        if known:
            s |= set.intersection(*known) if KIND[T[u]['#2210f816']] == 'merge' else set.union(*known)
        if dep.get(i) != s: dep[i] = s; changed = True
    if not changed: break
line('per-port dependents == choice ports that dominate the alternative', C(('equal' if RP[i] == dep.get(i, set()) else ('file is subset' if RP[i] <= dep.get(i, set()) else ('file is superset' if RP[i] >= dep.get(i, set()) else 'differ'))) for i in alt))

# 5. extra entries = nodes whose list-B link (plus downstream closure over list A) terminates the anchor
clos = {}
def closure(w):
    if w not in clos:
        seen = {w}; st = [w]
        while st:
            for p, t in outA[st.pop()]:
                if t not in seen: seen.add(t); st.append(t)
        clos[w] = seen
    return clos[w]
killers = dd(set)
for y in N:
    for p, w in outB[y]:
        for z in closure(w):
            if z in anch: killers[z].add(y)
c5, c6, c7, c8 = C(), C(), C(), C()
for x, t in T.items():
    got = set()
    for a in t['#e2ef1d25']:
        for e in a['#7a73e7d4']:
            y, z = str(e['#61abfd6f']), str(e['#21cc6842'])
            r = M[y]['#7263d15a']
            c5[(str(r['#15c49498']), r['#fbb54295']) == (str(e['#91a60280']), e['#4fc486b5'])] += 1
            c6['target == this anchor' if z == x else 'target is another node'] += 1
            c7[any(z in closure(w) for p, w in outB[y])] += 1
            if z == x: got.add(y)
    c8['equal' if got == killers[x] else ('file is subset' if got <= killers[x] else 'differ')] += 1
line('extra (#7a73e7d4): fields 1+2 == per-node ref of the source node', c5)
line('extra: target field (#21cc6842)', c6)
line('extra: source has a list-B link whose list-A closure holds target', c7)
line('per anchor: extra sources == ALL nodes that can terminate it', c8)

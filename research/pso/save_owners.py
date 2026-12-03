# save_owners.py - for the 4 real passes, lists the ContentTags tokens (block 8496351d) and ScriptContentPersistent
# flags / ints (block c5c89169) that changed, with every graph node whose property holds that hash ('R' = list-A/B
# reachable from the outcome node's option1, '-' = not). Run from the scratch folder: python <R>/save_owners.py. stdlib only.
# who owns the token / flag hashes that change across a real pass
import sys, json
sys.path.insert(0, r'C:/src/gta6-save-editor/research/pso')
import save_diff as S, save_flow as F
P = json.load(open('wf1/branch/props.json'))['node']
A = json.load(open('a47.json'))['#e492ee45']
ty = lambda n: A[str(n)]['#3165b05d'][:8]
idx = {}
for g, props in P.items():
    for p, m in props.items():
        for n, v in m.items():
            if isinstance(v, str) and len(v) == 8: idx.setdefault(v.lower(), []).append((p, '%08X' % int(n), ty(n)))
def tf(path):
    b = dict(S.blocks(path))
    t = {e['$0x964561c1']['$data'][2:] for e in b['8496351d']['$0x7a47cb05']['$0x8496351d']['$0x87fcfc4b']}
    c = b['c5c89169']['$0x24d043f2']['$0xc5c89169']['$0x45a134ec']
    fl = {e['$0x6098a50e']['$data'][2:]: e['$0xf4e53011'] for e in c['$0x7e28a2a9']}
    it = {e['$0x6098a50e']['$data'][2:]: e['$0xf4e53011'] for e in c['$0x0924889d']}
    return t, fl, it
def reach(start, port):
    seen = set(); st = []
    l = A[str(start)]['#d9000d42']['#dfa67420'].get(port, {})
    st = [str(x) for x in l.get('#50c89589', []) + l.get('#d8cbfcd9', [])]
    while st:
        x = st.pop()
        if x in seen: continue
        seen.add(x)
        for p, l in A[x]['#d9000d42']['#dfa67420'].items(): st += [str(y) for y in l['#50c89589']]
    return seen
for old, new, node in [('wf1/save/dumps/ch1-v2.json','wf1/save/dumps/ow-v3.json','8584206E'),('flow/674e3004.json','flow/b22133b2.json','941FF956'),('flow/b22133b2.json','flow/65d0da8d.json','1F918674'),('flow/65d0da8d.json','flow/97d0c460.json','AA6777D0')]:
    (t0,f0,i0),(t1,f1,i1) = tf(old), tf(new)
    R = reach(int(node,16), 'bc3baa01')
    print('==', new, node, 'reach', len(R))
    def o(h): return [(p, n, t, 'R' if str(int(n,16)) in R else '-') for p, n, t in idx.get(h, [])][:6]
    for h in sorted(t1 - t0): print('  token +', h, o(h))
    for h in sorted(t0 - t1): print('  token -', h, o(h))
    for h in sorted(set(f1) | set(f0)):
        if f0.get(h) != f1.get(h): print('  flag', h, f0.get(h), '->', f1.get(h), o(h))
    for h in sorted(set(i1) | set(i0)):
        if i0.get(h) != i1.get(h): print('  int', h, i0.get(h), '->', i1.get(h), o(h))

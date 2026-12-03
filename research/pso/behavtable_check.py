# behavtable_check.py - cross-checks the code-derived behaviour table (flowfacts.json nodeTypes[*].exec) against
# every node ever seen active (save in-progress lists, lf-live.txt, live rounds, console 'flow active' listings).
# A node the code says passes at once (instant / branch / async / pass) may only be seen active if it has components
# (then the executor holds it, rule R12). Run: python behavtable_check.py <SP>
import json, os, sys
SP = sys.argv[1] if len(sys.argv) > 1 else '.'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SP)
import flowsum
F = json.load(open(os.path.join(HERE, 'flowfacts.json'), encoding='utf-8'))['nodeTypes']
A = json.load(open(os.path.join(SP, 'a47.json')))['#e492ee45']
seen = {}
def add(ids, src):
    for i in ids: seen.setdefault(i, src)
add([int(x, 16) for x in open(os.path.join(SP, 'lf-live.txt')).read().split()], 'lf-live')
for k, r in enumerate(json.load(open(os.path.join(SP, 'live-rounds.json')))): add(r['before'] + r['after'], 'round%d' % k)
for l in open(os.path.join(SP, 'flow', 'index.txt')):
    try: add([s[0] for s in flowsum.load(l.split()[0])['steps']], 'save ' + l.split()[0])
    except Exception: pass
for l in open(os.path.join(SP, 'vclog-copy.txt'), encoding='utf-8', errors='replace'):
    w = l.split('] ', 1)[-1].split()
    if len(w) > 3 and all(len(x) == 8 for x in w):
        try: add([int(x, 16) for x in w], 'console')
        except ValueError: pass
ok = bad = 0; held = 0
for i, src in sorted(seen.items()):
    n = A.get(str(i))
    if n is None: continue
    t = n['#3165b05d'][:8]; m = F[t]['exec']['mode']; nc = len(n['#e7a3009e']['#e7a3009e'])
    if m in ('instant', 'branch', 'async', 'pass'):
        if nc: held += 1
        else: bad += 1; print('CONTRADICTION %08X type %s mode %s no components, seen in %s' % (i, t, m, src))
    else: ok += 1
print('seen-active nodes: %d; non-instant type: %d; instant type but held by components: %d; contradictions: %d' % (len(seen), ok, held, bad))

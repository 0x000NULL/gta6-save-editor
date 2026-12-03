# Node kind (dada.json member #2210f816) vs graph shape: for each kind value, how many metadata nodes have 1 / several
# incoming activation links (list A, any port) and 0 / 1 / several output ports. The kind names come from the file's own
# enum (names_hashes.json 'enums' 7340cd30, checked by names_verify.py).
#
#   python names_kinds.py [scratch folder dir]
#
# Needs names_graph.json next to this file and dada.json in the scratch folder. stdlib only.
import sys, os, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
SP = sys.argv[1] if len(sys.argv) > 1 else r'H:/GTA6/research-scratch'
G = json.load(open(HERE + '/names_graph.json', encoding='utf-8'))['nodes']
D = json.load(open(SP + '/dada.json'))['#3ed8929d']
H = json.load(open(HERE + '/names_hashes.json'))
nm = {e['value']: e['name'] for e in H['enums']['7340cd30']['entries']}
indeg = collections.Counter(x for r in G.values() for a, b in r['o'].values() for x in a)
c = collections.defaultdict(collections.Counter)
for k, t in D.items():
    n = '%08X' % int(k); r = G[n]; p = len(r['o'])
    c[nm.get(t['#2210f816'], t['#2210f816'])][('in=%d' % indeg[n] if indeg[n] < 2 else 'in>1') + (' ports>1' if p > 1 else ' ports=%d' % p)] += 1
for k, v in sorted(c.items(), key=lambda x: -sum(x[1].values())): print('%-15s %5d  %s' % (k, sum(v.values()), dict(v.most_common(4))))

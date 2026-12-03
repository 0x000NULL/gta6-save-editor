# Data checks behind findings/runner.md (stdlib only). Each prints one line you can compare with the notes.
#   python runner_checks.py [SP]        SP = scratch folder holding a47.json, dada.json, flow/<hash>.json
# 1 max activations == number of incoming list A links (every node)
# 2 what sits in the saves' "finished" lists; no pass-through node is ever "in progress"; count <= max
# 3 fired-port masks seen in the saves, decoded with the f_38BB2B bit table
# 4 dada rule tables are a chain decomposition of the graph (trigger -> chain members -> owner)
import json, os, sys, collections
import runner_sim as S
import runner_solver as R

SP = (sys.argv[1] if len(sys.argv) > 1 else None) or os.environ.get('SP') or \
    r'H:\GTA6\research-scratch'
g = S.Graph(os.path.join(SP, 'a47.json'))

# 1
indeg = collections.Counter(); btarget = set()
for n, v in g.n.items():
    for port, (la, lb) in v['ports'].items():
        for t in la: indeg[t] += 1
        btarget.update(lb)
same = sum(1 for n, v in g.n.items() if v['max'] == indeg[n])
print('1 max == list-A in-degree: %d of %d nodes' % (same, len(g.n)))

# 2 + 3
cls = collections.Counter(); bad = collections.Counter(); masks = collections.Counter(); saves = 0
for f in sorted(os.listdir(os.path.join(SP, 'flow'))):
    if not f.endswith('.json'): continue
    try: active, finished = S.load_save_state(SP, f[:-5])
    except Exception: continue
    saves += 1
    for x in finished:
        n = g.n.get(x)
        if n is None: cls['not in this graph'] += 1
        elif n['type'] == S.T_JOIN and n['ncomp'] == 0 and (n['join_n'] or 0) <= 1 and n['max'] > 1: cls['1-of-M join, M > 1'] += 1
        elif x in btarget: cls['list B target'] += 1
        else: cls['OTHER'] += 1
    for x, (count, mask) in active.items():
        n = g.n.get(x)
        if n is None: continue
        if x in finished: bad['active and finished'] += 1
        if count > n['max']: bad['count > max'] += 1
        if n['ncomp'] == 0 and (n['type'] == S.T_RELAY or (n['type'] == S.T_JOIN and (n['join_n'] or 0) <= 1)) or n['type'] in S.PASS_TYPES:
            bad['pass-through node in progress'] += 1
        names = '|'.join(nm for h, nm in S.PORT_NAME.items() if mask & S.PORT_BIT[h]) or '-'
        if any(mask & S.PORT_BIT[h] and h not in n['ports'] for h in S.PORT_BIT): cls['(info) mask has a port with no links in a47'] += 1
        if mask & ~sum(S.PORT_BIT.values()): bad['mask bit outside the 13-port table'] += 1
        masks[(mask, names, '%08x' % (n['type'] >> 32))] += 1
print('2 finished entries in %d saves: %s ; violations: %s' % (saves, dict(cls), dict(bad) or 'none'))
print('3 in-progress masks:', sorted(((m, nm, t, c) for (m, nm, t), c in masks.items() if m), key=lambda x: -x[3]))

# 4
m = R.Meta(os.path.join(SP, 'dada.json'))
members = collections.defaultdict(set)
for n, (o, r) in m.node.items():
    if r != R.NONE: members[(o, r)].add(n)
eq = chain = 0
for (o, r), rule in m.rule.items():
    if {n for n, p in rule['ands']} == members.get((o, r), set()): eq += 1
    seq = [rule['trig']] + rule['ands']
    if all((seq[i + 1][0] if i + 1 < len(seq) else o) in g.A(n, p) for i, (n, p) in enumerate(seq)): chain += 1
print('4 rules %d: "#d066f3fe" nodes == nodes whose "#7263d15a" names the rule: %d ; trigger->members->owner is a list-A chain: %d'
      % (len(m.rule), eq, chain))

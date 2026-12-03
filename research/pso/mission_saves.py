# Checks the content-node model against the player's four saves (Gone Fishing -> Gear Up -> Just a Scratch -> Lab Fees).
# For each transition it prints the completion ids that appeared in ScriptGameCompletion and the flow nodes that carry
# a content GUID (or are objective / contenttag nodes) and left the in-progress list, appeared in it, or became finished.
# Needs <SP>/flowsum.py + <SP>/flow/*.json (save dumps), <SP>/a47.json, <SP>/alltext.pkl, the zdatb and the GUID
# column JSON (see mission_content.py).   Run:  python mission_saves.py <SP> [--cols cols.json]
import sys, os, json, pickle, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from mission_content import zdatb_records, TYPES
args = sys.argv[1:]; SP = args.pop(0)
cols = os.path.join(SP, 'wf1', 'mission', 'cols_mapdata.json')
if '--cols' in args: cols = args[args.index('--cols') + 1]
os.chdir(SP); sys.path.insert(0, SP)        # flowsum.py opens files relative to SP
from flowsum import load
TXT = pickle.load(open('alltext.pkl', 'rb'))[0]
N = json.load(open('a47.json'))['#e492ee45']
Z = zdatb_records(os.path.join('rpf-story000_script', 'story000_script.rpf', '7f57d08aa7bc5701.rpf', '2df2f9204443fc32.zdatb'))
ZG = {g: (name, typ) for o, name, typ, g in Z}; ZN = collections.defaultdict(list)
for o, name, typ, g in Z: ZN[name].append(typ)
C = json.load(open(cols))['nodes']
NG = collections.defaultdict(list)
for p, per in C['#b35dbac1'].items():
    for node, g in per.items(): NG[int(node)].append(g)
for node, l in C['#9da91182']['67faa190'].items(): NG[int(node)] += l
OBJ = {int(n): v for n, v in C['#16262cbf']['1abb5826'].items()}; TAG = {int(n): v for n, v in C['#16262cbf']['7bf6dc5f'].items()}
def ty(n): return N[str(n)]['#3165b05d'][:8]
def d(n):
    s = '%08X %s' % (n, ty(n))
    for g in NG.get(n, [])[:3]:
        z = ZG.get(g); s += ' <%s %08x %r>' % ((TYPES.get(z[1], '%08x' % z[1]), z[0], TXT.get(z[0])) if z else ('?', 0, g[:8]))
    if n in OBJ: s += ' objective=%08x' % OBJ[n]
    if n in TAG: s += ' contenttag=%08x' % TAG[n]
    return s
keep = lambda n: n in NG or n in OBJ or n in TAG
prev = None
for lab, h in [('Gone Fishing', '6b214962'), ('Gear Up', 'b22133b2'), ('Just a Scratch', '65d0da8d'), ('Lab Fees', '97d0c460')]:
    x = load(h); run = {s[0] for s in x['steps']}; fin = list(x['act']); comp = set(x['comp'])
    if prev:
        pr, pf, pc, pl = prev
        print('===== %s -> %s' % (pl, lab))
        for c in sorted(comp - pc): print('  completion id +%s %r %s' % (c, TXT.get(int(c, 16)), [TYPES.get(t, '%08x' % t) for t in ZN.get(int(c, 16), [])]))
        for n in sorted(pr - run):
            if keep(n): print('  left in-progress: %s -> %s' % (d(n), 'finished' if n in fin else 'gone'))
        for n in sorted(run - pr):
            if keep(n): print('  new in-progress : %s' % d(n))
        for n in fin:
            if n not in pf: print('  new finished    : %s' % d(n))
    prev = (run, set(fin), comp, lab)

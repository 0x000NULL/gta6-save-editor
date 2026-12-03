# Newest "flow active" (or "flow finished") block of ViceConsole.log -> set of node ids; saves it and prints what
# left / appeared since a baseline.   python lt_active.py <ViceConsole.log> <save-as.txt> [baseline.txt|-] [finished]
import sys, re, os, json

R = r'C:\src\gta6-save-editor\research\pso'
log = open(sys.argv[1], encoding='utf-8', errors='ignore').read().splitlines()
kind = sys.argv[4] if len(sys.argv) > 4 else 'active'
idx = [k for k, l in enumerate(log) if '> flow ' + kind in l]
if not idx: sys.exit('no "flow %s" in the log' % kind)
cur, stamp = set(), log[idx[-1]][:21]
for l in log[idx[-1] + 1:]:
    b = l.split('] ', 1)[-1]
    if b.startswith('>'): break
    if b.startswith(('program', 'runner', 'flow ')): continue   # status lines and flowTick's asynchronous lines
    cur |= {x for x in re.findall(r'\b[0-9A-F]{8}\b', b)}
open(sys.argv[2], 'w').write(' '.join(sorted(cur)))
print(stamp, kind, len(cur))
if len(sys.argv) > 3 and sys.argv[3] != '-':
    base = set(open(sys.argv[3]).read().split())
    g = json.load(open(os.path.join(R, 'names_graph.json'), encoding='utf-8'))['nodes']
    nn = json.load(open(os.path.join(R, 'nodenames.json'), encoding='utf-8'))
    def d(x):
        r = g.get(x) or g.get(str(int(x, 16))) or {}
        n = nn.get(x) or nn.get(str(int(x, 16))) or ''
        return '%s %s %s' % (x, str(r.get('t', ''))[:8], (n if isinstance(n, str) else json.dumps(n))[:110])
    for name, s in (('gone', base - cur), ('new', cur - base)):
        print(name, len(s))
        for x in sorted(s): print('  ', d(x))

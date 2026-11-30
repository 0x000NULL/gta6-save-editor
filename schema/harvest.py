# Collect unique printable strings from the live process (heap + image), hash them, match targets.
import sys, re, json, time; sys.path.insert(0, '.')
from rpm import Proc
from jo import joaat
p = Proc(int(sys.argv[1]))
T = {int(k, 16): v for k, v in json.load(open('targets.json')).items()}
strs = set(); t0 = time.time(); total = 0
rx = re.compile(rb'[A-Za-z_][A-Za-z0-9_.:/\ -]{2,95}')
for a, n, st, pr, ty in list(p.regions(0, 1 << 47)):
    if st != 0x1000 or pr & 0x100 or pr in (1,) or not (pr & 0xee): continue
    for o in range(0, n, 0x2000000):
        d = p.read(a + o, min(0x2000000, n - o))
        if not d: continue
        total += len(d)
        for m in rx.finditer(d): strs.add(m.group())
print('scanned', total >> 20, 'MB', len(strs), 'strings', int(time.time() - t0), 's', flush=True)
found = {}
for s in strs:
    s = s.decode('latin-1').strip()
    for v in {s, s.lower()} | set(re.split(r'[ /\:.]', s)):
        if len(v) < 2: continue
        h = joaat(v)
        if h in T and h not in found: found[h] = v
json.dump({'%08x' % h: [v, T[h]] for h, v in found.items()}, open('harvest-' + sys.argv[2] + '.json', 'w'), indent=0)
import collections; print(len(found), collections.Counter(T[h] for h in found))

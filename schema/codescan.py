# Vectorised: for each 16 MB chunk and each byte offset 0..3, view as u32 and np.isin against the id sets.
import sys, json, numpy as np, bisect; sys.path.insert(0, '.')
from rpm import Proc
from jo import joaat
p = Proc(int(sys.argv[1]))
steps = set(json.load(open('newsteps.json'))) | {0x2dd677e3,0x31249c66,0x371ec5a8,0x51b24faf,0x71df4b41,0x74441433,0x7d86f455,0x92396b93,0x9f8452c9,0xa9634cd7,0xb6927b8c,0xc65226f6,0xe8de9e83}
ms = open('missionnames.txt').read().split() + ['int_cred']; MH = {joaat(m): m for m in ms}
SA = np.array(sorted(steps), np.uint32); MA = np.array(sorted(MH), np.uint32)
BM = np.zeros(1 << 24, bool); BM[(SA & 0xffffff)] = True; BM[(MA & 0xffffff)] = True   # 24-bit prefilter
SS = set(int(x) for x in SA); MS = set(int(x) for x in MA)
import time; t0 = time.time(); last = 0
out = {'s': [], 'm': [], 'ctx': []}; total = 0
for a, n, st, pr, ty in list(p.regions(0, 0x2000000000)):
    if st != 0x1000 or pr & 0x100 or not (pr & 0xee): continue
    for o in range(0, n, 0x1000000):
        d = p.read(a + o, min(0x1000000, n - o))
        if not d: continue
        total += len(d); b = np.frombuffer(d, np.uint8); ls = []; lm = []
        for k in range(4):
            w = b[k:k + (len(b) - k) // 4 * 4].view('<u4')
            for i in np.nonzero(BM[w & 0xffffff])[0]:
                v = int(w[i])
                if v in SS: ls.append((k + 4 * int(i), v))
                elif v in MS: lm.append((k + 4 * int(i), MH[v]))
        if total - last > (2 << 30): last = total; print(f'{total >> 30} GB in {time.time() - t0:.0f} s', flush=True)
        out['s'] += [[a + o + i, v] for i, v in ls]; out['m'] += [[a + o + i, v] for i, v in lm]
        mp = sorted(i for i, v in lm)
        for i, v in ls:
            j = bisect.bisect_left(mp, i - 64)
            if j < len(mp) and mp[j] <= i + 64 and len(out['ctx']) < 5000: out['ctx'].append([a + o + i, v, d[max(0, i - 128):i + 128].hex()])
print('scanned', total >> 20, 'MB; step hits', len(out['s']), 'mission hits', len(out['m']), 'step-near-mission', len(out['ctx']), flush=True)
json.dump(out, open('codescan.json', 'w'))

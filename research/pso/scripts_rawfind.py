# raw little-endian u32 search over every file under the given folders: python -I scripts_rawfind.py <hex,hex,...> <dir> [dir...]
import sys, os, mmap, collections
vals = [int(x, 16) for x in sys.argv[1].split(',')]
pats = {v: v.to_bytes(4, 'little') for v in vals}
res = collections.defaultdict(list)
nfiles = 0
for root in sys.argv[2:]:
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f); nfiles += 1
            if os.path.getsize(p) == 0: continue
            with open(p, 'rb') as fh:
                m = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
                for v, pat in pats.items():
                    i = m.find(pat)
                    while i >= 0:
                        res[v].append((p, i)); i = m.find(pat, i + 1)
                m.close()
print(nfiles, 'files')
for v in vals:
    l = res[v]
    c = collections.Counter(os.path.relpath(p, os.path.commonpath(sys.argv[2:])) if len(sys.argv) > 3 else os.path.relpath(p, sys.argv[2]) for p, i in l)
    print('%08x' % v, 'hits', len(l), 'files', len(c))
    for p, n in c.most_common(12): print('    ', p, n, [hex(i) for q, i in l if q.endswith(os.path.basename(p))][:6])

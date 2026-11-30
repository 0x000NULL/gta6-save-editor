# Asymmetric Pascal search: pre + A + B + suf, A/B from (small, big) in both orders.
# usage: brute4.py <targets|@file> <prefixes> <suffixes> small big
import sys, json, re, numpy as np
sys.path.insert(0, '.'); from jo import KEYS, VALS
M = np.uint64(0xffffffff)
tsel, pres, sufs, fs, fb = sys.argv[1:6]
d = json.load(open('story.json'))
BL = set(int(b['hash'], 16) for b in d['blocks'])
TS = set(int(x, 16) for x in open(tsel[1:]).read().split()) if tsel.startswith('@') else {'blocks': BL, 'keys': KEYS - BL, 'vals': VALS, 'all': KEYS | VALS}[tsel]
T = np.array(sorted(TS), dtype=np.uint64)
rd = lambda f: sorted(set(w for w in open(f).read().split() if re.fullmatch(r'[a-z0-9]+', w)))
S, B = rd(fs), rd(fb)
def mat(strs):
    L = max(map(len, strs)); a = np.zeros((len(strs), L), np.uint64); n = np.array([len(s) for s in strs])
    for i, s in enumerate(strs): a[i, :len(s)] = list(s.encode())
    return a, n
def ext(h, a, n):
    h = h.copy()
    for j in range(a.shape[1]):
        m = n > j; x = h[m]; x = (x + a[m, j]) & M; x = (x + (x << np.uint64(10))) & M; x ^= x >> np.uint64(6); h[m] = x
    return h
def ext1(h, s):
    for c in s.encode(): h = (h + np.uint64(c)) & M; h = (h + (h << np.uint64(10))) & M; h ^= h >> np.uint64(6)
    return h
def fin(h):
    h = (h + (h << np.uint64(3))) & M; h ^= h >> np.uint64(11); return (h + (h << np.uint64(15))) & M
seen = set()
def hits(h, names):
    for i in np.nonzero(np.isin(h, T))[0]:
        k = '%08x' % int(h[i])
        if (k, names(i)) not in seen: seen.add((k, names(i))); print(k, names(i), flush=True)
for pre in pres.split(','):
    for suf in sufs.split(','):
        bigA, bigN = mat([b.title() + suf for b in B])
        z = np.zeros(len(B), np.uint64)
        for s in S:  # small first, big second
            h = fin(ext(ext1(z, pre + s.title()), bigA, bigN)); hits(h, lambda i: pre + s.title() + B[i].title() + suf)
        a0, n0 = mat([pre + b.title() for b in B]); base = ext(z, a0, n0)
        for s in S:  # big first, small second
            h = fin(ext1(base, s.title() + suf)); hits(h, lambda i: pre + B[i].title() + s.title() + suf)

# Dictionary attack on joaat: words in four styles, 1-2 words (3 with -3). Prints matches with key/val tag.
import sys, json, re, numpy as np
sys.path.insert(0, '.'); from jo import joaat, KEYS, VALS
M = 0xffffffff
words = sorted(set(w for f in sys.argv[1:] if not f.startswith('-') for w in open(f).read().split() if re.fullmatch(r'[a-z0-9]+', w)))
T = np.array(sorted(KEYS | VALS), dtype=np.uint64)
def step(h, s):
    for c in s.encode():
        h = (h + c) & M; h = (h + (h << 10)) & M; h ^= h >> 6
    return h
def fin(h):
    h = (h + (h << 3)) & M; h ^= h >> 11; return (h + (h << 15)) & M
styles = {
  'Pascal': (lambda w: w.title(), lambda w: w.title(), ''),
  'camel': (lambda w: w, lambda w: w.title(), ''),
  'snake': (lambda w: w, lambda w: w, '_'),
  'UPPER': (lambda w: w.upper(), lambda w: w.upper(), '_'),
  'Pascal_': (lambda w: w.title(), lambda w: w.title(), '_'),
}
found = {}
def report(names, hs):
    for n, h in zip(names, hs):
        h = int(h)
        if h in KEYS or h in VALS:
            k = '%08x' % h
            if k not in found: found[k] = n; print(k, n, 'key' if h in KEYS else 'val', flush=True)
for w in words:
    for f in (str, str.title, str.upper): report([f(w)], [joaat(f(w))])
for sname, (f1, f2, sep) in styles.items():
    firsts = [f1(w) for w in words]
    st = np.array([step(0, s + sep) for s in firsts], dtype=np.uint64)
    for w in words:
        s2 = f2(w); h = st.copy()
        for c in s2.encode():
            h = (h + c) & M; h = (h + (h << 10)) & M; h ^= h >> 6
        hf = fin(h); hit = np.isin(hf, T)
        if hit.any(): report([firsts[i] + sep + s2 for i in np.nonzero(hit)[0]], hf[hit])
json.dump(found, open('found-brute.json', 'w'), indent=0)

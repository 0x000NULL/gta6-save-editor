# prefix + W1 + W2 (+ suffix) in Pascal (or given style) against a target subset.
# usage: brute3.py <targets: blocks|keys|vals|all> <style> <prefixes,comma> <suffixes,comma> vocab...
import sys, json, re, numpy as np
sys.path.insert(0, '.'); from jo import joaat, KEYS, VALS
M = 0xffffffff
tsel, style, pres, sufs = sys.argv[1:5]
d = json.load(open('story.json'))
BL = set(int(b['hash'], 16) for b in d['blocks'])
TS = {'blocks': BL, 'keys': KEYS - BL, 'vals': VALS, 'all': KEYS | VALS}[tsel]
T = np.array(sorted(TS), dtype=np.uint64)
words = sorted(set(w for f in sys.argv[5:] for w in open(f).read().split() if re.fullmatch(r'[a-z0-9]+', w)))
F = {'Pascal': str.title, 'lower': str.lower, 'UPPER': str.upper}[style]
sep = '_' if style in ('lower', 'UPPER') else ''
def step(h, s):
    for c in s.encode('latin-1'):
        c = c - 256 if c > 127 else c
        h = (h + c) & M; h = (h + (h << 10)) & M; h ^= h >> 6
    return h
def fin(h):
    h = (h + (h << 3)) & M; h ^= h >> 11; return (h + (h << 15)) & M
out = {}
for pre in pres.split(','):
    for suf in sufs.split(','):
        p = pre
        # 1 word
        for w in words:
            s = p + F(w) + suf
            if joaat(s) in TS: out.setdefault('%08x' % joaat(s), s)
        st = np.array([step(0, p + F(w) + sep) for w in words], dtype=np.uint64)
        firsts = [p + F(w) + sep for w in words]
        for w in words:
            tail = F(w) + suf; h = st.copy()
            for c in tail.encode():
                h = (h + c) & M; h = (h + (h << 10)) & M; h ^= h >> 6
            hf = fin(h); hit = np.isin(hf, T)
            for i in np.nonzero(hit)[0]: out.setdefault('%08x' % int(hf[i]), firsts[i] + tail)
for k, v in out.items(): print(k, v)

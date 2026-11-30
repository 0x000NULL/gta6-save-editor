# single words (lower/Title/UPPER) and lower 2-word joins ('' and '_') against a hash file
import sys, re, numpy as np
sys.path.insert(0,'.'); from jo import joaat
T=set(int(x,16) for x in open(sys.argv[1]).read().split())
W=sorted(set(w for f in sys.argv[2:] for w in open(f).read().split() if re.fullmatch(r'[a-z0-9]+',w)))
for w in W:
    for v in (w,w.title(),w.upper()):
        if joaat(v) in T: print('%08x'%joaat(v),v)

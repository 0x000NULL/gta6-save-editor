# Finds mission ids by brute force: <known prefix><1-5 letters>, kept when both joaat(id) and joaat(id + "_desc") are keys
# of the English text table (a name and a description), which rules out chance matches.
#   missionbrute.py <0691181643bace08.bin> <missions.txt> <out.txt>
import sys, itertools, numpy as np
from texttab import load, joaat

M = np.uint64(0xffffffff)
def state(prefix):                      # joaat state after the prefix, before finalisation
    h = 0
    for c in prefix.encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    return h
def step(h, c):
    h = (h + c) & M; h = (h + (h << np.uint64(10))) & M; return h ^ (h >> np.uint64(6))
def fin(h):
    h = (h + (h << np.uint64(3))) & M; h ^= h >> np.uint64(11); return (h + (h << np.uint64(15))) & M

t = load(sys.argv[1]); keys = np.array(sorted(t), np.uint64)
known = open(sys.argv[2]).read().split()
prefixes = sorted({m[:m.rfind('_') + 1] for m in known if '_' in m} | {m + '_' for m in known})
AL = np.frombuffer(b'abcdefghijklmnopqrstuvwxyz0123456789', np.uint8).astype(np.uint64)
found = set()
for p in prefixes:
    h0 = np.array([state(p)], np.uint64)
    level = h0; idx = [np.array([0], np.int64)]; seqs = [b'']
    cur = [(h0, [b''])]
    hs, names = h0, np.array([b''], dtype=object)
    for L in range(1, 6):
        A = AL if L < 5 else AL[:26]                 # shortcut: no digits at length 5, keeps the run small
        hs = step(np.repeat(hs, len(A)), np.tile(A, len(hs)))
        names = np.array([n + bytes([int(a)]) for n in names for a in A], dtype=object) if L < 4 else None
        f = fin(hs); hit = np.nonzero(np.isin(f, keys))[0]
        for i in hit:
            if names is not None: suf = names[i].decode()
            else:                                       # rebuild the suffix from the index
                i2, chars = int(i), []
                for LL in range(L, 0, -1):
                    base = len(AL[:26]) if LL == 5 else len(AL); chars.append(chr(int(AL[i2 % base]))); i2 //= base
                suf = ''.join(reversed(chars))
            mid = p + suf
            if joaat(mid + '_desc') in t: found.add(mid)
    print(p, len(found), flush=True)
open(sys.argv[3], 'w').write('\n'.join(sorted(found)))
print('found', len(found), 'new', sorted(found - set(known)))

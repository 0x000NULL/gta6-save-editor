# joaat suffix search: given H = joaat(X) (X may be unknown) find suffix s with joaat(X+s) == target.
# joaat's finaliser is invertible, so the running state after X is recoverable from H.
import sys, itertools, numpy as np
M = 0xffffffff
def joaat(s):
    h = 0
    for c in s.encode():
        h = (h + c) & M; h = (h + (h << 10)) & M; h ^= h >> 6
    h = (h + (h << 3)) & M; h ^= h >> 11; return (h + (h << 15)) & M
def unfinal(h):
    h = (h * pow(1 + (1 << 15), -1, 1 << 32)) & M          # undo h += h<<15
    x = h; 
    for _ in range(3): x = h ^ (x >> 11)                  # undo h ^= h>>11
    h = x
    return (h * pow(9, -1, 1 << 32)) & M                   # undo h += h<<3
def ext(state, s):
    h = state
    for c in s.encode():
        h = (h + c) & M; h = (h + (h << 10)) & M; h ^= h >> 6
    return h
def final(h):
    h = (h + (h << 3)) & M; h ^= h >> 11; return (h + (h << 15)) & M
assert unfinal(joaat('com_kbos_shop')) == ext(0, 'com_kbos_shop')
assert final(ext(unfinal(joaat('com_kbos_shop')), '_desc')) == joaat('com_kbos_shop_desc')
AL = np.frombuffer(b'abcdefghijklmnopqrstuvwxyz0123456789_', np.uint8).astype(np.uint64)
def step(h, c):
    h = (h + c) & M; h = (h + (h << np.uint64(10))) & M; return h ^ (h >> np.uint64(6))
def fin(h):
    h = (h + (h << np.uint64(3))) & M; h ^= h >> np.uint64(11); return (h + (h << np.uint64(15))) & M
def brute(state, targets, maxlen=5, prefix=''):
    """all suffixes prefix+[AL]{1..maxlen} whose hash is in targets -> [(suffix, hash)]"""
    out = []; tg = np.array(sorted(targets), np.uint64)
    st = np.array([ext(state, prefix)], np.uint64); strs = ['']
    for L in range(1, maxlen + 1):
        st = step(np.repeat(st, len(AL)), np.tile(AL, len(st)))
        f = fin(st)
        for i in np.nonzero(np.isin(f, tg))[0]:
            i = int(i); s = ''; k = i
            for _ in range(L): s = chr(int(AL[k % len(AL)])) + s; k //= len(AL)
            out.append((prefix + s, int(f[i])))
    return out
if __name__ == '__main__':
    H = int(sys.argv[1], 16) if not sys.argv[1].startswith('s:') else joaat(sys.argv[1][2:])
    T = {int(x, 16) for x in sys.argv[2].split(',')}
    ml = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    for pre in ['', '_']:
        print(pre or '(none)', brute(unfinal(H), T, ml, pre))

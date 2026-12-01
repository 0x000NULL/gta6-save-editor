# Reads the game's English text table (data.rpf/8410e9bb60b98d7e.rpf/0691181643bace08, extracted with vicerpf).
# Layout: Swiss-table groups of 16 control bytes + 16 slots {u32 key, u32 0, u32 1 | idx_lo << 24, u32 idx_hi}; strings are
# NUL-separated from 0x110060 in index order, except that pieces 17868..~22700 sit one later (an extra empty piece).
# Keys are joaat of text ids. load(path) -> {key: str}.
import numpy as np

STR_START, STR_END = 0x110060, 0x3ad0b0
DRIFT = (17868, 22700)   # shortcut: the drift's end is only known to lie in 22636..22727; entries there may be off by one

def joaat(s):
    h = 0
    for c in s.encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff

def load(path):
    d = open(path, 'rb').read()
    ss = d[STR_START:STR_END].split(b'\x00')
    w = np.frombuffer(d[:len(d) // 4 * 4], '<u4').astype(np.int64); n = len(w) - 4
    m = (w[1:1 + n] == 0) & ((w[2:2 + n] & 0xffffff) == 1) & (w[3:3 + n] < 0x10000) & (np.arange(n) % 4 == 0)
    out = {}
    for k in np.nonzero(m)[0]:
        key = int(w[k])
        if not key: continue
        idx = (int(w[k + 3]) << 8) | (int(w[k + 2]) >> 24)
        j = idx + (1 if DRIFT[0] <= idx < DRIFT[1] else 0)
        if j < len(ss): out[key] = ss[j].decode('utf-8', 'replace')
    return out

def load_small(path):
    """The other English text files: the same slots, then the strings in index order after the last slot."""
    d = open(path, 'rb').read()
    w = np.frombuffer(d[:len(d) // 4 * 4], '<u4').astype(np.int64); n = len(w) - 4
    if n <= 0: return {}
    m = (w[1:1 + n] == 0) & ((w[2:2 + n] & 0xffffff) == 1) & (w[3:3 + n] < 0x10000) & (np.arange(n) % 4 == 0)
    slots = [k for k in np.nonzero(m)[0] if int(w[k])]   # key 0 also matches the slot pattern in the trailing header
    if not slots: return {}
    ent = {int(w[k]): (int(w[k + 3]) << 8) | (int(w[k + 2]) >> 24) for k in slots if int(w[k])}
    o = int(slots[-1]) * 4 + 16
    import re
    m2 = re.compile(rb'[\x20-\x7e\xc2-\xf4][\x20-\x7e\x80-\xbf\xc2-\xf4]+\x00').search(d, o)   # first real string after the slots
    if not m2: return {}
    ss = d[m2.start():].split(b'\x00')
    return {k: ss[i].decode('utf-8', 'replace') for k, i in ent.items() if i < len(ss)}

if __name__ == '__main__':
    import sys
    t = load(sys.argv[1])
    assert t[joaat('ganado')] == "'70 Ganado" and t[joaat('banshee')] == 'Banshee', 'text table layout changed'
    print(len(t), 'strings; self-check ok')

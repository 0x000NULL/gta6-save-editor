import json
def joaat(s, h=0):
    for c in s.encode('latin-1', 'replace'):
        c = c - 256 if c > 127 else c
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff
H = json.load(open('hashes.json'))
KEYS = set(int(k, 16) for k in H['keys']); VALS = set(int(k, 16) for k in H['vals'])

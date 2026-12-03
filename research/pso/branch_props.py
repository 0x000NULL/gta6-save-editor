# Correct reader for the two property column stores of the flow graph (a47ff4c987bc8103.zmt).
#
# Why: psojson.py picks the FIRST schema template whose outer types match (Key hash, Item map), so every store
# is laid out as map<u32, u32> (8-byte entries). That is right for the u32 / hash / float / bool stores but
# wrong for the others: vec3 (0x20-byte entries), 16-byte ids (type 0x0d, 0x14-byte entries), u64 (0x10) and
# all array stores (0x18). In a47.json those stores are garbage (e.g. f22c0512 looks like "26 of 141 nodes").
# This script reads the entry layout from the right template {Key, Item} of the schema.
#
# Output JSON: { "node": {store: {prop: {node id (decimal): value}}}, "port": {same, keyed by u16 index} }
#   values: u32 -> int, hash -> 8 hex, bool -> 0/1, float -> float, 16-byte id -> 32 hex, u64 -> 16 hex,
#           vec3 -> [x, y, z], arrays -> list
# Run (stdlib only):  python -I branch_props.py <a47ff4c987bc8103.zmt> <out.json>
import struct, sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lsch import schema
from psin import blocks

KEYH, ITEMH = 0x6098a50e, 0x063fa3f2          # 'Key', 'Item'
PSIZE = {0x01: 1, 0x11: 1, 0x14: 4, 0x16: 2, 0x4a: 4, 0x62: 4, 0x21: 4, 0x4f: 8, 0x33: 16, 0x0d: 16}

def load(path):
    d = open(path, 'rb').read()
    S = schema(d); BL, _, _ = blocks(d)
    by = {st['h']: st for st in S if st['h'] >= 0x1000}
    def ptr(p):
        if not p & 0xfffff: return None
        b = BL[(p & 0xfffff) - 1]
        return b['start'] + (p >> 20)
    def prim(t, o):
        if t in (0x01, 0x11): return d[o]
        if t == 0x16: return struct.unpack_from('<H', d, o)[0]
        if t == 0x14: return struct.unpack_from('<I', d, o)[0]
        if t in (0x4a, 0x62): return '%08x' % struct.unpack_from('<I', d, o)[0]
        if t == 0x21: return round(struct.unpack_from('<f', d, o)[0], 6)
        if t == 0x4f: return '%016x' % struct.unpack_from('<Q', d, o)[0]
        if t == 0x0d: return d[o:o + 16].hex()
        if t == 0x33: return [round(x, 4) for x in struct.unpack_from('<3f', d, o)]
        raise ValueError(hex(t))
    def template(kt, it, elem=None):
        """schema template {Key kt, Item it}; for arrays (0x5c) the element member type must match too"""
        for st in S:
            if st['h'] >= 0x1000: continue
            K = [m for m in st['members'] if m['name'] == KEYH]; I = [m for m in st['members'] if m['name'] == ITEMH]
            if not (K and I) or K[0]['type'] != kt or I[0]['type'] != it: continue
            el = [m for m in st['members'] if m['name'] == 0x100]
            if it == 0x5c and (not el or el[-1]['type'] != elem): continue
            if it == 0x71: continue
            return st, K[0], I[0]
        raise KeyError((hex(kt), hex(it), elem))
    def store(st, o):
        """one store struct: members come in groups [.., key elem, inner key elem, inner item elem(s), inner map, named map]"""
        out = {}
        mem = st['members']
        for i, m in enumerate(mem):
            if m['name'] == 0x100 or m['type'] != 0x71: continue
            ki, ii = m['ref'] & 0xffff, m['ref'] >> 16          # outer: key elem idx, item elem idx (inner map)
            inner = mem[ii]; iki, iii = inner['ref'] & 0xffff, inner['ref'] >> 16
            kt, it = mem[iki]['type'], mem[iii]['type']
            elem = mem[iii - 1]['type'] if it == 0x5c else None
            name = '%08x' % m['name']; cols = out.setdefault(name, {})
            base = o + m['off']
            p = ptr(struct.unpack_from('<Q', d, base + 8)[0]); n = struct.unpack_from('<H', d, base + 16)[0]
            if not n: continue                                   # empty store: the schema has no template for it
            tm, K, I = template(kt, it, elem)
            for e in range(n):
                eo = p + e * 0x20                                # outer entry: hash key +0, inner map +8, size 0x20
                prop = '%08x' % struct.unpack_from('<I', d, eo)[0]
                ip = ptr(struct.unpack_from('<Q', d, eo + 16)[0]); cnt = struct.unpack_from('<H', d, eo + 24)[0]
                per = cols.setdefault(prop, {})
                for k in range(cnt):
                    q = ip + k * tm['size']
                    key = prim(kt, q + K['off'])
                    if it == 0x5c:
                        an = struct.unpack_from('<I', d, q + I['off'])[0]; ap = ptr(struct.unpack_from('<Q', d, q + I['off'] + 8)[0])
                        val = [prim(elem, ap + x * PSIZE[elem]) for x in range(an)] if an else []
                    else:
                        val = prim(it, q + I['off'])
                    per[str(key)] = val
        return out
    root = [b for b in BL if b['type'] == 0xbddc5950][-1]
    rs = by[0xbddc5950]
    res = {}
    for m in rs['members']:
        if m['type'] == 0x05 and m['ref'] in (0xa16a1668, 0x3b433088):
            res['node' if m['ref'] == 0xa16a1668 else 'port'] = store(by[m['ref']], root['start'] + m['off'])
    return res

if __name__ == '__main__':
    r = load(sys.argv[1])
    json.dump(r, open(sys.argv[2], 'w'))
    for part, st in r.items():
        for s, cols in st.items():
            print(part, s, 'props', len(cols), 'values', sum(len(v) for v in cols.values()))

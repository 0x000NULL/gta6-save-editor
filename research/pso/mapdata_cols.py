# Correct reader for the two property column stores of the flow graph (a47ff4c987bc8103.zmt, root members
# #eab9e422 and #7dafa897). psojson.py picks the map-entry template by outer types only, so in a47.json every store
# whose values are not 4 bytes wide is garbage: #597d7f35 (vec3), #b35dbac1 (16-byte ContentId GUIDs: contentid,
# targetcontentid...), #c217e50b / #c90a8c94 (u64) and the six array stores. This reader uses the exact template
# for each (key type, item type, element type) pairing from the file's own schema.
#
# Output JSON: {"nodes": {store: {property: {node id (decimal): value}}}, "other": {...same, keyed by a u64 (hex)}}
#   values: int (u32 / hash32 / bool), float, [x, y, z], 32 hex digits (16-byte GUID, raw byte order), 16 hex digits
#   (u64), or a list of those for the array stores.
# Run (never from inside the extracted folder):
#   python mapdata_cols.py <a47ff4c987bc8103.zmt> <out.json>
import json, struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psojson import Pso
from lsch import nm


def prim(d, t, o):
    if t in (0x14, 0x4a, 0x62): return struct.unpack_from('<I', d, o)[0]
    if t == 0x01: return d[o]
    if t == 0x21: return round(struct.unpack_from('<f', d, o)[0], 5)
    if t == 0x33: return [round(x, 4) for x in struct.unpack_from('<3f', d, o)]
    if t == 0x0d: return d[o:o + 16].hex()
    if t in (0x4f, 0x16): return '%016x' % struct.unpack_from('<Q', d, o)[0]
    raise ValueError(hex(t))

ESIZE = {0x14: 4, 0x4a: 4, 0x62: 4, 0x01: 1, 0x21: 4, 0x33: 16, 0x0d: 16, 0x4f: 8, 0x16: 8}


def store(p, st, base):
    d, out = p.d, {}
    for m in st['members']:
        if m['name'] == 0x100 or m['type'] != 0x71: continue
        inner = st['members'][m['ref'] >> 16]                      # the per-property map
        kk, it = st['members'][inner['ref'] & 0xffff], st['members'][inner['ref'] >> 16]
        el = st['members'][(inner['ref'] >> 16) - 1] if it['type'] == 0x5c else None
        tm = None                                                   # exact entry template
        for s in p.S:
            if s['h'] >= 0x1000: continue
            K = [x for x in s['members'] if nm(x['name']) == 'Key']; I = [x for x in s['members'] if nm(x['name']) == 'Item']
            if not (K and I and K[0]['type'] == kk['type'] and I[0]['type'] == it['type']): continue
            if el is not None and s['members'][s['members'].index(I[0]) - 1]['type'] != el['type']: continue
            tm = (s['size'], I[0]['off']); break
        o = base + m['off']; n = struct.unpack_from('<H', d, o + 16)[0]
        assert tm or not n, (nm(m['name']), hex(kk['type']), hex(it['type']))    # an empty store has no template
        outer = p.ptr(struct.unpack_from('<Q', d, o + 8)[0]) if n else 0
        col = out[nm(m['name'])] = {}
        for e in range(n):
            eo = outer + 32 * e; prop = '%08x' % struct.unpack_from('<I', d, eo)[0]
            cnt = struct.unpack_from('<H', d, eo + 8 + 16)[0]
            ip = p.ptr(struct.unpack_from('<Q', d, eo + 8 + 8)[0]) if cnt else 0
            per = col[prop] = {}
            for i in range(cnt):
                q = ip + i * tm[0]
                key = str(struct.unpack_from('<I', d, q)[0]) if kk['type'] == 0x14 else prim(d, kk['type'], q)
                if el is None: v = prim(d, it['type'], q + tm[1])
                else:
                    c = struct.unpack_from('<I', d, q + tm[1])[0]
                    a = p.ptr(struct.unpack_from('<Q', d, q + tm[1] + 8)[0]) if c else 0
                    v = [prim(d, el['type'], a + k * ESIZE[el['type']]) for k in range(c)]
                assert key not in per, (prop, key)
                per[key] = v
    return out


if __name__ == '__main__':
    p = Pso(sys.argv[1]); r = p.root; rst = p.by[r['type']]; out = {}
    for name, tag in (('#eab9e422', 'nodes'), ('#7dafa897', 'other')):
        m = [x for x in rst['members'] if nm(x['name']) == name][0]
        out[tag] = store(p, p.by[m['ref']], r['start'] + m['off'])
    json.dump(out, open(sys.argv[2], 'w'))
    for tag in out:
        print(tag, {s: {k: len(v) for k, v in c.items()} if len(c) < 8 else '%d properties, %d values' % (len(c), sum(len(v) for v in c.values())) for s, c in out[tag].items()})

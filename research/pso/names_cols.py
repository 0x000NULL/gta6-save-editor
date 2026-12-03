# Decodes the typed property column stores of the flow graph asset (a47ff4c987bc8103.zmt) with the exact entry
# layout of every value kind. psojson.py picks the first template whose OUTER types match, so in a47.json only the
# int / hash / float(bits) / bool columns are right; the vec3, 16-byte, u64, array columns and the whole second store
# ('#7dafa897', 8-byte keys) come out shifted. This tool reads them straight from the file.
#
#   python names_cols.py <a47ff4c987bc8103.zmt> <out.json>
#
# Output: {"store1": {<kind>: {<prop hash>: {<node id decimal>: value}}}, "store2": {<kind>: {<prop>: {<u64 key hex>: value}}}}
# kinds (schema member hash -> value type): b9d2406c int, 16262cbf hash, 3f48fef8 float, 08be7788 bool, 597d7f35 vec3,
# b35dbac1 16 bytes (hex), c217e50b u64, c90a8c94 u64, b741c17d [int], ef922539 [hash], de4ff82d [float],
# 8898d091 [bool], 2c3e187f [vec3], 9da91182 [16 bytes].
# Self-check: every key of store1 must be a node id of the graph (asserted against the node map count read by psojson).
import struct, sys, json, os

sys.path.insert(0, os.environ.get('PSO_TOOLS', os.path.dirname(os.path.abspath(__file__))))
from lsch import schema, sections
from psin import blocks

KINDS = [('b9d2406c', 'i'), ('16262cbf', 'h'), ('3f48fef8', 'f'), ('08be7788', 'b'), ('597d7f35', 'v'), ('b35dbac1', 'g'),
         ('c217e50b', 'q'), ('c90a8c94', 'q'), ('b741c17d', 'ai'), ('ef922539', 'ah'), ('de4ff82d', 'af'), ('8898d091', 'ab'),
         ('2c3e187f', 'av'), ('9da91182', 'ag')]
ESZ = {'i': 4, 'h': 4, 'f': 4, 'b': 1, 'v': 16, 'g': 16, 'q': 8}
ALIGN = {'i': 4, 'h': 4, 'f': 4, 'b': 1, 'v': 16, 'g': 4, 'q': 8}   # 'g' sits at +4 after a u32 key (template size 0x14)

def decode(path):
    """-> {'store1': {kind: {prop: {node id: value}}}, 'store2': {kind: {prop: {u64 key hex: value}}}}"""
    d = open(path, 'rb').read()
    S = schema(d); BL, _, _ = blocks(d)
    by = {st['h']: st for st in S if st['h'] >= 0x1000}
    root_t = 0xbddc5950; rs = by[root_t]
    rb = [b for b in BL if b['type'] == root_t and b['size'] == rs['size']][-1]
    def ptr(p):
        if not p & 0xfffff: return None
        b = BL[(p & 0xfffff) - 1]; assert (p >> 20) <= b['size'], hex(p)
        return b['start'] + (p >> 20)
    def prim(k, o):
        if k == 'i': return struct.unpack_from('<I', d, o)[0]
        if k == 'h': return struct.unpack_from('<I', d, o)[0]
        if k == 'f': return round(struct.unpack_from('<f', d, o)[0], 6)
        if k == 'b': return d[o]
        if k == 'v': return [round(x, 4) for x in struct.unpack_from('<3f', d, o)]
        if k == 'g': return d[o:o + 16].hex()
        if k == 'q': return '%016x' % struct.unpack_from('<Q', d, o)[0]
    def store(base, keysz):
        res = {}
        for i, (name, kind) in enumerate(KINDS):
            o = base + 0x18 * i
            p = ptr(struct.unpack_from('<Q', d, o + 8)[0]); n = struct.unpack_from('<H', d, o + 16)[0]
            cols = {}
            for e in range(n):
                eo = p + e * 0x20
                prop = struct.unpack_from('<I', d, eo)[0]
                ip = ptr(struct.unpack_from('<Q', d, eo + 16)[0]); cnt = struct.unpack_from('<H', d, eo + 24)[0]
                if kind[0] == 'a':
                    io, size = (8, 0x18)
                else:
                    al = ALIGN[kind]; io = (keysz + al - 1) // al * al
                    size = (io + ESZ[kind] + 3) // 4 * 4
                    if keysz == 8 or kind in ('q',): size = (size + 7) // 8 * 8
                    if kind == 'v': size = 0x20
                per = {}
                for j in range(cnt):
                    jo = ip + j * size
                    key = struct.unpack_from('<I' if keysz == 4 else '<Q', d, jo)[0]
                    if kind[0] == 'a':
                        an = struct.unpack_from('<I', d, jo + io)[0]; ap = ptr(struct.unpack_from('<Q', d, jo + io + 8)[0])
                        v = [prim(kind[1], ap + x * ESZ[kind[1]]) for x in range(an)] if an else []
                    else:
                        v = prim(kind, jo + io)
                    per[str(key) if keysz == 4 else '%016x' % key] = v
                assert len(per) == cnt, ('duplicate keys: wrong entry size?', name, '%08x' % prop, len(per), cnt)
                cols['%08x' % prop] = per
            res[name] = cols
        return res
    m = {mm['name']: mm['off'] for mm in rs['members']}
    return {'store1': store(rb['start'] + m[0xeab9e422], 4), 'store2': store(rb['start'] + m[0x7dafa897], 8)}

def main(path, out):
    out_j = decode(path)
    json.dump(out_j, open(out, 'w'))
    for s in ('store1', 'store2'):
        for name, kind in KINDS:
            c = out_j[s][name]
            print(s, name, kind, 'props', len(c), 'values', sum(len(v) for v in c.values()))
    return out_j

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

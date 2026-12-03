# psojson.py plus the type codes it did not know, so story000.rpf/e9512ea7a3eb8362.zmt (mission list, mission parts)
# decodes. Does not change psojson.py; it subclasses it.
#   0x4d hash32 (a name)          0x60 enum32          0x65 u64 flags          0x07 u64 pointer to a struct
#   0x52 array {u64 ptr, u16 count, u16 cap, u32 0}     (element type = the 'elem' member just before, as for 0x5c)
#   0x73 hash map {u32 capacity, u32 count, u64 ptr}: `capacity` template entries, unused ones have key 0
# A 0x07 pointer is followed when its target block is a struct block; the result carries '@' = struct name hash.
#
# Run (never from inside the extracted folder):
#   python mapdata_pso.py <file.zmt> <out.json> [root block index]
# The root defaults to the largest single-struct block (psojson's choice, the last one, is wrong for this file).
import json, struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psojson
from psojson import Pso, SIZE
from lsch import nm

SIZE.update({0x4d: 4, 0x60: 4, 0x65: 8, 0x07: 8})


class Pso2(Pso):
    depth = 0

    def prim(self, t, o):
        if t in (0x4d, 0x60): return '%08x' % struct.unpack_from('<I', self.d, o)[0]
        if t == 0x65: return '%016x' % struct.unpack_from('<Q', self.d, o)[0]
        return Pso.prim(self, t, o)

    def esize(self, m):
        if m['type'] == 0x52: return 16
        return Pso.esize(self, m)

    def follow(self, p):
        """0x07: pointer -> decoded struct (or None / a note when the target is not a struct block)."""
        if not p & 0xfffff: return None
        b = self.BL[(p & 0xfffff) - 1]; st = self.by.get(b['type']) if b['type'] >= 0x1000 else None
        if st is None: return '@block%d+%x' % ((p & 0xfffff) - 1, p >> 20)
        if self.depth > 12: return '@deep'
        self.depth += 1
        try: out = self.struct(st, b['start'] + (p >> 20))
        finally: self.depth -= 1
        out['@'] = '%08x' % b['type']
        return out

    def val(self, st, idx, o):
        m = st['members'][idx]; t = m['type']
        if t == 0x07: return self.follow(struct.unpack_from('<Q', self.d, o)[0])
        if t == 0x52:
            p, n = struct.unpack_from('<QH', self.d, o)
            if not n: return []
            base = self.ptr(p); sz = self.esize(st['members'][idx - 1])
            return [self.val(st, idx - 1, base + i * sz) for i in range(n)]
        if t == 0x73:
            cap, n, p = struct.unpack_from('<IIQ', self.d, o)
            if not n: return {}
            tm = self.tmpl(st['members'][m['ref'] & 0xffff], st['members'][m['ref'] >> 16]); base = self.ptr(p)
            out = {}
            for i in range(cap):
                e = base + i * tm['size']
                if self.d[e:e + 4] == b'\0\0\0\0': continue
                kv = self.struct(tm, e); out[str(kv.get('Key'))] = kv.get('Item')
            assert len(out) == n, (len(out), n)
            return out
        return Pso.val(self, st, idx, o)

    def tmpl(self, km, im):
        # pointer / hash items: match the template on (key type, item type) only
        for st in self.S:
            if st['h'] >= 0x1000: continue
            K = [x for x in st['members'] if nm(x['name']) == 'Key']; I = [x for x in st['members'] if nm(x['name']) == 'Item']
            if K and I and K[0]['type'] == km['type'] and I[0]['type'] == im['type'] and (im['type'] != 0x05 or I[0]['ref'] == im['ref']):
                return st
        return Pso.tmpl(self, km, im)


if __name__ == '__main__':
    p = Pso2(sys.argv[1])
    if len(sys.argv) > 3: r = p.BL[int(sys.argv[3])]
    else: r = max((b for b in p.BL if b['type'] >= 0x1000 and b['type'] in p.by and b['size'] == p.by[b['type']]['size']), key=lambda b: b['size'])
    j = p.struct(p.by[r['type']], r['start'])
    json.dump(j, open(sys.argv[2], 'w'), indent=1)
    print('root block', p.BL.index(r), hex(r['type']), 'written', sys.argv[2])

# Generic decoder for the title's PSO (.zmt) files, driven by their LSCH schema. psojson.py <file.zmt> <out.json>
# Type codes (seen so far): 0x01 bool(u8) 0x11 u8 0x14 u32 0x4a hash32 0x62 enum32 0x21 float 0x4f u64 0x33 vec3(16)
# 0x0d vec4(16) 0x05 struct 0x5c array {u32 count, u32 cap, u64 ptr} 0x50 fixed array (ref = count)
# 0x71 map {u64 ?, u64 ptr, u16 count, u16 cap}: entries are the template struct whose Key/Item match
# 0x75 swiss map {u32 buckets, u32 count, u64 ptr}: buckets of 16 control bytes + 16 template entries.
# Pointers: u64, low 20 bits = 1-based PSIN block, >> 20 = byte offset. Element types come from the 'elem' member
# entries listed just before the container member (array: 1 before; maps: ref = (key idx, item idx)).
import struct, sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lsch import schema, nm
from psin import blocks

KEYH, ITEMH = 0x6098a50e, 0x063fa3f2   # 'Key', 'Item' (names-certain.json)
SIZE = {0x01: 1, 0x11: 1, 0x14: 4, 0x4a: 4, 0x62: 4, 0x21: 4, 0x4f: 8, 0x33: 16, 0x0d: 16}

class Pso:
    def __init__(self, path):
        self.d = open(path, 'rb').read()
        self.S = schema(self.d)
        self.by = {}
        for st in self.S:
            self.by[st['h'] if st['h'] >= 0x1000 else st['h2']] = st
            if st['h'] < 0x1000: self.by[('t', st['h'])] = st
        self.BL, _, _ = blocks(self.d)
        self.root = self.BL[[i for i, b in enumerate(self.BL) if b['type'] >= 0x1000 and b['type'] in self.by and b['size'] == self.by[b['type']]['size']][-1]]
    def ptr(self, p):
        if not p & 0xfffff: return None
        b = self.BL[(p & 0xfffff) - 1]; off = p >> 20
        assert off <= b['size'], hex(p)
        return b['start'] + off
    def prim(self, t, o):
        d = self.d
        if t in (0x01, 0x11): return d[o]
        if t == 0x14: return struct.unpack_from('<I', d, o)[0]
        if t in (0x4a, 0x62): return '%08x' % struct.unpack_from('<I', d, o)[0]
        if t == 0x21: return round(struct.unpack_from('<f', d, o)[0], 5)
        if t == 0x4f: return '%016x' % struct.unpack_from('<Q', d, o)[0]
        if t in (0x33, 0x0d): return [round(x, 4) for x in struct.unpack_from('<4f', d, o)]
        raise ValueError(hex(t))
    def esize(self, m):
        if m['type'] == 0x05: return self.by[m['ref']]['size']
        return SIZE[m['type']]
    def val(self, st, idx, o):
        m = st['members'][idx]; t = m['type']
        if t in SIZE: return self.prim(t, o)
        if t == 0x05: return self.struct(self.by[m['ref']], o)
        if t == 0x5c:
            el = st['members'][idx - 1]; n = struct.unpack_from('<I', self.d, o)[0]; p = self.ptr(struct.unpack_from('<Q', self.d, o + 8)[0])
            sz = self.esize(el)
            return [self.val(st, idx - 1, p + i * sz) for i in range(n)] if n else []
        if t == 0x50:
            el = st['members'][idx - 1]; sz = self.esize(el)
            return [self.val(st, idx - 1, o + i * sz) for i in range(m['ref'])]
        if t in (0x71, 0x75):
            ki, ii = m['ref'] & 0xffff, m['ref'] >> 16
            tm = self.tmpl(st['members'][ki], st['members'][ii])
            out = {}
            if t == 0x71:
                p = self.ptr(struct.unpack_from('<Q', self.d, o + 8)[0]); n = struct.unpack_from('<H', self.d, o + 16)[0]
                ents = [p + i * tm['size'] for i in range(n)]
            else:
                nb, n = struct.unpack_from('<II', self.d, o); p = self.ptr(struct.unpack_from('<Q', self.d, o + 8)[0])
                bs = 16 + 16 * tm['size']; ents = []
                for b in range(nb):
                    c = self.d[p + b * bs:p + b * bs + 16]
                    ents += [p + b * bs + 16 + i * tm['size'] for i in range(16) if not c[i] & 0x80]
                assert len(ents) == n, (len(ents), n)
            for e in ents:
                kv = self.struct(tm, e)
                out[str(kv.get('Key'))] = kv.get('Item')
            return out
        return '?%02x' % t
    def tmpl(self, km, im):
        for st in self.S:
            if st['h'] >= 0x1000 or len(st['members']) < 2: continue
            names = [m['name'] for m in st['members']]
            K = [m for m in st['members'] if nm(m['name']) == 'Key']; I = [m for m in st['members'] if nm(m['name']) == 'Item']
            if K and I and K[0]['type'] == km['type'] and I[0]['type'] == im['type'] and (im['type'] != 0x05 or I[0]['ref'] == im['ref']) \
               and (im['type'] not in (0x71, 0x5c) or True):
                if im['type'] in (0x71, 0x5c) and not self._same_inner(st, I[0], im): continue
                return st
        # no template in the schema: lay the entry out as {key, item} with the alignments seen in templates
        if km['type'] in SIZE and im['type'] in SIZE:
            ks, isz = SIZE[km['type']], SIZE[im['type']]
            al = 16 if im['type'] == 0x33 else 8 if im['type'] == 0x4f else 4
            io = (ks + al - 1) // al * al; size = (io + isz + 3) // 4 * 4
            key = ('fake', km['type'], im['type'])
            if key not in self.by:
                self.by[key] = dict(h=0, size=size, members=[dict(name=KEYH, off=0, type=km['type'], ref=0), dict(name=ITEMH, off=io, type=im['type'], ref=im['ref'])])
            return self.by[key]
        raise KeyError((hex(km['type']), hex(im['type']), hex(im['ref'])))
    def _same_inner(self, st, a, b):
        return True   # shortcut: nested containers matched by outer types only; fine while each pairing is unique
    def struct(self, st, o):
        out = {}
        for i, m in enumerate(st['members']):
            if m['name'] == 0x100: continue
            out[nm(m['name'])] = self.val(st, i, o + m['off'])
        return out

if __name__ == '__main__':
    p = Pso(sys.argv[1])
    st = self = None
    r = p.root
    j = p.struct(p.by[r['type']], r['start'])
    json.dump(j, open(sys.argv[2], 'w'), indent=1)
    print('root', hex(r['type']), 'written', sys.argv[2])

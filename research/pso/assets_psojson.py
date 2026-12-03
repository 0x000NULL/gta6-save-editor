# psojson.Pso with the fixes needed to decode every PSO file of story000.rpf/98b264c880a63667.rpf and the other
# story tables (the original psojson.py is left untouched; this subclasses it).
#   python -I assets_psojson.py <file.zmt> <out.json>        decode one file
#   python -I assets_psojson.py --enums <file.zmt>           print the LENM enum tables (value -> name hash)
# Fixes over psojson.py:
#  1. empty arrays / maps whose element struct or entry template is absent from the file's LSCH schema (the title
#     drops unused structs): the original looked the element up before testing the count -> KeyError (93 files).
#  2. map entry templates are matched on the full key/item signature. The original matched on the outer types only
#     ("_same_inner: True"), so a struct with map<hash, hash[]> AND map<hash, struct[]> / map<hash, vec3[]> read the
#     second one with the first one's template (wrong element size). Affects f686df80aea1bb66 (#30b1e446) and
#     52fdc36226b76ab0 (#2eb5524a); the big maps everyone used (#cc1e1c91, a47 nodes/properties) were not affected.
#  3. more member types (base table from the vicerpf repo, src/pso.rs; sizes re-checked here against member offsets):
#     0x10-0x17 s8 u8 s16 u16 s32 u32 s64 u64 | 0x20 f16 0x21 f32 0x30 f64 | 0x31-0x34 float vectors
#     0x4a/0x4b/0x4d 32-bit hash | 0x60/0x61/0x62 enum of 1/2/4 bytes | 0x63/0x64/0x65/0x68 flag set of 1/2/4/8 bytes
#     0x07 pointer to a struct (the block's type gives the struct) | 0x08 8 raw bytes (seen: 'ContentId' reference)
#     0x40 inline text, ref bytes | 0x44 text {u64 ptr, u16 length, u16 capacity, ...} (24 bytes) -> PLAIN strings
#     0x52 array {u64 ptr, u16 count, u16 cap} | 0x53 inline array: elem[ref capacity] then u32 count
#     0x54 inline array: u32 capacity, u32 count, elem[ref capacity]
#     0x73 flat hash table {u32 slots, u32 count, u64 ptr}: slots x entry template, unused slots are all zero
#     0x77 swiss SET {u32 buckets, u32 count, u64 ptr} (buckets of 16 control bytes + 16 keys)
#  4. root block = the one the LRSC section points at (u64 pointer at LRSC+0x18); the original's guess was wrong in 4
#     of the 110 PSO files of the flow folder.
#  5. duplicate keys in a map are kept as 'key~2' (the original silently kept only the last entry).
#  6. unknown member type codes are counted in self.unknown instead of passing silently as '?xx'.
# Values keep psojson's formats (hash/enum as 8 hex digits, u64 as 16 hex digits, 0x14 as unsigned) so existing
# tools that read a47.json / m52.json read these files too.
import struct, sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psojson
from psojson import Pso as _Pso, SIZE as _SIZE, KEYH, ITEMH
from lsch import nm, sections

SIZE = dict(_SIZE)
SIZE.update({0x10: 1, 0x12: 2, 0x13: 2, 0x15: 4, 0x16: 8, 0x17: 8, 0x20: 2, 0x30: 8, 0x31: 16, 0x32: 8, 0x34: 16,
             0x4b: 4, 0x4d: 4, 0x60: 1, 0x61: 2, 0x63: 1, 0x64: 2, 0x65: 4, 0x68: 8, 0x07: 8, 0x08: 8, 0x44: 24})
psojson.SIZE.update(SIZE)          # the base class reads its module-level table
FMT = {0x10: '<b', 0x12: '<h', 0x13: '<H', 0x15: '<I', 0x16: '<q', 0x20: '<e', 0x30: '<d'}
CONT = {0x5c: 16, 0x52: 16, 0x71: 24, 0x73: 16, 0x75: 16, 0x77: 16}      # container header sizes
EE = bytes([0xee]) * 8

def enums(d):
    """LENM: headers {u32 hash, u32 hash2, 8 x ee, u32 count, u32 0} then entries {s64 value, u32 name hash, u32 0}."""
    o, n = sections(d)['LENM']; s = d[o:o + n]; q = 8; heads = []
    while q + 24 <= n and s[q + 8:q + 16] == EE:
        heads.append((struct.unpack_from('<I', s, q)[0], struct.unpack_from('<I', s, q + 16)[0])); q += 24
    out = {}
    for h, cnt in heads:
        out[h] = [struct.unpack_from('<qI', s, q + 16 * i) for i in range(cnt)]; q += 16 * cnt
    assert q == n, (q, n)
    return out

class Pso(_Pso):
    def __init__(self, path):
        self.unknown = {}; self.synth = []; self.dups = 0
        super().__init__(path)
        self.enums = enums(self.d)
        # root = the block the LRSC resource header points at (u64 pointer at LRSC + 0x18; checked on all 115 files of
        # the flow folder: it is the only reading that gives a sensible root everywhere). The base class takes the
        # last block that holds exactly one struct, which is a one-element array or an empty struct in some files.
        self.base_root = self.root
        o, n = sections(self.d)['LRSC']
        rp = struct.unpack_from('<Q', self.d, o + 0x18)[0]
        if self.d[o + 8:o + 12] == b'0DRP' and 0 < (rp & 0xfffff) <= len(self.BL) and self.BL[(rp & 0xfffff) - 1]['type'] in self.by:
            self.root = self.BL[(rp & 0xfffff) - 1]
            assert rp >> 20 == 0, 'root pointer with an offset'
    def esize(self, m):
        if m['type'] in CONT: return CONT[m['type']]
        if m['type'] == 0x40: return m['ref']
        return super().esize(m)
    def prim(self, t, o):
        d = self.d
        if t in FMT: return struct.unpack_from(FMT[t], d, o)[0]
        if t in (0x17, 0x68): return '%016x' % struct.unpack_from('<Q', d, o)[0]
        if t in (0x4b, 0x4d, 0x65): return '%08x' % struct.unpack_from('<I', d, o)[0]
        if t in (0x60, 0x63): return '%02x' % d[o]
        if t in (0x61, 0x64): return '%04x' % struct.unpack_from('<H', d, o)[0]
        if t in (0x31, 0x34): return [round(x, 4) for x in struct.unpack_from('<4f', d, o)]
        if t == 0x32: return [round(x, 4) for x in struct.unpack_from('<2f', d, o)]
        if t == 0x08: return d[o:o + 8].hex()
        if t == 0x44:
            p, n = struct.unpack_from('<QH', d, o)
            return d[self.ptr(p):self.ptr(p) + n].decode('utf-8', 'replace') if p & 0xfffff and n else ''
        return super().prim(t, o)
    def sig(self, st, idx):
        """Type signature of member idx, with its element/key/item members, for template matching."""
        m = st['members'][idx]; t = m['type']
        if t in (0x5c, 0x52, 0x50, 0x53, 0x54): return (t, 0 if t in (0x5c, 0x52) else m['ref'], self.sig(st, idx - 1))
        if t in (0x71, 0x73, 0x75): return (t, self.sig(st, m['ref'] & 0xffff), self.sig(st, m['ref'] >> 16))
        if t == 0x77: return (t, self.sig(st, m['ref'] & 0xffff))
        return (t, m['ref'] if t in (0x05, 0x40, 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x68) else 0)
    def tmpl_for(self, st, ki, ii):
        want = (self.sig(st, ki), self.sig(st, ii))
        for ts in self.S:
            if ts['h'] >= 0x1000 or len(ts['members']) < 2: continue
            K = [i for i, m in enumerate(ts['members']) if m['name'] == KEYH]; I = [i for i, m in enumerate(ts['members']) if m['name'] == ITEMH]
            if K and I and (self.sig(ts, K[0]), self.sig(ts, I[0])) == want: return ts
        # no entry template in the schema: lay the entry out as {key, item}, the item aligned to its own size
        # (the base class aligned everything but u64/vec3 to 4, which breaks pointer and container items)
        km, im = st['members'][ki], st['members'][ii]
        ks, isz = self.esize(km), self.esize(im)
        al = 16 if im['type'] in (0x0d, 0x31, 0x33, 0x34) else 8 if im['type'] in CONT else min(8, isz)
        ka = min(8, ks); io = (ks + al - 1) // al * al; sa = max(al, ka)
        key = ('synth', ki, ii, id(st))
        if key not in self.by:
            mem = [dict(km, name=KEYH, off=0), dict(im, name=ITEMH, off=io)]
            if im['type'] in CONT:             # keep the container's own element members reachable: reuse the parent
                mem = [dict(m) for m in st['members']]; mem[ki] = dict(km, name=KEYH, off=0); mem[ii] = dict(im, name=ITEMH, off=io)
                for i, m in enumerate(mem):
                    if i not in (ki, ii) and m['name'] != 0x100: m['name'] = 0x100
            self.by[key] = dict(h=0, size=(io + isz + sa - 1) // sa * sa, members=mem)
            self.synth.append((nm(st['h']), '%02x->%02x' % (km['type'], im['type']), self.by[key]['size']))
        return self.by[key]
    def val(self, st, idx, o):
        m = st['members'][idx]; t = m['type']; d = self.d
        if t == 0x5c:
            if struct.unpack_from('<I', d, o)[0] == 0: return []
        elif t == 0x52:
            p, n = struct.unpack_from('<QH', d, o)
            if n == 0: return []
            el = st['members'][idx - 1]; sz = self.esize(el); p = self.ptr(p)
            return [self.val(st, idx - 1, p + i * sz) for i in range(n)]
        elif t == 0x50 and m['ref'] == 0: return []
        elif t in (0x53, 0x54):                # inline arrays with a capacity
            el = st['members'][idx - 1]; sz = self.esize(el); cap = m['ref']
            if t == 0x53: n = struct.unpack_from('<I', d, o + (cap * sz + 3) // 4 * 4)[0]; base = o
            else: n = struct.unpack_from('<I', d, o + 4)[0]; base = o + 8
            assert n <= cap, ('inline array count over capacity', hex(t), n, cap)
            return [self.val(st, idx - 1, base + i * sz) for i in range(n)]
        elif t == 0x40: return d[o:o + m['ref']].split(b'\0')[0].decode('utf-8', 'replace')
        elif t == 0x71:
            if struct.unpack_from('<H', d, o + 16)[0] == 0: return {}
        elif t in (0x73, 0x75, 0x77):
            nb, n = struct.unpack_from('<II', d, o)
            if n == 0: return [] if t == 0x77 else {}
        if t in (0x71, 0x73, 0x75):
            ki, ii = m['ref'] & 0xffff, m['ref'] >> 16
            tm = self.tmpl_for(st, ki, ii)
            p = self.ptr(struct.unpack_from('<Q', d, o + 8)[0])
            if t == 0x71:
                n = struct.unpack_from('<H', d, o + 16)[0]
                ents = [p + i * tm['size'] for i in range(n)]
            elif t == 0x73:
                ents = [p + i * tm['size'] for i in range(nb) if any(d[p + i * tm['size']:p + (i + 1) * tm['size']])]
                assert len(ents) == n, ('0x73 used slots', len(ents), n)
            else:
                bs = 16 + 16 * tm['size']; ents = []
                for b in range(nb):
                    c = d[p + b * bs:p + b * bs + 16]
                    ents += [p + b * bs + 16 + i * tm['size'] for i in range(16) if not c[i] & 0x80]
                assert len(ents) == n, (len(ents), n)
            out = {}
            for e in ents:
                kv = self.struct(tm, e); k = str(kv.get('Key')); i = 1
                while k in out:                # a few 0x71 maps hold the same key twice: keep both as key, key~2
                    i += 1; k = '%s~%d' % (kv.get('Key'), i); self.dups += 1
                out[k] = kv.get('Item')
            return out
        if t == 0x77:
            ki = m['ref'] & 0xffff; km = st['members'][ki]; sz = self.esize(km)
            p = self.ptr(struct.unpack_from('<Q', d, o + 8)[0]); bs = 16 + 16 * sz; out = []
            for b in range(nb):
                c = d[p + b * bs:p + b * bs + 16]
                out += [self.val(st, ki, p + b * bs + 16 + i * sz) for i in range(16) if not c[i] & 0x80]
            assert len(out) == n, (len(out), n)
            return out
        if t == 0x07:
            p = struct.unpack_from('<Q', d, o)[0]
            if not p & 0xfffff: return None
            b = self.BL[(p & 0xfffff) - 1]
            tgt = self.by.get(b['type'])
            if tgt is None or (p >> 20) + tgt['size'] > b['size']: return {'?ptr': '%x' % p, 'block type': '%08x' % b['type']}
            return {'@type': nm(b['type']), **self.struct(tgt, b['start'] + (p >> 20))}
        v = super().val(st, idx, o)
        if isinstance(v, str) and v == '?%02x' % t and t not in SIZE: self.unknown[t] = self.unknown.get(t, 0) + 1
        return v

if __name__ == '__main__':
    if sys.argv[1] == '--enums':
        for h, ents in enums(open(sys.argv[2], 'rb').read()).items():
            print('enum %08x (%s): %s' % (h, nm(h), ', '.join('%d=%s' % (v, nm(n)) for v, n in ents)))
        sys.exit()
    p = Pso(sys.argv[1])
    r = p.root
    json.dump(p.struct(p.by[r['type']], r['start']), open(sys.argv[2], 'w'), indent=1)
    print('root', hex(r['type']), 'written', sys.argv[2], 'unknown member types', {hex(k): v for k, v in p.unknown.items()},
          'duplicate map keys', p.dups, 'synthetic entry templates', sorted(set(p.synth)))

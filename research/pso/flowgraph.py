# Decodes the story flow definition (story000.rpf/98b264c880a63667.rpf/a47ff4c987bc8103.zmt).
# Pointers are u64: low 20 bits = 1-based PSIN block index, the rest (>> 20) = byte offset in that block.
import struct, sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psin import blocks

F = os.path.join(os.path.dirname(os.path.abspath(__file__)), r'rpf-story000\story000.rpf\98b264c880a63667.rpf\a47ff4c987bc8103.zmt')
d = open(F, 'rb').read()
BL, _, _ = blocks(d)
u32 = lambda o: struct.unpack_from('<I', d, o)[0]
u64 = lambda o: struct.unpack_from('<Q', d, o)[0]

def ptr(p):
    if p == 0: return None
    bi, off = (p & 0xfffff) - 1, p >> 20
    assert off < BL[(p & 0xfffff) - 1]['size'], hex(p)
    assert 0 <= bi < len(BL), hex(p)
    return BL[bi]['start'] + off

def arr(o):          # 0x5c array: {u32 count, u32 cap, u64 ptr}
    return ptr(u64(o + 8)), u32(o)

def bmap(o):         # 0x71 map: {u64 ?, u64 ptr, u16 count, u16 cap}
    return ptr(u64(o + 8)), struct.unpack_from('<H', d, o + 16)[0]

ROOT = [b for b in BL if b['type'] == 0xbddc5950][0]['start']

def nodes():
    p = ptr(u64(ROOT + 0x28))
    nb, cnt = u32(ROOT + 0x20), u32(ROOT + 0x24)
    out = {}
    for b in range(nb):
        bo = p + b * 0x410
        ctrl = d[bo:bo + 16]
        for i in range(16):
            if ctrl[i] & 0x80: continue
            e = bo + 0x10 + i * 0x40
            key, item = u32(e), e + 8
            out[key] = item
    return out, cnt

def node(item):
    n = {'u64': u64(item)}
    mp, mc = bmap(item + 8)
    links = {}
    for j in range(mc):
        e = mp + j * 0x28
        en = u32(e); s9 = e + 8
        a, ac = arr(s9); b_, bc = arr(s9 + 0x10)
        links[en] = ([u32(a + 4 * k) for k in range(ac)], [u32(b_ + 4 * k) for k in range(bc)])
    n['links'] = links
    n['x18'] = u32(item + 8 + 0x18)
    a, ac = arr(item + 0x28)
    n['subs'] = [u64(a + 8 * k) for k in range(ac)]
    return n

if __name__ == '__main__':
    ns, cnt = nodes()
    print('nodes', len(ns), 'declared', cnt)
    ids = {int(l, 16) for l in open(os.path.join(os.path.dirname(F), r'..\..\..\flowids.txt'))}
    print('flow ids that are node keys', len(ids & set(ns)), 'of', len(ids))
    from flowsum import load
    sv = [load(h) for h in ['e87d9c01', '6b214962', 'b22133b2', '65d0da8d', '97d0c460']]
    for a, b in zip(sv, sv[1:]):
        print('==', a['label'], '->', b['label'])
        for k in [x for x in b['act'] if x not in a['act']]:
            n = node(ns[k]); print('  done %08x type %016x x18 %d' % (k, n['u64'], n['x18']),
              {('%08x' % e): ([('%08x' % v) for v in l[0]], [('%08x' % v) for v in l[1]]) for e, l in n['links'].items()}, n['subs'])

# Node properties: root struct1 (+0x30) and struct2 (+0x180) each hold 14 maps (0x18 apart): 7 value types as scalars
# (int, hash, float, bool, vec3, vec4, u64), then the same 7 as arrays. Outer entry 0x20 {u32 node, map}; inner entry
# {u32 prop, value} sized per type.
VT = [('int', 8, lambda o: struct.unpack_from('<i', d, o + 4)[0]), ('hash', 8, lambda o: u32(o + 4)),
      ('float', 8, lambda o: struct.unpack_from('<f', d, o + 4)[0]), ('bool', 8, lambda o: d[o + 4]),
      ('vec3', 0x20, lambda o: struct.unpack_from('<3f', d, o + 0x10)), ('vec4', 0x14, lambda o: struct.unpack_from('<4f', d, o + 4)),
      ('u64', 0x10, lambda o: u64(o + 8))]
def props(base):
    out = {}
    for i in range(7):   # shortcut: array-valued props (maps 7..13) not decoded yet
        mp, mc = bmap(base + i * 0x18)
        kind = VT[i % 7]
        for j in range(mc):
            e = mp + j * 0x20; nodeid = u32(e); ip, ic = bmap(e + 8)
            for q in range(ic):
                if i < 7:
                    ie = ip + q * kind[1]; val = kind[2](ie)
                else:      # array entry: {u32 prop, pad, array}
                    ie = ip + q * 0x18; ap, ac = arr(ie + 8)
                    val = [VT[i - 7][2](ap + k * VT[i - 7][1] - 4) if False else None for k in range(ac)]
                    val = ('array', ac, ap)
                out.setdefault(nodeid, {})[(kind[0] + ('[]' if i >= 7 else ''), u32(ie))] = val
    return out

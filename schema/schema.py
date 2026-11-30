# Walk every runtime parser structure of the running title: struct name, size, members (hash, type, sub, offset, refs).
import sys, struct, json; sys.path.insert(0, '.')
from rpm import Proc
PID, BASE, SIZE = int(sys.argv[1]), int(sys.argv[2], 16), 0xb06d000
p = Proc(PID)
import os
if not os.path.exists('image-run.bin'):
    img = bytearray()
    for a in range(BASE, BASE + SIZE, 0x1000000):
        d = p.read(a, min(0x1000000, BASE + SIZE - a)); img += d if d else bytes(min(0x1000000, BASE + SIZE - a))
    open('image-run.bin', 'wb').write(img)
img = open('image-run.bin', 'rb').read()
def rd(a, n):
    if BASE <= a < BASE + SIZE: return bytes(img[a - BASE:a - BASE + n])
    return p.read(a, n)
q = lambda a: struct.unpack('<Q', rd(a, 8))[0]
objs = json.load(open('structobjs.json'))
S = {}
def member(vt, dp):
    d = rd(dp, 0x48)
    off = struct.unpack_from('<Q', d, 0x10)[0]
    h, t, sub, fl = struct.unpack_from('<IBBH', d, 0x18)
    m = {'hash': '%08x' % h, 'type': t, 'sub': sub, 'flags': fl, 'off': off, 'vt': '%x' % (vt - BASE), 'raw': d[0x20:0x48].hex()}
    if t == 12:
        so = struct.unpack_from('<Q', d, 0x24)[0]
        m['struct'] = '%08x' % struct.unpack('<I', rd(so + 0x68, 4))[0] if so else None
    if t == 13:
        m['elemsize'] = struct.unpack_from('<I', d, 0x24)[0]
        ep = struct.unpack_from('<Q', d, 0x30)[0]
        if BASE <= ep < BASE + SIZE: m['elem'] = member(0, ep)
    return m
for so in objs:
    o = rd(so, 0x80)
    arr, cnt = struct.unpack_from('<QH', o, 0x20)
    name = struct.unpack_from('<I', o, 0x68)[0]; size = struct.unpack_from('<I', o, 0x70)[0]
    base = struct.unpack_from('<Q', o, 0x10)[0]
    mems = []
    if cnt and arr:
        a = rd(arr, 8 * cnt)
        for i in range(cnt):
            mo = struct.unpack_from('<Q', a, 8 * i)[0]
            vt, dp = struct.unpack('<QQ', rd(mo, 16))
            try: mems.append(member(vt, dp))
            except Exception as e: mems.append({'err': str(e)})
    S.setdefault('%08x' % name, []).append({'addr': hex(so), 'size': size, 'base': hex(base), 'hdr': o.hex(), 'members': mems})
json.dump(S, open('schema-run.json', 'w'))
print(len(S), 'struct names')

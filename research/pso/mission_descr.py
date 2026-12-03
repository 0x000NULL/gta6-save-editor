# Mission script descriptors. Every mission script program has a class deriving from b63fe7d7:T151 (the mission
# itself, 148 of them) and usually a second program with a class deriving from b63fe7d7:T256 (106 of them; the
# companion that runs before the mission). Vtable slot 12 of that class returns a constant struct:
#   T151 kind: +4 = name hash of the program itself, +16 = joaat(mission id)
#   T256 kind: +4 = name hash of the program itself, +12 = joaat(mission id)
# This tool decodes slot 12 for all of them and prints mission id hash -> script program(s).
# Run:  python mission_descr.py <SP>            (SP = scratch folder holding re-vm/ and rpf-story000_script/)
#       python mission_descr.py <SP> com_kbos_shop mtl_wake 5ae70594     (only these ids / hashes)
# Output columns: mission hash, kind (m = T151, k = T256), program name hash, type index, all decoded fields.
import sys, os, struct, bisect, collections
SP = sys.argv[1]; sys.path.insert(0, os.path.join(SP, 're-vm'))
from vmdis import *            # vm.py / vmdis.py: program loader + decoder
from xrefs import tokres
def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff
ROOTS = {(0xb63fe7d7, 151): 'm', (0xb63fe7d7, 256): 'k'}
def fields(P, o, end):
    out = {}; cur = None; last = None
    for off, c, n, ops in P.walk(o, end):
        if c is None: break
        if c == 46: cur = struct.unpack_from('<I', ops)[0]; last = None
        elif 33 <= c <= 42: cur = c - 33; last = None
        elif c == 45: cur = ops[0]; last = None
        elif c == 51: cur = 1 << ops[0]; last = None
        elif c in (113, 114, 115, 116):                  # stind +off: the last one after a push is the field offset
            if cur is not None: last = ops[0]
        elif c == 22:                                    # ldloca: next field starts
            if cur is not None and last is not None: out[last] = cur
            cur = last = None
        elif c in (144, 145, 146):
            if cur is not None and last is not None: out[last] = cur
            break
    return out
def scan():
    rows = []
    for f in all_programs():
        P = Program(os.path.join(SCR, f))
        if not any(im['hash'] == 0xb63fe7d7 for im in P.imports): continue
        base = {i: tokres(P, P.u32(P.types + 0x88 * i + 0x20)) for i in range(P.ntypes)}
        fs = None
        for i in range(P.ntypes):
            k = (P.hash, i); kind = None
            for _ in range(8):                           # walk up inside this program
                b = base.get(k[1]) if k[0] == P.hash else None
                if b in ROOTS: kind = ROOTS[b]; break
                if b is None or b[0] != P.hash: break
                k = b
            if not kind: continue
            r = P.type_rec(i); vt = r[11]; cnt = (r[15] >> 48) & 0xffff
            if not vt or cnt <= 12: continue
            lo, hi = struct.unpack_from('<II', P.d, P.p2o(vt) + 8 * 12)
            if hi != 0: continue                         # slot 12 inherited from another program
            if fs is None: fs = func_starts(P)
            j = bisect.bisect_right(fs, lo); end = fs[j] if j < len(fs) else P.codesize
            fl = fields(P, lo, end)
            rows.append((kind, P.hash, i, lo, fl))
    return rows
if __name__ == '__main__':
    want = set()
    for a in sys.argv[2:]:
        want.add(int(a, 16) if (len(a) == 8 and all(c in '0123456789abcdef' for c in a.lower())) else joaat(a))
    rows = scan()
    print('# %d classes: %s' % (len(rows), dict(collections.Counter(r[0] for r in rows))))
    for kind, ph, ti, lo, fl in sorted(rows, key=lambda r: (r[4].get(16 if r[0] == 'm' else 12, 0), r[0])):
        mid = fl.get(16 if kind == 'm' else 12)
        if want and mid not in want: continue
        assert fl.get(4) in (ph, None), 'field +4 is the program name hash'
        print('%s %s prog %08x T%d slot12 f_%x  %s' % ('%08x' % mid if mid is not None else '--------', kind, ph, ti, lo,
              ' '.join('+%d=%08x' % (o, v) for o, v in sorted(fl.items()))))

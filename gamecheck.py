# Runs the title's own load checks on a blob 0 / blob 1 pair natively: blob 1 fields, ASAV header parse, MAC verify.
#   gamecheck.py <blob0> <blob1>
import sys, os, ctypes, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import native as N, hdrhash
def check(b0, b1):
    N.map_title(); r = {}
    r['blob1 version/len'] = struct.unpack_from('<I', b1, 0)[0] == 6 and struct.unpack_from('<I', b1, 4)[0] == len(b0)
    r['blob1 joaat(blob0)'] = struct.unpack_from('<I', b1, 8)[0] == hdrhash.joaat(b0)
    r['blob1 header hash'] = struct.unpack_from('<I', b1, 0xc)[0] == hdrhash.header_hash(b1)
    P = ctypes.CFUNCTYPE(ctypes.c_uint8, ctypes.c_void_p, ctypes.c_void_p)(N.BASE + 0x28d0450)
    obj = ctypes.create_string_buffer(0x4000); N.fn(0x1a5e1c0, 1)(ctypes.addressof(obj)); buf = ctypes.create_string_buffer(b0, len(b0))
    r['ASAV parse (0x28d0450)'] = P(ctypes.addressof(obj), ctypes.addressof(buf)) == 1
    if struct.unpack_from('<I', b0, 8)[0] == 1:
        p = ctypes.c_void_p(); N.fn(0x56037a0, 2)(N.BASE + 0x66fd310, ctypes.addressof(p))
        d = ctypes.create_string_buffer(b0[:-32], len(b0) - 32); N.fn(0x5603940, 3)(p.value, ctypes.addressof(d), len(b0) - 32)
        tag = ctypes.create_string_buffer(b0[-32:], 32); ok = ctypes.c_ubyte(0)
        N.fn(0x56039c0, 3)(p.value, ctypes.addressof(tag), ctypes.addressof(ok)); r['MAC verify (key 5)'] = ok.value == 1
    return r
if __name__ == '__main__':
    r = check(open(sys.argv[1], 'rb').read(), open(sys.argv[2], 'rb').read())
    for k, v in r.items(): print(f'{"ok  " if v else "FAIL"} {k}')
    sys.exit(0 if all(r.values()) else 1)

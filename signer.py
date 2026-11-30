# Native signer for the save MAC: static key blob at .rdata RVA 0x66fd190 (magic 25 77 f2 65), API 0x5603f60/0x5604100/0x5604180.
import ctypes, struct, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import native as N
SIGN_KEY_RVA = 0x66fd190
def sign(data):
    N.map_title()
    p = ctypes.c_void_p()
    assert N.fn(0x5603f60, 2)(N.BASE + SIGN_KEY_RVA, ctypes.addressof(p)) == N.OK
    buf = ctypes.create_string_buffer(bytes(data), max(1, len(data)))
    assert N.fn(N.SIGN_UPDATE, 3)(p.value, ctypes.addressof(buf), len(data)) == N.OK
    out = ctypes.create_string_buffer(32)
    assert N.fn(N.SIGN_FINAL, 2)(p.value, ctypes.addressof(out)) == N.OK
    return out.raw

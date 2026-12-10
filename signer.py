# Native signer for the save MAC: static key blob gamebuild.SIGN_KEY (magic 25 77 f2 65), API SIGN_OPEN/UPDATE/FINAL.
import ctypes, struct, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import native as N, gamebuild as G
SIGN_KEY_RVA = G.SIGN_KEY
def sign(data):
    N.map_title()
    p = ctypes.c_void_p()
    assert N.fn(G.SIGN_OPEN, 2)(N.BASE + SIGN_KEY_RVA, ctypes.addressof(p)) == N.OK
    buf = ctypes.create_string_buffer(bytes(data), max(1, len(data)))
    assert N.fn(N.SIGN_UPDATE, 3)(p.value, ctypes.addressof(buf), len(data)) == N.OK
    out = ctypes.create_string_buffer(32)
    assert N.fn(N.SIGN_FINAL, 2)(p.value, ctypes.addressof(out)) == N.OK
    return out.raw

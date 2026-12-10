# Maps the title exe's sections at its preferred base in THIS process and calls its pure save-MAC routines
# natively (Unicorn lacks AVX). No imports are bound: only code that calls none of them may be called.
#   native.py   self-check: signer-final on the finalize-time context reproduces the save's tag
import ctypes, struct, os, sys
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gamebuild as G
EXE, BASE = G.EXE, G.BASE
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.VirtualAlloc.restype = ctypes.c_void_p
k32.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]

OK = G.CRYPTO_OK
SIGN_FINAL, VERIFY_UPDATE, SIGN_UPDATE = G.SIGN_FINAL, G.VERIFY_UPDATE, G.SIGN_UPDATE
_mapped = False

def map_title(exe=EXE):
    global _mapped
    if _mapped: return
    b = open(exe, 'rb').read()
    pe = struct.unpack_from('<I', b, 0x3c)[0]
    n = struct.unpack_from('<H', b, pe + 6)[0]
    so = pe + 24 + struct.unpack_from('<H', b, pe + 20)[0]
    size = struct.unpack_from('<I', b, pe + 24 + 56)[0]
    p = k32.VirtualAlloc(BASE, size, 0x3000, 0x40)   # MEM_COMMIT|MEM_RESERVE, PAGE_EXECUTE_READWRITE
    if p != BASE: raise OSError(f'could not map at preferred base: {p} err {ctypes.get_last_error()}')
    ctypes.memmove(BASE, b, 0x1000)
    for i in range(n):
        _, vsz, va, rsz, raw = struct.unpack_from('<8sIIII', b, so + 40 * i)
        ctypes.memmove(BASE + va, b[raw:raw + min(rsz, vsz or rsz)], min(rsz, vsz or rsz))
    _bind_crt(b, pe)
    rc = fn(G.CRYPTO_INIT, 0)()                     # the crypto library's own lazy init (tables, heap table)
    if rc != OK: raise RuntimeError(f'crypto init failed: {rc:#x}')
    _mapped = True

# Only the host CRT and kernel32 are bound; the console DLLs stay unbound (a call into one would crash).
_BIND = ('api-ms-win-crt-', 'ucrtbase', 'vcruntime', 'kernel32', 'api-ms-win-core-')
def _bind_crt(b, pe):
    k32.LoadLibraryA.restype = ctypes.c_void_p; k32.LoadLibraryA.argtypes = [ctypes.c_char_p]
    k32.GetProcAddress.restype = ctypes.c_void_p; k32.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    imp_rva = struct.unpack_from('<I', b, pe + 24 + 112 + 8)[0]   # data directory 1 (imports), PE32+
    rd = lambda rva, n: ctypes.string_at(BASE + rva, n)
    bound = skipped = 0
    d = imp_rva
    while True:
        oft, _, _, name_rva, ft = struct.unpack('<IIIII', rd(d, 20))
        if not name_rva: break
        dll = ctypes.string_at(BASE + name_rva)
        h = k32.LoadLibraryA(dll) if dll.decode().lower().startswith(_BIND) else None
        i = 0
        while True:
            thunk = struct.unpack('<Q', rd((oft or ft) + 8 * i, 8))[0]
            if not thunk: break
            if h and not thunk >> 63:
                addr = k32.GetProcAddress(h, ctypes.string_at(BASE + (thunk & 0x7fffffff) + 2))
                if addr: ctypes.memmove(BASE + ft + 8 * i, struct.pack('<Q', addr), 8); bound += 1
                else: skipped += 1
            else: skipped += 1
            i += 1
        d += 20
    print(f'bound {bound} imports, left {skipped} unbound')

def fn(rva, nargs):
    return ctypes.CFUNCTYPE(ctypes.c_uint32, *([ctypes.c_void_p] * nargs))(BASE + rva)

def sign_final(ctx_bytes):
    map_title()
    ctx = ctypes.create_string_buffer(bytes(ctx_bytes) + bytes(max(0, 0x600 - len(ctx_bytes))))
    out = ctypes.create_string_buffer(32)
    rc = fn(SIGN_FINAL, 2)(ctypes.addressof(ctx), ctypes.addressof(out))
    return rc, out.raw

if __name__ == '__main__':
    rc, tag = sign_final(open(os.path.join(HERE, 'h7-fin-ctx.bin'), 'rb').read())
    want = open(os.path.join(HERE, 'h7-want.bin'), 'rb').read()
    print('rc', hex(rc), 'tag ', tag.hex()); print('want         ', want.hex())
    assert rc == OK and tag == want, 'native call does not reproduce the tag'
    print('OK: native signer-final reproduces the save tag')

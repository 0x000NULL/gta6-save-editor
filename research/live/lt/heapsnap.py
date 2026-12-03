# Snapshot of the script VM's GC heaps of the running game (read only): every committed read-write region of the
# allocations that hold the old and young spaces -> <out>/<base>.bin, plus index.json {regions, image base, type table:
# header record -> [program name hash, type index]}.   python -I heapsnap.py <pid> <image base hex> <out dir>
import ctypes as C, ctypes.wintypes as W, json, os, struct, sys
k = C.WinDLL('kernel32', use_last_error=True)
k.OpenProcess.restype = W.HANDLE
k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
class MBI(C.Structure):
    _fields_ = [('BaseAddress', C.c_void_p), ('AllocationBase', C.c_void_p), ('AllocationProtect', W.DWORD), ('PartitionId', W.WORD),
                ('RegionSize', C.c_size_t), ('State', W.DWORD), ('Protect', W.DWORD), ('Type', W.DWORD)]
k.VirtualQueryEx.argtypes = [W.HANDLE, C.c_void_p, C.POINTER(MBI), C.c_size_t]
pid, base, out = int(sys.argv[1]), int(sys.argv[2], 16), sys.argv[3]
h = k.OpenProcess(0x0410, False, pid); assert h, C.get_last_error()
def rd(a, n):
    b = C.create_string_buffer(n); got = C.c_size_t()
    return b.raw[:got.value] if k.ReadProcessMemory(h, a, b, n, C.byref(got)) else None
def q(a):
    b = rd(a, 8); return struct.unpack('<Q', b)[0] if b and len(b) == 8 else 0
def d(a):
    b = rd(a, 4); return struct.unpack('<I', b)[0] if b and len(b) == 4 else 0
os.makedirs(out, exist_ok=True)
idx = dict(pid=pid, image=hex(base), spaces={}, regions=[], types={})
MASK = 0x00FFFFFFFFFFFFFF
heads = {}
for name, g in (('old', 0xABCE1E8), ('young', 0xABCE178)):
    p = q(base + g); m = MBI()
    idx['spaces'][name] = hex(p)
    if not p or not k.VirtualQueryEx(h, p, C.byref(m), C.sizeof(m)): continue
    alloc = m.AllocationBase; a = alloc; total = 0
    while k.VirtualQueryEx(h, a, C.byref(m), C.sizeof(m)) and m.AllocationBase == alloc and total < (1 << 30):
        if m.State == 0x1000 and m.Protect & 0x44:
            b = rd(a, m.RegionSize)
            if b:
                open(os.path.join(out, '%X.bin' % a), 'wb').write(b); total += len(b)
                idx['regions'].append(dict(space=name, base=hex(a), size=len(b)))
                for i in range(0, len(b) - 7, 8):
                    v = struct.unpack_from('<Q', b, i)[0] & MASK
                    if 0x500000000 <= v < 0x700000000: heads[v] = heads.get(v, 0) + 1
        a += m.RegionSize
# a header is a type record when the record's program lists it at its index
for v, n in heads.items():
    prog, ti = q(v + 0x50), d(v + 0x1C)
    if prog and q(prog + 0x30) + 0x88 * ti == v: idx['types'][hex(v)] = ['%08x' % d(prog + 0x10), ti, n, hex(prog)]
json.dump(idx, open(os.path.join(out, 'index.json'), 'w'), indent=0)
print('regions', len(idx['regions']), 'bytes', sum(r['size'] for r in idx['regions']), 'types', len(idx['types']), idx['spaces'])

import ctypes as C, ctypes.wintypes as W
k = C.WinDLL('kernel32', use_last_error=True)
k.OpenProcess.restype = W.HANDLE
k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
class MBI(C.Structure):
    _fields_ = [('BaseAddress', C.c_void_p), ('AllocationBase', C.c_void_p), ('AllocationProtect', W.DWORD), ('PartitionId', W.WORD),
                ('RegionSize', C.c_size_t), ('State', W.DWORD), ('Protect', W.DWORD), ('Type', W.DWORD)]
k.VirtualQueryEx.argtypes = [W.HANDLE, C.c_void_p, C.POINTER(MBI), C.c_size_t]
class Proc:
    def __init__(s, pid): s.h = k.OpenProcess(0x0410, False, pid); assert s.h, C.get_last_error()
    def read(s, a, n):
        buf = C.create_string_buffer(n); got = C.c_size_t()
        if not k.ReadProcessMemory(s.h, a, buf, n, C.byref(got)): return None
        return buf.raw[:got.value]
    def regions(s, a=0, z=1 << 47):
        m = MBI()
        while a < z and k.VirtualQueryEx(s.h, a, C.byref(m), C.sizeof(m)):
            yield m.BaseAddress or 0, m.RegionSize, m.State, m.Protect, m.Type
            a = (m.BaseAddress or 0) + m.RegionSize

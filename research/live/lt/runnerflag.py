# The story runner's flag at object +0x20, read from the running game (read only): 1 = ticking, 0 = paused (seen 0
# while a mission was in progress, 2026-12-02).   python -I runnerflag.py <pid> <ViceConsole.log>   -> 1 | 0 | ?
import ctypes as C, ctypes.wintypes as W, re, struct, sys
k = C.WinDLL('kernel32', use_last_error=True); k.OpenProcess.restype = W.HANDLE
k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
tail = open(sys.argv[2], 'rb').read()[-200000:].decode('utf-8', 'replace')
m = re.findall(r'\] runner (0x[0-9A-F]+)  state', tail)
h = k.OpenProcess(0x0410, False, int(sys.argv[1]))
if not m or not h: print('?'); sys.exit()
b = C.create_string_buffer(8); got = C.c_size_t()
ok = k.ReadProcessMemory(h, int(m[-1], 16) + 0x20, b, 8, C.byref(got))
print(struct.unpack('<Q', b.raw)[0] if ok else '?')

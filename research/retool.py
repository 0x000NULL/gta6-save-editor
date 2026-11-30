# Small RE helper over the title exe.
#   re.py func <rva>        function bounds from .pdata
#   re.py dis <rva> [n]     disassemble the containing function (or n bytes from rva)
#   re.py xref <rva>...     rip-relative references and direct calls/jumps to rva
#   re.py bytes <rva> <n>   hex of n bytes at rva
import sys, struct, subprocess, bisect, os
import numpy as np
EXE = r'H:\GTA6\GTA6.Xbox.v1.0.2.1\game_scarlett_master.exe'
OBJDUMP = os.path.expanduser(r'~\.rustup\toolchains\stable-x86_64-pc-windows-msvc\lib\rustlib\x86_64-pc-windows-msvc\bin\llvm-objdump.exe')
BASE = 0x140000000
b = open(EXE, 'rb').read()
pe = struct.unpack_from('<I', b, 0x3c)[0]
nsec = struct.unpack_from('<H', b, pe + 6)[0]
so = pe + 24 + struct.unpack_from('<H', b, pe + 20)[0]
secs = [struct.unpack_from('<8sIIII', b, so + 40 * i) for i in range(nsec)]
secs = [(n.rstrip(b'\0').decode(), va, vsz, raw, rsz) for n, vsz, va, rsz, raw in secs]
def off(rva):
    for n, va, vsz, raw, rsz in secs:
        if va <= rva < va + rsz: return raw + rva - va
def sec(name): return next(s for s in secs if s[0] == name)
_, pva, psz, praw, _ = sec('.pdata')
pd = np.frombuffer(b, dtype='<u4', count=psz // 12 * 3, offset=praw).reshape(-1, 3)
starts = pd[:, 0]
def func(rva):
    i = bisect.bisect_right(starts, rva) - 1
    while i >= 0:
        s, e, unw = map(int, pd[i])
        if s <= rva < e:
            # chained unwind info: walk to the primary entry
            uo = off(unw & ~1)
            flags = b[uo] >> 3
            if flags & 4:  # UNW_FLAG_CHAININFO
                cnt = b[uo + 2]; ci = uo + 4 + ((cnt + 1) & ~1) * 2
                ps = struct.unpack_from('<I', b, ci)[0]
                return func(ps)[0], e
            return s, e
        i -= 1
        if rva - int(starts[i + 1]) > 0x100000: break
    return None
def dis(a, z):
    out = subprocess.run([OBJDUMP, '-d', '--no-show-raw-insn', '-M', 'intel', f'--start-address={BASE + a:#x}', f'--stop-address={BASE + z:#x}', EXE], capture_output=True, text=True).stdout
    print('\n'.join(l for l in out.splitlines()[5:] if l.strip()))
cmd = sys.argv[1]
if cmd == 'func':
    for r in sys.argv[2:]:
        f = func(int(r, 16)); print(r, '->', f and (hex(f[0]), hex(f[1])))
elif cmd == 'dis':
    r = int(sys.argv[2], 16)
    if len(sys.argv) > 3: dis(r, r + int(sys.argv[3], 16))
    else:
        f = func(r); print('func', hex(f[0]), hex(f[1])); dis(*f)
elif cmd == 'funcs':
    a, z = int(sys.argv[2], 16), int(sys.argv[3], 16)
    for s, e, u in pd[(starts >= a) & (starts < z)]: print(hex(int(s)), hex(int(e)), hex(int(e - s)))
elif cmd == 'grep':  # hex byte patterns in .text, grouped by containing function
    import re as _re, collections
    _, tva, tvsz, traw, trsz = sec('.text')
    text = b[traw:traw + trsz]
    for pat in sys.argv[2:]:
        c = collections.Counter()
        for m in _re.finditer(_re.escape(bytes.fromhex(pat)), text):
            f = func(tva + m.start()); c[f and hex(f[0])] += 1
        print(pat, sum(c.values()), 'hits in', len(c), 'funcs:', c.most_common(15))
elif cmd == 'bytes':
    r = int(sys.argv[2], 16); o = off(r); print(b[o:o + int(sys.argv[3], 16)].hex(' '))
elif cmd == 'xref':
    _, tva, tvsz, traw, trsz = sec('.text')
    text = np.frombuffer(b, dtype=np.uint8, count=trsz, offset=traw)
    targets = [int(x, 16) for x in sys.argv[2:]]
    for k in range(4):  # disp32 at offsets i; rip = i+4 (+1/+4 for a trailing imm8/imm32)
        n = (trsz - k) // 4
        d = np.frombuffer(b, dtype='<i4', count=n - 1, offset=traw + k).astype(np.int64)
        pos = tva + k + np.arange(n - 1, dtype=np.int64) * 4
        for extra in (4, 5, 8):
            dest = pos + extra + d
            for t in targets:
                for i in np.nonzero(dest == t)[0]:
                    p = int(pos[i]); op = b[off(p) - 1]
                    kind = 'call' if op == 0xE8 else 'jmp' if op == 0xE9 else f'ref(+{extra})'
                    if extra != 4 and kind in ('call', 'jmp'): continue
                    f = func(p); print(f'{t:#x} <- {p - 1:#x} {kind} in {f and hex(f[0])}')

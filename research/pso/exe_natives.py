# exe_natives.py - script-native handlers of game_scarlett_master.exe 1.0.2.1, read straight from the exe
# (stdlib + numpy only; no disassembler).
#
# A native handler is a small function that starts with "cmp dword [rcx+10h],0 ; js cold" and whose cold block
# does "movabs reg,<64-bit native id> ; mov [rax],reg". Scripts call handlers by RVA (VM opcode 139); there is no
# id->handler table in the image. The first call in the handler that is not one of the two bookkeeping helpers
# (0x4B40 enter, 0x4D9DAB0 leave) is the command function ("impl").
#
#   python exe_natives.py list  0x4509590 0x450A2B0      handlers in an RVA range: rva, id, impl rva
#   python exe_natives.py id    0x838FC95D5910AAFA       one native by id
#   python exe_natives.py calls 0x450DB00 [depth]        natives whose impl reaches the given function by direct
#                                                        call/jmp rel32 within <depth> levels (default 2)
#   python exe_natives.py xref  0x2B324B0                every direct call/jmp rel32 site that targets an RVA
#   python exe_natives.py imm32 0x61804A0B               every place the 4 bytes occur in .text (little endian)
#   python exe_natives.py selfcheck                      asserts a few known facts (run after editing)
#
# The exe path can be overridden with the GTA6_EXE environment variable.
import os, re, sys, struct, mmap
import numpy as np

EXE = os.environ.get('GTA6_EXE', r'H:\GTA6\GTA6.Xbox.v1.0.2.1\game_scarlett_master.exe')
ENTER, LEAVE = 0x4B40, 0x4D9DAB0
CMP = bytes([0x83, 0x79, 0x10, 0x00])                           # cmp dword ptr [rcx+10h], 0
MOVABS = re.compile(bytes([0x48]) + b'[' + bytes([0xB8]) + b'-' + bytes([0xBF]) + b'](.{8})' + bytes([0x48, 0x89]),
                    re.S)                                       # movabs r64, imm64 ; mov [..], r64


class Image:
    def __init__(self, path=EXE):
        self.f = open(path, 'rb')
        self.m = mmap.mmap(self.f.fileno(), 0, access=mmap.ACCESS_READ)
        pe = struct.unpack_from('<I', self.m, 0x3c)[0]
        nsec = struct.unpack_from('<H', self.m, pe + 6)[0]
        opt = pe + 24
        so = opt + struct.unpack_from('<H', self.m, pe + 20)[0]
        self.secs = []
        for i in range(nsec):
            name, vsz, va, rsz, raw = struct.unpack_from('<8sIIII', self.m, so + 40 * i)
            self.secs.append((name.rstrip(bytes(1)).decode(), va, vsz, raw, rsz))
        ddir = opt + 112
        self.pdata_rva, self.pdata_size = struct.unpack_from('<II', self.m, ddir + 8 * 3)
        t = next(s for s in self.secs if s[0] == '.text')
        self.text = (t[1], t[1] + min(t[2], t[4]))
        self._pd = None
        self._tb = None

    def off(self, rva):
        for name, va, vsz, raw, rsz in self.secs:
            if va <= rva < va + min(vsz, rsz):
                return raw + rva - va
        raise ValueError('rva %#x not in file' % rva)

    def rd(self, rva, n):
        o = self.off(rva)
        return self.m[o:o + n]

    def u32(self, rva): return struct.unpack('<I', self.rd(rva, 4))[0]
    def i32(self, rva): return struct.unpack('<i', self.rd(rva, 4))[0]
    def u64(self, rva): return struct.unpack('<Q', self.rd(rva, 8))[0]

    def pdata(self):
        """sorted array of (begin, end, unwind) of every RUNTIME_FUNCTION"""
        if self._pd is None:
            raw = self.rd(self.pdata_rva, self.pdata_size - self.pdata_size % 12)
            a = np.frombuffer(raw, '<u4').reshape(-1, 3)
            a = a[a[:, 0] != 0]
            self._pd = a[np.argsort(a[:, 0])]
        return self._pd

    def func_range(self, rva):
        pd = self.pdata()
        i = int(np.searchsorted(pd[:, 0], rva, 'right')) - 1
        if i >= 0 and pd[i, 0] <= rva < pd[i, 1]:
            return int(pd[i, 0]), int(pd[i, 1])
        return None

    def text_bytes(self):
        if self._tb is None:
            lo, hi = self.text
            self._tb = np.frombuffer(self.rd(lo, hi - lo), np.uint8)
        return self.text[0], self._tb


def rel32_sites(im, targets):
    """all E8/E9 rel32 sites in .text whose target is in targets -> list of (site rva, opcode, target)"""
    lo, tb = im.text_bytes()
    tset = np.array(sorted(set(targets)), np.int64)
    out = []
    for opc in (0xE8, 0xE9):
        pos = np.nonzero(tb[:-5] == opc)[0]
        d = (tb[pos + 1].astype(np.int64) | (tb[pos + 2].astype(np.int64) << 8) |
             (tb[pos + 3].astype(np.int64) << 16) | (tb[pos + 4].astype(np.int64) << 24))
        d = np.where(d >= 1 << 31, d - (1 << 32), d)
        tgt = pos + lo + 5 + d
        hit = np.nonzero(np.isin(tgt, tset))[0]
        out += [(int(pos[h]) + lo, opc, int(tgt[h])) for h in hit]
    return sorted(out)


def direct_targets(im, begin, end):
    """E8/E9 rel32 targets inside [begin,end) that leave the range (byte scan: a few false positives are possible)"""
    b = im.rd(begin, end - begin)
    out = []
    for i in range(len(b) - 4):
        if b[i] in (0xE8, 0xE9):
            t = begin + i + 5 + struct.unpack_from('<i', b, i + 1)[0]
            if im.text[0] <= t < im.text[1] and not (begin <= t < end):
                out.append((begin + i, b[i], t))
    return out


def natives(im):
    """{handler rva: (native id, impl rva or None, handler end)} for every handler in the exe"""
    lo, tb = im.text_bytes()
    raw = bytes(tb)
    out = {}
    i = raw.find(CMP)
    while i >= 0:
        pos = lo + i
        cold = None
        for k in range(4, 10):                                  # js rel8 / js rel32 right after (a mov may sit between)
            if raw[i + k] == 0x78:
                cold = i + k + 2 + struct.unpack_from('<b', raw, i + k + 1)[0]
                break
            if raw[i + k] == 0x0F and raw[i + k + 1] == 0x88:
                cold = i + k + 6 + struct.unpack_from('<i', raw, i + k + 2)[0]
                break
        nid = None
        if cold is not None and 0 <= cold < len(raw) - 0x20:
            m = MOVABS.search(raw[cold:cold + 0x18])
            if m:
                nid = struct.unpack('<Q', m.group(1))[0]
        if nid is not None:
            r = im.func_range(pos)
            if r is None:                                       # leaf handler without unwind info: starts at the cmp
                r = (pos, lo + cold + 0x18)
            b, e = r
            if pos - b <= 0x60:
                impl = None
                for site, opc, t in direct_targets(im, b, e):
                    if t not in (ENTER, LEAVE):
                        impl = t
                        break
                out[b] = (nid, impl, e)
        i = raw.find(CMP, i + 1)
    return out


def body(im, start):
    r = im.func_range(start)
    if r is None:                                               # leaf without unwind info: scan to the next int3
        b = im.rd(start, 0x200)
        n = b.find(bytes([0xCC]))
        r = (start, start + (n if n > 0 else 0x200))
    return r


def reach(im, start, wanted, depth):
    """does start reach an RVA in wanted by direct call/jmp within depth levels? returns the path or None"""
    if start in wanted:
        return [start]
    if depth == 0:
        return None
    for site, opc, t in direct_targets(im, *body(im, start)):
        p = reach(im, t, wanted, depth - 1)
        if p:
            return [start] + p
    return None


def selfcheck(im):
    n = natives(im)
    assert len(n) == 6829, len(n)                                # same count as the ScriptHook VI database
    assert n[0x4509A70][:2] == (0x838FC95D5910AAFA, 0x450E690), n[0x4509A70]
    assert n[0x4500740][:2] == (0x9385820775FF5704, 0x45175B0)
    assert reach(im, 0x450DCB0, {0x450DB00}, 1) == [0x450DCB0, 0x450DB00]
    hits = [s for s, _, _ in rel32_sites(im, [0x19F8490])]
    assert len(hits) > 40, len(hits)
    print('selfcheck ok: %d handlers' % len(n))


def main(a):
    im = Image()
    cmd = a[0]
    if cmd == 'list':
        lo, hi = int(a[1], 16), int(a[2], 16)
        for rva, (nid, impl, end) in sorted(natives(im).items()):
            if lo <= rva < hi:
                print('%#09x  _0x%016X  impl %s' % (rva, nid, '%#x' % impl if impl else '-'))
    elif cmd == 'id':
        want = int(a[1], 16)
        for rva, (nid, impl, end) in natives(im).items():
            if nid == want:
                print('%#09x  _0x%016X  impl %s' % (rva, nid, '%#x' % impl if impl else '-'))
    elif cmd == 'calls':
        wanted = {int(a[1], 16)}
        depth = int(a[2]) if len(a) > 2 else 2
        for rva, (nid, impl, end) in sorted(natives(im).items()):
            if impl is None:
                continue
            p = reach(im, impl, wanted, depth)
            if p:
                print('%#09x  _0x%016X  %s' % (rva, nid, ' > '.join('%#x' % x for x in p)))
    elif cmd == 'xref':
        t = int(a[1], 16)
        for site, opc, tgt in rel32_sites(im, [t]):
            r = im.func_range(site)
            print('%#09x  %s  in function %s' % (site, 'call' if opc == 0xE8 else 'jmp ',
                                                 '%#x' % r[0] if r else '(no unwind info)'))
    elif cmd == 'imm32':
        pat = struct.pack('<I', int(a[1], 16))
        lo, tb = im.text_bytes()
        raw = bytes(tb)
        i = raw.find(pat)
        while i >= 0:
            r = im.func_range(lo + i)
            print('%#09x  in function %s' % (lo + i, '%#x' % r[0] if r else '(no unwind info)'))
            i = raw.find(pat, i + 1)
    elif cmd == 'selfcheck':
        selfcheck(im)
    else:
        print('unknown command; see the header of this file')
        return 1
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(open(__file__).read().split('import os')[0])
        sys.exit(1)
    sys.exit(main(sys.argv[1:]))

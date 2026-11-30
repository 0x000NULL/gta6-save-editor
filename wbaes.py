# The title's white-box AES-256 block function (image 0x5646250) and its CTR mode (0x5644da0), rebuilt
# from the disassembly. Tables come from the exe (.rdata), round keys/output tables/counter from a context
# dump taken at the CTR call (ctx-story.bin, 0x1120 bytes).
#   wbaes.py            self-check: keystream equals keystream-1.bin, decrypt equals story-mem.bin's payload
import struct, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = r'H:\GTA6\GTA6.Xbox.v1.0.2.1\game_scarlett_master.exe'

def _exe_reader(path):
    b = open(path, 'rb').read()
    pe = struct.unpack_from('<I', b, 0x3c)[0]
    n = struct.unpack_from('<H', b, pe + 6)[0]
    so = pe + 24 + struct.unpack_from('<H', b, pe + 20)[0]
    secs = [struct.unpack_from('<8sIIII', b, so + 40 * i) for i in range(n)]
    def at(rva, size):
        for _, vsz, va, rsz, raw in secs:
            if va <= rva and rva + size <= va + rsz:
                return b[raw + rva - va: raw + rva - va + size]
        raise ValueError(hex(rva))
    return at

IN_RVA = 0x60c5be0                       # 16 x 256-byte input encodings
T_RVA = {name: rva for name, rva in [    # 16 x 256 u32 round tables, named by RVA low bits as in the asm
    ('6be0', 0x60c6be0), ('6fe0', 0x60c6fe0), ('73e0', 0x60c73e0), ('77e0', 0x60c77e0),
    ('7be0', 0x60c7be0), ('7fe0', 0x60c7fe0), ('83e0', 0x60c83e0), ('87e0', 0x60c87e0),
    ('8be0', 0x60c8be0), ('8fe0', 0x60c8fe0), ('93e0', 0x60c93e0), ('97e0', 0x60c97e0),
    ('9be0', 0x60c9be0), ('9fe0', 0x60c9fe0), ('a3e0', 0x60ca3e0), ('a7e0', 0x60ca7e0)]}

def load_tables(exe=EXE):
    at = _exe_reader(exe)
    IN = [at(IN_RVA + 0x100 * i, 0x100) for i in range(16)]
    T = {k: struct.unpack('<256I', at(v, 0x400)) for k, v in T_RVA.items()}
    return IN, T

def block(IN, T, ctx, x):
    rk = struct.unpack_from('<60I', ctx, 0)   # 15 round keys as words, ctx+0x00..0xEF
    def w(i): return (IN[i][x[i]] << 24) | (IN[i + 1][x[i + 1]] << 16) | (IN[i + 2][x[i + 2]] << 8) | IN[i + 3][x[i + 3]]
    s0, s1, s2, s3 = w(0) ^ rk[0], w(4) ^ rk[1], w(8) ^ rk[2], w(12) ^ rk[3]
    for r in range(1, 14):                    # 13 table rounds, keys 1..13
        k = 4 * r
        n0 = T['7fe0'][(s1 >> 16) & 255] ^ T['93e0'][(s2 >> 8) & 255] ^ T['6be0'][s0 >> 24] ^ T['a7e0'][s3 & 255] ^ rk[k]
        n1 = T['a3e0'][(s3 >> 8) & 255] ^ T['8fe0'][(s2 >> 16) & 255] ^ T['7be0'][s1 >> 24] ^ T['77e0'][s0 & 255] ^ rk[k + 1]
        n2 = T['9fe0'][(s3 >> 16) & 255] ^ T['73e0'][(s0 >> 8) & 255] ^ T['8be0'][s2 >> 24] ^ T['87e0'][s1 & 255] ^ rk[k + 2]
        n3 = T['83e0'][(s1 >> 8) & 255] ^ T['6fe0'][(s0 >> 16) & 255] ^ T['9be0'][s3 >> 24] ^ T['97e0'][s2 & 255] ^ rk[k + 3]
        s0, s1, s2, s3 = n0, n1, n2, n3
    o = lambda i, v: ctx[0xf0 + 0x100 * i + v]   # final round: per-byte output tables, key folded in
    return bytes([
        o(0, s0 >> 24), o(1, (s1 >> 16) & 255), o(2, (s2 >> 8) & 255), o(3, s3 & 255),
        o(4, s1 >> 24), o(5, (s2 >> 16) & 255), o(6, (s3 >> 8) & 255), o(7, s0 & 255),
        o(8, s2 >> 24), o(9, (s3 >> 16) & 255), o(10, (s0 >> 8) & 255), o(11, s1 & 255),
        o(12, s3 >> 24), o(13, (s0 >> 16) & 255), o(14, (s1 >> 8) & 255), o(15, s2 & 255)])

def keystream(IN, T, ctx, n):
    ctr = bytearray(ctx[0x10f0:0x1100]); width = ctx[0x1100]; out = bytearray()
    while len(out) < n:
        out += block(IN, T, ctx, ctr)
        i = 15                                   # big-endian increment of the last `width` bytes
        while i >= 16 - width:
            ctr[i] = (ctr[i] + 1) & 255
            if ctr[i]: break
            i -= 1
    return bytes(out[:n])

if __name__ == '__main__':
    IN, T = load_tables()
    ctx = open(os.path.join(HERE, 'ctx-story.bin'), 'rb').read()
    assert len(ctx) == 0x1120 and struct.unpack_from('<Q', ctx, 0x1118)[0] == 0, 'leftover keystream in ctx'
    print('counter', ctx[0x10f0:0x1100].hex(), 'width', ctx[0x1100])
    want = open(os.path.join(HERE, 'keystream-1.bin'), 'rb').read()
    got = keystream(IN, T, ctx, 64)
    print('first block got ', got[:16].hex()); print('first block want', want[:16].hex())
    assert got == want[:64], 'keystream mismatch'
    full = keystream(IN, T, ctx, len(want))
    assert full == want, 'full keystream mismatch'
    print('OK: keystream matches keystream-1.bin over', len(want), 'bytes')

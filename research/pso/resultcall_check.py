# resultcall_check.py - re-checks the code facts behind findings/resultcall.md (deliver a content result to an
# active content node from native code: call 17ca1d94 f_14823C(behaviour, T10152 in 2 cells)).
# Reads the game exe (read-only, stdlib PE parsing), two script program files (type records, vtables) and the
# listings SP/re-vm/flow.asm + big.asm. Then prints the per-node table for the 17-step story chain.
# Usage: python -I resultcall_check.py [SP]     (SP = scratch folder; also env SP). stdlib only.
# Prints one line per check, then "ALL OK" or the failures.
import json, os, struct, sys

EXE = r'H:\GTA6\GTA6.Xbox.v1.0.2.1\game_scarlett_master.exe'
SP = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('SP', '.')
PROGS = os.path.join(SP, 'rpf-story000_script', 'story000_script.rpf', '6f50e302767e8a04.rpf')
HERE = os.path.dirname(os.path.abspath(__file__))
fails = []

def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok: fails.append(name)

# ---- exe ----
def load_pe(path):
    f = open(path, 'rb'); hdr = f.read(0x1000)
    pe = struct.unpack_from('<I', hdr, 0x3c)[0]; nsec = struct.unpack_from('<H', hdr, pe + 6)[0]
    opt = struct.unpack_from('<H', hdr, pe + 20)[0]; secs = []
    for i in range(nsec):
        vs, va, rs, rp = struct.unpack_from('<IIII', hdr, pe + 24 + opt + 40 * i + 8); secs.append((va, max(vs, rs), rp))
    def rd(rva, n):
        for va, vs, rp in secs:
            if va <= rva < va + vs: f.seek(rp + rva - va); return f.read(n)
        raise ValueError(hex(rva))
    return rd
rd = load_pe(EXE)
def rel32(at): return at + struct.unpack('<i', rd(at - 4, 4))[0]   # target of call/jmp whose rel32 ends at 'at'
def rip(at, end): return end + struct.unpack('<i', rd(at, 4))[0]  # rip-relative operand at 'at', insn ends at 'end'

check('content on/off native handler 0x4A918B0 calls 0x5AAB2C0 (0x4A918E5)', rd(0x4a918e5, 1) == b'\xe8' and rel32(0x4a918ea) == 0x5aab2c0)
check('0x5AAB2C0: xor r8d,r8d then jmp 0x1D1EA70 (switch with flag 0 = queued)', rd(0x5aab2e7, 3).hex() == '4531c0' and rd(0x5aab2f0, 1) == b'\xe9' and rel32(0x5aab2f5) == 0x1d1ea70)
check('0x1D1EA70: only content with byte +0x24 bit0 (test at 0x1D1EB3F); on/off on dl (0x1D1EB49)', rd(0x1d1eb3f, 4).hex() == 'f6462401' and rd(0x1d1eb49, 2).hex() == '84d2')
check('0x1D1EA70 off path: erase from enabled set (ctrl 0x80 at 0x1D1ED87, dec [0x7BD616C] at 0x1D1ED8B)',
      rd(0x1d1ed87, 4).hex() == 'c6040180' and rd(0x1d1ed8b, 2).hex() == 'ff0d' and rip(0x1d1ed8d, 0x1d1ed91) == 0x7bd616c)
check('... then jmp 0x58D6420 (0x1D1EBAC)', rd(0x1d1ebac, 1) == b'\xe9' and rel32(0x1d1ebb1) == 0x58d6420)
check('0x58D6420: flag==0 -> call 0x58D6470 (queue) at 0x58D6434', rd(0x58d642a, 3).hex() == '4584c0' and rel32(0x58d6439) == 0x58d6470)
check('0x58D6470 writes {GUID, on} into ring [0xA922E18] (0x58D64A0)', rd(0x58d64a0, 3).hex() == '488b0d' and rip(0x58d64a3, 0x58d64a7) == 0xa922e18)
check('drain 0x2B2DA40 applies 0x2B2DB50(content, on) at 0x2B2DADE', rel32(0x2b2dae3) == 0x2b2db50)
check('IsOn impl 0x213C9F0: switchable content -> enabled-set lookup 0x54BFC10 (jmp at 0x213CAD1)', rel32(0x213cad6) == 0x54bfc10)
check('0x54BFC10 reads set [0x7BD6168]', rd(0x54bfc10, 2).hex() == '8b05' and rip(0x54bfc12, 0x54bfc16) == 0x7bd6168)
# builtin Dictionary`2 (builtin 74) FindEntry = m1 (name joaat("FindEntry") 43a467f7, impl 0x524F790 -> 0x524F840)
check('Dictionary FindEntry 0x524F790 works on f = obj+8 (add rcx,8 at 0x524F7DA), calls 0x524F840',
      rd(0x524f7da, 4).hex() == '4883c108' and rel32(0x524f7f5) == 0x524f840)
check('... entry = [f+8] + 0x28 + i*u32[[f+8]+0x10]; hash at entry+0 (0x524F8BA..0x524F8C9), next at entry+4',
      rd(0x524f8ba, 15).hex() == '488b47088b48100fafce4c8d740828' and rd(0x524f8e8, 4).hex() == '418b7604')
check('... key at entry + u8 [f+0x21] (0x524F8CE -> 0x524F9E0), value at entry + u16 [f+0x24] (0x524F994 -> 0x79AAC0)',
      rd(0x524f8ce, 3).hex() == '8a4f21' and rel32(0x524f8d9) == 0x524f9e0 and rd(0x524f9e0, 7).hex() == '0fb6c14801d0c3'
      and rd(0x524f994, 4).hex() == '0fb74f24' and rel32(0x524f9a0) == 0x79aac0 and rd(0x79aac0, 7).hex() == '0fb7c14801d0c3')

nat = os.path.join(SP, 're-flow', 'natcalls.json')
if os.path.exists(nat):
    N = {v['id'].upper(): v['rva'] for v in json.load(open(nat)).values()}
    want = {'0X7467DC6EF5A16C74': 0x4a918b0, '0X4EF42D5028285F5F': 0x4a83960, '0X95B2FC8B4221753B': 0x4c177b0,
            '0XF7049FB4CE6EA969': 0x3cd8a00, '0XB3482A05B38622A2': 0x44643d0, '0XD247C0815238CA93': 0x4464380,
            '0XDB9375109C264048': 0x3ccf5a0}
    check('native handler RVAs (natcalls.json): ' + ', '.join('%s=%x' % (k[-4:], v) for k, v in want.items()),
          all(N.get(k) == v for k, v in want.items()))

# ---- script program files: type records ----
class Prog:
    def __init__(self, name):
        self.d = open(os.path.join(PROGS, name), 'rb').read()
        self.types = self.u64(0x30) - 0x50000000
        ip = self.u64(0x148) - 0x50000000
        self.imports = [struct.unpack_from('<QIIII', self.d, ip + 24 * i) for i in range(self.u32(0x144))]
    def u32(self, o): return struct.unpack_from('<I', self.d, o)[0]
    def u64(self, o): return struct.unpack_from('<Q', self.d, o)[0]
    def rec(self, t): return self.types + 0x88 * t
    def hash(self, t): return self.u64(self.rec(t) + 0x10)
    def vt(self, t):
        r = self.rec(t); n = struct.unpack_from('<H', self.d, r + 0x7e)[0]; p = self.u64(r + 0x58) - 0x50000000
        return [struct.unpack_from('<II', self.d, p + 8 * k) for k in range(n)]
    def ifaces(self, t):
        r = self.rec(t); n = struct.unpack_from('<H', self.d, r + 0x80)[0]; p = self.u64(r + 0x60) - 0x50000000
        return [struct.unpack_from('<II', self.d, p + 8 * k) for k in range(n)]
    def tok(self, modhash, t):  # type token of module modhash's type t, as this program writes it
        for _, h, _, first, _ in self.imports:
            if h == modhash: return first + t
F = Prog('947d998bd81f7ac1')   # 17ca1d94 story flow behaviours
L = Prog('973ba46b8bfc304b')   # 08d17348 flow runtime
LIB = 0x08d17348
check('17ca1d94 T4883 hash c9b96da99e566ec4, record +0x50 = program base (0x50000000 in the file)',
      F.hash(4883) == 0xc9b96da99e566ec4 and F.u64(F.rec(4883) + 0x50) == 0x50000000)
v = F.vt(4883)
check('T4883 vtable: v4 = 08d17348 f_547341 (Execute), v7 = f_14831B, v10 = f_14858B, v11 = f_14752A, v12 = f_22AD73',
      v[4] == (0x547341, 1) and v[7] == (0x14831b, 0) and v[10] == (0x14858b, 0) and v[11] == (0x14752a, 0) and v[12] == (0x22ad73, 0))
check('T4883 implements 08d17348 T19260 at slot 12 and T26027 at slot 0',
      (F.tok(LIB, 19260), 12) in F.ifaces(4883) and (F.tok(LIB, 26027), 0) in F.ifaces(4883))
DATA = {1316: 0x35d4c7240a9e5aac, 2293: 0x5ccd7730774944e5, 537: 0x16a2ba4ba3d0c830, 1430: 0x3a48571f839379a0,
        4424: 0xb5dacfe62a7d6ea8, 2201: 0x587765de85fce63c}
check('data classes T1316/T2293/T537/T1430/T4424/T2201 = node types 35d4c724/5ccd7730/16a2ba4b/3a48571f/b5dacfe6/587765de',
      all(F.hash(t) == h for t, h in DATA.items()))
check('17ca1d94 T5043 hash d05943695a5ee140, v7 = f_288B7C (T17927.s0)', F.hash(5043) == 0xd05943695a5ee140 and F.vt(5043)[7] == (0x288b7c, 0))
HL = {15749: 0x8976664462bd8b56, 12027: 0x69e1f4d958930ca6, 20563: 0xb4140ac34b09028b, 15850: 0x8a50d18e210df3d1,
      22700: 0xc6147cc46cf8c868, 27023: 0xebe5bc1b9acfa7fe}
check('08d17348 hashes: runner T15749, executor T12027, binder T20563, desc T15850, Deferred T22700, ActiveNode T27023',
      all(L.hash(t) == h for t, h in HL.items()))
check('T15749.v30 = f_6E49F6 (PostNodeEvent), T12027.v11 = f_8D6F23, T20563 is 0x18 bytes of fields',
      L.vt(15749)[30] == (0x6e49f6, 0) and L.vt(12027)[11] == (0x8d6f23, 0) and struct.unpack_from('<H', L.d, L.rec(20563) + 0x70)[0] == 0x18)

# ---- listings ----
def body(listing, fn):
    out = []; on = False
    for l in open(os.path.join(SP, 're-vm', listing), encoding='utf-8', errors='replace'):
        if l.startswith('=== '):
            if on: break
            on = l.split()[1] == fn
        elif on and l.strip(): out.append(l.strip())
    return out
def seq(b, *parts):  # parts appear in this order (each a substring of some later line)
    i = 0
    for p in parts:
        while i < len(b) and p not in b[i]: i += 1
        if i == len(b): return False
        i += 1
    return True
def hdr(listing, fn):
    for l in open(os.path.join(SP, 're-vm', listing), encoding='utf-8', errors='replace'):
        if l.startswith('=== ' + fn + ' ') or l.rstrip() == '=== ' + fn: return l.strip()
    return ''

b = body('flow.asm', 'f_22ad73')
check('T4883.v12 f_22AD73(this, a1, handle, object ev): unbox T10152 to 2 cells, call f_14823C(this, ev)',
      'T4883.v12' in hdr('flow.asm', 'f_22ad73') and seq(b, 'enter args=4', 'castclass 08d17348:T10152', 'unbox.any', 'stlocs 0,2', 'ldarg.0', 'ldlocs4 0,2', 'call f_14823c'))
b = body('flow.asm', 'f_14823c')
check('f_14823C(this, ev 2 cells): +112 set -> ret; release +100 if != 0; off if on; code = i32 ev+0; 0..4 -> +112 = 1..5',
      seq(b, 'enter args=3', 'ldthis.i32 +112', 'brfalse', 'ret', 'ldthis.i32 +100', 'ceq', 'brfalse',
          'native _0x95B2FC8B4221753B', 'ldfld.n +80,16', 'native _0x4EF42D5028285F5F', 'ldfld.n +80,16', 'push 0',
          'native _0x7467DC6EF5A16C74', 'ldarga 1', 'ldind.i32 +0', 'switch n=5', 'push 1', 'push 2', 'push 3', 'push 4', 'push 5', 'stfld.i32 +112'))
check('... then f_1478E4(this), then if +72: f_299EF(+72, guid) (completion listeners)',
      seq(b, 'stfld.i32 +112', 'call f_1478e4', 'ldthis.i64 +72', 'ldfld.n +80,16', 'call f_299ef'))
b = body('flow.asm', 'f_1478e4')
ports = [('T1316', '909007663'), ('T2293', '-1136940543'), ('T537', '-1136940543'), ('T1430', '-1136940543'), ('T4424', '-1136940543'),
         ('T2293', '-831107466'), ('T537', '-831107466'), ('T1430', '-831107466'), ('T4424', '-831107466'),
         ('T537', '896834677'), ('T1430', '896834677'), ('T4424', '896834677'), ('T1430', '1188904774'),
         ('T4424', '1188904774'), ('T4424', '-104749812')]
check('f_1478E4: tokens (f_147562) before the switch; result->port per class: 1 completed(T1316)/option1, 2 option2 (not T1316), '
      '3 option3 (T537,T1430,T4424), 4 option4 (T1430,T4424), 5 option5 (T4424); no T2201 case',
      seq(b, 'args=1', 'ldthis.i32 +112', 'call f_147562', 'switch n=6') and
      seq(b, *[x for c, p in ports for x in ('castclass ' + c, 'push.i32 ' + p)]) and not any('T2201' in l for l in b))
check('f_1478E4 posts only through the pending Deferred: this.+8 null -> ret; else invoke(this.+8.+8, PostEvent)',
      seq(b, 'newstruct 08d17348:T15867', 'ldfld.i64 +8', 'brtrue64', 'ret', 'ldfld.i64 +8', 'ldfld.i64 +8', 'invoke args=2'))
b = body('flow.asm', 'f_147360')
check('f_147360: +104 = data; GUID -> +80; T2201 sets +117 = 1 and +100 = 0; others +100 = data +20 (833d9a19)',
      seq(b, 'stfld.ref +104', 'castclass T2201', 'stfld.n +80,16', 'ldflda +100', 'initobj', 'push 1', 'stfld.i8 +117') and
      sum('stfld.i32 +100' in l for l in b) == 5)
b = body('flow.asm', 'f_14831b')
check('Execute body f_14831B: first run registers listener and sets +118 = 1; request once (+116 = 1); returns T22700 Deferred',
      seq(b, 'call f_147360', 'ldfld.u8 +118', 'callvirt 08d17348:T4866.s27', 'push 1', 'stfld.i8 +118') and
      seq(b, 'ldfld.u8 +116', 'push 1', 'stfld.i8 +116', 'native _0x3A5FF20611E0852E', 'newstruct 08d17348:T22700'))
b = body('flow.asm', 'f_14858b')
check('stop v10 f_14858B: release +100, +118 = 0, unlisten, content off if on (same natives as the result path)',
      seq(b, 'native _0x95B2FC8B4221753B', 'push 0', 'stfld.i8 +118', 'native _0x4EF42D5028285F5F', 'push 0', 'native _0x7467DC6EF5A16C74'))
b = body('flow.asm', 'f_299ef')
check('f_299EF(listeners, guid): record = (+8 T13046).s0(guid); each (+0 list) T5378.s1(record +16 = name hash)',
      seq(b, 'enter args=3', 'ldthis.i64 +8', 'callvirt 08d17348:T13046.s0', 'ldthis.i64 +0', 'ldfld.n +0,24', 'sfld.i32 3c,+16', 'callvirt T5378.s1'))
b = body('flow.asm', 'f_124bba')
check('jump ApplyPort f_124BBA: x = instance record +16 (name hash): F704(x,7), B348(x), await next frame, D247(x,1,0)',
      seq(b, 'callvirt 08d17348:T13046.s1', 'call f_2993a', 'ldfld.n +0,24', 'sfld.i32 3c,+16', 'push 7', 'native _0xF7049FB4CE6EA969',
          'ldfld.n +0,24', 'sfld.i32 3c,+16', 'native _0xB3482A05B38622A2', 'e435bf6c:0x300', 'ldfld.n +0,24', 'sfld.i32 3c,+16',
          'push 1', 'push 0', 'native _0xD247C0815238CA93'))
b = body('flow.asm', 'f_288b7c')
check('T5043.v7 f_288B7C(this, guid 2 cells, token): 4 args', seq(b, 'enter args=4'))
b = body('big.asm', 'f_547341')
check('T26027.v4 Execute f_547341: this.+0 = node id; cmd = s7(..); Deferred -> this.+8',
      seq(b, 'enter args=7', 'ldarg.2', 'stfld.i32 +0', 'callvirt T26027.s7', 'castclass T22700', 'stfld.ref +8'))
b = body('big.asm', 'f_8d8a86')
check('executor f_8D8A86: PostEvent T15867 -> invoke(executor.+0, NodeEvent 2 cells); Deferred -> subscribe self to +8, store at +80',
      seq(b, 'castclass T15867', 'castclass T22700') and seq(b, 'ldthis.i64 +0', 'ldfld.n +4,16', 'invoke args=3') and
      seq(b, 'ldthis.i64 +80', 'callvirt T20961.s27', 'ldftn f_8d8a86'))
b = body('big.asm', 'f_6e49f6')
check('PostNodeEvent f_6E49F6: dedupe, enqueue on +168 (f_6bd59e), then invoke +8 (request tick)',
      seq(b, 'ldthis.i64 +168', 'memeq') and seq(b, 'ldthis.i64 +168', 'call f_6bd59e', 'ldthis.i64 +8', 'invoke args=3'))
b = body('big.asm', 'f_25108f')
check('f_25108F: skip if executor +32 has the node; factory -> T1558 {+0 desc, +8 behaviour, +16 components}',
      seq(b, 'ldthis.i64 +32', 'callvirt T12692.s26', 'callvirt T1737.s1', 'stind.ref +0', 'stind.ref +8', 'stind.ref +16', 'op375 T1558'))
b = body('big.asm', 'f_8d6f23')
check('executor v11 f_8D6F23: executor +32 [node] = T1558 (s18); behaviour = T1558 +8 cast T26027',
      seq(b, 'call f_25108f', 'ldthis.i64 +32', 'callvirt T12692.s18', 'ldind.i64 +8', 'castclass T26027'))
b = body('big.asm', 'f_8d68ad')
check('executor ctor f_8D68AD: +32 = new T12692 (Dictionary<int,T1558>)', seq(b, 'newstruct T12692', 'stfld.ref +32'))
b = body('big.asm', 'f_413d76')
check('binder f_413D76: +0 runner (T24109 calls), +8 / +16 executor; runner.PostNodeEvent subscribed to executor event',
      seq(b, 'stfld.ref +0', 'stfld.ref +8', 'stfld.ref +16', 'callvirt T24109.s11') and seq(b, 'ldthis.i64 +16', 'ldthis.i64 +0', 'callvirt T13534.s0'))
b = body('big.asm', 'f_9c2e89')
check('bootstrap f_9C2E89: newstruct T15749, T12027 (ctor f_8d68ad), T20563 (f_413d76) -> loc6 registered (T391.s13)',
      seq(b, 'newstruct T15749', 'newstruct T12027', 'call f_8d68ad', 'newstruct T20563', 'call f_413d76', 'stloc.6', 'ldloc.6', 'callvirt e435bf6c:T391.s13'))

# ---- table for the story chain (offline data) ----
try:
    A = json.load(open(os.path.join(SP, 'a47.json')))['#e492ee45']
    G = json.load(open(os.path.join(SP, 'wf1', 'branch', 'guidinfo.json')))
    FF = json.load(open(os.path.join(HERE, 'flowfacts.json')))
    MAXC = {'35d4c724': 0, '5ccd7730': 1, '16a2ba4b': 2, '3a48571f': 3, 'b5dacfe6': 4}
    PORT = {'completed': 0, 'option1': 0, 'option2': 1, 'option3': 2, 'option4': 3, 'option5': 4}
    print('\nstory chain: node type maxcode name(=completion id, F704/B348/D247 arg) wanted-result -> code')
    for s in FF['storyChain']['steps']:
        for n in s['nodes']:
            t = A.get(str(int(n, 16)), {}).get('#3165b05d', '?')[:8]; g = G.get(str(int(n, 16)), ['?'])
            print('  %s %s max %s name %s %s -> %s  (%s)' % (n, t, MAXC.get(t, 'n/a'), g[0], '/'.join(s['result']),
                  '/'.join(str(PORT.get(r, '?')) for r in s['result']), s['content']))
except Exception as e:
    print('table skipped:', e)
print('ALL OK' if not fails else 'FAILED: %d' % len(fails))

# passwriter_check.py - re-checks the "who writes what on a mission pass / on a jump ApplyPort" facts of
# findings/passwriter.md against the exe bytes and the script listings. stdlib only, read-only.
#   python passwriter_check.py <game exe> [<SP>]
#   SP = scratch folder root; if given, also re-derives the T3985 completion whitelist from SP/wf1/scripts/0e8e47d1.asm
#   and checks it against the jump plan annotation SP/wf1/jump/annot_A03CE927.txt.
import sys, os, re, struct

EXE = sys.argv[1]
IB = 0x140000000
raw = open(EXE, 'rb').read()
pe = struct.unpack_from('<I', raw, 0x3C)[0]
nsec = struct.unpack_from('<H', raw, pe + 6)[0]
opt = struct.unpack_from('<H', raw, pe + 20)[0]
SECS = []
for i in range(nsec):
    o = pe + 24 + opt + 40 * i
    vs, va, rs, rp = struct.unpack_from('<IIII', raw, o + 8)
    SECS.append((va, max(vs, rs), rp, rs))

def rd(rva, n):
    for va, sz, rp, rs in SECS:
        if va <= rva < va + sz:
            off = rva - va
            return raw[rp + off: rp + off + n] if off < rs else b'\0' * n
    raise ValueError(hex(rva))
u64 = lambda a: struct.unpack('<Q', rd(a, 8))[0]

# (rva, expected bytes, meaning)
INSNS = [
    (0x44643aa, 'e8c1800100', 'D247C081 handler 0x4464380: call impl 0x447c470'),
    (0x447c470, 'e97b41ebfe', '  -> jmp 0x33305f0 (pool alloc + post)'),
    (0x3330620, 'e80b000000', '  -> call 0x3330630'),
    (0x33306e4, 'e867c1ffff', '  -> call ctor 0x332c850 {+0x10 id, +0x14 byte, +0x18 int}'),
    (0x332c853, '4c8d1506f70b03', '  ctor stores vtable 0x63ebf60'),
    (0x332c870, '8b05a6cf2305', '  vtable[0] returns [0x856981c] = desc 0x8569810 +0xc'),
    (0x32f2081, '488d0d88772705', '  static init: desc 0x8569810 ...'),
    (0x32f208f, 'ba45000000', '  ... registered with type id 0x45'),
    (0x44643f3, 'e868800100', 'B3482A05 handler 0x44643d0: call impl 0x447c460'),
    (0x447c460, 'e9db3febfe', '  -> jmp 0x3330440'),
    (0x3330509, 'e8e2c2ffff', '  -> call ctor 0x332c7f0 {+0x10 id}'),
    (0x332c7f3, '4c8d05a6f60b03', '  ctor stores vtable 0x63ebea0'),
    (0x332c810, '8b0596cf2305', '  vtable[0] returns [0x85697ac] = desc 0x85697a0 +0xc'),
    (0x32f1f9f, '488d0dfa772705', '  static init: desc 0x85697a0 ...'),
    (0x32f1fad, 'ba43000000', '  ... registered with type id 0x43'),
    (0x33237f0, 'e8bb060000', 'queue drain 0x33237d0: pop'),
    (0x3323809, 'e8824b3dfe', '  -> broadcast 0x16f8390 to per-type subscribers'),
    (0x16f83c7, '8b8c07f4040000', '  subscriber table at this+0x4f0+type*16'),
    (0x10d73e6, 'e825000000', 'subscribe 0x10d73d0 -> 0x10d7410(bus, ?, type, handler)'),
    (0x57309e3, '41b843000000', 'stat class ctor 0x5730940 subscribes type 0x43 ...'),
    (0x5730a83, '4c8d05f640befd', '  ... with handler 0x3314b80'),
    (0x5730a10, '41b845000000', '  ... and type 0x45 ...'),
    (0x5730a93, '4c8d053641befd', '  ... with handler 0x3314bd0'),
    (0x57346df, '41b843000000', 'class ctor 0x5734680 also subscribes 0x43 (handler 0x59df520 = counter reset)'),
    (0x3314b96, 'ba7fa2b788', 'h43: stat key {88b7a27f, 0, msg.id}; if it exists, this+0x78 = msg.id, timer this+0x7c = 0'),
    (0x3314bed, '443b4f10', 'h45: only if this+0x78 == msg.id ...'),
    (0x3314bf7, '807f1400', '  ... and msg.byte != 0'),
    (0x3314c2e, 'bad028766c', '  key {6c7628d0, 0, id} (mission time)'),
    (0x3314c43, 'ba53f3593a', '  key {3a59f353, 0, id}'),
    (0x3314da4, 'e867fdffff', '  88b7a27f@id raised to msg.byte via 0x3314b10'),
    (0x3cd8a26, 'e8653d0000', 'F7049FB4 handler 0x3cd8a00: call 0x3cdc790(id, n)'),
    (0x3cdc790, '83fa06', '  cmp n, 6'),
    (0x3cdc793, '0f87d7f528ff', '  n > 6 -> 0x2f6bd70'),
    (0x2f6bd80, '488b15f192eb06', '  record = map [0x9e25078] lookup by id'),
    (0x2f6bd9b, 'e9b0316ffe', '  -> 0x165ef50(record, n)'),
    (0x165ef6b, 'e860000000', '  -> 0x165efd0: set flag bit n'),
    (0x165efa0, '83fa07', '  0x165efa0: n == 7 ...'),
    (0x165efa5, 'f6411080', '  ... and (record+0x10 & 0x80) == 0 -> first-time notification'),
    (0x165effe, '09d1', '  flags |= 1 << n'),
    (0x165f002, '894c8710', '  stored at record+0x10'),
    (0x28a3d19, '488d0d47f40005', 'save builder: decrypts the block name at 0x78b3167 ("Discovery") ...'),
    (0x28a3d46, '488d0de36da503', '  ... and builds its handler with vtable 0x62fab30'),
    (0x2890420, 'e9ebaf6d00', 'Discovery handler slot 2 -> jmp 0x2f6b410'),
    (0x2f6b410, 'e90b000000', '  -> jmp 0x2f6b420'),
    (0x2f6b445, '4c8b352c9ceb06', '  0x2f6b420 walks map [0x9e25078]'),
]
SLOTS = [(0x63ebf60, 0, 0x332c870), (0x63ebea0, 0, 0x332c810), (0x62fab30, 2, 0x2890420)]

bad = 0
for a, hx, what in INSNS:
    got = rd(a, len(hx) // 2).hex()
    ok = got == hx
    bad += not ok
    print('%s %08x %-16s %s' % ('ok ' if ok else 'BAD', a, got, what))
for v, i, want in SLOTS:
    got = u64(v + 8 * i) - IB
    ok = got == want
    bad += not ok
    print('%s vtable %08x slot %d = %08x (want %08x)' % ('ok ' if ok else 'BAD', v, i, got, want))

if len(sys.argv) > 2:
    SP = sys.argv[2]
    lst = open(os.path.join(SP, 'wf1', 'scripts', '0e8e47d1.asm'), encoding='utf-8', errors='replace').read().splitlines()
    s = next(i for i, l in enumerate(lst) if l.startswith('=== f_109e09 '))
    e = next(i for i in range(s + 1, len(lst)) if lst[i].startswith('=== f_'))
    body = lst[s:e]
    W = set()
    for i, l in enumerate(body):
        if 'beq L_10aa45' in l or ('bne L_10aa49' in l and i > len(body) - 12):  # last compare falls through to 'true'
            W.add(int(re.search(r'\((0x[0-9a-f]+)\)', body[i - 1]).group(1), 16))
    print('T3985.v5 whitelist (0e8e47d1 f_109e09):', len(W), 'ids')
    assert 0x03da4607 in W and 0x2d7d2164 in W and 0x5cb7db5c in W, 'Gone Fishing / Lab Fees / Gear Up missing'
    n = m = 0
    for l in open(os.path.join(SP, 'wf1', 'jump', 'annot_A03CE927.txt'), encoding='utf-8'):
        mm = re.search(r'(owner|member|auto)\s+([0-9A-F]{8})\s+\w{8}\s+\w+\s+(storymission|contactmission|charactermission|flowtask):([0-9a-f]{8})', l)
        if mm:
            n += 1; m += int(mm.group(4), 16) in W
            if int(mm.group(4), 16) not in W: print('   not whitelisted:', mm.group(2), mm.group(4))
    print('jump to A03CE927: %d mission-kind content nodes played, %d in the whitelist' % (n, m))
print('FAILED' if bad else 'all byte checks ok')

# ticker_check.py - re-check the "who ticks the jump job" chain (findings/ticker.md) against the exe and listings.
# Static only (reads the exe and the .asm listings; runs nothing). stdlib only.
# Run: python ticker_check.py SP   (SP = scratch folder with re-vm/big.asm, wf1/jumpruntime/e435.asm, wf1/scripts/17ca1d94.asm)
import struct, sys, os

EXE = r'H:/GTA6/GTA6.Xbox.v1.0.2.1/game_scarlett_master.exe'
SP = sys.argv[1]
raw = open(EXE, 'rb').read()
pe = struct.unpack_from('<I', raw, 0x3C)[0]
nsec = struct.unpack_from('<H', raw, pe + 6)[0]
opt = struct.unpack_from('<H', raw, pe + 20)[0]
secs = []
for i in range(nsec):
    o = pe + 24 + opt + 40 * i
    vs, va, rs, rp = struct.unpack_from('<IIII', raw, o + 8)
    secs.append((va, max(vs, rs), rp, rs))

def rd(rva, n):
    for va, sz, rp, rs in secs:
        if va <= rva < va + sz:
            return raw[rp + rva - va: rp + rva - va + n]
    raise ValueError(hex(rva))

def rel(a, ilen, dpos):  # target of a rel32 / rip-relative operand
    return a + ilen + struct.unpack('<i', rd(a + dpos, 4))[0]

def joaat(s):
    h = 0
    for c in s.encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff

ok = True
def chk(name, cond):
    global ok
    ok &= bool(cond); print(('OK  ' if cond else 'FAIL') + ' ' + name)

# 1. exe binds e435bf6c:T2182 (hash fc074b84560100a3) by method-name hash; names are joaat of IUpdatable members
chk('T2182 type hash at 0x29ce582', struct.unpack('<Q', rd(0x29ce582, 8))[0] == 0xfc074b84560100a3)
for a, nm in [(0x29ce5c4, 'get_RequiresUpdate'), (0x29ce5e2, 'add_RequiresUpdateChanged'),
              (0x29ce600, 'remove_RequiresUpdateChanged')]:
    chk('mov edx,joaat(%s) at %x' % (nm, a), rd(a, 1) == b'\xba' and struct.unpack('<I', rd(a + 1, 4))[0] == joaat(nm))
chk('4th T2182 method name 0x6db1409b at 0x29ce59f (name not cracked)', struct.unpack('<I', rd(0x29ce5a0, 4))[0] == 0x6db1409b)
chk('host interface method "Update" bound to native 0x1fbad90 (name 0x225219eb at 0x29cea42)',
    struct.unpack('<I', rd(0x29cea43, 4))[0] == joaat('Update') and rel(0x29cea85, 7, 3) == 0x1fbad90)
chk('T388 method "OnUpdate" (0x29ce4e8)', struct.unpack('<I', rd(0x29ce4e9, 4))[0] == joaat('OnUpdate'))
# 2. call chain (rel32 targets)
for a, ln, t, what in [
    (0x29cc259, 5, 0x29ce220, 'native _0x584E70EE794A16F5 handler -> host create'),
    (0x29ce2ca, 5, 0x29ced60, 'host create -> host ctor'),
    (0x29cf4d4, 5, 0x29cf910, 'host ctor loop -> register one service object'),
    (0x29cfca8, 5, 0x193b8d0, 'register -> store Update method / RequiresUpdate / subscribe'),
    (0x29ed2a5, 5, 0x44f550, 'per-frame host iterator -> host tick gate'),
    (0x44f585, 5, 0x44f5a0, 'gate -> host tick(mode 1)'),
    (0x44f60c, 5, 0x29d0dc0, 'mode 1 -> updatable groups'),
    (0x29d0e1a, 5, 0x53171d0, 'RequiresUpdate entry -> invoke kind 2'),
    (0x5317225, 5, 0x53172b0, 'enabled host -> mark slot pending'),
    (0x29ed597, 5, 0x29e5a80, 'slot task -> drain'),
    (0x29e5bb8, 5, 0x66080, 'drain -> enter owner script thread scope'),
    (0x29e5c0f, 5, 0x29d0f30, 'drain kind 2 -> call Update')]:
    chk('%s (%x -> %x)' % (what, a, t), rd(a, 1) in (b'\xe8', b'\xe9') and rel(a, ln, 1) == t)
chk('per-frame iterator 0x29ed110 registered as task callback (lea at 0x29ebaac)', rel(0x29ebaac, 7, 3) == 0x29ed110)
chk('400 slot tasks with callback 0x29ed500 (lea at 0x29ebd7e)', rel(0x29ebd7e, 7, 3) == 0x29ed500)
chk('cmp byte [rdi+0x45],1 at 0x29d0e04 (RequiresUpdate flag)', rd(0x29d0e04, 4) == bytes.fromhex('807f4501'))
chk('RequiresUpdateChanged callback writes entry+0x45 (0x29cf69a)', rd(0x29cf69a, 3) == bytes.fromhex('885845'))
chk('gate: test byte [thread+0x39e], bl (0x44f56f)', rd(0x44f56f, 6) == bytes.fromhex('84989e030000'))
chk('SET_THIS_SCRIPT_CAN_BE_PAUSED writes thread+0x39e (0x3eb948c)', rd(0x3eb948c, 6) == bytes.fromhex('88989e030000'))
chk('SetEnabled writes host obj+0x58 (0x29d0d75 setne [rax+0x58])', rd(0x29d0d75, 4) == bytes.fromhex('0f954058'))

# 3. script side
def grep(path, *needles):
    want = list(needles); found = set()
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            for n in want:
                if n in line: found.add(n)
    return [n for n in want if n not in found]
E = os.path.join(SP, 'wf1/jumpruntime/e435.asm'); B = os.path.join(SP, 're-vm/big.asm')
F = os.path.join(SP, 'wf1/scripts/17ca1d94.asm')
miss = grep(E, ' e7693  stfld.i8 +18', ' e76c4  invoke args=2 rets=0', ' 8c02f  ldfld.u8 +18', ' 8c072  stfld.i8 +14',
            ' 107ab5  ldfld.u8 +14', ' 107ace  native _0x584E70EE794A16F5 (3->1)', ' 108b68  ldfld.u8 +14',
            ' 108b73  callvirt 48391b87:T3779.s1 argc=2', ' e7831  callvirt 48391b87:T3779.s0 argc=2',
            ' 8bdb9  stfld.i8 +18')
chk('e435: builder+18=1, Build copies +18 -> config+14, main loop creates host and enables it ' + str(miss), not miss)
miss = grep(B, ' 9c32a9  callvirt e435bf6c:T391.s13 argc=2', ' 82c773  stfld.i8 +0', ' 82c78c  invoke args=3 rets=0',
            ' 628ecd  call e435bf6c:f_92e13', ' 31c75c  stfld.ref +0', ' 413e1e  callvirt T24109.s2 argc=2',
            ' 8d7e19  call e435bf6c:f_dff76', ' 950e6b  callvirt T12904.s0 argc=2')
chk('08d17348: applier added to service list, sets RequiresUpdate, Update -> job; Initialize replaces ctx; executor teardown ' + str(miss), not miss)
miss = grep(F, ' 22ad4f  callvirt 08d17348:T4866.s20 argc=3', ' 1000e7  ldfld.i64 +24', ' 10005e  ldfld.i64 +16')
chk('17ca1d94: content deactivate (listener map only), SetContext refills +32/+40 from ctx ' + str(miss), not miss)
print('ALL OK' if ok else 'SOME CHECKS FAILED')

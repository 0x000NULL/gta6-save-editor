# jumpruntime_check.py - re-checks the code facts behind findings/jumpruntime.md (built-in flow jump, runtime side).
# Reads the game exe (read-only, stdlib PE parsing, no disassembler) and greps the script listings in SP/re-vm.
# Usage: python jumpruntime_check.py [SP]     (SP = scratch folder holding re-vm/big.asm, re-vm/flow.asm)
# Prints one line per check, then "ALL OK" or the failures. stdlib only.
import os, struct, sys

EXE = r'H:\GTA6\GTA6.Xbox.v1.0.2.1\game_scarlett_master.exe'
SP = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('SP', '.')

def load_pe(path):
    f = open(path, 'rb')
    hdr = f.read(0x1000)
    pe = struct.unpack_from('<I', hdr, 0x3c)[0]
    nsec = struct.unpack_from('<H', hdr, pe + 6)[0]
    opt = struct.unpack_from('<H', hdr, pe + 20)[0]
    secs = []
    for i in range(nsec):
        o = pe + 24 + opt + 40 * i
        vs, va, rs, rp = struct.unpack_from('<IIII', hdr, o + 8)
        secs.append((va, max(vs, rs), rp, rs))
    def rd(rva, n):
        for va, vs, rp, rs in secs:
            if va <= rva < va + vs:
                f.seek(rp + rva - va); return f.read(n)
        raise ValueError(hex(rva))
    return rd

rd = load_pe(EXE)
fails = []
def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok: fails.append(name)

def rel32(at):  # target of a call/jcc whose rel32 ends at 'at'
    return at + struct.unpack('<i', rd(at - 4, 4))[0]

# (a) CancellationToken = builtin type 59: record 0xABC3CB0 + 59*0x88 = 0xABC5C08, registered with name hash a00ae351
check('CancellationToken registered at 0x3DEF36C (mov r8d,0xa00ae351)', rd(0x3def36c, 6) == bytes.fromhex('41b851e30aa0'))
check('... record operand = 0xABC5C08 = table + 59*0x88', 0x3def377 + 7 + struct.unpack('<i', rd(0x3def37a, 4))[0] == 0xABC3CB0 + 59 * 0x88)
check('m0 name joaat(get_IsCancellationRequested)=65526783 at 0x5DBBDCA', rd(0x5dbbdca, 5) == bytes.fromhex('ba83675265'))
check('m0 impl = 0x3DF4B10 (lea rax at 0x5DBBDBC)', 0x5dbbdbc + 7 + struct.unpack('<i', rd(0x5dbbdbf, 4))[0] == 0x3df4b10)
check('0x3DF4B10: token cell 0 -> je (returns false)', rd(0x3df4b10, 14) == bytes.fromhex('488b01488b00488b004885c07477'))
check('m1 name joaat(get_None)=3c453205, impl 0x3DF4400 returns 0', rd(0x5dbbe13, 5) == bytes.fromhex('ba0532453c')
      and 0x5dbbe05 + 7 + struct.unpack('<i', rd(0x5dbbe08, 4))[0] == 0x3df4400
      and rd(0x3df4400, 12) == bytes.fromhex('488b410848c70000000000c3'))
# (b) Task.IsCompleted (builtin[46].m0) = status byte +0x12 in 5..7
check('Task.m0 impl 0x3DF4D90 tests byte [task+0x12]-5 < 3', rd(0x3df4d90, 26) == bytes.fromhex('488b01488b490831d2488b008a401204fb3c030f92c2488911c3'))
check('await registration reads current script thread gs:[0x58]->[+0x1478] (0x1074ED5)', rd(0x1074ed5, 7) == bytes.fromhex('4c8bb078140000'))
check('completion queues to owner thread: call 0x2098FB0 at 0xDD2E65', rel32(0xdd2e65 + 5) == 0x2098fb0)
check('thread update 0x3DE1000 drains ready queue 0x3DEB730 twice', rel32(0x3de10cb + 5) == 0x3deb730 and rel32(0x3de1189 + 5) == 0x3deb730)
check('metadata ready flag G_9E25738 tested at 0x2B31580', rd(0x2b31580, 3) == bytes.fromhex('48833d') and 0x2b31580 + 8 + struct.unpack('<i', rd(0x2b31583, 4))[0] == 0x9e25738)
check('G_9E25738 set by 0x2B31990 (store at 0x2B319B2)', 0x2b319b2 + 7 + struct.unpack('<i', rd(0x2b319b5, 4))[0] == 0x9e25738)
# (c) allocation: case 151 -> js override path, then call 0x7CD470; case 153 -> call 0x12D1D40
check('case 151: js 0x3DE9936 if [rec+0x6c]<0, then call 0x7CD470', rel32(0x3de410f + 6) == 0x3de9936 and rel32(0x3de4120 + 5) == 0x7cd470)
check('case 153: js 0x3DE9899 if [rec+0x6c]<0, then call 0x12D1D40', rel32(0x3de6fa0 + 6) == 0x3de9899 and rel32(0x3de6fab + 5) == 0x12d1d40)

# listings (script side)
def body(listing, fn):
    p = os.path.join(SP, 're-vm', listing); out = []; on = False
    for l in open(p, encoding='utf-8', errors='replace'):
        if l.startswith('=== '):
            if on: break
            on = l.split()[1] == fn
        elif on: out.append(l.strip())
    return out
b = body('big.asm', 'f_6a3e7d')
check('solver f_6a3e7d yields every 8500 iterations on e435bf6c static 0x300',
      any('push.i32 8500' in l for l in b) and any('e435bf6c:0x300' in l for l in b))
b = body('flow.asm', 'f_124bba')
i = [k for k, l in enumerate(b) if 'e435bf6c:0x300' in l]; j = [k for k, l in enumerate(b) if '_0xD247C0815238CA93' in l]
check('content ApplyPort f_124bba awaits next-frame TCS before _0xD247C0815238CA93', bool(i) and bool(j) and i[0] < j[0])
b = body('big.asm', 'f_bbe4e')
check('StopFlow api T3830.v14: runner.s22 + api+72=0 only (does not touch api+48 ctx)',
      any('T24109.s22' in l for l in b) and not any('+48' in l for l in b))
b = body('big.asm', 'f_7eb161')
check('plan handler: returns 255 while progress count > 0 (0x7EB221..0x7EB241), loops after queueing (0x7EB331)',
      any(l.startswith('7eb23e') and 'push 255' in l for l in b) and any(l.startswith('7eb331') and 'L_7eb164' in l for l in b))
print('ALL OK' if not fails else 'FAILED: %d' % len(fails))

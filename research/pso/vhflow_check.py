# vhflow_check.py - checks, from the script program files, the script code offsets and type facts that ViceHook's
# flow.cpp calls or relies on ("flow ctl / stop / start / jump / post / guid / pass"). Read-only, stdlib +
# SP/re-vm (vm.py, vmdis.py).
#
#   python -I vhflow_check.py [SP] [FLOW_CPP]   SP = scratch folder folder (default: env SP); FLOW_CPP = ViceHook's
#                                               src/flow.cpp, to check its content tables against the offline data
#
# Each function: the instruction at the offset is an ENTER with the expected argument count, the offset is the
# expected vtable slot of its type (or a direct call target), and its first return op gives the expected cells.
# Prints one line per check and ALL OK / FAILED n at the end (exit code 1 on failure).
import sys, os, json, struct

SP = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('SP', '')
RV = os.path.join(SP, 're-vm')
sys.path.insert(0, RV)
import vmdis  # noqa: E402  (also brings vm.Program)

ENTER = {131: lambda b: b[0] >> 4, 132: lambda b: b[0] >> 4, 398: lambda b: b[0]}  # args, as vmdis.py prints them
RETS = {144: 0, 145: 1}  # ret, ret1 (146 retn n is reported as n)
BASE = 0x50000000        # file base of every program image: a record's +0x50 points here = its own program

# (program, code offset, argc, result cells, how it is reached: (type, vtable slot) or 'call', what)
FUNCS = [
    ('08d17348', 0x38B381, 1, 0, (17881, 4), 'StartFlow'),
    ('08d17348', 0x38B3B8, 1, 0, (17881, 5), 'StopFlow'),
    ('08d17348', 0x38B3ED, 1, 1, (17881, 6), 'IsRunning'),
    ('08d17348', 0x7BC90E, 5, 1, (17881, 12), 'Jump(controller, set, flags, token, restart) -> Task'),
    ('08d17348', 0x6E49F6, 3, 0, (15749, 30), 'PostNodeEvent(runner, NodeEvent 2 cells)'),
    ('b6cb0ceb', 0x1EFC10, 2, 1, (8699, 13), 'set Add(set, id) -> bool'),
    ('b6cb0ceb', 0x3426C, 0, 1, 'call', 'EqualityComparer<int> factory'),
    ('17ca1d94', 0x14823C, 3, 0, 'call', 'content result handler f_14823C(behaviour, T10152 2 cells)'),
]
# (program, type index, identity hash or None, what): records flow.cpp checks at run time
TYPES = [
    ('08d17348', 15749, 0x8976664462BD8B56, 'runner'),
    ('08d17348', 19552, None, 'FlowContext'),
    ('08d17348', 14843, None, 'definition provider'),
    ('08d17348', 17881, 0x9CB094D4CC81587D, 'flow controller'),
    ('08d17348', 3830, None, 'flow API'),
    ('17ca1d94', 3869, None, 'story state store'),
    ('b6cb0ceb', 8699, 0xCA428A12394DDACC, 'target set'),
    ('08d17348', 20563, 0xB4140AC34B09028B, 'binder (runner, executor)'),
    ('08d17348', 12027, 0x69E1F4D958930CA6, 'behaviour executor'),
    ('08d17348', 15850, 0x8A50D18E210DF3D1, 'node descriptor'),
    ('08d17348', 22700, 0xC6147CC46CF8C868, 'Deferred'),
    ('08d17348', 3813, None, 'jump applier'),
    ('08d17348', 7817, None, 'content instance service'),
    ('08d17348', 11823, None, 'content store'),
    ('17ca1d94', 4883, 0xC9B96DA99E566EC4, 'content behaviour'),
    ('17ca1d94', 1316, 0x35D4C7240A9E5AAC, 'content data 35d4c724'),
    ('17ca1d94', 2293, 0x5CCD7730774944E5, 'content data 5ccd7730'),
    ('17ca1d94', 537, 0x16A2BA4BA3D0C830, 'content data 16a2ba4b'),
    ('17ca1d94', 1430, 0x3A48571F839379A0, 'content data 3a48571f'),
    ('17ca1d94', 4424, 0xB5DACFE62A7D6EA8, 'content data b5dacfe6'),
]
# (listing, function, header part, op sequence, what): the object fields flow.cpp reads (VM +X = object +8+X)
FIELDS = [
    ('big.asm', 'f_628e2a', 'T3813.v7', ['ldthis.i64 +32', 'ldfld.u8 +0', 'stfld.i8 +0'],
     'applier Update: job VM +32, RequiresUpdate VM +0'),
    ('big.asm', 'f_666138', 'T7817.v7', ['ldfld.u8 +60', 'ldthis.i64 +16', 'callvirt T198.s5', 'ldthis.i64 +24',
                                         'decfld +16', 'decfld +56', 'incfld +56', 'ldthis.i32 +56', 'ldthis.i64 +24',
                                         'ldfld.i32 +16'],
     'content service pump: disposed +60, store +16, queue +24 (count +16), in flight +56'),
    ('big.asm', 'f_665d29', 'T7817.v9', ['call f_60e95a', 'stfld.i8 +0'], 'content service: queue, then dirty VM +0'),
    ('big.asm', 'f_247f28', 'T11823.v9', ['ldfld.u8 +28'], 'content store loaded byte VM +28'),
    ('big.asm', 'f_547341', '', ['stfld.i32 +0'], 'behaviour Execute: node id VM +0'),
    ('flow.asm', 'f_14823c', '', ['enter args=3', 'ldthis.i32 +112', 'ldarga 1', 'ldind.i32 +0', 'stfld.i32 +112',
                                  'call f_1478e4', 'ldthis.i64 +72', 'call f_299ef'],
     'result handler: result VM +112, code = first i32 of the event, listeners VM +72'),
    ('flow.asm', 'f_1478e4', '', ['ldfld.i64 +8', 'invoke'], 'port post through the Deferred VM +8 delegate'),
    ('flow.asm', 'f_147360', '', ['stfld.ref +104', 'stfld.n +80,16'], 'node data VM +104, GUID VM +80 (16 bytes)'),
    ('flow.asm', 'f_14831b', '', ['stfld.i8 +118'], 'listening byte VM +118'),
]

fails = 0


def check(ok, what):
    global fails
    print(('ok    ' if ok else 'FAIL  ') + what)
    fails += not ok


def vtable(P, t):  # [(lo, hi)]: hi 0 = code offset lo in this program (re-vm/NOTES.md, type record +0x58)
    r = P.type_rec(t)
    o, cnt = P.p2o(r[11]), (r[15] >> 48) & 0xffff
    return [struct.unpack_from('<II', P.d, o + 8 * k) for k in range(cnt)]


calls = json.load(open(os.path.join(RV, 'calltargets.json')))
for prog, off, argc, retc, reach, what in FUNCS:
    P = vmdis.prog(prog)
    c, n, ops = P.decode(off)
    got = ENTER[c](ops) if c in ENTER else None
    first_ret = next(((cc, o) for o, cc, nn, oo in P.walk(off, min(P.codesize, off + 0x4000)) if cc in (144, 145, 146)), None)
    cells = None if first_ret is None else RETS.get(first_ret[0], None)
    if first_ret and first_ret[0] == 146:
        cells = P.decode(first_ret[1])[2][0]
    if reach == 'call':
        reached = off in calls.get('0x%x' % int(prog, 16), [])
        how = 'a direct call target'
    else:
        t, slot = reach
        vt = vtable(P, t)
        reached = slot < len(vt) and vt[slot] == (off, 0)
        how = 'T%d vtable v%d' % (t, slot)
    check(got == argc and reached and cells == retc,
          '%s 0x%X %s: enter args=%s (want %d), %s: %s, returns %s cells (want %d)'
          % (prog, off, what, got, argc, how, reached, cells, retc))

for prog, t, h, what in TYPES:
    P = vmdis.prog(prog)
    r = P.type_rec(t)
    o = P.types + 0x88 * t
    idx, prog_ptr, f6c = P.u32(o + 0x1C), P.u64(o + 0x50), P.i32(o + 0x6C)
    check(idx == t and prog_ptr == BASE and (h is None or r[2] == h) and f6c >= 0,
          '%s T%d %s: hash %016x, index +0x1C %d, +0x50 0x%x (own program), +0x6C %d (>= 0)'
          % (prog, t, what, r[2], idx, prog_ptr, f6c))

L = vmdis.prog('08d17348')
check(any(i['hash'] == 0xB6CB0CEB for i in L.imports), '08d17348 imports b6cb0ceb (flow.cpp takes it from there)')
for prog, t in (('08d17348', 14198), ('08d17348', 29234)):
    P = vmdis.prog(prog)
    check(P.u32(P.types + 0x88 * t + 0x34) == 0x8000004A, '%s T%d generic definition 0x8000004A (Dictionary`2)' % (prog, t))

bodies = {}
for listing in sorted({x[0] for x in FIELDS}):  # one streaming pass per listing (big.asm is 72 MB)
    want, on = {x[1] for x in FIELDS if x[0] == listing}, None
    for line in open(os.path.join(RV, listing), encoding='utf-8', errors='replace'):
        if line.startswith('=== '):
            on = line.split()[1] if line.split()[1] in want else None
            if on:
                bodies[on] = [line.strip()]
        elif on and line.strip():
            bodies[on].append(line.strip())


def seq(b, parts):  # the parts appear in this order, each in some later line
    i = 0
    for p in parts:
        while i < len(b) and p not in b[i]:
            i += 1
        if i == len(b):
            return False
        i += 1
    return True


for listing, fn, head, parts, what in FIELDS:
    b = bodies.get(fn, [])
    check(bool(b) and head in b[0] and seq(b[1:], parts), '%s %s %s: %s' % (listing, fn, head, what))
check(L.u32(L.types + 0x88 * 12692 + 0x34) == 0x8000004A,
      "08d17348 T12692 generic definition 0x8000004A (the executor's node -> behaviour Dictionary`2)")
S = vmdis.prog('5b5eeffe')
check({0x17CA1D94, 0x0E8E47D1} <= {i['hash'] for i in S.imports},
      'story000 5b5eeffe imports 17ca1d94 and 0e8e47d1 (flow.cpp storyThread)')

if len(sys.argv) > 2:  # flow.cpp's tables against the content database data (guidinfo.json) and the type records
    import re
    src = open(sys.argv[2], encoding='utf-8').read()
    names = re.search(r'uint32_t contentName\(.*?\};', src, re.S).group(0)
    table = {int(a, 16): int(b, 16) for a, b in re.findall(r'\{0x([0-9A-F]{8}), 0x([0-9A-F]{8})\}', names)}
    G = json.load(open(os.path.join(SP, 'wf1', 'branch', 'guidinfo.json')))
    FF = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flowfacts.json')))
    chain = {int(n, 16) for st in FF['storyChain']['steps'] for n in st['nodes']}
    bad = [hex(n) for n, c in table.items() if int(G.get(str(n), ['0'])[0], 16) != c]
    check(len(table) >= 19 and not bad and chain <= set(table),   # 19 chain nodes + mtl_wake A03CE927 since 2026-12-02
          'flow.cpp contentName: %d nodes, each = its guidinfo.json content name, covers the %d story-chain nodes %s'
          % (len(table), len(chain), bad or ''))
    types = re.search(r'kContentTypes\[\] = \{(.*?)\};', src, re.S).group(1)
    MAXC = {0x35D4C724: 0, 0x5CCD7730: 1, 0x16A2BA4B: 2, 0x3A48571F: 3, 0xB5DACFE6: 4}  # resultcall.md 3
    P = vmdis.prog('17ca1d94')
    found = re.findall(r'\{(\d+), 0x([0-9A-F]{8}), (\d)\}', types)
    check(len(found) == 5, 'flow.cpp kContentTypes has the 5 content types that take a result')
    for t, node, mx in found:
        check(P.type_rec(int(t))[2] >> 32 == int(node, 16) and MAXC[int(node, 16)] == int(mx),
              'flow.cpp kContentTypes: 17ca1d94 T%s is data class %s, codes 0..%s' % (t, node, mx))
else:
    print('(flow.cpp tables not checked: pass its path as the second argument)')

print('ALL OK' if not fails else 'FAILED %d' % fails)
sys.exit(1 if fails else 0)

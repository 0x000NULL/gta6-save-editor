import json, sys
S = json.load(open('schema-run.json')); N = json.load(open('names-all.json')); B = json.load(open('blockstruct.json'))
addr = {s[0]['addr']: k for k, s in S.items()}
TY = {0:'bool',1:'s8',2:'u8',3:'s16',4:'u16',5:'s32',6:'u32',7:'f32',11:'str',12:'struct',13:'array',14:'enum',15:'bitset',16:'map',20:'vec3',21:'t21',31:'hash31',32:'hash32',39:'guid',40:'t40'}
nm = lambda h: N.get(h, '#' + h)
def allm(sn):
    s = S[sn][0]; bp = int.from_bytes(bytes.fromhex(s['hdr'][16:32]), 'little')
    return (allm(addr[hex(bp)]) if bp and hex(bp) in addr else []) + s['members']
def desc(m):
    t = TY.get(m['type'], m['type'])
    if m['type'] == 12: return f"struct {m.get('struct')}" + (' (poly)' if m['sub'] == 3 else '')
    if m['type'] == 13: return f"array/{m['sub']} of " + (desc(m['elem']) if 'elem' in m else '?')
    return f'{t}/{m["sub"]}'
def pr(sn, ind, seen):
    if sn in seen: print('  ' * ind + '(recursive)'); return
    seen = seen | {sn}
    for m in allm(sn):
        print('  ' * ind + f"{nm(m['hash'])}: {desc(m)}")
        e = m.get('elem', m)
        if e.get('struct'): pr(e['struct'], ind + 1, seen)
for bh in sys.argv[1:]:
    h = next(k for k, v in N.items() if v == bh) if not all(c in '0123456789abcdef' for c in bh) else bh
    sn = B[h]; sn = sn if isinstance(sn, str) else sn[0]
    print('=====', nm(h), sn, hex(S[sn][0]['size'])); pr(sn, 1, set())

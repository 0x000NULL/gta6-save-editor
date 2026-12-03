# content_behav.py - for a flow node data type (u64 type hash prefix, or T<idx> of program 17ca1d94):
#   1. the property -> field map, read from the type's loader (reader.Get*(joaat(prop)) followed by stfld +off)
#   2. the behaviour class(es) that handle it (generic wrappers cast to the data type; shared behaviours cast to
#      an interface the data type implements) and their own virtual methods
#   3. an annotated disassembly of those methods plus every function they call / take the address of in 17ca1d94
#      (port hashes, property names and other known joaat constants are named in trailing comments)
# Run:
#   python content_behav.py <SP> 599aa6bd [more types] [--depth 3] [--out file]
# <SP> = scratch folder folder holding re-vm/ (vm.py, vmdis.py, xrefs.pkl, typehash.json).
# stdlib only. Names come from content_names.json next to this file (optional).
import sys, os, json, struct, pickle, bisect, re

SP = sys.argv[1]
sys.path.insert(0, os.path.join(SP, 're-vm'))
from vmdis import prog, func_starts, vt_names, Fmt, disfunc
H = 0x17ca1d94


def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; h = (h + (h << 15)) & 0xffffffff
    return h


HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = {}
nf = os.path.join(HERE, 'content_names.json')
if os.path.exists(nf):
    NAMES = {int(k, 16): v for k, v in json.load(open(nf)).items()}
for w in ('pass fail completed activated unlocked continue read received option1 option2 option3 option4 option5 '
          'low medium high critical chain contentcomplete').split():
    NAMES.setdefault(joaat(w), w)

P = prog('17ca1d94')
FS = func_starts(P)
VN = vt_names(P)
FM = Fmt(P)
TH = json.load(open(os.path.join(SP, 're-vm', 'typehash.json')))
_DB = None


def db():
    global _DB
    if _DB is None: _DB = pickle.load(open(os.path.join(SP, 're-vm', 'xrefs.pkl'), 'rb'))
    return _DB


def fend(o):
    j = bisect.bisect_right(FS, o)
    return FS[j] if j < len(FS) else P.codesize


def fstart(o):
    return FS[bisect.bisect_right(FS, o) - 1]


def trec(i):
    r = P.type_rec(i); o = P.types + 0x88 * i
    vt = r[11]; cnt = (r[15] >> 48) & 0xffff
    ents = [struct.unpack_from('<II', P.d, P.p2o(vt) + 8 * k) for k in range(cnt)] if vt else []
    im = r[12]; icnt = r[16] & 0xffff
    ifs = [struct.unpack_from('<II', P.d, P.p2o(im) + 8 * k) for k in range(icnt)] if im else []
    return dict(idx=i, hash=r[2], base=P.u32(o + 0x20), vt=ents, ifs=ifs)


def resolve(arg):
    if arg[0] in 'Tt' and arg[1:].isdigit(): return int(arg[1:])
    for h, v in TH.items():
        if h.startswith(arg.lower()):
            for pr, idx in v:
                if pr == H: return idx
    raise SystemExit('type not found in 17ca1d94: ' + arg)


GETTER = {0: 'int', 2: 'hash', 5: 'bool'}


def fields(T):
    """Scan the type's own code methods for reader.Get*(prop) -> stfld. Returns [[prop, getter slot, store op, off]]."""
    t = trec(T)
    out = []
    for lo, hi in t['vt']:
        if hi != 0: continue
        cur = None
        for o, c, n, ops in P.walk(lo, fend(lo)):
            if c is None: continue
            txt = FM.fmt(o, c, n, ops)
            m = re.match(r'push\.i32 (-?\d+)', txt)
            if m: cur = int(m.group(1)) & 0xffffffff; continue
            m = re.match(r'callvirt e435bf6c:T1542\.s(\d+)', txt)
            if m and cur is not None: out.append([cur, int(m.group(1)), None, None]); cur = None; continue
            m = re.match(r'stfld\.(\w+) \+(\d+)', txt)
            if m and out and out[-1][2] is None: out[-1][2] = m.group(1); out[-1][3] = int(m.group(2))
        if out: break
    return out


def behaviours(T):
    """Classes whose methods cast to data type T, or to an interface (of 17ca1d94) that T implements."""
    res = {}
    keys = [('cast', H, T)]
    for tok, slot in trec(T)['ifs']:
        if tok < P.ntypes: keys.append(('cast', H, tok))
    for k in keys:
        for h, o in db().get(k, []):
            if h != H: continue
            f = fstart(o)
            for lab in VN.get(f, []):
                cls = int(lab[1:].split('.')[0])
                res.setdefault(cls, set()).add((k[2], f))
    return res


def own_methods(cls):
    t = trec(cls)
    base = t['base']
    bvt = trec(base)['vt'] if base < P.ntypes else []
    out = []
    for k, (lo, hi) in enumerate(t['vt']):
        if hi != 0: continue
        if k < len(bvt) and bvt[k] == (lo, hi): continue
        out.append((k, lo))
    return out


def closure(starts, depth):
    seen = {}
    todo = [(s, 0) for s in starts]
    while todo:
        f, d = todo.pop()
        if f in seen and seen[f] <= d: continue
        seen[f] = d
        if d >= depth: continue
        for o, c, n, ops in P.walk(f, fend(f)):
            if c in (133, 134, 126) and ops[0] == 0:
                t = struct.unpack_from('<I' if c != 134 else '<H', ops, 1)[0]
                if t < P.codesize: todo.append((fstart(t), d + 1))
    return sorted(seen)


def annotate(line):
    m = re.search(r'push\.i32 (-?\d+)', line)
    if m:
        v = int(m.group(1)) & 0xffffffff
        if v in NAMES: return line + '        ; ' + NAMES[v] + ' %08x' % v
        if v > 0xffff: return line + '        ; %08x' % v
    return line


def main():
    argv = sys.argv[2:]
    depth, out, args = 3, sys.stdout, []
    i = 0
    while i < len(argv):
        if argv[i] == '--depth': depth = int(argv[i + 1]); i += 2
        elif argv[i] == '--out': out = open(argv[i + 1], 'w'); i += 2
        else: args.append(argv[i]); i += 1
    for a in args:
        T = resolve(a); t = trec(T)
        print(f'##### data type T{T} hash {t["hash"]:016x}', file=out)
        for prop, slot, st, off in fields(T):
            print(f'  field +{off} ({st}) <- {GETTER.get(slot, "s%d" % slot)} {prop:08x} {NAMES.get(prop, "?")}', file=out)
        starts = []
        for cls, hits in sorted(behaviours(T).items()):
            tt = trec(cls)
            concrete = all(hi != 0xffffffff for lo, hi in tt['vt'])
            om = own_methods(cls)
            print(f'  behaviour class T{cls} base tok {tt["base"]} concrete={concrete} casts in '
                  f'{sorted("f_%x" % f for _, f in hits)}', file=out)
            print('     own virtual methods: ' + ', '.join(f'v{k}=f_{lo:x}' for k, lo in om), file=out)
            starts += [lo for k, lo in om]
        for f in closure(starts, depth):
            print(f'\n=== f_{f:x} {",".join(VN.get(f, []))}', file=out)
            disfunc(P, f, fend(f), FM, out=lambda s: print(annotate(s), file=out))


if __name__ == '__main__':
    main()

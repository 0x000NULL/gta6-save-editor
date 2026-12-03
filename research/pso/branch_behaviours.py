# Flow node type -> behaviour class table, recovered offline from the script programs.
#
# How the game does it (see findings/branch.md): story000 (program 5b5eeffe) function f_3eccf builds a
# registry builder (08d17348:T4932) and registers every node data type with two factories:
#   builder+0  : type hash (u64) -> data factory   (creates the node data object)   } "node" registrations
#   builder+8  : Type            -> behaviour factory (lambda in story000)           }
#   builder+16 / +24 : the same pair for node COMPONENTS (extra objects attached to a node)
# A registration is either inlined in f_3eccf or a call to a generic helper (in 17ca1d94 / 08d17348) that
# takes (builder, behaviour factory delegate). This script walks f_3eccf, resolves every registration and
# prints: kind, data type (module:T, u64 hash, node count in a47.json), behaviour factory, behaviour class
# and the behaviour's Execute method (interface 08d17348:T24330 slot 0) and slot 1.
#
# Run (stdlib only):   python branch_behaviours.py <scratch folder dir> [--json out.json]
#   <scratch folder dir> must contain re-vm/ (vm.py, vmdis.py, index.json, calltargets.json) and a47.json
import sys, os, struct, json, bisect, collections

SP = sys.argv[1] if len(sys.argv) > 1 else '.'
sys.path.insert(0, os.path.join(SP, 're-vm'))
from vmdis import prog, func_starts            # noqa: E402

STORY, LIB, FLOW = '5b5eeffe', '08d17348', '17ca1d94'
REG_FN = 0x3eccf
T24330 = (0x08d17348, 24330)                   # INodeBehaviour {s0 Execute, s1}

def tokres(P, tok):
    if tok & 0x80000000: return ('B', tok & 0x3fffffff)
    if tok < P.ntypes: return (P.hash, tok)
    for im in P.imports[1:]:
        if im['first'] <= tok < im['count']: return (im['hash'], tok - im['first'])
    return ('?', tok)

def modh(P, m): return P.hash if m == 0 else P.imports[m]['hash']

_fs = {}
def fend(P, off):
    fs = _fs.setdefault(P.hash, func_starts(P))
    i = bisect.bisect_right(fs, off)
    return fs[i] if i < len(fs) else P.codesize

def P_of(h): return prog('%08x' % h)

def ins(P, start, end=None):
    """decoded instructions of one function; stops at the next known function start"""
    end = fend(P, start) if end is None else end
    return list(P.walk(start, end))

def type_hash(h, idx):
    P = P_of(h); return P.type_rec(idx)[2]

def vtable(h, idx):
    P = P_of(h); r = P.type_rec(idx); vt = r[11]; cnt = (r[15] >> 48) & 0xffff
    return [struct.unpack_from('<II', P.d, P.p2o(vt) + 8 * k) for k in range(cnt)] if vt else []

def ifaces(h, idx):
    P = P_of(h); r = P.type_rec(idx); im = r[12]; icnt = r[16] & 0xffff
    out = []
    if im:
        o = P.p2o(im)
        for k in range(icnt):
            t, s = struct.unpack_from('<II', P.d, o + 8 * k); out.append((tokres(P, t), s))
    return out

def base_of(h, idx):
    P = P_of(h); return tokres(P, P.u32(P.types + 0x88 * idx + 0x20))

def slot_impl(h, idx, iface, slot):
    """(module hash, code offset) implementing iface.slot on type (h, idx), or None"""
    for it, first in ifaces(h, idx):
        if it == iface:
            vt = vtable(h, idx)
            if first + slot >= len(vt): return None
            lo, hi = vt[first + slot]
            if hi == 0: return (h, lo)
            if hi == 0xffffffff: return ('abstract', lo)
            if hi == 0xff: return ('builtin', lo)
            return (P_of(h).imports[hi]['hash'], lo)
    return None

def first_new(P, start):
    """first newstruct/newobj in a small factory function -> (module hash, type idx)"""
    for o, c, n, ops in ins(P, start):
        if c in (151, 153):
            return tokres(P, struct.unpack_from('<I', ops)[0])
    return None

def last_new(P, start):
    """behaviour class built by a factory lambda: the last newstruct/newobj whose type implements
    INodeBehaviour (08d17348:T24330); falls back to the last object built (component factories)"""
    r = None; beh = None
    for o, c, n, ops in ins(P, start):
        if c in (151, 153):
            r = tokres(P, struct.unpack_from('<I', ops)[0])
            if r[0] not in ('B', '?') and any(it == T24330 for it, _ in ifaces(*r)): beh = r
        if c in (144, 145, 146): break
    return beh or r

def vt_text(h, idx):
    """vtable slots 4.. as 'slot=module:offset' (abstract / builtin entries skipped)"""
    P = P_of(h); out = []
    for k, (lo, hi) in enumerate(vtable(h, idx)):
        if k < 4 or hi in (0xff, 0xffffffff): continue
        out.append('%d=%s%x' % (k, '' if hi == 0 else '%08x:' % P.imports[hi]['hash'], lo))
    return ' '.join(out)

def parse_helper(h, off):
    """generic Register helper: returns (kind 'node'|'comp', typeof token, data factory (h, off))"""
    P = P_of(h); kind = None; tok = None; fac = None
    for o, c, n, ops in ins(P, off):
        if c == 63 and kind is None:           # ldthis.i64 +N : first dictionary touched
            kind = {0: 'node', 16: 'comp'}.get(ops[0])
        elif c == 47 and tok is None: tok = struct.unpack_from('<I', ops)[0]
        elif c == 126 and fac is None:
            fac = (modh(P, ops[0]), struct.unpack_from('<I', ops, 1)[0])
    return kind, tok, fac

def registrations():
    S = P_of(int(STORY, 16)); end = fend(S, REG_FN)
    out = []; last_ftn = None; pend = None
    L = ins(S, REG_FN, end)
    for i, (o, c, n, ops) in enumerate(L):
        if c == 126:
            last_ftn = (modh(S, ops[0]), struct.unpack_from('<I', ops, 1)[0], o)
        elif c in (133, 134):
            tgt = (modh(S, ops[0]), struct.unpack_from('<I' if c == 133 else '<H', ops, 1)[0])
            if last_ftn and tgt[0] != S.hash:               # generic Register helper in another module
                kind, tok, fac = parse_helper(*tgt)
                if kind and fac:
                    out.append(dict(at=o, kind=kind, tok=tok, datafac=fac, behfac=last_ftn[:2], via='%08x:f_%x' % tgt))
                    last_ftn = None
        elif c == 47 and L[i + 1][1] == 138 and L[i + 2][1] == 139:
            # inlined registration: typeof(tok); hash native; ...; ldftn data factory; Add; ...; Add(Type, behfac)
            tok = struct.unpack_from('<I', ops)[0]
            pend = dict(at=o, tok=tok, behfac=last_ftn[:2] if last_ftn else None, via='inline')
            last_ftn = None
        elif c in (135, 136, 137) and pend is not None:
            slot = struct.unpack_from('<H', ops, 5)[0] if c == 135 else ops[3] if c == 136 else ops[2]
            if slot == 18 and 'datafac' not in pend and last_ftn:
                pend['datafac'] = last_ftn[:2]; last_ftn = None
                # which dictionary: look back for the builder field load (ldfld.i64 +0 / +16)
                for (o2, c2, n2, ops2) in reversed(L[max(0, i - 8):i]):
                    if c2 == 62: pend['kind'] = {0: 'node', 16: 'comp'}.get(ops2[0], '?'); break
            elif slot == 18 and 'datafac' in pend:
                out.append(pend); pend = None
    return out

def table():
    A = json.load(open(os.path.join(SP, 'a47.json')))
    cnt = collections.Counter(n['#3165b05d'] for n in A['#e492ee45'].values())
    rows = []
    for r in registrations():
        dt = first_new(P_of(r['datafac'][0]), r['datafac'][1])
        bh = last_new(P_of(r['behfac'][0]), r['behfac'][1]) if r['behfac'] else None
        row = dict(kind=r['kind'], via=r['via'], at=r['at'],
                   data='%08x:T%d' % dt if dt else None,
                   hash='%016x' % type_hash(*dt) if dt else None,
                   behfac='%08x:f_%x' % r['behfac'] if r['behfac'] else None,
                   beh='%08x:T%d' % bh if bh and bh[0] not in ('B', '?') else str(bh))
        row['nodes'] = cnt.get(row['hash'], 0)
        if bh and bh[0] not in ('B', '?'):
            for nm, sl in (('exec', 0), ('s1', 1)):
                im = slot_impl(bh[0], bh[1], T24330, sl)
                row[nm] = ('%08x:f_%x' % im if isinstance(im[0], int) else '%s:%s' % im) if im else None
            b = base_of(*bh); row['base'] = '%08x:T%d' % b if b[0] not in ('B', '?') else str(b)
            row['vt'] = vt_text(*bh)
        rows.append(row)
    return rows, cnt

if __name__ == '__main__':
    rows, cnt = table()
    if '--json' in sys.argv:
        json.dump(rows, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
    seen = set()
    print('kind hash             nodes data-type          behaviour          base               Execute(s0)           ApplyPort(s1)         factory            | behaviour vtable (slot=offset, own module unless prefixed)')
    for r in sorted(rows, key=lambda r: (r['kind'], -r['nodes'], r['hash'] or '')):
        seen.add(r['hash'])
        print('%-4s %s %5d %-18s %-18s %-18s %-21s %-21s %-18s | %s' % (r['kind'], r['hash'], r['nodes'], r['data'], r['beh'],
              r.get('base'), r.get('exec'), r.get('s1'), r['behfac'], r.get('vt', '')))
    miss = [t for t in cnt if t not in seen]
    print('\nregistrations: %d (node %d, comp %d); graph node types %d, of which without registration: %d %s' % (
        len(rows), sum(r['kind'] == 'node' for r in rows), sum(r['kind'] == 'comp' for r in rows), len(cnt), len(miss), miss))

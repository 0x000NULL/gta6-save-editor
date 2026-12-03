# Flow node type -> script behaviour class(es), with the natives and output ports each behaviour method reaches.
# A behaviour is a class that implements interface 08d17348:T24330 and casts its node argument to the node's data
# type (the type whose 64-bit hash is the node "type" in the graph). Two shapes exist:
#   base 08d17348:T26027 (stays active): vtable 7 = activate, 10 = deactivate, 11, 12 (typed bases forward to 13/14/12/15)
#   base 08d17348:T21888 (instant): vtable 4 / 5 forward to 6 / 7
# One class, 17ca1d94:T4883, serves six node types without a typed base (it casts inside f_147360).
# Run:  python mission_behav.py <SP> <node type hash prefix> [...] [--depth N]
#   e.g. python mission_behav.py <SP> 35d4c724 5ccd7730 587765de 8ea8f71f 72d5b19e
# Output per type: data type, behaviour classes, and for each own method the natives called (following calls into
# 17ca1d94 / 0e8e47d1 / the same program up to --depth, default 2) and the port names pushed.
import sys, os, struct, json, bisect, collections
args = sys.argv[1:]; SP = args.pop(0); depth = 2
if '--depth' in args: i = args.index('--depth'); depth = int(args[i + 1]); del args[i:i + 2]
sys.path.insert(0, os.path.join(SP, 're-vm'))
from vmdis import *
from xrefs import tokres, modh
PORTS = {0xe1c0e231: 'pass', 0x894a7a12: 'fail', 0x362e5b2f: 'completed', 0x84b14d71: 'activated', 0x19759604: 'unlocked', 0x304d4edd: 'continue',
         0x44db7dcc: 'read', 0xaa19692e: 'received', 0xbc3baa01: 'option1', 0xce764e76: 'option2', 0x35749c75: 'option3', 0x46dd3f46: 'option4', 0xf9c1a50c: 'option5'}
T = {}                                                   # (prog, idx) -> record, over the programs that matter
PROGS = [f for f, v in index().items() if v['hash'] in (0x17ca1d94, 0x08d17348, 0x0e8e47d1) or any(i[0] == 0x17ca1d94 for i in v['imports'])]
for f in PROGS:
    P = prog(f)
    for i in range(P.ntypes):
        r = P.type_rec(i); o = P.types + 0x88 * i; vt = r[11]; cnt = (r[15] >> 48) & 0xffff
        ents = [struct.unpack_from('<II', P.d, P.p2o(vt) + 8 * k) for k in range(cnt)] if vt else []
        im = r[12]; ifs = [tokres(P, struct.unpack_from('<I', P.d, P.p2o(im) + 8 * k)[0]) for k in range(r[16] & 0xffff)] if im else []
        T[(P.hash, i)] = dict(hash='%016x' % r[2], base=tokres(P, P.u32(o + 0x20)), vt=ents, ifs=ifs)
_fs = {}
def fend(P, o):
    fs = _fs.setdefault(P.hash, func_starts(P)); j = bisect.bisect_right(fs, o); return fs[j] if j < len(fs) else P.codesize
def reach(P, o, dep, seen, out):
    if (P.hash, o) in seen: return
    seen.add((P.hash, o))
    for off, c, n, ops in P.walk(o, fend(P, o)):
        if c is None: break
        if c == 139: out['nat'][natname(struct.unpack_from('<I', ops)[0])] += 1
        elif c == 46 and struct.unpack_from('<I', ops)[0] in PORTS: out['port'][PORTS[struct.unpack_from('<I', ops)[0]]] += 1
        elif c == 141: out['cast'].add(tokres(P, struct.unpack_from('<I', ops)[0]))
        elif c in (133, 134, 126) and dep > 0:
            h = modh(P, ops[0]); t = struct.unpack_from('<I' if c != 134 else '<H', ops, 1)[0]
            if h in (0x17ca1d94, 0x0e8e47d1, P.hash):
                try: reach(prog('%08x' % h), t, dep - 1, seen, out)
                except Exception: pass
def summary(k, slot):
    P = prog('%08x' % k[0]); lo, hi = T[k]['vt'][slot]
    if hi != 0: return None
    out = dict(nat=collections.Counter(), port=collections.Counter(), cast=set()); reach(P, lo, depth, set(), out)
    return lo, out
fmt = lambda k: '%08x:T%d' % k if isinstance(k[0], int) else str(k)
for pre in args:
    for dk, dr in T.items():
        if not dr['hash'].startswith(pre): continue
        print('== node type %s  data %s' % (dr['hash'], fmt(dk)))
        for k, r in T.items():
            if (0x08d17348, 24330) not in r['ifs'] or len(r['vt']) < 8: continue
            mine = [s for s in range(4, len(r['vt'])) if r['vt'][s][1] == 0 and (r['base'] not in T or s >= len(T[r['base']]['vt']) or T[r['base']]['vt'][s] != r['vt'][s] or r['base'][0] != k[0])]
            hit = False; rows = []
            for s in mine:
                x = summary(k, s)
                if x is None: continue
                if dk in x[1]['cast']: hit = True
                rows.append((s, x))
            # concrete classes derived from a typed base inherit the cast: follow the base chain
            b = r['base']; inherited = False
            while b in T and not hit:
                for s in range(4, len(T[b]['vt'])):
                    if T[b]['vt'][s][1] == 0:
                        P = prog('%08x' % b[0]); o = dict(nat=collections.Counter(), port=collections.Counter(), cast=set()); reach(P, T[b]['vt'][s][0], 0, set(), o)
                        if dk in o['cast']: hit = inherited = True
                b = T[b]['base']
            if not hit: continue
            print('   behaviour %s base %s%s' % (fmt(k), fmt(r['base']), ' (typed base casts the node)' if inherited else ''))
            for s, (lo, o) in rows:
                if o['nat'] or o['port']: print('      v%-2d f_%x ports %s natives %s' % (s, lo, dict(o['port']), dict(o['nat'])))

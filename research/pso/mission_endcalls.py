# Every call of the mission framework's end routine b63fe7d7:f_20055(this, close, code, reason) and of its wrapper
# b63fe7d7:f_20408 (the "pass" stage helper), with the instructions that push the arguments, over all script programs.
# f_20055 boxes event 08d17348:T10152 {code, a, b} and sends it through the mission's +120 sink; the flow content node
# (17ca1d94:T4883, f_14823c) maps code 0..4 to result 1..5 (completed / option1..option5).
# Run (needs SP/re-vm: vmdis.py, where.py, xrefs.pkl):  python mission_endcalls.py <SP> [--prog <hash8>] > out.txt
import sys, os, bisect, collections, io
SP = sys.argv[1]; sys.path.insert(0, os.path.join(SP, 're-vm')); os.chdir(os.path.join(SP, 're-vm'))
only = sys.argv[sys.argv.index('--prog') + 1] if '--prog' in sys.argv else None
from vmdis import prog, func_starts, Fmt
from where import callers
B = 0xb63fe7d7
def window(P, fm, fstart, site, n):
    """last n formatted instructions before the call at `site` (straight-line listing of the function)"""
    lines = []
    for off, c, cnt, ops in P.walk(fstart, site + 1):
        if c is None: break
        lines.append('%x %s' % (off, fm.fmt(off, c, cnt, ops)))
        if off >= site: break
    return lines[-n:]
cache = {}
for name, off, nargs in (('f_20055', 0x20055, 4), ('f_20408', 0x20408, 7)):
    r = callers(('call', B, off))
    print('#### %s: %d sites' % (name, sum(len(v) for v in r.values())))
    for (h, f, vn), sites in sorted(r.items()):
        if only and '%08x' % h != only: continue
        if h not in cache:
            from vmdis import index
            key = next(k for k, v in index().items() if v.get('hash') == h)
            P = prog(key); cache[h] = (P, Fmt(P))
        P, fm = cache[h]
        for s in sites:
            print('%08x f_%x %s @%x' % (h, f, vn, s))
            for l in window(P, fm, f, s, nargs + 3): print('      ' + l)

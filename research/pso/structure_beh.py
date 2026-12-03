# structure_beh.py - finds the script "behaviour" class of a flow node type and dumps its methods.
# A node type hash is a script type (the node DATA class).  Its behaviour is a class derived from a generic adapter
# whose untyped methods do `castclass <data type>` and call typed virtual slots.  Two families were seen:
#   17-slot stateful behaviours (typed slots 12..16; slot 13 = evaluate, returns a command object) and
#   8-slot instant behaviours (typed slot 6 returns the output port; the adapter posts it with kind 0 at once).
# This tool finds the adapter methods through the cast sites, lists the concrete classes that own them and
# disassembles their own methods.
#   python structure_beh.py <node type hash16> [...]
# Output: summary on stdout, listings in SP/wf1/structure/beh_<hash8>.asm.  Needs the scratch folder re-vm tools.
import sys, os, json, struct, bisect, re, io
SP = os.environ.get('SP') or r'H:\GTA6\research-scratch'
RV = os.path.join(SP, 're-vm'); sys.path.insert(0, RV); os.chdir(RV)
from vmdis import *
TH = json.load(open('typehash.json'))
PORT = {0x304d4edd: 'continue', 0xbc3baa01: 'option1', 0xce764e76: 'option2', 0x35749c75: 'option3', 0x46dd3f46: 'option4',
        0xf9c1a50c: 'option5', 0xe1c0e231: 'pass', 0x894a7a12: 'fail', 0x19759604: 'unlocked', 0x84b14d71: 'activated',
        0x362e5b2f: 'completed', 0x44db7dcc: 'read', 0xaa19692e: 'received'}
RE_PUSH = re.compile(r'push\.i32 (-?\d+)'); RE_NAT = re.compile(r'native (\S+)'); RE_POST = re.compile(r'newstruct (?:08d17348:)?T15867')
def tok_of(P, ph, ti):
    if P.hash == ph: return ti
    for im in P.imports[1:]:
        if im['hash'] == ph: return im['first'] + ti
def scan(h16):
    ph, ti = TH[h16][0]
    out = io.StringIO(); summ = []
    for pk in ('08d17348', '17ca1d94'):
        P = prog(pk); tok = tok_of(P, ph, ti)
        if tok is None: continue
        fs = func_starts(P); vn = vt_names(P); fm = Fmt(P)
        owners = {}
        for o, c, n, ops in P.walk():
            if c == 141 and struct.unpack_from('<I', ops)[0] == tok:
                f = fs[bisect.bisect_right(fs, o) - 1]
                for nm in vn.get(f, []): owners.setdefault(nm.split('.')[0], set()).add(f)
        adapters = set().union(*owners.values()) if owners else set()
        for cls in sorted(owners, key=lambda s: int(s[1:])):
            i = int(cls[1:]); r = P.type_rec(i); vt = r[11]; cnt = (r[15] >> 48) & 0xffff
            ents = [struct.unpack_from('<II', P.d, P.p2o(vt) + 8 * k) for k in range(cnt)]
            if any(hi == 0xffffffff for lo, hi in ents): continue          # abstract generic base
            typed = [(k, lo) for k, (lo, hi) in enumerate(ents) if k >= 4 and hi == 0 and lo not in adapters]
            summ.append('%s:%s (vtable %d) own methods %s' % (pk, cls, cnt, ['v%d=f_%x' % t for t in typed]))
            for k, lo in typed:
                j = bisect.bisect_right(fs, lo); e = fs[j] if j < len(fs) else P.codesize
                if e - lo > 0x3000: e = lo + 0x3000
                buf = []
                disfunc(P, lo, e, fm, out=buf.append)
                txt = '\n'.join(buf)
                out.write('=== %s:%s.v%d f_%x\n%s\n' % (pk, cls, k, lo, txt))
                ports = [PORT.get(int(x) & 0xffffffff) for x in RE_PUSH.findall(txt)]
                ports = [p for p in ports if p]
                nats = sorted(set(RE_NAT.findall(txt)))
                if e - lo > 8:
                    summ.append('    v%d f_%x len %d: PostEvent sites %d, ports %s, natives %s'
                                % (k, lo, e - lo, len(RE_POST.findall(txt)), ports, nats[:8]))
    os.makedirs(os.path.join(SP, 'wf1', 'structure'), exist_ok=True)
    open(os.path.join(SP, 'wf1', 'structure', 'beh_%s.asm' % h16[:8]), 'w').write(out.getvalue())
    return summ
if __name__ == '__main__':
    for h in sys.argv[1:]:
        print('##', h, 'data type', TH[h][0]); print('\n'.join(scan(h)))

# behavtable_exec.py - what each flow node behaviour's Execute returns, read from the VM listings.
# For every node type of wf1/branch/behaviours.json (Table A of findings/branch.md):
#   simple class   (Execute s0 = its own wrapper): the wrapper posts PostEvent(node, v6(), kind 0) at once,
#                  so we read typed slot 6 and list the port constants it can return;
#   stateful class (Execute s0 = 08d17348:f_547341, base T26027): we read typed slot 13 (OnExecute).
# In the entry function and the same-module functions it calls (depth 2; ldftn targets = later callbacks,
# depth 1) we collect the commands built: T15867 PostEvent{port, kind}, T22700 Deferred, T5640 Delay{ms},
# T26171 / T4476 (wait/retry + kind-1 events), the T26027 helpers f_5473e0 (PostEvent), f_547440 (T4476),
# f_54755b (T26171), and the natives called.
# Run (stdlib only):  python behavtable_exec.py <SP> [--json out.json] [--type 8ea8f71f] [--show]
#   <SP> holds re-vm/flow.asm, re-vm/big.asm, wf1/scripts/0e8e47d1.asm, wf1/branch/behaviours.json, a47.json.
import sys, os, re, json, mmap, collections

SP = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else '.'
LST = {'17ca1d94': 're-vm/flow.asm', '08d17348': 're-vm/big.asm', '0e8e47d1': 'wf1/scripts/0e8e47d1.asm'}
PORTS = {}
def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff
for w in ['read', 'option4', 'received', 'unlocked', 'continue', 'option3', 'completed', 'activated', 'fail',
          'option1', 'option2', 'pass', 'option5']: PORTS[joaat(w)] = w
CMDS = {'T15867': 'PostEvent', 'T22700': 'Deferred', 'T5640': 'Delay', 'T26171': 'Wait+kind1', 'T4476': 'Retry+kind1',
        'T6282': 'T6282', 'T10533': 'AlreadyRan', 'T23885': 'BadData'}
HELP = {'f_5473e0': 'PostEvent', 'f_547440': 'Retry+kind1', 'f_54755b': 'Wait+kind1'}

class Listing:
    def __init__(self, mod):
        self.mod = mod
        f = open(os.path.join(SP, LST[mod]), 'rb'); self.m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        self.idx = {}; self.order = []
        for mt in re.finditer(rb'^=== f_([0-9a-f]+)', self.m, re.M):
            self.idx[int(mt.group(1), 16)] = mt.start(); self.order.append(mt.start())
        self.order.sort()
    def body(self, off):
        s = self.idx.get(off)
        if s is None: return []
        e = self.m.find(b'\n=== ', s + 4)
        return self.m[s:e if e > 0 else len(self.m)].decode('utf-8', 'replace').split('\n')[1:]
L = {}
def lst(mod):
    if mod not in L: L[mod] = Listing(mod)
    return L[mod]

def sval(line):
    m = re.search(r'push(?:\.i32)? (-?\d+)$', line.strip())
    return int(m.group(1)) & 0xffffffff if m else None

def pe_args(ins, i):
    """kind = nearest constant push before the PostEvent, port = the constant before that (None = computed)"""
    vals = []
    for j in range(i - 1, max(i - 14, -1), -1):
        t = ins[j]
        if re.match(r'(call|callvirt|ret|newstruct|newobj|b[a-z]|jmp|switch|native)', t) and not t.startswith('box'): break
        v = sval(t)
        if v is not None: vals.append(v)
        if len(vals) == 2: break
    k = vals[0] if vals else None; port = vals[1] if len(vals) > 1 else None
    return 'port=%s kind=%s' % (PORTS.get(port, '0' if port == 0 else ('?' if port is None else '%08x' % port)), k)

def scan(mod, off, depth=2, seen=None, later=False):
    """returns list of (where, what, detail) and natives / callvirts"""
    seen = seen if seen is not None else set()
    if (mod, off) in seen: return [], collections.Counter(), collections.Counter()
    seen.add((mod, off))
    out, nat, cv = [], collections.Counter(), collections.Counter()
    if mod not in LST: return [('%s:f_%x' % (mod, off), 'NoListing', ''), ], nat, cv
    lines = lst(mod).body(off)
    ins = [l.split(None, 1)[1] if len(l.split(None, 1)) > 1 else '' for l in lines if l.strip()]
    for i, t in enumerate(ins):
        m = re.match(r'newstruct (?:08d17348:)?(T\d+)', t) if mod != '08d17348' or True else None
        hm = re.match(r'call (?:08d17348:)?(f_[0-9a-f]+)$', t)
        if m and m.group(1) in CMDS and (mod == '08d17348' or t.startswith('newstruct 08d17348:')):
            c = CMDS[m.group(1)]; det = ''
            if c == 'PostEvent':
                det = pe_args(ins, i)
            elif c == 'Delay': det = 'ms=%s' % sval(ins[i - 1])
            out.append(('%s:f_%x%s' % (mod, off, '(cb)' if later else ''), c, det))
        elif hm and hm.group(1) in HELP and (mod == '08d17348' or t.startswith('call 08d17348:')):
            c = HELP[hm.group(1)]; det = ''
            if c == 'PostEvent':
                det = pe_args(ins, i)
            out.append(('%s:f_%x%s' % (mod, off, '(cb)' if later else ''), c, det))
        n = re.match(r'native (\S+)', t)
        if n: nat[n.group(1)] += 1
        v = re.match(r'callvirt (\S+)', t)
        if v: cv[v.group(1)] += 1
        sub = re.match(r'(call|ldftn) (f_[0-9a-f]+)$', t)
        if sub and depth > 0:
            o2 = int(sub.group(2)[2:], 16)
            cb = later or sub.group(1) == 'ldftn'
            if sub.group(1) == 'ldftn' and depth < 2: continue
            a, b, c2 = scan(mod, o2, depth - 1, seen, cb)
            out += a; nat += b; cv += c2
    return out, nat, cv

def parse_vt(beh_mod, vt):
    r = {}
    for e in vt.split():
        k, v = e.split('=')
        mod, f = (v.split(':') if ':' in v else (beh_mod, v))
        r[int(k)] = (mod, int(f, 16))
    return r

def ret_ports(mod, off):
    """simple v6: port constants it returns (push.i32 X; reserve 1,2; stind.i32 +0; ret1), and whether some return is computed"""
    ins = [l.split(None, 1)[1] for l in lst(mod).body(off) if len(l.split(None, 1)) > 1]
    ports, computed = [], False
    for i, t in enumerate(ins):
        if t.startswith('ret1'):
            if i >= 3 and ins[i - 1].startswith('stind.i32 +0') and ins[i - 2].startswith('reserve 1,2'):
                v = sval(ins[i - 3])
                if v is not None: ports.append(PORTS.get(v, '0' if v == 0 else '%08x' % v)); continue
            computed = True
    return ports, computed

def table(only=None, show=False):
    beh = json.load(open(os.path.join(SP, 'wf1', 'branch', 'behaviours.json')))
    A = json.load(open(os.path.join(SP, 'a47.json')))['#e492ee45']
    cnt = collections.Counter(n['#3165b05d'][:8] for n in A.values())
    res = {}
    for r in beh:
        t = r['hash'][:8]
        if only and t != only: continue
        bmod = r['beh'].split(':')[0]; vt = parse_vt(bmod, r['vt'])
        e = dict(kind=r['kind'], count=cnt.get(t, 0), beh=r['beh'], base=r['base'])
        if r['kind'] == 'comp':
            e['shape'] = 'component'
            e['entry'] = '%s:f_%x' % vt[4] if 4 in vt else None
            ev, nat, cv = [], collections.Counter(), collections.Counter()
            for s in (4, 6, 7):
                if s in vt:
                    a, b, c = scan(*vt[s], depth=1); ev += a; nat += b; cv += c
        elif r['exec'] == '08d17348:f_547341':
            e['shape'] = 'stateful'
            s0 = 7 if r['base'] == '08d17348:T26027' else 13   # direct T26027 child: OnExecute = slot 7, else typed slot 13
            e['entry'] = '%s:f_%x' % vt[s0]
            ev, nat, cv = scan(*vt[s0])
        else:
            e['shape'] = 'simple'
            e['entry'] = '%s:f_%x' % vt[6]
            e['returns'], e['computed'] = ret_ports(*vt[6])
            ev, nat, cv = scan(*vt[6])
        e['commands'] = sorted(set((c, d) for w, c, d in ev))
        e['commandsLater'] = sorted(set((c, d) for w, c, d in ev if '(cb)' in w))
        e['natives'] = dict(nat.most_common(12)); e['callvirts'] = dict(cv.most_common(12))
        res[t] = e
        if show or only:
            print('%s %-6s %5d %-9s %-22s %s %s' % (t, r['kind'], e['count'], e['shape'], e['entry'],
                  ('returns=%s%s ' % (e.get('returns'), '+computed' if e.get('computed') else '')) if e['shape'] == 'simple' else '',
                  ' | '.join('%s %s' % cd for cd in e['commands'])))
            if only: print(json.dumps(e, indent=1))
    return res

def main():
    res = table(sys.argv[sys.argv.index('--type') + 1] if '--type' in sys.argv else None, '--show' in sys.argv)
    if '--json' in sys.argv:
        json.dump(res, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)

if __name__ == '__main__':
    main()

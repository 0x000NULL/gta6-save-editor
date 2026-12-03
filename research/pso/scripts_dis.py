# Annotated script disassembler: the SP/re-vm/vmdis.py listing plus, on every 32-bit constant, what it is
# (mission id + title, flow port, flow property, registry key + its text, flow node id, text key, program name).
#   python -I scripts_dis.py <program: hash32 | script name | file name> [--out FILE] [--func HEXOFF ...] [--sp SP]
# Without --func the whole program is listed (function headers "=== f_<off>").  Needs SP/re-vm (vm.py, vmdis.py,
# calltargets.json, index.json), SP/a47.json, m52.json, alltext.pkl and SP/wf1/scripts/prognames.json (program names).
import sys, os, json, pickle, struct, bisect

SP = r'H:\GTA6\research-scratch'
if '--sp' in sys.argv: SP = sys.argv[sys.argv.index('--sp') + 1]
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(SP, 're-vm'))
import vm, vmdis

PORTS = {0xe1c0e231: 'pass', 0x894a7a12: 'fail', 0x362e5b2f: 'completed', 0x84b14d71: 'activated', 0x19759604: 'unlocked',
         0x304d4edd: 'continue', 0x44db7dcc: 'read', 0xaa19692e: 'received', 0xbc3baa01: 'option1', 0xce764e76: 'option2',
         0x35749c75: 'option3', 0x46dd3f46: 'option4', 0xf9c1a50c: 'option5'}

def joaat(s):
    h = 0
    for c in s.encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff

class Labels:
    """u32 -> short description, from the flow graph, the registry, the text tables and the mission lists"""
    def __init__(self):
        A = json.load(open(os.path.join(SP, 'a47.json'))); J = json.load(open(os.path.join(SP, 'm52.json')))
        self.tx, _ = pickle.load(open(os.path.join(SP, 'alltext.pkl'), 'rb'))
        self.node = {int(k): n['#3165b05d'][:8] for k, n in A['#e492ee45'].items()}
        self.reg = {int(k, 16): e for k, e in J['#cc1e1c91'].items()}
        self.prop = {int(p, 16) for col in A['#eab9e422'].values() for p in col}
        self.cid = {}
        for n, v in A['#eab9e422']['#16262cbf']['1abb5826'].items(): self.cid.setdefault(v, []).append('%08X' % int(n))
        self.mission = {}
        mt = json.load(open(os.path.join(REPO, 'missiontext.json'), encoding='utf-8'))
        for v in mt.values(): self.mission[joaat(v[0])] = v[0]
        for fn in ('missions.txt', 'missions-scripts.txt', 'missionorder.txt'):
            for l in open(os.path.join(REPO, fn), encoding='utf-8'):
                if not l.startswith(('#', '==')):
                    for w in l.split(): self.mission[joaat(w)] = w
        self.comp = {int(e['#a3a8a292'], 16) for e in J['#cc1e1c91'].values()} - {0}
        try: self.prog = {int(h, 16): n for h, n in json.load(open(os.path.join(SP, 'wf1', 'scripts', 'prognames.json'))).items()}
        except OSError: self.prog = {}
    def text(self, v):
        t = self.tx.get(v)
        return None if t is None else repr(t[:60])
    def of(self, v):
        v &= 0xffffffff
        out = []
        if v in PORTS: out.append('port ' + PORTS[v])
        if v in self.mission: out.append(f'mission {self.mission[v]} {self.text(v) or ""}'.strip())
        elif v in self.comp: out.append(f'completion-id {self.text(v) or ""}'.strip())
        if v in self.reg:
            e = self.reg[v]; out.append(f'reg type {e["#8cb8773d"]} {self.text(int(e["#cde429dd"], 16)) or ""}'.strip())
        if v in self.node: out.append('NODE type ' + self.node[v])
        if v in self.prop: out.append('flowprop')
        if v in self.cid: out.append('CONTENT-ID of node ' + ' '.join(self.cid[v]))
        if v in self.prog: out.append('program ' + self.prog[v])
        if not out and v > 0xffff and v in self.tx: out.append('text ' + self.text(v))
        return '; '.join(out)

class AFmt(vmdis.Fmt):
    def __init__(self, P, L):
        super().__init__(P); self.L = L
    def fmt(self, o, c, n, ops):
        s = super().fmt(o, c, n, ops)
        vals = []
        if c in (46, 47): vals = [struct.unpack_from('<I', ops)[0]]
        elif c == 50: vals = list(struct.unpack_from('<4I', ops))
        elif c == 235: vals = list(struct.unpack_from('<2I', ops))
        elif c == 48: vals = list(struct.unpack_from('<2I', ops))
        if c == 46: s += '   (0x%08x)' % vals[0]
        notes = [x for x in (self.L.of(v) for v in vals) if x]
        if c in (133, 134, 126) and ops[0]:
            h = self.P.imports[ops[0]]['hash'] if ops[0] < len(self.P.imports) else None
            if h in self.L.prog: notes.append(self.L.prog[h])
        return s + ('    ; ' + ' | '.join(notes) if notes else '')

def resolve(key, L):
    ix = vmdis.index()
    if key in ix: return key
    try:
        h = int(key, 16)
        for f, v in ix.items():
            if v.get('hash') == h: return f
    except ValueError: pass
    h = joaat(key.lower())
    return next(f for f, v in ix.items() if v.get('hash') == h)

def func_starts(P):
    """vmdis.func_starts + every ENTER that follows a return/jump (same rule as SP/re-vm/dumpall.py)"""
    fs = set(vmdis.func_starts(P)); prev = None
    for o, c, n, ops in P.walk():
        if c in (131, 132, 398) and prev in ('R', 'J', 'T'): fs.add(o)
        prev = vm.KIND[c] if c is not None else None
    return sorted(fs)

def main():
    a = [x for x in sys.argv[1:]]
    out = sys.stdout; funcs = []; key = None; i = 0
    while i < len(a):
        if a[i] == '--out': out = open(a[i + 1], 'w', encoding='utf-8'); i += 2
        elif a[i] == '--func': funcs.append(int(a[i + 1], 16)); i += 2
        elif a[i] == '--sp': i += 2
        else: key = a[i]; i += 1
    L = Labels()
    P = vmdis.prog(resolve(key, L)); fs = func_starts(P); vn = vmdis.vt_names(P); fm = AFmt(P, L)
    print(f'# program {P.hash:08x} {L.prog.get(P.hash, "?")} file {P.file} code {P.codesize} bytes, {len(fs)} functions', file=out)
    print('# imports: ' + ', '.join(f'{i}={im["hash"]:08x} {L.prog.get(im["hash"], "")}' for i, im in enumerate(P.imports) if i), file=out)
    if funcs:
        for f in funcs:
            j = bisect.bisect_right(fs, f) - 1; s = fs[j]; e = fs[j + 1] if j + 1 < len(fs) else P.codesize
            print(f'\n=== f_{s:x} .. {e:x}  {",".join(vn.get(s, []))}', file=out)
            vmdis.disfunc(P, s, e, fm, out=lambda t: print(t, file=out))
        return
    fss = set(fs)
    for o, c, n, ops in P.walk():
        if o in fss: print(f'\n=== f_{o:x} {",".join(vn.get(o, []))}', file=out)
        print(f'{o:7x}  {fm.fmt(o, c, n, ops) if c is not None else "??"}', file=out)

if __name__ == '__main__':
    main()

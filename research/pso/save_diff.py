# save_diff.py - structural diff of two story-save dumps, all 82 blocks, with a change category per block.
#
# Input: two dumps written by names/dumpstory.js (<name>.json). Output: one line per changed / added / removed leaf.
# Unlike names/diffstory.py (index-by-index), lists are aligned first, so one insertion in a sorted list is ONE change:
#   - a list of structs is aligned on a member whose values are unique in both saves (ids, hashes, "$key");
#   - a struct holding several equal-length arrays (the game's "parallel arrays": inventories, unlocks, world events,
#     collectibles) is read as a table of rows, aligned on a unique column or on all columns but one;
#   - Stats_2 is resolved through its three name tables to metric.subject@scope;
#   - anything else is aligned with difflib.
# Hash-like values are annotated with mission ids / English text when alltext.pkl is given.
#
#   python save_diff.py OLD.json NEW.json [--max N] [--block HASH[,HASH]] [--summary] [--text alltext.pkl] [--json OUT]
#   python save_diff.py --selftest
# stdlib only. The repo root (names-certain.json, names-guess.json, missiontext.json) is found from this file's path.
import json, sys, os, difflib, pickle, argparse

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
def _load(n, d=None):
    try: return json.load(open(os.path.join(ROOT, n), encoding='utf-8'))
    except OSError: return {} if d is None else d
NAMES = _load('names-certain.json'); GUESS = _load('names-guess.json'); MT = _load('missiontext.json')
TEXT = {}

# block hash -> category (see save_passdelta.md for why)
CAT = {}
for cat, hs in {
    'flow': 'd9851844',
    'completion': '5299e475 e83610aa a9bfefa7',
    'objective log': 'bb410330 86572177',
    'stats': '0635cbd9 3000010d',
    'unlocks': '6df5d2cf 7f587594 038b7dfc 84ca8078 148e710f 8496351d ba7a26ca e576e2f2 f0e30b1d',
    'phone / messages': 'b9d00096 94038a79 557e6aef d78473bf c2789fda 96f1a1c3 bc20f32c 658093ff 1ed95b5e f3b0a9d2 f7b54200',
    'inventory / money': 'd3f59a5e 6296c122 dd2f5bec 7459c1a4 e20d2759 822c98af',
    'time': '765fb4e3 5399d3f4 82d20a80 ded7dcd6 f74954e3',
    'player': 'e528fe31 22a87829 9653b39d 46f14889 20c37cf5 930cf081 ec2a7ce9 4d0260c2',
    'vehicles': '7e56d644 72194fcc 39f9d084 4bd07eca',
    'world state': '6ac593ca dbf71c51 56e4cf96 00894282 9eb34864 c3fe6d91 b2a81841 227edfca e4fcc5fa b86613ff fdc1a7e8 '
                   '940e954d 749dffa7 dee848ca 996ec08e f3401149 3a4cbf5d 7dae2735 c5c89169 63872e4a 8f773abc d7bab5ff '
                   'a59a2a6d e9bcf3c7 138c815f c99f0815 e239d1ec 8aea0b6b 56115c7a 1f85d07f 029bbf82',
}.items():
    for h in hs.split(): CAT[h] = cat

def nm(k):
    if isinstance(k, str) and k.startswith('$0x'):
        h = k[3:]
        return NAMES.get(h) or ('?' + GUESS[h] if h in GUESS else '#' + h)
    return str(k)

def h32(v):
    """value -> 8-hex string when it looks like a 32-bit hash, else None"""
    if isinstance(v, bool): return None
    if isinstance(v, int) and -2**31 <= v < 2**32 and abs(v) > 0xffff: return '%08x' % (v & 0xffffffff)
    if isinstance(v, str) and v.startswith('0x') and len(v) == 10: return v[2:].lower()
    return None

def note(v):
    h = h32(v)
    if not h: return ''
    out = []
    if h in MT: out.append('mission ' + MT[h][0] + ' "' + MT[h][1] + '"')
    elif h in NAMES: out.append('name ' + NAMES[h])
    t = TEXT.get(int(h, 16))
    if t and not (h in MT and t == MT[h][1]): out.append('text "' + t[:70] + '"')
    return ('  <' + '; '.join(out) + '>') if out else ''

def scal(v):
    """leaf value: scalar, or the game's {"$data": scalar} / {"$type": ..} wrappers; None when v is a container"""
    if isinstance(v, dict):
        if '$data' in v and not isinstance(v['$data'], (list, dict)) and set(v) <= {'$data', '$type'}: return v['$data']
        return None
    if isinstance(v, list): return None
    return v

def is_arr(v):   # {"$content": "int_array", "$data": [..]} (empty arrays have no "$data")
    return isinstance(v, dict) and '$content' in v and '$bits' not in v

def table(d):
    """dict with >= 2 equal-length non-empty arrays -> (column names, rows) else None"""
    cols = [k for k, v in d.items() if is_arr(v) and v.get('$data')]
    if len(cols) < 2: return None
    n = len(d[cols[0]]['$data'])
    cols = [k for k in cols if len(d[k]['$data']) == n]
    if len(cols) < 2: return None
    return cols, list(zip(*(d[k]['$data'] for k in cols)))

def uniq(xs):
    try: return len(set(xs)) == len(xs)
    except TypeError: return False

def stats_view(o):
    """Stats_2 -> {'Type/metric.subject@scope': value}"""
    A, B, C = (o[k].get('$data', []) for k in ('$0x50983a95', '$0x592f1d24', '$0xe93457ea'))
    w = lambda h: NAMES.get('%08x' % (h & 0xffffffff), '#%08x' % (h & 0xffffffff))
    out = {}
    for sec, v in o.items():
        if not (isinstance(v, dict) and '$0x92f37a48' in v): continue
        a = v['$0x92f37a48'].get('$data', []); b = v['$0x4d20ff5b'].get('$data', []); s = v['$0x46be9d78'].get('$data', [])
        val = v['$0x450ce2f0']; val = val.get('$data', []) if isinstance(val, dict) else val
        for i in range(len(a)): out['%s/%s.%s@%s' % (nm(sec), w(A[a[i]]), w(B[b[i]]), w(C[s[i]]))] = val[i]
    return out

class Diff:
    def __init__(self): self.rec = []          # (path, kind, old, new)   kind: chg add del
    def add(self, p, kind, a, b): self.rec.append((p, kind, a, b))

    def walk(self, a, b, p):
        if a == b: return
        sa, sb = scal(a), scal(b)
        if sa is not None or sb is not None or a is None or b is None or type(a) is not type(b):
            if not isinstance(a, (dict, list)) or sa is not None or a is None:
                if not isinstance(b, (dict, list)) or sb is not None or b is None:
                    return self.add(p, 'chg', sa if sa is not None else a, sb if sb is not None else b)
            self.whole(a, p, 'del'); self.whole(b, p, 'add'); return
        if isinstance(a, dict):
            if is_arr(a) or is_arr(b): return self.seq(a.get('$data', []), b.get('$data', []), p)
            ta, tb = table(a), table(b)
            if ta and tb and ta[0] == tb[0]:
                self.rows(ta[0], ta[1], tb[1], p)
                rest = set(ta[0])
            else: rest = set()
            for k in list(a) + [k for k in b if k not in a]:
                if k in rest: continue
                if k not in a: self.whole(b[k], p + '/' + nm(k), 'add')
                elif k not in b: self.whole(a[k], p + '/' + nm(k), 'del')
                else: self.walk(a[k], b[k], p + '/' + nm(k))
        else: self.lst(a, b, p)

    def whole(self, v, p, kind):
        """every leaf of an added / removed subtree"""
        s = scal(v)
        if s is not None or not isinstance(v, (dict, list)):
            self.add(p, kind, *((s if s is not None else v, None) if kind == 'del' else (None, s if s is not None else v)))
        elif isinstance(v, dict):
            if is_arr(v):
                for i, x in enumerate(v.get('$data', [])): self.whole(x, p + '[%d]' % i, kind)
            else:
                for k, x in v.items(): self.whole(x, p + '/' + nm(k), kind)
        else:
            for i, x in enumerate(v): self.whole(x, p + '[%d]' % i, kind)

    def lst(self, a, b, p):
        if all(isinstance(e, dict) and scal(e) is None for e in a + b) and (a or b):
            k = self.pick(a, b)
            if k:
                ka = {scal(e[k]): e for e in a}; kb = {scal(e[k]): e for e in b}
                lab = lambda v: '[%s=%s]' % (nm(k), ('%08x' % (v & 0xffffffff)) if h32(v) and isinstance(v, int) else v)
                for v, e in ka.items():
                    if v not in kb: self.whole(e, p + lab(v), 'del')
                    else: self.walk(e, kb[v], p + lab(v))
                for v, e in kb.items():
                    if v not in ka: self.whole(e, p + lab(v), 'add')
                return
        self.seq(a, b, p)

    @staticmethod
    def pick(a, b):
        els = a + b
        cands = [k for k in els[0] if all(k in e for e in els)]
        for k in (['$key'] if '$key' in cands else []) + [k for k in cands if k != '$key']:
            va = [scal(e[k]) for e in a]; vb = [scal(e[k]) for e in b]
            if any(v is None or isinstance(v, (bool, float)) for v in va + vb): continue
            if uniq(va) and uniq(vb) and (not a or not b or set(va) & set(vb)): return k
        return None

    def seq(self, a, b, p):
        """lists without an id: same length -> by position, else difflib alignment"""
        if len(a) == len(b):
            for i, (x, y) in enumerate(zip(a, b)): self.walk(x, y, p + '[%d]' % i)
            return
        ja = [json.dumps(x, sort_keys=True) for x in a]; jb = [json.dumps(x, sort_keys=True) for x in b]
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ja, jb, autojunk=False).get_opcodes():
            if tag == 'equal': continue
            if tag == 'replace' and i2 - i1 == j2 - j1:
                for d in range(i2 - i1): self.walk(a[i1 + d], b[j1 + d], p + '[%d]' % (j1 + d))
                continue
            for i in range(i1, i2): self.whole(a[i], p + '[-%d]' % i, 'del')
            for j in range(j1, j2): self.whole(b[j], p + '[+%d]' % j, 'add')

    def rows(self, cols, ra, rb, p):
        """parallel arrays: align rows on a unique column, else on all columns but one, else as multisets"""
        n = len(cols); keyc = None
        for c in range(n):
            ca = [r[c] for r in ra]; cb = [r[c] for r in rb]
            if uniq(ca) and uniq(cb) and not any(isinstance(v, float) for v in ca + cb) and set(ca) & set(cb): keyc = (c,); break
        if keyc is None and n > 2:
            for c in reversed(range(n)):
                kc = tuple(i for i in range(n) if i != c)
                if uniq([tuple(r[i] for i in kc) for r in ra]) and uniq([tuple(r[i] for i in kc) for r in rb]): keyc = kc; break
        cn = [nm(c) for c in cols]
        if keyc is None:
            sa, sb = list(ra), list(rb)
            for r in rb:
                if r in sa: sa.remove(r)
            for r in ra:
                if r in sb: sb.remove(r)
            for r in sa: self.add(p + '{row}', 'del', dict(zip(cn, r)), None)
            for r in sb: self.add(p + '{row}', 'add', None, dict(zip(cn, r)))
            return
        key = lambda r: tuple(r[i] for i in keyc)
        da = {key(r): r for r in ra}; db = {key(r): r for r in rb}
        def lab(k):
            return '{' + ','.join('%s=%s' % (cn[i], ('%08x' % (v & 0xffffffff)) if h32(v) else v) for i, v in zip(keyc, k)) + '}'
        for k, r in da.items():
            if k not in db: self.add(p + lab(k), 'del', {cn[i]: r[i] for i in range(n) if i not in keyc}, None)
            elif r != db[k]:
                for i in range(n):
                    if r[i] != db[k][i]: self.add(p + lab(k) + '/' + cn[i], 'chg', r[i], db[k][i])
        for k, r in db.items():
            if k not in da: self.add(p + lab(k), 'add', None, {cn[i]: r[i] for i in range(n) if i not in keyc})

def blocks(path):
    d = json.load(open(path, encoding='utf-8'))
    return [(b['hash'], json.loads(b['text'])) for b in d['blocks']]

def body(h, o):
    """strip the two wrappers (CodeSaveBlock / ScriptSaveBlock -> block name [-> $0x45a134ec])"""
    for _ in range(3):
        if isinstance(o, dict) and len(o) == 1: o = next(iter(o.values()))
    return o

def diff_saves(fa, fb, only=None):
    out = []
    for (ha, a), (hb, b) in zip(blocks(fa), blocks(fb)):
        assert ha == hb, 'block order differs'
        if only and ha not in only: continue
        if a == b: out.append((ha, [])); continue
        D = Diff(); a, b = body(ha, a), body(hb, b)
        if ha == '0635cbd9':
            sa, sb = stats_view(a), stats_view(b)
            for k in sorted(set(sa) | set(sb)):
                if k not in sa: D.add('/' + k, 'add', None, sb[k])
                elif k not in sb: D.add('/' + k, 'del', sa[k], None)
                elif sa[k] != sb[k]: D.add('/' + k, 'chg', sa[k], sb[k])
        else: D.walk(a, b, '')
        out.append((ha, D.rec))
    return out

def fmt(v):
    if isinstance(v, dict): return '{' + ', '.join('%s=%s%s' % (k, x, note(x)) for k, x in v.items()) + '}'
    if isinstance(v, int) and not isinstance(v, bool) and h32(v): return '%d (0x%s)%s' % (v, h32(v), note(v))
    return json.dumps(v) + note(v)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('old', nargs='?'); ap.add_argument('new', nargs='?')
    ap.add_argument('--max', type=int, default=40); ap.add_argument('--block'); ap.add_argument('--summary', action='store_true')
    ap.add_argument('--text'); ap.add_argument('--json'); ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')   # Windows consoles default to cp1252
    if a.selftest: return selftest()
    if a.text: TEXT.update(pickle.load(open(a.text, 'rb'))[0])
    res = diff_saves(a.old, a.new, set(a.block.split(',')) if a.block else None)
    if a.json: json.dump([(h, r) for h, r in res if r], open(a.json, 'w'), default=str)
    tot = {}
    for k, (h, rec) in enumerate(res):
        if not rec: continue
        c = {x: sum(1 for r in rec if r[1] == x) for x in ('chg', 'add', 'del')}
        tot[CAT.get(h, '?')] = tot.get(CAT.get(h, '?'), 0) + len(rec)
        print('== %s %s [%s]: %d changed, %d added, %d removed leaves' % (h, NAMES.get(h, h), CAT.get(h, '?'), c['chg'], c['add'], c['del']))
        if a.summary: continue
        for p, kind, x, y in rec[:a.max]:
            if kind == 'chg': print('   ~ %s: %s -> %s' % (p, fmt(x), fmt(y)))
            elif kind == 'add': print('   + %s: %s' % (p, fmt(y)))
            else: print('   - %s: %s' % (p, fmt(x)))
        if len(rec) > a.max: print('   ... %d more' % (len(rec) - a.max))
    print('changed blocks: %d of %d; leaves per category: %s' % (sum(1 for _, r in res if r), len(res), tot))

def selftest():
    D = Diff()
    old = {'$0xaaaaaaaa': [{'$0xe30a73b2': 5, 'n': 1}, {'$0xe30a73b2': 9, 'n': 1}],
           'k': {'$content': 'int_array', '$data': [10, 20, 30]}, 'v': {'$content': 'char_array', '$data': [0, 0, 1]},
           'f': {'$data': '0x00000001'}, 's': [1, 2, 3]}
    new = {'$0xaaaaaaaa': [{'$0xe30a73b2': 3, 'n': 1}, {'$0xe30a73b2': 5, 'n': 2}],      # 9 removed, 3 added, 5 changed
           'k': {'$content': 'int_array', '$data': [5, 10, 20, 30]}, 'v': {'$content': 'char_array', '$data': [7, 0, 9, 1]},
           'f': {'$data': '0x00000002'}, 's': [1, 3]}
    D.walk(old, new, '')
    got = sorted((p, k) for p, k, _, _ in D.rec)
    want = sorted([('/#aaaaaaaa[Id=9]/Id', 'del'), ('/#aaaaaaaa[Id=9]/n', 'del'), ('/#aaaaaaaa[Id=3]/Id', 'add'),
                   ('/#aaaaaaaa[Id=3]/n', 'add'), ('/#aaaaaaaa[Id=5]/n', 'chg'), ('{k=5}', 'add'), ('{k=20}/v', 'chg'),
                   ('/f', 'chg'), ('/s[-1]', 'del')])
    assert got == want, (got, want)
    print('selftest ok')

if __name__ == '__main__': main()

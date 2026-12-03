# Tables built on the constant sweep (run scripts_sweep.py first):
#   python -I scripts_tables.py [SP]
# Writes into SP/wf1/scripts/:
#   prognames.json   program hash -> script name (joaat(name) == program hash at file +0x10; names from the vicerpf
#                    name list %LOCALAPPDATA%/vicerpf/names.txt, which holds names only, no game data)
#   summary.tsv      one row per program: name, instructions, hits per kind (code immediates / data words)
#   missions.tsv     one row per program that has a "mission info" function (the function that stores the program's
#                    own name hash at +4 of its info struct): 5-cell struct = mission class (mission id +16, first
#                    stage +8, layout +0, audio +20), 4-cell struct = event / intro script (mission id +12),
#                    plus the flow content ids (node property 1abb5826) the program holds and the
#                    flow nodes carrying those content ids
#   contentids.tsv   content id -> flow nodes (type 8ea8f71f), programs that hold it as an immediate
import sys, os, json, struct, pickle, collections
import numpy as np

SP = sys.argv[1] if len(sys.argv) > 1 else r'H:\GTA6\research-scratch'
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(SP, 're-vm'))
import vm
OUT = os.path.join(SP, 'wf1', 'scripts')

def joaat(s):
    h = 0
    for c in s.encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff

def name_hashes(want):
    """joaat(name) for every name of the vicerpf list -> {hash: name} restricted to `want`"""
    out = {}
    p = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'vicerpf', 'names.txt')
    if not os.path.exists(p): return out
    for l in open(p, encoding='utf-8', errors='replace'):
        s = l.split('\t')[0].strip().lower()
        if s:
            h = joaat(s)
            if h in want: out.setdefault(h, s)
    return out

def mission_info(P):
    """-> {field offset: constant} of the struct built by the function that stores the program's own hash at +4"""
    ins = list(P.walk()); own = P.hash
    for k, (o, c, n, ops) in enumerate(ins):
        if c == 46 and struct.unpack_from('<I', ops)[0] == own:
            # function bounds: back to ENTER, forward to return
            a = k
            while a > 0 and ins[a][1] not in (131, 132, 398): a -= 1
            b = k
            while b < len(ins) - 1 and vm.KIND[ins[b][1]] != 'R': b += 1
            f = {}
            for j in range(a, b):
                oc, cc, _, op2 = ins[j]
                if cc in (45, 46) or 33 <= cc <= 42:
                    v = struct.unpack_from('<I', op2)[0] if cc == 46 else (op2[0] if cc == 45 else cc - 33)
                    st = [(ins[m][3][0], ins[m][1]) for m in range(j + 1, min(j + 9, b + 1)) if ins[m][1] in (113, 115)]
                    if cc == 46 and len(st) >= 2 and st[0] == (0, 115) and st[1][1] == 115: f[st[1][0]] = v
                    elif cc != 46 and st and ins[j + 1][1] in (113, 115): f[st[0][0]] = v
            if f.get(4) == own: return ins[a][0], f, (ins[b][3][0] if ins[b][1] == 146 else 0)
    return None

def main():
    R = json.load(open(os.path.join(OUT, 'consthits.json')))
    ix = json.load(open(os.path.join(SP, 're-vm', 'index.json')))
    A = json.load(open(os.path.join(SP, 'a47.json')))
    tx, _ = pickle.load(open(os.path.join(SP, 'alltext.pkl'), 'rb'))
    N = A['#e492ee45']; col = A['#eab9e422']['#16262cbf']['1abb5826']
    nodes_of = collections.defaultdict(list)
    for n, v in col.items(): nodes_of[v].append(int(n))
    lf = set()
    try: lf = {int(x, 16) for x in open(os.path.join(SP, 'lf-live.txt')).read().split()}
    except OSError: pass
    progh = {v['hash']: f for f, v in ix.items()}
    J = json.load(open(os.path.join(SP, 'm52.json')))
    comp = {int(e['#a3a8a292'], 16) for e in J['#cc1e1c91'].values()} - {0}
    nm = name_hashes(set(progh) | comp | set(col.values()))
    json.dump({'%08x' % h: nm[h] for h in sorted(progh) if h in nm}, open(os.path.join(OUT, 'prognames.json'), 'w'), indent=0)
    pname = lambda h: nm.get(h, '')
    ML = {int(k, 16): v for k, v in R['meta']['labels']['mission'].items()}
    idname = lambda h: ML.get(h) or nm.get(h) or ''
    # ---- summary
    kinds = list(R['meta']['kinds'])
    with open(os.path.join(OUT, 'summary.tsv'), 'w', encoding='utf-8') as f:
        f.write('file\thash\tname\tinstr\t' + '\t'.join('code_' + k for k in kinds) + '\t' + '\t'.join('data_' + k for k in kinds) + '\n')
        for fn, r in R['programs'].items():
            c = collections.Counter(); d = collections.Counter()
            for off, op, i, val, ks in r['code']:
                if op in (46, 47, 48, 50, 235, 236):
                    for k in ks: c[k] += 1
            for o, val, sec, al, ks in r['data']:
                for k in ks: d[k] += 1
            f.write(f"{fn}\t{r['hash']}\t{pname(int(r['hash'], 16))}\t{r['ninstr']}\t" + '\t'.join(str(c[k]) for k in kinds) + '\t'
                    + '\t'.join(str(d[k]) for k in kinds) + '\n')
    # ---- content ids per program (from the saved immediates)
    z = np.load(os.path.join(OUT, 'consts.npz'))
    cv = np.array(sorted(nodes_of), np.uint32)
    m = np.isin(z['val'], cv)
    cid_by_prog = collections.defaultdict(collections.Counter); progs_of = collections.defaultdict(collections.Counter)
    files = [str(x) for x in z['files']]
    for p, v in zip(z['prog'][m].tolist(), z['val'][m].tolist()):
        h = ix[files[p]]['hash']; cid_by_prog[h][v] += 1; progs_of[v][h] += 1
    with open(os.path.join(OUT, 'contentids.tsv'), 'w', encoding='utf-8') as f:
        f.write('content_id\tname\tnodes(*=active in Lab Fees save)\tprograms holding it (x sites)\n')
        for v in sorted(nodes_of):
            f.write('%08x\t%s\t%s\t%s\n' % (v, idname(v), ' '.join('%08X%s' % (n, '*' if n in lf else '') for n in nodes_of[v]),
                    ' '.join(f"{pname(h) or '%08x' % h}x{c}" for h, c in progs_of[v].most_common())))
    # ---- mission info
    rows = []
    for fn in vm.all_programs():
        P = vm.Program(os.path.join(vm.SCR, fn))
        mi = mission_info(P)
        if not mi: continue
        off, f, cells = mi
        # two layouts: 5 cells = mission class (id at +16, audio +20); 4 cells = event / intro script (id at +12, audio +16)
        if cells == 4: f = {0: f.get(0, 0), 8: f.get(8, 0), 16: f.get(12, 0), 20: f.get(16, 0), 28: f.get(20, 0), 24: f.get(24, 0)}
        mid = f.get(16, 0)
        cids = [v for v in cid_by_prog.get(P.hash, {}) if 1]
        rows.append(dict(file=fn, hash='%08x' % P.hash, name=pname(P.hash), info_func='%x' % off, cells=cells, mission='%08x' % mid,
                         mission_id=idname(mid), title=tx.get(mid, ''), layout='%08x' % f.get(0, 0), first_stage='%08x' % f.get(8, 0),
                         audio='%08x' % f.get(20, 0), f24='%08x' % f.get(24, 0), f28=f.get(28, 0), f32=f.get(32, 0),
                         content_ids=['%08x' % v for v in cids],
                         nodes=['%08X%s' % (n, '*' if n in lf else '') for v in cids for n in nodes_of[v]]))
    json.dump(rows, open(os.path.join(OUT, 'missions.json'), 'w'), indent=0)
    with open(os.path.join(OUT, 'missions.tsv'), 'w', encoding='utf-8') as f:
        f.write('script\tprogram\tinfo_func\tmission_hash\tmission_id\ttitle\tfirst_stage\taudio\tf28\tf32\tcontent_ids\tnodes\n')
        for r in sorted(rows, key=lambda r: r['name']):
            f.write('\t'.join(str(x) for x in (r['name'], r['hash'], r['info_func'], r['mission'], r['mission_id'], r['title'], r['first_stage'],
                    r['audio'], r['f28'], r['f32'], ' '.join(r['content_ids']), ' '.join(r['nodes']))) + '\n')
    withm = [r for r in rows if r['mission'] != '00000000']
    print(len(nm), 'names;', sum(1 for h in progh if h in nm), 'of', len(progh), 'programs named')
    print(len(rows), 'programs with a mission-info function;', len(withm), 'with a non-zero mission id;',
          len({r['mission'] for r in withm}), 'distinct ids;', sum(1 for r in withm if r['title']), 'with a title text')
    lab = [r for r in rows if r['mission'] == '2d7d2164']
    assert {r['name'] for r in lab} == {'keysbossshoprent', 'keysbossshoprentintro'}, lab     # self-check: Lab Fees
    print('Lab Fees:', [(r['name'], r['content_ids'], r['nodes']) for r in lab])

if __name__ == '__main__':
    main()

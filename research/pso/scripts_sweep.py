# Constant sweep over all script programs: which program holds which flow / content id.
#   python -I scripts_sweep.py [SP]        (SP = scratch folder root; default below.  ~3 min, one process)
# Reads SP/a47.json, m52.json, alltext.pkl, re-vm/vm.py (loader + opcode lengths), REPO/missiontext.json etc.
# Writes SP/wf1/scripts/consthits.json (+ consts.npz = every 32-bit immediate of every program, for later tools).
# What is swept, per program:
#   code  = every 4-byte window of every instruction's DECODED operand bytes (so no opcode knowledge is assumed;
#           the opcode + operand index of each hit is recorded) and the 8-byte immediates of push.i64 (op 48);
#   data  = every u32 of the file outside the code section, at all 4 byte alignments (alignment recorded);
#   strs  = ASCII / UTF-16 strings outside code whose joaat (lowercase) is a target, or that equal a mission id.
# "decoy" = the same sweep with every target scrambled by a fixed bijection: the false-positive yardstick.
import sys, os, json, struct, pickle, re, collections
import numpy as np

SP = sys.argv[1] if len(sys.argv) > 1 else r'H:\GTA6\research-scratch'
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(SP, 're-vm'))
import vm

OUT = os.path.join(SP, 'wf1', 'scripts')
LEN = np.array(vm.LEN, np.int64)
KEY = np.array(vm.KA + vm.KB, np.uint8)
RAWOP = [(r * vm.MUL) & 0xFFFF for r in range(65536)]
RAWLEN = [vm.LEN[c] if c < 530 else 0 for c in RAWOP]
PORTS = dict(e1c0e231='pass', **{'894a7a12': 'fail', '362e5b2f': 'completed', '84b14d71': 'activated', '19759604': 'unlocked',
             '304d4edd': 'continue', '44db7dcc': 'read', 'aa19692e': 'received', 'bc3baa01': 'option1', 'ce764e76': 'option2',
             '35749c75': 'option3', '46dd3f46': 'option4', 'f9c1a50c': 'option5'})

def joaat(s):
    h = 0
    for c in s.encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff

def mission_ids():
    """every mission / script id string we know -> set of sources"""
    ids = collections.defaultdict(set)
    mt = json.load(open(os.path.join(REPO, 'missiontext.json'), encoding='utf-8'))
    for k, v in mt.items(): ids[v[0]].add('missiontext')
    for fn in ('missions.txt', 'missions-scripts.txt', 'missionorder.txt'):
        for l in open(os.path.join(REPO, fn), encoding='utf-8'):
            if l.startswith(('#', '==')): continue
            for w in l.split(): ids[w].add(fn)
    return ids

def targets():
    """kind -> {u32 value: label}"""
    A = json.load(open(os.path.join(SP, 'a47.json'))); J = json.load(open(os.path.join(SP, 'm52.json')))
    T = collections.OrderedDict()
    T['node'] = {int(k): '' for k in A['#e492ee45']}
    T['reg'] = {int(k, 16): '' for k in J['#cc1e1c91']}
    T['comp'] = {int(e['#a3a8a292'], 16): '' for e in J['#cc1e1c91'].values() if int(e['#a3a8a292'], 16)}
    mi = mission_ids()
    T['mission'] = {joaat(s): s for s in mi}
    T['mission_desc'] = {joaat(s + '_desc'): s + '_desc' for s in mi}
    T['offer'] = {0xbc09a269: "Collect Mandy's Rent", 0x173f4bae: 'Go See Cal'}
    T['prop'] = {int(p, 16): t for t, col in A['#eab9e422'].items() for p in col}
    T['ptype'] = {int(t[1:], 16): '' for t in A['#eab9e422']}
    # content ids = values of node property 1abb5826 (the 498 nodes of type 8ea8f71f): the flow <-> script bridge
    T['contentid'] = {v: '' for v in A['#eab9e422']['#16262cbf']['1abb5826'].values()}
    T['port'] = {int(k, 16): v for k, v in PORTS.items()}
    T['regtype'] = {int(e['#8cb8773d'], 16): '' for e in J['#cc1e1c91'].values()}
    nt = {int(n['#3165b05d'], 16) for n in A['#e492ee45'].values()}
    T['ntype_lo'] = {t & 0xffffffff: '%016x' % t for t in nt}
    T['ntype_hi'] = {t >> 32: '%016x' % t for t in nt}
    for k in T: T[k].pop(0, None)
    return T, nt

def scramble(v):   # fixed bijection on u32 (odd multiplier + xor): decoy targets
    return ((v * 0x9E3779B1) & 0xffffffff) ^ 0x5bd1e995

def walk(P):
    """-> offs (code-relative), ops, lens as numpy arrays; dec = code with operand bytes decoded"""
    d = P.d; o = P.code; end = o + P.codesize; offs = []; ap = offs.append; RL = RAWLEN
    while o < end:
        n = RL[d[o] | (d[o + 1] << 8)]
        assert n, 'undecodable at %x' % (o - P.code)
        ap(o); o += n
    assert o == end
    code = np.frombuffer(d, np.uint8, P.codesize, P.code)
    offs = np.array(offs, np.int64) - P.code
    raw = code[offs].astype(np.uint32) | (code[offs + 1].astype(np.uint32) << 8)
    ops = ((raw * vm.MUL) & 0xFFFF).astype(np.int64)
    assert P.obf, 'plain program: add the non-obfuscated path'
    lens = LEN[ops]
    dec = code.copy()
    for i in range(16):
        idx = offs[lens > 2 + i] + 2 + i
        dec[idx] = (code[idx] ^ KEY[i]) * np.uint8(vm.BMUL)
    return offs, ops, lens, dec

def u32at(buf, pos):
    b = buf
    return (b[pos].astype(np.uint32) | (b[pos + 1].astype(np.uint32) << 8) | (b[pos + 2].astype(np.uint32) << 16)
            | (b[pos + 3].astype(np.uint32) << 24))

STR_A = re.compile(rb'[\x20-\x7e]{3,64}')
STR_W = re.compile(rb'(?:[\x20-\x7e]\x00){3,64}')

def main():
    os.makedirs(OUT, exist_ok=True)
    T, ntypes = targets()
    allv = np.array(sorted({v for d in T.values() for v in d}), np.uint32)
    kinds_of = collections.defaultdict(list)
    for k, d in T.items():
        for v in d: kinds_of[v].append(k)
    dec_of = collections.defaultdict(list)          # decoy value -> kinds
    for k, d in T.items():
        for v in d:
            s = scramble(v)
            if s not in kinds_of: dec_of[s].append(k)
    decv = np.array(sorted(dec_of), np.uint32)
    nt64 = np.array(sorted(ntypes), np.uint64)
    mids = mission_ids()
    res = {}; decoy = collections.Counter(); totals = collections.Counter()
    cst_prog = []; cst_off = []; cst_op = []; cst_val = []       # all push.i32 / push.f32 immediates
    files = vm.all_programs()
    for fi, f in enumerate(files):
        P = vm.Program(os.path.join(vm.SCR, f))
        offs, ops, lens, dec = walk(P)
        r = dict(hash='%08x' % P.hash, ninstr=int(len(offs)), code=[], code64=[], data=[], strs=[])
        totals['instr'] += len(offs)
        # --- code: all 4-byte operand windows
        for i in range(13):
            m = lens >= 6 + i
            if not m.any(): continue
            pos = offs[m] + 2 + i
            v = u32at(dec, pos)
            totals['windows'] += len(v)
            if i == 0:
                c46 = (ops[m] == 46) | (ops[m] == 47)
                cst_prog.append(np.full(int(c46.sum()), fi, np.int32)); cst_off.append(offs[m][c46].astype(np.int32))
                cst_op.append(ops[m][c46].astype(np.int16)); cst_val.append(v[c46])
            h = np.nonzero(np.isin(v, allv))[0]
            for j in h:
                val = int(v[j])
                r['code'].append([int(offs[m][j]), int(ops[m][j]), i, '%08x' % val, kinds_of[val]])
            for j in np.nonzero(np.isin(v, decv))[0]:
                for k in dec_of[int(v[j])]: decoy['code', int(ops[m][j]), i, k] += 1
        # --- code: 64-bit immediates (node type hashes)
        m = ops == 48
        if m.any():
            pos = offs[m] + 2
            v64 = u32at(dec, pos).astype(np.uint64) | (u32at(dec, pos + 4).astype(np.uint64) << np.uint64(32))
            for j in np.nonzero(np.isin(v64, nt64))[0]:
                r['code64'].append([int(offs[m][j]), '%016x' % int(v64[j])])
        # --- everything outside code, all alignments
        d = P.d; n = len(d)
        arr = np.frombuffer(d, np.uint8)
        dlo, dhi = P.data or 0, (P.data or 0) + P.datasize
        for al in range(4):
            w = np.frombuffer(d, '<u4', (n - al) // 4, al)
            fo = np.arange(len(w), dtype=np.int64) * 4 + al
            out = (fo + 4 <= P.code) | (fo >= P.code + P.codesize)
            totals['data_u32_al%d' % al] += int(out.sum())
            for j in np.nonzero(np.isin(w, allv) & out)[0]:
                val = int(w[j]); o = int(fo[j])
                r['data'].append([o, '%08x' % val, 'data' if dlo <= o < dhi else 'hdr', al, kinds_of[val]])
            for j in np.nonzero(np.isin(w, decv) & out)[0]:
                for k in dec_of[int(w[j])]: decoy['data', al, k] += 1
        # --- strings outside code
        for rx, wide in ((STR_A, 0), (STR_W, 1)):
            for seg_lo, seg_hi in ((0, P.code), (P.code + P.codesize, n)):
                for mt in rx.finditer(d, seg_lo, seg_hi):
                    s = mt.group().decode('utf-16-le' if wide else 'ascii')
                    hv = joaat(s.lower())
                    ks = list(kinds_of.get(hv, []))
                    if s.lower() in mids: ks.append('mission_str')
                    if ks: r['strs'].append([mt.start(), s, '%08x' % hv, wide, ks])
        res[f] = r
        if fi % 50 == 0: print(fi, f, len(r['code']), len(r['data']), len(r['strs']), file=sys.stderr, flush=True)
    np.savez_compressed(os.path.join(OUT, 'consts.npz'), prog=np.concatenate(cst_prog), off=np.concatenate(cst_off),
                        op=np.concatenate(cst_op), val=np.concatenate(cst_val), files=np.array(files))
    meta = dict(kinds={k: len(v) for k, v in T.items()}, totals=dict(totals),
                decoy={'/'.join(map(str, k)): v for k, v in sorted(decoy.items(), key=str)},
                labels={k: {'%08x' % v: l for v, l in d.items() if l} for k, d in T.items()},
                note='code hit = [code offset, opcode, operand byte index, value, kinds]; data hit = [file offset, value, '
                     'section, alignment, kinds]; strs = [file offset, string, joaat, utf16?, kinds]')
    json.dump(dict(meta=meta, programs=res), open(os.path.join(OUT, 'consthits.json'), 'w'))
    print('done', dict(totals))

if __name__ == '__main__':
    main()

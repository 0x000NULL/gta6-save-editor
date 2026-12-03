# Which scriptlayout .zmt (scriptdata_story000_final) holds which flow content ids / mission ids / ports.
# Layout entry name = "scriptlayout/<script name>", file name = MurmurHash3 x64-128 low 64 (seed 0) of that name.
import sys, os, json, struct, glob, collections
import numpy as np
SP = os.environ.get('GTA6_SP', r'H:\GTA6\research-scratch')   # scratch folder root (env GTA6_SP overrides)
M64 = (1 << 64) - 1
def rotl(x, r): return ((x << r) | (x >> (64 - r))) & M64
def fmix(k):
    k ^= k >> 33; k = (k * 0xff51afd7ed558ccd) & M64; k ^= k >> 33; k = (k * 0xc4ceb9fe1a85ec53) & M64; return k ^ (k >> 33)
def name64(s, seed=0):
    d = s.lower().encode(); n = len(d); h1 = h2 = seed; c1 = 0x87c37b91114253d5; c2 = 0x4cf5ad432745937f
    for i in range(0, n - n % 16, 16):
        k1, k2 = struct.unpack_from('<QQ', d, i)
        k1 = (k1 * c1) & M64; k1 = rotl(k1, 31); k1 = (k1 * c2) & M64; h1 ^= k1
        h1 = rotl(h1, 27); h1 = (h1 + h2) & M64; h1 = (h1 * 5 + 0x52dce729) & M64
        k2 = (k2 * c2) & M64; k2 = rotl(k2, 33); k2 = (k2 * c1) & M64; h2 ^= k2
        h2 = rotl(h2, 31); h2 = (h2 + h1) & M64; h2 = (h2 * 5 + 0x38495ab5) & M64
    t = d[n - n % 16:]; k1 = k2 = 0
    for i in range(len(t) - 1, 7, -1): k2 ^= t[i] << ((i - 8) * 8)
    if len(t) > 8: k2 = (k2 * c2) & M64; k2 = rotl(k2, 33); k2 = (k2 * c1) & M64; h2 ^= k2
    for i in range(min(len(t), 8) - 1, -1, -1): k1 ^= t[i] << (i * 8)
    if t: k1 = (k1 * c1) & M64; k1 = rotl(k1, 31); k1 = (k1 * c2) & M64; h1 ^= k1
    h1 ^= n; h2 ^= n; h1 = (h1 + h2) & M64; h2 = (h2 + h1) & M64; h1 = fmix(h1); h2 = fmix(h2)
    return (h1 + h2) & M64
assert name64('scriptlayout/keysbossshoprent') == 0x3941D9F6E59C7BDC and name64('story000') == 0x047E6E6147FA3186
if __name__ == '__main__':
    A = json.load(open(os.path.join(SP, 'a47.json'))); col = A['#eab9e422']['#16262cbf']['1abb5826']
    nodes = collections.defaultdict(list)
    for n, v in col.items(): nodes[v].append('%08X' % int(n))
    names = json.load(open(os.path.join(SP, 'wf1/scripts/prognames.json')))
    lay = {'%016x' % name64('scriptlayout/' + n): n for n in names.values()}
    R = json.load(open(os.path.join(SP, 'wf1/scripts/consthits.json')))
    mis = {int(k, 16): v for k, v in R['meta']['labels']['mission'].items()}
    ports = {int(k, 16): v for k, v in R['meta']['labels']['port'].items()}
    cv = np.array(sorted(nodes), np.uint32); mv = np.array(sorted(mis), np.uint32); pv = np.array(sorted(ports), np.uint32)
    out = {}; named = 0
    files = glob.glob(os.path.join(SP, 'rpf-story000_script/story000_script.rpf/0f31641f422ecb7c.rpf/*.zmt'))
    for p in files:
        d = open(p, 'rb').read(); fn = os.path.basename(p)[:16]; named += fn in lay
        w = np.frombuffer(d, '<u4', len(d) // 4)
        c = sorted(set(w[np.isin(w, cv)].tolist())); m = sorted(set(w[np.isin(w, mv)].tolist())); pp = sorted(set(w[np.isin(w, pv)].tolist()))
        if c or m or pp: out[fn] = dict(layout=lay.get(fn, '?'), content=['%08x' % x for x in c], nodes=[n for x in c for n in nodes[x]],
                                        missions=[mis[x] for x in m], ports=[ports[x] for x in pp])
    json.dump(out, open(os.path.join(SP, 'wf1/scripts/layouts.json'), 'w'), indent=0)
    print(len(files), 'zmt files;', named, 'are scriptlayout/<program name>;', len(out), 'hold content ids / mission ids / ports (4-aligned words)')
    for fn, r in sorted(out.items(), key=lambda kv: kv[1]['layout']):
        if r['content'] or r['ports']: print(f"{r['layout']:40s} content {r['content']} nodes {r['nodes']} missions {r['missions']} ports {r['ports']}")

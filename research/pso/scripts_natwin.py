# shortlist: natives called shortly after a completion-id / mission-id constant push (window heuristic)
import sys, os, json, struct, collections, bisect
import numpy as np
SP = os.environ.get('GTA6_SP', r'H:\GTA6\research-scratch')   # scratch folder root (env GTA6_SP overrides)
sys.path.insert(0, os.path.join(SP, 're-vm'))
import vm
R = json.load(open(os.path.join(SP, 'wf1/scripts/consthits.json')))
NAT = {int(v['rva'], 16): k for k, v in json.load(open(vm.NATJSON))['natives'].items()}
names = json.load(open(os.path.join(SP, 'wf1/scripts/prognames.json')))
res = collections.defaultdict(list)
for f, r in R['programs'].items():
    hits = sorted((h[0], h[3], h[4]) for h in r['code'] if h[1] in (46,) and ('comp' in h[4] or 'mission' in h[4]))
    if not hits: continue
    P = vm.Program(os.path.join(vm.SCR, f))
    ins = list(P.walk())
    offs = [i[0] for i in ins]
    for off, val, ks in hits:
        k = bisect.bisect_left(offs, off)
        # scan forward up to 12 instructions, stop at control flow
        for j in range(k + 1, min(k + 13, len(ins))):
            o, c, n, ops = ins[j]
            if c == 139:
                h, ac, rc = struct.unpack_from('<IBB', ops)
                res[NAT.get(h, hex(h))].append((r['hash'], off, o, j - k, ac, rc, val))
                break
            if vm.KIND[c] in 'RJT' or c in (133, 134, 135, 136, 137, 140): break
rows = sorted(res.items(), key=lambda kv: -len(kv[1]))
for n, l in rows:
    progs = collections.Counter(x[0] for x in l)
    print(f'{n:45s} sites={len(l):4d} progs={len(progs):3d} argc/ret={l[0][4]}/{l[0][5]} dist={collections.Counter(x[3] for x in l).most_common(3)} top={[(names.get(p,p),c) for p,c in progs.most_common(3)]}')
json.dump({n: l for n, l in rows}, open(os.path.join(SP, 'wf1/scripts/natwin.json'), 'w'))

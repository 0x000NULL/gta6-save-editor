# xref census of an interface/type's virtual slots: python -I scripts_xr.py <module hash> <type idx>
import sys, os, pickle, collections, json
SP = os.environ.get('GTA6_SP', r'H:\GTA6\research-scratch')   # scratch folder root (env GTA6_SP overrides)
DB = pickle.load(open(os.path.join(SP, 're-vm', 'xrefs.pkl'), 'rb'))
names = json.load(open(os.path.join(SP, 'wf1/scripts/prognames.json')))
H = int(sys.argv[1], 16); T = int(sys.argv[2])
rows = sorted((k[3], v) for k, v in DB.items() if k[0] == 'virt' and k[1] == H and k[2] == T)
for slot, sites in rows:
    c = collections.Counter(names.get('%08x' % h, '%08x' % h) for h, o in sites)
    print(f's{slot}: {len(sites)} sites in {len(c)} programs', c.most_common(6))
for kind in ('newobj', 'box', 'cast', 'newstruct'):
    s = DB.get((kind, H, T), [])
    if s: print(kind, len(s), collections.Counter(names.get('%08x' % h, '%08x' % h) for h, o in s).most_common(5), [hex(o) for h, o in s[:5]])

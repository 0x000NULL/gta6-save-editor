# save_guidcheck.py - checks, in every dump on disk, that the saved content GUID set ($0x93206268) is exactly the
# f22c0512 GUIDs of 587765de nodes, and that no in-progress content node's GUID is in it. Run from the scratch folder.
# every saved content GUID ($0x93206268) vs the f22c0512 GUID of 587765de nodes and of in-progress content nodes
import sys, glob
sys.path.insert(0, r'C:/src/gta6-save-editor/research/pso')
import save_apply as SA
G = SA.Graph()
f22 = G.P['f22c0512']
by = {}
for n, g in f22.items(): by.setdefault(g, []).append(n)
for p in sorted(glob.glob('flow/*.json') + glob.glob('wf1/save/dumps/*.json') + ['cur.json', 'auto-new.json']):
    try: st = SA.load(p)
    except Exception as e: print(p, 'skip', type(e).__name__); continue
    gs = [g for g in st['guids'] if int(g, 16)]
    to587 = sum(1 for g in gs if any(G.ty(n) == '587765de' for n in by.get(g, [])))
    actg = {f22[n] for n in st['inp'] if n in f22}
    print('%-28s guids %2d -> 587765de node %2d; in-progress content nodes %3d, their GUIDs in the set %d' % (p.split('/')[-1], len(gs), to587, len(actg), len(actg & set(gs))))

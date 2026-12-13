# storyflow_build.py - writes storyflow.json, the data storyskip.js runs on (the story skip of the editor and test/mkskip.js).
#   python -I research/pso/storyflow_build.py <SP> <out storyflow.json>
# Game-derived, never committed (README). Inputs: SP/a47.json (graph), SP/wf1/branch/props.json + guidinfo.json (node
# properties, content name / kind), SP/wf1/structure/store2.json (component properties), SP/alltext.pkl (titles),
# SP/wf1/assets/other/87b4d574e51be485.json (the offer definitions: titles the content name has no text for),
# SP/wf1/ch2entry/completion_filter.json (T3985.v5 whitelist), research/pso/flowfacts.json (behaviours),
# research/pso/fullchain.json (the 91-step chain Lab Fees -> end), research/pso/storydeps.json (what each mission needs),
# missiontext.json / missionorder.txt (ids, titles, chapter names).
# The graph part holds exactly what runner_sim.Graph and mapdata_deps.G read; the build asserts that against both.
import json, os, sys, uuid, collections
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import runner_sim as RS, mapdata_deps as MD

# Hook T3985.v7 (wf1/passwriter/f_10aa55.asm, saverules.json 'completion'): extra completion ids a pass inserts.
BACKFILL = {'3c9b93b4': ['e48c934a', '2d7d2164', '5ae70594', '21d03e4f', 'c8513199', '10be4c94', '420623af', '0094c57a', 'eab842ac']}
OCEAN_BEACH = ['2625203a', '32367abd']   # inserts f17f1279, ae78970f unless de5b4ebf / ae78970f, 3ad0562c unless 3ad0562c / d3fdd3be, c90e04b5
STAT_FREEZE = '9530ab91'                 # stat 702d5a0c never changes once it holds this ('The End of the Road')
NO_DISCOVERY = ['f59bc26a', '3c9b93b4',   # passed live, the game never gave them a Discovery entry (savetruth.md 3)
                '04914e8d', '0044803f', '9530ab91']  # the game dropped their 0x1c0 entry at load (autosaves after loading the end candidates)
# 'The End of the Road' is three contents played in a row; ending A / B parts are alternatives of one step (fullsim.SPLIT)
END_PARTS = [[0x79791CD0, 0x35697AD2], [0x5CBA76FA, 0x0057BCB7], [0x90F3F919, 0x69F1DEC8]]
# Walkthrough story missions the chain does not need (fullchain.md 7) but a player plays: without them the skip lets
# Ambulance Chaser time out into its aftermath version and Caught Slipping's window close (found by the engine build,
# 2026-12-02). Inserted next to the given chain node; the planner passes them when they are reachable, else skips them.
EXTRAS = [('mtl_ambul', 'before', 0x33EE17F7), ('bil_red', 'after', 0x85AD5E13)]
HOLDERS = {1: 0x8659041E, 2: 0x4AEDFD61, 3: 0xB1AB75F7, 4: 0x277C6B1E, 5: 0xB1392FE7}       # dd87b432 FlowChapterN
COMPLETE = {1: 0x5976C7C5, 2: 0x147834F3, 3: 0x955AE9AF, 4: 0xF1BDF914, 5: 0xE53DEC41}      # fea4e5f0 FlowChapterNComplete
END, EPILOGUE, FINAL = 0xE53DEC41, 0x9897C896, 0xF729F426
# component types whose save state the flow does not write (fullchain.md 4): reported when a skip stops in front of one
STATEFUL = {'8ea8f71f': 'objective', '3b9bf9ea': 'script key', 'b0e83671': 'heist state', 'd07db4dc': 'payment'}
# the load menu's mission index (header +0x154 bits 15-8) by stat 702d5a0c, read from game-written autosaves
# (tests-20261202: run-*, keep-*, cand-*, the real Gone Fishing autosave); Prologue 62131f35 -> 1 from the 2026-12-02 live notes
# only; int_cred 108 and Gear Up 119 from saverules.json; Taking Liberties (bil_boss) 92 from larp's own autosave
# (save-backups/larp-ch5free-autosave-20261207, +0x154 0x73C85C00). Just a Scratch 121 is left out: two of its nodes can
# hold the stat and the saves do not say which. The game's table (data file type 0x78, records {+8 index, +0xC stat};
# wf2/selfstart) was not found.
MENU_INDEX = {'62131f35': 1, '03da4607': 2, '2d7d2164': 5, 'c8513199': 8, '420623af': 18, '1a05c1ab': 20, 'f59bc26a': 21,
              '3c9b93b4': 22, '44457a80': 35, 'd1e3e73e': 36, '34a82283': 90, '74367573': 92, '98c85f2a': 108,
              'ab5b5242': 119, '9530ab91': 134, '3aa96629': 142}
GROUP = '#08be7788'
H = lambda x: '%08X' % x


def awards():
    # cash the flow's award nodes hand out when they run (SP/wf2/rewards/tools/awardnodes.json: node -> award from
    # catalog_awards_sp.zmt; Cash = item 7c407083). Payment nodes (d07db4dc) take money and are left out.
    f = os.path.join(SP_DIR, 'wf2', 'rewards', 'tools', 'awardnodes.json')
    if not os.path.exists(f): return {}
    out = {}
    for n, x in json.load(open(f, encoding='utf-8')).items():
        if x['type'] == 'd07db4dc': continue
        q = sum(i['qty'] for i in (x.get('def_') or {}).get('items', []) if i['item'] == '7c407083')
        if q > 0: out[n.upper()] = q
    return out


def main(sp, out):
    global SP_DIR; SP_DIR = sp
    a47 = json.load(open(os.path.join(sp, 'a47.json')))
    rg = RS.Graph(os.path.join(sp, 'a47.json')); md = MD.G(sp)
    N = a47['#e492ee45']
    ids = sorted(int(k) for k in N); ix = {x: i for i, x in enumerate(ids)}
    types = sorted({v['#3165b05d'][:8] for v in N.values()}); ti = {t: i for i, t in enumerate(types)}
    ports = sorted({p for v in N.values() for p in v['#d9000d42']['#dfa67420']}); pi = {p: i for i, p in enumerate(ports)}
    ctypes = sorted({c['#3165b05d'][:8] for v in N.values() for c in v['#e7a3009e']['#e7a3009e']})
    ci = {c: i for i, c in enumerate(ctypes)}
    rows = []
    for x in ids:
        v = N[str(x)]; n = rg.n[x]
        assert n['ncomp'] == len(md.comps[x]) == len(n['comps'])
        # ports in the graph's own order (runner_sim takes the first one for some behaviours)
        o = [[pi[p], [ix[t] for t in l['#50c89589']], [ix[t] for t in l['#d8cbfcd9']]] for p, l in v['#d9000d42']['#dfa67420'].items()]
        rows.append([ti[v['#3165b05d'][:8]], v['#d9000d42']['#b5184450'], [ci[c] for c in md.comps[x]], o])
    # node properties the simulators read: runner_sim.Graph.prop (first group; GROUP when named), mapdata_deps.G.P (strings)
    props = {}
    for name, grp in [('6e4a88bf', None), ('e9806307', None), ('7bf6dc5f', None), ('1e720953', GROUP), ('0c00c098', GROUP),
                      ('98bab591', GROUP), ('e64e0807', GROUP)]:
        col = {}
        for x in ids:
            val = rg.prop(name, x, grp)
            if val is not None: col[ix[x]] = val & 0xffffffff if isinstance(val, int) else val
        props[name] = col
    ced = {}
    for x in ids:
        jn, pc = rg.n[x]['join_n'], md.P[x].get('ced85689')
        assert jn == pc, (H(x), jn, pc)       # the two sources agree; one column serves runner (join_n) and planner (need)
        if jn is not None: ced[ix[x]] = jn
    props['ced85689'] = ced
    # result tokens per (content node, port): mapdata_deps.tok_on_port (R10)
    tok = collections.defaultdict(dict)
    for (x, p), ts in md.tok_on_port.items():
        if ts: tok[ix[x]][p] = sorted(int(t, 16) for t in ts)
    guid = {ix[x]: str(uuid.UUID(bytes_le=bytes.fromhex(md.P[x]['f22c0512']))) for x in ids if md.T[x] == '587765de' and md.P[x].get('f22c0512')}
    # component properties (runner_sim.Graph.cprop): timer h/m/s and token per component index
    cprops = collections.defaultdict(dict)
    for x in ids:
        for i in range(rg.n[x]['ncomp']):
            for nm in ('hours', 'minutes', 'seconds', '6e4a88bf'):
                v = rg.cprop(nm if nm == '6e4a88bf' else '%08x' % RS.joaat(nm), i, x)
                if v is not None: cprops[nm]['%d:%d' % (i, ix[x])] = v
    beh = {t: {k: e[k] for k in ('mode', 'ports', 'kind1')} for t, e in rg.beh.items()}
    # content name / kind and titles
    content = {ix[x]: [h, k] for x, (h, k) in md.content.items() if h}
    MT = json.load(open(os.path.join(REPO, 'missiontext.json'), encoding='utf-8'))
    names = {}
    for x, (h, k) in md.content.items():
        if not h: continue
        m = MT.get(h); t = md.name(h)
        names[h] = [m[0], m[1]] if m else ['', t.strip('"') if t != h else '']
    # 88b7a27f rows: the game sets the row of the mission id with the same title when C has none (savetruth.md 4)
    by_title = collections.defaultdict(list)
    for h, m in MT.items(): by_title[m[1]].append(h)
    alias = {h: [a for a in by_title.get(t[1], []) if a != h] for h, t in names.items() if t[1] and by_title.get(t[1])}
    alias = {h: v for h, v in alias.items() if v}
    filt = json.load(open(os.path.join(sp, 'wf1', 'ch2entry', 'completion_filter.json')))

    # ---- the chain: fullchain.json's 91 results; a step = the content nodes with the same title (variants), the End of
    # the Road parts pair ending A with ending B. goalsim (storyskip's planner) passes ONE node of each step.
    FC = json.load(open(os.path.join(HERE, 'fullchain.json'), encoding='utf-8'))
    title = lambda x: md.name(md.content[x][0]) if md.content.get(x) and md.content[x][0] else H(x)
    groups = collections.defaultdict(list)
    for x in md.content:
        if md.T[x] in MD.CONTENT and md.content[x][0]: groups[(title(x), md.content[x][1])].append(x)
    chain = []
    for s in FC['steps']:
        x = int(s['node'], 16)
        part = next((p for p in END_PARTS + [[EPILOGUE]] if x in p), None)
        nodes = part if part else [x] + sorted(y for y in groups[(title(x), md.content[x][1])] if y != x)
        chain.append(dict(n=s['n'], nodes=[H(y) for y in nodes], code=s['code'], chapter=s['chapter'], title=s['title'],
                          id=s['id'] or '', kind=s['kind'], name=md.content[x][0], source=s['source'], key=title(x)))
    for mid, where, anchor in EXTRAS:
        x = next(y for y in md.mission_nodes() if MT.get(md.content[y][0], [''])[0] == mid)
        i = next(i for i, c in enumerate(chain) if H(anchor) in c['nodes']) + (where == 'after')
        chain.insert(i, dict(n=None, nodes=[H(x)], code=0, chapter=chain[i - (where == 'after')]['chapter'], title=names[md.content[x][0]][1],
                             id=mid, kind=md.content[x][1], name=md.content[x][0], source='walkthrough extra (not required)', key=title(x)))
    # cross-check against the chain the investigator played (scratch copy, optional)
    cc = os.path.join(sp, 'eg', 'fullchain', 'chain_ch2_end.json')
    if os.path.exists(cc):
        for st in json.load(open(cc, encoding='utf-8'))['steps'][:-1]:
            if st['content'] == '"The End of the Road"': continue
            got = next(c for c in chain if c['key'] == st['content'])
            assert sorted(got['nodes']) == sorted(n.split()[0] for n in st['nodes']), (st['content'], got['nodes'], st['nodes'])
    # ---- missions in flow order: chain missions at their step; others right after the last chain step they require
    SD = json.load(open(os.path.join(HERE, 'storydeps.json'), encoding='utf-8'))['nodes']
    pos = {}
    for i, c in enumerate(chain): pos.setdefault(c['key'], i)
    missions = []
    for x in md.mission_nodes():
        h, k = md.content[x]; d = SD.get(H(x), {})
        req = sorted(d.get('required_content', {}))
        inchain = next((i for i, c in enumerate(chain) if H(x) in c['nodes']), None)
        after = max([pos[r] for r in req if r in pos] or [-1])
        at = inchain if inchain is not None else after + 0.5
        ch = chain[inchain]['chapter'] if inchain is not None else (chain[min(after + 1, len(chain) - 1)]['chapter'] if after >= 0 else 1)
        missions.append(dict(node=H(x), name=h, id=names[h][0], title=names[h][1] or h, kind=k, chapter=ch, step=inchain,
                             at=at, nreq=len(req), req=req, reachable=d.get('reachable_from_new_game'), type=md.T[x]))
    # starts by itself: its launch-table row (2df2f9204443fc32.zdatb) has a main script and no intro script (SP/wf2/selfstart,
    # 14 of 14 seen in play); flow tasks fit the rule too, but for them it only means their script runs at once
    ssf = os.path.join(sp, 'wf2', 'selfstart', 'selfstart.json')
    if os.path.exists(ssf):
        ss = json.load(open(ssf, encoding='utf-8'))
        for m in missions: m['selfStart'] = bool(ss.get(m['node'], {}).get('selfStart')) and m['kind'] != 'flowtask'
    missions.sort(key=lambda m: (m['at'], m['nreq'], m['title'], m['node']))
    for i, m in enumerate(missions): m['order'] = i; del m['at']
    # no text under the content name: the in-mission title from the offer definitions' States (87b4d574e51be485.zmt,
    # findings/mission.md 1.2; it gives the known title for all 129 titled missions that have one). Set after the order,
    # so order and the title lookups of variants that share a title stay as they were. 38 missions.
    TK = json.load(open(os.path.join(sp, 'wf1', 'assets', 'other', '87b4d574e51be485.json'), encoding='utf-8'))['Tasks']
    for m in missions:
        if m['title'] != m['name']: continue
        st = [md.TX.get(int(v['#580b6596']['#e445dda4'], 16)) for v in TK.get(m['name'], {}).get('States', {}).values()]
        if st and st[0]: m['title'] = st[0]
    # chapter titles (walkthrough) and the first chain step of each chapter
    ct = [l[len('== story '):].strip() for l in open(os.path.join(REPO, 'missionorder.txt'), encoding='utf-8') if l.startswith('== story ')]
    chapters = []
    for n in range(1, 6):
        first = next((i for i, c in enumerate(chain) if c['chapter'] == n), None)
        chapters.append(dict(n=n, title=ct[n - 1] if n <= len(ct) else 'Chapter %d' % n, holder=H(HOLDERS[n]),
                             complete=H(COMPLETE[n]), token=H(rg.prop('7bf6dc5f', HOLDERS[n])).lower(),
                             completeToken=H(rg.prop('6e4a88bf', COMPLETE[n])).lower(), firstStep=first))
    blob = dict(v=1, about='storyskip data, made by research/pso/storyflow_build.py; game-derived, not committed',
                ids=ids, types=types, ports=ports, ctypes=ctypes, rows=rows, root=ix[rg.root], props=props, tok=tok,
                guid=guid, cprops=cprops, beh=beh, content=content, names=names, alias=alias, filt=filt,
                backfill=BACKFILL, oceanBeach=OCEAN_BEACH, statFreeze=STAT_FREEZE, noDiscovery=NO_DISCOVERY,
                chain=chain, missions=missions, chapters=chapters, end=H(END), epilogue=H(EPILOGUE), finalMission=H(FINAL),
                stateful=STATEFUL, menuIndex=MENU_INDEX, awards=awards())
    with open(out, 'w', encoding='ascii') as f: json.dump(blob, f, separators=(',', ':'), ensure_ascii=True)
    s = open(out).read(); assert '</' not in s and '<!--' not in s   # embeds in a <script> as is
    print('wrote %s: %d bytes, %d nodes, %d chain steps, %d missions' % (out, len(s), len(ids), len(chain), len(missions)))


if __name__ == '__main__':
    main(*sys.argv[1:3])

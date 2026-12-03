# Chapter markers of the story flow graph.  A FlowChapterN / FlowChapterNComplete tag is a joaat hash; the graph holds it as
#   * property 7bf6dc5f of a dd87b432 node        (port-less, stays active until terminated: "chapter N is running")
#   * property 6e4a88bf of a fea4e5f0 node        (token writer: writes the token, then continues)   [column store 1]
#   * property 6e4a88bf of a49269997/a46faa0e node (token test: cda832e2-style tests live in the component store 2)
# Prints, for each tag: the nodes holding it (type, incoming links one level up) and, if a save's active-node list is given,
# whether the node is active.   python -I assets_chapters.py <a47.json> <branch/props.json> <structure/store2.json> [<active ids file, hex words>]
# (props.json = REPO/research/pso/branch_props.py output, store2.json = structure_store2.py output).  stdlib only.
import sys, json, re, collections
def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff
tags = {'%08x' % joaat(n): n for n in ['FlowChapter%d' % i for i in range(1, 6)] + ['FlowChapter%dComplete' % i for i in range(1, 6)]
        + ['FlowIntroBoatChaseComplete', 'FlowMotelWakeUpComplete', 'FlowMotelGetPainkillersComplete', 'FlowJasonRecovered']}
N = json.load(open(sys.argv[1]))['#e492ee45']
active = set(int(x, 16) for x in re.findall(r'[0-9A-Fa-f]{8}', open(sys.argv[4]).read())) if len(sys.argv) > 4 else set()
inn = collections.defaultdict(list)
for k, v in N.items():
    for p, l in v['#d9000d42']['#dfa67420'].items():
        for t in l['#50c89589']: inn[t].append((int(k), p[:8]))
found = []
def walk(o, p, src):
    if isinstance(o, dict):
        for k, v in o.items(): walk(v, p + [k], src)
    elif isinstance(o, str) and o in tags:
        m = re.search(r'(\d+)$', p[-1])
        if m: found.append((tags[o], src, '/'.join(p[:-1])[-22:], int(m.group(1))))
walk(json.load(open(sys.argv[2])), [], 'store1'); walk(json.load(open(sys.argv[3])), [], 'store2')
for tag, src, col, nid in sorted(found):
    ty = N[str(nid)]['#3165b05d'][:8]
    ups = ['%08X(%s) --%s-->' % (s, N[str(s)]['#3165b05d'][:8], pt) for s, pt in inn[nid][:3]]
    print('%-32s %s %-22s node %08X type %s %s  in: %s' % (tag, src, col, nid, ty, 'ACTIVE' if nid in active else '', ' '.join(ups)))

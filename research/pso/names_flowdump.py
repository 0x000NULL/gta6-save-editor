# Reading tool for the story flow graph: prints a node with its type, labels, properties, conditions and its
# predecessors / successors (per output port, list A = activations, list B = cancellations), to a given depth.
#
#   python names_flowdump.py <node hex> [depth]          node + neighbours, depth 1 by default
#   python names_flowdump.py --find <text>               nodes whose labels / properties contain the text (case ignored)
#   python names_flowdump.py --list <file> [--full]      the node ids of a file (hex, one or more per line), by type
#   python names_flowdump.py --selftest
#
# Needs only names_graph.json and nodenames.json next to this file (written by names_build.py). stdlib only.
# Port and property names are joaat cracks, see names_hashes.json for how sure each one is; '#xxxxxxxx' = not cracked.
# Type nicknames in quotes are a reading aid made from the property set, they are not names from the game.
import sys, os, json, re
HERE = os.path.dirname(os.path.abspath(__file__))
_G = None

def graph():
    global _G
    if _G is None:
        g = json.load(open(os.path.join(HERE, 'names_graph.json'), encoding='utf-8'))
        nn = json.load(open(os.path.join(HERE, 'nodenames.json'), encoding='utf-8'))
        nodes = g['nodes']
        pred = {}                                           # target -> [(source, port, 'A'|'B')]
        for k, r in nodes.items():
            for port, (a, b) in r['o'].items():
                for x in a: pred.setdefault(x, []).append((k, port, 'A'))
                for x in b: pred.setdefault(x, []).append((k, port, 'B'))
        _G = dict(nodes=nodes, names=nn, nick=g['nick'], pred=pred)
    return _G

def nid(s):
    s = s.strip().upper().replace('0X', '')
    if not re.fullmatch(r'[0-9A-F]{1,8}', s): raise SystemExit('not a node id: ' + s)
    return s.rjust(8, '0')

def tname(t):
    n = graph()['nick'].get(t)
    return t[:8] + (' "%s"' % n if n else '')

def brief(k):
    g = graph(); r = g['nodes'][k]
    lab = '; '.join(g['names'][k]['labels'])
    return '%s  %s%s' % (k, tname(r['t']), '  | ' + lab if lab else '')

def show(k, depth=1, out=sys.stdout):
    g = graph(); nodes = g['nodes']
    if k not in nodes: raise SystemExit('node %s is not in the graph' % k)
    r = nodes[k]; w = out.write
    w('== %s  type %s%s%s\n' % (k, r['t'], ' "%s"' % g['nick'][r['t']] if r['t'] in g['nick'] else '',
                              '  [%s]' % r['k'] if 'k' in r else ''))
    for l in g['names'][k]['labels']: w('   label  %s\n' % l)
    for p, v in r.get('p', {}).items(): w('   prop   %s = %s\n' % (p, v))
    if 'm' in r: w('   connections.#b5184450 = %d   (= number of incoming activation links)\n' % r['m'])
    for i, c in enumerate(r.get('c', [])):
        w('   cond %d type %s  %s\n' % (i, c['t'][:8], ', '.join('%s=%s' % kv for kv in c['p'].items()) or '(no properties)'))
    seen = {k}
    def down(n, d, ind):
        for port, (a, b) in nodes[n]['o'].items():
            for lst, tag in ((a, 'activates'), (b, 'cancels')):
                for x in lst:
                    w('%s-> %s %s %s\n' % (ind, port, tag, brief(x)))
                    if d > 1 and x not in seen: seen.add(x); down(x, d - 1, ind + '      ')
    def up(n, d, ind):
        for s, port, ab in sorted(g['pred'].get(n, [])):
            w('%s<- %s of %s\n' % (ind, port + (' (cancels)' if ab == 'B' else ''), brief(s)))
            if d > 1 and s not in seen: seen.add(s); up(s, d - 1, ind + '      ')
    if not r['o']: w('   (no outputs)\n')
    w('  successors:\n'); down(k, depth, '   ')
    seen = {k}
    w('  predecessors:\n'); up(k, depth, '   ')
    if k not in g['pred']: w('   (none: nothing activates or cancels this node)\n')

def find(text, out=sys.stdout):
    g = graph(); t = text.lower(); n = 0
    for k in sorted(g['nodes']):
        r = g['nodes'][k]
        hay = ' '.join(g['names'][k]['labels']) + ' ' + ' '.join('%s=%s' % kv for kv in r.get('p', {}).items())
        if t in hay.lower(): out.write(brief(k) + '\n'); n += 1
    out.write('%d nodes\n' % n)

def listing(path, full=False, out=sys.stdout):
    g = graph(); ids = []
    for line in open(path):
        for tok in re.findall(r'(?:0x)?([0-9A-Fa-f]{6,8})\b', line): ids.append(tok.upper().rjust(8, '0'))
    ids = list(dict.fromkeys(ids)); miss = [k for k in ids if k not in g['nodes']]
    by = {}
    for k in ids:
        if k in g['nodes']: by.setdefault(g['nodes'][k]['t'], []).append(k)
    out.write('%d node ids, %d not in the graph%s\n' % (len(ids), len(miss), ': ' + ' '.join(miss) if miss else ''))
    for t, ks in sorted(by.items(), key=lambda x: (-len(x[1]), x[0])):
        out.write('\n%s  x%d\n' % (tname(t), len(ks)))
        for k in sorted(ks):
            lab = g['names'][k]['labels']
            outs = ','.join(g['nodes'][k]['o']) or '-'
            out.write('   %s [%s] %s\n' % (k, outs, '; '.join(lab) if full else '; '.join(l if len(l) < 110 else l[:109] + '…' for l in lab[:3])))

def selftest():
    g = graph(); nodes = g['nodes']
    assert len(nodes) == 13339 and len(g['names']) == 13339
    # every link is seen from both sides
    nl = sum(len(a) + len(b) for r in nodes.values() for a, b in r['o'].values())
    assert nl == sum(len(v) for v in g['pred'].values())
    # the live-tested link: 9A9828EC --completed--> E913B090 (FLOW.md, "Driving the flow live")
    assert 'E913B090' in nodes['9A9828EC']['o']['completed'][0], nodes['9A9828EC']['o']
    assert ('9A9828EC', 'completed', 'A') in g['pred']['E913B090']
    import io
    b = io.StringIO(); show('9A9828EC', 2, b); assert 'E913B090' in b.getvalue()
    print('selftest ok: %d nodes, %d links' % (len(nodes), nl))

if __name__ == '__main__':
    a = sys.argv[1:]
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if not a or a[0] in ('-h', '--help'): print(open(__file__, encoding='utf-8').read().split('import sys')[0]); sys.exit()
    if a[0] == '--selftest': selftest()
    elif a[0] == '--find': find(' '.join(a[1:]))
    elif a[0] == '--list': listing(a[1], '--full' in a)
    else: show(nid(a[0]), int(a[1]) if len(a) > 1 else 1)

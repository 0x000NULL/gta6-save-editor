# Lists the content nodes of kind storymission / contactmission / charactermission / flowtask with their title, and
# groups a file of node ids (e.g. the 239 active nodes of the Lab Fees save) by node type.
#
#   python names_missions.py missions [<lf-live.txt>]    one line per mission / task node: node, kind, id, title, outputs, Lab Fees state
#   python names_missions.py live <lf-live.txt>          the node ids of the file grouped by type, with labels
#
# Reads names_graph.json (made by names_build.py) next to this file. stdlib only.
import sys, os, re, json
HERE = os.path.dirname(os.path.abspath(__file__))
# mission ids found by names_crack.py pairs (prefix of a known id + '_' + word / truncated word; findings/names.md); re-hashed on use
CRACKED = {0xc90e04b5: ('ant_recov', 'B'), 0xc8513199: ('com_kbos_neighb', 'C')}
KINDS = ('storymission', 'contactmission', 'charactermission', 'flowtask')

def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff

def graph(): return json.load(open(os.path.join(HERE, 'names_graph.json'), encoding='utf-8'))['nodes']

def ids(path):
    out = []
    for line in open(path):
        out += [t.upper().rjust(8, '0') for t in re.findall(r'(?:0x)?([0-9A-Fa-f]{6,8})\b', line)]
    return list(dict.fromkeys(out))

def missions(live=()):
    N = graph(); rows = []
    for k, r in N.items():
        c = r.get('p', {}).get('contentid')
        if not c: continue
        m = re.match(r'(\w+) (.*?) \{([0-9a-f]{32})\}$', c)
        if not m or m.group(1) not in KINDS: continue
        kind, rest, guid = m.groups()
        t = re.match(r'(\S+) "(.*)"$', rest) or re.match(r'()"(.*)" (#[0-9a-f]{8})$', rest)
        if t and not t.group(1) and rest.endswith('}') is False: mid, title = rest.rsplit(' ', 1)[1], t.group(2)   # title found, id unknown: the name hash
        else: mid, title = (t.group(1), t.group(2)) if t else (rest, '')
        if mid.startswith('#') and int(mid[1:], 16) in CRACKED:
            n, tier = CRACKED[int(mid[1:], 16)]; assert joaat(n) == int(mid[1:], 16); mid = '%s (cracked, tier %s)' % (n, tier)
        rows.append((kind, mid, title, k, ','.join(r['o']) or '-', 'ACTIVE' if k in live else ''))
    return sorted(rows, key=lambda x: (KINDS.index(x[0]), x[1], x[3]))

if __name__ == '__main__':
    a = sys.argv[1:]
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if a[:1] == ['missions']:
        live = set(ids(a[1])) if len(a) > 1 else set()
        rows = missions(live)
        print('node\tkind\tmission id\ttitle\toutput ports\tLab Fees save')
        for kind, mid, title, k, o, st in rows: print('\t'.join((k, kind, mid, title, o, st)))
        print('# %d nodes' % len(rows), file=sys.stderr)
    elif a[:1] == ['live']:
        sys.argv = ['x', '--list', a[1]]; sys.path.insert(0, HERE)
        import runpy; runpy.run_path(os.path.join(HERE, 'names_flowdump.py'), run_name='__main__')
    else: print(open(__file__, encoding='utf-8').read().split('import sys')[0])

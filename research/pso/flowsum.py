import json, os, struct, sys
S = os.path.dirname(os.path.abspath(__file__))
mt = json.load(open(r'C:\src\gta6-save-editor\missiontext.json', encoding='utf-8'))
idx = {}
for l in open(os.path.join(S, 'flow', 'index.txt')):
    h, p = l.split(' ', 1); idx.setdefault(h, p.strip())
def blk(d, h): return json.loads([x for x in d['blocks'] if x['hash'] == h][0]['text'])
def find(o, k):
    if isinstance(o, dict):
        if k in o: return o[k]
        for v in o.values():
            r = find(v, k)
            if r is not None: return r
U = lambda x: x & 0xffffffff
def load(h):
    d = json.load(open(os.path.join(S, 'flow', h + '.json')))
    raw = open(os.path.join(S, 'flow', h + '.raw'), 'rb').read()
    f0 = open(os.path.join(idx[h], '0'), 'rb').read()
    label = f0[0x28:0x128].decode('utf-16-le').split('\0')[0]
    fl = find(blk(d, 'd9851844'), '$0xb1c573d9')
    steps = [(U(s['$0xe30a73b2']), s['$0xfd24cf9c'], s.get('$0x7c27f103')) for s in fl['$0xaabfe8db']]
    act = [U(s['$0xe30a73b2']) for s in fl['$0xe528edb8']]
    comp = [it['$0xea0ddfb4']['$data'][2:] for it in find(blk(d, '5299e475'), '$0x7ed0c5af')]
    return dict(label=label, steps=steps, act=act, comp=comp, fl=fl, d=d, path=idx[h])
if __name__ == '__main__':
    for h in sorted(idx):
        try: x = load(h)
        except Exception as e: print(h, 'ERR', e); continue
        print(h, repr(x['label']), 'steps', len(x['steps']), 'active', ['%08x' % a for a in x['act']], 'comp', len(x['comp']), x['path'][-70:])

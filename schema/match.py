import json, collections
S = json.load(open('schema-run.json')); N = json.load(open('names-all.json'))
nm = lambda h: N.get(h, '#' + h)
by = collections.defaultdict(set)
for sn, lst in S.items():
    for m in lst[0]['members']: by[m['hash']].add(sn)
def find(o):
    ks = set(k[3:] for k in o if k.startswith('$0x'))
    if not ks: return []
    c = collections.Counter(sn for k in ks for sn in by.get(k, ()))
    full = [sn for sn, n in c.items() if n == len(ks)]
    return sorted(full, key=lambda sn: len(S[sn][0]['members']) - len(ks))
d = json.load(open('story.json')); res = {}
for b in d['blocks']:
    o = json.loads(b['text']); top = list(o.values())[0]; blk = list(top.values())[0]
    inner = blk.get('$0x45a134ec') if b['k'] >= 38 else blk
    c = find(inner) if isinstance(inner, dict) else []
    exact = [x for x in c if len(S[x][0]['members']) == len([k for k in inner if k.startswith('$0x')])]
    res[b['hash']] = exact[0] if len(exact) == 1 else (c[:4] if c else None)
    print(b['k'], nm(b['hash']), 'exact' if len(exact) == 1 else 'cands', res[b['hash']])
json.dump(res, open('blockstruct.json', 'w'))

# Merge name sources, drop rejected ones, print a schema outline of the story doc.
import json, re, sys, collections
N = {}
for f in ['names-all.json'] + sys.argv[1:]:
    try: N.update(json.load(open(f)))
    except FileNotFoundError: pass
REJ = set(open('reject.txt').read().split()) if __import__('os').path.exists('reject.txt') else set()
N = {k: v for k, v in N.items() if v not in REJ}
d = json.load(open('story.json'))
def nm(h): return N.get(h, '#' + h)
def schema(o, ind, out, seen):
    if isinstance(o, dict):
        for k, v in o.items():
            kk = nm(k[3:]) if k.startswith('$0x') else k
            t = type(v).__name__ if not isinstance(v, (dict, list)) else ''
            if isinstance(v, list): t = f'[{len(v)}]'
            sample = '' if isinstance(v, (dict, list)) else repr(v)[:30]
            line = '  ' * ind + f'{kk} {t} {sample}'
            out.append(line)
            if isinstance(v, list):
                if v and isinstance(v[0], dict):
                    merged = {}
                    for e in v: merged.update(e)
                    schema(merged, ind + 1, out, seen)
            else: schema(v, ind + 1, out, seen)
for b in d['blocks']:
    o = json.loads(b['text'])
    out = []; schema(o, 0, out, set())
    print(f"=== block {b['k']} {nm(b['hash'])} ({b['size']} B)")
    print('\n'.join(l for l in out if '$data' not in l or True)[:4000])

# Leaf-by-leaf diff of two story dumps (names/dumpstory.js output), with field names where known.
#   python names/diffstory.py old.json new.json
import json, sys, os
H = os.path.dirname(os.path.abspath(__file__)) + '/..'
N = json.load(open(H + '/names-certain.json')); N.update({k: v for k, v in json.load(open(H + '/names-guess.json')).items() if k not in N})
nm = lambda k: N.get(k[3:], k) if k.startswith('$0x') else k
def flat(o, p, out):
    if isinstance(o, dict):
        for k, v in o.items(): flat(v, p + '/' + nm(k), out)
    elif isinstance(o, list):
        for i, v in enumerate(o): flat(v, p + f'[{i}]', out)
    else: out[p] = o
a, b = (json.load(open(f)) for f in sys.argv[1:3])
for ba, bb in zip(a['blocks'], b['blocks']):
    if ba['text'] == bb['text']: continue
    fa, fb = {}, {}
    flat(json.loads(ba['text']), '', fa); flat(json.loads(bb['text']), '', fb)
    ch = [(k, fa.get(k), fb.get(k)) for k in sorted(set(fa) | set(fb)) if fa.get(k) != fb.get(k)]
    print(f"== {N.get(ba['hash'], ba['hash'])}: {len(ch)} changed leaves")
    for k, x, y in ch[:int(os.environ.get('MAXL', 60))]: print(f'   {k}: {x} -> {y}')

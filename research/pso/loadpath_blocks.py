# loadpath_blocks.py - which reference save each story block of a target save was copied from.
# Input: dumps written by names/dumpstory.js (<out>.json, every block's text).
# Run:   python loadpath_blocks.py TARGET.json name1=REF1.json name2=REF2.json ... [--names REPO/names-certain.json]
# Prints, per block, the references whose block text is byte-identical ('-' = none), then a count per reference.
import json, sys

def load(p):
    return {b['hash']: b['text'] for b in json.load(open(p, encoding='utf-8'))['blocks']}

args = sys.argv[1:]
names = {}
if '--names' in args:
    i = args.index('--names'); names = json.load(open(args[i + 1], encoding='utf-8')); del args[i:i + 2]
tgt = load(args[0])
refs = [(a.split('=', 1)[0], load(a.split('=', 1)[1])) for a in args[1:]]
count = {n: 0 for n, _ in refs}; nomatch = []
for h, t in tgt.items():
    m = [n for n, r in refs if r.get(h) == t]
    for n in m: count[n] += 1
    if not m: nomatch.append(h)
    print(f"{h} {names.get(h, '?'):28s} {len(t):7d} {','.join(m) or '-'}")
print('blocks', len(tgt), 'identical per reference:', count, 'matching none:', len(nomatch))

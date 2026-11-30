# Prints the story block map for FORMAT.txt: index, hash, name, group, what it holds.
import json
N = json.load(open('names-certain.json')); G = json.load(open('names-guess.json'))
S = json.load(open('editor-schema.json')); notes = {}
for line in open('notes.tsv', encoding='utf-8'):
    if line.strip() and not line.startswith('#'):
        k, v = line.rstrip('\n').split('\t', 1); notes[k] = v
order = [l.split() for l in open('blockorder.txt')]
nm = lambda h: N.get(h) or G.get(h) or '#' + h
for k, h, size in order:
    k = int(k); sn = S['b'][h]; ms = S['s'][sn][2]
    what = notes.get(h) or 'fields: ' + ', '.join(nm(m[0]) for m in ms[:6]) + (', ...' if len(ms) > 6 else '')
    print(f"  {k:2} {h} {'code  ' if k < 38 else 'script'} {nm(h)}")
    while what:
        cut = what[:56] if len(what) <= 56 else what[:what.rfind(' ', 0, 56)]
        print(' ' * 8 + cut); what = what[len(cut):].lstrip()

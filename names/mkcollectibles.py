# Builds collectibles.json for the editor from the game's collectible definitions (story000.rpf/f79fe4b91a3cb06a.zmt, a
# PSO file extracted with vicerpf) and the English text table.
#   mkcollectibles.py <f79fe4b91a3cb06a.zmt> <0691181643bace08.bin> <out.json>
# Set names are looked up in the main English table and in the other English text files beside it.
# Set records: {u32 set id, 0, u32 set type, u32 name text key, ...}. Item records: {u32 key, 0, 0, ..., u32 set id at
# +40}. Output: {"sets": {set id hex: name}, "items": {key hex: [set id hex, number in set]}}.
# shortcut: offsets are read heuristically, not from the PSO schema (LSCH); items whose record has no set id are left out.
import sys, struct, json
from texttab import load

d = open(sys.argv[1], 'rb').read(); assert d[:4] == b'PSIN', 'not a PSO file'
d = d[:struct.unpack('>I', d[4:8])[0]]
import os
from texttab import load_small
t = load(sys.argv[2]); u32 = lambda o: struct.unpack_from('<I', d, o)[0]
eng = os.path.dirname(sys.argv[2])
for f in sorted(os.listdir(eng)):
    if not f.startswith('0691181643bace08'):
        for k, v in load_small(os.path.join(eng, f)).items(): t.setdefault(k, v)
sets = {}
for o in range(0, len(d) - 16, 4):
    if u32(o) and u32(o + 4) == 0 and u32(o + 12) in t and t[u32(o + 12)] and u32(o) not in sets:
        sets[u32(o)] = t[u32(o + 12)]
items, order = {}, {}
for o in range(0, len(d) - 44, 4):
    k, s = u32(o), u32(o + 40)
    if k and s and u32(o + 4) == 0 and u32(o + 8) == 0 and k != s and k not in items and (s in sets or s in order or True):
        # an item record: keep only set ids that recur (a set has several members)
        items[k] = s; order.setdefault(s, []).append(k)
items = {k: s for k, s in items.items() if len(order[s]) >= 3}
# Sets with no name of their own: label the clear cases from the text beside their set record.
def label(s):
    p = d.find(struct.pack('<I', s)); near = ' '.join(t[u32(q)] for q in range(max(0, p - 0x88), p + 0x88, 4) if u32(q) in t)
    if 'Dig' in near and 'Search' in near: return 'Treasure trail dig spots (inferred)'
    if any(w in near for w in ('Mamba shell', 'Riata', 'Kit car', 'Mamba GT')): return 'Car shells (inferred)'
    if 'MR ENIGMA' in near: return 'Mr Enigma billboard clues (inferred)'
    return ''
out = {'sets': {f'{s:08x}': sets.get(s) or label(s) for s in {*items.values()}},
       'items': {f'{k:08x}': [f'{s:08x}', order[s].index(k) + 1] for k, s in items.items()}}
json.dump(out, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
named = sum(1 for k, s in items.items() if sets.get(s))
print(len(items), 'items in', len(out['sets']), 'sets;', named, 'items in named sets')

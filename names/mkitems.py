# Builds itemnames.json for the editor's Items tab: {item hash hex: English name}.
#   mkitems.py <0691181643bace08.bin> <story000.rpf/4eb207b7227d3a40.zmt> <out.json>
# An inventory item's id is joaat of its internal name, and the English text table keys the display name by the same hash
# (ammo_pistol -> "Pistol Ammo"). The .zmt (a PSO file extracted with vicerpf) holds every item id as one sorted u32 run
# (28,029 ids; all 183 ids in the test save are in it). Names that are not plain text are dropped.
import sys, json, os, struct
from texttab import load, load_small

t = load(sys.argv[1]); eng = os.path.dirname(sys.argv[1])
for f in sorted(os.listdir(eng)):
    if not f.startswith('0691181643bace08'):
        try:
            for k, v in load_small(os.path.join(eng, f)).items(): t.setdefault(k, v)
        except Exception: pass   # shortcut: some files beside the table are not text tables
d = open(sys.argv[2], 'rb').read(); assert d[:4] == b'PSIN', 'not a PSO file'
d = d[:struct.unpack('>I', d[4:8])[0]]
v = struct.unpack_from('<%dI' % (len(d) // 4), d)
# shortcut: the id index is found as the longest strictly increasing run of u32s, not through the PSO schema
best, start = (0, 0), 0
for i in range(1, len(v) + 1):
    if i == len(v) or v[i] <= v[i - 1]:
        best = max(best, (i - start, start)); start = i
hs = v[best[1]:best[1] + best[0]]
assert len(hs) > 20000, len(hs)
# a name: plain text, 3+ letters, short, not a sentence (a few ids collide with dialogue keys)
ok = lambda s: (s.isprintable() and '�' not in s and sum(c.isalpha() for c in s) >= 3 and len(s) <= 40
                and not s.endswith(('.', '!', '?', ',')))
out = {f'{h:08x}': t[h].strip() for h in hs if h in t and ok(t[h].strip())}
json.dump(out, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
print(len(hs), 'item ids,', len(out), 'with names')

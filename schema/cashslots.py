# Builds cashslots.json for the editor: every item slot the cash item (7c407083) can sit in, with its max count.
#   cashslots.py <catalog_sp.json> <out cashslots.json>
# catalog_sp.json is story000.rpf/data/itemdatabase/catalog_sp.rpf/catalog_sp.zmt decoded to JSON (the one in
# H:/GTA6/research-scratch/wf2/unlocks). The caps are at #0622eda3.#c53812ff['7c407083'].#bb4d7354 =
# [{#9ea8b8f4 max count (-1 = no cap), #ac2f285c slot}]. Output: {slot hex: cap}.
# Which slot is a wallet, a checking tier or a savings tier isn't in this file: research/pso/findings/money.md.
import sys, json

cat = json.load(open(sys.argv[1], encoding='utf-8'))
cash = cat['#0622eda3']['#c53812ff']['7c407083']['#bb4d7354']
caps = {s['#ac2f285c']: s['#9ea8b8f4'] for s in cash}
# the slots the page names must be there with the caps money.md found
want = {'f8248dc6': 20000, '006854cf': 15000, '81cc2559': 85000, '9e5f7b71': 400000, '33aff5cf': 1500000,
        '937a1270': 5000, '788d0627': 95000, 'a4373f43': 400000, '8d339a67': 500000, '3afc3978': 1000000}
bad = {k: (v, caps.get(k)) for k, v in want.items() if caps.get(k) != v}
assert not bad, 'cash slot caps changed: %r' % bad
json.dump(caps, open(sys.argv[2], 'w'), separators=(',', ':'), sort_keys=True)
print(len(caps), 'cash slots')

# Builds unlocktargets.json for the page's "Everything unlocked": {hash hex: [flags to set, name or null]} from the unlock
# research (H:/GTA6/research-scratch/wf2/unlocks/unlocks.json: catalog_unlocks_sp + catalog_awards_sp, flag bits from the exe).
#   mkunlocks.py <wf2 unlocks.json> <out unlocktargets.json>
# Kept: items some award of the game unlocks (unlock_target = the OR of the bits its awards set: 2 unlocked, 4 visible,
# 8 purchasable) that no award ever locks again (no clear grants: the story re-locks those), and no collectibles (their
# bits mark them collected). The page sets flags = (flags & 1) | target on entries already in the save, and adds none.
import json, sys

items = json.load(open(sys.argv[1], encoding='utf-8'))['items']
out = {}
for i in items:
    t = i['unlock_target']
    if not t or i['grant_clears'] or i['category'] == 'collectible' or t & ~0x0e: continue
    out[i['hash'].lower()] = [t, i['name']]
assert 500 < len(out) < 1803, len(out)
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), separators=(',', ':'), sort_keys=True, ensure_ascii=True)
print(len(out), 'unlocks')

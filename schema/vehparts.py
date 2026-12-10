# Builds vehparts.json for the editor from the game's vehicle part catalogue (data.rpf/4709429e5ea758d5, extracted with
# vicerpf): 72-byte records {u32 part id, u32 slot hash, u32 label hash, 7 zero words, u32 n, u32 n, u32 ptr (..004b), ...}.
#   vehparts.py <extracted 4709429e5ea758d5.bin> <out vehparts.json> [paint dir]
# Output: {"slots": {slot hex: [part id hex, ...] in file order}, "names": {hash hex: name}, "colours": {part id: "#rrggbb"}}
# with names from NAMES below, and with a paint dir (H:/GTA6/research-scratch/wf2/paint, its build.py: the paint colours'
# names and RGB from vehicle_metadata.rpf, paints 1-3 named 9 of 11) the paint parts' names and colours.
import sys, json, numpy as np

def joaat(s):
    h = 0
    for c in s.encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff

# Names confirmed by joaat against hashes seen in the catalogue or in a save (slot names and part drawable names).
NAMES = ['engine', 'transmission', 'brakediscs', 'dirt', 'wear', 'wing_l', 'ganado', 'ganado_towbar_offr_03',
         'ganado_intakes_hrmu_filter_06', 'rim_muscle_005', 'tyre_car_001',
         'paint1_premix', 'paint2_premix', 'paint3_premix', 'paint4_premix', 'paint5_premix', 'wheels',
         'manufacturer_window_tints', 'lightmod_neonlight_presets', 'livery_wheel_rims', 'windows']

d = open(sys.argv[1], 'rb').read(); w = np.frombuffer(d[:len(d) // 4 * 4], '<u4').astype(np.int64)
n = len(w) - 18; z = np.ones(n, bool)
for k in range(3, 10): z &= w[k:k + n] == 0
z &= (w[10:10 + n] == w[11:11 + n]) & ((w[12:12 + n] & 0xffff) == 0x004b) & (w[0:n] != 0) & (w[1:1 + n] != 0)
slots, seen = {}, set()
for i in np.nonzero(z)[0]:
    pid, slot = int(w[i]), int(w[i + 1])
    if pid in seen: continue
    seen.add(pid); slots.setdefault(f'{slot:08x}', []).append(f'{pid:08x}')
assert len(seen) > 20000, 'catalogue layout changed: only %d records' % len(seen)
hs = {f'{joaat(s):08x}': s for s in NAMES}
seen_hex = {f'{p:08x}' for p in seen}
names = {h: s for h, s in hs.items() if h in slots or any(h in v for v in slots.values())}
colours = {}
if len(sys.argv) > 3:   # names verified by hash (names.json), else the colour family with its RGB (names_fallback.json)
    rd = lambda f: json.load(open(f'{sys.argv[3]}/{f}'))
    for k, v in {**rd('names_fallback.json'), **rd('names.json')}.items():
        if k in seen_hex: names[k] = v
    colours = {k: v for k, v in rd('colours.json').items() if k in seen_hex}
json.dump({'slots': slots, 'names': names, 'colours': colours}, open(sys.argv[2], 'w'), separators=(',', ':'), sort_keys=True)
print(len(seen), 'parts in', len(slots), 'slots;', len(names), 'names,', len(colours), 'colours')

# Builds missiontext.json for the editor: {joaat(mission id) hex: [id, name, description]} from the English text table.
#   mkmissions.py <0691181643bace08.bin> <mission id lists...> <out.json>
# A mission's name is the text keyed joaat(id) and its description joaat(id + "_desc"). Ids come from missions.txt (the
# story cutscene list) and from the brute-forced ids that also match a script's archive name (missionbrute.py + vicerpf).
import sys, json
from texttab import load, joaat

t = load(sys.argv[1]); out = {}
for f in sys.argv[2:-1]:
    for m in open(f).read().split():
        h = joaat(m)
        if h in t: out[f'{h:08x}'] = [m, t[h], t.get(joaat(m + '_desc'), '')]
json.dump(out, open(sys.argv[-1], 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
print(len(out), 'missions with names,', sum(1 for v in out.values() if v[2]), 'with descriptions')

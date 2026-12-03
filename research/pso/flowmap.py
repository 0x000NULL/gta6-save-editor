# Joins the flow graph (a47), the content registry (m52) and the save flow states: which node belongs to which mission.
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = r'C:\src\gta6-save-editor'
J = json.load(open('m52.json')); A = json.load(open('a47.json'))
MT = json.load(open(R + r'\missiontext.json', encoding='utf-8'))
REG = J['#cc1e1c91']; N = A['#e492ee45']
# props[node][propname] = value  (S1: '#eab9e422' typed column maps)
PROPS = {}
for tname, col in A['#eab9e422'].items():
    if not isinstance(col, dict): continue
    for pname, per in col.items():
        if not isinstance(per, dict): continue
        for node, v in per.items(): PROPS.setdefault(node, {})[(tname, pname)] = v
def mission_of(node):
    for (t, p), v in PROPS.get(node, {}).items():
        if isinstance(v, int):
            e = REG.get('%08x' % v)
            if e and e.get('#a3a8a292') in MT: return MT[e['#a3a8a292']][0], (t, p)
    return None
if __name__ == '__main__':
    from collections import Counter
    mm = {n: mission_of(n) for n in N}
    mm = {n: m for n, m in mm.items() if m}
    print('nodes tied to a mission', len(mm), 'via', Counter(m[1] for m in mm.values()))
    print('missions covered', len({m[0] for m in mm.values()}), 'of', len(MT))
    from flowsum import load
    for lab, h in [('Gone Fishing', '6b214962'), ('Gear Up', 'b22133b2'), ('Just a Scratch', '65d0da8d'), ('Lab Fees', '97d0c460')]:
        x = load(h)
        print(lab, 'done', Counter(mm[str(a)][0] for a in x['act'] if str(a) in mm), '| running', Counter(mm[str(s[0])][0] for s in x['steps'] if str(s[0]) in mm))

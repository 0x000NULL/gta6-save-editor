# Offer ("pre-mission") definitions of story content: story000.rpf/595bff1ff5668f53.rpf/87b4d574e51be485.zmt.
# Its root member "Tasks" is a map keyed by the content name hash (= joaat(mission id) for missions, the same hash
# as the content record name in the .zdatb and the ScriptGameCompletion id). Each item has a Category, a default
# state struct and a "States" map (state enum -> same struct). The struct holds a u64 and a text pair
# {title key, description key}: the title is the map / phone label of the offer (= joaat(mission id + "_pm")).
# Generic psojson.Pso fails on one map of this file (no Key/Item template); this tool adds a fallback template.
# Run:  python -I mission_offers.py <file.zmt> [--text <alltext.pkl>] [--json out.json] [name hash ...]
import sys, os, json, pickle, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psojson
from lsch import nm
_orig = psojson.Pso.tmpl
def tmpl(self, km, im):
    try: return _orig(self, km, im)
    except KeyError:
        if km['type'] != 0x05 and im['type'] == 0x05:     # shortcut: key at 0, struct item at 8 (alignment seen in this file's templates)
            key = ('fake2', km['type'], im['ref'])
            if key not in self.by:
                isz = self.by[im['ref']]['size']
                self.by[key] = dict(h=0, size=8 + (isz + 7) // 8 * 8, members=[dict(name=psojson.KEYH, off=0, type=km['type'], ref=0), dict(name=psojson.ITEMH, off=8, type=0x05, ref=im['ref'])])
            return self.by[key]
        raise
psojson.Pso.tmpl = tmpl
a = sys.argv[1:]; f = a.pop(0)
T = {}
if '--text' in a: i = a.index('--text'); T = pickle.load(open(a[i + 1], 'rb'))[0]; del a[i:i + 2]
out = None
if '--json' in a: i = a.index('--json'); out = a[i + 1]; del a[i:i + 2]
want = {x.lower() for x in a}
p = psojson.Pso(f); r = p.root
j = p.struct(p.by[r['type']], r['start'])
if out: json.dump(j, open(out, 'w'), indent=1)
def tx(h):
    try: return T.get(int(h, 16))
    except Exception: return None
tasks = j.get('Tasks', {})
print('Tasks:', len(tasks))
def texts(x, path=''):
    """all hash strings inside x that are text keys"""
    if isinstance(x, dict):
        for k, v in x.items(): yield from texts(v, path + '.' + k)
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from texts(v, path + '[%d]' % i)
    elif isinstance(x, str) and len(x) == 8 and tx(x): yield path, x, tx(x)
for k, v in sorted(tasks.items()):
    if want and k not in want: continue
    print('%s %r Category=%s' % (k, tx(k), v.get('Category')))
    for path, h, s in texts(v): print('     %-40s %s %r' % (path, h, s[:90]))

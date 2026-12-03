# Catalogue of decoded asset JSONs: for every file, every field path (map keys and array indices folded to '*') with
# its value count, distinct count, and how many of its 32-bit hash values are known in each reference dictionary:
#   text  = English text keys (alltext.pkl)          reg  = content registry keys (52fdc36226b76ab0 '#cc1e1c91')
#   node  = flow node ids (a47ff4c987bc8103 nodes)   comp = ScriptGameCompletion ids (registry '#a3a8a292' != 0)
#   mis   = known mission ids (missiontext.json)     name = plain strings harvested from RBF files (rbfnames-*.json)
#   task / loc = Task and Location ids of story000.rpf/595bff1ff5668f53.rpf/87b4d574e51be485.zmt, when that file was
#                decoded to <json dir>/other/87b4d574e51be485.json
# Map KEYS are reported as the pseudo field '<path>/@key'.
# Run (scratch folder = folder holding alltext.pkl; json dir = output of assets_decode.py):
#   python -I assets_catalog.py <scratch folder> <json dir> <missiontext.json> [other json dir] [file name ...]  > catalog.txt
# The reference sets always come from <json dir>; with [other json dir] that folder's files are catalogued instead.
import sys, os, json, pickle, collections, re

HEX8 = re.compile(r'^[0-9a-f]{8}$')
HEX16 = re.compile(r'^[0-9a-f]{16}$')

def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff

def mission_ids(mt):
    """joaat of every known mission id: missiontext.json keys plus the ids listed in missions.txt / missions-scripts.txt beside it"""
    out = set(json.load(open(mt, encoding='utf-8')))
    for f in ('missions.txt', 'missions-scripts.txt'):
        p = os.path.join(os.path.dirname(mt), f)
        if os.path.exists(p): out |= {'%08x' % joaat(l.strip()) for l in open(p, encoding='utf-8') if l.strip() and not l.startswith('#')}
    return out

def load_refs(sp, jd, mt):
    T, _ = pickle.load(open(os.path.join(sp, 'alltext.pkl'), 'rb'))
    reg = json.load(open(os.path.join(jd, '52fdc36226b76ab0.json')))['#cc1e1c91']
    a47 = json.load(open(os.path.join(jd, 'a47ff4c987bc8103.json')))
    names = {}
    for f in os.listdir(jd):
        if f.startswith('rbfnames-') and f.endswith('.json'): names.update(json.load(open(os.path.join(jd, f))))
    refs = {
        'text': {('%08x' % k) for k in T},
        'reg': set(reg),
        'node': {('%08x' % int(k)) for k in a47['#e492ee45']},
        'comp': {e['#a3a8a292'] for e in reg.values() if e.get('#a3a8a292', '00000000') != '00000000'},
        'mis': mission_ids(mt),
        'name': set(names),
    }
    tl = os.path.join(jd, 'other', '87b4d574e51be485.json')           # Tasks / Locations table, when decoded
    if os.path.exists(tl):
        j = json.load(open(tl)); refs['task'] = set(j['Tasks']); refs['loc'] = set(j['Locations'])
    return refs, {('%08x' % k): v for k, v in T.items()}, names

def as_hash(v):
    """hash-like value -> 8 hex digits (hex strings as they are; ints in u32 range as their hex form)"""
    if isinstance(v, str):
        v = v.split('~')[0]
        if HEX8.match(v): return v
        if v.lstrip('-').isdigit() and 0 <= int(v) < 1 << 32: return '%08x' % int(v)      # decimal map keys
    elif isinstance(v, int) and not isinstance(v, bool) and 0x10000 <= v < 1 << 32: return '%08x' % v
    return None

def walk(v, path, out):
    if isinstance(v, dict):
        maplike = len(v) > 0 and all(as_hash(k) is not None or k.lstrip('-').isdigit() or HEX16.match(k) for k in v)
        for k, x in v.items():
            if maplike:
                out[path + '/@key'].append(k); walk(x, path + '/*', out)
            else: walk(x, path + '/' + k, out)
    elif isinstance(v, list):
        for x in v: walk(x, path + '[]', out)
    else: out[path].append(v)

def report(name, j, refs, text, names, top=3):
    out = collections.defaultdict(list); walk(j, '', out)
    lines = []
    for path, vals in out.items():
        hs = [h for h in map(as_hash, vals) if h is not None and h != '00000000']
        dist = len(set(map(str, vals)))
        line = '  %-58s n %6d distinct %6d' % (path[-58:], len(vals), dist)
        if hs and len(hs) >= 0.5 * len([v for v in vals if v not in (0, '00000000', None)]):
            hset = set(hs); tags = []
            for r, s in refs.items():
                k = len(hset & s)
                if k and (k >= 3 or k == len(hset)): tags.append('%s %d/%d' % (r, k, len(hset)))
            if tags: line += '  | ' + ', '.join(tags)
            ex = [text[h] for h in list(hset)[:400] if h in text][:top] or [names[h] for h in list(hset)[:400] if h in names][:top]
            if ex and tags: line += '  e.g. ' + ' ; '.join(repr(e[:40]) for e in ex)
        elif dist <= 4: line += '  values ' + ', '.join(sorted(set(map(str, vals)))[:4])
        lines.append(line)
    return lines

if __name__ == '__main__':
    sp, jd, mt = sys.argv[1:4]; rest = sys.argv[4:]
    cd = rest.pop(0) if rest and os.path.isdir(rest[0]) else jd       # optional: catalogue another folder of JSONs
    only = set(rest)
    sys.stdout.reconfigure(encoding='utf-8')
    refs, text, names = load_refs(sp, jd, mt)
    print('reference sets:', {k: len(v) for k, v in refs.items()})
    for f in sorted(os.listdir(cd), key=lambda f: -os.path.getsize(os.path.join(cd, f))):
        if not re.match(r'^[0-9a-f]{16}\.json$', f) or (only and f[:16] not in only): continue
        j = json.load(open(os.path.join(cd, f)))
        print('\n== %s (%d bytes of JSON)' % (f[:16], os.path.getsize(os.path.join(cd, f))))
        print('\n'.join(report(f[:16], j, refs, text, names)))

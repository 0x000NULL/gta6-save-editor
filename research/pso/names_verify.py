# Re-checks names_hashes.json and the structural facts of findings/names.md against the game files.
#
#   python names_verify.py [scratch folder dir]
#
# 1. every name: joaat(lowercase name) == its hash (ports, members, column kinds, properties, values, content types)
# 2. enums read from the LENM sections of the three .zmt files: for the named entries the PascalCase name hashes
#    (case-sensitive joaat) match, and for enums 1478579e / 7340cd30 the value is joaat(lowercase name) as well
# 3. graph facts: '#b5184450' == number of incoming list-A links for every node; every store2 key is
#    (node id << 32 | index of one of that node's conditions); every store1 key is a node id
# 4. content database: the GUID of contentid on node AA6777D0 is a record {GUID, joaat('com_kbos_shop'), joaat('contactmission')}
# Prints one line per check; exits 1 on the first failure.
import sys, os, json, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from names_crack import joaat
import names_cols
from lsch import sections
SP = sys.argv[1] if len(sys.argv) > 1 else r'H:/GTA6/research-scratch'
BASE = SP + '/rpf-story000/story000.rpf/98b264c880a63667.rpf/'

def jcs(s):
    h = 0
    for c in s.encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff

def enums(path):
    """LENM: 24-byte headers {u32 enum hash, u32 sig, 8 x ee, u32 count, u32 0}, then 16-byte entries {u32 value, u32 0, u32 name hash, u32 0}"""
    d = open(path, 'rb').read(); o, n = sections(d)['LENM']; s = d[o:o + n]
    heads, q = [], 8
    while q + 24 <= n and s[q + 8:q + 16] == b'\xee' * 8:
        heads.append((struct.unpack_from('<I', s, q)[0], struct.unpack_from('<I', s, q + 16)[0])); q += 24
    out = {}
    for h, c in heads:
        out['%08x' % h] = [(struct.unpack_from('<I', s, q + i * 16)[0], struct.unpack_from('<I', s, q + i * 16 + 8)[0]) for i in range(c)]; q += c * 16
    assert q == n
    return out

H = json.load(open(HERE + '/names_hashes.json'))
n = 0
for h, v in H['names'].items(): assert joaat(v['name']) == int(h, 16), (h, v); n += 1
for h, v in H['values'].items(): assert joaat(v['name']) == int(h, 16), (h, v); n += 1
for h, v in H['content_types'].items():
    if v['name']: assert joaat(v['name']) == int(h, 16), (h, v); n += 1
for h, v in H['doubtful'].items(): assert joaat(v) == int(h, 16)
from collections import Counter
print('1. %d names re-hashed, all match. tiers of the %d member/property/port names: %s' % (n, len(H['names']), dict(Counter(v['tier'] for v in H['names'].values()))))

E = {}
for f in ('a47ff4c987bc8103.zmt', 'dada722e47deec15.zmt', '52fdc36226b76ab0.zmt'): E.update(enums(BASE + f))
for k, e in H['enums'].items():
    by = {nh: val for val, nh in E[k]}
    for ent in e['entries']:
        assert jcs(ent['name']) in by, (k, ent)
        if k in ('1478579e', '7340cd30'): assert by[jcs(ent['name'])] == joaat(ent['name']), (k, ent)
    print('2. enum %s: %d of %d entries named; PascalCase name hash matches%s: %s' % (
        k, len(e['entries']), len(E[k]), ' AND value == joaat(lowercase)' if k in ('1478579e', '7340cd30') else '', ' '.join(x['name'] for x in e['entries'])))

A = json.load(open(SP + '/a47.json')); N = A['#e492ee45']
indeg = Counter()
for node in N.values():
    for l in node['#d9000d42']['#dfa67420'].values():
        for x in l['#50c89589']: indeg[str(x)] += 1
bad = [k for k, node in N.items() if node['#d9000d42']['#b5184450'] != indeg[k]]
assert not bad, bad[:5]
print("3a. '#b5184450' == number of incoming '#50c89589' (activations) links for all %d nodes" % len(N))
C = names_cols.decode(BASE + 'a47ff4c987bc8103.zmt')
k1 = {k for cols in C['store1'].values() for per in cols.values() for k in per}
assert k1 <= set(N)
k2 = {k for cols in C['store2'].values() for per in cols.values() for k in per}
badc = [k for k in k2 if str(int(k[:8], 16)) not in N or int(k[8:], 16) >= len(N[str(int(k[:8], 16))]['#e7a3009e']['#e7a3009e'])]
assert not badc, badc[:5]
print('3b. store1: %d keys, all node ids. store2: %d keys, all (node id << 32 | index of an existing condition of that node)' % (len(k1), len(k2)))

g = C['store1']['b35dbac1']['%08x' % joaat('contentid')][str(0xAA6777D0)]
d = open(SP + '/rpf-story000_script/story000_script.rpf/7f57d08aa7bc5701.rpf/2df2f9204443fc32.zdatb', 'rb').read()
o = d.find(bytes.fromhex(g)); assert o >= 0 and d.find(bytes.fromhex(g), o + 1) < 0
name, typ = struct.unpack_from('<II', d, o + 16)
assert name == joaat('com_kbos_shop') and typ == joaat('contactmission'), (hex(name), hex(typ))
print('4. node AA6777D0 contentid {%s} is at zdatb offset 0x%x followed by joaat(com_kbos_shop)=%08x, joaat(contactmission)=%08x' % (g, o, name, typ))
print('all checks passed')

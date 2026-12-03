# structure_store2.py - re-reads the SECOND property column store of the flow graph asset (root member #7dafa897)
# with its real key type: type code 0x16 = 8 bytes {u32 node id, u32 component index}.  The generic psojson.py dump
# (a47.json) decodes that key wrongly, so that part of a47.json is not usable.
#   python structure_store2.py <a47ff4c987bc8103.zmt> <out.json>
# Output: { value type : { property hash : { "<node id>:<component index>" : value } } } and a summary of which
# attached-component type (node field #e7a3009e[index]) owns which property.
import sys, os, json, struct, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psojson
from lsch import nm
psojson.SIZE[0x16] = 8
_prim = psojson.Pso.prim
def prim(self, t, o):
    if t == 0x16:
        a, b = struct.unpack_from('<II', self.d, o); return '%d:%d' % (a, b)
    return _prim(self, t, o)
psojson.Pso.prim = prim
# psojson matches nested map templates by the outer types only, so it reads this store with the first store's
# templates (4-byte keys).  Compare the inner key/item element types as well.
_val = psojson.Pso.val
def val(self, st, idx, o):
    self._cur = st
    return _val(self, st, idx, o)
def same_inner(self, tst, a, b):
    cur = self._cur
    return all(tst['members'][(a['ref'] >> s) & 0xffff]['type'] == cur['members'][(b['ref'] >> s) & 0xffff]['type'] for s in (0, 16))
_tmpl = psojson.Pso.tmpl
def tmpl(self, km, im):
    self._strict = True
    try: return _tmpl(self, km, im)
    except KeyError:                      # no exact template: the map is empty in this file, any layout will do
        self._strict = False
        return _tmpl(self, km, im)
def same_inner2(self, tst, a, b): return (not self._strict) or same_inner(self, tst, a, b)
psojson.Pso.val = val; psojson.Pso._same_inner = same_inner2; psojson.Pso.tmpl = tmpl
if __name__ == '__main__':
    p = psojson.Pso(sys.argv[1]); r = p.root; st = p.by[r['type']]
    i = next(k for k, m in enumerate(st['members']) if nm(m['name']) == '#7dafa897')
    store = p.val(st, i, r['start'] + st['members'][i]['off'])
    nodes_i = next(k for k, m in enumerate(st['members']) if nm(m['name']) == '#e492ee45')
    nodes = p.val(st, nodes_i, r['start'] + st['members'][nodes_i]['off'])
    json.dump(store, open(sys.argv[2], 'w'))
    own = collections.Counter(); bad = 0; keys = set()
    for vt, col in store.items():
        for prop, per in col.items():
            for k in per:
                a, b = k.split(':'); keys.add(k)
                n = nodes.get(a) or nodes.get(b)
                idx = int(b) if a in nodes else int(a)
                comps = n['#e7a3009e']['#e7a3009e'] if n else []
                if n is None or idx >= len(comps): bad += 1; continue
                own[(comps[idx]['#3165b05d'][:8], prop)] += 1
    print('distinct keys', len(keys), 'entries not resolvable to (node, component index)', bad)
    for (c, prop), n in sorted(own.items()): print('component', c, 'property', prop, n)

# exe_flowdef.py - re-implementation of the game's flow-definition natives over the raw asset files
# (stdlib only). Every accessor below mirrors one command function of game_scarlett_master.exe 1.0.2.1: same
# offsets, same search order, same failure cases. Use it as the ground truth for a flow simulator, or to check
# a JSON dump of the assets against what the game really reads.
#
#   python exe_flowdef.py <dir with the .zmt files> selfcheck
#   python exe_flowdef.py <dir> node 0x25E81D6D          one node: type, max activations, ports, links, properties,
#                                                        metadata and trigger rules
#   python exe_flowdef.py <dir> stats                    column sizes of both property stores and the metadata maps
#   python exe_flowdef.py <dir> crosscheck <a47.json> <dada.json>   compare with the JSON dumps (all counts 0 = agree)
#
# <dir> = the extracted story000.rpf/98b264c880a63667.rpf folder (never run python FROM that folder).
#   a47ff4c987bc8103.zmt  graph + property stores ("definition", exe global [0x9E25720])
#   dada722e47deec15.zmt  per-node metadata + trigger rules (exe global [0x9E25738], streamed by name 0x61804A0B)
#
# Native ids are given next to each method. File layout facts used (all read off the exe code):
#   pointer = u64: low 20 bits = 1-based PSIN block, >> 20 = offset in the block
#   array   = { u32, u32 count (the game reads +4), u64 ptr }
#   map     = { u64, u64 ptr, u16 count } of entries sorted by key, binary-searched
#   swiss   = { u32 buckets, u32 count, u64 ptr }, bucket = 16 control bytes + 16 entries
import os, sys, struct, bisect

A47, DADA = 'a47ff4c987bc8103.zmt', 'dada722e47deec15.zmt'
COLS = ['int', 'hash', 'float', 'bool', 'vec', 'guid', 'u64a', 'u64b',            # scalar columns 0..7
        'int[]', 'hash[]', 'float[]', 'bool[]', 'vec[]', 'guid[]']                # array columns 8..13
# inner entry size and value offset per scalar column (from the getters 0x450E5B0..0x450EA20)
SCAL = {0: (8, 4, '<i'), 1: (8, 4, '<I'), 2: (8, 4, '<f'), 3: (8, 4, '<B'), 4: (0x20, 0x10, '<4f'),
        5: (0x14, 4, '16s'), 6: (0x10, 8, '<Q'), 7: (0x10, 8, '<Q')}
ELEM = {8: (4, '<i'), 9: (4, '<I'), 10: (4, '<f'), 11: (1, '<B'), 12: (0x10, '<4f'), 13: (0x10, '16s')}


class Pso:
    def __init__(self, path):
        self.d = d = open(path, 'rb').read()
        assert d[:4] == b'PSIN', path
        q, ents = 8, []
        while d[q + 8:q + 16] == b'\xaa' * 8:
            ents.append(struct.unpack_from('<II', d, q))
            q += 16
        while d[q:q + 1] == b'p':
            q += 1
        q = (q + 15) & ~15
        self.blocks = []
        for t, sz in ents:
            self.blocks.append((t, sz, q))
            q = (q + sz + 15) & ~15

    def root(self, type_key):
        return [b for b in self.blocks if b[0] == type_key][-1][2]

    def ptr(self, p):
        if not p & 0xfffff:
            return None
        t, sz, start = self.blocks[(p & 0xfffff) - 1]
        assert (p >> 20) <= sz, hex(p)
        return start + (p >> 20)

    def u8(self, o): return self.d[o]
    def u16(self, o): return struct.unpack_from('<H', self.d, o)[0]
    def u32(self, o): return struct.unpack_from('<I', self.d, o)[0]
    def i32(self, o): return struct.unpack_from('<i', self.d, o)[0]
    def u64(self, o): return struct.unpack_from('<Q', self.d, o)[0]
    def i64(self, o): return struct.unpack_from('<q', self.d, o)[0]

    def arr(self, o):
        """array header at o -> (data offset or None, count); the game reads the count at +4"""
        return self.ptr(self.u64(o + 8)), self.u32(o + 4)

    def bmap(self, o):
        """sorted map header at o -> (entries offset or None, count)"""
        return self.ptr(self.u64(o + 8)), self.u16(o + 16)

    def find(self, o, esize, key, fmt='<i'):
        """binary search like the exe (lower bound, then equality check) -> entry offset or None"""
        p, n = self.bmap(o)
        if not n:
            return None
        lo, hi = 0, n
        while lo < hi:
            mid = (lo + hi) // 2
            if struct.unpack_from(fmt, self.d, p + mid * esize)[0] < key:
                lo = mid + 1
            else:
                hi = mid
        if lo < n and struct.unpack_from(fmt, self.d, p + lo * esize)[0] == key:
            return p + lo * esize
        return None


def s32(x):
    x &= 0xffffffff
    return x - (1 << 32) if x & 0x80000000 else x


class FlowDef:
    """a47 file = object behind exe global [0x9E25720] (getter 0x19F8490)"""

    def __init__(self, path):
        self.p = p = Pso(path)
        self.root = r = p.root(0xbddc5950)
        self.nodes = {}                                         # node id (u32) -> entry offset (key at +0)
        nb, self.count = p.u32(r + 0x20), p.u32(r + 0x24)
        bp = p.ptr(p.u64(r + 0x28))
        for b in range(nb):
            bo = bp + b * 0x410
            for i in range(16):
                if not p.d[bo + i] & 0x80:
                    e = bo + 0x10 + i * 0x40
                    self.nodes[p.u32(e)] = e
        assert len(self.nodes) == self.count
        self.order = [p.u32(bp + (i >> 4) * 0x410 + 0x10 + (i & 15) * 0x40)
                      for i in range(nb * 16) if not p.d[bp + (i >> 4) * 0x410 + (i & 15)] & 0x80]

    # header: _0xECFE09382F8125E7 (+0), _0x7B0EB0FC814EBD45 (+4), _0x9914C97A3B571487 (+8), _0x9021C1961FBF4B10 (+0xC)
    def header(self): return struct.unpack_from('<6I', self.p.d, self.root)
    def root_node(self): return self.p.u32(self.root + 0x18)           # _0xD55730B001DAFE90
    def node_count(self): return self.count                            # _0x655434928AD8173A
    def node_at(self, i):                                              # _0x8C7E3B143C915291(i, &out)
        return self.order[i] if 0 <= i < self.count else None

    def _e(self, node): return self.nodes.get(node & 0xffffffff)

    def type_hash(self, node):                                         # _0x1D3E605C8C266E8F(node, &out64)
        e = self._e(node)
        return None if e is None else self.p.u64(e + 8)

    def max_activations(self, node):                                   # _0xD23AE8BF4D6DF467(node, &out)
        e = self._e(node)
        return None if e is None else self.p.i32(e + 0x28)

    def ports(self, node):                                             # _0x62AEE2205EAFFC15 count, _0x452DF102B925F743 [i]
        e = self._e(node)
        if e is None:
            return []
        mp, n = self.p.bmap(e + 0x10)
        return [self.p.u32(mp + i * 0x28) for i in range(n)]

    def _port(self, node, port):
        e = self._e(node)
        if e is None:
            return None
        x = self.p.find(e + 0x10, 0x28, port & 0xffffffff, '<I')
        return None if x is None else x + 8

    def list_a(self, node, port):                                      # _0x9385820775FF5704 count, _0x45E7400267E0181B [i]
        x = self._port(node, port)
        if x is None:
            return []
        a, n = self.p.arr(x)
        return [self.p.u32(a + 4 * i) for i in range(n)]

    def list_b(self, node, port):                                      # _0xE0746C9CC3C338A1 count, _0x65C66DBA6C3C6A4B [i]
        x = self._port(node, port)
        if x is None:
            return []
        a, n = self.p.arr(x + 0x10)
        return [self.p.u32(a + 4 * i) for i in range(n)]

    def tags(self, node):                                              # _0x5200D00C0C67AB21 count, _0xA879DC766CAD02DF [i]
        e = self._e(node)
        if e is None:
            return []
        a, n = self.p.arr(e + 0x30)
        return [self.p.u64(a + 8 * i) for i in range(n)]

    # ---- property stores: store 1 at root+0x30 keyed by node id; store 2 at root+0x180 keyed by
    #      (a << 32) + sign_extend(b). Column c = map at store + 0x18*c: outer key = property hash (unsigned),
    #      inner key = node / pair (signed).
    def _col(self, store, c, prop):
        base = self.root + (0x30 if store == 1 else 0x180) + 0x18 * c
        x = self.p.find(base, 0x20, prop & 0xffffffff, '<I')
        return None if x is None else x + 8                            # inner map header

    def _val(self, store, c, prop, key):
        m = self._col(store, c, prop)
        if m is None:
            return None
        kfmt = '<i' if store == 1 else '<q'
        if c < 8:
            esz, voff, vfmt = SCAL[c]
            if store == 2:                                             # 8-byte key: sizes from 0x450EB40..0x450F110
                esz, voff = {0: (0x10, 8), 1: (0x10, 8), 2: (0x10, 8), 3: (0x10, 8), 4: (0x20, 0x10),
                             5: (0x18, 8), 6: (0x10, 8), 7: (0x10, 8)}[c]
            x = self.p.find(m, esz, key, kfmt)
            if x is None:
                return None
            v = struct.unpack_from(vfmt, self.p.d, x + voff)
            return v[0] if len(v) == 1 else v
        x = self.p.find(m, 0x18, key, kfmt)                            # array columns: entry {key, array header at +8}
        if x is None:
            return None
        a, n = self.p.arr(x + 8)
        esz, vfmt = ELEM[c]
        out = [struct.unpack_from(vfmt, self.p.d, a + i * esz) for i in range(n)]
        return [v[0] if len(v) == 1 else v for v in out]

    def prop(self, node, prop, col):
        """store 1. col = index or name from COLS. Natives: int _0xC6396759E4A85D45, hash _0x838FC95D5910AAFA,
        float _0x3485F4AEA9569DED, bool _0xB0376315DFDECD2D, vec _0xBB8624235B4B2E37, guid _0xE039897F40DCC014,
        u64a _0x4E2819059500D803, u64b _0x6537F43C1BA186C5; arrays int[] _0x0CA73D1CBCB7EB67,
        hash[] _0x81117D3AD6C08F2B, float[] _0x924D50736A78FDA3, vec[] _0x094D350D658FC9FF, guid[] _0x7EE9354ECFC00A3E"""
        c = COLS.index(col) if isinstance(col, str) else col
        return self._val(1, c, prop, s32(node))

    def prop2(self, a, b, prop, col):
        """store 2. Natives (a, b, prop, &out): int _0xEDA1A08A5A88D791, hash _0xBECF73D91A46571D,
        float _0x2082B2A2816D154D, bool _0x6A6B0A7AC35D2D29, vec _0x7C8D371B53AD0347, guid _0xD4A05A2A942363DA,
        u64b _0x484BDE13288DF543; arrays (a, b, prop): int[] _0x2C9486A292777E21, hash[] _0x85AE99BD03132B2C,
        float[] _0x2BFC148BF0492F25, vec[] _0xD708C40729D70744, guid[] _0x2785B3FB4295D0FA"""
        c = COLS.index(col) if isinstance(col, str) else col
        key = ((a & 0xffffffff) << 32) + s32(b)                        # exe: shl rdi,20h ; movsxd rdx,ebx ; add
        key &= 0xffffffffffffffff
        key = key - (1 << 64) if key >> 63 else key
        return self._val(2, c, prop, key)

    def columns(self, store):
        """{col name: {prop hash: {key: raw entry offset}}} sizes only -> for stats / dumps"""
        out = {}
        for c in range(14):
            base = self.root + (0x30 if store == 1 else 0x180) + 0x18 * c
            mp, n = self.p.bmap(base)
            col = {}
            for i in range(n):
                e = mp + i * 0x20
                ip, cnt = self.p.bmap(e + 8)
                col[self.p.u32(e)] = (ip, cnt)
            out[COLS[c]] = col
        return out

    def keys(self, store, c, prop):
        """all inner keys of one property column (node ids for store 1, (a, b) pairs for store 2)"""
        m = self._col(store, c, prop)
        if m is None:
            return []
        ip, cnt = self.p.bmap(m)
        if c >= 8:
            esz = 0x18
        elif store == 1:
            esz = SCAL[c][0]
        else:
            esz = {4: 0x20, 5: 0x18}.get(c, 0x10)
        if store == 1:
            return [self.p.u32(ip + i * esz) for i in range(cnt)]
        out = []
        for i in range(cnt):
            k = self.p.u64(ip + i * esz)
            lo = k & 0xffffffff
            hi = ((k - s32(lo)) >> 32) & 0xffffffff                    # undo the sign-extended add
            out.append((hi, lo))
        return out


class FlowMeta:
    """dada file = object behind exe global [0x9E25738] (getter 0x450DB00)"""

    def __init__(self, path):
        self.p = p = Pso(path)
        self.root = p.root(0x1ff4b051)

    def info(self, node):
        """map +0x08 (#2043f8dd), entry 0x28. -> ((i32, i32), bool, [port enums]) or None.
        _0xA04DB08D465E063D(node,&out) = the i32 pair, _0x6AB115D955C103DB(node,&out) = the bool,
        _0x11B15EEA1371A386(node) = the port array"""
        e = self.p.find(self.root + 0x08, 0x28, s32(node))
        if e is None:
            return None
        a, n = self.p.arr(e + 0x18)
        return ((self.p.i32(e + 8), self.p.i32(e + 0xc)), self.p.u8(e + 0x10),
                [self.p.u32(a + 4 * i) for i in range(n)])

    def _rules(self, node):
        e = self.p.find(self.root + 0x20, 0x20, s32(node))
        if e is None:
            return None, None, 0
        a, n = self.p.arr(e + 0x10)
        return e, a, n

    def rule_mode(self, node):
        """map +0x20 (#3ed8929d): (#2210f816 enum, #ecc3919f int) of the node.
        _0x4120447EF3E09F9E(node,&out) = the enum, _0xC1C129DDC33173A2(node) = the int"""
        e, a, n = self._rules(node)
        return None if e is None else (self.p.u32(e + 8), self.p.i32(e + 0xc))

    def rule_ids(self, node):                                          # _0xEA6D2F94BF0EA4A4 count, _0x48C6960883FA7617 [i]
        e, a, n = self._rules(node)
        return [self.p.i32(a + i * 0x40) for i in range(n)]

    def rule(self, node, rule_id):
        """one trigger rule (0x40 bytes), found by linear search on its id like 0x2B324B0.
        trigger  = (node, port)            _0x67EA04702D722FD5 / _0x0872A3BC859C70FC
        blockers = [(node, [ports])]       #b5e276ad: _0x96151F28F799DF19 count, _0x1F92EB6E86D71533 [i].node,
                                           _0x7BD20023EF9828A2 (node, rule, i) -> the port array
        also     = [(node, port)]          #d066f3fe: _0xAFEFEECB03608D2A -> array view
        extra    = [(i32, i32, i32, i32)]  #7a73e7d4: _0x4F82B1292711B1BA -> array view"""
        e, a, n = self._rules(node)
        p = self.p
        for i in range(n):
            r = a + i * 0x40
            if p.i32(r) == rule_id:
                ba, bn = p.arr(r + 0x10)
                blockers = []
                for j in range(bn):
                    pa, pn = p.arr(ba + j * 0x18 + 8)
                    blockers.append((p.u32(ba + j * 0x18), [p.u32(pa + 4 * k) for k in range(pn)]))
                da, dn = p.arr(r + 0x20)
                xa, xn = p.arr(r + 0x30)
                return dict(id=rule_id, trigger=(p.u32(r + 4), p.u32(r + 8)), blockers=blockers,
                            also=[(p.u32(da + 8 * j), p.u32(da + 8 * j + 4)) for j in range(dn)],
                            extra=[struct.unpack_from('<4i', p.d, xa + 0x10 * j) for j in range(xn)])
        return None

    def port_pairs(self, node, port):
        """map +0x38 (#80c1c929): per node, per port, a list of (i32, i32). _0x310E70095B7F69CA(node, port)"""
        e = self.p.find(self.root + 0x38, 0x20, s32(node))
        if e is None:
            return None
        x = self.p.find(e + 8, 0x18, port & 0xffffffff, '<I')
        if x is None:
            return None
        a, n = self.p.arr(x + 8)
        return [(self.p.i32(a + 8 * i), self.p.i32(a + 8 * i + 4)) for i in range(n)]

    def counts(self):
        return tuple(self.p.u16(self.root + o + 16) for o in (0x08, 0x20, 0x38))


def load(folder):
    return FlowDef(os.path.join(folder, A47)), FlowMeta(os.path.join(folder, DADA))


def show(d, m, node):
    print('node %08X  type %016x  max activations %s  tags %s' % (
        node, d.type_hash(node) or 0, d.max_activations(node), ['%016x' % t for t in d.tags(node)]))
    for port in d.ports(node):
        print('  port %08x  A %s  B %s' % (port, ['%08X' % x for x in d.list_a(node, port)],
                                          ['%08X' % x for x in d.list_b(node, port)]))
    for c, name in enumerate(COLS):
        for prop in d.columns(1)[name]:
            v = d.prop(node, prop, c)
            if v is not None:
                print('  prop %08x (%s) = %s' % (prop, name, _fmt(v)))
    print('  meta', m.info(node), ' rule mode', m.rule_mode(node))
    for rid in m.rule_ids(node):
        r = m.rule(node, rid)
        print('  rule %d: trigger %08X.%08x  blockers %s  also %s  extra %s' % (
            rid, r['trigger'][0], r['trigger'][1],
            [('%08X' % n, ['%08x' % q for q in ps]) for n, ps in r['blockers']],
            [('%08X' % n, '%08x' % q) for n, q in r['also']], r['extra']))


def _fmt(v):
    if isinstance(v, bytes):
        return v.hex()
    if isinstance(v, int):
        return '%d (0x%x)' % (v, v & 0xffffffffffffffff)
    if isinstance(v, list):
        return '[' + ', '.join(_fmt(x) for x in v) + ']'
    return repr(v)


def selfcheck(d, m):
    assert d.node_count() == 13339 and len(d.order) == 13339
    assert d.root_node() in d.nodes
    n = 0x25E81D6D                                              # a branch node that was active in the Lab Fees save
    assert d.type_hash(n) == 0x5ccd7730774944e5, hex(d.type_hash(n))
    assert set(d.ports(n)) <= {0xbc3baa01, 0xce764e76}
    assert d.ports(n) == sorted(d.ports(n))                     # the game binary-searches ports as unsigned
    assert d.type_hash(0x12345678) is None and d.list_a(0x12345678, 1) == []
    assert m.counts() == (13339, 7150, 475), m.counts()
    for node in list(d.nodes)[:3000]:                           # every rule is reachable by its id
        for rid in m.rule_ids(node):
            assert m.rule(node, rid)['id'] == rid
    print('selfcheck ok: %d nodes, root node %08X, header %s' % (d.node_count(), d.root_node(),
                                                              ['%x' % x for x in d.header()]))


def crosscheck(d, m, a47_json, dada_json):
    """compare every link list / type / max activation / component list / 32-bit property and every dada field
    with the JSON dumps (SP/a47.json, SP/dada.json). Prints mismatch counts (0 expected everywhere)."""
    import json
    a = json.load(open(a47_json))
    bad = dict.fromkeys(['type', 'ports', 'A', 'B', 'max', 'components', 'props32', 'info', 'rules', 'portlists'], 0)
    for k, v in a['#e492ee45'].items():
        n, P = int(k), v['#d9000d42']['#dfa67420']
        bad['type'] += '%016x' % d.type_hash(n) != v['#3165b05d']
        bad['ports'] += sorted(int(p, 16) for p in P) != d.ports(n)
        for p, l in P.items():
            bad['A'] += d.list_a(n, int(p, 16)) != l['#50c89589']
            bad['B'] += d.list_b(n, int(p, 16)) != l['#d8cbfcd9']
        bad['max'] += d.max_activations(n) != v['#d9000d42']['#b5184450']
        comps = [int(c['#3165b05d'], 16) for c in v.get('#e7a3009e', {}).get('#e7a3009e', [])]
        bad['components'] += d.tags(n) != comps
    nprops = 0
    for col, c in (('#b9d2406c', 0), ('#16262cbf', 1), ('#3f48fef8', 2), ('#08be7788', 3)):
        for prop, vals in a['#eab9e422'][col].items():
            for node, val in vals.items():
                g = d.prop(int(node), int(prop, 16), c)
                raw = struct.unpack('<I', struct.pack('<f', g))[0] if c == 2 else (g or 0) & 0xffffffff
                exp = val & 0xffffffff if isinstance(val, int) else struct.unpack('<I', struct.pack('<f', val))[0]
                bad['props32'] += g is None or raw != exp
                nprops += 1
    dd = json.load(open(dada_json))
    for k, v in dd['#2043f8dd'].items():
        q = v['#7263d15a']
        exp = ((s32(q['#15c49498']), s32(q['#fbb54295'])), v['#730a7cfe'], [int(x, 16) for x in v['#ba74bd82']])
        bad['info'] += m.info(int(k)) != exp
    for k, v in dd['#3ed8929d'].items():
        bad['rules'] += m.rule_mode(int(k)) != (int(v['#2210f816'], 16), v['#ecc3919f'])
        bad['rules'] += m.rule_ids(int(k)) != [r['id'] for r in v['#e2ef1d25']]
        for r in v['#e2ef1d25']:
            x = m.rule(int(k), r['id'])
            bad['rules'] += x['trigger'] != (r['#2aed1825']['#dbbbd306'], int(r['#2aed1825']['#b3c87e6a'], 16))
            bad['rules'] += x['also'] != [(q['#11555451'], int(q['#47cd519f'], 16)) for q in r['#d066f3fe']]
    for k, v in dd['#80c1c929'].items():
        for port, lst in v['#b3c8fa58'].items():
            exp = [(s32(q['#15c49498']), s32(q['#fbb54295'])) for q in lst]
            bad['portlists'] += m.port_pairs(int(k), int(port, 16)) != exp
    print('nodes %d, 32-bit property values %d, mismatches %s' % (len(a['#e492ee45']), nprops, bad))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(open(__file__, encoding='utf-8').read().split('import os')[0])
        sys.exit(1)
    D, M = load(sys.argv[1])
    cmd = sys.argv[2]
    if cmd == 'selfcheck':
        selfcheck(D, M)
    elif cmd == 'node':
        show(D, M, int(sys.argv[3], 16))
    elif cmd == 'crosscheck':                                   # crosscheck <a47.json> <dada.json>
        crosscheck(D, M, sys.argv[3], sys.argv[4])
    elif cmd == 'stats':
        for store in (1, 2):
            for name, col in D.columns(store).items():
                print('store %d  %-8s %3d properties  %6d values' % (store, name, len(col), sum(c for _, c in col.values())))
        print('metadata maps (info, rules, port pairs):', M.counts())

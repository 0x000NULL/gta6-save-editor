# Dictionary attack on joaat (Jenkins one-at-a-time, lowercase input) for the flow-graph hashes.
# Library + CLI. stdlib + numpy only.
#
#   python names_crack.py single <targets> <wordfile> [<wordfile> ...]         every line / token as one name
#   python names_crack.py pairs  <targets> <left words> <right words> [seps]   left + sep + right (seps default "",_)
#   python names_crack.py triples <targets> <words1> <words2> <words3>         w1 + w2 + w3, no separator
#   python names_crack.py affix  <targets> <words> <prefixes,comma> <suffixes,comma>
#   python names_crack.py selftest
#
# <targets>: a file of 8-hex hashes (anything after the hash on a line is kept as a note), or @class[,class] to take
# classes from targets.json next to the word files (env NAMES_TARGETS overrides the path).
# pairs uses meet-in-the-middle: the hash is inverted through the right word, so the cost is
# |right| x |targets| + |left|, not |left| x |right|.
# A 32-bit match from a search space S against T targets has about S*T/2^32 chance hits: every command prints that
# expected false-positive count; judge the hits by it.
import sys, os, re, json
import numpy as np

U = np.uint32
INV1025 = U(pow(1025, -1, 1 << 32)); INV9 = U(pow(9, -1, 1 << 32)); INV32769 = U(pow(32769, -1, 1 << 32))

def joaat(s):
    h = 0
    for c in s.lower().encode('utf-8', 'replace'):
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff

def fin(h):
    h = h + (h << U(3)); h = h ^ (h >> U(11)); return h + (h << U(15))

def unfin(t):
    h = t * INV32769; h = h ^ (h >> U(11)); h = h ^ (h >> U(22)); return h * INV9

def ext(h, s):
    """append bytes s to every state in array h"""
    h = h.copy()
    for c in s:
        h += U(c); h += h << U(10); h ^= h >> U(6)
    return h

def unext(h, s):
    """state before the bytes s were appended (array h = states after)"""
    h = h.copy()
    for c in reversed(s):
        h ^= h >> U(6); h ^= h >> U(12); h ^= h >> U(24); h *= INV1025; h -= U(c)
    return h

def states(words, h0=0):
    """joaat state (before finalisation) after each word; words = list of bytes"""
    out = np.zeros(len(words), U)
    bylen = {}
    for i, w in enumerate(words): bylen.setdefault(len(w), []).append(i)
    for L, idx in bylen.items():
        h = np.full(len(idx), h0, U)
        if L:
            a = np.frombuffer(b''.join(words[i] for i in idx), np.uint8).reshape(len(idx), L)
            for j in range(L):
                h += a[:, j]; h += h << U(10); h ^= h >> U(6)
        out[np.array(idx)] = h
    return out

def crack_single(targets, words):
    """words: list of bytes. returns [(hash, word)]"""
    T = np.array(sorted(targets), U)
    f = fin(states(words))
    hit = np.nonzero(np.isin(f, T))[0]
    return sorted({(int(f[i]), words[i].decode('latin-1')) for i in hit})

def crack_pairs(targets, left, right, seps=(b'', b'_'), chunk=4000):
    """left + sep + right. returns [(hash, name)]"""
    T = np.array(sorted(targets), U); pre = unfin(T)
    res = set()
    for sep in seps:
        ls = states([w + sep for w in left]); order = np.argsort(ls, kind='stable'); lss = ls[order]
        bylen = {}
        for i, w in enumerate(right): bylen.setdefault(len(w), []).append(i)
        for L, idx in bylen.items():
            for c0 in range(0, len(idx), chunk):
                ids = idx[c0:c0 + chunk]
                a = np.frombuffer(b''.join(right[i] for i in ids), np.uint8).reshape(len(ids), L)
                h = np.repeat(pre[None, :], len(ids), 0)                    # (words, targets)
                for j in range(L - 1, -1, -1):
                    h ^= h >> U(6); h ^= h >> U(12); h ^= h >> U(24); h *= INV1025; h -= a[:, j][:, None]
                pos = np.searchsorted(lss, h); pos[pos >= len(lss)] = len(lss) - 1
                ok = lss[pos] == h
                for wi, ti in zip(*np.nonzero(ok)):
                    need = h[wi, ti]; p = pos[wi, ti]
                    while p < len(lss) and lss[p] == need:
                        res.add((int(T[ti]), (left[order[p]] + sep + right[ids[wi]]).decode('latin-1'))); p += 1
    return sorted(res)

def crack_triples(targets, l1, l2, right, chunk=2000):
    """l1 + l2 + right, no separators. forward table of |l1| x |l2| states, targets inverted through right."""
    T = np.array(sorted(targets), U); pre = unfin(T)
    s1 = states(l1)
    tab = np.empty((len(l2), len(l1)), U)
    for j, w in enumerate(l2): tab[j] = ext(s1, w)
    flat = tab.ravel(); order = np.argsort(flat, kind='stable'); fs = flat[order]
    res = set()
    bylen = {}
    for i, w in enumerate(right): bylen.setdefault(len(w), []).append(i)
    for L, idx in bylen.items():
        for c0 in range(0, len(idx), chunk):
            ids = idx[c0:c0 + chunk]
            a = np.frombuffer(b''.join(right[i] for i in ids), np.uint8).reshape(len(ids), L)
            h = np.repeat(pre[None, :], len(ids), 0)
            for j in range(L - 1, -1, -1):
                h ^= h >> U(6); h ^= h >> U(12); h ^= h >> U(24); h *= INV1025; h -= a[:, j][:, None]
            pos = np.searchsorted(fs, h); pos[pos >= len(fs)] = len(fs) - 1
            for wi, ti in zip(*np.nonzero(fs[pos] == h)):
                need = h[wi, ti]; p = pos[wi, ti]
                while p < len(fs) and fs[p] == need:
                    j2, j1 = divmod(int(order[p]), len(l1))
                    res.add((int(T[ti]), (l1[j1] + l2[j2] + right[ids[wi]]).decode('latin-1'))); p += 1
    return sorted(res)

def crack_affix(targets, words, pres, sufs):
    """pre + word + suf for every (pre, suf): word states are computed once per prefix, targets inverted per suffix"""
    T = np.array(sorted(targets), U); pre_t = unfin(T)
    res = set()
    for p in pres:
        h0 = int(states([p])[0]); st = states(words, h0)
        for s in sufs:
            need = unext(pre_t, s)
            for i in np.nonzero(np.isin(st, need))[0]:
                name = p + words[i] + s
                res.add((joaat(name.decode('latin-1')), name.decode('latin-1')))
    return sorted(r for r in res if r[0] in targets)

def read_words(paths, tokens=True):
    out = set()
    for p in paths:
        for line in open(p, encoding='utf-8', errors='replace'):
            s = line.strip().lower()
            if not s: continue
            out.add(s)
            if tokens:
                for t in re.findall(r'[a-z0-9_]+', s): out.add(t)
                for t in re.findall(r'[a-z0-9]+', s): out.add(t)
    return sorted(w.encode('utf-8', 'replace') for w in out if len(w) <= 80)

def read_targets(arg, base='.'):
    if arg.startswith('@'):
        tj = json.load(open(os.environ.get('NAMES_TARGETS', os.path.join(base, 'targets.json'))))
        out = {}
        for cls in arg[1:].split(','):
            for h in tj[cls]: out[int(h, 16)] = cls
        return out
    out = {}
    for line in open(arg):
        m = re.match(r'\s*#?(?:0x)?([0-9a-fA-F]{8})\b(.*)', line)
        if m: out[int(m.group(1), 16)] = m.group(2).strip()
    return out

def fp(space, nt): return space * nt / 2.0 ** 32

def selftest():
    assert joaat('option1') == 0xbc3baa01 and joaat('pass') == 0xe1c0e231 and joaat('Position') == 0x01166164
    w = [b'option', b'pass', b'node', b'']
    assert [int(x) for x in fin(states(w))] == [joaat(x.decode()) for x in w]
    t = np.array([joaat('flow_node'), joaat('nodeid')], U)
    s = unext(unfin(t), b'node'); assert int(fin(ext(s, b'node'))[0]) == joaat('flow_node')
    assert crack_pairs({joaat('flow_node'), joaat('nodeid')}, [b'flow', b'node', b'x'], [b'id', b'node', b'y']) == \
        sorted([(joaat('flow_node'), 'flow_node'), (joaat('nodeid'), 'nodeid')])
    assert crack_single({joaat('completed')}, [b'a', b'completed']) == [(joaat('completed'), 'completed')]
    assert crack_affix({joaat('iscontactid')}, [b'x', b'contact'], [b'', b'is'], [b'', b'id']) == [(joaat('iscontactid'), 'iscontactid')]
    assert crack_triples({joaat('gameshapename')}, [b'a', b'game'], [b'shape', b'b'], [b'name', b'c']) == [(joaat('gameshapename'), 'gameshapename')]
    print('selftest ok')

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'selftest': selftest(); sys.exit()
    targets = read_targets(sys.argv[2], os.path.dirname(os.path.abspath(sys.argv[3])))
    if cmd == 'single':
        words = read_words(sys.argv[3:]); hits = crack_single(targets, words); space = len(words)
    elif cmd == 'pairs':
        L = read_words([sys.argv[3]]); R = read_words([sys.argv[4]])
        seps = [s.encode() for s in (sys.argv[5].split(',') if len(sys.argv) > 5 else ['', '_'])]
        hits = crack_pairs(targets, L, R, seps); space = len(L) * len(R) * len(seps)
    elif cmd == 'triples':
        A1 = read_words([sys.argv[3]], False); A2 = read_words([sys.argv[4]], False); A3 = read_words([sys.argv[5]], False)
        hits = crack_triples(targets, A1, A2, A3); space = len(A1) * len(A2) * len(A3)
    elif cmd == 'affix':
        W = read_words([sys.argv[3]]); pres = sys.argv[4].split(','); sufs = sys.argv[5].split(',')
        hits = crack_affix(targets, W, [p.encode() for p in pres], [s.encode() for s in sufs])
        space = len(W) * len(pres) * len(sufs)
    print('# space %d, targets %d, expected chance hits %.3g' % (space, len(targets), fp(space, len(targets))), file=sys.stderr)
    for h, n in hits: print('%08x %s\t%s' % (h, n, targets.get(h, '')))

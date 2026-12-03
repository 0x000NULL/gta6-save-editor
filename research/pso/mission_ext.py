# joaat "length extension": from joaat(X) alone compute joaat(X + suffix). The final mix of Jenkins one-at-a-time is
# invertible, so text keys derived from a mission id (title = joaat(id), map label before the mission = joaat(id + '_pm'),
# description = joaat(id + '_desc')) can be checked without knowing the id string.
# Run:  python mission_ext.py <hash hex> <suffix> [<suffix> ...]      e.g.  python mission_ext.py c8513199 _pm _desc
# Self-check: python mission_ext.py      (asserts the identity on a known id and prints the two Lab Fees offers)
import sys
M = 0xffffffff
def unfin(h):
    h = (h * pow(1 + (1 << 15), -1, 1 << 32)) & M      # undo h += h << 15
    x = h
    for _ in range(3): x = h ^ (x >> 11)                # undo h ^= h >> 11
    return (x * pow(9, -1, 1 << 32)) & M                # undo h += h << 3
def cont(h, s):
    for c in s.lower().encode():
        h = (h + c) & M; h = (h + (h << 10)) & M; h ^= h >> 6
    return h
def fin(h):
    h = (h + (h << 3)) & M; h ^= h >> 11; return (h + (h << 15)) & M
def joaat(s): return fin(cont(0, s))
def ext(hash_, suffix): return fin(cont(unfin(hash_), suffix))
if __name__ == '__main__':
    for known in ('com_kbos_shop', 'int_chase', 'mtl_drive'):
        for suf in ('_pm', '_desc'): assert ext(joaat(known), suf) == joaat(known + suf)
    if len(sys.argv) < 3:
        print('self-check ok')
        print('c8513199 (title "Pipework")            + _pm -> %08x  (expected bc09a269 "Collect Mandy\'s Rent")' % ext(0xc8513199, '_pm'))
        print('5ae70594 (com_kbos_colat)             + _pm -> %08x  (expected 173f4bae "Go See Cal")' % ext(0x5ae70594, '_pm'))
    else:
        h = int(sys.argv[1], 16)
        for s in sys.argv[2:]: print('%08x + %r -> %08x' % (h, s, ext(h, s)))

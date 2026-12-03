# Typed view of objects in a heapsnap.py snapshot.   python -I heapobj.py <snap dir> <addr hex> [qwords=24] [depth=0]
import json, os, struct, sys
snap = sys.argv[1]; idx = json.load(open(os.path.join(snap, 'index.json')))
R = [(int(r['base'], 16), open(os.path.join(snap, '%X.bin' % int(r['base'], 16)), 'rb').read()) for r in idx['regions']]
T = {int(k, 16): v for k, v in idx['types'].items()}
MASK = 0x00FFFFFFFFFFFFFF
def q(a):
    for b, d in R:
        if b <= a <= b + len(d) - 8: return struct.unpack_from('<Q', d, a - b)[0]
    return None
def ty(a):
    h = q(a)
    if h is None: return None
    t = T.get(h & MASK)
    return '%s:T%d' % (t[0], t[1]) if t else None
def show(a, n=24, depth=0, ind=''):
    print('%s%X  %s' % (ind, a, ty(a) or '(no type)'))
    for i in range(1, n):
        v = q(a + 8 * i)
        if v is None: break
        t = ty(v) if v and v % 8 == 0 else None
        print('%s  +0x%02X  %016X%s' % (ind, 8 * i, v, '  -> ' + t if t else ''))
        if t and depth > 0: show(v, 8, depth - 1, ind + '      ')
if __name__ == '__main__':
    show(int(sys.argv[2], 16), int(sys.argv[3]) if len(sys.argv) > 3 else 24, int(sys.argv[4]) if len(sys.argv) > 4 else 0)

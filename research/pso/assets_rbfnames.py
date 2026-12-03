# Collects every plain-text string of RBF0 files (element names, attribute names/values, text content; text content is
# also split on spaces) and writes {joaat hex: string} as JSON. Run:
#   python -I assets_rbfnames.py <out.json> <file or folder> [...]
# joaat = Jenkins one-at-a-time over the lower-cased string (the title's 32-bit name hash).
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assets_rbf

def joaat(s):
    h = 0
    for c in s.lower().encode('latin-1', 'replace'):
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff
assert joaat('player_jason') == 0x072b3ff4 and joaat('pass') == 0xe1c0e231      # values known from FLOW.md

def strings(el, out):
    if el['name']: out.add(el['name'])
    for k, v in el['attrs'].items():
        out.add(k.rstrip('+'))
        if isinstance(v, str): out.add(v)
    if el['text']:
        out.add(el['text']); out.update(el['text'].split())
    for k in el['kids']: strings(k, out)

if __name__ == '__main__':
    out = set(); nfiles = 0
    for src in sys.argv[2:]:
        files = [os.path.join(src, f) for f in os.listdir(src)] if os.path.isdir(src) else [src]
        for f in files:
            with open(f, 'rb') as fh:
                if fh.read(4) != b'RBF0': continue
                d = b'RBF0' + fh.read()
            try: root, _ = assets_rbf.parse(d)
            except Exception as e: print('ERR', f, type(e).__name__, e); continue
            strings(root, out); nfiles += 1
    names = {}
    for s in sorted(out):
        if s: names.setdefault('%08x' % joaat(s), s)
    json.dump(names, open(sys.argv[1], 'w'), indent=0, sort_keys=True)
    print('RBF files', nfiles, 'strings', len(out), 'hashes', len(names), '->', sys.argv[1])

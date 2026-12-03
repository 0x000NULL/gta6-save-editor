# Batch-decodes every .zmt of a folder into <out dir>/<name>.json and prints one status line per file.
# PSO files ('PSIN' magic) go through assets_psojson.Pso, 'RBF0' files through assets_rbf.
# Run (from anywhere, never from inside the extracted game data):
#   python -I assets_decode.py <folder with .zmt> <out dir> [name ...]
# Files that fail are reported with the exception; nothing is written for them.
import sys, os, json, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.setrecursionlimit(10000)
from assets_psojson import Pso
from lsch import nm
import assets_rbf

def decode(path):
    """-> (kind, json-able object, info string)"""
    d = open(path, 'rb').read(4)
    if d == b'RBF0':
        root, names = assets_rbf.parse(open(path, 'rb').read())
        return 'RBF0', assets_rbf.simple(root), 'root %s names %d' % (root['kids'][0]['name'], len(names))
    p = Pso(path)
    r = p.root
    j = p.struct(p.by[r['type']], r['start'])
    unk = (' UNKNOWN-TYPES %s' % {hex(k): v for k, v in p.unknown.items()}) if p.unknown else ''
    if p.synth: unk += ' synth-templates %s' % sorted(set(p.synth))
    if p.dups: unk += ' duplicate-map-keys %d' % p.dups
    if p.base_root is not r: unk += ' (psojson.py root would be %s)' % nm(p.base_root['type'])
    return 'PSO', j, 'root %s rootsize 0x%x blocks %d structs %d%s' % (nm(r['type']), r['size'], len(p.BL), len(p.S), unk)

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    only = set(sys.argv[3:])
    os.makedirs(out, exist_ok=True)
    ok = bad = 0
    for f in sorted(os.listdir(src), key=lambda f: -os.path.getsize(os.path.join(src, f))):
        if not f.endswith('.zmt'): continue
        name = f[:-4]
        if only and name not in only: continue
        size = os.path.getsize(os.path.join(src, f))
        try:
            kind, j, info = decode(os.path.join(src, f))
            json.dump(j, open(os.path.join(out, name + '.json'), 'w'), indent=1)
            ok += 1
            print('OK  %s %8d %-4s %s' % (name, size, kind, info))
        except Exception as e:
            bad += 1
            tb = traceback.extract_tb(e.__traceback__)[-1]
            print('ERR %s %8d %s: %s (%s:%d)' % (name, size, type(e).__name__, str(e)[:120], os.path.basename(tb.filename), tb.lineno))
    print('decoded', ok, 'failed', bad)

# Census of PSO/RBF files in extracted trees: for every file whose first bytes are 'PSIN' or 'RBF0' prints (TSV)
#   size, kind, first LSCH struct hash (PSO; a file-type fingerprint, often but not always the root type) or root
#   element name (RBF), block count, path, and the struct types of the PSIN blocks (comma-separated hex)
# so that files of one kind (e.g. other flow graphs: a block of type bddc5950) can be found anywhere.
# Only headers are read.   python -I assets_roots.py <out.tsv> <tree dir> [...]
import os, sys, struct
from concurrent.futures import ThreadPoolExecutor

AA = bytes([0xaa]) * 8

def probe(item):
    path, size = item
    try:
        with open(path, 'rb') as f:
            h = f.read(8)
            if h[:4] == b'RBF0':
                d = h + f.read(120)
                o = 8 if d[4] == 0xfb and d[5] == 0xff else 4       # 'RBF0' FB FF u16 | 00 00 u16 len name
                n = struct.unpack_from('<H', d, o + 2)[0]
                return path, size, 'RBF0', d[o + 4:o + 4 + n].decode('latin-1'), 0, []
            if h[:4] != b'PSIN': return None
            n = struct.unpack('>I', h[4:8])[0]
            tab = f.read(min(n - 8, 1 << 16)); nb = 0               # block table: 16-byte entries up to the padding
            while tab[nb * 16 + 8:nb * 16 + 16] == AA: nb += 1
            types = sorted({struct.unpack_from('<I', tab, i * 16)[0] for i in range(nb)} - set(range(0x1000)))
            f.seek(n); s = f.read(16)
            first = '%08x' % struct.unpack_from('<I', s, 8)[0] if s[:4] == b'LSCH' else '?'
            return path, size, 'PSO', first, nb, types
    except OSError as e:
        return path, size, 'ERR', str(e), 0, []

def walk(root):
    for e in os.scandir(root):
        if e.is_dir(follow_symlinks=False): yield from walk(e.path)
        else: yield e.path, e.stat(follow_symlinks=False).st_size

if __name__ == '__main__':
    out = open(sys.argv[1], 'w', encoding='utf-8'); n = 0
    with ThreadPoolExecutor(8) as ex:
        for root in sys.argv[2:]:
            top = os.path.dirname(os.path.abspath(root))
            for r in ex.map(probe, walk(root)):
                if r is None: continue
                path, size, kind, first, nb, types = r
                out.write('\t'.join([str(size), kind, first, str(nb), os.path.relpath(path, top).replace(os.sep, '/'), ','.join('%08x' % t for t in types)]) + '\n'); n += 1
    print('PSO/RBF files', n)

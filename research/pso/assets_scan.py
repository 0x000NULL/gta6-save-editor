# Streaming raw-byte scanner: finds little-endian u32 needles (any byte alignment) in every file of extracted trees.
#   python -E -P assets_scan.py <needles.txt> <out.tsv> <tree dir> [<tree dir> ...]
# needles.txt: one "<8 hex digits> <label>" per line ('#' comments allowed). Files are read in 32 MB chunks (3 bytes
# of overlap), so nothing big is held in memory. Output (TSV): needle, label, file, file size, offset (hex),
# 24 bytes before | the 4 bytes | 24 bytes after (hex). numpy is used for a 16-bit prefix filter.
# Resumable: every finished unit (a top-level entry of <tree>/<archive>.rpf) is logged in <out.tsv>.done and skipped
# on the next run with the same output file. Self-check: `python -E -P assets_scan.py --selftest`.
import os, sys, time
import numpy as np

CHUNK = 32 << 20
NL, TAB, BS = chr(10), chr(9), chr(92)

def load_needles(path):
    out = {}
    for l in open(path, encoding='utf-8'):
        l = l.split('#')[0].strip()
        if not l: continue
        h, _, lab = l.partition(' ')
        out[int(h, 16).to_bytes(4, 'little')] = lab.strip()
    return out

def scan_buf(buf, tab, needles):
    """offsets in buf of every needle occurrence -> [(offset, needle bytes)]"""
    if len(buf) < 4: return []
    a = np.frombuffer(buf, dtype=np.uint8)
    u16 = a[:-1].astype(np.uint16); u16 |= a[1:].astype(np.uint16) << 8
    return [(c, buf[c:c + 4]) for c in np.flatnonzero(tab[u16]).tolist() if buf[c:c + 4] in needles]

def scan_file(path, tab, needles):
    hits = []
    with open(path, 'rb') as f:
        base, tail = 0, b''
        while True:
            blk = f.read(CHUNK)
            if not blk: break
            buf = tail + blk
            for off, nd in scan_buf(buf, tab, needles):
                lo = max(0, off - 24)
                hits.append((base - len(tail) + off, nd, buf[lo:off], buf[off + 4:off + 28]))
            # a hit needs 4 bytes: keep the last 3 so one split across chunks is still seen (and never seen twice)
            tail = buf[-3:]; base += len(blk)
    return hits

def table(needles):
    tab = np.zeros(65536, dtype=bool)
    for nd in needles: tab[nd[0] | nd[1] << 8] = True
    return tab

def walk(root):
    for e in os.scandir(root):
        if e.is_dir(follow_symlinks=False): yield from walk(e.path)
        else: yield e.path, e.stat(follow_symlinks=False).st_size

def selftest():
    import tempfile
    nd = {bytes.fromhex('69a209bc'): 'a', bytes.fromhex('ae4b3f17'): 'b'}
    d = tempfile.mkdtemp(); p = os.path.join(d, 'x.bin')
    global CHUNK; CHUNK = 64
    data = bytearray(os.urandom(300))
    for o in (0, 62, 126, 191, 296): data[o:o + 4] = bytes.fromhex('69a209bc')   # 62 and 126 straddle chunk borders
    data[200:204] = bytes.fromhex('ae4b3f17')
    open(p, 'wb').write(data)
    got = sorted(h[0] for h in scan_file(p, table(nd), nd))
    want = sorted(i for i in range(297) if bytes(data[i:i + 4]) in nd)
    assert got == want and {0, 62, 126, 191, 200, 296} <= set(got), (got, want)
    print('selftest OK', got)

if __name__ == '__main__':
    if sys.argv[1] == '--selftest': selftest(); sys.exit()
    from concurrent.futures import ThreadPoolExecutor
    needles = load_needles(sys.argv[1]); tab = table(needles)
    done_path = sys.argv[2] + '.done'
    done = set(open(done_path, encoding='utf-8').read().split(NL)) if os.path.exists(done_path) else set()
    out = open(sys.argv[2], 'a', encoding='utf-8')
    t0 = time.time(); nfiles = nbytes = nhits = 0
    rel = lambda p, top: os.path.relpath(p, top).replace(BS, '/')
    def one(item):
        path, size = item
        if size < 4: return path, size, []
        try: return path, size, scan_file(path, tab, needles)
        except OSError as e: print('ERR', path, e, flush=True); return path, size, []
    # 8 threads: the cost is per file open (about 16 ms each here), not CPU; file reads and numpy release the GIL
    with ThreadPoolExecutor(8) as ex:
        for root in sys.argv[3:]:
            top = os.path.dirname(os.path.abspath(root))
            subs = sorted(e.path for e in os.scandir(root) if e.is_dir(follow_symlinks=False))
            units = [root] if len(subs) != 1 else [e.path for e in os.scandir(subs[0])]   # <tree>/<archive>.rpf/* = one unit each
            for unit in sorted(units):
                key = rel(unit, top)
                if key in done: continue
                items = walk(unit) if os.path.isdir(unit) else [(unit, os.path.getsize(unit))]
                for path, size, hits in ex.map(one, items):
                    nfiles += 1; nbytes += size
                    for off, nd, pre, post in hits:
                        nhits += 1
                        out.write(TAB.join([nd[::-1].hex(), needles[nd], rel(path, top), str(size), '%x' % off, pre.hex() + '|' + nd.hex() + '|' + post.hex()]) + NL)
                    if nfiles % 5000 == 0: print('files %d  %.2f GB  hits %d  %.0fs' % (nfiles, nbytes / 1e9, nhits, time.time() - t0), flush=True)
                out.flush()
                with open(done_path, 'a', encoding='utf-8') as f: f.write(key + NL)
    print('DONE files %d  %.3f GB  hits %d  %.0fs' % (nfiles, nbytes / 1e9, nhits, time.time() - t0), flush=True)

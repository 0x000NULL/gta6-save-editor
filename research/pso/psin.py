# PSIN block table: after 'PSIN' + u32 BE size, 16-byte entries {u32 type key, u32 size, 8 x aa} until data; the data
# blocks follow, starting at the first 16-aligned offset after a run of 'p' padding.
import struct, sys
from lsch import sections, schema

def blocks(d):
    o, n = sections(d)['PSIN']
    q, ents = 8, []
    while d[q + 8:q + 16] == b'\xaa' * 8:
        ents.append(struct.unpack_from('<II', d, q)); q += 16
    while d[q:q + 1] == b'p': q += 1
    q = (q + 15) & ~15
    out = []
    for t, sz in ents:
        out.append(dict(type=t, size=sz, start=q)); q = (q + sz + 15) & ~15
    return out, q, n

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    bl, end, n = blocks(d)
    print('blocks', len(bl), 'end', hex(end), 'psin size', hex(n))
    for i, b in enumerate(bl): print(i, hex(b['type']), hex(b['size']), hex(b['start']))

# Structure dump of the content database story000_script.rpf/7f57d08aa7bc5701.rpf/2df2f9204443fc32.zdatb.
#   python -I assets_zdatb.py <zdatb file> <guidtab.json from save_guidtab.py> <out json>      (-I: input is game data)
# Prints: header, the page chain (29 pages), and the 24-byte position records {u32 id, i32 code, f32 x, y, z, u8 a, b, b, b}
# found by pattern, joined with the {GUID, id, kind} records (guidtab.json rows: [guid, id hex, kind hex, offset]).
# Writes {"pages": [...], "pos": [[offset, id hex, code, x, y, z, flags hex, kind of id or '']...]}. stdlib only.
import sys, struct, json, collections
d = open(sys.argv[1], 'rb').read()
u16 = lambda o: struct.unpack_from('<H', d, o)[0]
u32 = lambda o: struct.unpack_from('<I', d, o)[0]
print('header words', ' '.join('%08x' % u32(o) for o in range(0, 0x1c, 4)), '| file size', len(d))
assert u32(4) == len(d) and u16(8) == 29
pos, pages = 0x1c, []
while u16(pos):                           # page = {u16 size, u8 1, u8 0x1c, u16 ncols, u16 0x3c, u32 f8, u32 size-8, u32 rows, u32 data offset, ...}
    pages.append(dict(at=pos, size=u16(pos), ncols=u16(pos + 4), rows=u32(pos + 0x10), data=u32(pos + 0x14),
                      cols=[[u32(pos + 0x3c + f * 400 + k) for k in (0, 4, 0xc)] for f in range(u16(pos + 4))]))
    pos += u16(pos)
print('pages', len(pages), 'chain ends at %x' % pos, '; first data offset %x' % min(p['data'] for p in pages))
for i, p in enumerate(pages):
    print(i, 'at %x size %x cols %d rows %d data %x' % (p['at'], p['size'], p['ncols'], p['rows'], p['data']))
kind = {r[1]: r[2] for r in json.load(open(sys.argv[2]))}
recs = []
for o in range(0x23458, len(d) - 24, 4):
    r = d[o:o + 24]
    code = struct.unpack_from('<i', r, 4)[0]
    if r[21] == r[22] == r[23] and 1 <= r[21] < 12 and -1 <= code <= 12:
        x, y, z = struct.unpack_from('<fff', r, 8)
        if all(abs(v) < 20000 and v == v for v in (x, y, z)) and (x or y):
            i = '%08x' % u32(o)
            recs.append([o, i, code, round(x, 2), round(y, 2), round(z, 2), r[20:24].hex(), kind.get(i, '')])
print('position-like records', len(recs), 'with id in the GUID table', sum(1 for r in recs if r[7]))
print('by code', collections.Counter(r[2] for r in recs).most_common())
json.dump(dict(pages=pages, pos=recs), open(sys.argv[3], 'w'))

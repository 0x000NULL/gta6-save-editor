# save_guidtab.py - reads the content table of the story script data: 24-byte records {GUID, u32 content id, u32 type}.
# Source: story000_script.rpf/7f57d08aa7bc5701.rpf/2df2f9204443fc32.zdatb (extracted with vicerpf). The records sit in
# 35 runs; a record is accepted when its type word is one of the type words seen next to known records (the seed set
# below grows until nothing new is found) and a neighbour 24 bytes away is a record too.
#   python -I save_guidtab.py <2df2f9204443fc32.zdatb> <out guidtab.json>      (-I: the input is extracted game data)
# Output rows: [guid text, content id hex, type hex, file offset]. The content id is the ScriptGameCompletion id and
# the Discovery FlagState name of that content; for missions it is joaat(mission id). stdlib only.
import struct, uuid, json, sys
from collections import Counter
d = open(sys.argv[1], 'rb').read()
def w(o): return struct.unpack_from('<I', d, o)[0] if 0 <= o <= len(d) - 4 else None
c = Counter(struct.unpack_from('<I', d, o)[0] for o in range(4, len(d) - 4, 8))
seed = {0x06031d29, 0x9b8f9a35, 0x881750f6, 0xdabc6e56, 0x85e2c250, 0x042879f4, 0x81b1b9d0, 0xaef8ab2c, 0xcbde051f, 0x03574a55, 0x9258e032}
for it in range(6):
    cand = Counter()
    for o in range(0, len(d) - 24, 8):
        if w(o + 20) in seed:
            for q in (o - 24, o + 24):
                t = w(q + 20)
                if t is not None and t not in seed: cand[t] += 1
    new = {t for t, n in cand.items() if n >= 4 and t > 0x01000000 and c[t] >= 4}
    if not new: break
    seed |= new
recs = []; o = 0
while o < len(d) - 24:
    if w(o + 20) in seed and (w(o + 44) in seed or w(o - 4) in seed): recs.append(o); o += 24
    else: o += 8
runs = []
for o in recs:
    if runs and o == runs[-1][1]: runs[-1][1] = o + 24
    else: runs.append([o, o + 24])
out = [(str(uuid.UUID(bytes_le=d[o:o + 16])), '%08x' % w(o + 16), '%08x' % w(o + 20), o) for o in recs]
if __name__ == '__main__':
    print('type words', len(seed), 'records', len(recs), 'runs', len(runs), 'distinct guid', len({r[0] for r in out}), 'distinct id', len({r[1] for r in out}))
    print('types', Counter(r[2] for r in out).most_common(40))
    json.dump(out, open(sys.argv[2], 'w'))

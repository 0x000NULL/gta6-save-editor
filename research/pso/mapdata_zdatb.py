# Object index of the content database story000_script.rpf/7f57d08aa7bc5701.rpf/2df2f9204443fc32.zdatb.
# The file has 29 pages (u16 at +8); each page holds one contiguous array of 24-byte records
#   {16-byte GUID, u32 name hash, u32 type hash}      (GUID FIRST: checked on the array edges, see findings)
# name hash = joaat(object id), e.g. joaat('com_kbos_shop'); type hash = joaat of a plain word:
#   storymission 303b6e25, charactermission 9258e032, contactmission 98eb7fe1, flowtask cbde051f, activity 3e163046,
#   shop dbe4bf79, switchscene 59a76cd8, spawnscene 7eef8e06, contacttip dabc6e56, hangout 543d81c2, contact 702a90e5 ...
# The flow graph's `contentid` / `contentids` / `targetcontentid` properties are these GUIDs.
# The arrays are located by anchoring on the GUIDs the flow graph uses (cols.json from mapdata_cols.py) and walking
# both ways while the type hash stays in the set of types seen on anchors.
#   python mapdata_zdatb.py <zdatb file> <cols.json> <out.json>
import sys, struct, json
from collections import Counter

def index(d, guids):
    anch = sorted(o for o in (d.find(bytes.fromhex(g)) for g in guids) if o >= 0)
    typ = lambda o: struct.unpack_from('<I', d, o + 20)[0]
    TY = set(typ(o) for o in anch) - {0}
    while True:
        ok = lambda o: 0 <= o <= len(d) - 24 and typ(o) in TY
        recs = set()
        for a in anch:
            o = a
            while ok(o) and o not in recs: recs.add(o); o -= 24
            o = a + 24
            while ok(o) and o not in recs: recs.add(o); o += 24
        srt = sorted(recs); more = set()
        for a, b in zip(srt, srt[1:]):          # object types the flow never points at sit between two fragments
            if 24 < b - a <= 24 * 400 and (b - a) % 24 == 0: more |= {typ(o) for o in range(a + 24, b, 24)}
        if not more - TY: break
        TY |= more
    out, page, prev = [], -1, None
    for o in srt:
        if prev is None or o != prev + 24: page += 1
        prev = o
        if len(set(d[o:o + 24])) == 1: continue                 # filler record (all bytes 03) inside one array
        name, t = struct.unpack_from('<II', d, o + 16)
        out.append(dict(off=o, page=page, guid=d[o:o + 16].hex(), name='%08x' % name, type='%08x' % t))
    return out, page + 1

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); c = json.load(open(sys.argv[2]))
    guids = set()
    for v in c['nodes']['#b35dbac1'].values(): guids |= set(v.values())
    for v in c['nodes']['#9da91182']['67faa190'].values(): guids |= set(v)
    for v in c['other']['#b35dbac1'].values(): guids |= set(v.values())
    guids.discard('0' * 32)
    out, pages = index(d, guids)
    have = set(r['guid'] for r in out)
    print(len(out), 'objects in', pages, 'record arrays; file header says', struct.unpack_from('<H', d, 8)[0], 'pages')
    print(len(guids), 'GUIDs used by the flow graph;', len(guids - have), 'of them are not objects of this database')
    print('types:', Counter(r['type'] for r in out).most_common())
    assert len(have) == len(out), 'GUIDs must be unique'
    # shortcut: 28 arrays are found for 29 pages; a page no flow GUID points into stays unseen. Parse the page table to close this.
    json.dump(out, open(sys.argv[3], 'w'))

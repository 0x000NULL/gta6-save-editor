# Content objects (missions, flow tasks, ...) and the flow nodes that reference them.
# The content database story000_script.rpf/7f57d08aa7bc5701.rpf/2df2f9204443fc32.zdatb has an index of 24-byte records
# {u32 name hash, u32 type hash, 16-byte ContentId GUID}; name = joaat(content id) (for missions: joaat(mission id),
# which is also the text key of the title). Flow nodes point at content with GUID properties: f22c0512 "contentid",
# ec3f1ace "targetcontentid", 67faa190 "contentids" (list), 95581b5c, cbfa7e48, f747bf77.
# Needs: <SP>/a47.json, <SP>/alltext.pkl, the zdatb file, and the GUID columns of the flow graph as JSON, which
# mapdata_cols.py writes (python mapdata_cols.py <a47ff4c987bc8103.zmt> cols.json); default <SP>/wf1/mission/cols_mapdata.json.
# Run:  python mission_content.py <SP> <mission id | name hash | "title text"> [...]  [--cols cols.json] [--types]
#   --types    print the table of record types instead (count, name when known)
import sys, os, json, struct, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mission_ext import joaat, ext
TYPES = {0x303b6e25: 'storymission', 0x98eb7fe1: 'contactmission', 0x9258e032: 'charactermission', 0xcbde051f: 'flowtask',
         0x042879f4: 'interactiveevent', 0x03574a55: 'contactinteraction', 0xdabc6e56: 'contacttip', 0xdfb84e72: 'ambientactivity',
         0xaef8ab2c: 'aftermath', 0x3e163046: 'activity', 0xdbe4bf79: 'shop', 0x06031d29: 'discoverable', 0x9b8f9a35: 'secret',
         0x881750f6: 'puzzle', 0x8a6a62bf: 'realestate', 0x543d81c2: 'hangout', 0x702a90e5: 'contact', 0xbf5a5394: 'region',
         0xbc29ad2d: 'ambientinteraction'}
for k, v in TYPES.items(): assert joaat(v) == k
PORT = {joaat(w): w for w in 'pass fail completed activated unlocked continue read received option1 option2 option3 option4 option5'.split()}
def zdatb_records(path):
    """every 24-byte index record. shortcut: a record is a 4-aligned offset whose type hash is one of the 29 type
    hashes of the file AND whose neighbour 24 bytes before or after also is one (the records sit in contiguous arrays);
    records with an all-zero GUID (array terminators) are dropped. Counts per type are close to, not identical with,
    the page walk of mapdata's zdatb.py (a second table repeats some records); use it for lookups, not for totals."""
    d = open(path, 'rb').read()
    known = set(TYPES) | {0xf3ecdeee, 0x59a76cd8, 0x583b726f, 0x843a7830, 0x7eef8e06, 0x36b5336d, 0x85e2c250, 0x81b1b9d0, 0x5b7b1429, 0x360d78e7}
    cand = {o for o in range(0, len(d) - 23, 4) if struct.unpack_from('<I', d, o + 4)[0] in known}
    nb = cand | {o for o in range(0, len(d) - 23, 4) if struct.unpack_from('<I', d, o + 4)[0] == 0x03030303}   # filler records
    out = []
    for o in sorted(cand):
        if (o - 24 in nb or o + 24 in nb) and d[o + 8:o + 24] != bytes(16):
            name, typ = struct.unpack_from('<II', d, o); out.append((o, name, typ, d[o + 8:o + 24].hex()))
    return out
if __name__ == '__main__':
    args = sys.argv[1:]; SP = args.pop(0)
    cols = os.path.join(SP, 'wf1', 'mission', 'cols_mapdata.json')
    if '--cols' in args: i = args.index('--cols'); cols = args[i + 1]; del args[i:i + 2]
    Z = zdatb_records(os.path.join(SP, 'rpf-story000_script', 'story000_script.rpf', '7f57d08aa7bc5701.rpf', '2df2f9204443fc32.zdatb'))
    if '--types' in args:
        for t, n in collections.Counter(r[2] for r in Z).most_common(): print('%08x %5d %s' % (t, n, TYPES.get(t, '?')))
        sys.exit()
    TXT = pickle.load(open(os.path.join(SP, 'alltext.pkl'), 'rb'))[0]
    A = json.load(open(os.path.join(SP, 'a47.json'))); N = A['#e492ee45']
    C = json.load(open(cols))['nodes']
    G = collections.defaultdict(list)
    for p, per in C['#b35dbac1'].items():
        for node, g in per.items(): G[g].append((int(node), p))
    for node, l in C['#9da91182']['67faa190'].items():
        for g in l: G[g].append((int(node), '67faa190[]'))
    HP = collections.defaultdict(dict)
    for p, per in C['#16262cbf'].items():
        for node, v in per.items(): HP[int(node)][p] = v
    for a in args:
        if len(a) == 8 and all(c in '0123456789abcdef' for c in a.lower()): pick = lambda r: r[1] == int(a, 16)
        elif joaat(a) in {r[1] for r in Z}: pick = lambda r: r[1] == joaat(a)
        else: pick = lambda r: TXT.get(r[1]) == a
        print('== query %r' % a)
        for o, name, typ, g in Z:
            if not pick((o, name, typ, g)): continue
            print('  content %08x type %s guid %s (zdatb +0x%x)  title %r  pm %r  desc %r' % (name, TYPES.get(typ, '%08x' % typ), g, o,
                  TXT.get(name), TXT.get(ext(name, '_pm')), (TXT.get(ext(name, '_desc')) or '')[:80]))
            for node, p in G.get(g, []):
                n = N[str(node)]
                outs = {PORT.get(int(pp, 16), pp): (len(l['#50c89589']), len(l['#d8cbfcd9'])) for pp, l in n['#d9000d42']['#dfa67420'].items()}
                tags = {k: '%08x' % v for k, v in HP.get(node, {}).items() if k in ('6b2d33c9', 'dffe57d6', 'd8d93120', '320f66aa', 'b071b9a5', '6f85d81e', '833d9a19')}
                print('      node %08X type %s via %s  outputs(A,B) %s  tags %s' % (node, n['#3165b05d'][:8], p, outs, tags))

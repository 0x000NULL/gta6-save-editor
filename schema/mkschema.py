# Compact schema for the editor: structs reachable from the story blocks (+ polymorphic subclasses).
#   member = [hash, type, sub, extra]   extra: struct hash (12), elem member (13, plus fixed count), [key, value] (16)
import json, struct
S = json.load(open('schema-run.json')); B = json.load(open('blockstruct.json'))
BASE = 0x7ffb7f490000
img = open('image-run.bin', 'rb').read()
addr = {s[0]['addr']: k for k, s in S.items()}
def base_of(sn):
    bp = int.from_bytes(bytes.fromhex(S[sn][0]['hdr'][16:32]), 'little')
    return addr.get(hex(bp)) if bp else None
def desc_at(p):  # member descriptor in the runtime image
    d = img[p - BASE:p - BASE + 0x48]
    h, t, sub = struct.unpack_from('<IBB', d, 0x18)
    m = {'hash': '%08x' % h, 'type': t, 'sub': sub, 'raw': d[0x20:0x48].hex()}
    if t == 12:
        so = struct.unpack_from('<Q', d, 0x24)[0]; m['struct'] = addr.get(hex(so))
    if t == 13:
        ep = struct.unpack_from('<Q', d, 0x30)[0]; m['elem'] = desc_at(ep)
    return m
need, out = [], {}
def enc(m):
    t, sub = m['type'], m['sub']; e = [m['hash'], t, sub]
    raw = bytes.fromhex(m.get('raw', '')) if m.get('raw') else b''
    if t == 12:
        e.append(m.get('struct')); need.append(m.get('struct'))
    elif t == 13:
        em = m.get('elem')
        e.append(enc(em) if em else None)
        if sub in (1, 4, 11) and len(raw) >= 16: e.append(struct.unpack_from('<I', raw, 12)[0])
    elif t == 16:
        e.append([enc(m['key']), enc(m['val'])] if 'key' in m else None)
    return e
# maps were not expanded by schema.py: re-read their descriptors from the image via each struct's member list order
def members(sn):
    res = []
    for m in S[sn][0]['members']:
        if m['type'] == 16:
            # find the descriptor in the image by hash+type within this struct: scan the member's raw pointers
            # key and value descriptors sit at descriptor +0x34 and +0x3c
            raw = bytes.fromhex(m['raw']); kp, vp = struct.unpack_from('<QQ', raw, 20)
            m = dict(m); m['key'] = desc_at(kp); m['val'] = desc_at(vp)
        res.append(m)
    return res
roots = sorted(set(v if isinstance(v, str) else v[0] for v in B.values()))
need += roots
poly_bases = set()
while need:
    sn = need.pop()
    if not sn or sn in out or sn not in S: continue
    b = base_of(sn)
    out[sn] = [b, S[sn][0]['size'], [enc(m) for m in members(sn)]]
    if b: need.append(b)
    for m in S[sn][0]['members']:
        if m['type'] == 12 and m['sub'] == 3 and m.get('struct'): poly_bases.add(m['struct'])
        if m['type'] == 13 and m.get('elem', {}).get('type') == 12 and m['elem'].get('sub') == 3 and m['elem'].get('struct'): poly_bases.add(m['elem']['struct'])
    # subclasses of polymorphic bases
    if not need:
        for k in S:
            if k not in out and base_of(k) in poly_bases | set(x for x in out if base_of(x) in poly_bases): need.append(k)
json.dump({'s': out, 'b': {k: (v if isinstance(v, str) else v[0]) for k, v in B.items()}}, open('editor-schema.json', 'w'), separators=(',', ':'))
print(len(out), 'structs', len(poly_bases), 'poly bases', len(json.dumps(out)) // 1024, 'KB')

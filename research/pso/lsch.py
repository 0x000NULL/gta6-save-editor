# Parses the LSCH (schema) section of the title's PSO (.zmt) files.
# Struct header (32 B): u64 key | u16 0 | u8 0 | u8 kind | u32 0 | 8 x aa | u32 size | u16 0 | u16 member count.
#   key = 64-bit name hash, or (u32 0x100+i, u32 hash) for template instances (arrays/maps of a type).
# Member (16 B): u32 name hash | u32 offset | u8 type | 3 x pad | u32 ref (struct/enum hash low word, or u16 a, u16 b).
import struct, json, sys
R = r'C:\src\gta6-save-editor'
NAMES = json.load(open(R + r'\names-certain.json')); GUESS = json.load(open(R + r'\names-guess.json'))
nm = lambda h: NAMES.get('%08x' % h) or GUESS.get('%08x' % h) or '#%08x' % h

def sections(d):
    o, out = 0, {}
    while o + 8 <= len(d):
        tag = d[o:o + 4]; n = struct.unpack('>I', d[o + 4:o + 8])[0]
        if not tag.isalpha() or n < 8: break
        out[tag.decode()] = (o, n); o += n
    return out

def schema(d):
    o, n = sections(d)['LSCH']; s = d[o:o + n]
    structs, q = [], 8
    while q + 32 <= n and s[q + 16:q + 24] == b'\xaa' * 8:
        key = s[q:q + 8]; kind = s[q + 11]; flags = s[q + 8:q + 12].hex()
        size, cnt = struct.unpack_from('<I', s, q + 24)[0], struct.unpack_from('<H', s, q + 30)[0]
        structs.append(dict(key=key, h=struct.unpack_from('<I', key, 0)[0], h2=struct.unpack_from('<I', key, 4)[0], kind=kind, flags=flags, size=size, cnt=cnt, members=[]))
        q += 32
    for st in structs:
        for _ in range(st['cnt']):
            name, off, typ = struct.unpack_from('<IIB', s, q); ref = struct.unpack_from('<I', s, q + 12)[0]
            st['members'].append(dict(name=name, off=off, type=typ, ref=ref, raw=s[q:q + 16].hex(' '))); q += 16
    assert q == n, (q, n)
    return structs

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    print(sections(d))
    for i, st in enumerate(schema(d)):
        tname = nm(st['h']) if st['h'] >= 0x1000 else f"tmpl{st['h']:x}<{nm(st['h2'])}>"
        print(f"[{i}] {tname} ({st['key'].hex()}) kind {st['kind']} flags {st['flags']} size 0x{st['size']:x} members {st['cnt']}")
        for m in st['members']:
            print(f"     +0x{m['off']:<4x} {nm(m['name']) if m['name'] >= 0x1000 else 'elem%x' % m['name']:24} type 0x{m['type']:02x} ref {m['ref']:08x} ({nm(m['ref'])})")

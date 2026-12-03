# Decoder for the 'RBF0' binary-XML files found among the .zmt assets (5 of the 115 files in
# story000.rpf/98b264c880a63667.rpf). Names and values are PLAIN TEXT in these files.
# Run:  python -I assets_rbf.py <file> [out.json]      (prints an indented outline when no out file is given)
# Layout (worked out on these files; same family as the RBF of older titles):
#   'RBF0', then records until EOF:
#     FB FF u16           header/version marker (seen once, value 1)
#     FF FF               close the current element
#     FD FF u32 n, bytes  text content of the current element (NUL-terminated string)
#     idx u8, type u8     entry using name table slot idx; when idx == len(table) a new name follows: u16 len, bytes
#       type 00 element : u16, u16, u16 attribute count  (the next <count> entries are its attributes)
#       type 10 s64 | 20 true | 30 false | 40 f64 | 50 3 floats (not seen here, width unchecked) | 60 string (u16 len, bytes)
import struct, sys, json

def parse(d):
    assert d[:4] == b'RBF0', d[:4]
    o, names = 4, []
    root = {'name': None, 'attrs': {}, 'kids': [], 'text': None}
    stack, cur, pend = [], root, 0
    while o < len(d):
        idx, typ = d[o], d[o + 1]; o += 2
        if idx == 0xFB and typ == 0xFF:
            root['attrs']['_version'] = struct.unpack_from('<H', d, o)[0]; o += 2; continue
        if idx == 0xFF and typ == 0xFF:
            cur = stack.pop(); continue
        if idx == 0xFD and typ == 0xFF:
            n = struct.unpack_from('<I', d, o)[0]; o += 4
            cur['text'] = d[o:o + n].rstrip(b'\0').decode('latin-1'); o += n; continue
        if idx == len(names):
            n = struct.unpack_from('<H', d, o)[0]; o += 2
            names.append(d[o:o + n].decode('latin-1')); o += n
        assert idx < len(names), ('bad name index', idx, hex(o))
        name = names[idx]
        if typ == 0x00:
            a, b, na = struct.unpack_from('<3H', d, o); o += 6
            el = {'name': name, 'attrs': {}, 'kids': [], 'text': None}
            cur['kids'].append(el); stack.append(cur); cur = el
            continue
        if typ == 0x10: v = struct.unpack_from('<q', d, o)[0]; o += 8      # 8 bytes in this title (4 in older RBF)
        elif typ == 0x20: v = True
        elif typ == 0x30: v = False
        elif typ == 0x40: v = struct.unpack_from('<d', d, o)[0]; o += 8             # f64 in this title (f32 in older RBF)
        elif typ == 0x50: v = [round(x, 6) for x in struct.unpack_from('<3f', d, o)]; o += 12
        elif typ == 0x60:
            n = struct.unpack_from('<H', d, o)[0]; o += 2
            v = d[o:o + n].decode('latin-1'); o += n
        else: raise ValueError('type %02x at %x' % (typ, o - 2))
        k = name
        while k in cur['attrs']: k += '+'          # repeated attribute/value names are kept, not overwritten
        cur['attrs'][k] = v
    assert not stack, ('unclosed elements', len(stack))
    return root, names

def simple(el):
    """Compact JSON form: {'@attr': v, 'Child': ..., '#text': s}; repeated children become lists."""
    out = {('@' + k): v for k, v in el['attrs'].items()}
    if el['text'] is not None: out['#text'] = el['text']
    for k in el['kids']:
        v = simple(k)
        if k['name'] in out:
            if not isinstance(out[k['name']], list) or not out.get('\0list:' + k['name']): out[k['name']] = [out[k['name']]]; out['\0list:' + k['name']] = 1
            out[k['name']].append(v)
        else: out[k['name']] = v
    for k in [k for k in out if k.startswith('\0list:')]: del out[k]
    if list(out) == ['#text']: return out['#text']
    return out

def outline(el, depth=0, lines=None):
    lines = [] if lines is None else lines
    at = ' '.join('%s=%r' % kv for kv in el['attrs'].items())
    lines.append('%s<%s%s>%s' % ('  ' * depth, el['name'], ' ' + at if at else '', ' ' + el['text'] if el['text'] is not None else ''))
    for k in el['kids']: outline(k, depth + 1, lines)
    return lines

if __name__ == '__main__':
    root, names = parse(open(sys.argv[1], 'rb').read())
    if len(sys.argv) > 2:
        json.dump(simple(root), open(sys.argv[2], 'w'), indent=1)
        print('names', len(names), 'written', sys.argv[2])
    else:
        print('\n'.join(outline(root)))

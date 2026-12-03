# Exact reader for the game's text files ("0DRP" resources, e.g. data.rpf/8410e9bb60b98d7e.rpf/*.bin = English).
# Fixes the off-by-one zone of names/texttab.py: that reader split the string area on NULs and counted pieces, but
# the strings live in several blocks (1 MB chunks in the big file) and every key has a real pointer to its string.
#
# Layout (all files, checked on the 1,115 English files):
#   +0x38 u64 pointer to the block table (file offset = pointer - 0x50000000), +0x4C u16 block count.
#   block table entry (16 B): u32 type, u32 size, u64 pointer.  Block numbers are 1-based.
#     type 0x00000101 = Swiss table: groups of 16 control bytes + 16 slots {u32 key, u32 0, u64 ref};
#                       control byte < 0x80 = slot used (it equals key & 0x7f).
#     type 0xa8478889 = string records, 16 B each: {u64 0, u64 ref to the string}.
#     type 0x00000010 = string bytes (NUL-terminated UTF-8).
#   ref = (offset << 20) | block number.
#
# Run (never with the extracted folder as the working directory; pass paths):
#   python -I mapdata_text.py <english folder> [out.pkl]     merges every *.bin; out.pkl = (text, source) like alltext.pkl
#   python -I mapdata_text.py <one file.bin>                 prints the count and runs the self-check on the main file
import os, pickle, struct, sys

BASE = 0x50000000
MAIN = '0691181643bace08'


def joaat(s):
    h = 0
    for c in s.encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff


def load(path):
    """{key: str} for one text file. Raises ValueError when the file is not a text resource."""
    d = open(path, 'rb').read()
    if len(d) < 0x60 or d[0x10:0x14] != b'0DRP':
        raise ValueError('not a 0DRP text file: ' + path)
    bt = struct.unpack_from('<Q', d, 0x38)[0] - BASE
    n = struct.unpack_from('<H', d, 0x4c)[0]
    blocks = [struct.unpack_from('<IIQ', d, bt + 16 * i) for i in range(n)]      # (type, size, pointer)

    def at(ref):                                                                # ref -> file offset
        b = ref & 0xfffff
        if not 1 <= b <= n: raise ValueError('bad block in ref %x' % ref)
        t, size, p = blocks[b - 1]
        off = ref >> 20
        if off >= size: raise ValueError('ref %x outside its block' % ref)
        return p - BASE + off

    out = {}
    for t, size, p in blocks:
        if t != 0x101: continue
        o = p - BASE
        for g in range(o, o + size, 0x110):
            for i in range(16):
                if d[g + i] & 0x80: continue                                     # empty or deleted slot
                key, zero, ref = struct.unpack_from('<IIQ', d, g + 16 + 16 * i)
                s = at(struct.unpack_from('<Q', d, at(ref) + 8)[0])
                out[key] = d[s:d.index(b'\0', s)].decode('utf-8', 'replace')
    return out


def build(folder):
    """Merge every file of a language folder: (key -> string, key -> source file). The main file wins on clashes."""
    text, src = {}, {}
    names = sorted(f for f in os.listdir(folder) if f.endswith('.bin'))
    for f in sorted(names, key=lambda f: not f.startswith(MAIN)):
        try: t = load(os.path.join(folder, f))
        except ValueError: continue
        tag = 'main' if f.startswith(MAIN) else f[:-4]
        for k, v in t.items():
            if k not in text: text[k] = v; src[k] = tag
    return text, src


def selfcheck(t):
    assert t[joaat('ganado')] == "'70 Ganado" and t[joaat('banshee')] == 'Banshee', 'text table layout changed'
    assert t[0x5cb7db5c] == 'Gear Up', 'the old off-by-one zone is not fixed'    # index 22,6xx in the main file
    assert t[joaat('com_kbos_shop')] == 'Lab Fees' and t[0xd244cb70] == 'Just a Scratch'


if __name__ == '__main__':
    p = sys.argv[1]
    if os.path.isdir(p):
        text, src = build(p)
        selfcheck(text)
        print(len(text), 'strings from', len(set(src.values())), 'files; self-check ok')
        if len(sys.argv) > 2:
            pickle.dump((text, src), open(sys.argv[2], 'wb'))
            print('wrote', sys.argv[2])
    else:
        t = load(p)
        print(len(t), 'strings')
        if os.path.basename(p).startswith(MAIN): selfcheck(t); print('self-check ok')

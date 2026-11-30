# The save header (blob 1) checks from the title's load path (0x28d3410): +8 = joaat(blob 0), +0xC = chained joaat of blob 1 fields.
import struct
M = 0xffffffff
def joaat(data, seed=0):
    h = seed
    for b in data:
        h = (h + (b - 256 if b > 127 else b)) & M   # movsx: signed bytes
        h = (h + (h << 10)) & M
        h ^= h >> 6
    h = (h + (h << 3)) & M; h ^= h >> 11; return (h + (h << 15)) & M
def header_hash(b1):
    h = joaat(b1[0x10:0x18])
    for a, b in ((0x24, 0x124), (0x18, 0x1c), (0x1c, 0x20), (0x20, 0x24), (0x08, 0x0c)): h = joaat(b1[a:b], h)
    return h
def fix(b0, b1):
    """Blob 1 with its length, blob-0 hash and self-hash updated for blob 0."""
    b1 = bytearray(b1)
    struct.pack_into('<II', b1, 4, len(b0), joaat(b0))
    struct.pack_into('<I', b1, 0xc, header_hash(b1))
    return bytes(b1)
if __name__ == '__main__':
    import glob, os
    for v in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'saves-backup-pre-trace8', '**', 'v*'), recursive=True)):
        b0 = open(os.path.join(v, '0'), 'rb').read(); b1 = open(os.path.join(v, '1'), 'rb').read()
        ok8 = struct.unpack_from('<I', b1, 8)[0] == joaat(b0); okc = struct.unpack_from('<I', b1, 0xc)[0] == header_hash(b1)
        print(os.path.basename(os.path.dirname(v)).split('~')[0], 'blob0 hash', ok8, 'header hash', okc)
        assert ok8 and okc and fix(b0, b1) == b1
    print('OK')

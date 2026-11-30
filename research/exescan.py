# Cheap byte scan of the title exe: save magic, crypto/compression constants, imports.
import sys, struct, re
p = sys.argv[1]
b = open(p, 'rb').read()
pe = struct.unpack_from('<I', b, 0x3c)[0]
nsec = struct.unpack_from('<H', b, pe + 6)[0]
opt = pe + 24
imgbase = struct.unpack_from('<Q', b, opt + 24)[0]
secs = []
so = opt + struct.unpack_from('<H', b, pe + 20)[0]
for i in range(nsec):
    name, vsz, va, rsz, raw = struct.unpack_from('<8sIIII', b, so + 40 * i)
    secs.append((name.rstrip(b'\0').decode(), va, vsz, raw, rsz))
print('imagebase', hex(imgbase))
for s in secs: print('  sec %-8s va=%#x vsz=%#x raw=%#x rsz=%#x' % s)
def rva(off):
    for n, va, vsz, raw, rsz in secs:
        if raw <= off < raw + rsz: return n, va + off - raw
    return '?', None
def find(label, needle, cap=12):
    hits = [m.start() for m in re.finditer(re.escape(needle), b)]
    print(f'{label}: {len(hits)} hits')
    for h in hits[:cap]:
        n, r = rva(h); print(f'   off={h:#x} {n} rva={r:#x}' if r is not None else f'   off={h:#x}')
find('ASAV str', b'ASAV')
find('VASA str (BE)', b'VASA')
find('mov imm ASAV (41 53 41 56 as imm32)', b'\x41\x53\x41\x56')
find('SARC%', b'SARC')
find('Save Game Data', b'Save Game Data')
find('Save Game Header', b'Save Game Header')
find('Save Game Data utf16', 'Save Game Data'.encode('utf-16-le'))
find('AES sbox', bytes([0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5]))
find('AES inv sbox', bytes([0x52,0x09,0x6a,0xd5,0x30,0x36,0xa5,0x38]))
find('AES Te0 (LE)', struct.pack('<I', 0xa56363c6))
find('AES Te0 (c66363a5)', struct.pack('<I', 0xc66363a5))
find('xxh64 prime1', struct.pack('<Q', 0x9E3779B185EBCA87))
find('xxh3 secret', bytes.fromhex('b8fe6c3923a44bbe'))
find('fnv64 prime', struct.pack('<Q', 0x100000001b3))
find('fnv64 basis', struct.pack('<Q', 0xcbf29ce484222325))
find('crc64 ecma tbl[1]', struct.pack('<Q', 0x42F0E1EBA9EA3693))
find('crc64 xz tbl[1]', struct.pack('<Q', 0xB32E4CBE03A75F6F))
find('murmur64 m', struct.pack('<Q', 0xc6a4a7935bd1e995))
find('chacha sigma', b'expand 32-byte k')
find('sha256 K', struct.pack('<I', 0x428a2f98))
find('sha256 H0', struct.pack('<I', 0x6a09e667))
find('zstd magic', struct.pack('<I', 0xFD2FB528))
find('LZ4 frame', struct.pack('<I', 0x184D2204))
find('oodle', b'oodle', 5); find('Oodle', b'Oodle', 5)
find('bcrypt.dll', b'bcrypt', 5); find('BCryptEncrypt', b'BCryptEncrypt', 5)
find('zlib ver', b'1.2.', 5); find('inflate copyright', b'inflate ', 3)
find('TEA delta', struct.pack('<I', 0x9E3779B9), 5)
find('siphash const', b'somepseu', 3)

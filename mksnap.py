# Snapshot for the JS signer: the image pages the signer reads (after the crypto library's init), the signer context
# right after init, the inner SHA-256 start state, the executed instruction addresses, and native test vectors.
#   mksnap.py  -> wbsnap.json
import sys, os, ctypes, json, random, base64, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import native as N, signer, x86i, gamebuild as G
N.map_title()

def fresh_ctx():
    p = ctypes.c_void_p(); assert N.fn(G.SIGN_OPEN, 2)(N.BASE + signer.SIGN_KEY_RVA, ctypes.addressof(p)) == N.OK
    return p.value
def update(c, msg):
    buf = ctypes.create_string_buffer(msg, max(1, len(msg))); assert N.fn(N.SIGN_UPDATE, 3)(c, ctypes.addressof(buf), len(msg)) == N.OK

init_ctx = ctypes.string_at(fresh_ctx(), 0x538)
# pages: run the interpreter over many inputs and keep every page read outside the ctx and stack
random.seed(11); pages = set(); executed = set(); vectors = []
lengths = [0, 1, 55, 56, 63, 64, 65, 127, 128, 129, 300, 1000] + [random.randrange(0, 2000) for _ in range(28)]
for n in lengths:
    msg = bytes(random.getrandbits(8) for _ in range(n))
    c = fresh_ctx(); update(c, msg); after = ctypes.string_at(c, 0x538)
    out = ctypes.create_string_buffer(32); cpu = x86i.CPU(); cpu.call(G.SIGN_FINAL, c, ctypes.addressof(out))
    tag = signer.sign(msg); assert out.raw == tag, 'interpreter mismatch'
    pages |= {p for p in cpu.pages if not (c >> 12 <= p <= (c + 0x538) >> 12) and not (ctypes.addressof(out) >> 12 == p)}
    executed |= {a - N.BASE for a in cpu.code}
    vectors.append({'msg': msg.hex(), 'tag': tag.hex(), 'ctx': after.hex()})
img = sorted(p for p in pages if N.BASE <= (p << 12) < N.BASE + 0x8000000)
assert len(img) == len(pages), 'a page outside the image was read'
snap = {
    'pages': [[(p << 12) - N.BASE, base64.b64encode(ctypes.string_at(p << 12, 4096)).decode()] for p in img],
    'init_ctx': init_ctx.hex(),
    'inner_state': list(struct.unpack('<8I', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hc1-state.bin'), 'rb').read())),
    'executed': sorted(executed),
    'vectors': vectors,
}
json.dump(snap, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wbsnap.json'), 'w'))
print('pages', len(img), 'executed insns', len(executed), 'vectors', len(vectors))
# pointer check: does the init ctx hold process addresses (it is copied verbatim into the JS memory)?
q = struct.unpack('<%dQ' % (0x538 // 8), init_ctx)
print('ctx qwords that look like pointers:', [hex(x) for x in q if 0x10000 < x < 0x7fffffffffff and (x >> 40) in (0x7f, 0x1, 0x2, 0x3, 0x4, 0x5, 0x6) ][:8])

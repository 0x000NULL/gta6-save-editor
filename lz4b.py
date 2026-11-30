# LZ4 block format (no frame): decompress, and a literal-only compressor (valid LZ4 the title can read; no matches).
def decompress(src, size):
    out = bytearray(); i = 0
    while i < len(src):
        t = src[i]; i += 1; n = t >> 4
        if n == 15:
            while True:
                x = src[i]; i += 1; n += x
                if x != 255: break
        out += src[i:i + n]; i += n
        if i >= len(src): break
        o = src[i] | src[i + 1] << 8; i += 2
        m = (t & 15) + 4
        if (t & 15) == 15:
            while True:
                x = src[i]; i += 1; m += x
                if x != 255: break
        if o == 0 or o > len(out): raise ValueError(f'bad offset {o} at {i}')
        for _ in range(m): out.append(out[-o])
    assert len(out) == size, (len(out), size)
    return bytes(out)

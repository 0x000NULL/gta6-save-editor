// Save format core for the title's saves as VIctory stores them (blob 0 "Save Game Data", blob 1 "Save Game Header").
// Story saves: ASAV header (0x170) + white-box AES-256-CTR( PKCS#7( LZ4( JSAV index + JSON ) ) ) + 32-byte tag.
// Player / settings saves: ASAV header + plain payload. Needs WBSIGN (wbsign.js) for the story tag.
const SaveCore = (() => {
const AES = __AESDATA__;
const b64 = s => { const t = atob(s), u = new Uint8Array(t.length); for (let i = 0; i < t.length; i++) u[i] = t.charCodeAt(i); return u; };
const u32 = (u, o) => (u[o] | u[o + 1] << 8 | u[o + 2] << 16 | u[o + 3] << 24) >>> 0;
const put32 = (u, o, v) => { u[o] = v; u[o + 1] = v >>> 8; u[o + 2] = v >>> 16; u[o + 3] = v >>> 24; };

// Jenkins one-at-a-time over signed bytes (the title sign-extends each byte), with a seed.
function joaat(u, seed = 0, a = 0, b = u.length) {
  let h = seed >>> 0;
  for (let i = a; i < b; i++) { h = (h + ((u[i] << 24) >> 24)) >>> 0; h = (h + (h << 10)) >>> 0; h = (h ^ (h >>> 6)) >>> 0; }
  h = (h + (h << 3)) >>> 0; h = (h ^ (h >>> 11)) >>> 0; return (h + (h << 15)) >>> 0;
}
// blob 1 +0xC: chained over its own fields (title 0x28d1930).
function headerHash(b1) {
  let h = joaat(b1, 0, 0x10, 0x18);
  for (const [a, b] of [[0x24, 0x124], [0x18, 0x1c], [0x1c, 0x20], [0x20, 0x24], [0x08, 0x0c]]) h = joaat(b1, h, a, b);
  return h;
}
// blob 0 +0x160: over the 0x170-byte header with the field zeroed, seeded (title 0x28d0410).
function asavSum(b0) { const h = b0.slice(0, 0x170); put32(h, 0x160, 0); return joaat(h, 0x4bf672ed); }

// White-box AES-256 block function (title 0x5646250) and CTR mode (0x5644da0), constant counter.
let IN = null, T = null, CTX = null;
function aesInit() {
  if (IN) return;
  const inp = b64(AES.in), t = b64(AES.T); CTX = b64(AES.ctx);
  IN = Array.from({ length: 16 }, (_, i) => inp.subarray(256 * i, 256 * i + 256));
  T = {}; AES.T_order.forEach((k, i) => { const d = new DataView(t.buffer, 1024 * i, 1024); T[k] = Uint32Array.from({ length: 256 }, (_, j) => d.getUint32(4 * j, true)); });
}
function block(x) {
  const rk = i => u32(CTX, 4 * i);
  const w = i => ((IN[i][x[i]] << 24) | (IN[i + 1][x[i + 1]] << 16) | (IN[i + 2][x[i + 2]] << 8) | IN[i + 3][x[i + 3]]) >>> 0;
  let s0 = (w(0) ^ rk(0)) >>> 0, s1 = (w(4) ^ rk(1)) >>> 0, s2 = (w(8) ^ rk(2)) >>> 0, s3 = (w(12) ^ rk(3)) >>> 0;
  const t = T;
  for (let r = 1; r < 14; r++) {
    const k = 4 * r;
    const n0 = (t['7fe0'][(s1 >>> 16) & 255] ^ t['93e0'][(s2 >>> 8) & 255] ^ t['6be0'][s0 >>> 24] ^ t['a7e0'][s3 & 255] ^ rk(k)) >>> 0;
    const n1 = (t['a3e0'][(s3 >>> 8) & 255] ^ t['8fe0'][(s2 >>> 16) & 255] ^ t['7be0'][s1 >>> 24] ^ t['77e0'][s0 & 255] ^ rk(k + 1)) >>> 0;
    const n2 = (t['9fe0'][(s3 >>> 16) & 255] ^ t['73e0'][(s0 >>> 8) & 255] ^ t['8be0'][s2 >>> 24] ^ t['87e0'][s1 & 255] ^ rk(k + 2)) >>> 0;
    const n3 = (t['83e0'][(s1 >>> 8) & 255] ^ t['6fe0'][(s0 >>> 16) & 255] ^ t['9be0'][s3 >>> 24] ^ t['97e0'][s2 & 255] ^ rk(k + 3)) >>> 0;
    s0 = n0; s1 = n1; s2 = n2; s3 = n3;
  }
  const o = (i, v) => CTX[0xf0 + 0x100 * i + v];
  return [o(0, s0 >>> 24), o(1, (s1 >>> 16) & 255), o(2, (s2 >>> 8) & 255), o(3, s3 & 255),
          o(4, s1 >>> 24), o(5, (s2 >>> 16) & 255), o(6, (s3 >>> 8) & 255), o(7, s0 & 255),
          o(8, s2 >>> 24), o(9, (s3 >>> 16) & 255), o(10, (s0 >>> 8) & 255), o(11, s1 & 255),
          o(12, s3 >>> 24), o(13, (s0 >>> 16) & 255), o(14, (s1 >>> 8) & 255), o(15, s2 & 255)];
}
// XORs the keystream into `data` in place (CTR: the same call encrypts and decrypts).
function ctr(data) {
  aesInit();
  const c = CTX.slice(0x10f0, 0x1100), width = CTX[0x1100];
  for (let o = 0; o < data.length; o += 16) {
    const k = block(c);
    for (let i = 0; i < 16 && o + i < data.length; i++) data[o + i] ^= k[i];
    for (let i = 15; i >= 16 - width; i--) { c[i] = (c[i] + 1) & 255; if (c[i]) break; }
  }
  return data;
}

// LZ4 block format.
function lz4Decompress(src, size) {
  const out = new Uint8Array(size); let i = 0, o = 0;
  while (i < src.length) {
    const t = src[i++]; let n = t >> 4;
    if (n === 15) { let x; do { x = src[i++]; n += x; } while (x === 255); }
    out.set(src.subarray(i, i + n), o); i += n; o += n;
    if (i >= src.length) break;
    const off = src[i] | src[i + 1] << 8; i += 2;
    let m = (t & 15) + 4;
    if ((t & 15) === 15) { let x; do { x = src[i++]; m += x; } while (x === 255); }
    if (!off || off > o) throw new Error('LZ4: bad match offset');
    for (let k = 0; k < m; k++, o++) out[o] = out[o - off];
  }
  if (o !== size) throw new Error(`LZ4: ${o} bytes, the header says ${size}`);
  return out;
}
function lz4Compress(src) {
  const n = src.length, out = new Uint8Array(n + Math.ceil(n / 255) + 16); let o = 0;
  const tab = new Int32Array(1 << 16).fill(-1);
  const r32 = i => (src[i] | src[i + 1] << 8 | src[i + 2] << 16 | src[i + 3] << 24) >>> 0;
  const len = (v) => { while (v >= 255) { out[o++] = 255; v -= 255; } out[o++] = v; };
  const emit = (a, b, off, ml) => {
    const lit = b - a, tok = o++;
    out[tok] = (Math.min(lit, 15) << 4) | (ml === null ? 0 : Math.min(ml - 4, 15));
    if (lit >= 15) len(lit - 15);
    out.set(src.subarray(a, b), o); o += lit;
    if (ml === null) return;
    out[o++] = off & 255; out[o++] = off >>> 8;
    if (ml - 4 >= 15) len(ml - 4 - 15);
  };
  let anchor = 0, i = 0;
  const mflimit = n - 12, mlimit = n - 5;
  while (i < mflimit) {
    const v = r32(i), h = Math.imul(v, 2654435761) >>> 16, ref = tab[h]; tab[h] = i;
    if (ref >= 0 && i - ref < 65536 && r32(ref) === v) {
      let m = 4; while (i + m < mlimit && src[ref + m] === src[i + m]) m++;
      emit(anchor, i, i - ref, m); i += m; anchor = i;
    } else i++;
  }
  emit(anchor, n, 0, null);
  return out.slice(0, o);
}

// JSAV: "JSAV", version, code-block count, script-block count, then (hash, flag, 0, offset, size) per block,
// then one JSON document whose blocks those entries point at. Kept as blocks + the text between them, so an
// unedited document rebuilds byte for byte.
const td = new TextDecoder(), te = new TextEncoder();
function parseJsav(raw) {
  if (td.decode(raw.subarray(0, 4)) !== 'JSAV') throw new Error('not a JSAV document');
  const ver = u32(raw, 4), ncode = u32(raw, 8), nscript = u32(raw, 12), n = ncode + nscript;
  const entries = [];
  for (let k = 0; k < n; k++) {
    const o = 16 + 20 * k;
    entries.push({ hash: u32(raw, o), flag: u32(raw, o + 4), z: u32(raw, o + 8), off: u32(raw, o + 12), size: u32(raw, o + 16) });
  }
  const order = entries.map((e, k) => k).sort((a, b) => entries[a].off - entries[b].off);
  const head = 16 + 20 * n;
  let end = raw.length; while (end > head && raw[end - 1] === 0) end--;
  const gaps = []; let at = head;
  for (const k of order) {
    const e = entries[k];
    if (e.off < at) throw new Error('JSAV: blocks overlap');
    gaps.push(td.decode(raw.subarray(at, e.off)));
    e.text = td.decode(raw.subarray(e.off, e.off + e.size)); at = e.off + e.size;
  }
  gaps.push(td.decode(raw.subarray(at, end)));
  return { ver, ncode, nscript, entries, order, gaps };
}
function buildJsav(doc) {
  const n = doc.entries.length, head = 16 + 20 * n;
  const parts = [], offs = new Array(n); let at = head;
  doc.order.forEach((k, j) => {
    const g = te.encode(doc.gaps[j]); parts.push(g); at += g.length;
    const t = te.encode(doc.entries[k].text); offs[k] = [at, t.length]; parts.push(t); at += t.length;
  });
  const tail = te.encode(doc.gaps[n]); parts.push(tail); at += tail.length;
  // The game ends the text with a zero byte and then pads past the next multiple of 16: a text ending one byte short
  // of a multiple gets 17 zeros (seen in three of its saves), never 1. So there is always at least one zero.
  const total = (Math.floor((at + 1) / 16) + 1) * 16, out = new Uint8Array(total);
  out.set(te.encode('JSAV')); put32(out, 4, doc.ver); put32(out, 8, doc.ncode); put32(out, 12, doc.nscript);
  doc.entries.forEach((e, k) => { const o = 16 + 20 * k; put32(out, o, e.hash); put32(out, o + 4, e.flag); put32(out, o + 8, e.z); put32(out, o + 12, offs[k][0]); put32(out, o + 16, offs[k][1]); });
  let o = head; for (const p of parts) { out.set(p, o); o += p.length; }
  return out;
}

// Which files of `vN` hold the save. The manifest is a run of strings (u32 length, bytes): the container's name twice, then
// one name per blob, in the order of the files 0, 1, 2 … The game writes its two as 0 and 1, but a mod can add blobs of its own
// in front of them. Without a manifest that reads whole and names both exactly once, it's 0 and 1.
const DATA_BLOB = 'Save Game Data', HEADER_BLOB = 'Save Game Header';
function blobNumbers(manifest) {
  const names = [], plain = { data: 0, header: 1 };
  for (let at = 0; manifest && at < manifest.length;) {
    if (at + 4 > manifest.length) return plain;
    const n = u32(manifest, at); at += 4;
    if (n > manifest.length - at) return plain;
    names.push(td.decode(manifest.subarray(at, at + n))); at += n;
  }
  const blobs = names.slice(2), only = s => { const k = blobs.indexOf(s); return k === blobs.lastIndexOf(s) ? k : -1; };
  const data = only(DATA_BLOB), header = only(HEADER_BLOB);
  return names[0] !== names[1] || data < 0 || header < 0 ? plain : { data, header };
}

// A container: blob 0 (the save) and blob 1 (its header) as read from `vN\0` and `vN\1`, or the numbers blobNumbers gives.
const KIND = { 1: 'story', 2: 'settings', 3: 'player' };
const utf16 = (u, a, b) => { let s = ''; for (let i = a; i + 1 < b; i += 2) { const c = u[i] | u[i + 1] << 8; if (!c) break; s += String.fromCharCode(c); } return s; };
function openContainer(b0, b1) {
  // A PlayStation save image (sdimg_*) is a Sony PFS image, magic 20130315 at +8, sealed with the console's own key.
  if (b0.length >= 16 && u32(b0, 8) === 20130315 && !u32(b0, 12)) throw new Error("this is an encrypted PlayStation save image (sdimg_…). It's locked to the console that made it, so it can't be opened here. The editor reads the Xbox build's saves that larp, VODKA and VIctory write");
  if (td.decode(b0.subarray(0, 4)) !== 'ASAV') throw new Error('this is not a save the game wrote (it does not start with ASAV)');
  if (u32(b0, 0x160) !== asavSum(b0)) throw new Error('the checksum in the save does not match');
  if (b1 && (u32(b1, 8) !== joaat(b0) || u32(b1, 0xc) !== headerHash(b1))) throw new Error('the header file does not match the save');
  const kind = KIND[u32(b0, 8)] || 'unknown';
  const c = { kind, b0, b1, label: utf16(b0, 0x28, 0x128), slot: td.decode(b0.subarray(0x128, 0x150)).replace(/\0.*$/s, '') };
  if (u32(b0, 0x0c) & 2) {
    const plen = u32(b0, 0x18) - 0x170, rlen = u32(b0, 0x1c) - 0x170;
    const payload = ctr(b0.slice(0x170, b0.length - 32));
    c.raw = lz4Decompress(payload.subarray(0, plen), rlen);
    c.jsav = parseJsav(c.raw);
  } else {
    c.raw = b0.slice(0x170);
  }
  return c;
}
// Rebuilds blob 0 and blob 1 from c.jsav (story) or c.raw (others), updating every size, checksum and the tag. Optional:
// c.newLabel, c.newCompletion (+0x158), c.newMenuWord (+0x154, the load menu's word; blob 1 +0x18), c.newTime (Unix seconds
// at +0x20, blob 1 +0x10: at start the game opens the story save with the newest time).
function writeLabel(u, at, s) { u.fill(0, at, at + 0x100); for (let i = 0; i < Math.min(s.length, 127); i++) { const ch = s.charCodeAt(i); u[at + 2 * i] = ch & 255; u[at + 2 * i + 1] = ch >> 8; } }
function buildContainer(c) {
  const hdr = c.b0.slice(0, 0x170);
  if (c.newLabel !== undefined) writeLabel(hdr, 0x28, c.newLabel);
  if (c.newCompletion !== undefined) new DataView(hdr.buffer, hdr.byteOffset).setFloat32(0x158, c.newCompletion, true);
  if (c.newMenuWord !== undefined) put32(hdr, 0x154, c.newMenuWord);
  if (c.newTime !== undefined) put32(hdr, 0x20, c.newTime);
  let b0;
  if (u32(hdr, 0x0c) & 2) {
    const raw = buildJsav(c.jsav), packed = lz4Compress(raw);
    const pad = 16 - (packed.length % 16), body = new Uint8Array(packed.length + pad);
    body.set(packed); body.fill(pad, packed.length);
    b0 = new Uint8Array(0x170 + body.length + 32);
    put32(hdr, 0x18, 0x170 + packed.length); put32(hdr, 0x1c, 0x170 + raw.length); put32(hdr, 0x168, b0.length);
    b0.set(hdr); b0.set(ctr(body), 0x170);
    put32(b0, 0x160, asavSum(b0));
    if (typeof WBSIGN === 'undefined') throw new Error('the signer is not loaded');
    b0.set(WBSIGN.sign(b0.subarray(0, b0.length - 32)), b0.length - 32);
  } else {
    b0 = new Uint8Array(0x170 + c.raw.length);
    put32(hdr, 0x1c, b0.length); put32(hdr, 0x168, b0.length);
    b0.set(hdr); b0.set(c.raw, 0x170);
    put32(b0, 0x160, asavSum(b0));
  }
  const b1 = c.b1.slice();
  if (c.newLabel !== undefined) writeLabel(b1, 0x24, c.newLabel);
  if (c.newMenuWord !== undefined) put32(b1, 0x18, c.newMenuWord);
  if (c.newTime !== undefined) put32(b1, 0x10, c.newTime);
  put32(b1, 4, b0.length); put32(b1, 0x1c, u32(b0, 0x18)); put32(b1, 0x20, u32(b0, 0x1c));
  put32(b1, 8, joaat(b0)); put32(b1, 0xc, headerHash(b1));
  return { b0, b1 };
}

// Zip: read stored/deflated entries, write stored ones (VIctory's IMPORT SAVE reads both).
const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(u) { let c = 0xffffffff; for (let i = 0; i < u.length; i++) c = CRC[(c ^ u[i]) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
async function inflateRaw(u) {
  const s = new Blob([u]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
  return new Uint8Array(await new Response(s).arrayBuffer());
}
async function readZip(u) {
  const dv = new DataView(u.buffer, u.byteOffset, u.byteLength);
  let e = u.length - 22; while (e >= 0 && dv.getUint32(e, true) !== 0x06054b50) e--;
  if (e < 0) throw new Error('not a zip file');
  const count = dv.getUint16(e + 10, true); let p = dv.getUint32(e + 16, true);
  const files = new Map();
  for (let k = 0; k < count; k++) {
    if (dv.getUint32(p, true) !== 0x02014b50) throw new Error('zip directory is damaged');
    const method = dv.getUint16(p + 10, true), csize = dv.getUint32(p + 20, true), nlen = dv.getUint16(p + 28, true);
    const xlen = dv.getUint16(p + 30, true), clen = dv.getUint16(p + 32, true), lo = dv.getUint32(p + 42, true);
    const name = td.decode(u.subarray(p + 46, p + 46 + nlen)).replace(/\\/g, '/');
    const start = lo + 30 + dv.getUint16(lo + 26, true) + dv.getUint16(lo + 28, true);
    const body = u.subarray(start, start + csize);
    if (!name.endsWith('/')) files.set(name, method === 0 ? body.slice() : method === 8 ? await inflateRaw(body) : null);
    p += 46 + nlen + xlen + clen;
  }
  return files;
}
function writeZip(files) {
  const parts = [], dir = []; let off = 0;
  const d = new Date(), time = (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1);
  const date = ((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate();
  for (const [name, data] of files) {
    const n = te.encode(name), crc = crc32(data), h = new Uint8Array(30 + n.length), v = new DataView(h.buffer);
    v.setUint32(0, 0x04034b50, true); v.setUint16(4, 20, true); v.setUint16(10, time, true); v.setUint16(12, date, true);
    v.setUint32(14, crc, true); v.setUint32(18, data.length, true); v.setUint32(22, data.length, true); v.setUint16(26, n.length, true);
    h.set(n, 30); parts.push(h, data);
    const c = new Uint8Array(46 + n.length), w = new DataView(c.buffer);
    w.setUint32(0, 0x02014b50, true); w.setUint16(4, 20, true); w.setUint16(6, 20, true); w.setUint16(12, time, true); w.setUint16(14, date, true);
    w.setUint32(16, crc, true); w.setUint32(20, data.length, true); w.setUint32(24, data.length, true); w.setUint16(28, n.length, true); w.setUint32(42, off, true);
    c.set(n, 46); dir.push(c);
    off += h.length + data.length;
  }
  const dsize = dir.reduce((s, c) => s + c.length, 0), end = new Uint8Array(22), v = new DataView(end.buffer);
  v.setUint32(0, 0x06054b50, true); v.setUint16(8, files.size, true); v.setUint16(10, files.size, true); v.setUint32(12, dsize, true); v.setUint32(16, off, true);
  return new Blob([...parts, ...dir, end]);
}

return { joaat, headerHash, asavSum, ctr, lz4Decompress, lz4Compress, parseJsav, buildJsav, blobNumbers, openContainer, buildContainer, readZip, writeZip, crc32 };
})();
if (typeof module !== 'undefined') module.exports = SaveCore;

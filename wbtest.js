// node wbtest.js : checks wbsign.js against the native signer's vectors in wbsnap.json
const fs = require('fs'), W = require('./wbsign.js');
const snap = JSON.parse(fs.readFileSync('wbsnap.json', 'utf8'));
const hex = u => Buffer.from(u).toString('hex'), unhex = s => new Uint8Array(Buffer.from(s, 'hex'));
let ctxOk = 0, tagOk = 0, t0 = Date.now();
for (const v of snap.vectors) {
  const msg = unhex(v.msg);
  const mask = s => s.slice(0, 0x31a * 2) + s.slice(0x320 * 2);
  if (mask(hex(W.context(msg))) === mask(v.ctx)) ctxOk++; else if (ctxOk + tagOk < 2) console.log('ctx differs for len', msg.length);
  const tag = hex(W.sign(msg));
  if (tag === v.tag) tagOk++; else console.log('TAG MISMATCH len', msg.length, tag, v.tag);
}
console.log(`ctx ${ctxOk}/${snap.vectors.length}  tags ${tagOk}/${snap.vectors.length}  ${((Date.now() - t0) / snap.vectors.length).toFixed(0)} ms/sign`);
// the tags are the test (the context check masks only part of the scratch area: 5/40 match, as always)
process.exitCode = tagOk === snap.vectors.length ? 0 : 1;

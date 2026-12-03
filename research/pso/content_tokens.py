# content_tokens.py - checks which flow nodes write the "tokens" that cda832e2 condition nodes test.
# Tokens are hashes kept in save block 8496351d ($0x87fcfc4b list, field $0x964561c1).
# Writers looked at: fea4e5f0 nodes (property 6e4a88bf; behaviour 17ca1d94:T5733 calls native _0xDB9375109C264048)
# and the result-token properties of content nodes (6b2d33c9 any result, dffe57d6/d8d93120/320f66aa/b071b9a5/6f85d81e).
# For each save: tokens present vs fea4e5f0 nodes finished / in progress / never run in that save.
# Run (SP = scratch folder, helpers flowsum.py, a47.json, flow/ dumps live there):
#   cd SP && python REPO/research/pso/content_tokens.py SP
import json, os, sys
SP = sys.argv[1]
sys.path.insert(0, SP); os.chdir(SP)
from flowsum import load, blk
A = json.load(open('a47.json')); N = A['#e492ee45']; S = A['#eab9e422']
typ = {int(k): v['#3165b05d'] for k, v in N.items()}
def col(p):
    for c in S.values():
        if isinstance(c, dict) and p in c: return {int(n): v for n, v in c[p].items()}
    return {}
tag = col('6e4a88bf'); tmo = col('174ba28b')
W = {n: v & 0xffffffff for n, v in tag.items() if typ[n].startswith('fea4e5f0')}
C = {n: v & 0xffffffff for n, v in tag.items() if typ[n].startswith('cda832e2')}
RP = ['6b2d33c9', 'dffe57d6', 'd8d93120', '320f66aa', 'b071b9a5', '6f85d81e']
R = {}
for p in RP:
    for n, v in col(p).items():
        if v: R.setdefault(v & 0xffffffff, []).append((n, p))
assert len(W) == 314 and len(C) == 80, (len(W), len(C))
wv, cv = set(W.values()), set(C.values())
print('fea4e5f0 nodes %d (%d distinct tokens), timeout set on %d' % (len(W), len(wv), sum(1 for n in W if tmo.get(n))))
print('cda832e2 nodes %d test %d distinct tokens: written by fea4e5f0 %d, by content result props %d, by neither %d'
      % (len(C), len(cv), len(cv & wv), len(cv & set(R)), len(cv - wv - set(R))))
for h, lab in [('6b214962', 'Gone Fishing'), ('b22133b2', 'Gear Up'), ('65d0da8d', 'Just a Scratch'), ('97d0c460', 'Lab Fees')]:
    x = load(h)
    toks = {int(e['$0x964561c1']['$data'], 16) for e in blk(x['d'], '8496351d')['$0x7a47cb05']['$0x8496351d']['$0x87fcfc4b']}
    fin = set(x['act']); run = {s[0] for s in x['steps']}
    wf = {n for n in W if n in fin}; wr = {n for n in W if n in run}
    have = sum(1 for n in wf if W[n] in toks)
    miss = sorted('%08X(tok %08x, timeout %s)' % (n, W[n], tmo.get(n)) for n in wf if W[n] not in toks)
    notrun = {W[n] for n in W if n not in fin and n not in run}
    fromW = toks & {W[n] for n in wf}; fromR = toks & set(R)
    print('\n%s: %d tokens in save; fea4e5f0 finished %d (token present %d), in progress %d' % (lab, len(toks), len(wf), have, len(wr)))
    print('  tokens explained by a finished fea4e5f0 node %d, by a content result prop %d, by neither %d'
          % (len(fromW), len(fromR - fromW), len(toks - fromW - fromR)))
    m = sorted('%08x<-%s' % (t, ','.join('%08X' % n for n in W if W[n] == t)) for t in toks & wv)
    print('  tokens equal to a fea4e5f0 token (writer exited normally or token came from elsewhere): %d %s' % (len(m), m))
    print('  (the finished list only holds TERMINATED ids, so a normally exited writer is invisible here)')
    if miss: print('  finished writer but token absent:', miss[:10], '...' if len(miss) > 10 else '')

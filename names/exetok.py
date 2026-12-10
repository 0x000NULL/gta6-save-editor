import re, collections, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import gamebuild as G
d = open(G.EXE, 'rb').read()
strs = set(m.group().decode() for m in re.finditer(rb'[A-Za-z_][A-Za-z0-9_ ]{2,63}', d))
strs |= set(m.group().decode('utf-16le') for m in re.finditer(rb'(?:[A-Za-z_0-9 ]\x00){3,64}', d))
tok = collections.Counter()
for s in strs:
    for t in re.findall(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+', s): tok[t.lower()] += 1
open('exestrs.txt','w').write('\n'.join(sorted(strs)))
open('exetok.txt','w').write('\n'.join(t for t,c in tok.most_common() if len(t)>1))
print(len(strs), len(tok))

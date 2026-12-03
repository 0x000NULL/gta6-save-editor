# interface implementers: python -I scripts_impl.py <module hash> <type idx> [n slots]   (wrapper for SP/re-vm/impls.py)
import sys, os
SP = os.environ.get('GTA6_SP', r'H:\GTA6\research-scratch')   # scratch folder root (env GTA6_SP overrides)
sys.path.insert(0, os.path.join(SP, 're-vm'))
from impls import *
names = __import__('json').load(open(os.path.join(SP, 'wf1/scripts/prognames.json')))
H = int(sys.argv[1], 16); T = int(sys.argv[2]); n = int(sys.argv[3]) if len(sys.argv) > 3 else 1
for h, i, s, ents in implementers(H, T):
    print(f'{h:08x} {names.get("%08x" % h, "?")} T{i} base={s}', [(('%x' % ents[s + k][0]) + ('' if ents[s + k][1] == 0 else '@%x' % ents[s + k][1])) if s + k < len(ents) else '?' for k in range(n)])

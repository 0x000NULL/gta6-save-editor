# type info: python -I scripts_tinfo.py <prog> T<idx> [...]   (wrapper so -I works with SP/re-vm/tinfo.py)
import sys, os
SP = os.environ.get('GTA6_SP', r'H:\GTA6\research-scratch')   # scratch folder root (env GTA6_SP overrides)
sys.path.insert(0, os.path.join(SP, 're-vm'))
from tinfo import *
P = prog(sys.argv[1])
for a in sys.argv[2:]: tinfo(P, int(a.lstrip('T')))

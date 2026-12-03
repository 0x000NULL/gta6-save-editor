# Who reports a content result: lists every call of the mission framework's end routine b63fe7d7:f_20055
# (args: mission, bool, result code, reason hash; it raises script event 08d17348:T10152 {code, ..}) and every other
# site that boxes T10152, with the instructions that push the arguments.
#   SP/venv/Scripts/python.exe -I scripts_endcalls.py [--sp SP] [--out FILE]
# Needs SP/re-vm (xrefs.pkl, vm.py, vmdis.py) and SP/wf1/scripts/prognames.json.
import sys, os, json, pickle, bisect
SP = r'H:\GTA6\research-scratch'
if '--sp' in sys.argv: SP = sys.argv[sys.argv.index('--sp') + 1]
sys.path.insert(0, os.path.join(SP, 're-vm'))
import vmdis
DB = pickle.load(open(os.path.join(SP, 're-vm', 'xrefs.pkl'), 'rb'))
names = json.load(open(os.path.join(SP, 'wf1', 'scripts', 'prognames.json')))
nm = lambda h: names.get('%08x' % h, '%08x' % h)
out = open(sys.argv[sys.argv.index('--out') + 1], 'w') if '--out' in sys.argv else sys.stdout

def window(h, site, back):
    """the `back` decoded instructions before `site` (and the site itself) in program h, straight from its function start"""
    P = vmdis.prog('%08x' % h)
    fs = vmdis.func_starts(P)
    start = fs[bisect.bisect_right(fs, site) - 1]
    fm = vmdis.Fmt(P, fs, vmdis.vt_names(P))
    ins = [(o, fm.fmt(o, c, n, ops)) for o, c, n, ops in P.walk(start, site + 1) if c is not None]
    return start, ins[-back - 1:]

for title, key, back in (('calls of b63fe7d7:f_20055 (end of mission; arg2 = result code)', ('call', 0xb63fe7d7, 0x20055), 4),
                         ('boxes of 08d17348:T10152 (content result event)', ('box', 0x08d17348, 10152), 6)):
    sites = DB.get(key, [])
    print('==', title, len(sites), 'sites in', len({h for h, o in sites}), 'programs', file=out)
    for h, o in sorted(sites, key=lambda x: (nm(x[0]), x[1])):
        start, ins = window(h, o, back)
        print('%-34s f_%x @%x: %s' % (nm(h), start, o, ' | '.join(t for _, t in ins)), file=out)

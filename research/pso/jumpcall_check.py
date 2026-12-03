# jumpcall_check.py - re-checks the facts behind findings/jumpcall.md (the built-in flow jump and how to call it).
# Read-only. stdlib + the scratch folder's re-vm helpers (vm.py/vmdis.py/tinfo.py, which use numpy).
#
#   python jumpcall_check.py [SP]        SP = scratch folder folder (default: env SP)
#
# Prints: (1) the controller's vtable (jump = slot 12 = 0x7BC90E, start = 4, stop = 5, IsRunning = 6),
# (2) the guard lines of the jump body f_703f7d, (3) the state-store getter s4 (header byte +12) and the save
# schema of that header (byte +12 = field 8ef931f5 IsRunning), (4) IsRunning in every dumped save,
# (5) joaat of the cracked key names, (6) how the 1abb5826 ids relate to registry field #a3a8a292.
import sys, os, json, subprocess

SP = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('SP', '')
RV = os.path.join(SP, 're-vm')
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11
    return (h + (h << 15)) & 0xffffffff


def run(*a):
    return subprocess.run([sys.executable] + list(a), cwd=RV, capture_output=True, text=True).stdout


def section(t): print('\n## ' + t)


section('1. controller T17881 (08d17348): implements T17986 at vtable 4 -> s8 = v12')
print(run('tinfo.py', '08d17348', '17881'))

section('2. jump body f_703f7d (guards: busy +48, stateStore.s4)')
out = run('vmdis.py', '08d17348', '0x703f7d')
for l in out.splitlines()[:40]: print(l)

section('3. T3869.v9 = IFlowState.s4 reads header struct +12; schema of the header')
print(run('vmdis.py', '17ca1d94', '0xff9b0'))
sch = json.load(open(os.path.join(REPO, 'editor-schema.json')))
s = json.dumps(sch); i = s.find('"34a340f1": [null, 20')
print(s[i:i + 160], '  (types: 5 = 32-bit at +0,+4,+8; 0 = bool at +12,+13; 5 at +16)')

section('4. header bools in every dumped save')
sys.path.insert(0, SP)
import flowsum
for h in sorted(flowsum.idx):
    try:
        x = flowsum.load(h); hd = x['fl']['$0x34a340f1']
        print(h, repr(x['label'][:28]), 'IsRunning(8ef931f5) =', hd['$0x8ef931f5'], ' 35500787 =', hd['$0x35500787'])
    except Exception as e:
        print(h, 'ERR', e)

section('5. cracked names (joaat)')
for w, v in [('flowskiptargets', 1092136146), ('warpplayer', -527494979), ('warplocation', 777873104),
             ('replaylaunch', 613105744), ('fadeout', 1163102853), ('skiptarget', 469310059),
             ('networkid', -2091113913), ('feed', 1806531058), ('feedaccept', -1740630407), ('run', 285848937),
             ('cancel', -602117667), ('closed', 1775496816)]:
    print('%-16s %08x  push.i32 %d  match=%s' % (w, joaat(w), v, joaat(w) == v & 0xffffffff))

section('6. objective ids (property 1abb5826) vs registry #a3a8a292')
p = json.load(open(os.path.join(SP, 'wf1', 'branch', 'props.json')))['node']
ids = set(int(v, 16) for v in p['16262cbf']['1abb5826'].values())
m = json.load(open(os.path.join(SP, 'm52.json')))['#cc1e1c91']
ref = {}
for k, e in m.items():
    c = e.get('#a3a8a292')
    if c: ref.setdefault(int(c, 16) if isinstance(c, str) else c, []).append(e.get('#8cb8773d'))
print('distinct ids', len(ids), ' equal to some #a3a8a292:', len(ids & set(ref)))

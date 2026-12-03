# solverorder_variants.py - jump to chapter 2 offline: compare the jump result (jump_plan.py) for several target sets
# against the {A03CE927} baseline, and dump the definitive item order / final state of the baseline.
#   python solverorder_variants.py [--sp DIR] [--out DIR]
# Writes OUT/state_A03CE927.json (plan items in order, active {id: [count, mask]}, finished list, and the state after
# the runner's immediate behaviours on Initialize: 587765de, pass-through a46faa0e, joins) and prints, per
# variant, the solver failure or the active / finished differences. stdlib only. OUT default = SP/wf1/solverorder.
import sys, os, json, pickle
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import jump_plan as J
a = sys.argv[1:]
SP = os.environ.get('SP') or r'H:\GTA6\research-scratch'
if '--sp' in a: SP = a[a.index('--sp') + 1]
OUT = a[a.index('--out') + 1] if '--out' in a else os.path.join(SP, 'wf1', 'solverorder')
sys.path.insert(0, SP)
j = J.Jump(SP)
GI = {int(k): v for k, v in json.load(open(os.path.join(SP, 'wf1', 'branch', 'guidinfo.json'))).items()}
TXT = pickle.load(open(os.path.join(SP, 'alltext.pkl'), 'rb'))[0]
KIND = {'303b6e25': 'story', '98eb7fe1': 'contact', '9258e032': 'character', 'cbde051f': 'flowtask'}
def lab(n):
    g = GI.get(n)
    return '%s %s' % (KIND.get(g[1], g[1]), TXT.get(int(g[0], 16), g[0])) if g else ''
CH2 = [0xA03CE927, 0x4D0DD718, 0x33EE17F7, 0x2485051D, 0x2C0933CE, 0xA0E1218E, 0xAF9FDBBE, 0xCDCA69F0]
VARIANTS = [('A03CE927', [0xA03CE927]),
            ('A03CE927 + marker 4AEDFD61', [0xA03CE927, 0x4AEDFD61]),
            ('marker 4AEDFD61 only', [0x4AEDFD61]),
            ('A03CE927 + 4AEDFD61 + ch1 marker 8659041E', [0xA03CE927, 0x4AEDFD61, 0x8659041E]),
            ('A03CE927 + Discharge Time 553AED00', [0xA03CE927, 0x553AED00]),
            ('all 8 chapter-2 content nodes', CH2)]
import runner_sim as R
def settle(res):             # same rule as solverorder_residual.settle: behaviours that leave at once after Initialize
    r = R.Runner(j.g, {n: [v['count'], v['mask']] for n, v in res['active'].items()}, set(res['finished'])); done = set()
    while [n for n in r.active if n not in done]:
        for n in [n for n in r.active if n not in done]:
            done.add(n); g = j.g.n[n]
            if g['type'] == 0xa46faa0e1aff04c3 and not g['ncomp']: r.post(n, R.CONTINUE, 0)
            elif g['type'] == 0x587765de85fce63c: r.post(n, 0, 0)
            elif g['type'] in (R.T_JOIN, R.T_AND): r._behave(n)
        r.tick()
    return r
base = j.run([0xA03CE927]); st = settle(base)
print('{A03CE927}: plan items %d, auto-fired %d, active %d, finished %d; after Initialize (587765de / pass / joins only): active %d, finished %d' % (
    sum(1 for x in base['log'] if x[2] != 'auto'), sum(1 for x in base['log'] if x[2] == 'auto'), len(base['active']), len(base['finished']), len(st.active), len(st.finished)))
for n in (0xA03CE927, 0x4AEDFD61, 0x8659041E, 0x553AED00, 0x0FE54419, 0x17089703):
    print('   %08X: jump %s, after Initialize %s' % (n, ('active %(count)d/m%(mask)d' % base['active'][n]) if n in base['active'] else 'finished' if n in base['finished']
          else 'played' if n in base['applied'] else '-', 'active' if n in st.active else 'finished' if n in st.finished else '-'))
print('   mission / task content played, in order:', ' > '.join('%08X %s %s' % (n, '/'.join(J.PNAME.get(p, '%08x' % p) for p in ports), lab(n))
      for n, ports, how, opt in base['log'] if J.t32(j.typ(n)) in J.CONTENT and lab(n).split(' ')[0] in KIND.values()))
print('   mission / task content active after the jump:', ' ; '.join('%08X %s' % (n, lab(n)) for n in base['active'] if lab(n).split(' ')[0] in KIND.values()))
os.makedirs(OUT, exist_ok=True)
json.dump(dict(targets=['A03CE927'], flags=30,
               items=[['%08X' % n, how, [J.PNAME.get(p, '%08x' % p) for p in ports], opt, lab(n)] for n, ports, how, opt in base['log']],
               active={'%08X' % n: [v['count'], v['mask']] for n, v in base['active'].items()},
               finished=['%08X' % n for n in base['finished']],
               after_initialize=dict(active={'%08X' % n: v for n, v in st.active.items()}, finished=sorted('%08X' % n for n in st.finished))),
          open(os.path.join(OUT, 'state_A03CE927.json'), 'w'), indent=0)
ba, bf = base['active'], set(base['finished'])
for name, tg in VARIANTS:
    try: r = j.run(tg)
    except Exception as e: print('%-45s NO PLAN: %s' % (name, e)); continue
    ra, rf = r['active'], set(r['finished'])
    same = dict(ra) == dict(ba) and rf == bf
    print('%-45s items %d+%d active %d finished %d | identical to {A03CE927}: %s' % (
        name, sum(1 for x in r['log'] if x[2] != 'auto'), sum(1 for x in r['log'] if x[2] == 'auto'), len(ra), len(rf), same))
    if same: continue
    fmt = lambda s: ' '.join('%08X(%08x)%s' % (n, J.t32(j.typ(n)), ('[' + lab(n) + ']') if lab(n) else '') for n in sorted(s))
    print('   active only here :', fmt(set(ra) - set(ba))[:1500])
    print('   active only base :', fmt(set(ba) - set(ra))[:1500])
    print('   finished only here:', fmt(rf - bf)[:800]); print('   finished only base:', fmt(bf - rf)[:800])
    d = [n for n in set(ra) & set(ba) if ra[n]['count'] != ba[n]['count'] or ra[n]['mask'] != ba[n]['mask']]
    print('   count/mask differ :', ' '.join('%08X %d/%d->%d/%d' % (n, ba[n]['count'], ba[n]['mask'], ra[n]['count'], ra[n]['mask']) for n in d))

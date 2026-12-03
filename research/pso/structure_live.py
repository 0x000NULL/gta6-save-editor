# structure_live.py - replays the 11 live rounds (SP/live-rounds.json: active list before, forced posts, active list
# 15-20 s later) through structure_sim.Sim and reports how well the decoded runner rules predict the game.
#   python structure_live.py [-v]        replay the live rounds
#   python structure_live.py saves       check the rules against the finished / in-progress lists of the 4 saves
# The start state of round 1 is the Lab Fees save (SP/flow/97d0c460.json: activation counts + finished list).
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import structure_sim as S
SP = S.SP; sys.path.insert(0, SP); os.chdir(SP)
import flowsum
x = flowsum.load('97d0c460')
cnt = {str(s[0]): s[1] for s in x['steps']}; fin = {str(a) for a in x['act']}
if 'saves' in sys.argv:
    # checks of the runner rules against the four real saves: what is in the finished list, which in-progress nodes
    # have ActivationCount > 1, and whether active pass-through nodes (a46faa0e) carry components
    N = S.N; btargets = {str(t) for v in N.values() for l in v['#d9000d42']['#dfa67420'].values() for t in l['#d8cbfcd9']}
    for lab, h in (('Gone Fishing', '6b214962'), ('Gear Up', 'b22133b2'), ('Just a Scratch', '65d0da8d'), ('Lab Fees', '97d0c460')):
        y = flowsum.load(h); kinds = {'first-wins merge (d65a6753, max>=2, ced85689<=1)': 0, 'list-B target': 0, 'OTHER': 0}
        for a in map(str, y['act']):
            if S.T(a) == S.MERGE and S.maxact(a) >= 2 and S.CED.get(a, 1) <= 1 and a not in btargets: kinds['first-wins merge (d65a6753, max>=2, ced85689<=1)'] += 1
            elif a in btargets: kinds['list-B target'] += 1
            else: kinds['OTHER'] += 1
        multi = [('%08X' % s[0], S.T(str(s[0]))[:8], 'count %d of max %d' % (s[1], S.maxact(str(s[0])))) for s in y['steps'] if s[1] > 1]
        pt = [str(s[0]) for s in y['steps'] if S.T(str(s[0])) == S.PASS]
        print('%-15s finished %2d %s | count>1: %s | active a46faa0e %d, with components %d'
              % (lab, len(y['act']), kinds, multi, len(pt), sum(1 for n in pt if S.ncomp(n) > 0)))
    sys.exit()
R = json.load(open(os.path.join(SP, 'live-rounds.json')))
h = lambda s: sorted('%08X' % int(n) for n in s)
tot = dict(pred_new=0, hit_new=0, obs_new=0, pred_gone=0, hit_gone=0, obs_gone=0)
for i, r in enumerate(R):
    sim = S.Sim()
    sim.active = {str(n): cnt.get(str(n), 1) for n in r['before']}; sim.finished = set(fin)
    for n, port in r['posts']: sim.post(str(n), '%08x' % port)
    before = {str(n) for n in r['before']}; after = {str(n) for n in r['after']}; pred = set(sim.active)
    on, og = after - before, before - after; pn, pg = pred - before, before - pred
    for k, v in (('pred_new', pn), ('hit_new', pn & on), ('obs_new', on), ('pred_gone', pg), ('hit_gone', pg & og), ('obs_gone', og)): tot[k] += len(v)
    print('round %2d posts %2d | new: observed %2d predicted %2d both %2d | gone: observed %2d predicted %2d both %2d'
          % (i + 1, len(r['posts']), len(on), len(pn), len(on & pn), len(og), len(pg), len(og & pg)))
    if '-v' in sys.argv:
        print('    new only observed ', [(n, S.T(str(int(n, 16)))[:8]) for n in h(on - pn)])
        print('    new only predicted', [(n, S.T(str(int(n, 16)))[:8]) for n in h(pn - on)])
        print('    gone only observed ', [(n, S.T(str(int(n, 16)))[:8]) for n in h(og - pg)])
        print('    gone only predicted', [(n, S.T(str(int(n, 16)))[:8]) for n in h(pg - og)])
    fin |= sim.finished; cnt.update(sim.active)
print(tot)

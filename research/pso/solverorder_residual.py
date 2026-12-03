# solverorder_residual.py - classify every difference between a jump result (jump_plan.py) and a real save.
# The jump targets are the save's waiting content nodes (as in 'jump_plan.py check', mode 'content').
# Step 1 "runner continued after Initialize": runner.Initialize runs the behaviour of every active node (findings/runner.md
#   section 14); the ones that exit at once without a game event are played with runner_sim.Runner until nothing changes:
#   a46faa0e without components (pass), 587765de (switch content on, exit kind 0), merge / AND library behaviours
#   (runner_sim._behave). Nothing else is assumed (conditions, gates with components, content, texts keep waiting).
# Step 2 classify what is left, per node, with the reason taken from the jump's own bookkeeping: for a jump-only
#   node, walk back over the items that activated it (through auto-fired ones) to see whether the real game still
#   waits at one of them (= flag bit 2 skipped a wait) or whether only plan items lie upstream.
#   python solverorder_residual.py [--sp DIR] [--save HASH] [-v]
import sys, os, collections, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import jump_plan as J, runner_sim as R
a = sys.argv[1:]
SP = os.environ.get('SP') or r'H:\GTA6\research-scratch'
if '--sp' in a: SP = a[a.index('--sp') + 1]
sys.path.insert(0, SP)
j = J.Jump(SP)
spec = importlib.util.spec_from_file_location('fs', os.path.join(SP, 'flowsum.py')); fs = importlib.util.module_from_spec(spec); spec.loader.exec_module(fs)
T_PASS, T_SW = 0xa46faa0e1aff04c3, 0x587765de85fce63c
SAVES = [('6b214962', 'Gone Fishing'), ('b22133b2', 'Gear Up'), ('65d0da8d', 'Just a Scratch'), ('97d0c460', 'Lab Fees')]
if '--save' in a: SAVES = [s for s in SAVES if s[0] == a[a.index('--save') + 1]]

def settle(res):
    r = R.Runner(j.g, {n: [v['count'], v['mask']] for n, v in res['active'].items()}, set(res['finished']))
    done = set()
    while True:
        todo = [n for n in r.active if n not in done]
        if not todo: break
        for n in todo:
            done.add(n); g = j.g.n[n]
            if g['type'] == T_PASS and not g['ncomp']: r.post(n, R.CONTINUE, 0)
            elif g['type'] == T_SW: r.post(n, 0, 0)
            elif g['type'] in (R.T_JOIN, R.T_AND): r._behave(n)
        r.tick()
    return r

PRED = collections.defaultdict(set)
for n0, g0 in j.g.n.items():
    for p0, (la, lb) in g0['ports'].items():
        for t0 in la: PRED[t0].add(n0)
def _walk(n, nxt):
    seen, st = set(), [n]
    while st:
        for y in nxt(st.pop()):
            if y not in seen: seen.add(y); st.append(y)
    return seen
def down(n): return _walk(n, lambda x: [t for la, lb in j.g.n.get(x, {}).get('ports', {}).values() for t in la])   # list-A descendants
def up(n): return _walk(n, lambda x: PRED.get(x, ()))                                                                  # list-A ancestors
import json
GI = {int(k): v for k, v in json.load(open(os.path.join(SP, 'wf1', 'branch', 'guidinfo.json'))).items()}   # node -> [name hash, kind, ..]
def heads(res, n, sp_):
    """walk back from n over the jump's activators through auto-fired items; return {('wait', y)} for activators that
    are active in the save (the real game still waits there) and {('plan', y)} for plan items reached."""
    actby = res.setdefault('_actby', collections.defaultdict(list))
    if not actby:
        for y, ports, hw, _ in res['log']:
            for q in ports:
                for t in j.g.A(y, q): actby[t].append((y, hw))
    seen, st, out = set(), [n], set()
    while st:
        for y, hw in actby.get(st.pop(), ()):
            if y in seen: continue
            seen.add(y)
            if y in sp_: out.add(('wait', y))
            elif hw != 'auto': out.add(('plan', y))
            else: st.append(y)
    return out
PERSIST = set()                          # node types (32-bit) seen in the in-progress list of any dumped save
for f in os.listdir(os.path.join(SP, 'flow')):
    if f.endswith('.json'):
        try: PERSIST |= {J.t32(j.typ(s0[0])) for s0 in fs.load(f[:-5])['steps'] if s0[0] in j.g.n}
        except Exception: pass
def typ(n): return '%08x' % J.t32(j.typ(n))
for h, lab in SAVES:
    x = fs.load(h); comp = set(x['comp']); prog = {s[0]: (s[1], s[2] or 0) for s in x['steps']}; fin = set(x['act'])
    tg = [n for n in prog if n in j.m.node and J.t32(j.typ(n)) in J.CONTENT]
    res = j.run(tg); r = settle(res)
    act0, act1, sp_ = set(res['active']), set(r.active), set(prog)
    print('== %s %s: %d targets | jump: active %d, both %d, jump-only %d, save-only %d | after Initialize: active %d, both %d, '
          'jump-only %d, save-only %d | finished jump %d -> %d, save %d, both %d -> %d' % (
          h, lab, len(tg), len(act0), len(act0 & sp_), len(act0 - sp_), len(sp_ - act0), len(act1), len(act1 & sp_),
          len(act1 - sp_), len(sp_ - act1), len(res['finished']), len(r.finished), len(fin), len(set(res['finished']) & fin), len(r.finished & fin)))
    # jump-only nodes that are gone after Initialize = "runner continued"
    gone = act0 - act1 - sp_
    print('   jump-only removed by the runner after Initialize: %d  %s' % (len(gone), dict(collections.Counter(typ(n) for n in gone).most_common())))
    reached = (act1 - act0) & sp_
    print('   save nodes reached only after Initialize: %d  %s' % (len(reached), ' '.join('%08X(%s)' % (n, typ(n)) for n in sorted(reached))))
    # what is left
    cls = collections.defaultdict(list)
    for n in sp_ - act1:
        if n in res['finished']: k = 'save-only: finished by a list-B closure of a port the jump fired'
        elif n in res['applied']: k = 'save-only: fired by the jump (%s), so it left' % ('plan item' if any(n == y[0] and y[2] != 'auto' for y in res['log']) else 'auto-fired')
        elif n in r.finished: k = 'save-only: finished after Initialize'
        elif n not in {t for t in res['active']} and n not in res['applied']:
            k = 'save-only: never activated (player took a branch the solver did not choose / not reached)'
        else: k = 'save-only: other'
        cls[k].append(n)
    for n in act1 - sp_:
        if n in fin: k = 'jump-only: FINISHED in the save'
        elif res['active'].get(n, {}).get('count') is not None and n in res['applied']: k = 'jump-only: played but kept (merge / 8ea8f71f exit rule)'
        else:
            why = ('target' if n in tg else 'no-autofire flag #730a7cfe' if j.nofire.get(n, True) else
                   'type never auto-fired' if J.t32(j.typ(n)) in J.NO_AUTO else 'blocked (list-B would hit a target)' if j.blocks(n, set(tg))
                   else 'join count' if j.typ(n) in (J.T_MERGE, J.T_AND) else 'not chosen by T15386' if j.choose(n) is None else '?')
            head = heads(res, n, sp_)
            if any(k == 'wait' for k, y in head):
                rel = 'downstream of a node the real game still waits at, which the jump auto-fired (%s)' % ' '.join(
                    '%08X(%s)' % (y, typ(y)) for k, y in sorted(head) if k == 'wait')
            elif GI.get(n) and GI[n][0] in comp: rel = 'only plan items upstream; its content is in the save completion list (player did it)'
            elif J.t32(j.typ(n)) not in PERSIST: rel = 'only plan items upstream; type never in progress in any dump (instant: runs and leaves after Initialize)'
            elif down(n) & sp_: rel = 'only plan items upstream; save active below it (real game passed it)'
            else: rel = 'only plan items upstream; nothing below it active in the save'
            k = 'jump-only waiting (%s): %s' % (why, rel)
        cls[k].append(n)
    for k in sorted(cls):
        v = cls[k]
        print('   %-100s %3d  %s' % (k, len(v), dict(collections.Counter(typ(n) for n in v).most_common(8))))
        if '-v' in a or len(v) <= 12: print('        ', ' '.join('%08X(%s)' % (n, typ(n)) for n in sorted(v)))
    both = act1 & sp_
    cnt = [n for n in both if r.active[n][0] != prog[n][0]]; msk = [n for n in both if r.active[n][1] != prog[n][1]]
    print('   on nodes in both: count differs %d %s | mask differs %d %s' % (
        len(cnt), ' '.join('%08X(%s) %d/%d' % (n, typ(n), r.active[n][0], prog[n][0]) for n in cnt),
        len(msk), ' '.join('%08X(%s) %d/%d' % (n, typ(n), r.active[n][1], prog[n][1]) for n in msk)))

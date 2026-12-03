# Re-implementation of the game's BACKWARD PATH SOLVER (program 0x08d17348, T20072.v4 -> f_6A3E7D and helpers
# f_3F90C1 "excluded", f_3F9591 "choose rule", f_3F92A6, f_3F94AD, f_3F8899 "order steps", strategy T17801.v4).
# Input: target node ids. Output: for every rule owner on the way back to the root the chosen rules, the ports each
# node has to fire, the forbidden ports, and the steps in the order f_3F8899 emits them.
# NOT implemented: the two checks after ordering (f_3F81C9, f_3F8493) and the forward plan player (T14500 / T3778)
# that turns the steps into a FlowContext. See findings/runner.md section 11.
#
#   python runner_solver.py selfcheck [SP]        solve the in-progress set of every dumped save; print a table
#   python runner_solver.py solve [SP] NODEHEX..  solve for the given targets, print steps
#   python runner_solver.py replay [SP]           experiment: play the steps through runner_sim, compare with the saves
# SP = scratch folder holding dada.json and flow/<hash>.json. stdlib only.
import json, os, sys, collections

K_ROOT, K_NOFM = 0x021f098a, 0x7ff12a93      # every other kind (506c1c9b, 7fc5e913, 4f485502): all rules needed
NONE = 0xffffffff

class Meta:
    def __init__(self, dada_path):
        d = json.load(open(dada_path))
        self.node = {int(k): (v['#7263d15a']['#15c49498'], v['#7263d15a']['#fbb54295']) for k, v in d['#2043f8dd'].items()}
        self.own = {}
        self.rule = {}          # (owner, rule id) -> rule
        for k, v in d['#3ed8929d'].items():
            rules = v['#e2ef1d25']
            self.own[int(k)] = dict(kind=int(v['#2210f816'], 16), need=v['#ecc3919f'], rules=[r['id'] for r in rules])
            for r in rules:
                self.rule[(int(k), r['id'])] = dict(
                    trig=(r['#2aed1825']['#dbbbd306'], int(r['#2aed1825']['#b3c87e6a'], 16)),
                    nots=[(x['#8b1ca56c'], [int(p, 16) for p in x['#5e05011e']]) for x in r['#b5e276ad']],
                    ands=[(x['#11555451'], int(x['#47cd519f'], 16)) for x in r['#d066f3fe']])
        # (node, port) -> [(owner, rule id)]: rules that need this port to fire (T5208.s15)
        self.byport = {(int(k), int(p, 16)): [(x['#15c49498'], x['#fbb54295']) for x in l]
                       for k, v in d['#80c1c929'].items() for p, l in v['#b3c8fa58'].items()}

class Fail(Exception): pass

def solve(m, targets):
    chosen = collections.OrderedDict()     # S+32: owner -> ordered set of rule ids
    fired = collections.OrderedDict()      # S+40: node -> set of ports it must fire
    forbidden = collections.OrderedDict()  # S+64: node -> set of ports it must not fire
    queue = collections.deque(); inq = set(); st = dict(root=None)   # inq mirrors Queue.Contains (f_1F203C)
    def excluded(owner, rid):              # f_3F90C1
        for n, ports in forbidden.items():
            for p in ports:
                if (owner, rid) in m.byport.get((n, p), ()): return (n, p)
        return None
    def choose(owner, rid):                # f_3F9591
        s = chosen.setdefault(owner, collections.OrderedDict())
        if rid in s: return False
        s[rid] = None
        r = m.rule.get((owner, rid))
        if r is None: return True          # the natives return "not found"; nothing recorded
        for n, ports in r['nots']:
            if ports: forbidden.setdefault(n, set()).update(ports)
        tn, tp = r['trig']
        fired.setdefault(tn, set()).add(tp)
        if tn not in inq: queue.append(tn); inq.add(tn)
        return True
    for t in targets:
        if t not in m.node: raise Fail('target %08X has no metadata' % t)
        o, rid = m.node[t]
        if rid == NONE: queue.append(o); inq.add(o)
        else:
            x = excluded(o, rid)
            if x: raise Fail('target %08X: rule %d of %08X excluded by %08X.%08x' % (t, rid, o, x[0], x[1]))
            choose(o, rid)
    while queue:
        x = queue.popleft(); inq.discard(x)
        o = m.own.get(x)
        if o is None: raise Fail('%08X is not a rule owner' % x)
        if o['kind'] == K_ROOT: st['root'] = x
        elif o['kind'] == K_NOFM:
            cands = [r for r in o['rules'] if not excluded(x, r)]
            if len(cands) < o['need']: raise Fail('%08X: %d of %d alternatives left, %d needed' % (x, len(cands), len(o['rules']), o['need']))
            if len(cands) > o['need']:     # T17801.v4: fewest "must also have fired" items first (stable)
                cands = sorted(cands, key=lambda r: len(m.rule[(x, r)]['ands']))[:o['need']]
            for r in cands: choose(x, r)
        else:
            for r in o['rules']:
                e = excluded(x, r)
                if e: raise Fail('%08X: rule %d excluded by %08X.%08x' % (x, r, e[0], e[1]))
                choose(x, r)
    # f_3F8899: order (a node is emitted once all trigger nodes of its chosen rules are emitted)
    trigs = {y: {m.rule[(y, r)]['trig'][0] for r in rs if (y, r) in m.rule} for y, rs in chosen.items()}
    succ = collections.defaultdict(list)
    for y, ts in trigs.items():
        for t in ts: succ[t].append(y)
    steps = []; seen = set(); q = collections.deque([st['root']])
    while q:
        x = q.popleft()
        if x in seen: continue
        steps.append((x, sorted(fired.get(x, ())))); seen.add(x)
        for y in succ.get(x, ()):
            if y not in seen and trigs[y] <= seen: q.append(y)
    return dict(root=st['root'], chosen=chosen, fired=fired, forbidden=forbidden, steps=steps,
                complete=len(steps) == len(chosen) + 1)

def save_active(sp, h):
    d = json.load(open(os.path.join(sp, 'flow', h + '.json')))
    def find(o, k):
        if isinstance(o, dict):
            if k in o: return o[k]
            for v in o.values():
                r = find(v, k)
                if r is not None: return r
    fl = find(json.loads([x for x in d['blocks'] if x['hash'] == 'd9851844'][0]['text']), '$0xb1c573d9')
    return [s['$0xe30a73b2'] & 0xffffffff for s in fl['$0xaabfe8db']], [s['$0xe30a73b2'] & 0xffffffff for s in fl['$0xe528edb8']]

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'selfcheck'
    args = sys.argv[2:]
    SP = os.environ.get('SP') or r'H:\GTA6\research-scratch'
    if args and os.path.isdir(args[0]): SP = args.pop(0)
    m = Meta(os.path.join(SP, 'dada.json'))
    if cmd == 'selfcheck':
        for f in sorted(os.listdir(os.path.join(SP, 'flow'))):
            if not f.endswith('.json'): continue
            act, fin = save_active(SP, f[:-5])
            act = [a for a in act if a in m.node]
            if len(act) < 50: continue
            try:
                r = solve(m, act)
                # every in-progress node must be a step owner or hang on a chosen rule; no active node may sit on a forbidden port
                print(f[:-5], 'targets', len(act), 'OK owners', len(r['chosen']), 'steps', len(r['steps']), 'complete', r['complete'],
                      'fired ports', sum(len(v) for v in r['fired'].values()), 'forbidden', sum(len(v) for v in r['forbidden'].values()))
            except Fail as e: print(f[:-5], 'targets', len(act), 'FAIL', e)
    elif cmd == 'solve':
        r = solve(m, [int(a, 16) for a in args])
        print('root %08X complete %s' % (r['root'], r['complete']))
        for n, ports in r['steps']: print('%08X fires %s' % (n, ' '.join('%08x' % p for p in ports)))

# ------------------------------------------------------------------------------------------------------------
# EXPERIMENT (not the game's plan player, which is not decoded): play the solver's steps through runner_sim.
# Each chosen chain = trigger (node, port) -> chain members (node, port).. -> owner. A member or owner that is a
# target is left active. Ports unlocked / activated / received are fired with kind 1 (stay), every other port with
# kind 0 (leave): that split is a guess taken from the masks seen in saves (4, 8, 136).
def replay(sp, m, targets, verbose=False):
    import runner_sim as S
    g = S.Graph(os.path.join(sp, 'a47.json'))
    stay = {S.joaat('unlocked'), S.joaat('activated'), S.joaat('received')}
    T = set(targets)
    r = solve(m, targets)
    sim = S.Runner(g, {r['root']: [1, 0]}, set())
    def fire(n, ports):
        if n not in sim.active: return False
        for p in sorted(ports, key=lambda p: p not in stay):       # staying ports first
            sim.post(n, p, 1 if (p in stay or n in T) else 0); sim.tick()
        return True
    missing = 0
    for x, ports in r['steps']:
        for rid in r['chosen'].get(x, ()):                           # walk the chains into x
            rule = m.rule.get((x, rid))
            if not rule: continue
            for n, p in rule['ands']:
                if n in T: break
                fire(n, [p])
        if ports:
            if x in T: fire(x, [p for p in ports if p in stay])      # a target keeps running
            elif not fire(x, ports): missing += 1
    return sim, r, missing

if __name__ == '__main__' and cmd == 'replay':
    for f in sorted(os.listdir(os.path.join(SP, 'flow'))):
        if not f.endswith('.json'): continue
        act, fin = save_active(SP, f[:-5])
        if len(act) < 50: continue
        sim, r, missing = replay(SP, m, act)
        a, b = set(sim.active), set(act)
        print(f[:-5], 'save active', len(b), 'replay active', len(a), 'common', len(a & b), 'only save', len(b - a), 'only replay', len(a - b),
              '| finished save', len(fin), 'replay', len(sim.finished), 'common', len(set(fin) & sim.finished), '| steps not active when due', missing)

# EXPERIMENT 2: start from a real save state instead of the root and play only what is still playable.
# Prints the (node, port, kind) posts in order = what a live "flow post" session would have to send.
def advance(sp, m, start_hash, targets, verbose=False):
    import runner_sim as S
    g = S.Graph(os.path.join(sp, 'a47.json'))
    stay = {S.joaat('unlocked'), S.joaat('activated'), S.joaat('received')}
    T = set(targets)
    r = solve(m, targets)
    active, finished = S.load_save_state(sp, start_hash)
    sim = S.Runner(g, active, finished); posts = []
    def fire(n, ports):
        if n not in sim.active: return
        for p in sorted(ports, key=lambda p: p not in stay):
            bit = S.PORT_BIT.get(p, 0)
            if sim.active.get(n) is None or (sim.active[n][1] & bit): continue
            kind = 1 if (p in stay or n in T) else 0
            sim.post(n, p, kind); sim.tick(); posts.append((n, p, kind))
    for x, ports in r['steps']:
        for rid in r['chosen'].get(x, ()):
            rule = m.rule.get((x, rid))
            if not rule: continue
            for n, p in rule['ands']:
                if n in T: break
                fire(n, [p])
        if ports: fire(x, [p for p in ports if p in stay] if x in T else ports)
    return sim, posts, r

if __name__ == '__main__' and cmd == 'advance':
    # advance START_HASH (TARGET_SAVE_HASH | NODEHEX..)
    import runner_sim as S
    start = args[0]
    if os.path.exists(os.path.join(SP, 'flow', args[1] + '.json')):
        tgt, tfin = save_active(SP, args[1])
    else: tgt, tfin = [int(a, 16) for a in args[1:]], None
    sim, posts, r = advance(SP, m, start, tgt)
    a0, f0 = S.load_save_state(SP, start)
    a = set(sim.active); b = set(tgt)
    print('posts', len(posts), '| targets', len(b), 'reached (active)', len(a & b), 'not reached', len(b - a),
          '| active now', len(a), 'extra (active, not a target)', len(a - b), '| finished', len(sim.finished),
          ('common with target save %d of %d' % (len(set(tfin) & sim.finished), len(tfin))) if tfin is not None else '')
    if len(tgt) < 20 or '-v' in args:
        for n, p, k in posts: print('  post %08X %s kind %d' % (n, S.PORT_NAME.get(p, '%08x' % p), k))
        print('  gone', sorted('%08X' % n for n in set(a0) - a)); print('  new ', sorted('%08X' % n for n in a - set(a0)))
        print('  not reached', sorted('%08X' % n for n in b - a))

#!/usr/bin/env python3
# empirical_replay.py - data-only model of the GTA VI story-flow runner ("empirical" cross-check).
#
# What it does: replays observed flow transitions under an explicit, switchable rule-set and prints
# predicted versus observed active sets. No disassembly knowledge is used: the rules were inferred from
# a47.json links, the dumped saves and the live snapshots only.
#
#   python empirical_replay.py rounds [-v]     the 11 live rounds (live-rounds.json): per round pure prediction,
#                                              missing/extra with node types, fitted ambient events, total score,
#                                              evidence count per rule
#   python empirical_replay.py ablate          every data set again under alternative rule-sets (score table)
#   python empirical_replay.py log [-v]        extra transitions parsed from vclog-copy.txt (other sessions)
#   python empirical_replay.py saves [-v]      save-to-save transitions: external events found by search, checked
#                                              against in-progress list, finished list and ActivationCount (--big: also
#                                              Prologue -> Gone Fishing, which the search does NOT solve)
#   python empirical_replay.py newgame [-v]    one token on the root node versus the new-game snapshot / Prologue save
#   python empirical_replay.py null [-n N]     control: can the fit also explain random nodes? (it should not)
#   python empirical_replay.py types [--all]   node-type table: waits / passes through, with counts
#   python empirical_replay.py joins [-v]      '#b5184450' and ActivationCount checks (AND-joins, N-of-M merges)
#   python empirical_replay.py dead [-v]       finished-list check (finished = killed + fired multi-input merges)
#   python empirical_replay.py flags           the flags word of in-progress rows
#   python empirical_replay.py cycles          list-A cycles: the part of the graph no observation covers
#   python empirical_replay.py trig            dada '#3ed8929d' trigger rules versus the links (about 5 s)
#   python empirical_replay.py all             everything above (about 10 s)
#   python empirical_replay.py plan --target HEX [--start LabFees] [-v]
#                                              SIMULATION ONLY: cheapest chain of forced posts to a target node
# Options: --sp DIR  scratch folder with a47.json, dada.json, live-rounds.json, vclog-copy.txt, flow/, cur.json,
#          auto-new.json (default: the research scratch folder, or env FLOW_SP).  stdlib only; reads, never writes.
#
# How to read the output: "pure" = what the rules alone predict from the posts. The fit then looks for the fewest
# extra events that turn the prediction into the observation: exit (a node left through a port), end (a node
# without ports left), signal (a port fired and the node stayed). Fitted events are NOT predictions: they are the
# documented residual (waiting nodes that ended by themselves, branches decided by game state).
# Limits: all evidence is in the acyclic part of the graph (see 'cycles'); the fit is greedy, not proven minimal.
#
# Rule-set (R1..R9), see findings/empirical.md for the evidence:
#  R1 exit      post(X, port) kind 0: X leaves the active set.
#  R2 kill      every list-B target of (X, port) is removed from the active set and remembered as dead (finished list).
#  R2b cascade  what a killed node had started (its list-A descendants, not entering joins) ends with it; those nodes
#               are NOT written to the finished list.
#  R3 token     every list-A target of (X, port) receives one activation token.
#  R4 AND-join  type 1868b8dd counts tokens (ActivationCount); it is active while 0 < count < '#b5184450'
#               (= number of incoming list-A links) and exits through 'continue' when count reaches it.
#  R5 N-of-M    type d65a6753 fires 'continue' when its token count reaches property ced85689 (1 = plain OR-merge);
#               it is never left active; one with more than one incoming link is then remembered as dead.
#  R6 instant   a node whose type was never observed active anywhere passes through at once: it exits through its
#               only port, or just ends when it has none. With several ports the outcome is game state (fitted).
#  R7 signal    type 8ea8f71f fires 'unlocked' then (if property e64e0807 == 1) 'activated' when it becomes active
#               and stays active (those ports do not end the node).
#  R8 dead      a token for a dead node is dropped.
#  R9 active    a post for a node that is not active is dropped.
import argparse, json, os, re, sys
from collections import Counter, defaultdict

SP_DEFAULT = os.environ.get('FLOW_SP', r'H:\GTA6\research-scratch')
PN = {'e1c0e231': 'pass', '894a7a12': 'fail', '362e5b2f': 'completed', '84b14d71': 'activated', '19759604': 'unlocked',
      '304d4edd': 'continue', '44db7dcc': 'read', 'aa19692e': 'received', 'bc3baa01': 'option1', 'ce764e76': 'option2'}
CONT = '304d4edd'
AND, NOF, ACT8 = '1868b8dd', 'd65a6753', '8ea8f71f'
U = lambda x: x & 0xffffffff
pn = lambda p: PN.get(p, p)


class Graph:
    def __init__(s, sp):
        a = json.load(open(os.path.join(sp, 'a47.json')))
        s.typ, s.ports, s.indeg, s.comps = {}, {}, {}, {}
        for k, v in a['#e492ee45'].items():
            k = int(k)
            s.typ[k] = v['#3165b05d'][:8]
            s.ports[k] = {p: (l['#50c89589'], l['#d8cbfcd9']) for p, l in v['#d9000d42']['#dfa67420'].items()}
            s.indeg[k] = v['#d9000d42']['#b5184450']
            s.comps[k] = [c['#3165b05d'][:8] for c in v['#e7a3009e']['#e7a3009e']]
        s.prop = defaultdict(dict)            # node -> {property hash: value} (first column store only)
        for grp, col in a['#eab9e422'].items():
            if isinstance(col, dict):
                for pname, per in col.items():
                    if isinstance(per, dict):
                        for node, val in per.items(): s.prop[int(node)][pname] = val
        s.ced = {n: p['ced85689'] for n, p in s.prop.items() if 'ced85689' in p}
        s.inA, s.inB = defaultdict(list), defaultdict(list)
        for k, pp in s.ports.items():
            for p, (la, lb) in pp.items():
                for t in la: s.inA[t].append((k, p))
                for t in lb: s.inB[t].append((k, p))

    def f(s, x): return '%08X/%s' % (x, s.typ.get(x, '????????'))


def find(o, k):
    if isinstance(o, dict):
        if k in o: return o[k]
        for v in o.values():
            r = find(v, k)
            if r is not None: return r


def load_state(path):
    """A dumped save -> in-progress {id: (ActivationCount, flags)} and the finished list."""
    d = json.load(open(path))
    fl = find(json.loads([x for x in d['blocks'] if x['hash'] == 'd9851844'][0]['text']), '$0xb1c573d9')
    steps = {U(x['$0xe30a73b2']): (x['$0xfd24cf9c'], x.get('$0x7c27f103')) for x in fl['$0xaabfe8db']}
    return steps, [U(x['$0xe30a73b2']) for x in fl['$0xe528edb8'] if x['$0xe30a73b2']]


STATES = [('Prologue', 'flow/e87d9c01.json'), ('GoneFishing', 'flow/6b214962.json'), ('auto-new', 'auto-new.json'),
          ('GearUp', 'flow/b22133b2.json'), ('JustAScratch', 'flow/65d0da8d.json'), ('cur', 'cur.json'),
          ('LabFees', 'flow/97d0c460.json')]
# two timelines share GoneFishing: A = the player's real saves, B = today's test sessions (auto-new, cur)
CHAINS = [('Prologue', 'GoneFishing'), ('GoneFishing', 'GearUp'), ('GearUp', 'JustAScratch'), ('JustAScratch', 'LabFees'),
          ('GoneFishing', 'auto-new'), ('auto-new', 'cur')]


def load_states(sp):
    out = {}
    for name, rel in STATES:
        p = os.path.join(sp, rel)
        if os.path.exists(p): out[name] = load_state(p)
    return out


def parse_log(path):
    """vclog-copy.txt -> list of events ('snap', time, [ids], runner) / ('post', time, node, port) / ('session', time)."""
    ev = []
    if not os.path.exists(path): return ev
    log = open(path, encoding='utf-8', errors='ignore').read().splitlines()
    body = lambda l: l.split('] ', 1)[1] if '] ' in l else l
    i = 0
    while i < len(log):
        l = log[i]; b = body(l); t = l[1:20]
        if b.startswith('ViceHook console:'): ev.append(('session', t))
        elif b.startswith('> flow active'):
            ids, runner, j = [], None, i + 1
            while j < len(log):
                bb = body(log[j])
                if bb.startswith(('>', 'ViceConsole.run', 'ViceHook console')): break
                if bb.startswith('runner'):
                    m = re.search(r'runner (0x[0-9A-F]+)\s+state (0x[0-9A-F]+)', bb); runner = m.group(0) if m else None
                elif not bb.startswith('program'): ids += [int(x, 16) for x in re.findall(r'\b[0-9A-F]{8}\b', bb)]
                j += 1
            ev.append(('snap', t, ids, runner, i + 1))
        elif b.startswith('> flow post'):
            m = re.match(r'> flow post (0x[0-9A-Fa-f]+) (0x[0-9A-Fa-f]+)', b)
            ok = any(body(x).startswith('posted') for x in log[i + 1:i + 5])
            if m and ok: ev.append(('post', t, int(m.group(1), 16), int(m.group(2), 16)))
        i += 1
    return ev


def log_transitions(sp):
    """Consecutive snapshots of one runner (same runner+state address) with the posts between them."""
    out, prev, posts = [], None, []
    for e in parse_log(os.path.join(sp, 'vclog-copy.txt')):
        if e[0] == 'post': posts.append((e[2], e[3], e[1]))
        elif e[0] == 'snap':
            if prev and prev[3] == e[3]:
                out.append(dict(t0=prev[1], t1=e[1], line=e[4], before=prev[2], posts=[(n, p) for n, p, _ in posts],
                                post_times=[t for _, _, t in posts], after=e[2]))
            prev, posts = e, []
        elif e[0] == 'session': pass
    return out


DEFAULT_RULES = dict(exit=True, b_mode='kill', and_mode='and', nof_mode='nofm', instant=True, signal=True,
                     dead_block=True, need_active=True, merge_dead=True, cascade='deep', kill_record='all',
                     cascade_record=False)


class Sim:
    """The rule engine. active: {node: token count}; dead: finished list; tags: evidence expectations."""

    def __init__(s, g, rules, waiting_types, active, dead):
        s.g, s.r, s.wt = g, rules, waiting_types
        s.active, s.dead = dict(active), set(dead)
        s.trace, s.tags, s.new, s.sig = [], [], [], set()
        s.undecided = []          # instant branch nodes whose outcome the links cannot tell (R6)

    def clone(s):
        c = Sim(s.g, s.r, s.wt, s.active, s.dead)
        c.sig = set(s.sig); c.undecided = list(s.undecided); c.trace = list(s.trace); c.tags = list(s.tags)
        return c

    def log(s, depth, msg): s.trace.append('  ' * depth + msg)

    def post(s, x, port, kind=0, depth=0, why='post'):
        g = s.g
        if x not in s.active and s.r['need_active']:
            s.log(depth, '%s %s %s DROPPED (R9: not active)' % (why, g.f(x), pn(port)))
            return False
        s.log(depth, '%s %s %s%s' % (why, g.f(x), pn(port), '' if kind == 0 else ' (signal, stays)'))
        if kind == 0:
            s.tags.append(('R1 exit', x, False))
            if s.r['exit']: s.active.pop(x, None)
        else:
            s.sig.add((x, port))
        s.fire(x, port, depth + 1)
        return True

    def fire(s, x, port, depth):
        la, lb = s.g.ports[x].get(port, ((), ()))
        mode = s.r['b_mode']
        for t in lb:
            if mode == 'kill': s.kill(t, depth)
            elif mode == 'activate': s.token(t, depth)
        for t in la: s.token(t, depth)

    def kill(s, t, depth):
        was = t in s.active
        s.active.pop(t, None)
        if was or s.r['kill_record'] == 'all': s.dead.add(t)
        s.log(depth, 'R2 kill %s (%s)' % (s.g.f(t), 'was active' if was else 'not active'))
        s.tags.append(('R2 kill (was active)' if was else 'R2 kill (not active)', t, False))
        if s.r['cascade'] != 'none': s.cascade(t, depth + 1, {t})

    def cascade(s, k, depth, seen):
        """R2b: what a killed node started dies with it (not written to the finished list). Joins are not entered."""
        g = s.g
        for p, (la, lb) in g.ports[k].items():
            for c in la:
                if c in seen or g.typ[c] in (AND, NOF): continue
                seen.add(c)
                if c in s.active:
                    del s.active[c]
                    if s.r['cascade_record']: s.dead.add(c)
                    s.log(depth, 'R2b cascade: %s (downstream of the killed node, via %s) ends' % (g.f(c), g.f(k)))
                    s.tags.append(('R2b cascade', c, False))
                    s.cascade(c, depth + 1, seen)
                elif s.r['cascade'] == 'deep' and c not in s.dead:
                    s.cascade(c, depth, seen)

    def token(s, t, depth):
        g = s.g; ty = g.typ[t]
        if t in s.dead and s.r['dead_block']:
            s.log(depth, 'R8 token for dead %s dropped' % g.f(t)); s.tags.append(('R8 dead token', t, False)); return
        if ty == AND and s.r['and_mode'] != 'plain':
            c = s.active.get(t, 0) + 1
            need = g.indeg[t] if s.r['and_mode'] == 'and' else 1
            if c >= need:
                s.log(depth, 'R4 AND %s %d/%d -> continue' % (g.f(t), c, g.indeg[t])); s.tags.append(('R4 AND fires', t, False))
                s.active.pop(t, None); s.fire(t, CONT, depth + 1)
            else:
                s.active[t] = c; s.new.append(t)
                s.log(depth, 'R4 AND %s holds %d/%d' % (g.f(t), c, g.indeg[t])); s.tags.append(('R4 AND holds', t, True))
            return
        if ty == NOF and s.r['nof_mode'] != 'plain':
            c = s.active.get(t, 0) + 1
            need = g.ced.get(t, 1) if s.r['nof_mode'] == 'nofm' else g.indeg[t]
            if c >= need:
                s.log(depth, 'R5 merge %s %d/%d (of %d links) -> continue' % (g.f(t), c, need, g.indeg[t]))
                s.tags.append(('R5 merge fires', t, False))
                s.active.pop(t, None)
                if g.indeg[t] > 1 and s.r['merge_dead']: s.dead.add(t)
                s.fire(t, CONT, depth + 1)
            else:
                s.active[t] = c; s.new.append(t)
                s.log(depth, 'R5 merge %s holds %d/%d' % (g.f(t), c, need)); s.tags.append(('R5 merge holds', t, True))
            return
        if t in s.active:
            s.active[t] += 1; s.log(depth, 'token for already active %s (count %d)' % (g.f(t), s.active[t])); return
        ports = g.ports[t]
        if s.r['instant'] and ty not in s.wt:
            if not ports:
                s.log(depth, 'R6 instant %s (no ports): ends' % g.f(t)); s.tags.append(('R6 instant ends', t, False)); return
            if len(ports) == 1:
                p = next(iter(ports))
                s.log(depth, 'R6 instant %s -> %s' % (g.f(t), pn(p))); s.tags.append(('R6 instant passes', t, False))
                s.fire(t, p, depth + 1); return
            s.undecided.append(t)
            s.log(depth, 'R6 instant BRANCH %s: outcome is game state, left undecided' % g.f(t))
            s.tags.append(('R6 instant branch (undecided)', t, False)); return
        s.active[t] = 1; s.new.append(t)
        s.log(depth, 'R3 activate %s ports %s' % (g.f(t), [pn(p) for p in ports])); s.tags.append(('R3 activate (waits)', t, True))
        if ty == ACT8 and s.r['signal']:
            for p, cond in (('19759604', True), ('84b14d71', g.prop[t].get('e64e0807') == 1)):
                if p in ports and cond:
                    s.log(depth + 1, 'R7 signal %s %s (stays active)' % (g.f(t), pn(p)))
                    s.tags.append(('R7 signal', t, True)); s.sig.add((t, p)); s.fire(t, p, depth + 2)

    def vanish(s, x, depth=0, why='ambient'):
        s.log(depth, '%s %s ends without output' % (why, s.g.f(x))); s.active.pop(x, None)


def waiting_types(g, states, rounds, logtr):
    """Types with at least one node observed active in any dumped state or snapshot."""
    seen = set()
    for st, _ in states.values(): seen |= set(st)
    for r in rounds: seen |= set(r['before']) | set(r['after'])
    for r in logtr: seen |= set(r['before']) | set(r['after'])
    return {g.typ[x] for x in seen if x in g.typ}, seen


# ---------------------------------------------------------------- fitting ambient events (minimal external events)
def diff(sim, obs, obs_dead=None, obs_count=None):
    d = len(set(sim.active) ^ obs)
    # a join that holds tokens but is not observed is half a mismatch: more tokens may still complete it
    d -= 0.5 * sum(1 for x in sim.active if x not in obs and sim.g.typ[x] in (AND, NOF))
    if obs_dead is not None: d += len(sim.dead ^ obs_dead)
    if obs_count is not None: d += sum(1 for x, c in obs_count.items() if x in sim.active and sim.active[x] != c)
    return d


END_COST = 50
MAX_DEPTH = [5, 60]      # settle recursion depth, events per candidate (raised by --big)


def options(sim, x):
    """Ways a node that is not observed can have left: through each of its ports, or without output."""
    und = x in sim.undecided
    free = und or sim.g.typ[x] not in sim.wt          # instant types cost nothing: the rules say they do not stay
    ports = list(sim.g.ports[x])
    opts = [('exit', p, 0 if free else 1) for p in ports]
    # a node WITH ports that leaves without firing one is not covered by any rule: allowed only as a last resort
    if not und: opts.append(('end', None, (0 if free else 1) if not ports else END_COST))
    return opts


def apply(sim, kind, x, p):
    if kind == 'signal': sim.post(x, p, 1, why='ambient signal')
    elif kind == 'end': sim.vanish(x)
    elif x in sim.undecided:
        sim.undecided.remove(x); sim.log(0, 'fitted outcome of instant branch %s: %s' % (sim.g.f(x), pn(p))); sim.fire(x, p, 1)
    else: sim.post(x, p, 0, why='ambient exit')


def settle(sim, obs, cost, events, depth, budget, dd):
    """Every node the candidate activated that is not observed must have left as well: choose how (best fit first).
    Holding joins are left alone: later tokens may complete them."""
    while True:
        pend = [x for x in dict.fromkeys(sim.new) if x in sim.active and x not in obs
                and sim.g.typ[x] not in (AND, NOF)] + list(sim.undecided)
        sim.new = []
        if not pend: return sim, cost, events
        newer = []
        while pend:
            if len(events) > budget: return None, None, None
            res = []
            for x in pend:
                for kind, p, c in options(sim, x):
                    s2 = sim.clone(); s2.new = []; apply(s2, kind, x, p)
                    ev2 = events + [[kind, x, p, '']]
                    if depth < MAX_DEPTH[0]: s2, c2, ev2 = settle(s2, obs, cost + c, ev2, depth + 1, budget, dd)
                    else: c2 = cost + c
                    if s2 is not None: res.append(((c2 >= END_COST, dd(s2), c2, 1 if kind == 'end' else 0), s2, c2, ev2, kind, x))
            if not res: return None, None, None
            res.sort(key=lambda r: r[0])
            _, s2, cost, events, _, x = res[0]
            same = [r for r in res if r[5] == x and r[0][:3] == res[0][0][:3] and r[4] == 'exit']
            if len(same) > 1:
                for e in events:
                    if e[1] == x and e[0] == 'exit': e[3] = 'port not determined by the data (%d ports fit equally)' % len(same)
            sim.active, sim.dead, sim.sig, sim.undecided = s2.active, s2.dead, s2.sig, s2.undecided
            sim.trace = s2.trace; sim.tags = s2.tags; newer += s2.new
            pend = [y for y in pend if y != x and (y in sim.active or y in sim.undecided)]
        sim.new = newer


SIGNAL_PORTS = {('8ea8f71f', '84b14d71'), ('8ea8f71f', '19759604'), ('cb534cdb', 'aa19692e'), ('49269997', 'aa19692e')}


def fit(sim, obs, obs_dead=None, obs_count=None, free_signals=False, max_iter=400):
    """Greedy search for the fewest extra events (exits of unobserved nodes, signals of staying nodes) that turn the
    predicted state into the observed one. Returns (sim, events, residual diff). Not guaranteed minimal.
    An event is [kind, node, port, note]; kind = exit (leaves through port) / end (leaves without output) /
    signal (fires port and stays)."""
    dd = lambda s: diff(s, obs, obs_dead, obs_count)
    events = []
    for _ in range(max_iter):
        d0 = dd(sim)
        if d0 == 0 and not sim.undecided: break
        cands = []
        for x in sorted(set(sim.active) | set(sim.undecided)):
            ty = sim.g.typ[x]
            if x not in sim.undecided and x not in obs and ty in (AND, NOF): opts = [('exit', CONT, END_COST)]
            elif x in sim.undecided or x not in obs: opts = options(sim, x)
            else: opts = [('signal', p, 1) for p in sim.g.ports[x]
                          if (x, p) not in sim.sig and (free_signals or (ty, p) in SIGNAL_PORTS)]
            for kind, p, base in opts:
                s2 = sim.clone(); s2.new = []
                apply(s2, kind, x, p)
                s2, cost, ev = settle(s2, obs, base, [[kind, x, p, '']], 0, MAX_DEPTH[1], dd)
                if s2 is None: continue
                d = dd(s2)
                if d < d0: cands.append(((cost >= END_COST, d - d0, cost, 1 if kind == 'end' else 0, x), s2, ev, kind))
        if not cands: break
        cands.sort(key=lambda c: c[0])
        key, sim2, ev, kind = cands[0]
        x = ev[0][1]
        same = [c for c in cands if c[2][0][1] == x and c[0][:3] == key[:3] and c[3] == 'exit']
        if kind == 'exit' and len(same) > 1: ev[0][3] = 'port not determined by the data (%d ports fit equally)' % len(same)
        sim = sim2; events += ev
    for x in list(sim.undecided):          # branches without any observable consequence
        events.append(['exit', x, None, 'instant branch, outcome not observable']); sim.undecided.remove(x)
    return sim, events, dd(sim)


def show_events(g, events):
    out = []
    for k, x, p, note in events:
        if k == 'end' and g.ports[x]: note = (note + '; ' if note else '') + 'UNEXPLAINED: has ports %s but none fits' % [pn(q) for q in g.ports[x]]
        out.append('%s %s%s%s' % (k, g.f(x), '' if p is None else ':' + pn(p), ' [%s]' % note if note else ''))
    return out


# ---------------------------------------------------------------- commands
class Ctx:
    def __init__(s, sp):
        s.sp = sp; s.g = Graph(sp)
        s.states = load_states(sp)
        s.rounds = json.load(open(os.path.join(sp, 'live-rounds.json')))
        s.logtr = log_transitions(sp)
        s.wt, s.seen = waiting_types(s.g, s.states, s.rounds, s.logtr)


def replay_rounds(cx, rules, verbose=False, quiet=False, do_fit=True):
    g = cx.g
    steps, fin = cx.states['LabFees']
    assert set(steps) == set(cx.rounds[0]['before']), 'round 0 does not start at the Lab Fees save'
    sim = Sim(g, rules, cx.wt, {x: c for x, (c, _) in steps.items()}, fin)
    tot = Counter(); evid = defaultdict(lambda: [0, 0, 0]); amb_all = []; out = []
    for i, r in enumerate(cx.rounds):
        before, obs = set(r['before']), set(r['after'])
        # resync to the observed 'before' (token counts are kept); a no-op when the previous fit was complete
        drift = set(sim.active) ^ before
        for x in list(sim.active):
            if x not in before: del sim.active[x]
        for x in before: sim.active.setdefault(x, 1)
        sim.trace, sim.tags, sim.new = [], [], []
        for X, p in r['posts']: sim.post(X, '%08x' % p)
        pred = set(sim.active)
        miss, extra = obs - pred, pred - obs
        tot['missing'] += len(miss); tot['extra'] += len(extra)
        tot['changed'] += len(before ^ obs); tot['naive'] += len((before - {X for X, _ in r['posts']}) ^ obs)
        tot['hit'] += len((before ^ obs) - (pred ^ obs)); tot['phantom'] += len((before ^ pred) - (before ^ obs))
        for rule, x, expect in sim.tags:
            if (x in pred) != expect: evid[rule][2] += 1          # superseded later in the same round
            elif (x in obs) == expect: evid[rule][0] += 1
            else: evid[rule][1] += 1
        line = ['=== round %d: %d posts, before %d, observed after %d (+%d -%d); predicted %d: missing %d, extra %d'
                % (i, len(r['posts']), len(before), len(obs), len(obs - before), len(before - obs), len(pred), len(miss), len(extra))]
        if drift: line.append('    (state drift before this round: %s)' % sorted(g.f(x) for x in drift))
        if verbose: line += ['    ' + l for l in sim.trace]
        line.append('    missing (observed, not predicted): %s' % sorted(g.f(x) for x in miss))
        line.append('    extra   (predicted, not observed): %s' % sorted(g.f(x) for x in extra))
        if do_fit:
            sim.trace = []; sim.new = []
            sim, ev, res = fit(sim, obs)
            tot['ambient'] += len(ev); tot['residual'] += res
            amb_all.append(ev)
            line.append('    fitted ambient events (%d): %s' % (len(ev), show_events(g, ev)))
            if verbose: line += ['    ' + l for l in sim.trace]
            line.append('    residual after fit: %d %s' % (res, sorted(g.f(x) for x in set(sim.active) ^ obs)))
        out.append('\n'.join(line))
    if not quiet:
        print('\n'.join(out))
        print('\nTOTAL over %d rounds: observed changes %d (naive "only the posted nodes leave" misses %d); pure rules: '
              'missing %d + extra %d = %d' % (len(cx.rounds), tot['changed'], tot['naive'], tot['missing'], tot['extra'],
                                             tot['missing'] + tot['extra']))
        print('of the %d observed changes the pure rules predict %d; %d predicted changes were not observed'
              % (tot['changed'], tot['hit'], tot['phantom']))
        if do_fit: print('with %d fitted ambient events: residual %d' % (tot['ambient'], tot['residual']))
        print('\nevidence per rule (confirmed / contradicted / superseded by a later event of the same round):')
        for rule in sorted(evid): print('  %-32s %3d / %3d / %3d' % (rule, *evid[rule]))
    return tot, evid, amb_all


ALTS = [
    ('baseline R1-R9', {}),
    ('no R2 (list B ignored)', dict(b_mode='ignore')),
    ('list B activates like list A', dict(b_mode='activate')),
    ('no R4 (1868b8dd passes on first token)', dict(and_mode='or')),
    ('no R4 (1868b8dd is a plain waiting node)', dict(and_mode='plain')),
    ('no R5 (d65a6753 waits for ALL links)', dict(nof_mode='and')),
    ('no R5 (d65a6753 plain pass-through: no count, not remembered)', dict(nof_mode='plain')),
    ('no R6 (nothing passes through)', dict(instant=False)),
    ('no R7 (no unlocked/activated signals)', dict(signal=False)),
    ('no R2b (kill does not cascade)', dict(cascade='none')),
    ('R2b only through still-active children', dict(cascade='active')),
    ('no R8 (dead nodes can start)', dict(dead_block=False)),
    ('no R9 (posts for inactive nodes fire)', dict(need_active=False)),
]


def cmd_rounds(cx, a):
    replay_rounds(cx, dict(DEFAULT_RULES), verbose=a.v)


def cmd_ablate(cx, a):
    """Each alternative rule-set on all the data. A rule is 'hard' when switching it off leaves a residual that no
    ambient event can repair, 'soft' when it only costs extra ambient events."""
    print('%-62s | %-17s | %-22s | %s' % ('rule-set', '11 rounds', '5 save transitions', 'log'))
    print('%-62s | %5s %5s %5s | %6s %5s %9s | %s' % ('', 'pure', 'amb.', 'resid', 'events', 'resid', 'unexpl.', 'events resid'))
    alts = ALTS + [('R2: kills of inactive nodes are not written to the finished list', dict(kill_record='active')),
                   ('R2b: cascade victims are written to the finished list', dict(cascade_record=True)),
                   ('R5: fired merges are not written to the finished list', dict(merge_dead=False))]
    saved = dict(DEFAULT_RULES)
    for name, ch in alts:
        DEFAULT_RULES.clear(); DEFAULT_RULES.update(saved); DEFAULT_RULES.update(ch)
        try:
            tot, _, _ = replay_rounds(cx, dict(DEFAULT_RULES), quiet=True)
            ev_s = res_s = unx = 0
            for A, B in CHAINS[1:]:
                (sa, fa), (sb, fb) = cx.states[A], cx.states[B]
                sim = Sim(cx.g, dict(DEFAULT_RULES), cx.wt, {x: c for x, (c, _) in sa.items()}, fa)
                sim, ev, res = fit(sim, set(sb), set(fb), {x: c for x, (c, _) in sb.items()})
                ev_s += len(ev); res_s += res; unx += sum(1 for k, x, p, n in ev if k == 'end' and cx.g.ports[x])
            ev_l = res_l = 0
            for r in cx.logtr:
                before, obs = set(r['before']), set(r['after'])
                start = [n for n, (st, _) in cx.states.items() if set(st) == before]
                if start: st, fin = cx.states[start[0]]; counts = {x: c for x, (c, _) in st.items()}
                else: counts = {x: 1 for x in before}; fin = []
                sim = Sim(cx.g, dict(DEFAULT_RULES), cx.wt, counts, fin)
                for X, p in r['posts']: sim.post(X, '%08x' % p)
                sim, ev, res = fit(sim, obs); ev_l += len(ev); res_l += res
        finally:
            DEFAULT_RULES.clear(); DEFAULT_RULES.update(saved)
        print('%-62s | %5d %5d %5g | %6d %5g %9d | %6d %5g' % (name, tot['missing'] + tot['extra'], tot['ambient'],
              tot['residual'], ev_s, res_s, unx, ev_l, res_l))
    print('pure = missing+extra before any fitting; amb./events = fitted ambient events; resid = mismatch left after')
    print('fitting (active set, and for saves also finished list and token counts); unexpl. = nodes with ports that had')
    print('to be removed without firing one. A joined node that still holds tokens counts 0.5.')


def cmd_log(cx, a):
    g = cx.g
    known = {name: st for name, st in cx.states.items()}
    tot = Counter()
    for r in cx.logtr:
        before, obs = set(r['before']), set(r['after'])
        start = [n for n, (st, _) in known.items() if set(st) == before]
        if start: st, fin = known[start[0]]; counts = {x: c for x, (c, _) in st.items()}
        else: counts = {x: 1 for x in before}; fin = []
        sim = Sim(g, dict(DEFAULT_RULES), cx.wt, counts, fin)
        for X, p in r['posts']: sim.post(X, '%08x' % p)
        pred = set(sim.active); miss, extra = obs - pred, pred - obs
        tr = list(sim.trace); sim.trace = []; sim.new = []
        sim, ev, res = fit(sim, obs)
        tot['missing'] += len(miss); tot['extra'] += len(extra); tot['amb'] += len(ev); tot['res'] += res
        print('=== %s -> %s (log line %d) start=%s posts %s' % (r['t0'][11:], r['t1'][11:], r['line'], start[0] if start else
              'unknown counts/dead', ['%s:%s' % (g.f(X), pn('%08x' % p)) for X, p in r['posts']]))
        print('    observed +%d -%d; pure rules: missing %d %s extra %d %s' % (len(obs - before), len(before - obs), len(miss),
              sorted(g.f(x) for x in miss), len(extra), sorted(g.f(x) for x in extra)))
        if a.v: print('\n'.join('    ' + l for l in tr))
        print('    fitted ambient events (%d): %s' % (len(ev), show_events(g, ev)))
        if a.v: print('\n'.join('    ' + l for l in sim.trace))
        print('    residual: %d %s' % (res, sorted(g.f(x) for x in set(sim.active) ^ obs)))
    print('\nTOTAL log transitions %d: pure missing %d extra %d; fitted events %d; residual %d'
          % (len(cx.logtr), tot['missing'], tot['extra'], tot['amb'], tot['res']))


def cmd_saves(cx, a):
    g = cx.g
    for A, B in CHAINS:
        if A not in cx.states or B not in cx.states: continue
        (sa, fa), (sb, fb) = cx.states[A], cx.states[B]
        obs = set(sb); obs_dead = set(fb); obs_count = {x: c for x, (c, _) in sb.items()}
        sim = Sim(g, dict(DEFAULT_RULES), cx.wt, {x: c for x, (c, _) in sa.items()}, fa)
        d0 = diff(sim, obs, obs_dead, obs_count)
        print('=== %s -> %s: in-progress %d -> %d (+%d -%d), finished %d -> %d (+%d), start diff %d'
              % (A, B, len(sa), len(sb), len(obs - set(sa)), len(set(sa) - obs), len(fa), len(fb), len(obs_dead - set(fa)), d0))
        if d0 > 120 and not a.big:
            print('    skipped (too many changes for the default search depth; use --big)'); continue
        MAX_DEPTH[:] = [40, 800] if d0 > 120 else [5, 60]
        sim, ev, res = fit(sim, obs, obs_dead, obs_count, free_signals=a.free)
        kinds = Counter(r for r, x, e in sim.tags if r.startswith(('R2 ', 'R2b', 'R5 merge fires', 'R4 AND fires', 'R8')))
        newfin = obs_dead - set(fa)
        how = Counter('killed while active' if ('R2 kill (was active)', x, False) in sim.tags else
                      'killed while not active' if ('R2 kill (not active)', x, False) in sim.tags else
                      'merge that fired' if ('R5 merge fires', x, False) in sim.tags else 'NOT EXPLAINED' for x in newfin)
        print('    new finished entries %d: %s' % (len(newfin), dict(how)))
        print('    rule applications in the found explanation: %s' % dict(kinds))
        print('    external events found (%d):' % len(ev))
        for l in show_events(g, ev): print('       ' + l)
        if a.v: print('\n'.join('    ' + l for l in sim.trace))
        print('    residual %d: active only predicted %s' % (res, sorted(g.f(x) for x in set(sim.active) - obs)))
        print('                 active only observed  %s' % sorted(g.f(x) for x in obs - set(sim.active)))
        print('                 finished only predicted %s' % sorted(g.f(x) for x in sim.dead - obs_dead))
        print('                 finished only observed  %s' % sorted(g.f(x) for x in obs_dead - sim.dead))
        print('                 token count mismatches  %s' % sorted((g.f(x), sim.active[x], c) for x, c in obs_count.items()
                                                                     if x in sim.active and sim.active[x] != c))


def all_replays(cx):
    """Every replay (rounds, log transitions, save transitions, new game) after fitting -> [(name, sim, observed set)]."""
    g = cx.g; out = []
    steps, fin = cx.states['LabFees']
    sim = Sim(g, dict(DEFAULT_RULES), cx.wt, {x: c for x, (c, _) in steps.items()}, fin)
    for i, r in enumerate(cx.rounds):
        obs = set(r['after']); sim.tags = []; sim.new = []
        for x in list(sim.active):
            if x not in r['before']: del sim.active[x]
        for x in r['before']: sim.active.setdefault(x, 1)
        for X, p in r['posts']: sim.post(X, '%08x' % p)
        sim, ev, res = fit(sim, obs); out.append(('round %d' % i, sim.clone(), obs, ev))
    rb = [set(r['before']) for r in cx.rounds]
    for r in cx.logtr:
        before, obs = set(r['before']), set(r['after'])
        if before in rb and set(r['after']) in [set(q['after']) for q in cx.rounds]: continue      # same data as a round
        start = [n for n, (st, _) in cx.states.items() if set(st) == before]
        if start: st, fin = cx.states[start[0]]; counts = {x: c for x, (c, _) in st.items()}
        else: counts = {x: 1 for x in before}; fin = []
        sim = Sim(g, dict(DEFAULT_RULES), cx.wt, counts, fin)
        for X, p in r['posts']: sim.post(X, '%08x' % p)
        sim, ev, res = fit(sim, obs); out.append(('log %s' % r['t1'][11:], sim, obs, ev))
    for A, B in CHAINS[1:]:
        (sa, fa), (sb, fb) = cx.states[A], cx.states[B]
        sim = Sim(g, dict(DEFAULT_RULES), cx.wt, {x: c for x, (c, _) in sa.items()}, fa)
        sim, ev, res = fit(sim, set(sb), set(fb), {x: c for x, (c, _) in sb.items()})
        out.append(('%s>%s' % (A, B), sim, set(sb), ev))
    root = json.load(open(os.path.join(cx.sp, 'a47.json')))['#671d4ee2']
    for r in cx.logtr:
        if len(r['before']) == 13:
            sim = Sim(g, dict(DEFAULT_RULES), cx.wt, {}, []); sim.token(root, 0)
            sim, ev, res = fit(sim, set(r['before'])); out.append(('new game', sim, set(r['before']), ev)); break
    return out


def cmd_types(cx, a):
    g = cx.g
    n = Counter(g.typ.values()); act = Counter(g.typ[x] for x in cx.seen if x in g.typ)
    rows = Counter()
    for st, _ in cx.states.values():
        for x in st: rows[g.typ.get(x)] += 1
    waits = Counter(); stays = Counter(); passes = Counter(); selfx = Counter(); amb = Counter()
    for name, sim, obs, ev in all_replays(cx):
        for rule, x, exp in sim.tags:
            t = g.typ[x]
            if rule.startswith('R3') or rule == 'R4 AND holds': waits[t] += 1; stays[t] += x in obs
            elif rule.startswith('R6') or rule in ('R4 AND fires', 'R5 merge fires'): passes[t] += 1
        for k, x, p, note in ev:
            if g.typ[x] in cx.wt and k in ('exit', 'end'): amb[g.typ[x]] += 1
    ports = defaultdict(Counter)
    for x, pp in g.ports.items(): ports[g.typ[x]][tuple(sorted(pn(p) for p in pp))] += 1
    print('columns: type, nodes, distinct nodes ever seen active, in-progress rows in the 7 dumped states, activations in the')
    print('         replays (R3; for 1868b8dd: tokens held) / of those still active at the next observation, pass-throughs in')
    print('         the replays (R6; joins: times fired), self-ended between observations (fitted ambient exits), class,')
    print('         commonest port sets')
    for t, c in n.most_common():
        cls = 'AND-join' if t == AND else 'N-of-M merge' if t == NOF else 'waits' if t in cx.wt else 'passes (never seen active)'
        if a.all or act[t] or waits[t] or passes[t]:
            print('%s %5d %4d %4d  %3d/%-3d %4d %4d  %-26s %s' % (t, c, act[t], rows[t], waits[t], stays[t], passes[t], amb[t], cls,
                                                               dict(ports[t].most_common(3))))
    ex = [t for t in n if t not in cx.wt and t not in (AND, NOF)]
    print('types with a node seen active: %d of %d (%d nodes). Never seen active: %d types (%d nodes), of which %d types '
          '(%d nodes) were exercised in a replay; the others are classed "passes" by default only.'
          % (len(cx.wt), len(n), sum(c for t, c in n.items() if t in cx.wt), len(ex), sum(n[t] for t in ex),
             sum(1 for t in ex if passes[t]), sum(n[t] for t in ex if passes[t])))


def cmd_joins(cx, a):
    g = cx.g
    eq = sum(1 for x in g.typ if g.indeg[x] == len(g.inA[x]))
    print("'#b5184450' == number of incoming list-A links: %d of %d nodes" % (eq, len(g.typ)))
    multi = Counter(g.typ[x] for x in g.typ if g.indeg[x] > 1)
    print('types that have a node with more than one incoming list-A link:', dict(multi))
    print('ced85689 (d65a6753 only) value counts:', dict(Counter(g.ced.values()).most_common()))
    print('d65a6753 with ced85689 > incoming links:', sum(1 for x, c in g.ced.items() if c > g.indeg[x]))
    rows = 0; bad = 0; other = Counter()
    for name, (st, fin) in cx.states.items():
        for x, (c, fl) in st.items():
            t = g.typ.get(x)
            if t == AND:
                rows += 1
                srcs = g.inA[x]
                done_like = [s for s, p in srcs if s not in st]       # sources no longer in progress
                ok = 0 < c < g.indeg[x]
                bad += not ok
                if a.v or c != 1 or not ok:
                    print('  %-12s %s count %d of %d links; sources still in progress: %d, not in progress: %d %s'
                          % (name, g.f(x), c, g.indeg[x], len(srcs) - len(done_like), len(done_like), '' if ok else '<-- VIOLATES'))
            else: other[(t == NOF, c)] += 1
    print('1868b8dd rows in the dumped states: %d; rows violating 0 < ActivationCount < links: %d' % (rows, bad))
    print('ActivationCount of every other in-progress row (is d65a6753, count): %s' % dict(other))
    print('1868b8dd that reached count == links inside a replay and are then absent from the next observation:')
    for name, sim, obs, ev in all_replays(cx):
        for rule, x, exp in sim.tags:
            if rule == 'R4 AND fires':
                forced = any(k == 'exit' and y == x for k, y, p, n in ev)
                print('  %-22s %s %d of %d tokens%s; observed afterwards: %s' % (name, g.f(x), g.indeg[x], g.indeg[x],
                      ' (FORCED by the fit)' if forced else '', 'still active (CONTRADICTION)' if x in obs else 'gone'))
    print('1868b8dd holding fewer tokens than links at an observation (must still be active):')
    c = Counter()
    for name, sim, obs, ev in all_replays(cx):
        for x, n in sim.active.items():
            if g.typ[x] == AND: c['held and observed active' if x in obs else 'held but NOT observed'] += 1
    print('  ', dict(c))
    print('token counts built up by the save replays versus ActivationCount in the target save (1868b8dd that received a')
    print('token during the transition):')
    for A, B in CHAINS[1:]:
        (sa, fa), (sb, fb) = cx.states[A], cx.states[B]
        sim = Sim(g, dict(DEFAULT_RULES), cx.wt, {x: c for x, (c, _) in sa.items()}, fa)
        sim, ev, res = fit(sim, set(sb), set(fb))                  # the counts are NOT given to the fit here
        touched = {x for rule, x, e in sim.tags if rule == 'R4 AND holds'}
        rows = [(g.f(x), sim.active[x], sb[x][0], g.indeg[x]) for x in sorted(touched) if x in sim.active and x in sb]
        print('  %s>%s: %s' % (A, B, ['%s predicted %d, save %d (of %d links)%s' % (n, p, o, l, '' if p == o else ' MISMATCH')
                                       for n, p, o, l in rows]))


def cmd_dead(cx, a):
    g = cx.g
    print('finished-list entries by kind (hypothesis: only killed nodes and fired multi-input d65a6753 are listed)')
    tot = Counter(); seen = set()
    for name, (st, fin) in cx.states.items():
        c = Counter()
        for x in fin:
            if x not in g.typ: kind = 'unknown id'
            elif g.typ[x] == NOF and g.indeg[x] > 1: kind = 'd65a6753 with >1 link'
            elif g.inB[x]: kind = 'has an incoming list-B link'
            else: kind = 'NEITHER'
            c[kind] += 1
            if x not in seen: tot[kind] += 1; seen.add(x)
            if kind == 'NEITHER' or a.v: print('   %-12s %s %s' % (name, g.f(x), kind))
        print('  %-12s %2d entries: %s' % (name, len(fin), dict(c)))
    print('distinct finished nodes over all states: %d -> %s' % (len(seen), dict(tot)))
    nb = sum(1 for x in g.typ if g.inB[x]); nm = sum(1 for x in g.typ if g.typ[x] == NOF and g.indeg[x] > 1)
    both = sum(1 for x in g.typ if g.inB[x] and g.typ[x] == NOF and g.indeg[x] > 1)
    print('graph: %d nodes have an incoming list-B link, %d are d65a6753 with >1 link (%d both) of %d nodes -> chance that'
          ' a random node is in that class: %.1f%%' % (nb, nm, both, len(g.typ), 100.0 * (nb + nm - both) / len(g.typ)))
    # the converse: nodes that provably fired/killed but are not listed
    for name, (st, fin) in cx.states.items():
        fin = set(fin); miss = []
        for x in fin:
            if x in g.typ and g.typ[x] == NOF:
                for t in g.ports[x].get(CONT, ((), ()))[1]:
                    if t not in fin: miss.append((x, t))
        if miss: print('  %s: list-B target of a finished merge NOT in the finished list: %s' % (name, [(g.f(x), g.f(t)) for x, t in miss]))
    print('(no line above = every list-B target of every finished d65a6753 is itself in the finished list)')
    # direct check without any replay: an in-progress node whose ONLY list-A source is a d65a6753 proves that merge fired
    c = Counter()
    for name, (st, fin) in cx.states.items():
        fin = set(fin)
        for x in st:
            if x in g.typ and len(g.inA[x]) == 1 and g.typ[g.inA[x][0][0]] == NOF:
                m = g.inA[x][0][0]
                c[('%d-link merge' % g.indeg[m] if g.indeg[m] < 2 else 'multi-link merge', 'listed' if m in fin else 'NOT listed')] += 1
    print('in-progress nodes whose only source is a d65a6753 (so it fired): %s' % dict(c))


def cmd_cycles(cx, a):
    """The limit of the evidence: list-A cycles, and whether anything observed lies in or after one."""
    g = cx.g
    succ = {x: [t for p, (la, lb) in g.ports[x].items() for t in la] for x in g.typ}
    order, seen = [], set()
    for r in g.typ:                                   # Kosaraju, iterative
        if r in seen: continue
        st = [(r, iter(succ[r]))]; seen.add(r)
        while st:
            v, it = st[-1]
            for w in it:
                if w not in seen: seen.add(w); st.append((w, iter(succ[w]))); break
            else: order.append(v); st.pop()
    comp = {}
    for r in reversed(order):
        if r in comp: continue
        comp[r] = r; st = [r]
        while st:
            v = st.pop()
            for w, _ in g.inA[v]:
                if w not in comp: comp[w] = r; st.append(w)
    size = Counter(comp.values()); cyc = {x for x in g.typ if size[comp[x]] > 1}
    down, todo = set(cyc), list(cyc)
    while todo:
        v = todo.pop()
        for w in succ[v]:
            if w not in down: down.add(w); todo.append(w)
    fin = set()
    for st, f in cx.states.values(): fin |= set(f)
    print('list-A cycles: %d strongly connected groups of sizes %s (%d nodes); nodes in or after a cycle: %d of %d'
          % (sum(1 for v in size.values() if v > 1), sorted((v for v in size.values() if v > 1), reverse=True), len(cyc),
             len(down), len(g.typ)))
    print('multi-link nodes inside the cycles:', dict(Counter(g.typ[x] for x in cyc if g.indeg[x] > 1)))
    print('nodes ever seen active that lie in or after a cycle: %d of %d; finished-list nodes there: %d of %d'
          % (len(cx.seen & down), len(cx.seen), len(fin & down), len(fin)))
    print('=> every observation is in the acyclic part. R5/R8 (a merge fires once, a dead node never starts) cannot hold')
    print('   unchanged inside a cycle (the loop would stop after one turn): how the runner re-arms those nodes is unknown.')


def cmd_flags(cx, a):
    """The per-node flags word of the in-progress rows."""
    g = cx.g; c = Counter()
    for name, (st, fin) in cx.states.items():
        for x, (cnt, fl) in st.items():
            t = g.typ.get(x)
            if t == ACT8: c[('8ea8f71f', 'flags %s' % fl, 'e64e0807=%s' % g.prop[x].get('e64e0807'))] += 1
            elif fl: c[(t, 'flags %s' % fl, 'ports %s' % sorted(pn(p) for p in g.ports[x]))] += 1
            else: c[('any other type', 'flags 0', '')] += 1
    for k, v in sorted(c.items(), key=str): print('  %5d rows  %s' % (v, '  '.join(k)))
    print('reading: 8 = unlocked, 128 = activated (8ea8f71f; both at once when e64e0807 == 1); 4 = a message node whose')
    print("'received' port has fired while it waits for the reply (175BEB0B in GearUp: the save replay needs exactly that signal)")


def cmd_trig(cx, a):
    g = cx.g
    d = json.load(open(os.path.join(cx.sp, 'dada.json')))
    T = {int(k): v for k, v in d['#3ed8929d'].items()}
    M = {int(k): v for k, v in d['#2043f8dd'].items()}
    print('nodes with trigger rules: %d of %d' % (len(T), len(g.typ)))
    print("rule kind '#2210f816' by node class:", dict(Counter((v['#2210f816'], 'AND' if g.typ[k] == AND else 'merge' if g.typ[k] == NOF
          else 'ports' if g.ports[k] else 'no ports') for k, v in T.items()).most_common()))
    nand = sum(1 for k in T if g.typ[k] == AND); nnof = sum(1 for k in T if g.typ[k] == NOF)
    print("required count '#ecc3919f' of the rule, 1868b8dd: == number of its alternatives %d of %d (every alternative is"
          " needed); == '#b5184450' %d (in the other %d one alternative bundles several parallel links)" % (
        sum(1 for k, v in T.items() if g.typ[k] == AND and v['#ecc3919f'] == len(v['#e2ef1d25'])), nand,
        sum(1 for k, v in T.items() if g.typ[k] == AND and v['#ecc3919f'] == g.indeg[k]),
        sum(1 for k, v in T.items() if g.typ[k] == AND and v['#ecc3919f'] != g.indeg[k])))
    print("required count '#ecc3919f', d65a6753: == ced85689 %d of %d; number of alternatives == '#b5184450' %d of %d" % (
        sum(1 for k, v in T.items() if g.typ[k] == NOF and v['#ecc3919f'] == g.ced[k]), nnof,
        sum(1 for k, v in T.items() if g.typ[k] == NOF and len(v['#e2ef1d25']) == g.indeg[k]), nnof))
    print("'#ecc3919f' == 1 for every other node: %d of %d" % (
        sum(1 for k, v in T.items() if g.typ[k] not in (AND, NOF) and v['#ecc3919f'] == 1), sum(1 for k in T if g.typ[k] not in (AND, NOF))))

    def anc(x, limit=4000):
        """All (node, port) pairs from which x is reachable through list-A links."""
        seen, todo, out = {x}, [x], set()
        while todo and len(seen) < limit:
            y = todo.pop()
            for s, p in g.inA[y]:
                out.add((s, p))
                if s not in seen: seen.add(s); todo.append(s)
        return out
    st = Counter(); ex = defaultdict(list)
    for k, v in T.items():
        an = anc(k); direct = set(g.inA[k]); killers = {s for s, p in g.inB[k]}
        anc_kill = {s for a_, _ in an for s, p in g.inB[a_]}      # nodes that kill some list-A ancestor
        for alt in v['#e2ef1d25']:
            st['alternatives'] += 1
            tr = (alt['#2aed1825']['#dbbbd306'], alt['#2aed1825']['#b3c87e6a'])
            ands = [(b['#11555451'], b['#47cd519f']) for b in alt['#d066f3fe']]
            nots = [(b['#8b1ca56c'], p) for b in alt['#b5e276ad'] for p in b['#5e05011e']]
            st['trigger is a list-A ancestor (node,port)'] += tr in an
            st['trigger is a DIRECT list-A source'] += tr in direct
            if tr not in an: ex['trigger not an ancestor'].append(k)
            st['and-entries'] += len(ands); st['and-entries that are list-A ancestors'] += sum(1 for e in ands if e in an)
            hit = ({tr} | set(ands)) & direct
            st['alternatives naming at least one direct list-A source (trigger or and)'] += bool(hit)
            st['not-entries'] += len(nots)
            # a not-entry (n, port): n is an ancestor node through ANOTHER port
            st['not-entries whose node is an ancestor through another port'] += sum(
                1 for n, p in nots if (n, p) not in an and any(s == n for s, _ in an))
            st['not-entries whose (node,port) itself is an ancestor'] += sum(1 for e in nots if e in an)
            xs = {e['#61abfd6f'] for e in alt['#7a73e7d4']}       # the cancelling node ('#91a60280' = owner of its rule)
            st['x-entries (cancellers)'] += len(xs)
            st['x-entries that are direct list-B sources of this node'] += len(xs & killers)
            inherited = {c for c in xs - killers if c in anc_kill}
            st['x-entries that are list-B sources of a list-A ancestor (cascade)'] += len(inherited)
            st['x-entries that are neither'] += len(xs - killers - inherited)
            if xs - killers - inherited: ex['canceller neither direct nor via an ancestor'].append(k)
        srcs_named = set()
        for alt in v['#e2ef1d25']:
            srcs_named.add((alt['#2aed1825']['#dbbbd306'], alt['#2aed1825']['#b3c87e6a']))
            srcs_named |= {(b['#11555451'], b['#47cd519f']) for b in alt['#d066f3fe']}
        st['direct list-A links of ruled nodes'] += len(direct)
        st['direct list-A links named by some alternative'] += len(direct & srcs_named)
        st['list-B sources of ruled nodes'] += len(killers)
        st['list-B sources named in x'] += len(killers & {e['#61abfd6f'] for alt in v['#e2ef1d25'] for e in alt['#7a73e7d4']})
    for k2, v2 in st.items(): print('  %-72s %d' % (k2, v2))
    for k2, v2 in ex.items(): print('  examples %s: %s' % (k2, [g.f(x) for x in v2[:8]]))
    own = Counter((g.typ[k], k in T) for k in g.typ)
    helper = sum(1 for k, m in M.items() if m['#7263d15a']['#fbb54295'] != 0xFFFFFFFF)
    print('nodes whose metadata names an owning rule id (compiled helper nodes): %d; of those with their own rules: %d'
          % (helper, sum(1 for k, m in M.items() if m['#7263d15a']['#fbb54295'] != 0xFFFFFFFF and k in T)))
    print('types of nodes WITHOUT rules:', dict(Counter(g.typ[k] for k in g.typ if k not in T).most_common(6)))


def cmd_newgame(cx, a):
    """One token on the root node (a47 '#671d4ee2') against the new-game snapshot of the log and the Prologue save."""
    g = cx.g
    root = json.load(open(os.path.join(cx.sp, 'a47.json')))['#671d4ee2']
    targets = [('new-game log snapshot (%s, 13 nodes)' % r['t0'], set(r['before'])) for r in cx.logtr if len(r['before']) == 13][:1]
    if 'Prologue' in cx.states: targets.append(('Prologue save', set(cx.states['Prologue'][0])))
    for name, obs in targets:
        sim = Sim(g, dict(DEFAULT_RULES), cx.wt, {}, [])
        sim.log(0, 'token on root %s' % g.f(root)); sim.token(root, 1)
        pred = set(sim.active)
        print('=== root %s -> %s: pure rules predict %d active; missing %s extra %s' % (g.f(root), name, len(pred),
              sorted(g.f(x) for x in obs - pred), sorted(g.f(x) for x in pred - obs)))
        if a.v: print('\n'.join('    ' + l for l in sim.trace))
        sim.new = []
        sim, ev, res = fit(sim, obs)
        print('    fitted events (%d): %s' % (len(ev), show_events(g, ev)))
        print('    residual %s %s' % (res, sorted(g.f(x) for x in set(sim.active) ^ obs)))


def cmd_null(cx, a):
    """Is 'residual 0' cheap? Swap each newly appeared node for a random node of the same type and fit again."""
    import random
    rnd = random.Random(1); g = cx.g
    bytype = defaultdict(list)
    for x, t in g.typ.items(): bytype[t].append(x)
    steps, fin = cx.states['LabFees']
    sim = Sim(g, dict(DEFAULT_RULES), cx.wt, {x: c for x, (c, _) in steps.items()}, fin)
    real = fake = fake_ok = 0
    for r in cx.rounds:
        before, obs = set(r['before']), set(r['after'])
        for x in list(sim.active):
            if x not in before: del sim.active[x]
        for x in before: sim.active.setdefault(x, 1)
        base = sim.clone(); base.new = []
        for X, p in r['posts']: base.post(X, '%08x' % p)
        for x in sorted(obs - before):
            real += 1
            for _ in range(a.n):
                y = rnd.choice(bytype[g.typ[x]])
                if y in obs or y in before: continue
                s2 = base.clone(); s2.new = []
                s2, ev, res = fit(s2, (obs - {x}) | {y})
                fake += 1; fake_ok += res == 0
        sim = base; sim, _, _ = fit(sim, obs)
    print('rounds: %d nodes appeared and all are derived by the rules (residual 0).' % real)
    print('null:   each swapped for a random node of the same type, %d trials: residual 0 in %d (%.1f%%)'
          % (fake, fake_ok, 100.0 * fake_ok / max(fake, 1)))
    # finished lists
    cls = [x for x in g.typ if g.inB[x] or (g.typ[x] == NOF and g.indeg[x] > 1)]
    real = fake = fake_ok = 0
    for A, B in CHAINS[1:]:
        (sa, fa), (sb, fb) = cx.states[A], cx.states[B]
        obs = set(sb); od = set(fb); oc = {x: c for x, (c, _) in sb.items()}
        for x in sorted(od - set(fa)):
            real += 1
            for _ in range(max(1, a.n // 3)):
                y = rnd.choice(cls)
                if y in od or y in obs: continue
                sim = Sim(g, dict(DEFAULT_RULES), cx.wt, {q: c for q, (c, _) in sa.items()}, fa)
                sim, ev, res = fit(sim, obs, (od - {x}) | {y}, oc)
                fake += 1; fake_ok += res == 0
    print('saves:  %d new finished entries, all explained (residual 0).' % real)
    print('null:   each swapped for a random node that has a list-B source or is a multi-input merge, %d trials: '
          'residual 0 in %d (%.1f%%)' % (fake, fake_ok, 100.0 * fake_ok / max(fake, 1)))


def cmd_plan(cx, a):
    """SIMULATION ONLY (never run in the game): the cheapest chain of forced posts from a dumped state to a target node.
    Cost of leaving a node: 1 post if it waits (any waiting type, a held AND-join can be forced too), 0 if it passes by
    itself, 100 for an instant branch (its outcome is game state and it is never active, so it cannot be posted)."""
    import heapq
    g = cx.g
    target = int(a.target, 16)
    steps, fin = cx.states[a.start]
    sim = Sim(g, dict(DEFAULT_RULES), cx.wt, {x: c for x, (c, _) in steps.items()}, fin)

    def leave_cost(n):
        t = g.typ[n]
        if t == NOF: return 0
        if t == AND or t in cx.wt: return 1
        return 0 if len(g.ports[n]) <= 1 else 100
    cost, heap = {target: 0}, [(0, target)]
    while heap:                                        # Dijkstra backwards over list-A links
        c, n = heapq.heappop(heap)
        if c > cost.get(n, 1e9): continue
        for s, p in g.inA[n]:
            if s in sim.dead: continue
            c2 = c + leave_cost(s)
            if c2 < cost.get(s, 1e9): cost[s] = c2; heapq.heappush(heap, (c2, s))
    reach = [x for x in sim.active if x in cost]
    print('target %s; start state %s (%d in progress); %d of them can reach the target through list-A links'
          % (g.f(target), a.start, len(sim.active), len(reach)))
    if not reach: print('no in-progress node leads to the target'); return
    posts, assumed, seen_t = [], [], False
    for _ in range(500):
        if target in sim.active or any(x == target for r, x, e in sim.tags if r[:2] in ('R3', 'R4', 'R5', 'R6')): seen_t = True; break
        und = [x for x in sim.undecided if x in cost]
        if und:                                        # an instant branch on the way: assume the port we need
            x = min(und, key=lambda n: cost[n])
            p = min(g.ports[x], key=lambda q: min([cost.get(t, 1e9) for t in g.ports[x][q][0]] or [1e9]))
            sim.undecided.remove(x); assumed.append((x, p)); sim.log(0, 'ASSUMED outcome of instant branch %s: %s' % (g.f(x), pn(p)))
            sim.fire(x, p, 1); continue
        cand = [x for x in sim.active if x in cost and g.ports[x]]
        if not cand: break
        x = min(cand, key=lambda n: (cost[n], n))
        p = min(g.ports[x], key=lambda q: min([cost.get(t, 1e9) for t in g.ports[x][q][0]] or [1e9]))
        if min([cost.get(t, 1e9) for t in g.ports[x][p][0]] or [1e9]) >= 1e9: del cost[x]; continue
        posts.append((x, p)); sim.post(x, p)
    print('posts in order (%d):' % len(posts))
    for i, (x, p) in enumerate(posts): print('  %2d. flow post 0x%08X 0x%s    # %s %s' % (i + 1, x, p.upper(), g.typ[x], pn(p)))
    if assumed: print('ASSUMED outcomes of instant branches (cannot be forced by a post): %s' % [(g.f(x), pn(p)) for x, p in assumed])
    print('target %s in the simulation: %s' % (g.f(target), 'reached' + (' and still active' if target in sim.active else
          ' (it passes through)') if seen_t else 'NOT reached'))
    if a.v: print('\n'.join('    ' + l for l in sim.trace))
    print('in-progress nodes after the plan: %d; finished list: %d entries' % (len(sim.active), len(sim.dead)))
    print('NOTE: simulation under R1-R9 only. Nothing here was run in the game; mission scripts do not run when a node is')
    print('      posted, and waiting nodes that end by themselves (a46faa0e, 599aa6bd) can change the picture.')


CMDS = dict(rounds=cmd_rounds, ablate=cmd_ablate, log=cmd_log, saves=cmd_saves, newgame=cmd_newgame, types=cmd_types,
            joins=cmd_joins, dead=cmd_dead, flags=cmd_flags, cycles=cmd_cycles, trig=cmd_trig, null=cmd_null)


def selfcheck(cx):
    g = cx.g
    assert len(g.typ) == 13339 and all(g.indeg[x] == len(g.inA[x]) for x in g.typ)
    s = Sim(g, dict(DEFAULT_RULES), cx.wt, {0x25E81D6D: 1}, [])
    s.post(0x25E81D6D, 'bc3baa01')
    assert set(s.active) == {0x5CE1BDE9}, 'engine self-check failed'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=list(CMDS) + ['all', 'plan'])
    ap.add_argument('--target', default='2CDE0C56', help='plan: target node id (hex)')
    ap.add_argument('--start', default='LabFees', help='plan: name of the dumped state to start from')
    ap.add_argument('--sp', default=SP_DEFAULT)
    ap.add_argument('-v', action='store_true', help='print the rule trace')
    ap.add_argument('--all', action='store_true', help='types: list every type')
    ap.add_argument('--big', action='store_true', help='saves: also try transitions with more than 120 changes')
    ap.add_argument('--free', action='store_true', help='saves: let any port of a staying node fire as a signal')
    ap.add_argument('-n', type=int, default=6, help='null: random swaps per node')
    a = ap.parse_args()
    cx = Ctx(a.sp)
    selfcheck(cx)
    if a.cmd == 'plan': return cmd_plan(cx, a)
    for c in (list(CMDS) if a.cmd == 'all' else [a.cmd]):
        if a.cmd == 'all': print('\n' + '#' * 30 + ' ' + c)
        CMDS[c](cx, a)


if __name__ == '__main__':
    main()

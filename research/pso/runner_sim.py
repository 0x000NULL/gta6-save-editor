# Flow RUNNER simulator: the exact bookkeeping of script class T15749 (program 0x08d17348), as decoded
# from the VM listing (see findings/runner.md for the pseudo-code and code offsets).
# It models what the runner itself does (queues, link lists A/B, activation counter, finished set,
# fired-port mask), the two library node behaviours that live next to it (JOIN T18648, AND T27261), and - from
# flowfacts.json nodeTypes[*].exec (decoded from each type's Execute code, findings/behavtable.md) - what every
# other behaviour returns: instant / branch / async / soon types post their port at once, wait / hold types stay
# active, a node with components is held by the executor (rule R12) unless all its components are token
# conditions that hold. No type list is learnt from saves. --nobeh = the old runner-only model.
#
# Run (stdlib only; SP = the scratch folder that holds a47.json, live-rounds.json, flow/<hash>.json):
#   python runner_sim.py selftest                 asserts on a tiny hand-made graph
#   python runner_sim.py live  [SP]               replay SP/live-rounds.json from the Lab Fees save, print a table
#   python runner_sim.py post  [SP] NODEHEX:PORT[:KIND] ...   apply posts to the Lab Fees save state, print the diff
#   python runner_sim.py newgame [SP]             one activation of the root from an empty state vs the 13 New Game nodes
#   python runner_sim.py saves [SP]               the player's 4 transitions: post the mission result, compare in-progress
#   options: --nobeh (runner + library only, the old model), --opengates (diagnosis: every component condition holds),
#            --elapsed SECS (timer components 8e38e8ea whose h/m/s total <= SECS count as elapsed; default 0)
import json, os, sys, collections

def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; h = (h + (h << 15)) & 0xffffffff
    return h

# f_38BB2B (0x38bb2b): port hash -> fired-mask bit. Names are joaat of these words.
PORT_BIT = {joaat(n): 1 << i for i, n in enumerate(
    ['read', 'option4', 'received', 'unlocked', 'continue', 'option3', 'completed', 'activated', 'fail',
     'option1', 'option2', 'pass', 'option5'])}
PORT_NAME = {joaat(n): n for n in ['read', 'option4', 'received', 'unlocked', 'continue', 'option3', 'completed',
                                   'activated', 'fail', 'option1', 'option2', 'pass', 'option5']}
CONTINUE = joaat('continue')
T_RELAY = 0xa46faa0e1aff04c3   # 17ca1d94:T3997: pass-through when the node has no components (f_7B892A @7b89c4)
T_JOIN = 0xd65a6753fd8fadc9    # 08d17348:T24556: N-of-M join, N = property 0xCED85689 (f_7B892A @7b89f7)
T_AND = 0x1868b8dd8cac6a0d     # 08d17348:T2819: all-of-M join (behaviour T27261)
PASS_TYPES = {0x8c92cd03bf996c11, 0x7706f79abdd1bcfc, 0xc0d84a704f177411, 0xaa9ac97de85d060f, 0x887a861353a340a9,
              0x62b83456dd233b68, 0x0a09362ee26b1d60, 0x530aa6e36f105803, 0x33112d05d5be9f82,
              0xa1726db35ac09fc1}   # f_31CF2B (0x31cf2b): always pass-through, never active
NOT_FOLLOWED = {joaat('option4'), joaat('option5')}   # ports missing from f_A07E6 (downstream walk of a cancel)

HERE = os.path.dirname(os.path.abspath(__file__))
COMP_TOKEN = {0x04d39f78: True, 0xf3c54a39: False}   # component -> holds when token contenttagid present / absent

class Graph:
    def __init__(self, a47_path):
        a = json.load(open(a47_path))
        self.root = a.get('#671d4ee2')
        self.n = {}
        self.props = a['#eab9e422']                       # 32-bit columns are right in a47.json (lead L5)
        st2 = os.path.join(os.path.dirname(a47_path), 'wf1', 'structure', 'store2.json')
        self.cprops = json.load(open(st2)) if os.path.exists(st2) else {}   # component properties, key 'i:node'
        ff = os.path.join(HERE, 'flowfacts.json')
        self.beh = {t: e['exec'] for t, e in json.load(open(ff, encoding='utf-8'))['nodeTypes'].items()} if os.path.exists(ff) else {}
        njoin = a['#eab9e422'].get('#b9d2406c', {}).get('ced85689', {})
        for k, v in a['#e492ee45'].items():
            comp = v['#e7a3009e']; comp = comp['#e7a3009e'] if isinstance(comp, dict) else comp
            ports = {int(p, 16): (l['#50c89589'], l['#d8cbfcd9']) for p, l in v['#d9000d42']['#dfa67420'].items()}
            self.n[int(k)] = dict(type=int(v['#3165b05d'], 16), ports=ports, max=v['#d9000d42']['#b5184450'],
                                  ncomp=len(comp), join_n=njoin.get(k),
                                  comps=[int(c['#3165b05d'], 16) >> 32 for c in comp if isinstance(c, dict)])
    def A(self, node, port): return self.n.get(node, {}).get('ports', {}).get(port, ((), ()))[0]
    def B(self, node, port): return self.n.get(node, {}).get('ports', {}).get(port, ((), ()))[1]
    def prop(self, name, node, group=None):
        for g, cols in self.props.items():
            if (group is None or g == group) and isinstance(cols, dict) and str(node) in cols.get(name, {}): return cols[name][str(node)]
    def cprop(self, name, i, node):
        for cols in self.cprops.values():
            v = cols.get(name, {}).get('%d:%d' % (i, node))
            if v is not None: return int(v, 16) if isinstance(v, str) else v

class Runner:
    """active: id -> [count, mask]; finished: set of ids (context+24: Dictionary<int,int>, value = the id)."""
    def __init__(self, g, active=None, finished=None, library_behaviours=True, behaviours=True, tokens=(), flags=None):
        self.g = g
        self.beh = behaviours and bool(g.beh)
        self.tokens = set(tokens); self.flags = dict(flags or {})   # ContentTags / ScriptContentPersistent bools
        self.active = collections.OrderedDict((k, list(v)) for k, v in (active or {}).items())
        self.finished = set(finished or ())
        self.linkq = collections.deque(); self.evq = collections.deque(); self.pending = collections.Counter()
        self.lib = library_behaviours
        self.log = []          # (what, node, extra) in the order things happened
        self.complete = False
    # ---- v30 PostNodeEvent (0x6e49f6): dedupe, then enqueue
    def post(self, node, port=0, kind=0, flag=0):
        new = (node, kind, port, flag)
        for ev in self.evq:
            if ev == new: return False
            if ev[0] == node and ev[1] in (0, 2): return False
        self.evq.append(new); return True
    # ---- v6 Tick (0x81b5b8) without the budget: links first, then one event, repeat
    def tick(self):
        while True:
            if self.linkq: self._propagate()
            elif self.evq:
                ev = self.evq.popleft()
                if ev[0] in self.finished: continue          # 0x81b704: events of finished nodes are dropped
                self._event(*ev)
            else: break
    # ---- f_7FF57F (0x7ff57f): one link signal = list A targets, then list B targets
    def _propagate(self):
        sig = self.linkq[0]
        node, port = sig[0], sig[1]
        la, lb = self.g.A(node, port), self.g.B(node, port)
        for t in list(la)[sig[2]:]: self._activate(t)
        for b in lb:
            if b in self.finished: continue                  # 0x7ff714
            self._cancel(b)
        self.linkq.popleft()
        if self.pending[node] <= 1: self.pending.pop(node, None)
        else: self.pending[node] -= 1
        self._check_complete()
    # ---- f_7B892A (0x7b892a): one list A target
    def _activate(self, t):
        if t in self.active: return self._reactivate(t)      # 0x7b8959
        if t in self.finished: return                        # 0x7b8984: finished nodes never come back
        n = self.g.n.get(t)
        if n is None: return                                 # 0x7b899a: unknown node id
        passthrough = mark = False
        if n['ncomp'] == 0:
            if n['type'] == T_RELAY: passthrough = True
            elif n['type'] == T_JOIN and n['join_n'] is not None and n['join_n'] <= 1: passthrough = mark = True
        if passthrough:
            self.log.append(('pass', t, None))
            self.linkq.append([t, CONTINUE, 0]); self.pending[t] += 1
            if mark and n['max'] > 1:
                self.finished.add(t); self.log.append(('finished', t, 'join'))
            return
        if n['type'] in PASS_TYPES:
            self.log.append(('pass', t, None)); self.linkq.append([t, CONTINUE, 0]); self.pending[t] += 1; return
        self.active[t] = [1, 0]; self.log.append(('activated', t, None))   # f_31CB0C: count 1, mask 0, flags 2
        self._behave(t)
    # ---- f_31CCA1 (0x31cca1)
    def _reactivate(self, t):
        a = self.active[t]
        if a[0] >= self.g.n[t]['max']: return
        a[0] += 1; self.log.append(('count', t, a[0]))
        self._behave(t)
    # ---- library behaviours T18648.v13 (0x3b084f, JOIN) and T27261.v13 (0x58fb06, AND); others unknown
    def _behave(self, t):
        if not self.lib: return
        n = self.g.n[t]
        if n['ncomp'] and not self._components_hold(t, n): return   # executor holds it (R12): stays active
        if n['type'] not in (T_JOIN, T_AND):
            return self._execute(t, n) if self.beh else None
        count, mask = self.active[t]
        if n['type'] == T_JOIN:
            if mask > 0: self.post(t, 0, 3)
            elif n['join_n'] is not None and count >= n['join_n']: self.post(t, CONTINUE, 3)
        elif n['type'] == T_AND:
            if count == n['max']: self.post(t, CONTINUE, 0)
            elif count > n['max']: self.post(t, 0, 2)
    # ---- R12: held while any component condition is unsatisfied; only token conditions can be evaluated here
    def _components_hold(self, t, n):
        if not self.beh: return False
        if OPEN_GATES: return True       # diagnosis only: every component condition taken as satisfied
        for i, c in enumerate(n['comps']):
            if c == 0x8e38e8ea:                                    # timer: h/m/s since the node started (T4933 Start)
                hms = [self.g.cprop('%08x' % joaat(x), i, t) for x in ('hours', 'minutes', 'seconds')]
                if None in hms or hms[0] * 3600 + hms[1] * 60 + hms[2] > ELAPSED: return False
                continue
            want = COMP_TOKEN.get(c)
            tok = self.g.cprop('6e4a88bf', i, t) if want is not None else None   # joaat('contenttagid')
            if want is None or tok is None or (tok in self.tokens) != want: return False
        return True
    # ---- Execute of the node's behaviour (flowfacts.json nodeTypes[*].exec, decoded from code)
    def _execute(self, t, n):
        short = '%016x' % n['type']; short = short[:8]; e = self.g.beh.get(short)
        if e is None: return
        m, ports = e['mode'], [joaat(p) for p in e['ports']]
        P = lambda name, grp=None: self.g.prop(name, t, grp)
        if short == 'fea4e5f0' and P('6e4a88bf'): self.tokens.add(P('6e4a88bf'))
        if short == '933d1311' and P('e9806307') is not None: self.flags[P('e9806307')] = bool(P('1e720953', '#08be7788'))
        if short == 'dd87b432' and P('7bf6dc5f'): self.tokens.add(P('7bf6dc5f'))
        if m == 'soon' and P('0c00c098', '#08be7788'): m = 'wait'          # the player must read / view it
        if m == 'branch':
            if short == '8bc1ed56': port = joaat('option2') if self.flags.get(P('e9806307')) else joaat('option1')
            elif short == 'cda832e2': port = joaat('option2') if P('6e4a88bf') in self.tokens else joaat('option1')
            else: port = joaat('option1'); self.log.append(('guess', t, port))   # game state not modelled
            return self.post(t, port, 0)
        if m in ('pass', 'instant', 'async', 'soon'):
            if not ports: ports = list(n['ports'])[:1] or [0]
            return self.post(t, ports[0], 0)
        for p in e['kind1']:                                       # wait types that fire ports at once, kind 1
            if short == '8ea8f71f' and not P({'unlocked': '98bab591', 'activated': 'e64e0807'}[p], '#08be7788'): continue
            self.post(t, joaat(p), 1)
    # ---- f_7B7D8D (0x7b7d8d)
    def _exit(self, node):
        self.active.pop(node, None); self.log.append(('exit', node, None))
    def _event(self, node, kind, port, flag):
        a = self.active.get(node)
        if a is None: return                                  # 0x7b7da8: node must be active
        mx = self.g.n[node]['max']
        if kind == 0: self._exit(node)
        elif kind == 1: pass                                  # flags &= ~4, stays active
        elif kind == 2 or (kind == 3 and not (a[1] > 0) and port == 0):
            if a[0] < mx: pass                                # flags |= 4, stays active
            else: self._exit(node)
        elif kind == 3:
            if a[0] < mx:
                self.active.pop(node, None)
                if node not in self.finished:
                    self.finished.add(node); self.log.append(('finished', node, 'kind3'))
            self._exit(node)
        if port == 0:
            if kind in (0, 2, 3): self._check_complete()
            return
        bit = PORT_BIT.get(port, 0)
        if (a[1] & bit) == bit: return                        # 0x7b8372: already fired (or unknown port: bit 0)
        a[1] |= bit; self.log.append(('fire', node, port))
        self.linkq.append([node, port, 0]); self.pending[node] += 1
    # ---- f_7B84EE (0x7b84ee) + T10966.v4 (0x8bfad0): list B target = cancel it and everything downstream
    def _downstream(self, node, out):
        n = self.g.n.get(node)
        if n is None: return
        for port, (la, lb) in n['ports'].items():
            if port in NOT_FOLLOWED: continue
            for t in la:
                tn = self.g.n.get(t)
                if tn is None or tn['type'] == T_JOIN: continue          # T21780: joins stop the walk
                if t in out: continue   # the game does not test this (0x8bfb4e); a graph cycle would hang it
                out[t] = None
                self._downstream(t, out)
    def _cancel(self, b):
        if self.active.pop(b, None) is not None: self.log.append(('cancel', b, 'B target')); self._check_complete()
        if b not in self.finished: self.finished.add(b); self.log.append(('finished', b, 'B target'))
        ds = collections.OrderedDict(); self._downstream(b, ds)
        for d in ds:
            fin = self.g.n[d]['type'] == T_AND or d in self.pending
            if self.active.pop(d, None) is not None: self.log.append(('cancel', d, 'downstream')); self._check_complete()
            if fin:
                if d not in self.finished: self.finished.add(d); self.log.append(('finished', d, 'downstream'))
            else: self.log.append(('removed', d, None))
    def _check_complete(self):                               # f_31CA28 (0x31ca28)
        if not self.linkq and not self.active: self.complete = True

# ------------------------------------------------------------------------------------------------ helpers
def load_save_state(sp, h='97d0c460'):
    d = json.load(open(os.path.join(sp, 'flow', h + '.json')))
    fl = None
    def find(o, k):
        if isinstance(o, dict):
            if k in o: return o[k]
            for v in o.values():
                r = find(v, k)
                if r is not None: return r
    blk = json.loads([x for x in d['blocks'] if x['hash'] == 'd9851844'][0]['text'])
    fl = find(blk, '$0xb1c573d9')
    U = lambda x: x & 0xffffffff
    active = collections.OrderedDict((U(s['$0xe30a73b2']), [s['$0xfd24cf9c'], s.get('$0x7c27f103', 0)])
                                     for s in fl['$0xaabfe8db'])
    finished = {U(s['$0xe30a73b2']) for s in fl['$0xe528edb8']}
    return active, finished

def load_save_extra(path):
    """tokens (ContentTags 8496351d) and bool flags (ScriptContentPersistent c5c89169 #7e28a2a9) of a dumped save"""
    b = {x['hash']: json.loads(x['text']) for x in json.load(open(path))['blocks']}
    tok = {int(e['$0x964561c1']['$data'][2:], 16) for e in b['8496351d']['$0x7a47cb05']['$0x8496351d']['$0x87fcfc4b']}
    cp = b['c5c89169']['$0x24d043f2']['$0xc5c89169']['$0x45a134ec']
    return tok, {int(e['$0x6098a50e']['$data'][2:], 16): e['$0xf4e53011'] for e in cp['$0x7e28a2a9']}

BEH = '--nobeh' not in sys.argv
OPEN_GATES = '--opengates' in sys.argv   # diagnosis: all component conditions satisfied (world / time / area unknown offline)
ELAPSED = float(sys.argv[sys.argv.index('--elapsed') + 1]) if '--elapsed' in sys.argv else 0.0   # seconds of play for timers

def selftest():
    C = CONTINUE; O1 = joaat('option1'); O2 = joaat('option2')
    X = 0x1111111111111111
    g = Graph.__new__(Graph); g.root = 1; g.beh = {}; g.props = {}; g.cprops = {}   # library rules only
    def N(t, ports, mx, ncomp=0, jn=None): return dict(type=t, ports=ports, max=mx, ncomp=ncomp, join_n=jn)
    g.n = {
        1: N(X, {O1: ([2, 3], [9]), O2: ([9], [2])}, 0),      # branch: option1 -> relay 2 and node 3, cancels 9
        2: N(T_RELAY, {C: ([4], [])}, 2),                     # relay, in-degree 2
        3: N(X, {C: ([5], [])}, 1),
        4: N(T_JOIN, {C: ([6], [])}, 2, jn=1),                # 1-of-2 join
        5: N(X, {C: ([4, 7], [])}, 1),
        6: N(X, {}, 1),
        7: N(T_AND, {C: ([8], [])}, 2),                       # all-of-2
        8: N(X, {}, 1),
        9: N(X, {C: ([10], [])}, 1), 10: N(X, {C: ([7], [])}, 1),
    }
    r = Runner(g, {1: [1, 0], 9: [1, 0]}, set())
    r.post(1, O1); r.tick()
    # 1 left; relay 2 passed through to join 4 (1-of-2: passes once, then finished); 6 and 3 active; 9 cancelled
    assert set(r.active) == {3, 6}, r.active
    assert r.finished == {4, 9, 7}, r.finished   # 7 = AND downstream of the cancelled 9 -> finished
    r.post(3, C); r.tick()                       # 3 -> 5
    r.post(5, C); r.tick()                       # 5 -> join 4 (finished: swallowed) and AND 7 (finished: swallowed)
    assert set(r.active) == {6}, r.active
    # same event twice in one tick is deduped; a port fires only once per activation
    r2 = Runner(g, {3: [1, 0]}, set())
    assert r2.post(3, C, 1) and not r2.post(3, C, 1)
    r2.tick(); assert set(r2.active) == {3, 5} and r2.active[3][1] == PORT_BIT[C]
    r2.post(3, C, 1); r2.tick(); assert r2.log.count(('fire', 3, C)) == 1
    # AND waits for all inputs
    r3 = Runner(g, {5: [1, 0], 10: [1, 0]}, {4})
    r3.post(5, C); r3.tick(); assert r3.active.get(7) == [1, 0]
    r3.post(10, C); r3.tick(); assert set(r3.active) == {8}, r3.active
    print('selftest ok')

def live(sp):
    g = Graph(os.path.join(sp, 'a47.json'))
    rounds = json.load(open(os.path.join(sp, 'live-rounds.json')))
    active, finished = load_save_state(sp)
    tokens, flags = load_save_extra(os.path.join(sp, 'flow', '97d0c460.json'))
    assert set(active) == set(rounds[0]['before']), 'save state != first live snapshot'
    tot = collections.Counter()
    for i, rd in enumerate(rounds):
        before, after = set(rd['before']), set(rd['after'])
        # keep our counts/masks where we have them; the game's own nodes that we did not predict get [1, 0]
        active = collections.OrderedDict((k, active.get(k, [1, 0])) for k in rd['before'])
        r = Runner(g, active, finished, behaviours=BEH, tokens=tokens, flags=flags)
        for node, port in rd['posts']: r.post(node, port, 0)
        r.tick()
        pred = set(r.active); posted = {n for n, p in rd['posts']}
        gone_o, new_o = before - after, after - before
        gone_p, new_p = before - pred, pred - before
        # nodes we activated that are not there 15-20 s later finished by themselves (behaviour): follow them
        self_done = new_p - after
        reach = set()
        def walk(n, seen):
            for port, (la, lb) in g.n[n]['ports'].items():
                for t in la:
                    if t in seen: continue
                    seen.add(t); reach.add(t)
                    if t not in after: walk(t, seen)      # transit node: left again
        for n in list(self_done) + [n for n in gone_o if n not in posted]: walk(n, set())
        reach_done = set(reach)
        # nodes we activated that stay active may fire outputs with kind 1 (e.g. 8ea8f71f: unlocked, activated)
        for n in new_p & after: walk(n, set())
        cancelled = [('%08X' % n, why) for what, n, why in r.log if what == 'cancel']
        row = dict(round=i, posts=len(rd['posts']), cancelled=cancelled,
                   posted_gone=len(posted & gone_o), posted_still_there=sorted('%08X' % n for n in posted & after),
                   new_obs=len(new_o), new_pred_direct=len(new_o & new_p),
                   new_via_selfdone=len((new_o - new_p) & reach_done),
                   new_via_kind1=len((new_o - new_p - reach_done) & reach),
                   new_unexplained=sorted('%08X' % n for n in new_o - new_p - reach),
                   pred_new_missing=sorted('%08X' % n for n in self_done),
                   gone_obs=len(gone_o), gone_pred=len(gone_o & gone_p),
                   gone_extra=sorted('%08X' % n for n in gone_o - gone_p),
                   pred_gone_but_there=sorted('%08X' % n for n in (gone_p & after)))
        print(json.dumps(row))
        tot['cancelled'] += len(cancelled)
        for k in ('posts', 'posted_gone', 'new_obs', 'new_pred_direct', 'new_via_selfdone', 'new_via_kind1', 'gone_obs', 'gone_pred'):
            tot[k] += row[k]
        tot['new_unexplained'] += len(row['new_unexplained']); tot['gone_extra'] += len(row['gone_extra'])
        tot['pred_new_missing'] += len(row['pred_new_missing']); tot['pred_gone_but_there'] += len(row['pred_gone_but_there'])
        active, finished, tokens, flags = r.active, r.finished, r.tokens, r.flags
    print('TOTAL', dict(tot))
    print('SCORE removals %d/%d, activations predicted %d/%d (observed new nodes), predicted but absent %d'
          % (tot['gone_pred'], tot['gone_obs'], tot['new_pred_direct'], tot['new_obs'], tot['pred_new_missing']))

NEWGAME = set(int(x, 16) for x in '5C26B547 51B24FAF B6927B8C 2DD677E3 9F8452C9 C65226F6 371EC5A8 7D86F455 E8DE9E83 A9634CD7 31249C66 74441433 71DF4B41'.split())

def newgame(sp):
    """one activation of the root from an empty state; compare with the 13 nodes listed after New Game (structure_sim.py)"""
    g = Graph(os.path.join(sp, 'a47.json'))
    r = Runner(g, behaviours=BEH); r._activate(g.root); r.tick()
    # the root 0F050DE2 is a 3b9bf9ea script-key poll (waits for T3960.s0(key)); the story start sets the key: its only event
    r.post(g.root, CONTINUE, 0); r.tick()
    act = set(r.active)
    print('active %d, New Game %d, both %d, only simulated %s, only observed %s' % (len(act), len(NEWGAME), len(act & NEWGAME),
          sorted('%08X' % n for n in act - NEWGAME), sorted('%08X' % n for n in NEWGAME - act)))
    print('guessed branches:', sorted('%08X' % n for w, n, x in r.log if w == 'guess'))

# the player's saves; result post = the mission content node of the later save, result 0 (completed / option1)
TRANSITIONS = [('Prologue -> Gone Fishing', 'e87d9c01', '6b214962', [0x92396B93, 0x8584206E]),   # Prologue part 2 (in progress), then int_chase
               ('Gone Fishing -> Gear Up', '6b214962', 'b22133b2', [0x941FF956]),
               ('Gear Up -> Just a Scratch', 'b22133b2', '65d0da8d', [0x1F918674]),
               ('Just a Scratch -> Lab Fees', '65d0da8d', '97d0c460', [0xAA6777D0])]

def saves(sp):
    """post only the mission result on the earlier save; score the in-progress list against the later save. Everything
    else that happened in between (player, world, other content) is NOT posted: misses are expected, extras are errors"""
    g = Graph(os.path.join(sp, 'a47.json')); tot = collections.Counter()
    for label, a, b, nodes in TRANSITIONS:
        A, FA = load_save_state(sp, a); B, FB = load_save_state(sp, b)
        tok, fl = load_save_extra(os.path.join(sp, 'flow', a + '.json'))
        r = Runner(g, A, FA, behaviours=BEH, tokens=tok, flags=fl); was = []
        for node in nodes:
            ty = '%016x' % g.n[node]['type']
            was.append(node in r.active)
            if node not in r.active: r.active[node] = [1, 0]   # NOT in progress at that point: forced (shown below)
            r.post(node, joaat('completed') if ty.startswith('35d4c724') else joaat('option1'), 0); r.tick()
        node = ' '.join('%08X' % n for n in nodes)
        P = set(r.active); a0, b0 = set(A), set(B)
        add_o, rem_o, add_p, rem_p = b0 - a0, a0 - b0, P - a0, a0 - P
        row = dict(added_right=len(add_o & add_p), added_missed=len(add_o - add_p), added_extra=len(add_p - add_o),
                   removed_right=len(rem_o & rem_p), removed_missed=len(rem_o - rem_p), removed_extra=len(rem_p - rem_o),
                   finished_added_right=len((FB - FA) & (r.finished - FA)), finished_added_obs=len(FB - FA),
                   added_right_same_count_mask=sum(1 for n in add_o & add_p if list(r.active[n]) == list(B[n])))
        print('%-28s content node(s) %s in progress when posted: %s' % (label, node, was), row)
        print('    added, missed:', ' '.join('%08X/%s' % (n, ('%016x' % g.n[n]['type'])[:8]) for n in sorted(add_o - add_p)[:24]))
        print('    added, extra :', ' '.join('%08X/%s' % (n, ('%016x' % g.n[n]['type'])[:8]) for n in sorted(add_p - add_o)[:24]))
        tot.update(row)
    print('TOTAL', dict(tot))

def post_cli(sp, specs):
    g = Graph(os.path.join(sp, 'a47.json'))
    active, finished = load_save_state(sp)
    r = Runner(g, active, finished); b = set(active); f0 = set(finished)
    for s in specs:
        p = s.split(':'); port = p[1]
        port = int(port, 16) if all(c in '0123456789abcdefABCDEF' for c in port) and len(port) == 8 else joaat(port)
        r.post(int(p[0], 16), port, int(p[2]) if len(p) > 2 else 0)
    r.tick()
    for what, node, extra in r.log:
        print('%-9s %08X %s' % (what, node, PORT_NAME.get(extra, extra) if extra is not None else ''))
    print('gone', sorted('%08X' % n for n in b - set(r.active)))
    print('new ', sorted('%08X' % n for n in set(r.active) - b))
    print('finished+', sorted('%08X' % n for n in r.finished - f0))

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'selftest'
    SP = os.environ.get('SP') or r'H:\GTA6\research-scratch'
    if cmd == 'selftest': selftest()
    elif cmd == 'live': live(sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else SP)
    elif cmd == 'newgame': newgame(sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else SP)
    elif cmd == 'saves': saves(sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else SP)
    elif cmd == 'post':
        args = sys.argv[2:]
        if args and ':' not in args[0]: SP = args.pop(0)
        post_cli(SP, args)

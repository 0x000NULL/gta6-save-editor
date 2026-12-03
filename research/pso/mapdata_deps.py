# mapdata_deps.py - story dependency graph of the GTA VI story flow (offline, stdlib only).
#
# For every content node of kind storymission / contactmission / charactermission / flowtask it computes which
# content RESULTS, condition outcomes, gates and token / flag writes are REQUIRED before the node can become active,
# and it writes the chain from a save state (default: the Lab Fees save) to a target node (default A03CE927 =
# mtl_wake "What's in the Bag?").  "Required" = removing that one event makes the target unreachable in the model.
#
#   python mapdata_deps.py <SP> all   [--out storydeps.json]        every mission node, from the root (New Game)
#   python mapdata_deps.py <SP> chain [--save 97d0c460] [--target A03CE927] [--out SP/wf1/mapdata/chain_lf.json]
#   python mapdata_deps.py <SP> sim   [--save 97d0c460] [--chain <chain json>] [--prefer option2]   replay the chain with the exact runner rules
#   python mapdata_deps.py <SP> check                                the 4 real saves against the rules
#   python mapdata_deps.py <SP> selftest
# <SP> = scratch folder (a47.json, alltext.pkl, flow/<hash>.json, wf1/branch/props.json, wf1/branch/guidinfo.json).
#
# MODEL (abstract "can it ever fire" reachability; runner rules from findings/structure.md, behaviours from branch.md):
#  - an event = (node, port).  Firing it ACTIVATES every list-A target.  List-B terminations are IGNORED here
#    (they only remove possibilities, so this model can only miss requirements, never invent them).
#  - node becomes active when the number of DISTINCT incoming list-A events that fired reaches its need:
#    1868b8dd AND-join: need = node field #b5184450 (max activations; = number of list-A inputs);
#    d65a6753 merge: need = property ced85689 (default 1); every other type: 1.  Nodes in the save's finished list
#    never activate again.  With a save state, an active join / merge starts with its saved ActivationCount.
#  - ports an active node can fire:
#    content nodes (35d4c724 5ccd7730 16a2ba4b 3a48571f b5dacfe6): any result port (player's choice);
#    587765de: none;  8bc1ed56 flag test (flag = prop e9806307): option2 if the flag can be true, option1 if it can
#    be false;  cda832e2 token test (token = prop 6e4a88bf): option2 if the token can be present, option1 if it
#    can be absent;  every other node: every port that has links (gates with components are assumed to open).
#  - token writers: content result tokens (6b2d33c9 any result, dffe57d6..6f85d81e result 1..5) when that port fires;
#    fea4e5f0 nodes (6e4a88bf) on activation; dd87b432 (7bf6dc5f) on activation = GUESS writer (see --no-dd87).
#    Flag writers: 933d1311 / 9228d3ca nodes carrying e9806307 = GUESS (they may write true or false).
#    Tokens / flags that are tested but written by NO graph node are treated as settable from outside (content
#    scripts write tokens: c7dabc96 appears in the Gear Up save with no graph writer); --strict turns that off.
#    Conditions are re-evaluated whenever a token / flag becomes available (timing ignored).
import json, os, sys, pickle, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11
    return (h + (h << 15)) & 0xffffffff


PN = {'%08x' % joaat(w): w for w in 'pass fail completed activated unlocked continue read received option1 option2 option3 option4 option5'.split()}
KN = {'%08x' % joaat(w): w for w in ('storymission contactmission charactermission flowtask activity hangout contact contactinteraction '
                                     'contacttip secret discoverable puzzle aftermath switchopportunity switchscene').split()}
MISSION_KINDS = {'storymission', 'contactmission', 'charactermission', 'flowtask'}
CONTENT = {'35d4c724', '5ccd7730', '16a2ba4b', '3a48571f', 'b5dacfe6'}
JOIN, MERGE, FLAG, TOKEN, TOKADD, HOLDER = '1868b8dd', 'd65a6753', '8bc1ed56', 'cda832e2', 'fea4e5f0', 'dd87b432'
FLAGW = {'933d1311', '9228d3ca'}
OPT1, OPT2, DONE = '%08x' % joaat('option1'), '%08x' % joaat('option2'), '%08x' % joaat('completed')
RESULT_TOK = [('dffe57d6', {OPT1, DONE}), ('d8d93120', {OPT2}), ('320f66aa', {'%08x' % joaat('option3')}),
              ('b071b9a5', {'%08x' % joaat('option4')}), ('6f85d81e', {'%08x' % joaat('option5')})]
# component types with a known meaning (findings/structure.md)
COMP = {'8e38e8ea': 'timer', '1bb642a2': 'game clock', '54beaf53': 'player in area', 'b18b520f': 'character',
        '52b05455': 'comp 52b05455', 'bfbf7648': 'comp bfbf7648'}


class G:
    def __init__(self, sp, dd87=True, strict=False):
        self.sp = sp
        A = json.load(open(os.path.join(sp, 'a47.json')))
        N = A['#e492ee45']; self.root = int(A['#671d4ee2'])
        self.ids = sorted(int(k) for k in N)
        self.T = {int(k): v['#3165b05d'][:8] for k, v in N.items()}
        self.maxact = {int(k): v['#d9000d42']['#b5184450'] for k, v in N.items()}
        self.comps = {int(k): [c['#3165b05d'][:8] for c in v['#e7a3009e']['#e7a3009e']] for k, v in N.items()}
        self.out = {}                                    # node -> {port: (listA, listB)}
        self.inc = collections.defaultdict(set)          # node -> {(src, port)}
        for k, v in N.items():
            o = self.out[int(k)] = {}
            for p, l in v['#d9000d42']['#dfa67420'].items():
                o[p] = ([int(t) for t in l['#50c89589']], [int(t) for t in l['#d8cbfcd9']])
                for t in l['#50c89589']: self.inc[int(t)].add((int(k), p))
        P = json.load(open(os.path.join(sp, 'wf1', 'branch', 'props.json')))['node']
        self.P = collections.defaultdict(dict)
        for cols in P.values():
            for prop, per in cols.items():
                for node, val in per.items(): self.P[int(node)][prop] = val
        gi = json.load(open(os.path.join(sp, 'wf1', 'branch', 'guidinfo.json')))
        self.content = {int(k): (v[0], KN.get(v[1], v[1])) for k, v in gi.items() if v}   # node -> (name hash, kind); None = GUID not in zdatb
        self.TX = pickle.load(open(os.path.join(sp, 'alltext.pkl'), 'rb'))[0]
        mt = os.path.join(HERE, '..', '..', 'missiontext.json')
        self.MT = json.load(open(mt, encoding='utf-8')) if os.path.exists(mt) else {}
        self.need = {}
        for x, t in self.T.items():
            n = len(self.inc[x])
            if t == JOIN: self.need[x] = max(1, min(n, self.maxact[x]))
            elif t == MERGE: self.need[x] = max(1, min(n, self.P[x].get('ced85689', 1)))
            else: self.need[x] = 1
        # token / flag writers
        self.tok_on_act = {}                              # node -> token added when it activates
        for x, t in self.T.items():
            if t == TOKADD and self.P[x].get('6e4a88bf'): self.tok_on_act[x] = self.P[x]['6e4a88bf']
            if dd87 and t == HOLDER and self.P[x].get('7bf6dc5f'): self.tok_on_act[x] = self.P[x]['7bf6dc5f']
        self.flag_on_act = {x: self.P[x]['e9806307'] for x, t in self.T.items() if t in FLAGW and self.P[x].get('e9806307')}
        # tokens / flags tested in the graph but written by no graph node: set from outside the flow (content scripts;
        # proven for token c7dabc96, see findings/mapdata.md).  Treated as 'may be set' unless strict.
        written = set(self.tok_on_act.values())
        for x, t in self.T.items():
            if t in CONTENT:
                for prop, _ in RESULT_TOK + [('6b2d33c9', None)]:
                    if self.P[x].get(prop): written.add(self.P[x][prop])
        self.ext_tokens = set() if strict else {self.P[x].get('6e4a88bf') for x, t in self.T.items() if t == TOKEN} - written
        self.ext_flags = set() if strict else {self.P[x].get('e9806307') for x, t in self.T.items() if t == FLAG} - set(self.flag_on_act.values())
        self.tok_on_port = collections.defaultdict(set)   # (node, port) -> tokens
        for x, t in self.T.items():
            if t not in CONTENT: continue
            for p in self.out[x]:
                if self.P[x].get('6b2d33c9'): self.tok_on_port[(x, p)].add(self.P[x]['6b2d33c9'])
                for prop, ports in RESULT_TOK:
                    if p in ports and self.P[x].get(prop): self.tok_on_port[(x, p)].add(self.P[x][prop])

    # ---------- naming
    def name(self, h):
        m = self.MT.get(h)
        if m: return '%s "%s"' % (m[0], m[1])
        t = self.TX.get(int(h, 16))
        return '"%s"' % t.replace('\n', ' ')[:60] if t else h
    def desc(self, x):
        c = self.content.get(x)
        if c: return '%08X %s:%s' % (x, c[1], self.name(c[0]))
        t = self.T[x]; extra = ''
        if t == FLAG: extra = ' flag ' + str(self.P[x].get('e9806307'))
        elif t == TOKEN: extra = ' token ' + str(self.P[x].get('6e4a88bf'))
        if self.comps[x]: extra += ' [' + ', '.join(COMP.get(c, c) for c in self.comps[x]) + ']'
        return '%08X %s%s' % (x, t, extra)
    def mission_nodes(self):
        return sorted(x for x, (h, k) in self.content.items() if k in MISSION_KINDS and self.T[x] in CONTENT)

    # ---------- abstract reachability
    def start_root(self):
        return dict(active={self.root: 1}, finished=set(), tokens=set(), flags={})
    def start_save(self, h):
        d = json.load(open(os.path.join(self.sp, 'flow', h + '.json'), encoding='utf-8', errors='replace'))
        B = {b['hash']: json.loads(b['text']) for b in d['blocks'] if b.get('hash') in ('c5c89169', '8496351d', 'd9851844')}
        def find(o, k):
            if isinstance(o, dict):
                if k in o: return o[k]
                for v in o.values():
                    r = find(v, k)
                    if r is not None: return r
        fl = find(B['d9851844'], '$0xb1c573d9'); U = lambda v: v & 0xffffffff
        return dict(active={U(s['$0xe30a73b2']): s['$0xfd24cf9c'] for s in fl['$0xaabfe8db']},
                    finished={U(s['$0xe30a73b2']) for s in fl['$0xe528edb8']},
                    flags={e['$0x6098a50e']['$data'][2:]: bool(e['$0xf4e53011']) for e in find(B['c5c89169'], '$0x7e28a2a9')},
                    tokens={e['$0x964561c1']['$data'][2:] for e in find(B['8496351d'], '$0x87fcfc4b')})

    def reach(self, st, block=frozenset(), block_nodes=frozenset(), want=None):
        """returns (active-ever set, fired events dict event->wave, tokens, flags-possible).  `want`: stop early when reached."""
        act = {}; fired = {}; arr = collections.defaultdict(set)
        tokens = set(st['tokens']); ftrue = {f for f, v in st['flags'].items() if v}; fset = set()   # flags a writer touched
        pend = []                                       # condition nodes waiting for a token / flag
        q = collections.deque()
        def activate(x, w):
            if x in act or x in st['finished']: return
            act[x] = w
            if x in self.tok_on_act: tokens.add(self.tok_on_act[x]); recheck()
            if x in self.flag_on_act: fset.add(self.flag_on_act[x]); recheck()
            q.append(x)
        def recheck():
            for x in pend: q.append(x)
            pend.clear()
        def ports(x):
            t = self.T[x]
            if x in block_nodes: return []
            if t == FLAG:
                f = self.P[x].get('e9806307'); r = []
                if f not in ftrue or f in fset or f in self.ext_flags: r.append(OPT1)
                if f in ftrue or f in fset or f in self.ext_flags: r.append(OPT2)
                return r
            if t == TOKEN:
                k = self.P[x].get('6e4a88bf'); r = [OPT1]
                if k in tokens or k in self.ext_tokens: r.append(OPT2)
                return r
            return list(self.out[x])
        for x, c in st['active'].items():
            act[x] = 0; q.append(x)
            for i in range(c): arr[x].add(('save', i))
        while q:
            x = q.popleft(); w = act[x]
            ps = ports(x)
            if self.T[x] == TOKEN and OPT2 not in ps or self.T[x] == FLAG and len(ps) < 2: pend.append(x)
            if self.T[x] == JOIN or self.T[x] == MERGE:
                if len(arr[x]) < self.need[x]: continue      # waits for more inputs (re-queued by fire)
            for p in ps:
                e = (x, p)
                if e in fired or e in block: continue
                fired[e] = w
                tk = self.tok_on_port.get(e)
                if tk and not tk <= tokens: tokens |= tk; recheck()
                for t in self.out[x].get(p, ((), ()))[0]:
                    arr[t].add(e)
                    if len(arr[t]) >= self.need[t]:
                        if t not in act: activate(t, w + 1)
                        elif self.T[t] in (JOIN, MERGE): q.append(t)
                    if want is not None and t == want and t in act: return act, fired, tokens, fset
        return act, fired, tokens, fset

    def ancestors(self, x):
        seen = {x}; st = [x]
        while st:
            y = st.pop()
            for s, p in self.inc[y]:
                if s not in seen: seen.add(s); st.append(s)
        return seen

    # ---------- requirements
    def groups(self):
        """content title -> content nodes (variants of one mission, e.g. two 'Coming Home' nodes, are one group)"""
        gr = collections.defaultdict(list)
        for x, (h, k) in self.content.items():
            if self.T[x] in CONTENT: gr[self.name(h)].append(x)
        return gr

    def hit(self, act, target):
        return any(t in act for t in target)

    def req_groups(self, st, target, cand):
        """content groups (from cand) that must produce a result before any node of `target` activates, with the
        result ports that are individually required ([] = any result)"""
        out = {}
        for name, nodes in cand.items():
            if set(nodes) & set(target): continue
            if self.hit(self.reach(st, block_nodes=set(nodes))[0], target): continue
            ports = sorted({p for x in nodes for p in self.out[x]})
            out[name] = [PN.get(p, p) for p in ports if not self.hit(self.reach(st, block={(x, p) for x in nodes})[0], target)]
        return out

    def req_events(self, st, target, fired, kinds=None):
        """non-content events whose single removal makes every node of `target` unreachable"""
        anc = set()
        for t in target: anc |= self.ancestors(t)
        cand = [e for e in fired if e[0] in anc and self.T[e[0]] not in CONTENT and (kinds is None or kinds(e[0]))]
        return [e for e in cand if not self.hit(self.reach(st, block={e})[0], target)]


def ev_name(g, e): return '%s:%s' % (g.desc(e[0]), PN.get(e[1], e[1]))


def ev_kind(g, x, st=None):
    t = g.T[x]
    return 'flag' if t == FLAG else 'token' if t == TOKEN else 'join' if t == JOIN else 'merge' if t == MERGE else \
           'activity' if t == '23bc0e20' else 'gate' if g.comps[x] else 'waiting' if st and x in st['active'] else 'other'


def interesting(g):
    """non-content events worth listing: conditions, gates, activity results, and waiting node types"""
    return lambda x: g.T[x] in (FLAG, TOKEN, '23bc0e20') or bool(g.comps[x]) or g.T[x] in WAITING


# node types seen waiting in saves / live lists (structure_sim.WAIT) minus content / condition types
WAITING = set('dc632779 dd87b432 8ea8f71f 31108767 b72f3453 e3f0759d 86ea4bc7 a4a8db73 72d5b19e cb62622b cb534cdb 5b5fb344 '
              'b891afdc e49121b9 35a6102b 5a8957fa 3d9916a2 f05743e8 9e78a805 49269997 40836152 2f5a98ef'.split())


def cmd_all(g, out):
    st = g.start_root(); act, fired, _, _ = g.reach(st)
    gr = g.groups()
    live = {n: [x for x in nodes if x in act] for n, nodes in gr.items()}
    live = {n: v for n, v in live.items() if v}
    # one reach per blocked group / group port / interesting event, reused for every mission node
    base = set(act); lost = lambda r: base - set(r[0])               # store only what a block removes (memory)
    gblock = {n: lost(g.reach(st, block_nodes=set(v))) for n, v in live.items()}
    pblock = {}
    for n, v in live.items():
        for p in sorted({p for x in v for p in g.out[x]}):
            pblock[(n, p)] = lost(g.reach(st, block={(x, p) for x in v}))
    isint = interesting(g)
    cand = [e for e in fired if g.T[e[0]] not in CONTENT and isint(e[0])]
    eblock = {e: lost(g.reach(st, block={e})) for e in cand}
    res = {}
    mgroups = {n for n, v in live.items() if any(g.content[x][1] in MISSION_KINDS for x in v)}
    for x in g.mission_nodes():
        c = g.content[x]; me = g.name(c[0])
        r = dict(content='%s:%s' % (c[1], c[0]), name=me, type=g.T[x], reachable_from_new_game=x in act)
        if x in act:
            rq = sorted(n for n in live if n != me and x in gblock[n])
            r['required_content'] = {n: [PN.get(p, p) for (m, p) in pblock if m == n and x in pblock[(m, p)]] or ['any result']
                                     for n in rq}
            # direct = required missions not already required by another required mission
            rqm = [n for n in rq if n in mgroups]
            sub = {n: {m for m in live if m != n and all(y in gblock[m] for y in live[n])} for n in rqm}
            r['direct_mission_requirements'] = [n for n in rqm if not any(n in sub[o] for o in rqm if o != n)]
            req = [e for e in cand if x in eblock[e]]
            r['required_conditions'] = [ev_name(g, e) for e in req if g.T[e[0]] in (FLAG, TOKEN)]
            r['required_gates_and_waits'] = [ev_name(g, e) for e in req if g.T[e[0]] not in (FLAG, TOKEN)]
        res['%08X' % x] = r
    doc = dict(_about='mission content node -> what must happen before it can become active, from New Game (mapdata_deps.py all; '
                      'model in its header and findings/mapdata.md). required_content: content title -> result ports that are '
                      'required (any result = the node must end, the port does not matter); variants with the same title are one '
                      'group. required_conditions / required_gates_and_waits: single events (node:port) without which the node '
                      'cannot activate. Abstract model: list-B terminations and timing ignored, gates assumed to open.',
               nodes=res)
    json.dump(doc, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('wrote', out, len(res), 'mission nodes;', sum(1 for r in res.values() if r['reachable_from_new_game']), 'reachable;',
          len(live), 'content groups,', len(cand), 'condition / gate events tested')


def chain_doc(g, st, target, h=None):
    """the chain document for state `st` (start_save / start_root shape), or None when the target is unreachable"""
    act, fired, _, _ = g.reach(st)
    if target not in act: return None
    gr = g.groups(); anc = g.ancestors(target)
    cand = {n: [x for x in v if x in act and x in anc] for n, v in gr.items()}
    cand = {n: v for n, v in cand.items() if v}
    req = g.req_groups(st, [target], cand)                            # content title -> required ports
    # per required group: what it needs itself (to order them and to place the gates between them)
    isint = interesting(g)
    allev = g.req_events(st, [target], fired, isint)
    info = {}
    for n in req:
        nodes = [x for x in cand[n]]
        sub = {m: v for m, v in cand.items() if m in req and m != n}
        info[n] = dict(nodes=nodes, needs=sorted(g.req_groups(st, nodes, sub)),
                       events=set(g.req_events(st, nodes, fired, isint)))
    order = sorted(req, key=lambda n: (len(info[n]['needs']), min(fired.get((x, p), 999) for x in info[n]['nodes'] for p in g.out[x])))
    steps = []; placed = set()
    for n in order:
        direct = [m for m in info[n]['needs'] if not any(m in info[o]['needs'] for o in info[n]['needs'])]
        evs = sorted(info[n]['events'] - placed, key=lambda e: fired[e]); placed |= info[n]['events']
        steps.append(dict(content=n, nodes=[g.desc(x) for x in info[n]['nodes']],
                          active_in_save=[('%08X' % x) for x in info[n]['nodes'] if x in st['active']],
                          required_result=req[n] or ['any result'], after=direct,
                          gates_before=[dict(event=ev_name(g, e), kind=ev_kind(g, e[0], st)) for e in evs]))
    last = sorted(set(allev) - placed, key=lambda e: fired[e])
    steps.append(dict(content='TARGET ' + g.desc(target), gates_before=[dict(event=ev_name(g, e), kind=ev_kind(g, e[0], st)) for e in last]))
    tok = [dict(event=ev_name(g, e), token=g.P[e[0]].get('6e4a88bf'), present_in_save=g.P[e[0]].get('6e4a88bf') in st['tokens'])
           for e in allev if g.T[e[0]] == TOKEN]
    flg = [dict(event=ev_name(g, e), flag=g.P[e[0]].get('e9806307'), value_in_save=st['flags'].get(g.P[e[0]].get('e9806307')))
           for e in allev if g.T[e[0]] == FLAG]
    return dict(save=h, target=g.desc(target), steps=steps, required_tokens=tok, required_flags=flg)


def cmd_chain(g, h, target, out):
    doc = chain_doc(g, g.start_save(h), target, h)
    if doc is None: print('target %08X not reachable from save %s' % (target, h)); return
    json.dump(doc, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    steps, tok, flg = doc['steps'], doc['required_tokens'], doc['required_flags']
    req = steps[:-1]
    print('save %s -> %s: %d content groups required; wrote %s' % (h, g.desc(target), len(req), out))
    for s in steps:
        print('%s  %s  after: %s' % (s['content'], s.get('required_result', ''), s.get('after', '')))
        for e in s['gates_before']:
            if e['kind'] not in ('join', 'merge', 'other'): print('      gate %-8s %s' % (e['kind'], e['event']))
    print('tokens:', tok); print('flags:', flg)


def cmd_check(g):
    """for each consecutive pair of real saves: (1) with only the content nodes that LEFT the active list allowed to
    finish (every content node still waiting in the later save blocked), every node newly active in the later save
    must be reachable; (2) every content group the rules call required for a newly active mission node must be one
    that finished between the two saves (or before)."""
    real = [('6b214962', 'Gone Fishing'), ('b22133b2', 'Gear Up'), ('65d0da8d', 'Just a Scratch'), ('97d0c460', 'Lab Fees')]
    S = {h: g.start_save(h) for h, _ in real}
    gr = g.groups(); bad = 0
    for (h1, n1), (h2, n2) in zip(real, real[1:]):
        a, b = S[h1], S[h2]
        left = [x for x in a['active'] if x not in b['active']]
        done = [x for x in left if g.T[x] in CONTENT]
        stay = {x for x in a['active'] if x in b['active'] and g.T[x] in CONTENT}
        act, fired, tok, _ = g.reach(a, block_nodes=stay)
        new = [x for x in b['active'] if x not in a['active']]
        part = lambda x: g.T[x] in (JOIN, MERGE) and any(e in fired for e in g.inc[x])   # a join is listed once one input came
        miss = [x for x in new if x not in act and not part(x)]
        print('%s -> %s: content finished in between: %s' % (n1, n2, [g.desc(x) for x in done]))
        print('   %d nodes newly active; %d of them NOT reachable with only those results: %s' %
              (len(new), len(miss), [g.desc(x) for x in miss]))
        bad += len(miss)
        newtok = b['tokens'] - a['tokens']
        print('   tokens new in the later save %s; written by events the rules allow: %s' % (sorted(newtok), sorted(newtok & tok)))
        full = g.reach(a)
        for x in new:
            if x in g.content and g.content[x][1] in MISSION_KINDS:
                cand = {n: [y for y in v if y in full[0]] for n, v in gr.items()}
                cand = {n: v for n, v in cand.items() if v}
                rq = g.req_groups(a, [x], cand)
                okk = all(any(y in done or y not in a['active'] for y in cand[n]) for n in rq)
                print('   new mission node %s: required from the earlier state %s -> %s' %
                      (g.desc(x), rq or 'nothing', 'CONSISTENT' if okk else 'DISAGREES'))
                bad += not okk
    print('%d disagreements' % bad)


def cmd_sim(g, h, target, chain_path, prefer=None):
    """Concrete replay with the runner rules of structure_sim.py (list-B terminations, finished list, joins, merges)
    from save h: the player completes ONLY the content nodes of the chain (result option1 / completed), condition
    nodes decide at once from the tokens / flags (save + tokens written on the way; tokens set from outside stay
    ABSENT), and every other waiting node with links posts its first port among continue / received / read / pass /
    completed (= the world 'happens': timers run out, the player walks into areas, messages arrive).  Prints the order in
    which chain content activates and whether the target activates."""
    os.environ.setdefault('SP', g.sp)
    import structure_sim as S
    chain = json.load(open(chain_path, encoding='utf-8'))
    want = {int(n.split()[0], 16) for s in chain['steps'] for n in s.get('nodes') or []}
    st = g.start_save(h)
    tokens = set(st['tokens']); flags = {f for f, v in st['flags'].items() if v}
    sim = S.Sim()
    sim.active = {str(x): c for x, c in st['active'].items()}; sim.finished = {str(x) for x in st['finished']}
    base_activate = sim.activate
    def activate(n):
        x = int(n); t = g.T[x]
        if t in (FLAG, TOKEN) and n not in sim.finished and n not in sim.active:
            if t == FLAG: yes = g.P[x].get('e9806307') in flags
            else: yes = g.P[x].get('6e4a88bf') in tokens
            sim.fire(n, OPT2 if yes else OPT1); return
        was = n in sim.active
        base_activate(n)
        if not was and n in sim.active or t == TOKADD:
            if x in g.tok_on_act: tokens.add(g.tok_on_act[x])
    sim.activate = activate
    PREF = [PN_INV[w] for w in ('continue', 'received', 'read', 'pass', 'completed')]
    order = []; seen = set(st['active'])
    for rnd in range(400):
        if str(target) in sim.active: break
        moved = False
        for n in list(sim.active):
            if n not in sim.active: continue
            x = int(n); t = g.T[x]; outs = [p for p, (la, lb) in g.out[x].items() if la or lb]
            if t in CONTENT:
                if x not in want: continue
                p = prefer if prefer in outs else OPT1 if OPT1 in outs else DONE if DONE in outs else (outs[:1] or [None])[0]
                if p is None: continue
                tokens.update(g.tok_on_port.get((x, p), ())); order.append((rnd, g.desc(x), PN.get(p, p)))
                sim.post(n, p); moved = True
            elif t in (JOIN, MERGE): continue
            else:
                p = next((q for q in PREF if q in outs), None)
                if p is None: continue
                sim.post(n, p); moved = True
        for n in sim.active:
            x = int(n)
            if x in want and x not in seen: seen.add(x); order.append((rnd, 'ACTIVE ' + g.desc(x), ''))
        if not moved: break
    ok = str(target) in sim.active
    for r in order: print('  round %3d  %s %s' % r)
    print('target %s %s after %d rounds; %d nodes active; tokens written on the way: %d' %
          (g.desc(target), 'ACTIVE' if ok else 'NOT REACHED', rnd, len(sim.active), len(tokens - set(st['tokens']))))
    missing = [s['content'] for s in chain['steps'] if s.get('nodes') and not any(
               any(o[1] == 'ACTIVE ' + n or o[1] == n for o in order) for n in s['nodes'])]
    if missing: print('chain content that never activated:', missing)
    return ok


PN_INV = {v: k for k, v in PN.items()}


def selftest(g):
    st = g.start_root(); act, fired, _, _ = g.reach(st)
    assert g.root in act and len(act) > 10000, len(act)
    st2 = g.start_save('97d0c460'); assert len(st2['active']) == 239, len(st2['active'])
    # Lab Fees content node AA6777D0 is required (any result) before Feng Shui? only check it is reachable from root
    assert 0xA03CE927 in act
    print('selftest ok: %d of %d nodes reachable from the root' % (len(act), len(g.T)))


if __name__ == '__main__':
    sp, cmd = sys.argv[1], sys.argv[2]; a = sys.argv[3:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    g = G(sp, dd87='--no-dd87' not in a, strict='--strict' in a)
    if cmd == 'all': cmd_all(g, opt('--out', os.path.join(HERE, 'storydeps.json')))
    elif cmd == 'chain': cmd_chain(g, opt('--save', '97d0c460'), int(opt('--target', 'A03CE927'), 16),
                                   opt('--out', os.path.join(sp, 'wf1', 'mapdata', 'chain_lf.json')))
    elif cmd == 'check': cmd_check(g)
    elif cmd == 'sim': cmd_sim(g, opt('--save', '97d0c460'), int(opt('--target', 'A03CE927'), 16),
                               opt('--chain', os.path.join(sp, 'wf1', 'mapdata', 'chain_lf.json')),
                               PN_INV.get(opt('--prefer', ''), None))
    elif cmd == 'selftest': selftest(g)

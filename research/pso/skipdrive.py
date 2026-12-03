# skipdrive.py - Route R driver: move the live story flow to a target content node (default A03CE927 = mtl_wake
# "What's in the Bag?") through ViceHook's console, one observable step at a time, checking every step against
# runner_sim. The content results the target needs come from mapdata_deps (chain_doc, the 17 steps of FLOW.md
# 'Story chain' from the Lab Fees save); what an active node waits for comes from flowfacts.json nodeTypes[t].exec.
# The 17 steps are only partially ordered: passes follow chain_doc's order (= routes.json P), which differs from
# FLOW.md's text for independent pairs (Feng Shui / Island Dreams, Day Release / Building a Life).
#
#   python skipdrive.py plan  <SP/flow/HASH.json | ids.txt | console log copy> [--target HEX] [--grace S] [--passes N]
#       the whole predicted sequence, played against runner_sim with a lazy world (nothing fires by itself)
#   python skipdrive.py step  <ViceConsole.log> <state.json> [--run <ViceConsole.run>] [--save HASH] [--accept]
#                       [--target HEX] [--grace S] [--passes N]
#       reads the newest 'flow active' + 'flow finished' blocks, checks them against the expectation stored at the
#       previous step, prints the next console lines (and writes them to --run only when given). First line of the
#       output is the status: STATUS act | wait | done | stop. Calling it again without a new listing changes nothing.
#       --save: dump whose tokens / flags / activation counts seed the first step (default 97d0c460 = Lab Fees).
#       --accept: after a STATUS stop, take the observed state as the new baseline and go on; an action the listing
#       shows had no effect (its node still active) is planned again.
#       Live, expect several stops per run: against a second runner implementation (structure_sim) every stop came
#       from the two models disagreeing (holders 9e78a805 / joins ended, b5dacfe6 fired at once, flag tests), not
#       from a wrong action. Triage: a listed node of a type with components or a restricted mode -> simulator gap,
#       --accept; a chain content node left / appeared unexpectedly or 'answered on another port' -> look first.
#       Every stop is kept in state.json 'stops' for review after the run.
#       At done / stop the run file is replaced by a '#' note: VH reruns ViceConsole.run on every start
#       (console.cpp g_runStamp starts at zero), which would otherwise repeat the last pass / post.
#   python skipdrive.py selftest
# SP (scratch folder with a47.json, flow/, wf1/) = env SP or the default below. stdlib only; run python with -I.
import json, os, re, sys, time, hashlib, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import runner_sim as RS
import mapdata_deps as MD

SP = os.environ.get('SP') or r'H:\GTA6\research-scratch'
TARGET = 0xA03CE927          # mtl_wake content node (FLOW.md 'Story chain', findings/ch2entry.md)
DEFAULT_SAVE = '97d0c460'    # the Lab Fees save dump (SP/flow/index.txt)
GRACE_S = 20                 # time the game gets to fire a world-dependent node by itself before it is pushed
SETTLE_MS = 5000             # pause before listing again: a post applies on the runner's next tick, texts take 1.2 s
LIST_MAX = 5000              # 'flow active N': VH lists 300 by default, a chapter-2 state has more (routes.json P: ~321)
# chapter 1 -> 2 fan-out (findings/ch2entry.md section 3): token writers that 553AED00 completed starts / ends
FANOUT_START = [0x5976C7C5, 0x14E8343C, 0x5FAD5E83, 0x4AEDFD61, 0xE3445B35]   # fea4e5f0 x3, dd87b432 x2: token added
FANOUT_END = [0x8659041E, 0xFD99277F]   # dd87b432 holders ended by 17089703 list B: token removed (one observed case)
COMPLETION_FILTER = os.path.join('wf1', 'ch2entry', 'completion_filter.json')   # T3985.v5 whitelist, 132 ids (R15)
PORT = {n: RS.joaat(n) for n in ['continue', 'received', 'read', 'pass', 'completed', 'option1', 'option2', 'option3',
                                  'option4', 'option5', 'unlocked', 'activated', 'fail']}
PREF = list(PORT.values())   # the port a pushed world node gets when several lead on (order of mapdata_deps cmd_sim)
WORLD_MODES = {'wait', 'soon', 'async'}   # exec modes that wait on time, delivery, a call or a reply (R14)

_G = {}
def graphs(sp=SP):
    if sp not in _G:
        _G[sp] = (MD.G(sp), RS.Graph(os.path.join(sp, 'a47.json')))
    return _G[sp]

# ------------------------------------------------------------------------------------------------ node classes
def mode(md, rg, x): return rg.beh.get(md.T.get(x), {}).get('mode')

def world(md, rg, x):
    """waits on something only the game world gives (components, time, delivery, a call, a reply): may move by itself"""
    t = md.T.get(x)
    if t is None or t in MD.CONTENT or t in (MD.JOIN, MD.MERGE) or mode(md, rg, x) == 'hold': return False
    return bool(md.comps[x]) or mode(md, rg, x) in WORLD_MODES

def kind_label(md, x):
    t = md.T.get(x, '?')
    return t + ('[' + ','.join(MD.COMP.get(c, c) for c in md.comps[x]) + ']' if md.comps.get(x) else '')

def result_port(md, x, code):
    """R10: code 0 -> completed on 35d4c724, else option(code+1)"""
    return PORT['completed'] if md.T[x] == '35d4c724' and code == 0 else RS.joaat('option%d' % (code + 1))

# ------------------------------------------------------------------------------------------------ chain
def chain_steps(md, st, target):
    doc = MD.chain_doc(md, st, target)
    if doc is None: return None
    out = []
    for s in doc['steps'][:-1]:
        r = s['required_result'][0]
        code = 0 if r in ('any result', 'completed') else int(r[len('option'):]) - 1
        out.append(dict(name=s['content'], nodes=[int(n.split()[0], 16) for n in s['nodes']], code=code))
    return out

def on_path(md, seeds, finished):
    """nodes upstream of `seeds` over list A; finished nodes never activate again; content nodes are not walked
    through (a content result is a chain step of its own, never a side effect)"""
    anc = set(); stack = list(seeds)
    while stack:
        y = stack.pop()
        for s, p in md.inc[y]:
            if s in anc or s in finished: continue
            anc.add(s)
            if md.T[s] not in MD.CONTENT: stack.append(s)
    return anc

def path_port(md, x, toward, avoid):
    """the output port of x that leads into `toward`; ports whose list B would end an `avoid` node come last"""
    ok = [(int(p, 16), lb) for p, (la, lb) in md.out[x].items() if set(la) & toward]
    if not ok: return None
    rank = lambda pl: (bool(set(pl[1]) & avoid), PREF.index(pl[0]) if pl[0] in PREF else len(PREF))
    return min(ok, key=rank)[0]

# ------------------------------------------------------------------------------------------------ planning
def plan(md, rg, S, active, finished, now):
    """S = driver state. Returns (actions, waiting, stalled-reason). action = (line, node, why)."""
    target = S['target']; passed = {int(k, 16) for k in S['passed']}; acted = set(S['acted'])
    pending = [s for s in S['chain'] if not set(s['nodes']) & passed]
    actions, waiting = [], []
    for s in pending:
        if all(x in finished for x in s['nodes']):
            return [], [], 'chain step %s can no longer happen: %s all finished (terminated)' % (
                s['name'], ' '.join('%08X' % x for x in s['nodes']))
    for i, s in enumerate(S['chain']):
        if s in pending and sum(1 for a in actions if a[0].startswith('flow pass')) < S['passes']:
            x = next((x for x in s['nodes'] if x in active and x not in acted), None)
            if x is not None:
                actions.append(('flow pass 0x%08X %d' % (x, s['code']), x, 'chain %d/%d %s' % (i + 1, len(S['chain']), s['name'])))
    seeds = {target} | {x for s in pending for x in s['nodes']}
    anc = on_path(md, seeds, finished); toward = anc | seeds
    for x in sorted(active):
        if x not in anc or x in acted or not world(md, rg, x): continue
        p = path_port(md, x, toward, seeds)
        if p is None: continue
        seen = S['first_seen'].setdefault('%08X' % x, now)
        if now - seen >= S['grace']:
            actions.append(('flow post 0x%08X 0x%08X' % (x, p), x, '%s waited %d s' % (kind_label(md, x), now - seen)))
        else: waiting.append((x, now - seen))
    stalled = None
    if not actions and not waiting:
        nxt = pending[0] if pending else None
        stuck = sorted(x for x in active if x in anc)
        stalled = 'nothing to do: next chain step %s (%s) not active; active on the path: %s' % (
            nxt['name'] if nxt else 'TARGET', ' '.join('%08X' % x for x in (nxt['nodes'] if nxt else [target])),
            ', '.join('%08X %s' % (x, kind_label(md, x)) for x in stuck[:20]) or 'none')
    return actions, waiting, stalled

# ------------------------------------------------------------------------------------------------ the console as the simulator sees it
def apply_line(r, md, line):
    """one console line on runner_sim; returns VH's reply text (None for lines that are not flow actions)"""
    t = line.split()
    if len(t) < 4 or t[0] != 'flow' or t[1] not in ('pass', 'post'): return None
    node = int(t[2], 16)
    if node not in r.active: return 'node 0x%X is not active: the runner would ignore it' % node
    if t[1] == 'pass':
        port = result_port(md, node, int(t[3], 0))
        r.tokens |= {int(k, 16) for k in md.tok_on_port.get((node, '%08x' % port), ())}   # R10 result tokens
        r.post(node, port, 0)
    else:
        r.post(node, int(t[3], 16), int(t[4], 0) if len(t) > 4 else 0)
    return 'posted'

def predict(rg, md, active, finished, S, lines):
    r = RS.Runner(rg, collections.OrderedDict((x, list(S['counts'].get('%08X' % x, [1, 0]))) for x in sorted(active)),
                  finished, tokens={int(k, 16) for k in S['tokens']}, flags={int(k, 16): v for k, v in S['flags'].items()})
    for l in lines: apply_line(r, md, l)
    r.tick()
    return r

# ------------------------------------------------------------------------------------------------ console log
STAMP = re.compile(r'^\[[^\]]*\] ?')
IDS = re.compile(r'^(?:[0-9A-F]{8} ?)+$')

def read_log(path):
    """newest complete 'flow active' listing and the 'flow finished' listing after it:
    (active set, finished set, offset of the active echo, listing text hash, console lines since a given offset)"""
    data = open(path, 'rb').read().decode('utf-8', 'replace')
    lines, off = [], 0
    for raw in data.splitlines(keepends=True):
        lines.append((off, STAMP.sub('', raw.rstrip('\r\n')))); off += len(raw.encode('utf-8', 'replace'))
    def block(i, word):
        n, ids = None, []
        for _, l in lines[i + 1:]:
            if l.startswith('> '): break
            m = re.search(r'\b%s nodes (\d+)' % word, l)
            if m and n is None: n = int(m.group(1))
            elif IDS.match(l.strip()): ids += [int(x, 16) for x in l.split()]
        return (set(ids), len(ids)) if n is not None and n == len(ids) else (None, len(ids))
    ia = [i for i, (_, l) in enumerate(lines) if l.startswith('> flow active')]
    for i in reversed(ia):
        act, _ = block(i, 'active')
        jf = next((j for j in range(i + 1, len(lines)) if lines[j][1].startswith('> flow finished')), None)
        if act is None or jf is None: continue
        fin, _ = block(jf, 'finished')
        if fin is None: continue
        key = hashlib.sha1(('%d|' % lines[i][0] + ' '.join(sorted('%08X' % x for x in act)) + '|' +
                            ' '.join(sorted('%08X' % x for x in fin))).encode()).hexdigest()[:16]
        return act, fin, lines[i][0], key, lines
    return None, None, None, None, lines

def console_replies(lines, since):
    """(node -> reply lines) for the flow pass / post echoes logged after byte offset `since`"""
    out, cur = {}, None
    for off, l in lines:
        if off < since: continue
        m = re.match(r'> flow (?:pass|post) (0x[0-9A-Fa-f]+)', l)
        if m: cur = int(m.group(1), 16); out[cur] = []; continue
        if l.startswith('> '): cur = None
        elif cur is not None: out[cur].append(l)
    return out

# ------------------------------------------------------------------------------------------------ checking an observation
def check(md, rg, S, active, finished, retry):
    """issues = changes neither the actions, the simulator nor its open gaps (world-dependent nodes) explain"""
    E = S['expect']; pre, pred = set(E['pre']), set(E['pred']); acted = set(E['acted']) - retry
    issues, world_moves = [], 0
    for x in acted & active: issues.append('%08X acted on but still active' % x)
    obs_gone, pred_gone = pre - active, pre - pred - acted
    pred_new, obs_new = pred - pre, active - pre
    # shortcut: a new node counts as explained when list A reaches it from a node that moved, through any node that is
    # not content or a holder; this over-explains far-away nodes, tighten it if a live run shows false passes
    reach, stack = set(), list(obs_gone | pred_new | acted)
    while stack:
        y = stack.pop()
        for la, lb in md.out.get(y, {}).values():
            for t in la:
                if t in reach: continue
                reach.add(t)
                if md.T.get(t) not in MD.CONTENT and mode(md, rg, t) != 'hold': stack.append(t)
    # list-B ends of anything that moved: the target finishes, the nodes below it over list A just leave (R6)
    ended, cut = set(), RS.Runner(rg)
    for y in reach | obs_gone | acted:
        for la, lb in md.out.get(y, {}).values():
            for b in lb:
                if b not in ended: ended.add(b); ds = {}; cut._downstream(b, ds); ended |= set(ds)
    for x in sorted(pred_gone & active):
        if not world(md, rg, x): issues.append('%08X %s predicted to leave, still active' % (x, kind_label(md, x)))
    for x in sorted(obs_gone - pred_gone - acted):   # world nodes, list-B ends, joins / gates fed by a world move
        if world(md, rg, x) or x in finished or x in ended or (x in reach and md.T.get(x) not in MD.CONTENT): world_moves += 1
        else: issues.append('%08X %s left, not predicted' % (x, kind_label(md, x)))
    for x in sorted(pred_new - active):
        succ = {t for la, lb in md.out.get(x, {}).values() for t in la}
        if x in finished or world(md, rg, x) or succ & (active | finished): world_moves += 1
        else: issues.append('%08X %s predicted to appear, absent' % (x, kind_label(md, x)))
    for x in sorted(obs_new - pred_new):
        if x in reach: world_moves += 1
        else: issues.append('%08X %s appeared, not reachable from anything that moved' % (x, kind_label(md, x)))
    # `reach` also explains the list A of a result port the pass did not ask for: check the port of each pass on its own.
    # List-B ends are the firm sign (finished nodes never come back, R6): the asked port's must be finished, no other
    # port's may newly be; another port's list A must not show up (a node the asked port ends is predicted finished)
    moved = (active - pred) | (finished - set(E['fin']) - set(E['pred_fin']))
    for l in E['lines']:
        t = l.split(); x = int(t[2], 16)
        if t[1] != 'pass' or x in retry: continue
        port = result_port(md, x, int(t[3], 0))
        ports = {int(p, 16): (set(la), set(lb)) for p, (la, lb) in md.out[x].items()}
        la_m, lb_m = ports.get(port, (set(), set()))
        la_o = set().union(*(a for p, (a, b) in ports.items() if p != port)) - la_m - pre
        lb_o = set().union(*(b for p, (a, b) in ports.items() if p != port)) - lb_m
        bad = (la_o | lb_o) & moved
        if bad: issues.append('%08X answered on another port than %08X: %s' % (x, port, fmt(sorted(bad))))
        # live 2026-12-02 (Island Dreams): the runner spreads a port's fan-out over many ticks; its list-B ends were
        # finished a minute later, not within the 5 s settle. So this is 'behind', not another port.
        late = lb_m - finished
        if late: issues.append('%08X port %08X: list B ends predicted to finish, not finished yet: %s' % (x, port, fmt(sorted(late))))
    return issues, world_moves

# ------------------------------------------------------------------------------------------------ the step
def new_state(md, rg, active, finished, save, target, grace, passes, sp=SP):
    a, _ = RS.load_save_state(sp, save)   # activation counts / masks of nodes the save and the listing share
    counts = {'%08X' % x: v for x, v in a.items() if x in active}
    tok, fl = RS.load_save_extra(os.path.join(sp, 'flow', save + '.json'))
    st = md.start_save(save)
    st['active'] = {x: counts.get('%08X' % x, [1])[0] for x in active}; st['finished'] = set(finished)
    chain = chain_steps(md, st, target)
    if chain is None: raise SystemExit('target %08X is not reachable from this state' % target)
    return dict(target=target, grace=grace, passes=passes, chain=chain, passed={}, acted=[], first_seen={},
                counts=counts, tokens=['%08x' % t for t in tok], flags={'%08x' % k: v for k, v in fl.items()},
                expect=None, obs_key=None, written_at=None, lines=[], step=0, stopped=None, start_save=save, stops=[])

def run_lines(actions):
    return [a[0] for a in actions] + ['wait %d' % SETTLE_MS, 'flow active %d' % LIST_MAX, 'flow finished %d' % LIST_MAX]

def keep(S, r):
    """the simulator's activation counts / tokens / flags after a predicted step become the baseline of the next"""
    S['counts'] = {'%08X' % x: v for x, v in r.active.items()}
    S['tokens'] = sorted('%08x' % t for t in r.tokens); S['flags'] = {'%08x' % k: v for k, v in r.flags.items()}

def repredict(md, rg, S, redo):
    """actions answered 'try again' (or shown to have had no effect) never ran: predict the step again without them"""
    E = S['expect']
    r = predict(rg, md, set(E['pre']), set(E['fin']), E['base'], [l for l in E['lines'] if int(l.split()[2], 16) not in redo])
    E['pred'], E['pred_fin'] = sorted(r.active), sorted(r.finished - set(E['fin'])); keep(S, r)

def replace(tmp, path):
    for i in range(20):   # the console, a scanner or a pending delete may hold the file for a moment
        try: os.replace(tmp, path); return
        except PermissionError:
            if i == 19: raise
            time.sleep(0.25)

def save_state(S, path):
    with open(path + '.tmp', 'w') as f: json.dump(S, f, indent=0)
    replace(path + '.tmp', path)

def write_run(run, L):
    with open(run + '.tmp', 'w', newline='\r\n') as f: f.write('\n'.join(L) + '\n')
    replace(run + '.tmp', run)

def finish(S, state_path, run, word):
    """done / stop: VH reruns ViceConsole.run on every start (console.cpp g_runStamp starts at zero), so the lines that
    already ran are replaced by a note ('#' lines are only logged, console.cpp run())"""
    S['lines'] = []; save_state(S, state_path)
    if run: write_run(run, ['# skipdrive step %d: STATUS %s, nothing to run' % (S['step'], word)])

def step(log, state_path, run=None, save=DEFAULT_SAVE, accept=False, target=TARGET, grace=GRACE_S, passes=1,
         now=None, out=print, sp=SP):
    """one closed-loop step. Returns the status word."""
    md, rg = graphs(sp); now = time.time() if now is None else now
    active, finished, off, key, lines = read_log(log)
    S = json.load(open(state_path)) if os.path.exists(state_path) else None
    if active is None:
        out('STATUS wait\nno complete flow active + flow finished listing in %s yet' % log); return 'wait'
    if S and S['obs_key'] == key and not (accept and S['stopped']):
        word = 'stop' if S['stopped'] else 'done' if S.get('done') else 'wait'
        out('STATUS %s\nno new listing since step %d%s' % (word, S['step'], ': ' + S['stopped'] if S['stopped'] else
            '; pending lines: ' + ' | '.join(S['lines'])))
        return word
    if S and S['written_at'] is not None and off < S['written_at']:
        out('STATUS wait\nnewest listing is older than the step %d lines; waiting for the console' % S['step']); return 'wait'
    if S is None: S = new_state(md, rg, active, finished, save, target, grace, passes, sp)
    S['step'] += 1; S['obs_key'] = key
    head = 'step %d: %d active, %d finished' % (S['step'], len(active), len(finished))
    retry = set()
    if S['expect'] and S['written_at'] is not None:
        for node, rep in console_replies(lines, S['written_at']).items():
            if any('try again' in l for l in rep): retry.add(node)
    if accept and S['stopped']: retry |= set(S['acted']) & active   # acted on, still active: the action had no effect
    if retry and S['expect']: repredict(md, rg, S, retry)
    if S['expect'] and not (accept and S['stopped']):
        issues, moves = check(md, rg, S, active, finished, retry)
        if issues:
            S['stopped'] = '%d unexplained change(s)' % len(issues)
            S['stops'].append('step %d: %s' % (S['step'], '; '.join(issues[:8])))
            finish(S, state_path, run, 'stop')
            out('STATUS stop\n%s\nDIAGNOSIS the observed state left the simulator model:' % head)
            for i in issues[:40]: out('  ' + i)
            out('  (%d more)' % (len(issues) - 40) if len(issues) > 40 else
                'inspect, then rerun with --accept to take this state as the new baseline')
            return 'stop'
        head += '; check ok (%d world change(s) explained)' % moves
    S['stopped'] = None
    S['acted'] = [x for x in S['acted'] if x in active and x not in retry]   # nodes that are gone are never acted on again
    for x in retry: S['passed'].pop('%08X' % x, None)
    if retry: head += '; planned again: ' + fmt(sorted(retry))
    if target in active:
        S['done'] = True; finish(S, state_path, run, 'done')
        out('STATUS done\n%s\nTARGET %08X is active' % (head, target)); end_report(md, S, active, finished, out, sp)
        return 'done'
    actions, waiting, stalled = plan(md, rg, S, active, finished, now)
    if stalled:
        S['stopped'] = stalled; S['stops'].append('step %d: %s' % (S['step'], stalled)); finish(S, state_path, run, 'stop')
        out('STATUS stop\n%s\nDIAGNOSIS %s' % (head, stalled)); return 'stop'
    L = run_lines(actions)
    r = predict(rg, md, active, finished, S, [a[0] for a in actions])
    pred = set(r.active)
    S['expect'] = dict(pre=sorted(active), fin=sorted(finished), pred=sorted(pred), pred_fin=sorted(r.finished - finished),
                       acted=[a[1] for a in actions], lines=[a[0] for a in actions],
                       base=dict(counts=S['counts'], tokens=S['tokens'], flags=S['flags']))
    keep(S, r)
    S['acted'] += [a[1] for a in actions]
    for a in actions:
        if a[0].startswith('flow pass'): S['passed']['%08X' % a[1]] = int(a[0].split()[3])
    S['lines'] = L
    word = 'act' if actions else 'wait'
    out('STATUS %s\n%s' % (word, head))
    for a in actions: out('DO   %-36s # %s' % (a[0], a[2] if a[0].startswith('flow post') else md.desc(a[1]) + ', ' + a[2]))
    for x, w in waiting: out('WAIT %08X %s: grace %d of %d s' % (x, kind_label(md, x), w, S['grace']))
    gone, new = sorted(active - pred), sorted(pred - active)
    out('EXPECT leave %s | appear %s' % (fmt(gone), fmt(new)))
    S['written_at'] = os.path.getsize(log)   # the next listing must start after this offset
    save_state(S, state_path)   # before the run file: VH must never run lines the state has no record of
    if run:
        write_run(run, L); out('WROTE %s (%d lines)' % (run, len(L)))
    else: out('LINES ' + ' | '.join(L))
    return word

def fmt(xs, n=12): return (' '.join('%08X' % x for x in xs[:n]) + (' +%d more' % (len(xs) - n) if len(xs) > n else '')) or '-'

# ------------------------------------------------------------------------------------------------ end report
def end_report(md, S, active, finished, out=print, sp=SP, tokens=None):
    """what Route R has NOT written compared with findings/ch2entry.md section 4 (save delta), as a checklist"""
    F = set(json.load(open(os.path.join(sp, COMPLETION_FILTER))))
    passed = [int(k, 16) for k in S['passed']]
    ids = [md.content[x][0] for x in passed if x in md.content and md.content[x][0] in F]
    out('CHECKLIST for the save editor (Route R wrote only what the live runner and the content result path write):')
    out('[ ] ScriptGameCompletion: %d ids from the passes, in order: %s; stat 702d5a0c = %s. Written by the game only if '
        "'flow pass' runs T4883's result path (R15); check the next save, add the missing ones" % (len(ids), ' '.join(ids), ids[-1] if ids else '-'))
    out('[ ] Discovery FlagState |= 0x80 for the same ids: the real-pass writer is not found (FLOW.md), assume NOT written')
    for x in FANOUT_START + FANOUT_END:
        tok = md.P[x].get('6e4a88bf') or md.P[x].get('7bf6dc5f')
        seen = 'active' if x in active else 'finished' if x in finished else 'not active, not finished'
        start = x in FANOUT_START
        have = '' if tokens is None else ' (simulator: token %s)' % ('present' if int(tok, 16) in tokens else 'absent')
        out('[ ] token %s %s by %08X %s, node now %s%s' % (tok, 'added' if start else 'removed', x, md.T[x], seen, have))
    out('[ ] FlowChapter1 01612dbb must be gone and FlowChapter2 63f7f2eb present (mtl_wake tests them in order)')
    out('[ ] not written by Route R (mission scripts never ran): their ScriptContentPersistent flags / ints and '
        'script-written tokens, header +0x154 / +0x158 and story %, stats 88b7a27f / 6c7628d0 per mission, Discovery 0x40 / order')

# ------------------------------------------------------------------------------------------------ plan (lazy world)
def load_start(src, sp=SP):
    """(active, finished, save hash) from a save dump, a console log copy or a text file of ids"""
    if src.endswith('.json'):
        h = os.path.basename(src)[:-5]; a, f = RS.load_save_state(sp, h); return set(a), set(f), h
    act, fin, *_ = read_log(src)
    if act is not None: return act, fin, DEFAULT_SAVE
    return {int(x, 16) for x in re.findall(r'\b[0-9A-Fa-f]{8}\b', open(src).read())}, set(), DEFAULT_SAVE

def cmd_plan(src, target, grace, passes, sp=SP, max_steps=400):
    md, rg = graphs(sp)
    active, finished, save = load_start(src, sp)
    S = new_state(md, rg, active, finished, save, target, grace, passes, sp)
    r = predict(rg, md, active, finished, S, [])   # the game's own state = the simulator's
    now = 0; n = 0
    for n in range(1, max_steps + 1):
        active, finished = set(r.active), set(r.finished)
        if target in active: print('TARGET %08X active after %d steps' % (target, n - 1)); break
        S['acted'] = [x for x in S['acted'] if x in active]
        actions, waiting, stalled = plan(md, rg, S, active, finished, now)
        if stalled: print('STOP', stalled); break
        if not actions: now = min(S['first_seen']['%08X' % x] for x, _ in waiting) + S['grace']; continue   # lazy world: jump to the first due push
        for a in actions:
            print('%3d  %-36s # %s' % (n, a[0], md.desc(a[1]) + ('' if a[0].startswith('flow pass') else ', world node')))
            apply_line(r, md, a[0]); S['acted'].append(a[1])
            if a[0].startswith('flow pass'): S['passed']['%08X' % a[1]] = int(a[0].split()[3])
        b = set(r.active); r.tick()
        print('      leave %s | appear %s' % (fmt(sorted(b - set(r.active))), fmt(sorted(set(r.active) - b))))
        S['counts'] = {'%08X' % x: v for x, v in r.active.items()}; now += SETTLE_MS / 1000
    else: print('NOT reached in %d steps' % max_steps)
    if target in r.active: end_report(md, S, set(r.active), set(r.finished), sp=sp, tokens=r.tokens)

# ------------------------------------------------------------------------------------------------ selftest
def selftest():
    import tempfile
    d = tempfile.mkdtemp()
    log = os.path.join(d, 'ViceConsole.log')
    with open(log, 'w') as f:
        f.write('[t] > flow active 5000\n[t] runner 0x1  state 0x2  active nodes 3  (x)\n[t] 0000000A 0000000B \n[t] 0000000C \n'
                '[t] > flow finished 5000\n[t] runner 0x1  state 0x2  active nodes 3  (x)\n[t] runner 0x1  finished nodes 1\n[t] 0000000D \n'
                '[t] > flow post 0x0000000A 0x304D4EDD\n[t] the current script thread doesn\'t run the story program; try again\n'
                '[t] > flow active 5000\n[t] runner 0x1  state 0x2  active nodes 2  (x)\n[t] 0000000A \n')   # incomplete: 1 of 2
    a, f, off, key, lines = read_log(log)
    assert a == {10, 11, 12} and f == {13}, (a, f)
    assert console_replies(lines, 0) == {10: ["the current script thread doesn't run the story program; try again"]}
    md, rg = graphs()
    assert result_port(md, 0xBE16EF50, 0) == PORT['completed'] and md.T[0xBE16EF50] == '35d4c724'
    print('selftest ok')

if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    tgt, gr, ps = int(opt('--target', '%X' % TARGET), 16), float(opt('--grace', GRACE_S)), int(opt('--passes', 1))
    if not a or a[0] == 'selftest': selftest()
    elif a[0] == 'plan': cmd_plan(a[1], tgt, gr, ps)
    elif a[0] == 'step': step(a[1], a[2], opt('--run', None), opt('--save', DEFAULT_SAVE), '--accept' in a, tgt, gr, ps)

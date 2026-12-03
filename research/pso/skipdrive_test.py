# skipdrive_test.py - a virtual game for skipdrive.py: runner_sim plays the game. The driver's 'step' reads a
# ViceConsole.log written here in ViceHook's format and writes ViceConsole.run; this harness runs those lines on the
# simulator ('flow pass' = R10 result port + result tokens; 'flow post' = an event), lets the world act, and logs the
# next 'flow active' / 'flow finished' listing. Files live in SP/wf1/skipdrive/<run>/ (never the real mods folder).
#   python -I skipdrive_test.py [lazy|eager|scratch|tamper ...]     default: all four
#   lazy    Lab Fees save 97d0c460, nothing fires by itself (the driver must push every world node)
#   eager   Lab Fees save, every world-dependent node fires by itself one step after it became active
#   scratch Just a Scratch save 65d0da8d, lazy world (second start point)
#   tamper  Lab Fees save, a pending chain content node is removed behind the driver's back: it must STOP
#   tryagain   lazy, the first 'flow pass' gets VH's 'try again' reply and does not run: the driver must pass it again
#   nopass     lazy, the second 'flow pass' has no effect: STOP, then --accept must pass it again and reach the target
#   wrongport  lazy, the first 5ccd7730 pass is answered on another linked port: it must STOP
# After every run the run file must hold no flow action (VH reruns it on every start).
import json, os, sys, time, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import skipdrive as D
import runner_sim as RS
SP = D.SP
OUT = os.path.join(SP, 'wf1', 'skipdrive')
MAX_STEPS = 600

def listing(f, r, ts):
    """the two listings as ViceHook prints them (flow.cpp: ids '%08X ' joined, a new line once over 90 chars)"""
    def ids(xs):
        line = ''
        for x in xs:
            line += '%08X ' % x
            if len(line) > 90: f.write('[%s] %s\n' % (ts, line)); line = ''
        if line: f.write('[%s] %s\n' % (ts, line))
    for word, xs in (('active', list(r.active)), ('finished', sorted(r.finished))):
        f.write('[%s] > flow %s %d\n' % (ts, word, D.LIST_MAX))
        f.write('[%s] program 0x550000000  runner type rec 0x1 (hash 0x8976664462BD8B56)  state rec 0x2  provider rec 0x3\n' % ts)
        f.write('[%s] runner 0xFAB642F30  state 0xFAB7ADB70  active nodes %d  (runners: 0xFAB642F30:%d; the biggest is used)\n'
                % (ts, len(r.active), len(r.active)))
        if word == 'finished': f.write('[%s] runner 0xFAB642F30  state 0xFAB7ADB70  finished nodes %d\n' % (ts, len(xs)))
        ids(xs)

def world_port(md, x):
    linked = [int(p, 16) for p, (la, lb) in md.out[x].items() if la or lb]
    return next((p for p in D.PREF if p in linked), linked[0] if linked else None)

def run(name, save, eager=False, tamper=False, adv=None):
    md, rg = D.graphs()
    d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
    log, state, runf = (os.path.join(d, n) for n in ('ViceConsole.log', 'state.json', 'ViceConsole.run'))
    for p in (log, state, runf):
        if os.path.exists(p): os.remove(p)
    a, f = RS.load_save_state(SP, save); tok, fl = RS.load_save_extra(os.path.join(SP, 'flow', save + '.json'))
    game = RS.Runner(rg, a, f, tokens=tok, flags=fl)
    t = 0.0; ts = lambda: 'v%07.1f' % t
    with open(log, 'w') as lf: lf.write('[%s] > flow\n' % ts()); listing(lf, game, ts())
    passes, posts, fired = collections.Counter(), collections.Counter(), collections.Counter()
    seen_world, status, msgs, idem = set(), None, [], None
    adv_done, accepted, npass, events = False, False, 0, []
    for i in range(MAX_STEPS):
        buf = []; status = D.step(log, state, runf, save=save, now=t, out=buf.append)
        msgs = buf
        if i == 0:   # idempotent: a second call without a new listing writes nothing and changes nothing
            m0 = os.path.getmtime(runf); s0 = open(state).read(); b2 = []
            w2 = D.step(log, state, runf, save=save, now=t + 1, out=b2.append)
            idem = (w2 == 'wait' and os.path.getmtime(runf) == m0 and open(state).read() == s0)
        if status == 'stop' and adv == 'nopass' and not accepted:
            accepted = True; buf = []; status = D.step(log, state, runf, save=save, now=t, accept=True, out=buf.append)
            events += ['STOP: ' + ' / '.join(msgs[1:6]), 'ACCEPT: ' + ' / '.join(buf[:3])]
        if status in ('done', 'stop'): break
        lines = [l for l in open(runf).read().splitlines() if l and not l.startswith('#')]
        with open(log, 'a') as lf:
            for l in lines:
                lf.write('[%s] > %s\n' % (ts(), l))
                if l.startswith('wait'): t += int(l.split()[1]) / 1000; continue
                if l.startswith('flow finished'): continue   # written together with 'flow active'
                if l.startswith('flow active'):
                    game.tick()
                    if eager:   # world nodes active since the last listing fire their own port now
                        for x in [x for x in game.active if x in seen_world]:
                            p = world_port(md, x)
                            if p is not None: game.post(x, p, 0); fired[md.T[x]] += 1
                        game.tick()
                        seen_world = {x for x in game.active if D.world(md, rg, x)}
                    if tamper and i == 0:
                        x = next(x for s in json.load(open(state))['chain'] for x in s['nodes'] if x in game.active)
                        game.active.pop(x); events.append('TAMPER removed %08X' % x)
                    lf.write('[%s] > flow\n' % ts()); listing(lf, game, ts()); continue
                x = int(l.split()[2], 16)
                if l.startswith('flow pass') and not adv_done:
                    npass += 1
                    if adv == 'tryagain':
                        lf.write("[%s] the current script thread doesn't run the story program; try again\n" % ts())
                        adv_done = True; events.append('TRYAGAIN on ' + l); continue
                    if adv == 'nopass' and npass == 2:
                        lf.write('[%s] posted\n' % ts()); adv_done = True; events.append('NOPASS on ' + l); continue
                    good = D.result_port(md, x, int(l.split()[3]))
                    alt = [int(q, 16) for q, (la, lb) in md.out[x].items() if la and int(q, 16) != good]
                    if adv == 'wrongport' and md.T[x] == '5ccd7730' and alt:
                        game.post(x, alt[0]); lf.write('[%s] posted\n' % ts()); adv_done = True
                        events.append('WRONGPORT %s answered on %08X' % (l, alt[0])); continue
                rep = D.apply_line(game, md, l)
                lf.write('[%s] %s\n' % (ts(), rep))
                (passes if l.startswith('flow pass') else posts)[md.T[x]] += 1
    reached = D.TARGET in game.active
    clean = not any(l.startswith('flow p') for l in open(runf).read().splitlines())
    print('=== %s (save %s, %s world, adversary %s): %s after %d steps, %.0f s virtual; status %s; idempotent second call: %s; '
          'run file clean: %s' % (name, save, 'eager' if eager else 'lazy', adv, 'REACHED' if reached else 'NOT reached',
                                  i + 1, t, status, idem, clean))
    print('    passes %d %s' % (sum(passes.values()), dict(passes)))
    print('    forced posts %d %s' % (sum(posts.values()), dict(posts)))
    if eager: print('    fired by the world %d %s' % (sum(fired.values()), dict(fired)))
    for e in events: print('    ' + e)
    print('    last output:\n      ' + '\n      '.join(msgs[-16:]))
    route_p_diff(game)
    return reached and clean, status

def route_p_diff(game):
    """final state vs Route P (ch2entry routes.json: Lab Fees save + the 17 chain results in mapdata_deps cmd_sim)"""
    P = json.load(open(os.path.join(SP, 'wf1', 'ch2entry', 'routes.json')))['P']
    a, f = RS.load_save_state(SP, '97d0c460')
    pa = (set(a) | {int(x, 16) for x in P['inprogress_added']}) - {int(x, 16) for x in P['inprogress_removed']}
    pf = set(f) | {int(x, 16) for x in P['finished_added']}
    ra, rf = set(game.active), set(game.finished)
    print('    vs Route P: active R %d / P %d, both %d, R only %d, P only %d; finished R %d / P %d, both %d, R only %d, P only %d'
          % (len(ra), len(pa), len(ra & pa), len(ra - pa), len(pa - ra), len(rf), len(pf), len(rf & pf), len(rf - pf), len(pf - rf)))
    print('    A03CE927 active: R %s, P %s; R only (first 10): %s; P only (first 10): %s' % (
        D.TARGET in ra, D.TARGET in pa, D.fmt(sorted(ra - pa), 10), D.fmt(sorted(pa - ra), 10)))

if __name__ == '__main__':
    which = sys.argv[1:] or ['lazy', 'eager', 'scratch', 'tamper', 'tryagain', 'nopass', 'wrongport']
    res = {}
    if 'lazy' in which: res['lazy'] = run('lazy', '97d0c460')
    if 'eager' in which: res['eager'] = run('eager', '97d0c460', eager=True)
    if 'scratch' in which: res['scratch'] = run('scratch', '65d0da8d')
    if 'tamper' in which: res['tamper'] = run('tamper', '97d0c460', tamper=True)
    for k in ('tryagain', 'nopass', 'wrongport'):
        if k in which: res[k] = run(k, '97d0c460', adv=k)
    must_stop = ('tamper', 'wrongport')
    ok = all(r == (True, 'done') for k, r in res.items() if k not in must_stop) and          all(r[1] == 'stop' for k, r in res.items() if k in must_stop)
    print('RESULT', 'ok' if ok else 'FAILED', {k: r for k, r in res.items()})

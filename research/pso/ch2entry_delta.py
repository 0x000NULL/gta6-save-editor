# ch2entry_delta.py - save delta from the Lab Fees save (97d0c460) to "mtl_wake A03CE927 is offered", two routes.
#   Route J = the built-in flow jump (jump_plan.Jump.run([A03CE927], 30)) + what content ApplyPort writes.
#   Route P = the 17 chain results played (mapdata_deps cmd_sim) + what a real content result writes.
# Completion rule (findings/ch2entry.md section 2): an id is added to the completion store (17ca1d94 T5558, element
# 48391b87:T811 {id, type}) by T1067.v15/v16 only if gamemodes.story000 T3985.v5 accepts it (132 ids, type 1);
# the add hook T3985.v7 then sets stat 702d5a0c@story000 = id (unless it already holds 9530ab91).
#   python -I ch2entry_delta.py <SP> filter   rebuild completion_filter.json from SP/wf1/scripts/0e8e47d1.asm
#   python -I ch2entry_delta.py <SP> fanout   553AED00 completed, 0FE54419, 17089703: links with labels
#   python -I ch2entry_delta.py <SP> routes   both routes -> SP/wf1/ch2entry/routes.json + printed table
#   python -I ch2entry_delta.py <SP> selftest
# stdlib only; run from anywhere, SP is passed in (never run inside extracted data).
import sys, os, json, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
SP = sys.argv[1]; W = os.path.join(SP, 'wf1', 'ch2entry'); os.makedirs(W, exist_ok=True)
SAVE, TARGET = '97d0c460', 0xA03CE927

def build_filter():
    """T3985.v5 (f_109e09): ids compared with `beq L_10aa45` (return 1) or `bne L_10aa49` (fall through to return 1)."""
    L = open(os.path.join(SP, 'wf1', 'scripts', '0e8e47d1.asm')).read().splitlines()
    a = next(i for i, l in enumerate(L) if l.startswith('=== f_109e09'))
    b = next(i for i in range(a + 1, len(L)) if L[i].startswith('=== '))
    S = set()
    for i in range(a, b - 1):
        m = re.search(r'push\.i32 (-?\d+)', L[i])
        if m and ('beq L_10aa45' in L[i + 1] or 'bne L_10aa49' in L[i + 1]): S.add('%08x' % (int(m.group(1)) & 0xffffffff))
    json.dump(sorted(S), open(os.path.join(W, 'completion_filter.json'), 'w'))
    return S

def load_filter():
    p = os.path.join(W, 'completion_filter.json')
    return set(json.load(open(p))) if os.path.exists(p) else build_filter()

def s32(h): v = int(h, 16); return v - (1 << 32) if v >= 1 << 31 else v

def comp_add(comp, ids, F):
    """ids in game order -> (sorted completion list, added ids, stat 702d5a0c after)."""
    have = list(comp); added = []
    for h in ids:
        if h in F and h not in have: have.append(h); added.append(h)
    return sorted(have, key=s32), added, (added[-1] if added else None)

def save_comp():
    sys.path.insert(0, SP); import flowsum
    return flowsum.load(SAVE)['comp']

def route_p(g):
    import mapdata_deps as MD
    cap = {}
    def prof(frame, ev, arg):
        if ev == 'return' and frame.f_code is MD.cmd_sim.__code__: cap.update(frame.f_locals)
    sys.setprofile(prof)
    try: ok = MD.cmd_sim(g, SAVE, TARGET, os.path.join(SP, 'wf1', 'mapdata', 'chain_lf.json'))
    finally: sys.setprofile(None)
    sim = cap['sim']
    posted = [(int(d.split()[0], 16), p) for _, d, p in cap['order'] if p and not d.startswith('ACTIVE')]
    return ok, dict(active={int(n): c for n, c in sim.active.items()}, finished={int(n) for n in sim.finished},
                    tokens=set(cap['tokens']), content=posted)

def route_j(g):
    import jump_plan as JP
    j = JP.Jump(SP); res = j.run([TARGET], 30)
    played = [(n, ports[0] if ports else None, how) for n, ports, how, opt in res['log']]
    content = [(n, '%08x' % p) for n, p, how in played if g.T.get(n) in __import__('mapdata_deps').CONTENT and p]
    toks = set()
    for n, p in content: toks |= g.tok_on_port.get((n, p), set())
    return dict(active={n: v['count'] for n, v in res['active'].items()}, finished=set(res['finished']),
                content=content, tokens_written=toks, nplayed=sum(1 for x in played if x[2] != 'auto'))

def cmd_fanout(g):
    for x, ports in ((0x553AED00, ['362e5b2f']), (0x0FE54419, None), (0x17089703, None)):
        for p, (la, lb) in g.out[x].items():
            if ports and p not in ports: continue
            print('%s  port %s' % (g.desc(x), __import__('mapdata_deps').PN.get(p, p)))
            for tag, lst in (('A', la), ('B', lb)):
                for t in lst: print('   %s %s' % (tag, g.desc(t)))

def cmd_routes(g):
    F = load_filter(); comp = save_comp(); st = g.start_save(SAVE)
    okp, P = route_p(g); J = route_j(g)
    out = {}
    for name, R, toks in (('P', P, P['tokens'] - st['tokens']), ('J', J, J['tokens_written'])):
        names = [g.content[n][0] for n, _ in R['content'] if n in g.content]
        cl, added, stat = comp_add(comp, names, F)
        act0, fin0 = set(st['active']), st['finished']
        act1 = set(R['active'])
        out[name] = dict(
            target_active=TARGET in R['active'],
            inprogress_added=sorted('%08X' % n for n in act1 - act0), inprogress_removed=sorted('%08X' % n for n in act0 - act1),
            finished_added=sorted('%08X' % n for n in R['finished'] - fin0), finished_dropped=sorted('%08X' % n for n in fin0 - R['finished']),
            content_played=['%08X:%s' % (n, __import__('mapdata_deps').PN.get(p, p)) for n, p in R['content']],
            completion_added=added, completion_list=cl, stat_702d5a0c=stat,
            discovery_or_0x80=[h for h in dict.fromkeys(names)],
            tokens_added=sorted(toks - st['tokens']))
        o = out[name]
        print('Route %s: target active %s | in progress +%d -%d | finished +%d (dropped %d) | completions +%d -> %d | '
              'stat 702d5a0c = %s | tokens +%d' % (name, o['target_active'], len(o['inprogress_added']), len(o['inprogress_removed']),
              len(o['finished_added']), len(o['finished_dropped']), len(added), len(cl), stat, len(o['tokens_added'])))
        print('   completion ids added (game order):', ' '.join(added))
    a, b = set(out['P']['inprogress_added']) | (set(map(lambda n: '%08X' % n, st['active'])) - set(out['P']['inprogress_removed'])), \
           set(out['J']['inprogress_added']) | (set(map(lambda n: '%08X' % n, st['active'])) - set(out['J']['inprogress_removed']))
    out['compare'] = dict(active_both=len(a & b), active_P_only=sorted(a - b), active_J_only=sorted(b - a))
    print('active after: both %d, P only %d, J only %d' % (len(a & b), len(a - b), len(b - a)))
    json.dump(out, open(os.path.join(W, 'routes.json'), 'w'), indent=1)
    print('written', os.path.join(W, 'routes.json'))

def selftest(g):
    F = load_filter(); comp = save_comp()
    assert len(F) == 132, len(F)
    assert set(comp) <= F, set(comp) - F                       # every real completion of the Lab Fees save passes the filter
    for n in (0x553AED00, 0xA03CE927, 0xBE16EF50, 0x3A0F4AB6): assert g.content[n][0] in F
    cl, added, stat = comp_add(['00000001'], ['ffffffff', '00000002', '00000001'], {'ffffffff', '00000002', '00000001'})
    assert cl == ['ffffffff', '00000001', '00000002'] and added == ['ffffffff', '00000002'] and stat == '00000002'
    print('selftest ok')

if __name__ == '__main__':
    cmd = sys.argv[2]
    if cmd == 'filter': print(len(build_filter()), 'ids'); sys.exit()
    os.environ.setdefault('SP', SP)
    import mapdata_deps as MD
    g = MD.G(SP)
    {'fanout': cmd_fanout, 'routes': cmd_routes, 'selftest': selftest}[cmd](g)

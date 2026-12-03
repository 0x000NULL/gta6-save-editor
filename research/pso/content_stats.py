# content_stats.py - statistics and a simulator table for the content / communication node family of the story flow.
#
#   python content_stats.py <SP> [--json out.json] [--type 599aa6bd]
#
# <SP> = scratch folder folder holding a47.json (flow graph), m52.json (message database) and, optionally, alltext.pkl.
# Prints, per node type: node count, linked output ports (activations / cancellations), property histograms, and for
# the message types the delivery class of every node (instant / chain / queued), what the node waits for, the join
# with the message database (thread, sender, reply options). With --json it also writes one record per node:
#   {id, type, role, fires: {port: trigger}, stays_active, delivery, waits_for, text}
# for a flow simulator. The behaviour table below was read from the behaviour classes of script program 17ca1d94
# (see findings/content.md); the script only joins it with the data and checks it against the graph (asserts).
# stdlib only.
import sys, os, json, collections, pickle

SP = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))


def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; h = (h + (h << 15)) & 0xffffffff
    return h


PORT = {('%08x' % joaat(w)): w for w in
        'pass fail completed activated unlocked continue read received option1 option2 option3 option4 option5'.split()}
PRIO = {joaat(w): w for w in 'low medium high critical chain contentcomplete deliveredsilently'.split()}
NAMES = {}
nf = os.path.join(HERE, 'content_names.json')
if os.path.exists(nf): NAMES = json.load(open(nf))
NAMES.update({'92f87ad5': 'commspriority'})

# trigger vocabulary:
#   now        fired inside the activation call itself (same runner tick)
#   delivered  fired when the message / item is delivered (instant for deliveredsilently, chain: at once unless the
#              sender stands within 30 m, others: when the comms scheduler releases it, >= 7 s, one item per 30 s)
#   read       fired when the player opens the message (message flag 0x2000)
#   reply:N    fired when the player picks reply N
#   shown      fired when the help text left the screen (blocking help only)
#   published  fired when the social post is marked published (resume path not found; see findings)
#   ready      fired when the script-key service reports ready (polled every 1.2 s)
#   never      node has no port to fire; it stays active until a 'cancellations' link removes it
SEM = {
    '599aa6bd74f08a8c': dict(role='phone text message (one way)', beh='T733', stays=False,
                             fires={'continue': 'delivered (or read when 0c00c098=1)'}),
    'cb534cdb70184ca5': dict(role='phone text message with reply options', beh='T3608', stays=True,
                             fires={'received': 'delivered', 'read': 'read', 'option1': 'reply:1', 'option2': 'reply:2'}),
    '49269997b11e4efd': dict(role='phone text message with one reply', beh='T3608', stays=True,
                             fires={'received': 'delivered', 'read': 'read', 'option1': 'reply:1'}),
    'b4be0e40dcbd42fc': dict(role='publish web/news article', beh='T1846', stays=False, fires={'continue': 'now'}),
    'b72f3453a67d7d8a': dict(role='publish social media post', beh='T3677', stays=False,
                             fires={'continue': 'published (or viewed when 0c00c098=1)'}),
    'fea4e5f071cfda09': dict(role='set content tag (native _0xDB9375109C264048)', beh='T5733', stays=False,
                             fires={'continue': 'now'}),
    '9fbbadd61552dc31': dict(role='help text', beh='T2001', stays=False, fires={'continue': 'now (shown when blocking=1)'}),
    'ce3f76348cf58517': dict(role='task (phone to-do entry)', beh='T5225', stays=True, fires={}),
    'cb62622b63524b29': dict(role='task objective line', beh='T751', stays=True, fires={}),
    'b41c7b269b7295ea': dict(role='task tip line', beh='T3643', stays=True, fires={}),
    '2b21ea5e26409d27': dict(role='radio: track list on (T2049.s2)', beh='T3285', stays=False, fires={'continue': 'now'}),
    'b23d20907371556a': dict(role='radio: track list off (T2049.s3)', beh='T217', stays=False, fires={'continue': 'now'}),
    '87876b39932b9263': dict(role='shop state on', beh='T4571', stays=False, fires={'continue': 'now'}),
    'dc63277907ca3439': dict(role='selector/config applied while active', beh='T4201', stays=True, fires={}),
    '97d8d62d366fa0e8': dict(role='content ids enabled (one shot)', beh='T2060', stays=False, fires={'continue': 'now'}),
    '3110876715756af4': dict(role='content ids enabled while active', beh='T4479', stays=True, fires={}),
    'f5daaedb83ca79dd': dict(role='unlock mission news story', beh='T3522', stays=False, fires={'continue': 'now'}),
    '3b9bf9ead06717c1': dict(role='script key gate', beh='T5499', stays=False, fires={'continue': 'ready'}),
    'fe2a2aafb37e2463': dict(role='social media follow / unfollow', beh='T140', stays=False, fires={'continue': 'now'}),
}


def load():
    A = json.load(open(os.path.join(SP, 'a47.json')))
    M = json.load(open(os.path.join(SP, 'm52.json')))
    txt = {}
    p = os.path.join(SP, 'alltext.pkl')
    if os.path.exists(p): txt = pickle.load(open(p, 'rb'))[0]
    return A, M, txt


def main():
    argv = sys.argv[2:]
    out = argv[argv.index('--json') + 1] if '--json' in argv else None
    only = argv[argv.index('--type') + 1] if '--type' in argv else None
    A, M, TXT = load()
    N = A['#e492ee45']; CS = A['#eab9e422']
    MSG = M['#cc1e1c91']; THR = M['#058c07f6']; PART = M['#17657749']; OPT1 = M['#6d4892bc']; OPT2 = M['#26342c3c']
    props = collections.defaultdict(dict)
    for kind, col in CS.items():
        for p, per in col.items():
            for node, v in per.items(): props[node].setdefault(p, v)
    bytype = collections.defaultdict(list)
    for k, n in N.items(): bytype[n['#3165b05d']].append(k)
    recs = []
    for t, sem in SEM.items():
        if only and not t.startswith(only): continue
        nodes = bytype.get(t, [])
        assert nodes, 'type missing from graph: ' + t
        pa = collections.Counter(); pb = collections.Counter(); nolink = 0
        for k in nodes:
            links = N[k]['#d9000d42']['#dfa67420']
            any_ = False
            for p, l in links.items():
                if l['#50c89589']: pa[PORT.get(p, p)] += 1; any_ = True
                if l['#d8cbfcd9']: pb[PORT.get(p, p)] += 1; any_ = True
            nolink += not any_
        # self-check: every linked port of the type is one the behaviour can fire
        assert set(pa) | set(pb) <= set(sem['fires']), (t, pa, pb)
        print(f'\n===== {t}  {sem["role"]}  [{sem["beh"]}]  nodes {len(nodes)}  without any link {nolink}')
        print(f'   ports with activations {dict(pa)}  with cancellations {dict(pb)}  stays active: {sem["stays"]}')
        for p, trig in sem['fires'].items(): print(f'   fires {p}: {trig}')
        ph = collections.defaultdict(collections.Counter)
        for k in nodes:
            for p, v in props.get(k, {}).items():
                if isinstance(v, (list, dict)): v = 'list[%d]' % len(v)
                ph[p][v] += 1
        for p, c in sorted(ph.items()):
            nm = NAMES.get(p, '?')
            if len(c) <= 12:
                show = {(PRIO.get(v, v) if p == '92f87ad5' else v): n for v, n in c.most_common()}
                print(f'   prop {p} {nm}: {show}')
            else:
                hit = sum(n for v, n in c.items() if isinstance(v, int) and v in TXT)
                print(f'   prop {p} {nm}: {len(c)} distinct values, {hit}/{sum(c.values())} nodes hold an English text key')
        ismsg = '6b48279f' in ph
        if ismsg:
            miss = [k for k in nodes if '%08x' % props[k]['6b48279f'] not in MSG]
            assert not miss, ('bodylabel not in message database', miss[:3])
            cls = collections.Counter(); th = collections.Counter(); snd = collections.Counter(); opts = collections.Counter()
            for k in nodes:
                pr = PRIO.get(props[k].get('92f87ad5'), 'medium')
                d = 'instant' if pr == 'deliveredsilently' else ('chain' if pr == 'chain' else 'queued')
                cls[d] += 1
                e = MSG['%08x' % props[k]['6b48279f']]
                th[e['#8cb8773d']] += 1; snd[e['#9b39cadb']] += 1
                h = '%08x' % props[k]['6b48279f']
                opts[(h in OPT1, h in OPT2)] += 1
            print(f'   delivery class: {dict(cls)}')
            print(f'   message has (reply1, reply2) texts in the database: {dict(opts)}')
            print(f'   threads used: {len(th)}; top {[(h, n, PART.get(h)) for h, n in th.most_common(4)]}')
            print(f'   senders: {snd.most_common(6)}')
        if t[:8] in ('cb534cdb', '49269997'):
            same = diff = one = none = 0
            for k in nodes:
                l = N[k]['#d9000d42']['#dfa67420']
                tg = lambda p: (sorted(l[p]['#50c89589']), sorted(l[p]['#d8cbfcd9'])) if p in l else ([], [])
                o1 = tg('bc3baa01'); o2 = tg('ce764e76')
                h1 = bool(o1[0] or o1[1]); h2 = bool(o2[0] or o2[1])
                if h1 and h2: same += o1 == o2; diff += o1 != o2
                elif h1 or h2: one += 1
                else: none += 1
            print(f'   reply links (activations + cancellations): both options with identical links {same}, with different links {diff}, one option only {one}, none {none}')
        for k in nodes:
            pr = props.get(k, {})
            r = dict(id=int(k), type=t[:8], role=sem['role'], stays_active=sem['stays'], fires=dict(sem['fires']))
            if ismsg:
                p = PRIO.get(pr.get('92f87ad5'), 'medium')
                r['delivery'] = 'instant' if p == 'deliveredsilently' else ('chain' if p == 'chain' else 'queued')
                r['priority'] = p
                r['text'] = TXT.get(pr['6b48279f'])
                links = N[k]['#d9000d42']['#dfa67420']
                gate = [PORT.get(x, x) for x in links if (links[x]['#50c89589'] or links[x]['#d8cbfcd9'])]
                if t[:8] == '599aa6bd': r['waits_for'] = 'read' if pr.get('0c00c098') else 'delivery'
                else: r['waits_for'] = 'reply' if any(g.startswith('option') for g in gate) else ('read' if 'read' in gate else 'delivery')
            recs.append(r)
    if out:
        json.dump(recs, open(out, 'w'), indent=0)
        print(f'\nwrote {len(recs)} node records to {out}')


if __name__ == '__main__':
    main()

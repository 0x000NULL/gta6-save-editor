# Builds the human-name layer of the story flow graph:
#   nodenames.json     {NODEID (8 hex, upper): {"type": <16-hex type hash>, "labels": [...]}}   13,339 nodes
#   names_graph.json   compact graph for names_flowdump.py (links, properties with named keys/values, conditions)
#   names_types.json   node / condition type catalogue (counts, ports, property names, nickname)
#
#   python names_build.py [scratch folder dir]
#
# Sources (scratch folder): a47.json (graph, from psojson.py), the graph asset itself for the property columns (decoded
# exactly by names_cols.py), m52.json (message registry), dada.json (node kind), alltext.pkl (English text),
# the content database rpf-story000_script/.../2df2f9204443fc32.zdatb (GUID -> name hash, type hash).
# Sources (repo): missiontext.json, research/pso/names_hashes.json (cracked hash names, see findings/names.md).
# Labels: English text behind text-key properties, messages behind registry keys (text, sender, thread), content
# objects behind GUID properties (type word + id/title), mission ids, named enum values, and a summary of the
# node's conditions. A value that could not be named is shown as #hash for identity-like properties only.
import sys, os, json, pickle, struct, re
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import names_cols
from names_crack import joaat

REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
SP = sys.argv[1] if len(sys.argv) > 1 else r'H:/GTA6/research-scratch'
ZMT = SP + '/rpf-story000/story000.rpf/98b264c880a63667.rpf/a47ff4c987bc8103.zmt'
ZDATB = SP + '/rpf-story000_script/story000_script.rpf/7f57d08aa7bc5701.rpf/2df2f9204443fc32.zdatb'

KIND = {'b9d2406c': 'int', '16262cbf': 'hash', '3f48fef8': 'float', '08be7788': 'bool', '597d7f35': 'vec3', 'b35dbac1': 'guid',
        'c217e50b': 'u64', 'c90a8c94': 'u64', 'b741c17d': 'ints', 'ef922539': 'hashes', 'de4ff82d': 'floats', '8898d091': 'bools',
        '2c3e187f': 'vec3s', '9da91182': 'guids'}
# hand nicknames: MY reading of the property set, not names from the game
NICK = {
    'a46faa0e1aff04c3': 'wait (conditions only)', '599aa6bd74f08a8c': 'text message', 'd65a6753fd8fadc9': 'join (activationsrequired)',
    '1868b8dd8cac6a0d': 'merge (no properties)', '8ea8f71f7cf3a042': 'objective', '35d4c7240a9e5aac': 'content, 1 result',
    'cb534cdb70184ca5': 'text message with replies', '17ccc125edf2c9d2': 'award', 'fea4e5f071cfda09': 'content tag + timeout',
    '23bc0e2067bbcb8d': 'content pool result', 'b4be0e40dcbd42fc': 'news article', 'b72f3453a67d7d8a': 'comms item (#0f50ee8c)',
    '835d31c912d1f66e': 'contact (add)', 'dd87b432a17b1797': 'content tag (no outputs)', '2f5a98ef235161ae': 'phone call',
    'dc63277907ca3439': 'config selector', '3ebc1e63dcde6b8b': 'text conversation', '5ccd7730774944e5': 'content, 2 results',
    'f5daaedb83ca79dd': 'news story', '97d8d62d366fa0e8': 'content list', '2b21ea5e26409d27': 'radio tracklist',
    '3110876715756af4': 'content list (no outputs)', '96a8381300bb324e': 'characters', 'fe2a2aafb37e2463': 'social follow',
    '587765de85fce63c': 'content (no outputs)', 'cda832e2e5e4bec6': 'content tag branch', '5b5fb3449de98c07': 'conversation pass/fail',
    '8bc1ed564994ce54': 'key branch', '3b9bf9ead06717c1': 'script key', '6ed504043f38198d': 'tutorials', '9fbbadd61552dc31': 'help text',
    '61a532d5107267d4': 'feed (messages/articles)', 'ce3f76348cf58517': 'task', '86ea4bc735b566c9': 'buildings',
    '0a09362ee26b1d60': 'game shape', '72d5b19ecf23049c': 'content list (completed)', 'e3f0759d28b5f6a0': 'switch conversation',
    '9d0a8bb4aea6be69': 'content (continue)', '49269997b11e4efd': 'message with reply (usedefaultcancelreply)',
    'b23d20907371556a': 'radio tracklist', '16a2ba4ba3d0c830': 'content, 3 results', 'dd9259e492d89acc': 'enterprise status / tip',
    '87876b39932b9263': 'shop name', 'd6a4221db182323a': 'achievement', '199510138cab7541': 'message id', '04d9f8ecb1ded448': 'duration',
    'bb9aaa1419475fd7': 'amount', 'b41c7b269b7295ea': 'task tip', 'a1726db35ac09fc1': 'award', 'cb2e34cdc366e49a': 'social account status',
    'f05743e8f22560af': 'contact', 'b5dacfe62a7d6ea8': 'content, 5 results', 'da783ed1c652dd46': 'map content (forcevisible/pulsepoi)',
    '796697aa191abd2f': 'photo album image', '3a48571f839379a0': 'content, 4 results', 'e27bb851ff398241': '#ff54c96f flag',
}
IDENT = set('objective objectives award awards bankaward inventoryaward contenttag contenttagid completiontag result1tag result2tag result3tag '
            'result4tag result5tag scriptkey key selector articleid articleids newsstoryid conversationroot switchconversationroot '
            'originalconversationroot backupphonecall tipid enterpriseid taskid parenttaskid unlockid poolunlockid collectibleid '
            'gameshapename contentpoolid achievementid messageid heisthash heist tracklistname podcastname entitysetname discoveryid '
            'tutorialids discoveryentries entityinteraction entityinteractionidlist ambientinteraction namedkeys vehicleid shopid '
            'weaponunlocks gamecontexts uicontexts outfit datafilename itemtoset group groupids threadhash item collectiblecategory '
            'radiotrackname statitem basestat impoundproperty giver giverid source flag option1 option2 option3 '
            '#0f50ee8c #10f4ae00 #e18f4670 #fceb20bc #d93f455a #3da84347 #a5cc7711 #c590efe3 #e7f9d7b5 #f94aa424'.split())
QUIET = set('commspriority calldirection conversationblock conversationtextblock switchconversationblock originalconversationblock '
            'simname playervoiceprimary playervoiceoptional type'.split())

def load():
    g = {}
    g['A'] = json.load(open(SP + '/a47.json')); g['N'] = g['A']['#e492ee45']
    g['C'] = names_cols.decode(ZMT)
    J = json.load(open(SP + '/m52.json')); g['MSG'] = J['#cc1e1c91']; g['THR'] = J['#058c07f6']; g['PART'] = J['#17657749']
    g['T'], _ = pickle.load(open(SP + '/alltext.pkl', 'rb'))
    g['MT'] = {int(k, 16): v for k, v in json.load(open(REPO + '/missiontext.json', encoding='utf-8')).items()}
    H = json.load(open(HERE + '/names_hashes.json'))
    g['NM'] = {h: v['name'] for h, v in H['names'].items()}
    g['TIER'] = {h: v['tier'] for h, v in H['names'].items()}
    g['VAL'] = {int(h, 16): v['name'] for h, v in H['values'].items()}
    g['CT'] = {h: v['name'] for h, v in H['content_types'].items() if v['name']}
    kinds = {e['value']: e['name'] for e in H['enums']['7340cd30']['entries']}
    D = json.load(open(SP + '/dada.json'))
    g['DKIND'] = {k: kinds.get(t['#2210f816'], t['#2210f816']) for k, t in D['#3ed8929d'].items()}
    g['ZD'] = open(ZDATB, 'rb').read()
    ids = {}                                             # extra mission-like ids found by other agents, each re-hashed here
    for f in (SP + '/wf1/mission/mnames.json',):
        if os.path.exists(f):
            try:
                for h, n in json.load(open(f)).items():
                    if isinstance(n, str) and joaat(n) == int(h, 16): ids[int(h, 16)] = n
            except Exception as e: print('skipped', f, e)
    g['IDS'] = ids
    return g

class Namer:
    def __init__(self, g):
        self.g = g; self.gcache = {}
    def pn(self, p): return self.g['NM'].get(p, '#' + p)
    def text(self, v, n=70):
        s = self.g['T'].get(v)
        if s is None: return None
        s = re.sub(r'\s+', ' ', s).strip()
        return s if len(s) <= n else s[:n - 1] + '…'
    def ident(self, v):
        """mission-like id with title, or None"""
        g = self.g
        if v in g['MT']: return '%s "%s"' % (g['MT'][v][0], g['MT'][v][1])
        if v in g['IDS']:
            t = self.text(v, 40); return g['IDS'][v] + (' "%s"' % t if t else '')
        return None
    def guid(self, x):
        """content object: (type word or #hash, id / title / #hash) or None when the GUID is not in the database"""
        if x in self.gcache: return self.gcache[x]
        r = None
        if x != '0' * 32:
            o = self.g['ZD'].find(bytes.fromhex(x))
            if o >= 0:
                name, typ = struct.unpack_from('<II', self.g['ZD'], o + 16)
                tw = self.g['CT'].get('%08x' % typ, '#%08x' % typ)
                nm = self.ident(name)
                if nm is None:
                    t = self.text(name, 50); nm = ('"%s" #%08x' % (t, name)) if t else self.g['VAL'].get(name) or '#%08x' % name
                r = (tw, nm)
        self.gcache[x] = r; return r
    def thread(self, th):
        g = self.g; e = g['THR'].get(th)
        if e:
            t = self.text(int(e['#f05e8382'], 16), 40)
            if t: return '"%s"' % t
        ps = [g['VAL'].get(int(x, 16), '#' + x) for x in g['PART'].get(th, [])]
        ps = [p.replace('player_', '') for p in ps]
        return (g['VAL'].get(int(th, 16)) or '+'.join(ps) or '#' + th)
    def msg(self, v):
        """message registry entry -> short description, or None"""
        g = self.g; e = g['MSG'].get('%08x' % v)
        if not e: return None
        t = self.text(int(e['#cde429dd'], 16)) or self.text(v)
        snd = g['VAL'].get(int(e['#9b39cadb'], 16), '#' + e['#9b39cadb']).replace('player_', '')
        s = 'msg %s from %s in %s' % ('"%s"' % t if t else '#%08x' % v, snd, self.thread(e['#8cb8773d']))
        lk = int(e['#a3a8a292'], 16)
        if lk:
            i = self.ident(lk)
            if i: s += ' [linked %s]' % i
        return s
    def hashval(self, v, prop, full=True):
        """rendered value of a hash-typed property; full=False -> None unless it carries a name"""
        g = self.g
        if v == 0: return '0' if full else None
        m = self.msg(v)
        if m: return m
        i = self.ident(v)
        if i: return i
        if v in g['VAL']: return g['VAL'][v]
        t = self.text(v)
        if t is not None: return '"%s"' % t
        return '#%08x' % v if full else None
    def value(self, kind, prop, v):
        k = KIND[kind]
        if k == 'hash': return self.hashval(v, prop)
        if k == 'hashes': return '[' + ', '.join(self.hashval(x, prop) for x in v[:6]) + (', +%d more' % (len(v) - 6) if len(v) > 6 else '') + ']'
        if k == 'guid':
            r = self.guid(v); return '%s %s {%s}' % (r[0], r[1], v) if r else ('none' if v == '0' * 32 else '{%s} (not in the content database)' % v)
        if k == 'guids':
            rs = [self.guid(x) for x in v]
            return '[' + '; '.join(('%s %s' % r) if r else '?' for r in rs[:6]) + ('; +%d more' % (len(v) - 6) if len(v) > 6 else '') + ']'
        if k == 'ints': return json.dumps(v[:8])[:-1] + (', +%d more]' % (len(v) - 8) if len(v) > 8 else ']')
        return json.dumps(v) if not isinstance(v, str) else v

def cond_summary(nm, cprops):
    """one short phrase for a condition from its named properties"""
    p = cprops
    def hv(name): return p.get(name)
    if 'seconds' in p and 'minutes' in p and 'hours' in p and 'days' not in p:
        return 'timer %sh%sm%ss' % (p['hours'], p['minutes'], p['seconds'])
    if 'days' in p and 'hours' in p: return 'game time %sd%sh%sm' % (p['days'], p['hours'], p.get('minutes', 0))
    if 'starthour' in p: return 'time of day %02d:%02d-%02d:%02d' % tuple(int(p.get(x, 0)) for x in ('starthour', 'startminute', 'endhour', 'endminute'))
    return ', '.join('%s=%s' % kv for kv in p.items())

def build(g):
    N, C, nm = g['N'], g['C'], Namer(g)
    # node properties: name -> rendered; enum props stored as int + hash are merged into one entry
    P = defaultdict(dict); RAW = defaultdict(dict)
    for kind, cols in C['store1'].items():
        for p, per in cols.items():
            for k, v in per.items(): RAW[k][(kind, p)] = v
    CP = defaultdict(dict)
    for kind, cols in C['store2'].items():
        for p, per in cols.items():
            for k, v in per.items(): CP[k][(kind, p)] = v
    def merge(raw):
        out = {}
        for (kind, p), v in sorted(raw.items(), key=lambda x: (x[0][1], x[0][0] != '16262cbf')):
            name = nm.pn(p)
            if kind == 'b9d2406c' and ('16262cbf', p) in raw:
                if raw[('16262cbf', p)] != v: out[name] = '%s (%d)' % (out[name], v)        # enum: name (numeric value)
                continue
            out[name] = nm.value(kind, p, v)
        return out
    nodes = {}; names = {}
    tstat = defaultdict(lambda: dict(n=0, ports=Counter(), props=Counter(), conds=Counter()))
    cstat = defaultdict(lambda: dict(n=0, props=Counter(), hosts=Counter()))
    for k, n in N.items():
        nid = '%08X' % int(k); t = n['#3165b05d']
        props = merge(RAW.get(k, {}))
        conds = []
        for i, c in enumerate(n['#e7a3009e']['#e7a3009e']):
            cp = merge(CP.get('%016x' % ((int(k) << 32) | i), {}))
            conds.append(dict(t=c['#3165b05d'], p=cp))
            cs = cstat[c['#3165b05d']]; cs['n'] += 1; cs['hosts'][t] += 1
            for pp in cp: cs['props'][pp] += 1
        outs = {}
        for port, l in n['#d9000d42']['#dfa67420'].items():
            outs[g['NM'].get(port, '#' + port)] = [['%08X' % x for x in l['#50c89589']], ['%08X' % x for x in l['#d8cbfcd9']]]
        rec = dict(t=t, o=outs)
        if props: rec['p'] = props
        if conds: rec['c'] = conds
        if n['#d9000d42']['#b5184450'] != 1: rec['m'] = n['#d9000d42']['#b5184450']
        if k in g['DKIND']: rec['k'] = g['DKIND'][k]
        nodes[nid] = rec
        ts = tstat[t]; ts['n'] += 1
        for p in outs: ts['ports'][p] += 1
        for p in props: ts['props'][p] += 1
        for c in conds: ts['conds'][c['t']] += 1
        # ---- labels
        lab = []
        raw = RAW.get(k, {})
        for (kind, p), v in sorted(raw.items(), key=lambda x: (KIND[x[0][0]] not in ('guid', 'guids'), x[0][1])):
            name = nm.pn(p); kk = KIND[kind]
            if kk == 'guid':
                r = nm.guid(v)
                if r: lab.append('%s: %s %s' % (name, r[0], r[1]))
            elif kk == 'guids':
                rs = [r for r in (nm.guid(x) for x in v) if r]
                if rs: lab.append('%s: %s' % (name, '; '.join('%s %s' % r for r in rs[:3]) + ('; +%d more' % (len(v) - 3) if len(v) > 3 else '')))
            elif kk in ('hash', 'hashes'):
                if name in QUIET: continue
                vs = v if kk == 'hashes' else [v]
                rs = [nm.hashval(x, p, full=name in IDENT) for x in vs]
                rs = [r for r in rs if r and r != '0']
                if rs: lab.append('%s=%s' % (name, '; '.join(rs[:3]) + ('; +%d more' % (len(rs) - 3) if len(rs) > 3 else '')))
            elif kk == 'ints': lab.append('%s=%s' % (name, nm.value(kind, p, v)))
            elif name == 'activationsrequired' and v != 1: lab.append('activationsrequired=%d' % v)
            elif name in ('timeofday', 'durationsecs', 'amount', 'duration') and kk == 'int': lab.append('%s=%d' % (name, v))
        if conds:
            lab.append('when ' + ' & '.join(cond_summary(nm, c['p']) or '#%s' % c['t'][:8] for c in conds))
        names[nid] = dict(type=t, labels=lab)
    types = {}
    for t, s in sorted(tstat.items(), key=lambda x: -x[1]['n']):
        types[t] = dict(n=s['n'], nick=NICK.get(t), ports=dict(s['ports'].most_common()), props=dict(s['props'].most_common()),
                        conditions=dict(s['conds'].most_common()))
    ctypes = {t: dict(n=s['n'], props=dict(s['props'].most_common()), on_node_types=dict(s['hosts'].most_common(6)))
              for t, s in sorted(cstat.items(), key=lambda x: -x[1]['n'])}
    return names, nodes, dict(node_types=types, condition_types=ctypes)

if __name__ == '__main__':
    g = load()
    names, nodes, types = build(g)
    assert len(names) == 13339 and all(re.fullmatch(r'[0-9A-F]{8}', k) for k in names)
    # every link target must be a node
    bad = sum(1 for r in nodes.values() for l in r['o'].values() for x in l[0] + l[1] if x not in nodes)
    assert bad == 0, bad
    json.dump(names, open(HERE + '/nodenames.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    json.dump(dict(nodes=nodes, nick={t: v['nick'] for t, v in types['node_types'].items() if v['nick']}),
              open(HERE + '/names_graph.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(types, open(HERE + '/names_types.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    nl = sum(1 for v in names.values() if v['labels'])
    print('nodes', len(names), 'with at least one label', nl, 'labels', sum(len(v['labels']) for v in names.values()))
    print('label-less nodes by type', Counter(v['type'][:8] for v in names.values() if not v['labels']).most_common(12))

# Builds flowfacts.json: the reconciled story-flow facts of the 2026-12-01/02 offline workflow.
# Counts / ports / seen-active come from the data; meanings and statuses are hand-written from the verified
# findings (findings/*.md, verdicts in SP/wf1/verdicts). Usage: python flowfacts_build.py <SP>
import json, os, sys, collections
SP = sys.argv[1] if len(sys.argv) > 1 else '.'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SP)
import flowsum

A = json.load(open(os.path.join(SP, 'a47.json')))['#e492ee45']
D = json.load(open(os.path.join(SP, 'dada.json')))['#2043f8dd']
NT = json.load(open(os.path.join(HERE, 'names_types.json'), encoding='utf-8'))['node_types']

PORTS = {'e1c0e231': 'pass', '894a7a12': 'fail', '362e5b2f': 'completed', '84b14d71': 'activated', '19759604': 'unlocked',
         '304d4edd': 'continue', '44db7dcc': 'read', 'aa19692e': 'received', 'bc3baa01': 'option1', 'ce764e76': 'option2',
         '35749c75': 'option3', '46dd3f46': 'option4', 'f9c1a50c': 'option5'}
MASK = {'read': 0x1, 'option4': 0x2, 'received': 0x4, 'unlocked': 0x8, 'continue': 0x10, 'option3': 0x20, 'completed': 0x40,
        'activated': 0x80, 'fail': 0x100, 'option1': 0x200, 'option2': 0x400, 'pass': 0x800, 'option5': 0x1000}

# behaviour classes: Table A of findings/branch.md (output of branch_behaviours.py)
BEH = {}
for l in open(os.path.join(HERE, 'findings', 'branch.md'), encoding='utf-8'):
    if l.startswith('node '):
        f = l.split('|')[0].split()
        BEH[f[1][:8]] = dict(dataType=f[3], behaviour=f[4], base=f[5], execute=f[6], applyPort=f[7])

# seen active: every save dump, lf-live, live rounds
seen = set(int(x, 16) for x in open(os.path.join(SP, 'lf-live.txt')).read().split())
for r in json.load(open(os.path.join(SP, 'live-rounds.json'))): seen |= set(r['before']) | set(r['after'])
for l in open(os.path.join(SP, 'flow', 'index.txt')):
    try: seen |= set(s[0] for s in flowsum.load(l.split()[0])['steps'])
    except Exception: pass
for l in open(os.path.join(SP, 'vclog-copy.txt'), encoding='utf-8', errors='replace'):  # 'flow active' listing lines
    w = l.split('] ', 1)[-1].split()
    if len(w) > 3 and all(len(x) == 8 for x in w):
        try: seen |= set(int(x, 16) for x in w)
        except ValueError: pass

C = 'confirmed'; U = 'unverified'
INSTANT10 = ['8c92cd03', '887a8613', '62b83456', '0a09362e', 'a1726db3']  # f_31cf2b types present in the graph
CUR = {  # type -> (role, waitsFor, autoCompletes, status, {property: meaning})
 'a46faa0e': ('gate / pass-through', 'its components (timer 8e38e8ea, clock 1bb642a2, player-in-area 54beaf53, others not decoded); without components (native _0x5200D00C0C67AB21 false) it never becomes active', 'true without components; with components when the component condition holds', C, {}),
 'd65a6753': ('N-of-M merge (names file calls it "join")', 'count >= ced85689; ced85689<=1 and no components: instant, never active, finished if max>1', True, C, {'ced85689': 'activationsrequired = threshold N'}),
 '1868b8dd': ('AND-join (names file calls it "merge")', 'count == max (#b5184450 = list-A in-degree); posts continue kind 0', 'when all inputs arrived', C, {}),
 '35d4c724': ('content, 1 result', 'content result event T10152 from the content script', False, C, {'f22c0512': 'content GUID', '6b2d33c9': 'any-result token'}),
 '5ccd7730': ('content, 2 results', 'content result event (code 0 -> option1, 1 -> option2)', False, C, {'f22c0512': 'content GUID', '6b2d33c9': 'any-result token', 'dffe57d6': 'result-1 token', 'd8d93120': 'result-2 token'}),
 '16a2ba4b': ('content, 3 results', 'content result event', False, C, {'f22c0512': 'content GUID', '320f66aa': 'result-3 token'}),
 '3a48571f': ('content, 4 results', 'content result event', False, C, {'f22c0512': 'content GUID', 'b071b9a5': 'result-4 token'}),
 'b5dacfe6': ('content, 5 results', 'content result event', False, C, {'f22c0512': 'content GUID', '6f85d81e': 'result-5 token'}),
 '587765de': ('content switch (no outputs)', 'nothing: switches content on, adds GUID to the saved ContentId set, exits', True, C, {'f22c0512': 'content GUID'}),
 '23bc0e20': ('activity-result gate', 'native _0x91F71D5FF7D9FD87(370f752a, guid, 47cd519f) true; else Deferred', 'true if the activity result is already recorded', C, {'f22c0512': 'activity content GUID', '370f752a': 'arg 0', '47cd519f': 'result kind (finished/first/third/failed/dnf/passed_bronze)'}),
 '8bc1ed56': ('flag test ("key branch")', 'nothing when it has no components (60/69); with component 3e86e6a0 (9/69) it can stay active (live: 20B74C80, 6D82277F)', 'true without components', C, {'e9806307': 'flag key (ScriptContentPersistent bool list #7e28a2a9, matched by id)'}),
 'cda832e2': ('token test ("content tag branch")', 'nothing when no components (46/80); 34 carry bfbf7648 / 52b05455 / f3c54a39 and can wait', 'true without components', C, {'6e4a88bf': 'token = content tag (ContentTags block 8496351d)'}),
 '97c56bbe': ('instant multi-port branch', 'nothing seen; port chosen by game state (live: option1)', True, U, {}),
 'dd87b432': ('persistent holder / tag (FlowChapterN markers)', 'stays active until terminated over list B (posts port 0 kind 1)', False, C, {'7bf6dc5f': 'tag hash; token present while held (save diffs, not code)'}),
 '86ea4bc7': ('persistent holder (buildings)', 'stays active until terminated', False, C, {}),
 'e3f0759d': ('persistent holder (switch conversation)', 'stays active until terminated', False, C, {}),
 'cb860fb0': ('persistent holder', 'stays active until terminated', False, C, {}),
 '6ed50404': ('instant (tutorials)', 'nothing', True, C, {}), '96a83813': ('instant (characters)', 'nothing', True, C, {}),
 '61a532d5': ('instant (feed)', 'nothing', True, C, {}), '9d0a8bb4': ('instant (content continue)', 'nothing', True, C, {}),
 '0e6afcf9': ('instant', 'nothing', True, C, {}),
 '599aa6bd': ('one-way text message', 'delivery scheduler (30 s spacing, window, sender within 30 m); 2 nodes (0c00c098=1) need the player to read; seen active in console listings (E913B090), never in a save', 'true except 0c00c098=1', C, {'6b48279f': 'message body label = registry key', '92f87ad5': 'priority (deliveredsilently / high / low ...)', '0c00c098': 'needs player read'}),
 'cb534cdb': ('text with replies', 'received kind 1 (self, on delivery); read kind 1 and option1/2 kind 0 need the player', 'received: true; option: player', C, {}),
 '49269997': ('text with reply (default cancel reply)', 'as cb534cdb', 'received: true; option: player', C, {}),
 'b72f3453': ('social post', 'post publish stamp; resume code not found; seen active only with components', 'true (0c00c098=1: player views)', U, {}),
 'fea4e5f0': ('token writer', 'nothing: writes 6e4a88bf as content tag, continue at once', True, C, {'6e4a88bf': 'token written (FlowChapterNComplete etc.)'}),
 '933d1311': ('flag setter', 'nothing: flag e9806307 := 1e720953, continue (save-diff evidence, code not read)', True, U, {'e9806307': 'flag key', '1e720953': 'value'}),
 '9fbbadd6': ('help text', 'nothing', True, C, {}),
 'ce3f7634': ('task (holder)', 'until cancelled through a link', False, C, {}), 'cb62622b': ('objective line (holder)', 'until cancelled', False, C, {}),
 'b41c7b26': ('task tip (holder)', 'until cancelled', False, C, {}), 'dc632779': ('config selector (holder)', 'until cancelled', False, C, {}),
 '31108767': ('content-id holder', 'until cancelled (switches its content ids off then)', False, C, {}),
 '2b21ea5e': ('radio tracklist', 'nothing', True, C, {}), 'b23d2090': ('radio tracklist', 'nothing', True, C, {}),
 '87876b39': ('shop name', 'nothing', True, C, {}), '97d8d62d': ('content list', 'nothing', True, C, {'fcd7c832': 'ignoreOnSkip'}),
 'f5daaedb': ('news story', 'nothing', True, C, {}), 'fe2a2aaf': ('social follow', 'nothing', True, C, {}),
 'b4be0e40': ('news article', 'nothing', True, C, {}),
 '3b9bf9ea': ('script-key poll', 'T3960.s0(scriptKey) true, polled every 1.2 s', 'when the script key is set', C, {}),
 '8ea8f71f': ('objective', 'not decoded (stays active in saves with mask unlocked|activated; exit ports completed/fail)', 'unknown', U, {'1abb5826': 'objective id (shared id space with m52 #a3a8a292; 13 are script program hashes)', '98bab591': 'unlock', 'e64e0807': 'activate'}),
 '0ade31df': ('objective list (3 nodes)', 'not decoded; matched by the story-side jump caller', 'unknown', U, {}),
 '2f5a98ef': ('phone call', 'not decoded (delivery window deliverystarthour..deliveryendmin; 4 on the chapter-1 chain)', 'unknown', U, {}),
 'f05743e8': ('contact', 'seen waiting once (14B98790, Lab Fees save)', 'unknown', U, {}),
}
for t in INSTANT10:
    CUR[t] = ('instant, never active (f_31cf2b list)', 'nothing: continue fires at once, node is not finished', True, C, {})
# behavtable (2026-12-02): types decoded from their Execute code (findings/behavtable.md). Verifier re-read (behavtable/C6):
# 8bc1ed56, cda832e2, 97c56bbe, 933d1311, 4920affc and the at-once branch of 8ea8f71f -> confirmed; the rest stays U.
CUR.update({
 'a4a8db73': ('entity interaction (entityinteraction, exhaust)', 'player interacts with the entity (T13364 interaction events -261322194 / -414525413), then completed kind 0', False, U, {}),
 '72d5b19e': ('content launcher (contentids)', 'launches its content ids (T15439.s10 with callback f_2ded85), completed kind 0 when they finish', False, U, {}),
 '5b5fb344': ('conversation', 'Deferred until the conversation ends: pass or fail kind 0', False, U, {}),
 'b891afdc': ('game / UI context holder (gamecontexts, uicontexts)', 'holds (PostEvent port 0 kind 1) until cancelled', False, U, {}),
 '40836152': ('holder (#d93f455a)', 'holds (port 0 kind 1) until cancelled', False, U, {}),
 'e49121b9': ('script-key holder (scriptkey)', 'calls T3960.s0(key), result ignored, Execute again every 1.2 s: never exits by itself', False, U, {}),
 '35a6102b': ('social post action check', 'Deferred until the post action happened, then continue kind 0', False, U, {}),
 '5a8957fa': ('holder', 'holds (port 0 kind 1) until cancelled', False, U, {}),
 '3d9916a2': ('persistent-character holder', 'creates the persistent character (retry 800 ms), then holds (port 0 kind 1)', False, U, {}),
 '9e78a805': ('holder', 'holds (port 0 kind 1) until cancelled', False, U, {}),
 'f05743e8': ('contact (holder)', 'holds (port 0 kind 1) until cancelled', False, U, {}),
 '97c56bbe': ('character branch', 'nothing: option1 if character == 0, else option2 if native _0x39740738427EBD93(persistent character) else option1', True, C, {}),
 '933d1311': ('flag setter', 'nothing: f_979d38(flag key +0, value u8 +4) then continue kind 0 (code read; behavtable/C6 confirmed)', True, C, {'e9806307': 'flag key', '1e720953': 'value'}),
 '8ea8f71f': ('objective', 'completed kind 0 at once if the objective is already complete (T6287.s9) or has no instance; fail kind 0 if failed (T6287.s10); else Wait+kind1 firing unlocked (data +0) / activated (data +1) and later completed / fail kind 0 from the objective system', 'only if the objective is already complete', U, {'1abb5826': 'objective id', '98bab591': 'unlock', 'e64e0807': 'activate'}),
 '2f5a98ef': ('phone call', 'Deferred on the comms scheduler T5607 (s4 / s8 / s10), continue kind 0 when the call is done', False, U, {}),
 '17ccc125': ('award (async)', 'Execute starts a task and returns T4869 {node, task}: posts the task result port (continue) when the task ends; never seen active', 'when the task ends (seen: at once)', U, {}),
 '04d9f8ec': ('duration setter', 'nothing: f_2e45fa(durationsecs), continue kind 0', True, U, {}),
})

# ---- EXEC: what Execute does, per type (behavtable_exec.py reads the code; EXEC_HAND = reading of the listings) ----
# mode: pass (runner pass-through), instant (posts `ports[0]` kind 0 at once), branch (posts one of `ports` at once,
# rule = `rule`), async (T4869: posts the task's port when the task ends; never seen active), soon (waits for a game-side
# event that needs no player: delivery scheduler, publish stamp), wait (waits for the player / a mission / the world),
# hold (posts port 0 kind 1: stays active until cancelled through a list-B link), merge / and (library T18648 / T27261).
# kind1 = ports fired with kind 1 on activation (node stays). Any node with components is first HELD by the executor
# until every component condition holds (see COMPONENTS); then Execute runs.
sys.argv = [sys.argv[0], SP]
import behavtable_exec as BX
EXEC_HAND = {  # type: (mode, ports, rule, kind1)
 '8bc1ed56': ('branch', ['option1', 'option2'], 'option2 iff flag e9806307 is stored and true (f_46c2cd on ScriptContentPersistent)', []),
 'cda832e2': ('branch', ['option1', 'option2'], 'option2 iff token 6e4a88bf is a defined value of enum 48391b87:T2158 (builtin[41].m5) and present (_0xD0D3FDB70A5FEE95)', []),
 '97c56bbe': ('branch', ['option1', 'option2'], 'option2 iff character != 0 and _0x39740738427EBD93(persistent character)', []),
 '770aec34': ('branch', ['option1', 'option2'], 'game state (not decoded)', []),
 '74a2f7b1': ('branch', ['option1', 'option2', 'option3', 'option4', 'option5'], 'selection strategy (not decoded)', []),
 '599aa6bd': ('soon', ['continue'], 'delivery scheduler; 0c00c098=1 (2 nodes): the player must read', []),
 'b72f3453': ('soon', ['continue'], 'post publish stamp T26045.s6, polled 1.2 s; 0c00c098=1: the player must view', []),
 '9fbbadd6': ('instant', ['continue'], 'blocking=0 on all 62 nodes', []),
 'd6a4221d': ('soon', ['continue'], 'challenge goal poll every 1 s', []),
 'cb534cdb': ('wait', ['option1', 'option2', 'option3', 'fail'], 'player reply; received kind 1 on delivery (self), read kind 1', ['received']),
 '49269997': ('wait', ['option1', 'fail'], 'player reply; received kind 1 on delivery (self)', ['received']),
 '4c464ec6': ('wait', ['option1', 'fail'], 'player reply (T3608)', ['received']),
 '8ea8f71f': ('wait', ['completed', 'fail'], 'objective completed / failed (T6287); completed at once if already complete or no instance', ['unlocked', 'activated']),
 'e49121b9': ('hold', [], 'Execute re-run every 1.2 s, never posts', []),
 'a4a8db73': ('wait', ['completed'], 'player entity interaction: callback f_2c29aa posts completed kind 0 on interaction events', []),
 '72d5b19e': ('wait', ['completed'], 'launches its contentids (T15439.s10, callback f_2ded85); completed kind 0 when they end', []),
 '4920affc': ('instant', ['completed'], 'ambient interaction: unlockonly = 1 on all 4 nodes -> T22555.s7(id, 1) and completed kind 0 at once; Deferred until the interaction only if T22555.s6(id) is already true or unlockonly = 0', []),
 '587765de': ('instant', [], 'switches its content on and ends (no outputs)', []),
 'a46faa0e': ('pass', ['continue'], 'typed v6 returns continue; runner pass-through without components', []),
}
def exec_of(t, e):
    if t in EXEC_HAND:
        m, ports, rule, k1 = EXEC_HAND[t]
    elif t in ('d65a6753', '1868b8dd'):
        m, ports, rule, k1 = ('merge' if t == 'd65a6753' else 'and'), ['continue'], 'library behaviour (runner rules R7 / R8)', []
    elif e['shape'] == 'simple':
        rp = sorted(set(e['returns']) - {'0'})
        if e['computed'] and not rp:
            xm, xf = BEH[t]['execute'].split(':')   # the wrapper builds T4869 {node, task} instead of PostEvent
            async_ = any('T4869' in l for l in BX.lst(xm).body(int(xf[2:], 16)))
            m, ports, rule = ('async' if async_ else 'instant'), [], 'port computed at run time'
        elif len(rp) == 1: m, ports, rule = 'instant', rp, 'typed v6 returns a constant port'
        else: m, ports, rule = 'branch', rp, 'not decoded'
        k1 = []
    else:
        cmds = {c for c, d in e['commands']}
        exits = sorted({d.split()[0][5:] for c, d in e['commands'] if c == 'PostEvent' and d.endswith('kind=0') and not d.startswith('port=0 ')} - {'?'})
        holds = any(c == 'PostEvent' and d == 'port=0 kind=1' for c, d in e['commands'])
        if cmds & {'Deferred', 'Wait+kind1', 'Retry+kind1'} or (cmds & {'Delay'} and exits): m, rule = 'wait', 'Deferred / Delay: waits for an event (see findings)'
        elif holds: m, rule = 'hold', 'PostEvent(port 0, kind 1): stays active'
        elif exits: m, rule = 'instant', 'posts kind 0 at once'
        else: m, rule = 'wait', 'no command found by the scanner'
        ports, k1 = exits, []
    return dict(mode=m, ports=ports, rule=rule, kind1=k1, shape=e['shape'], entry=e['entry'],
                commands=['%s %s' % cd for cd in e['commands']])
XT = BX.table()
EXEC = {t: exec_of(t, e) for t, e in XT.items() if e['kind'] == 'node'}
COMPONENTS = {  # component type: (waits until, how; read from slot 4 = T14883.s0 Start; T4668 = poll, T16511 = event)
 '8e38e8ea': 'timer: hours/minutes/seconds of running time elapsed (persistent timer T15724; poll 2500 ms; 0 = at once)',
 '1bb642a2': 'game clock: days/hours/minutes of in-game time elapsed (T15724 + VI_GET_CLOCK_EPOCH_SECONDS; poll 2500 ms)',
 '54beaf53': 'player inside game shape gameshapename (VI_IS_POINT_IN_AREA on player coords; poll 2500 / 5000 ms)',
 '915fdf59': 'time spent outside game shape (persistent timer; VI_IS_POINT_IN_AREA)',
 '1d7e06dc': 'clock time within starthour:startminute .. endhour:endminute (GET_CLOCK_HOURS / MINUTES; poll 2500 ms)',
 'b18b520f': 'player character == character (VI_GET_PLAYER_CHARACTER_HASH; event on switch)',
 '52b05455': 'value #e18f4670 NOT contained in a set held by its service (b6cb0ceb:T58.s25; event on add / remove; 22 distinct values, not named)',
 '04d39f78': 'token contenttagid PRESENT (_0xD0D3FDB70A5FEE95; event on token change; undefined enum value: never)',
 'f3c54a39': 'token contenttagid ABSENT (_0xD0D3FDB70A5FEE95 == 0; event on token change)',
 'bfbf7648': 'entitlement entitlementid owned (_0x2C61FA994B5D7377; else subscribes and waits)',
 '3e86e6a0': 'content contentid NOT running: no instance (T15439.s9), or state T10992.s3 not 1/2; foregroundonly: not in foreground (T10992.s4); poll 1000 ms',
 'fa28d8ab': 'objective state (T22458.s18 / s0), poll 1000 ms',
 '3ca0f5d9': 'service T20138 state (s0 / s2 / s8), event-based; meaning not decoded',
}

types = collections.defaultdict(lambda: dict(count=0, outputs=collections.Counter(), seenActive=0, autoFireFlagged=0, withComponents=0))

for k, n in A.items():
    t = n['#3165b05d'][:8]; e = types[t]; e['count'] += 1
    for p in n['#d9000d42']['#dfa67420']: e['outputs'][PORTS.get(p, p)] += 1
    if int(k) in seen: e['seenActive'] += 1
    if D.get(k, {}).get('#730a7cfe'): e['autoFireFlagged'] += 1
    if n['#e7a3009e']['#e7a3009e']: e['withComponents'] += 1
nodeTypes = {}
for full, nm in sorted(NT.items(), key=lambda kv: -kv[1]['n']):
    t = full[:8]; e = types[t]; cur = CUR.get(t)
    nodeTypes[t] = dict(full=full, count=e['count'], nick=nm['nick'], role=cur[0] if cur else None,
        waitsFor=cur[1] if cur else 'unknown', autoCompletes=cur[2] if cur else 'unknown', status=cur[3] if cur else 'not decoded',
        outputs=dict(e['outputs']), properties=cur[4] if cur else {}, propertyNames=nm['props'], components=nm['conditions'],
        withComponents=e['withComponents'], seenActive=e['seenActive'], autoFireFlagged=e['autoFireFlagged'],
        behaviourClass=BEH.get(t), exec=EXEC.get(t))

rules = [
 ('R1', 'PostNodeEvent(node, kind, port) on a node that is not active is ignored (f_7B7D8D 0x7b7da8).', C),
 ('R2', 'kind 0: exit (removed, NOT finished). kind 1: stay active. kind 2: stay while count < max, else exit. kind 3: if mask==0 and port==0 as kind 2; else exit, and add to finished only if count < max.', C),
 ('R3', 'Then a non-zero port fires at most once per activation: if its bit (see portMaskBits) is already in the node mask nothing happens, else the bit is set and the port fires (also after exit).', C),
 ('R4', 'Fire(node, port): every list-A target is activated in list order, then every list-B target not already finished is terminated (f_7ff57f).', C),
 ('R5', 'Activate(t): t in finished -> nothing. t active -> count+1, capped at max (f_31cca1) and its behaviour sees the new count. Type in the f_31cf2b instant list -> continue queued, no active node, not finished. No components and a46faa0e -> continue queued, never active. No components, d65a6753, ced85689<=1 -> continue queued, never active, added to finished when max>1. Otherwise new ActiveNode(count 1, mask 0, max #b5184450) -> executor creates its components and, unless held, runs Execute.', C),
 ('R6', 'Terminate(b) (f_7b84ee): b is added to finished. Every node below b over list A (declared ports; d65a6753 merges are neither entered nor touched) is removed from in-progress; it is added to finished ONLY if it is a 1868b8dd join or has a pending link signal (+160). Cancelled behaviours run their cancel handler (flag 2).', C),
 ('R7', 'd65a6753 that waits (components or N>1): mask>0 -> post port 0 kind 3; count < N -> wait; else post continue kind 3 (=> finished when count < max).', C),
 ('R8', '1868b8dd: count < max wait; count == max post continue kind 0 (not finished).', C),
 ('R9', 'max activations = #b5184450 = list-A in-degree on all 13,339 nodes; in-degree > 1 only on d65a6753 and 1868b8dd.', C),
 ('R10', 'Per-type Execute outcome: see nodeTypes (waitsFor/autoCompletes). Content: on result code c (first only) -> result c+1 -> tokens written, content switched off, post completed (35d4c724, result 1 only) / option(c+1) with kind 0. Conditions 8bc1ed56 / cda832e2 answer at once only without components.', C),
 ('R11', 'Load: in-progress records -> ActiveNode(count, mask, restored flag 8), replayed 100 per tick (5 when runner+128) through the same OnNodeActivated path: components are created anew (timers restart), Execute runs again (content switched on again). Unknown ids are skipped; finished and count<=max are not checked. Finished list restored as saved.', C),
 ('R12', 'Hold rule (08d17348 f_7a5b67; inlined copy in T12027.v11 f_8d6f23 0x8d70b7..0x8d718b; f_8d818a): Execute (f_8d7f50) is NOT run while the node is held. Held = node state flag value 2 is set AND (executor+128 has an entry for the id = at least one component condition unsatisfied, OR restricted mode: byte +8 of the object at executor+24 set, behaviour not T17774, id not in that object set +16). Flag 2 clear -> never held (Execute runs even with unsatisfied components). Flag 2 = T26027.s11 for stateful behaviours (set in f_8d6f23, changed by f_8d7a9b); who sets it for simple types is NOT found in code (saves show a46faa0e with components held, so it is set there). Each component Start (T14883.s0) returns {+0 key, +8 id, +12 satisfied}; unsatisfied keys go into executor+128[id]; when the last one is satisfied (count T4815.s24 == 0) f_8d818a removes the entry and runs Execute only if state bit0 (waiting, set at 0x8d7212) is set and restricted mode does not exclude it, else re-sets bits 5/0. Components = AND.', C),
 ('R13', 'Events queued by pass-through nodes are handled in the same runner tick (simulators assume this; tick budget not decoded).', U),
 ('R14', 'Execute shapes (behavtable/C1): 146 registered behaviours are simple: the wrapper calls typed slot 6 and builds PostEvent T15867(node, port, kind 0) in the same call (134), or returns T4869 {node, task} that posts when the task ends (12; executor f_8d8a86 attaches continuation f_85643f). 69 are stateful (T26027): OnExecute = slot 7 (direct children: T4883 content, T3608 texts) else typed slot 13. Over the 164 graph types: 103 simple, 61 stateful; modes instant 92, hold 28, wait 23, async 10, branch 5, soon 3, pass 1, merge 1, and 1 (nodeTypes[t].exec). A simple node therefore exits in its activation tick unless R12 holds it; async types are simulated as posting at once (observation, not code). Data: of 319 nodes ever seen active none is of an instant / pass / branch / async type without components.', C),
 ('R15', 'Content result side effects (17ca1d94 T4883 f_14823c -> f_299ef -> T5378.s1 on every listener in behaviour field +72): the story completion tracker T1067.v16 (instances 0e8e47d1 T3985 type 1, T6456 type 2) adds ScriptGameCompletion {name hash, type} via T6285.s0 = T5558.v4 f_178527 when the id passes the listener filter (T3985: 132-id whitelist f_109e09) and is not yet recorded; T3985.v7 f_10aa55 then sets stat {702d5a0c, 0, 5b5eeffe} = id (skipped if the stat is invalid or already holds id / 9530ab91). See save.completion.', C),
]

out = dict(
 _about='Reconciled facts of the offline story-flow decode (workflow 2026-12-01/02). Built by flowfacts_build.py from SP data + hand-written meanings; seenActive = nodes of the type in any save in-progress list, lf-live, live rounds or console flow-active listing. status: confirmed = reproduced by independent verifiers or checked by the editor; unverified = plausible, not proven. Sources: findings/*.md.',
 ports=PORTS, portMaskBits={k: hex(v) for k, v in MASK.items()},
 components=COMPONENTS,
 nodeTypes=nodeTypes,
 contentKinds={'303b6e25': 'storymission', '98eb7fe1': 'contactmission', '9258e032': 'charactermission', 'cbde051f': 'flowtask',
  '3e163046': 'activity', '543d81c2': 'hangout', '702a90e5': 'contact', '03574a55': 'contactinteraction', 'dabc6e56': 'contacttip',
  '9b8f9a35': 'secret', '06031d29': 'discoverable', '881750f6': 'puzzle', 'aef8ab2c': 'aftermath',
  '360d78e7': 'switchopportunity (probable)', '59a76cd8': 'switchscene (probable; in exe kind table)', '81b1b9d0': 'storyhub (tier B)',
  '36b5336d': 'activitylaunchhub (tier B)', '042879f4': 'interactiveevent (tier B)', '85e2c250': None, '843a7830': None},
 nodeKinds={'4f485502': 'Normal', '7ff12a93': 'IsDecision (merge anchor)', '506c1c9b': 'IsIncompatible (exclusive choice)', '021f098a': 'IsRoot (0F050DE2)', '7fc5e913': 'IsLeaf'},
 runner=[dict(id=i, rule=r, status=s) for i, r, s in rules],
 jump=dict(
  entry='08d17348 T17881.v12 = IFlowController T17986.s8, code 0x7BC90E (-> f_75b67b -> f_703f7d)',
  arguments='(controller T17881, ISet<int> targets (b6cb0ceb T8699 HashSet; any set behind the T6972/T9224 interfaces probably works), int flags, CancellationToken cell, bool restart) -> Task; result 0 ok, 1 refused / no plan',
  guards=['busy byte controller VM+48 (object +56) -> 1 (StopFlow also does nothing while it is set)', 'IsRunning: state store T15219.s4 = 17ca1d94 T3869.v9 = byte +12 of flow header (save 34a340f1.8ef931f5, true in all 10 dumps) -> 1; call StopFlow T17881.v5 0x38B3B8 first', 'empty target set / null plan -> 1', 'cancelled -> busy cleared, runner started again, 0'],
  chain='T3830.v15 0x77A975 -> f_3e72a1: def/meta load (T28395.s1/s2), solver T24930 -> T20072.v4 f_7c4434 -> f_70b821 -> f_6a3e7d (backward planner over dada), chooser T15386 if flags&2, applier T3813.v8 0x8338DD -> f_82c1d1 -> job T14500 (f_825967: states 0 play plan, 1+4 auto-fire, 2 build active set, 3 target components, 5 done, 6 failed); commit T4540.s2 (runner Initialize), T15219.s24 (flow save block rewritten), notifier T4813.s0; restart: T4540.s9, T15219.s5(1), native _0x22844F89B113115E(1)',
  stateRule='Starts from the ROOT with empty dictionaries; the current flow state is not an input (confirmed). Each played item (plan order, chain members then owner) fires its ports: list-A targets +1 activation; each list-B target b AND everything below b over list A (merges not entered) go to finished (larger than the runner R6 set). Active = activated at least once - finished - played; d65a6753 always kept; T1924 types (8ea8f71f {completed,fail}, 49269997 {option1,fail}, cb534cdb {option1,option2,fail}) kept unless their first exit port fired. count = number of activations, mask = played ports. Save tokens / flags / completions are NOT reset: they keep the source save values.',
  flags={'1': 'none found', '2': 'auto-fire chooser: side nodes fire until a pass fires nothing; never targets, played, finished, dada #730a7cfe=1 (3,662 nodes), or 23bc0e20/35a6102b/b0e83671; merges/joins only at threshold; skipped if a declared port\'s list-B closure holds a target; port = default #ba74bd82 (13 nodes) else first graph port else first declared; T27477 types all declared ports (T1924: one exit port)',
         '4': 'targets\' own components get their skip entry T14883.s1 with options 4 (effect inside components not decoded)', '8..128': 'ApplyPort option bits 16..256 (meaning inside behaviours not decoded)', '256': 'ApplyPort option 512 on played items only',
         'story caller': 30, 'launch caller': '414 or 446'},
  applyPort={'call': 'T24330.s1 at 0x6eef7c (f_6eed91), once per fired port, after T14883.s1 on each component; options 55 (51 last of its type) played / 61 auto-fired with flags 30; result ignored except missing behaviour / unimplemented port fails the jump',
   'content T4883': 'inherited ApplyPort 08d17348 f_5473bd -> T26027.s6 = T4883.v6 f_22ada0 -> f_1ecd5b -> async f_1d5794 (writes the fired port result tokens via _0xDB9375109C264048; only option test: (opts & 4) -> T17927.s0 = T5043.v7 = stat 702d5a0c via GUID lookup; option bits 16..512 untested) -> async f_124bba: exits at 0x124DE7 doing NOTHING if behaviour +64 or +72 is null or the awaited instance T13046.s1(guid) (= 08d17348 T7817.v9 f_665d29) is null; else f_2993a -> T5378.s0 on every +72 listener = T1067.v15 (same completion add + stat as the real result, R15), _0xF7049FB4CE6EA969(id,7) = Discovery 0x80, _0xB3482A05B38622A2(id), next frame _0xD247C0815238CA93(id,1,0). Never switches content off. Structure CONFIRMED; the instance condition is OPEN: f_665d29 returns FromResult(0) at once only when its +60 byte is set or the GUID equals the default value; otherwise it returns the task of a pending T11186 request for that GUID (list +24) or of a new one (T198.s0 directly, or queued by f_60e95a); what that request yields for content that is not running was not traced (editor check 2026-12-02).',
   '599aa6bd': 'message written to the phone as read, no scheduler', 'cb534cdb/49269997': 'written as read, reply = option n; already-delivered unanswered texts untouched; option2/3 also post a command',
   'holders 9fbbadd6 ce3f7634 cb62622b b41c7b26 dc632779 31108767': 'nothing', '97d8d62d': 'switches its content ids on unless ignoreOnSkip', 'fea4e5f0': 'writes its token',
   '8ea8f71f': 'port switch -> setters f_43bb84 / f_43eb66 / f_31d43c / f_1c56c1 (not decoded)', 'conditions, joins': 'not decoded'},
  callers={'A': '08d17348 f_3abcad (step T12584, config T25144 {int[] ids, flags 414|32}), restart 0, launch pipeline 0e8e47d1 T3027 with StopFlow (T2433 false) / StartFlow (T2433 true) steps; ids from property-bag key flowskiptargets = FindNode(objective id) (f_68153e) <- 17ca1d94 T1182 UI feed feedaccept', 'B': '17ca1d94 f_1e0b26 (step T4316, config T21634 {+12 objective id, +16 restart}), flags 30, target = 8ea8f71f node with 1abb5826 == id and unlock/activate set (or 0ade31df list); no producer of T21634 found; does not stop the flow'},
  recipe=dict(status='written, untested in game; values now code-backed (findings/jumpcall.md section 5 + findings/jumpruntime.md "Updated recipe")',
   steps=['run on a live script thread that keeps updating (e.g. the story000 thread); continuations need its frames',
          'find controller by T17881 type-record header (not by [obj+16]==runner alone: T3830 also holds the runner)',
          'StopFlow T17881.v5 0x38B3B8: no-op while busy [obj+56]; else (if controller+49 == 0) api.s10 = T3830.v14 (runner Stop f_31c95d: running +24 = 0, busy token, stop event -> executor T12027.v18 sets +144 = -1; api+72 = 0), then store T15219.s5(false) and native _0x22844F89B113115E(false). api+48 (FlowContext the jump reads) is untouched; afterwards IsRunning (store.s4) is false',
          'target set: rec = type record b6cb0ceb T8699 (+0x6C = 0x000C0022: bit 31 clear -> no override swap, byte +0x6D = 0 -> no init hook); allocate 0x7CD470(&out, rec) as VM case 151 does; init as f_1e0b26; Add per id T8699.v13 0x1EFC10',
          'call 0x7BC90E argc 5 {controller, set, flags 30, token cell 0 (= CancellationToken.None; get_IsCancellationRequested 0x3DF4B10 returns false for 0), restart 1}; returns a Task',
          'poll every frame: done when busy byte [obj+56] is 0 again or task status byte [task+0x12] in 5..7; result 0 ok / 1 refused; do not keep raw pointers across frames'],
   async_='The jump spans many frames: definition load synchronous (FromResult); metadata load synchronous when G_9E25738 != 0 (else queued); solver yields one frame every 8500 iterations; each content ApplyPort waits one frame before _0xD247C0815238CA93 (23 such items for A03CE927); the job runs one handler per applier Update T3813.v7 (0x628E2A -> e435bf6c f_92e13) and the ticker of T3813.v7 was NOT found. Resume (exe): a task with one waiter completed inside the all-threads script loop (0x29ECFF0 sets TLS+0xB28 around 0x3DEC110) resumes INLINE on the completing thread; otherwise it is queued on its owner thread ready list (+0x300..+0x318) and drained only by that thread update 0x3DE1000 -> 0x3DEB730. Confirmed except the ticker and which branch each await takes.',
   launchPipeline='17ca1d94 f_1db8cc runs ONE stage list per run, selected by mode +60 (0..3 -> T2098.s4..s7; starter f_2b9018 sets 0). 0e8e47d1 T3027.v5 = skip step T25144 (restart false) + StartFlow T2433{true}, appended only when flowskiptargets 0x4118ACD2 is present and non-empty; T3027.v7 ends with StopFlow T2433{false}. So the game stops the flow and jumps in separate pipeline runs; which launch runs mode 3 before mode 1 is not found. 414 = 30|128|256, 446 = 414|32: extra ApplyPort option bits 256/512/64, effect unknown.',
   open=['T3813.v7 ticker (who drives the job, how many frames)', 'T7817.v9 instance for content that is not running (decides completion / Discovery / stats on a jump)', 'GC safety of the native-held set', 'G_9E25738 non-zero in a loaded session', 'option bits 64/256/512', 'whether the controller switches off content that was on in the old context (ApplyPort never does)']),
  predictor='jump_plan.py (solverorder version: exact copy of step builder f_3f8899, coverage f_3f81c9, insertion-ordered HashSet / Dictionary iteration b6cb0ceb f_161789 / f_1616a5, rule pick T17801.v4 with .NET 4.5 IntroSort). On the 10 target sets tried it equals the older approximation exactly (rule pick never invoked: DA369267 need 3 is chosen in the 8 save plans but all 6 of its rules are chosen directly); on 4 of 300 random single targets old and new differ (e.g. FCCE16EA, E3E87469). Auto-fire timing (f_80f83b sync vs pending) changes the order of ApplyPort calls only, not active / finished, on all 696 content single targets; the auto-fired set differs on 73087E8F and B3D95257 (extra ApplyPort on 2f5a98ef 8FED20BD). Chooser f_2ff2d4 ignores components (1,926 a46faa0e gates with components and no #730a7cfe can be auto-fired, e.g. player-in-area 62D843FC). Lab Fees waiting content as targets: 222/239 in-progress reproduced with equal counts, +192 extra (58 leave after Initialize, 112 behind auto-fired gates the game still waits at, 110 of them behind 62D843FC, 16 never-in-progress types, 2 Gear Up / Just a Scratch, 3 finished in the save, 1 join), 17 save-only (tool: 9 auto-fired gates, 1 list-B closure 5BA69E28, 7 never activated); 11 8ea8f71f mask differences (0 vs 136/8). MODEL PREDICTION for {A03CE927}, flags 30: 670 plan items + 542 auto-fired, 641 active (577 + 64 played merges kept active), 510 finished; A03CE927 and 4AEDFD61 active (1, mask 0); 8659041E finished; 553AED00 played; {A03CE927,4AEDFD61} and {A03CE927,553AED00} identical; {4AEDFD61} alone leaves A03CE927 inactive (48-input AND-join A23043F8 before 321A9441); adding 8659041E keeps it, FD99277F, 17089703 active. After runner Initialize about 530 active / 551 finished (merge handling uncertain: 20 played merges vanish unfinished, 4 of them finished in the real Lab Fees save). Content plays in planner order (no Clean Up After Donnie; Day Release after Building a Life). State file SP/wf1/solverorder/state_A03CE927.json. Not run in game.'),
 save=dict(
  blocks={'d9851844': 'ScriptFlow', '5299e475': 'ScriptGameCompletion', '8496351d': 'ContentTags (tokens)', 'c5c89169': 'ScriptContentPersistent (flags #7e28a2a9, int keys #0924889d)'},
  header='34a340f1: Version 4099, Id 5b5eeffe, 8ef931f5 = running byte (+12; StartFlow sets, StopFlow clears; true in all dumps; field mapping by order)',
  inProgress='aabfe8db: {e30a73b2 id, fd24cf9c ActivationCount = ActiveNode+12 as i16, 7c27f103 = fired-port mask ActiveNode+20}; runtime flag word not saved; seen masks 0, 136 (8ea8f71f unlocked|activated), 8, 4 (received)',
  finished='e528edb8: FlowContext+24 dictionary; written by R2 kind 3, R5 merge pass-through, R6 list-B target and joins/pending below it, and the context constructor (load, jump); never cleared; sorted by signed id; normal exits (kind 0) are NOT listed; Prologue save has one id 0 entry',
  contentIds='93206268: GUIDs of 587765de nodes that have run (IFlowState.s25, +117 path); 22 after the open-world unlock; no in-progress content GUID is in it',
  completion='ScriptGameCompletion = dictionary of 48391b87 T811 {id, flags} owned by 17ca1d94 T5558 (iface 08d17348 T6285; built once, story000 0x4ff87; save getter f_557af8 / setter f_74a167 registered by T5558.v11 via _0x10440F8E0FE74B32; load fills it through the setter). Only insert: T6285.s0 = f_178527 (GetOrAdd(id).flags |= type; f_557ca5 has that one call site in all 744 programs). Callers: 17ca1d94 T1067.v15 f_41f6b (jump ApplyPort path, filter s4 -> s5(record+16)) / v16 f_4202f (real result path, filter s5(id)) / f_420f3: if filter and not Has(id, type): [type 1: native _0x17B3E5EBDB922FB6] Add(id, type), this.s7(id). Listeners: 0e8e47d1 T3985 (type 1, whitelist f_109e09 = 132 ids; all completion ids of the 10 game-written saves and all 23 chapter-1 mission / task contents of the A03CE927 jump are in it) and T6456 Optional Tasks Completed (type 2, accepts any record unless a content-header flag is set - unverified; no flags-2 entry in any save on disk, every entry has flags 1). T3985.v7 f_10aa55: stat {702d5a0c,0,5b5eeffe} := id (R15); when id = 3c9b93b4 (mtl_wake) it force-adds 9 type-1 ids (e48c934a, 2d7d2164 Lab Fees, 5ae70594 Unwanted Attention, 21d03e4f Hey Arnold!, c8513199 Pipework, 10be4c94 Don Gone, 420623af Recalibration, 0094c57a, eab842ac) with no filter or hook; for 2625203a / 32367abd it adds the Dubious Provenance ids. Other Add: c3607fd5 f_486aa (449725be, type 2). Save diffs: every play step adds exactly one type-1 entry and the stat changes to that id (5 steps). Sorted by signed id.',
  discovery='Discovery FlagState[id] |= 1<<n via native _0xF7049FB4CE6EA969(id, n) (handler 0x3CD8A00 -> 0x3CDC790; n >= 6 -> 0x2F6BD70: record of id in exe map [0x9E25070]/[0x9E25078] -> 0x165EFD0 sets dword rec+0x10 bit n; n == 7 the first time also calls 0x2EFF090). Map = Discovery block by the save handler slot-2 walk (vtable 0x62FAB30, name decrypted at 0x28A3D19) - inferred, serializer not decoded. Saves: only bits 6..10 ever set; 0x80 appears exactly when the content is completed. Writers: jump ApplyPort f_124bba (id, 7); the real-pass caller is NOT found (14 push-7 sites in 3 listings; f_14823c does not call it).',
  statsBus='_0xD247C0815238CA93 (0x4464380) and _0xB3482A05B38622A2 (0x44643D0) only post exe stats-bus messages 0x45 {id, byte, int} / 0x43 {id}; subscribers 0x5730940 (stat 88b7a27f@id result level, 6c7628d0@id time, 3a59f353@id, counters 2c89e9c5) and 0x5734680 (counter reset). No completion / Discovery / content state.',
  tokens='ContentTags: table at [0x9DF7A30] (12-byte entries), tested by _0xD0D3FDB70A5FEE95, added by _0xDB9375109C264048; written by content results, fea4e5f0, held by dd87b432 (data), and by scripts (7 of 16 token changes in 4 passes have no graph writer)',
  flags='ScriptContentPersistent bool list #7e28a2a9 = store 8bc1ed56 reads (match by ids, code link not traced); 12 of 13 flag changes and all int keys in 4 passes have no graph writer',
  header154='b0 | lastMissionIdx<<8 | p(storyPct)<<18 | p(pct2)<<25, p = round(x*1.27) capped 126, 127 if > 99.9995 (0x28BB570)',
  loadReplay='R11: a node written into the in-progress list is re-executed at load (content switched on again, components restarted)'),
 missions=dict(
  record='zdatb 2df2f9204443fc32: 24-byte {GUID, u32 name hash, u32 kind hash} records (interleaved with other data; search by GUID bytes). Name hash = joaat(mission id) = save completion id. CHECKED 2026-12-02: name at GUID+16 equals the new completion id on 3/3 pass transitions; the {name, kind, GUID} reading (mission_content.py comment, mission/C5 verifier) gives wrong ids.',
  offer='an in-progress mission-kind content node (Execute switched its content on and returned Deferred); map/phone label = Tasks table 595bff1ff5668f53.rpf/87b4d574e51be485.zmt entry keyed by name hash, title joaat(id + "_pm") (display path not traced)',
  complete='mission script -> b63fe7d7:f_20055(mission, close, code, reason) -> T10152 {code,a,b} on the instance sink -> 17ca1d94 f_17ae5e: _0xD247C0815238CA93(inst.+56.+64, ev.+8, ev.+4) -> T4917 maps handle to GUID (_0xCF9E785D13044A44) -> T4883 posts port. Needs a running script instance of that content; no native-only route found',
  barePost='PostNodeEvent on a content node moves the flow but writes no result tokens and no completion id (the completion add hangs on the T10152 result path, R15)',
  mtlWake='script motelwakeup 2ac6bea2 (no intro script). Its direct-call closure (186 functions, depth 5; callvirt not followed) reaches no known state-read native except _0xD0D3FDB70A5FEE95: b63fe7d7 f_17cdd tests token 56bddf05 (or virtual T20138.s8) -> mission flag bit 18; 08d17348 f_2b0d6e (via b63fe7d7 f_c48e from f_138 0x14c) tests FlowChapter1 01612dbb, FlowChapter2 63f7f2eb, 35c1167e, 47b03a5c, 98175b29 in order and passes the first present one hash (142fa77f / 629e69cf / e23f7b21 / 9bfaca63 / 83c72575, else 0) to _0x2383CE86E9D52467 (effect not decoded). So a chapter-2 save must drop 01612dbb as well as add 63f7f2eb. 106 unnamed natives (about 55 returning a value) in that closure are not decoded. Token 56bddf05 is held by dd87b432 592610E1, 90 list-A steps after A03CE927.',
  chapterTokens='553AED00 completed -> 0FE54419 continue activates fea4e5f0 5976C7C5 (+b09393b7 FlowChapter1Complete), 14E8343C (+cea793f5), 5FAD5E83 (+d1181256) and holders dd87b432 4AEDFD61 (+63f7f2eb FlowChapter2), E3445B35 (+f5ed0a5f); -> 17089703 continue list B ends holders 8659041E (01612dbb) and FD99277F (b580be59), both live in the Lab Fees save with tokens present. That a dd87b432 end removes its token rests on one observed case (probable).',
  contentNodes=[l.rstrip('\n').split('\t')[:4] for l in list(open(os.path.join(SP, 'wf1', 'names', 'missions_list.tsv'), encoding='utf-8'))[1:]],
  labFeesWaiting={'BE16EF50': 'contactmission com_kbos_colat Unwanted Attention (offer Go See Cal)', '3A0F4AB6': 'contactmission com_kbos_neighb Pipework (offer Collect Mandy\'s Rent)', '6D00A899': 'flowtask d59833e0 (no title)'},
  chapter2={'A03CE927': 'mtl_wake What\'s in the Bag?', '4D0DD718': 'mtl_ambul', '33EE17F7': 'mtl_drive Girls\' Trip', '2485051D': 'mtl_pain', '2C0933CE': 'mtl_mont', 'A0E1218E': 'ho_par_frint', 'AF9FDBBE': 'mtl_cont', 'CDCA69F0': 'mtl_mud', '8C9868E8|898411BC': 'mtl_check Play Nurse (names 030b538d / ea21629b)', '54204C4D|CFF805D4': 'bil_motel Checking Out (23bf8778 / e0f59574)', '79017EDE': 'com_mech_intr Moses via 8ea8f71f, 1abb5826 = joaat(mechanicintro); its content record has no node'},
  chapterMarkers={'FlowChapter1..5 (dd87b432)': ['8659041E', '4AEDFD61', 'B1AB75F7', '277C6B1E', 'B1392FE7'], 'FlowChapterNComplete (fea4e5f0)': ['5976C7C5', '147834F3', '955AE9AF', 'F1BDF914', 'E53DEC41'], 'ch1->ch2': '553AED00 Discharge Time completed -> 0FE54419 (pass-through, 59 targets) + 17089703 (list B ends 8659041E, FD99277F)'}),
 storyChain=dict(
  status='confirmed in the offline model only (two independent re-implementations); no save after Lab Fees exists',
  fromSave='97d0c460 (Lab Fees)', target='A03CE927',
  steps=[dict(content=s['content'], nodes=[n.split()[0] for n in s['nodes']], result=s['required_result'], after=s['after']) for s in json.load(open(os.path.join(SP, 'wf1', 'mapdata', 'chain_lf.json')))['steps'] if 'nodes' in s],
  saveDelta=dict(status='model output (ch2entry_delta.py routes, reproduced by a verifier); not tested in game', completionsAdded=['5ae70594', 'c8513199', '21d03e4f', '617a1865', '2f494854', 'e5a812fe', '07560abe', '3aa96629', 'fe5bfe97', '69342474', 'a4f1724d', '30f17e42', '10be4c94', '420623af', 'bbbbebf6', '1a05c1ab', 'f59bc26a'], completionTotal=27, stat702d5a0c='f59bc26a (last add of the route; route order from the model)', tokens='add 63f7f2eb, b09393b7, cea793f5, d1181256, f5ed0a5f; remove 01612dbb (required by mtl_wake) and b580be59', routeJ='jump flags 30: in progress +471/-69, finished +496, 13 save-finished entries absent from the job set (replace vs merge not known), tokens +17 (content result tokens only; fea4e5f0 / dd87b432 ApplyPort not decoded); completions only if the T7817.v9 instance condition holds', routeP='17 results (mapdata_deps sim): in progress +201/-119, finished +687, tokens +102 (no removals modelled); Discovery 0x80 writer on a real pass not found', overlap='after the route 218 active common, 103 P-only, 423 J-only'),
  notes=['Coming Home (82F71C77 / 76020812) and Tourist Trap (C86B8CD3 / 57992DCC) are variant pairs; either node of a pair suffices; 2f5a98ef 1836A231 terminates 82F71C77 when gates open first', 'no flag or token outcome is required; 8CA99968 (8bc1ed56) is on every path but either answer leads on', 'also required: 12 a46faa0e gates with components, cb534cdb received 8D9D1980 / 070FC0CB / 08842867, 599aa6bd 0F6F5FC9 / EEAD7914, b72f3453 7547991E / 34A90A26, 2f5a98ef 792CF635 / 8C4606E0 / 4C18E7C4 / 33EB62F0 (conditions undecoded)', 'the whole chain and all chapter-2 content nodes are outside the 4 list-A cycles (checked)', 'Clean Up After Donnie (063d968f) has no record, node or registry entry']),
 ruledOut=[
  'type 5ccd7730 = mission node, bc3baa01 = pass (it is a 2-result content node; option1)',
  'dada.json #3ed8929d = gate rules the runner reads (it is jump-planner input; only solver f_6a3e7d reads the kind constants)',
  'a47.json property values all correct (only 32-bit properties; use wf1/branch/props.json, exe_flowdef.py; store2.json guid column also wrong)',
  'everything below a list-B target is finished (runner: only the target plus joins / pending nodes below; the jump does finish them all)',
  '8bc1ed56 / cda832e2 always answer at once (not with components)',
  'zdatb record = {name, kind, GUID}; BE16EF50 = Prologue (completion transitions prove {GUID, name, kind}; BE16EF50 = Unwanted Attention, C0247E09 = Don Gone)',
  'Pipework needs Gear Up, Lab Fees, Just a Scratch and Unwanted Attention (graph: merge D3EA08DD, Lab Fees OR Unwanted Attention)',
  'Feng Shui needs Island Dreams (no list-A path; Island Dreams is needed by Recalibration and the 48-input join A23043F8)',
  'finished list = every node that completed (normal exits are not listed)',
  'editing ScriptGameCompletion moves the story (tested 2026-12-01: no)',
  '1abb5826 = joaat(mission id) (0 of 477 are content names)',
  'ScriptGameCompletion writer not found (it is 17ca1d94 T1067 -> T5558.v4; R15)',
  'the jump ApplyPort always records completions (ch2entry wording): only when the T13046.s1 instance is non-null (f_124bba exit 0x124DE7)',
  '_0xD247C0815238CA93 / _0xB3482A05B38622A2 write completion or Discovery (stats-bus messages only; handlers 0x4464380 / 0x44643D0)',
  'jump continuations run only via the owner thread ready list (jumpruntime/C2, refuted in part: single-waiter tasks completed inside the script loop resume inline)',
  'StopFlow clears the context the jump reads (api+48 untouched; only T3830.v6 SetContext writes it)',
  'Discovery map path only for n > 6 (cmp edx,6 / ja + jae: n >= 6)',
  'flag value 2 = runnable bit whose absence blocks Execute (flag 2 clear = never held, Execute runs)',
  'no node property holds token 56bddf05 (ch2entry.md side note; dd87b432 592610E1 holds it)',
  'none of the 41 need>1 merge owners lies on the save plans (solverorder.md; DA369267 need 3 is on all 8, its rules chosen directly)',
  'the A03CE927 jump plays content in exact walkthrough order (planner order: Day Release after Building a Life, no Clean Up After Donnie)',
  'auto-fire timing never changes the auto-fired set (it does for targets 73087E8F, B3D95257; active / finished unchanged)',
  'the jump instance T13046.s1 depends on whether the content runs or is on (one data-store lookup by GUID; no content state read; instance/C1)',
  'the jump ticker is a script (native updatable host of story000 calls T3813.v7; ticker/C1-C2)',
  'header +0x154 is a story restart point (slot-list data as far as checked; loadpath/C4)',
  'the flow load restarts from the root on a migration status or IsRunning false (only store byte T3869+76 == 0 or Version == Id == 0 do; loadpath/C1)',
  'the jump context swap switches the old offers off (T4883 deactivate f_22ACDD only unsubscribes; ticker/C4)',
  'the jump merges the save finished list (store.s24 f_100007 clears and refills in-progress and finished; ticker/C5)'],
 sources={k: 'findings/%s.md' % k for k in ['structure', 'branch', 'runner', 'jump', 'jumpcall', 'mission', 'content', 'mapdata', 'save', 'exe', 'scripts', 'names', 'assets', 'web', 'empirical', 'passwriter', 'ch2entry', 'behavtable', 'jumpruntime', 'solverorder', 'resultcall', 'loadpath', 'instance', 'ticker']},
)

# ---- build stage (workflow 3, 2026-12-02): FLOW.md 'Build stage'; verdicts SP/wf1/verdicts, results SP/wf1/results
J = out['jump']
J['applyPort']['content T4883'] += ' BUILD STAGE (instance/C1-C3): the request is answered by one synchronous data-store lookup T198.s0 = T11823.v4 f_6a35ef (record {GUID, +16 name hash, +20}, null only if the GUID is not in the store); no content state is read, so idle content gets its record and the jump writes completions / Discovery / stats when the store is loaded.'
J['recipe']['async_'] += ' BUILD STAGE (ticker/C1-C2): the ticker is native: story000\'s updatable host (e435bf6c T1073.v7 -> _0x584E70EE794A16F5, host.s1(true)) calls T3813.v7 whenever its RequiresUpdate flag is set; the caller ticks nothing (per-frame scheduling inferred).'
J['recipe']['open'] = ['who updates the dirty T7817 content service (candidate e435bf6c T1073.v7 thunk f_2cd25 = T7817.v15); a bare jump without fade needs it (instance/C5 uncertain)',
  'fade command natives (fade-out makes every lookup synchronous); store ready byte live', 'T18486.s0 = 17ca1d94 T3839: what fills its WhenAll collection',
  'GC safety of the native-held set', 'G_9E25738 non-zero in a loaded session', 'option bits 64/256/512',
  'whether anything switches the old offers (BE16EF50 / 3A0F4AB6) and 587765de GUIDs off after the context swap (the swap itself does not)']
out['resultCall'] = dict(status='confirmed offline (resultcall/C1-C6, resultcall_check.py 40 checks); not run in game; findings/resultcall.md',
 call='17ca1d94 f_14823C (code 0x14823C), argc 3 {T4883 behaviour, cell0 = (u32)code | (u32)a<<32, cell1 = (u32)b}, retc 0, via script_call on a thread whose root imports 17ca1d94 and 0e8e47d1 (story000). Only code is read. No allocation, boxing, await or newtask in its call tree.',
 does=['return if VM+112 (obj+0x78, stored result) != 0', 'if VM+100 (static property 833d9a19; BE16EF50 ac6d38d4, 3A0F4AB6 2defbb0e) set: 48391b87 f_2a0dd + _0x95B2FC8B4221753B(.., 1); +100 not reset',
  'if _0x4EF42D5028285F5F(GUID VM+80): _0x7467DC6EF5A16C74(GUID, 0) = content off', 'code 0..4 -> VM+112 = 1..5', 'f_1478E4: result tokens (f_147562), then port post QUEUED via the Deferred VM+8 -> executor f_8D8A86 -> runner PostNodeEvent f_6E49F6 (applied next runner tick)',
  'if VM+72 != 0: f_299EF -> completion listeners (R15: ScriptGameCompletion {C,1}, stat 702d5a0c = C if C in the 132-id whitelist)'],
 ports='result 1 = completed (35d4c724) / option1 (5ccd7730 16a2ba4b 3a48571f b5dacfe6); results 2..5 = option2..5 where the type has them',
 validCodes={'35d4c724': '0', '5ccd7730': '0-1', '16a2ba4b': '0-2', '3a48571f': '0-3', 'b5dacfe6': '0-4', '587765de': 'none'},
 invalidCode='above the type maximum: result + tokens stored, no port (node stuck, later results ignored); > 4: nothing stored. Refuse both.',
 notWritten='Discovery 0x80 and the stats bus: add as f_124BBA does: F704(C, 7) 0x124CE8, B348(C) 0x124CFB, next frame D247(C, 1, 0) 0x124DDF (C = content name hash)',
 reach='binder T20563 ([B+8] runner, [B+16] = [B+24] executor T12027) -> D = [E+0x28] Dictionary<int, T1558> -> entries [D+0x10], stride u32 [arr+0x10], entry i at arr+0x28+i*stride, key at entry + u8 [D+0x29], value at entry + u16 [D+0x2C] (x86 FindEntry 0x524F840; read at run time, never observed) -> T1558 {+0 desc ([desc+8] node), +8 behaviour, +16 components}',
 waitingTest='[beh+8] == node, [beh+0x78] == 0, u8 [beh+0x7E] == 1, GUID [beh+0x58..0x68] != 0, Deferred [beh+0x10] of type (08d17348, 22700) with delegate [+0x10] != 0 (author\'s; not re-derived by a verifier)',
 contentOff='0x4A918B0 -> 0x5AAB2C0 -> 0x1D1EA70: no-op unless record byte +0x24 bit 0; erases GUID from enabled set [0x7BD6168], queues {GUID, 0} on ring [0xA922E18], drained by 0x2B2DA40 -> 0x2B2DB50 (not decoded: offer removal unverified). No script-state test: idle offers only.',
 open=['map offer removal (0x2B2DB50)', 'pass on a running mission', 'run-time dictionary offsets', 'real-path D247 argument f_17AE5E inst.+56.+64 vs C', 'T5043 stat path f_288B7C', 'content name hash outside the 19-node chain (T13046.s0 lookup)', '833d9a19 request natives', 'binder lifetime'])
out['loadPath'] = dict(status='confirmed offline (loadpath/C1-C6); findings/loadpath.md; loadpath_check.py checks a built save',
 rule='08d17348 f_76F8A3 (once, service host e435bf6c f_978CC via T17881.v18) resumes the saved ScriptFlow unless store byte T3869+76 == 0 (s10 f_1002C0, 0x76FA7C; written among T3869 methods only by 17ca1d94 f_100328, registered via _0x06553FFF8EA70F66(f_100328, 12)) or header Version == Id == 0; then root start (T4540.s12, store.s24). Migration status never roots (switch 0x76FC5A); IsRunning not read; no other block / header field read by f_76F8A3 itself (callees unchecked).',
 rootReset='08d17348 f_410279 (T20507 MoveNext) also restarts from the root; no caller found (negative evidence)',
 testSlots='save-backups/test-slots SARC0001..5 = t1..t5. t1 prologue + 5 Gone Fishing story blocks + story % 2.97; t2 + header +0x154..+0x15B; t3 78 Gone Fishing blocks + prologue Inventory_2 / Vehicles / ScriptVehicleTracking / Stats_2; t4 = t3 with Gone Fishing Stats_2 (outcome unrecorded). Donor sarc0000-1337 SARC0000 v1. All carry valid ScriptFlow (4099 / 5b5eeffe, 223 ids): the prologue fallback of t1-t3 is NOT explained statically (no data reached the store, or a reset after load).',
 header154='slot-list data as far as checked: source [0x78CCD80] read only by header writers 0x289A590 / 0x289B800 / 0x28B8330; parser 0x28D0450 only from enumerators 0x28D2330 / 0x28D3410 (blob 1 checks u32 +0 == 6, +4 size, +8 data hash, +0xC header hash, size >= 0x171); reader of the copied +0x154 not found',
 playerTwice='PlayerPed e528fe31 {#0c928991 pos, #4e97df33 model} and ScriptInitialSpawn ec2a7ce9.#dee94c27 {#2118c848 pos, #72f469e2 model, #98775f68 time} agree in game-written saves, disagreed in t1 / t2; which places the player is unknown',
 decisiveTest='one flow active right after loading a copy of t3: New-Game 13 (with 5C26B547) = root start; prologue 13 (no 5C26B547, + 92396B93) = other container loaded; Gone Fishing 223 = resumed',
 builder='start from the Lab Fees container, keep ScriptFlow header 4099 / 5b5eeffe, graph ids only; run loadpath_check.py on each candidate')
out['instance'] = dict(status='C1-C4 confirmed, C5 (no-fade verdict) uncertain; findings/instance.md, instance_check.py 31 asserts',
 lookup='T13046.s1 = T7817.v9 f_665D29 -> one synchronous T198.s0 = T11823.v4 f_6A35EF: f_247F32 (filter T11823+16, null) -> 48391b87 T222.s7 query (key 0x20d6dc2e3659fd + GUID) -> _0xECBFED88A18A9D7F -> T3937 {GUID, +16 name hash, +20}; null only when not found. No content state, script launch or streaming.',
 paths='sync if store ready (T11823 byte +28) AND IS_SCREEN_FADED_OUT AND +56 < +64*10 (+64 = 80); else queued (f_60E95A), dirty +0 = 1, event +8(this,1), pump T7817.v7 f_666138 drains the whole queue per update. +60 (dispose, T7817.v14 f_756CCD) or default GUID -> FromResult(null); same-GUID requests shared; no timer; token unused.',
 hangs='store never ready (+28 set by f_338986 0x338A5C after T222.s60 + f_ECAF), +60 set, or the dirty T7817 never updated (updater not pinned; candidate e435bf6c T1073.v7 f_2CD25)',
 store='zdatb content database strongly indicated, not proven',
 verdict='bare jump without fade completes only if the T7817 service is updated while dirty and the store is loaded; fade-out first (IS_SCREEN_FADED_OUT 0x20D007B80AB8D37F) gives the sync path; fade command natives unidentified',
 watchdog='queue count [[obj+8+24]+8+16], dirty [obj+8], ready [[obj+8+16]+8+28]')
out['ticker'] = dict(status='C1, C3-C5 confirmed; C2 confirmed as mechanism, run-to-completion not shown; findings/ticker.md, ticker_check.py 29 checks',
 driver='T3813 implements e435bf6c T2182 (bound by joaat names in 0x29CE340). 08d17348 f_9C2E89 adds the applier to story000 builder scope (0x9C32A9); e435bf6c T1073.v7 passes it to _0x584E70EE794A16F5 (0x107ACE) and enables the host (0x108B73; config+14 = builder+18 = 1, no static clearer). Per frame (inferred): 0x29ED110 -> 0x44F550 (pause mask vs thread+0x39E) -> 0x29D0DC0 (RequiresUpdate +0x45) -> pending -> 0x29ED500 -> 0x29E5A80 (thread state +0x344 in 1..3) -> Update 0x628E2A. The applier sets RequiresUpdate at job start (0x82C762..0x82C78C).',
 awaits='T13766.s0 cannot block (4 impls FromResult); T18486.s0 = 17ca1d94 T3839 WhenAll over a collection empty at build (what fills it unknown)',
 fallback='per-frame script_call 0x628E2A argc 1 {applier} (not built)',
 contextSwap='Initialize f_31C742 replaces runner+0 and raises +88 -> executor T12027.v16 f_8D7DF0 -> f_950BBF: unsubscribe, clear maps, T12904.s0(false) on every old behaviour; T4883 f_22ACDD only removes listeners: content stays on. store.s24 f_100007 REPLACES in-progress and finished lists; ContentId set +64 untouched.')
out['tools'] = [
 dict(file='vicehook src/flow.cpp (+ console.cpp, README)', purpose='console: flow / active / finished / node / guid / post / pass NODE [CODE] / ctl / stop / start / jump', checks='Release + /W4 0 warnings; selftest PASS (38); reloadtest PASS; vhflow_check.py ALL OK (49)', review='pass 2 ok with 6 minor issues; all handled in pass 3; pass-3 changes NOT re-reviewed', limits='not run live; idle offers only not enforced; applier / service from heap scan; post / jump use the biggest runner; fault path untested offline'),
 dict(file='research/pso/skipdrive.py (+ skipdrive_test.py)', purpose='Route R closed-loop driver over ViceConsole.log / .run', run='python -I skipdrive.py step <ViceConsole.log> <state.json> --run <ViceConsole.run> [--accept] | plan <SP>/flow/97d0c460.json | selftest', checks='selftest ok; 7 virtual-game cases ok; plan reaches A03CE927 in 68 steps', review='7 issues fixed, re-check ok', limits='runner_sim is game and predictor; port check for passes only; --accept may double-deliver a delayed result'),
 dict(file='test/mkch2.js + test/flowdiff.js', purpose='Route S candidate saves one / play / jump in H:/GTA6/save-backups/ch2-candidates; field-level save diff', run='node test/mkch2.js <src> one|play|jump <root> | --selftest <src>; node test/flowdiff.js <A> <B> | --selftest', checks='mkch2 selftest 9/9; 3 candidates verified; loadpath_check exit 0; flowdiff selftest ok', review='5 issues: 1-3 fixed, 4 rejected with evidence, 5 report-only; re-check ok', limits='never-in-progress types (play 11, jump 57); missing per-node blocks; Discovery 0x140 one precedent; jump finished list merged (game replaces)'),
 dict(file='research/pso/{resultcall,instance,ticker}_check.py, loadpath_blocks.py, loadpath_check.py, vhflow_check.py', purpose='offline re-checks of the build-stage facts and of flow.cpp offsets', checks='40 / 31 / 29 / 49 checks ALL OK')]
out['liveTest'] = dict(status='prepared, not run; FLOW.md Live-test procedure', order=['1 Route R one result: flow guid then flow pass 0x3A0F4AB6 on a Lab Fees copy, save, flowdiff vs candidate one', '2 Route R to A03CE927 with skipdrive.py on a fresh copy', '3 Route J: flow jump 0xA03CE927 on a fresh copy', '4 Route S: load play, then jump (one only if step 1 gave no save)'])
json.dump(out, open(os.path.join(HERE, 'flowfacts.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
assert len(nodeTypes) == 164 and sum(v['count'] for v in nodeTypes.values()) == 13339, 'type table incomplete'
print('flowfacts.json: %d types, %d rules, %d mission nodes, %d chain steps' % (len(nodeTypes), len(rules), len(out['missions']['contentNodes']), len(out['storyChain']['steps'])))

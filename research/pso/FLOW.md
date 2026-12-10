# Story flow: what is decoded (2026-12-01)

The scripts here are research tools copied from a scratch folder; paths inside them point at extracted game files
(`rpf-story000/...`, extracted with vicerpf) and dumped saves (`flow/<sha1>.json` from `names/dumpstory.js`).
SP = H:/GTA6/research-scratch, a copy (2026-12-03) of the research scratch folder the research was done in. In this
file 'SP/...', '<SP>', 'the scratch folder' and 'the research scratch folder' all mean it; the scripts default to it or
take it as an argument or as the environment variable SP. Of story000.rpf only three assets are in it
(rpf-story000/story000.rpf/98b264c880a63667.rpf, the flow graph archive, and two .zmt); extract the rest again with
vicerpf when needed (also not copied: rpf-packs, rpf-core_restofworld*, rpf-story000_restofworld).

## Where things stand (2026-12-03; ViceHook lines 2026-12-10)
- Route R (ViceHook 'flow pass' calls a content node's own result handler, as if the mission was passed): run live
  2026-12-02, Lab Fees -> chapter 2 in 17 passes; the game autosaved and the saves reload ('Live tests 2026-12-02').
- Route S (saves written offline): REPO/storyskip.js runs the story graph forward and writes what the game writes on
  a pass. Its saves for the starts of chapters 2-5 and the end of the story, made by the page, loaded in the game,
  which wrote its own autosaves on them except at chapter 4 (final load tests, last bullets of 'Offline skip').
- Route J (the game's built-in jump, 'flow jump'): first run live 2026-12-10 (ViceHook 0.4.0): from the chapter 2
  entry, 'flow jump 33EE17F7' reached Girls' Trip in 192 frames ('Live tests 2026-12-10').
- The result: storyskip.js with storyflow.json (research/pso/storyflow_build.py), the page's Missions tab (Start of
  chapter 2-5, End of story), test/mkskip.js as its command line; deployed 2026-12-03 with the editor
  (projects.ethanaldrich.net/gta6-save-editor/editor.html). Use and tests: REPO/README.md, 'Story skip'.
- Reading order: this block; 'Offline skip, the editor and its load tests' (the engine as built, its load tests);
  'Live tests 2026-12-02' (Route R live); '## Not solved'. 'Save side' to 'Build stage' are the decode as it went:
  a CORRECTION line or dated note overrides the text above it; findings/*.md hold the full write-ups. 'Live-test
  procedure' is the plan of 2026-12-02, with what was run noted at its top.
- Data and tools: SP (above; a47.json, dada.json, flow/, wf1/ verdicts and results, re-vm/ VM listings, lt/ logs,
  screenshots and heap snapshots of the live tests). Live-test tools: research/live (livetest.ps1, gamectl2.ps1,
  skiploop.ps1, lt_active.py, lt/*.ps1 / .js / .py); their new outputs land in research/live/lt (git-ignored).
  Saves: H:/GTA6/save-backups/tests-20261202 (the game's saves from the live tests: keep-*, cand-*-autosave-*,
  run-N), .../skip-candidates (saves built by the skip; final-* = the final series),
  .../real-saves-20261203-before-endgame (the real saves as they were; tests read them there, not from
  parked-real-saves, which is gone).
- The game is driven only through VIctory's keys file and PrintWindow (research/live/gamectl2.ps1): the Windows
  session is remote and has no foreground window when nobody watches.
- Open: '## Not solved' (the mission-list table behind +0x154, playing on after a skip, the script-paid rewards of
  skipped missions, more of Route J). ViceHook's flow commands are released since ViceHook 0.4.0 (2026-12-10), with
  'flow arm'.
- 2026-12-10 evening, offline only (findings/wf2.md): which missions start by themselves (launch table: no intro
  script; 14 of 14), the story's award cash (flow award nodes, checked on the live-pass saves), the cash caps and whose
  inventory is whose, the completion weights, the unlock flags, the Protective Custody endings, the paint names. The
  editor uses them; going back in the story (StorySkip.rewind, test/rewindtest.js) is new too.

## Save side (block ScriptFlow, d9851844)
`ScriptSaveBlock/ScriptFlow/$0x45a134ec/$0xb1c573d9`:
- `$0x34a340f1` header: Version 4099, Id 0x5b5eeffe = joaat("story000") (the flow asset), IsRunning.
- `$0xaabfe8db` [~220]: nodes in progress, {Id, ActivationCount, $0x7c27f103 flags (0, 4, 8, 136)}.
  CORRECTION (2026-12-02): $0x7c27f103 is the fired-port mask (read 1, received 4, unlocked 8, activated 0x80, ...).
- `$0xe528edb8` [grows]: nodes finished, sorted by signed Id. Prologue 1, Gone Fishing 4, Gear Up 10,
  Just a Scratch 19, Lab Fees 27. A node moves from the first list to this one when it finishes.
  CORRECTION (2026-12-02): normal exits are NOT listed; only list-B-terminated nodes, multi-input first-wins merges,
  kind-3 exits and joins below a terminated node (runner rules in the Offline decode section).
- `$0x93206268` [22]: ContentId GUIDs; 21 are in story000_script.rpf/7f57d08aa7bc5701.rpf/2df2f9204443fc32.zdatb.
  CORRECTION (2026-12-02): these are the GUIDs of the 587765de content switches that ran (22/22, 23/23 on the edited line).
Marking missions done in ScriptGameCompletion does not touch this: the story does not move (tested 2026-12-01).

## Asset side: story000.rpf/98b264c880a63667.rpf
PSO variant with sections PSIN, LSCH (schema), LENM (enums), LSNS, LGID, LRSC, CHKS. `lsch.py` reads the schema,
`psin.py` the block table, `psojson.py` turns a whole file into JSON. Layout notes are in the headers of those files
(pointers: u64, low 20 bits = 1-based block, >> 20 = offset; arrays {u32 count, u32 cap, u64 ptr}; maps 0x71
{u64, u64 ptr, u16 count}; swiss maps 0x75 {u32 buckets, u32 count, u64 ptr}, buckets = 16 ctrl bytes + 16 entries).
- `a47ff4c987bc8103.zmt`: the flow graph. Root +0x20 = 13,339 nodes keyed by Id (all 283 ids seen in saves are here).
  Node: u64 type hash, map<enum link kind, {list A, list B}> of node ids, a small count, a list of u64.
  Root +0x30 / +0x180: property column store: map<type, map<property hash, map<node id, value>>>.
  CORRECTION (2026-12-02): small count = max activations (= list-A in-degree); u64 list = attached components; +0x180
  = second store (component properties, key (node<<32)+component index). a47.json is right only for 32-bit values.
- `dada722e47deec15.zmt`: per-node metadata (13,339) and 7,150 link conditions.
  CORRECTION (2026-12-02): it is the input of the built-in jump's backward planner, not gate rules read by the runner.
- `52fdc36226b76ab0.zmt`: content registry (7,498 entries); `#a3a8a292` is a ScriptGameCompletion id on 698 entries.
  CORRECTION (2026-12-02): mixed id space: of its 422 distinct values, 21 are completion ids seen in saves and 120
  are objective ids (8ea8f71f property 1abb5826). The registry is the message database, not the content database.
  Nodes point at it through property 6b48279f (363 nodes).

## Runtime (2026-12-01, live trace + static analysis of the exe)
- Script natives that READ the flow definition (first arg = node id; seen live in free roam): _0x9385820775FF5704
  (node, kind) = count of link list A, _0xE0746C9CC3C338A1 = count of list B, _0x45E7400267E0181B (node, kind, i, &out)
  = list A[i], _0x65C66DBA6C3C6A4B = list B[i], _0x452DF102B925F743 (node, i, &out) = i-th link kind, _0x5200D00C0C67AB21
  (node) = slot +0x34 (the runner uses it as 'has components', inferred), typed property getters (node, prop, &out) in handler RVAs 0x4509590..0x450A2B0.
- Definition object: box at RVA 0x9E25720 (getter 0x19F8490), node lookup 0x56B3CF0; second box 0x9E25738.
- No native or C++ function writes flow state (all 6,829 handlers scanned 3 calls deep; vtable calls not followed).
  The running-node maps are script-VM heap objects (types at 0xABC3CB0 / 0xABC4750 are VM built-in type tables): the
  flow RUNTIME is game script. "ScriptFlow" save block name is XOR-obfuscated in the exe; save builder 0x28A13E0.
- Script files (rpf-story000_script, rpf-script) do not contain native ids in the clear (packed/compiled), so finding
  the flow-controller script needs the script container format decoded first. (Done since: SP/re-vm/NOTES.md.)
- Tools: research/gamectl.ps1 (launch, focus, keys, screenshots without a person), ViceConsole.run for console lines.
  Later (2026-12-03): gamectl.ps1 now sends nothing without a real foreground window; the game is driven through
  VIctory's keys file and PrintWindow with research/live/gamectl2.ps1 (end of 'Offline skip').

## Driving the flow live (ViceHook `flow`, tested 2026-12-01)
(Later: the flow commands were on a local ViceHook branch until 2026-12-10; they are released in ViceHook 0.4.0,
with 'flow arm' added and the script thread found through ViceHook's TLS slot search.)
ViceHook 0.3.0 `flow` / `flow active` / `flow post NODE PORT` (vicehook src/flow.cpp) finds the script runner
(program 0x08D17348, type 15749) in the VM heaps and lists its in-progress dictionary: the live list matched the
save's 209 in-progress ids exactly. `flow post 0x9A9828EC 0x362E5B2F` (kind 0 = finish, port completed) was applied on
the runner's next tick: 9A9828EC left the list and its `completed` target E913B090 became active, exactly as the
graph says; the runner then carried on by itself (E913B090 finished, more nodes moved). The game kept running.
So completing a node from outside works; what is still missing is knowing WHICH node to post for a given mission.
CORRECTION (2026-12-02): a mission's node is the content node whose f22c0512 GUID has zdatb name = joaat(mission id)
(flowfacts.json missions.contentNodes); 1abb5826 on 8ea8f71f is an objective id. A bare post writes no tokens.
Nodes seen: type 8ea8f71f has prop 1abb5826 (an unknown 32-bit id, not joaat(mission id), not in the registry);
type 599aa6bd has prop 6b48279f -> registry entries of type 0ddccd3d whose #9b39cadb is a character
(072b3ff4 = player_jason).

## Live tests 2026-12-01 evening (Lab Fees save, SARC0015 v92)
- CORRECTION (found later the same evening): `bc3baa01` = joaat("option1") and `ce764e76` = joaat("option2"). Type
  5ccd7730 is a two-way BRANCH/choice node, NOT a mission, and "pass" below really means "force the branch to
  option1". The observations stand; the "mission node" reading does not. Many node properties are direct English
  text keys (6b48279f message text + registry key, 1d462c1d task titles, da74d0e2 = joaat(mission id) on type dd9259e4).
- CORRECTION (2026-12-02): 5ccd7730 is neither a mission nor a free branch: it is a content node with 2 results
  (result code 0 -> option1, 1 -> option2); f22c0512 (content GUID) is on all 141 (a47.json mis-decodes it). The five
  active in Lab Fees wait on optional content (secrets, discoverable, contact interaction, interactiveevent).
- Mission nodes are type `5ccd7730774944e5`: 141 of them (= story mission count). Outputs `bc3baa01` (pass; name not
  cracked) and `ce764e76` (the other branch, likely fail/decline). Props: `fbd0ae3c` on all, `f22c0512` on 26.
- Lab Fees has 5 active mission nodes: 25E81D6D, 2ED49067 (ce764e76 only), 839F7715, C0652382, F5EF3697. The game
  offered "Collect Mandy's Rent" (text key bc09a269) and "Go See Cal" (173f4bae) - neither is joaat(mission id).
- Posting bc3baa01 on them (and pushing the nodes that started, by first output in order pass/completed/continue/
  received/read: SP/advance2.py) unlocked real content: side missions "Steal the Scooter" (map "SB") and
  "Get Shirley's Rum"; a 5th mission node 58AF23B4 appeared and was passed. Then the chain ended in port-less nodes
  (b72f3453, 86ea4bc7). The passed missions' own markers stay: their scripts never ran.
- So flow posting = "mission passed" for the story graph, not for the mission script/completion record.
  CORRECTION (2026-12-02): nor for the result tokens (content tags) that later token tests read.
- Gate rules live in dada.json `#3ed8929d` (7,150 nodes): per node a list of triggers
  `#2aed1825 {#dbbbd306 node, #b3c87e6a port}`, `#b5e276ad` [{node, ports}] = must NOT have fired those,
  `#d066f3fe` [{node, port}] = must also have fired, `#7a73e7d4` [{#91a60280, #4fc486b5, #61abfd6f, #21cc6842}] extra
  (undecoded; #91a60280 is mostly 0xD58A4B1E = 3583756830). A simulator over these is the way to plan a skip.
  CORRECTION (2026-12-02): these are segments for the jump planner (trigger = upstream anchor+port, 'also' = chain
  members, 'not' = exclusive ports not taken, extras = list-B terminators); the runner never reads them.
- Natives seen: `_0x9F423A432B425A7F(joaat(mission id)) -> uint` (CAM ns in the db, likely mis-filed) is called by the
  story script with clb_evi/air_tail on each runner event. `_0x85CF5CC01E0013D5(registry id, &out)` = content lookup on
  node activation. `_0x838FC95D5910AAFA` / `_0xB0376315DFDECD2D` / `_0xC6396759E4A85D45` (node, prop, &out) typed
  property getters.
- ViceHook `flow` picks the runner with most active nodes (a second small flow exists); TLS slot is scanned;
  `trace find V... | @file` logs any native call passing/returning a value.
- Game behaviour: it deletes the older version of a container on autosave; with no visible story save it starts
  a NEW GAME silently. The grey start screen (RGB 32,32,44) needs Enter (gamectl launch does it; now
  research/live/gamectl2.ps1 launch, through the keys file).

## Offline decode (workflow, 2026-12-01/02)
15 investigators + 5 follow-ups (passwriter, ch2entry, behavtable, jumpruntime, solverorder), each claim attacked by
independent verifiers; nothing run in game. Notes: findings/*.md; facts in
machine form: flowfacts.json (`python flowfacts_build.py <SP>`); verdicts: SP/wf1/verdicts. Programs:
08d17348 = flow runtime (big.asm), 17ca1d94 = story flow behaviours (flow.asm), 5b5eeffe = story000.
Runner (08d17348 T15749; f_7B7D8D events, f_7ff57f fire, f_7b892a activate, f_7b84ee terminate), confirmed in code, on
10 save dumps and on the 11 live rounds (runner_sim.py: 34/35 removals, 0 wrong):
- Event (node, kind, port) on an inactive node is ignored. kind 0 exit (not finished); 1 stay; 2 stay while count < max;
  3 exit + finished if count < max (mask 0 and port 0: as 2). A non-zero port then fires once per activation (mask bit).
- Fire: list-A targets activated in order, then list-B targets terminated. Activate: finished -> nothing; active ->
  count+1 (capped at max = #b5184450 = list-A in-degree); the 10 f_31cf2b types (90 nodes), a46faa0e without components
  and d65a6753 without components with ced85689 <= 1 never become active (continue at once; that merge is finished if
  max > 1); else new ActiveNode, components created, behaviour Execute run (registry story000 f_3eccf, executor T12027).
- Terminate b: b finished; nodes below b over list A (merges not entered) leave in-progress; of those only 1868b8dd
  joins (or nodes with a pending signal) are finished.
- d65a6753 = N-of-M merge (N = ced85689 = activationsrequired); 1868b8dd = AND-join (continue when count == max).
- Load: every saved in-progress node is re-activated through the same path (components restart, Execute runs again,
  content switched on again); unknown ids dropped, nothing else validated.
Behaviours (all 164 types in flowfacts.json nodeTypes): content 35d4c724 / 5ccd7730 / 16a2ba4b / 3a48571f / b5dacfe6
(17ca1d94 T4883) switch their content GUID (f22c0512) on and wait for the content result T10152 {code}: code n ->
completed (35d4c724, code 0 only) or option(n+1), kind 0, plus result tokens; 587765de switches on and exits.
8bc1ed56 = flag test, cda832e2 = token test: option2 if set; at once only without components (20B74C80 / 6D82277F
with component 3e86e6a0 waited live). 23bc0e20 = activity-result gate. Holders dd87b432 / 86ea4bc7 / e3f0759d /
cb860fb0 and task / objective / selector types stay until terminated. 599aa6bd texts deliver by themselves (may wait for the delivery scheduler);
cb534cdb / 49269997 'received' by itself, reply needs the player. fea4e5f0 writes a token; 933d1311 sets a flag (code:
f_979d38(key, u8 value), continue). 97c56bbe: option1 if character 0, else option2 iff _0x39740738427EBD93. 8ea8f71f:
completed / fail at once if its objective is already complete / failed or has no instance, else fires unlocked /
activated kind 1 and waits (that branch unverified). Per-type Execute table from code: flowfacts.json nodeTypes[t].exec
(findings/behavtable.md; R14). Not decoded: 2f5a98ef in detail, 770aec34 / 74a2f7b1 branch rules, components a2859f09
(enterprise status), 52b05455 (22-value set), 3ca0f5d9.
Hold rule (08d17348 f_7a5b67, inlined in T12027.v11; f_8d818a), confirmed: a node with state flag 2 set is HELD (no
Execute) while executor+128[id] has an unsatisfied component condition, or a restricted mode (object at executor+24,
byte +8) excludes it. Components are an AND; when the last is satisfied Execute runs (if bit0 waiting is set). Flag 2
clear = never held (flag 2 = T26027.s11 for stateful behaviours; its setter for simple types not found). runner_sim.py
with the code table, no fitted events: New Game 13/13 exact; live rounds 34/35 removals, 32/33 new nodes; 4 save
transitions 42 right / 205 missed / 8 extra (218 / 29 / 12 if every timer is taken as elapsed). Residual misses are
components the simulator cannot evaluate offline (area, clock, character, entitlement, a2859f09, 52b05455, 3ca0f5d9).
Save: in-progress {id, ActivationCount, fired-port mask}; finished as above; ContentId set = 587765de GUIDs; tokens =
ContentTags block 8496351d (exe table [0x9DF7A30]; _0xD0D3FDB70A5FEE95 test, _0xDB9375109C264048 add); flags =
ScriptContentPersistent c5c89169 #7e28a2a9 (matched by ids); header 8ef931f5 = running byte. A mission pass adds
ScriptGameCompletion {name hash of the content, 1} (sorted by signed id), stat 702d5a0c = that hash, Discovery
FlagState |= 0x80. 12 of 13 changed flags, all int keys and 7 of 16 token changes of the four real passes have no
writer in the graph (mission scripts or unknown).
Completion writer (found 2026-12-02, confirmed): ScriptGameCompletion = dict of 48391b87 T811 owned by 17ca1d94 T5558
(iface 08d17348 T6285; only insert T5558.v4 f_178527: flags |= type). It is fed by the story completion tracker
17ca1d94 T1067: v16 f_4202f on the real result (T4883 f_14823c -> f_299ef -> T5378.s1, listeners in behaviour +72),
v15 f_41f6b on the jump's content ApplyPort (f_124bba -> f_2993a -> T5378.s0). Listener 0e8e47d1 T3985 (type 1)
accepts a 132-id whitelist (f_109e09; every completion id of the game-written saves is in it); T6456 (type 2,
'Optional Tasks Completed') is on the same list but no flags-2 entry exists in any save. Add hook T3985.v7 f_10aa55
sets stat {702d5a0c,0,5b5eeffe} = id; adding mtl_wake 3c9b93b4 force-adds 9 chapter-1 ids (Lab Fees, Unwanted
Attention, Hey Arnold!, Pipework, Don Gone, Recalibration, e48c934a, 0094c57a, eab842ac). Load fills it via setter.
Discovery bit: native _0xF7049FB4CE6EA969(id, n) sets bit n of dword rec+0x10 in exe map [0x9E25078] (n >= 6; n = 7
first time raises 0x2EFF090); map = Discovery block by its save-handler walk (inferred). Saves: bit 0x80 appears exactly
with completion. Called by the jump ApplyPort with (id, 7); the real-pass caller is NOT found. _0xD247C0815238CA93 /
_0xB3482A05B38622A2 only post stats-bus messages 0x45 / 0x43 (handlers 0x4464380 / 0x44643D0; stats 88b7a27f,
6c7628d0, 3a59f353 per id).
Missions: content DB story000_script.rpf/7f57d08aa7bc5701.rpf/2df2f9204443fc32.zdatb = 24-byte {GUID, name hash, kind
hash}; name = joaat(mission id) = completion id (re-checked: name at GUID+16 = the new completion id on 3/3 passes).
Node -> GUID: property f22c0512 (wf1/branch/props.json). 271 mission-kind nodes: names.md, flowfacts.json. Map offer =
in-progress mission content node, label in Tasks table 595bff1ff5668f53.rpf/87b4d574e51be485.zmt = joaat(id + '_pm').
A result comes only from the content's running script: b63fe7d7:f_20055(mission, close, code, reason) -> T10152 ->
17ca1d94 f_17ae5e (_0xD247C0815238CA93) -> T4917 (handle -> GUID) -> T4883. Lab Fees save waits on BE16EF50 Unwanted
Attention ('Go See Cal'), 3A0F4AB6 Pipework ('Collect Mandy's Rent') and flowtask 6D00A899.
Built-in jump: 08d17348 T17881.v12 (0x7BC90E) Jump(ISet<int> targets, flags, token, restart). Refuses while busy or
while the flow runs (StopFlow T17881.v5 0x38B3B8 first). Backward planner over dada, then fast-forward job T14500 from
the ROOT with empty state: played items fire their ports (list-B closures entirely finished), flag 2 auto-fires side
nodes not flagged #730a7cfe, ApplyPort (T24330.s1) runs per fired port (content: result tokens; texts written as read;
holders nothing). Content ApplyPort (inherited f_5473bd -> T4883.v6 -> f_1d5794 -> f_124bba): result tokens; option
bit 4 only (-> stat 702d5a0c); then, ONLY if the awaited instance T13046.s1(guid) = 08d17348 T7817.v9 f_665d29 is
non-null, the same completion add as a real pass (T1067.v15), Discovery (id,7) and the two stats-bus natives; else it
exits at 0x124DE7 with none of these. f_665d29 returns null at once only when its +60 byte is set or the GUID is the
default value; otherwise it hands back a T11186 instance request whose outcome for idle content is NOT traced. ApplyPort
never switches content off. The result replaces the runner context and the flow save block; save tokens, flags and
completions are kept (plus what ApplyPort adds). Callers: launch-with-flow-skip f_3abcad (flags 414/446, UI
'feedaccept' path) and objective step 17ca1d94 f_1e0b26 (flags 30, no producer found). The launch pipeline f_1db8cc
runs one stage list per run (mode +60): StopFlow (T3027.v7) and skip + StartFlow (T3027.v5, only if flowskiptargets
is non-empty) are separate runs. 414 = 30|128|256, 446 = 414|32 (option bits 256/512/64, effect unknown).
CORRECTION (build stage, findings/instance.md): the T11186 request is answered by one synchronous data-store lookup
(T198.s0 = T11823.v4 f_6a35ef) that reads no content state: idle, off, running and completed content all get the
record if its GUID is in the store. The jump writes completions / Discovery / stats if the store is loaded.
Jump runtime (findings/jumpruntime.md, confirmed unless noted): token = one 8-byte cell, 0 = CancellationToken.None
(get_None 0x3DF4400 writes 0; get_IsCancellationRequested 0x3DF4B10 false for 0). StopFlow: no-op while busy; else
runner Stop f_31c95d (running off, stop event -> executor +144 = -1), api+72 = 0, store.s5(false), native
_0x22844F89B113115E(false); api+48 (context the jump reads) untouched, IsRunning false afterwards. Target set: T8699
record +0x6C = 0x000C0022 (no override swap, no init hook) -> allocate with 0x7CD470(&out, rec). Asynchronous over
many frames: definition load synchronous, metadata synchronous when G_9E25738 != 0, solver yields every 8500
iterations, 23 content ApplyPorts each wait a frame, job ticked one handler per T3813.v7 Update (ticker NOT found).
Continuations resume inline if their task completes inside the all-threads script loop (TLS+0xB28 set) with one
waiter, else via the owner thread's ready list (CORRECTION of jumpruntime.md (b): not only the ready list). So call
from a live, updating script thread and poll busy byte [obj+56] / task status [task+0x12] in 5..7 per frame.
Recipe: findings/jumpcall.md section 5 + jumpruntime.md 'Updated recipe' (untested).
CORRECTION (build stage, findings/ticker.md): the ticker is found: native code (the story000 updatable host) calls
T3813.v7 every frame it is marked pending; a caller does not tick the job. 'Once per frame' is inferred, not decoded.
jump_plan.py is now an exact copy of the solver (f_3f8899 step order, f_3f81c9 coverage, insertion-ordered sets,
T17801.v4 rule pick with .NET IntroSort; findings/solverorder.md). It equals the old approximation on the 10 target
sets used (old/new differ on 4 of 300 random single targets). Auto-fire timing changes only the ApplyPort order
(auto-fired set differs on 73087E8F, B3D95257). The chooser ignores components, so gates such as player-in-area
62D843FC are auto-fired. Lab Fees content as targets: 222/239 in-progress nodes, equal counts, +192 extra (110 behind
62D843FC), 17 save-only. MODEL for {A03CE927}, flags 30: 670 plan + 542 auto-fired items, 641 active (incl. 64 played
merges), 510 finished; A03CE927 and 4AEDFD61 active, 8659041E finished; adding 4AEDFD61 or 553AED00 changes nothing;
{4AEDFD61} alone does not reach A03CE927 (48-input AND-join A23043F8). Content plays in planner order (Day Release after
Building a Life). After Initialize ~530 / 551 (merge handling uncertain). State: wf1/solverorder/state_A03CE927.json.
Story chain Lab Fees -> mtl_wake A03CE927 (offline model; mapdata_deps.py, re-implemented by a verifier): 17 content
results, in order Unwanted Attention BE16EF50, Pipework 3A0F4AB6, Hey Arnold! 8D1D5CB9*, Feng Shui 2BDCBCCF, Island
Dreams CF59487D, Coming Home 82F71C77|76020812, Buck Me 286E9662, Down to Earth 018E507B, Clear Skies EA7EAE22*, Day
Release CD5BE500, Building a Life 9958F01A, Swamped 8A13EAEB*, Don Gone C0247E09*, Recalibration 25012A4D, Tourist
Trap C86B8CD3|57992DCC, Home Sweet Home 9FD70CAD*, Discharge Time 553AED00 (* any result, else completed). No flag or
token outcome is required; timer / area gates, texts, social posts and 4 undecoded phone calls (2f5a98ef) lie on the
way. The chain and the chapter-2 content nodes are outside the graph's 4 list-A cycles. Chapter 1 ends at 553AED00
completed -> 0FE54419 (activates Chapter-2 marker 4AEDFD61) and 17089703 (ends marker 8659041E). 'Clean Up After
Donnie' is not in the flow data.
Chapter-2 entry (findings/ch2entry.md): mtl_wake = script motelwakeup 2ac6bea2. Over direct calls (callvirt not
followed; 106 unnamed natives not decoded) it reads no known completion / flag / stat state; it reads tokens only:
56bddf05 (mission flag bit 18; held by dd87b432 592610E1, 90 steps after A03CE927) and, in 08d17348 f_2b0d6e, the
first present of FlowChapter1 01612dbb, FlowChapter2 63f7f2eb, 35c1167e, 47b03a5c, 98175b29 -> per-chapter hash to
_0x2383CE86E9D52467 (effect unknown). So a chapter-2 save must REMOVE 01612dbb and add 63f7f2eb. The real fan-out
(553AED00 -> 0FE54419 / 17089703) adds b09393b7 FlowChapter1Complete, cea793f5, d1181256, 63f7f2eb, f5ed0a5f and ends
holders 8659041E (01612dbb) / FD99277F (b580be59); token removal on a holder's end rests on one observed case.
Save delta Lab Fees -> A03CE927 offered (model, ch2entry_delta.py): 17 completions added in order 5ae70594 c8513199
21d03e4f 617a1865 2f494854 e5a812fe 07560abe 3aa96629 fe5bfe97 69342474 a4f1724d 30f17e42 10be4c94 420623af bbbbebf6
1a05c1ab f59bc26a (27 entries), stat 702d5a0c = f59bc26a; jump route in progress +471/-69, finished +496 (13 saved
finished ids absent), tokens +17; play route +201/-119, finished +687, tokens +102.
Ruled out: dada = runner gate rules; everything below a list-B target finished (runner; the jump does finish them);
conditions always instant; zdatb {name, kind, GUID} reading (mission_content.py header comment;
BE16EF50 is Unwanted Attention, not Prologue; C0247E09 is Don Gone); web order 'Pipework needs all four' (merge
D3EA08DD: Lab Fees OR Unwanted Attention) and 'Feng Shui after Island Dreams' (no path). Second round: completion
writer unknown (it is T1067 -> T5558); jump ApplyPort always records completions (only with an instance); D247 / B348
write completion or Discovery (stats bus only); StopFlow clears the jump's context (api+48 kept); Discovery path only
n > 6 (n >= 6); flag 2 absent blocks Execute (absent = never held); 'no node holds 56bddf05' (592610E1 does);
'no need>1 merge owner on the save plans' (DA369267 is); jump plays content in exact walkthrough order (planner order);
auto-fire timing never changes the auto-fired set (73087E8F, B3D95257).
Tools: runner_sim.py / structure_sim.py / empirical_replay.py / save_apply.py (rules), mapdata_deps.py (chain),
jump_plan.py (jump), branch_conditions.py, names_flowdump.py, exe_flowdef.py (exe-exact reader of a47 / dada).
Second round: runner_sim.py (code table), behavtable_check.py, passwriter_check.py, jumpruntime_check.py (18 exe
checks), ch2entry_delta.py (routes, fan-out), solverorder_residual.py / solverorder_variants.py.

## Build stage (workflow 3, 2026-12-02)
4 follow-up decodes (resultcall, loadpath, instance, ticker), each claim attacked by 1-2 independent verifiers, and
3 deliverables (ViceHook commands, skipdrive driver, chapter-2 candidate saves), each reviewed. Nothing run in game.
(Run live afterwards: section 'Live tests 2026-12-02'.)
Verdicts: SP/wf1/verdicts; results: SP/wf1/results/{resultcall,loadpath,instance,ticker}.json. Where a verifier
corrected a claim, the corrected form is written here.
Result call (findings/resultcall.md; resultcall_check.py 40 byte/listing checks ALL OK; C1-C6 confirmed). The Route R
primitive is the content node's own result handler 17ca1d94 f_14823C (code 0x14823C), argc 3 {T4883 behaviour,
cell0 = (u32)code | (u32)a<<32, cell1 = (u32)b}, retc 0, via script_call as 'flow post' does. T10152 {i32 code, a, b}
goes by value in 2 cells, only code is read; no allocation or boxing (its only caller is the listener T19260.s0 =
T4883 vtable slot 12 f_22AD73, which unboxes the event). In order: return if VM+112 (obj+0x78, stored result) != 0;
if VM+100 (the node's static property 833d9a19: BE16EF50 ac6d38d4, 3A0F4AB6 2defbb0e) is set, 48391b87 f_2a0dd on a
1-element T3972 array then _0x95B2FC8B4221753B(.., 1) (+100 is not reset; 'release' is a reading); if IsOn
_0x4EF42D5028285F5F(GUID VM+80) then _0x7467DC6EF5A16C74(GUID, 0); code 0..4 -> VM+112 = 1..5 (other codes keep 0);
f_1478E4 (result tokens via f_147562, then the port: result 1 = completed for 35d4c724 T1316 / option1 for 5ccd7730
16a2ba4b 3a48571f b5dacfe6, results 2..5 = option2..5 only where the type has them, so valid codes 35d4c724 0,
5ccd7730 0-1, 16a2ba4b 0-2, 3a48571f 0-3, b5dacfe6 0-4; the post is QUEUED: PostEvent T15867 through the pending
Deferred VM+8 -> executor f_8D8A86 -> runner PostNodeEvent f_6E49F6, the 'flow post' function, applied next runner
tick); if VM+72 != 0, f_299EF(VM+72, GUID) (T13046.s0, then T5378.s1 on the listeners = R15: ScriptGameCompletion
{C,1} and stat 702d5a0c = C when C is in the 132-id whitelist; 5ae70594, c8513199, 3c9b93b4 are). A code above the
type's maximum stores the result and tokens but posts nothing (node stuck, later results ignored); > 4 stores nothing:
tools must refuse both. NOT written by the call: Discovery 0x80 and the stats bus; add them as the jump does
(f_124BBA): F704(C, 7) 0x124CE8, B348(C) 0x124CFB, next frame D247(C, 1, 0) 0x124DDF, C = content name hash. No
await / newtask in f_14823C, f_1478E4, f_147562, f_299EF, f_4202F, 48391b87 f_2a0dd, f_6E49F6, 0e8e47d1 f_10AA55; the
call tree runs code of 17ca1d94, 08d17348, 48391b87, 0e8e47d1, so the thread's root must import 17ca1d94 and 0e8e47d1
(story000 does; 17ca1d94 itself does not import 0e8e47d1). Reaching the behaviour: binder T20563 (only newstruct at
08d17348 0x9C30FF in f_9C2E89; [B+8] = runner, [B+16] = [B+24] = executor T12027) -> D = [E+0x28] Dictionary<int,
T1558> -> entries [D+0x10], stride u32 [arr+0x10], entry i at arr+0x28+i*stride, key at entry + u8 [D+0x29], value
at entry + u16 [D+0x2C] (x86 FindEntry 0x524F840; expected 8 / 16 / 40 never observed) -> T1558 {+0 desc ([desc+8] =
node), +8 behaviour, +16 components}. Waiting test (author's, not re-derived by a verifier): [beh+8] == node,
[beh+0x78] == 0, u8 [beh+0x7E] == 1, GUID [beh+0x58..0x68] != 0, Deferred [beh+0x10] of type (08d17348, 22700) with
delegate [+0x10] != 0. Content off on idle content (0x4A918B0 -> 0x5AAB2C0 -> 0x1D1EA70): nothing unless record byte
+0x24 bit 0; erases the GUID from the enabled set [0x7BD6168] (what IsOn reads) and queues {GUID, 0} on ring
[0xA922E18], drained 13 per call by 0x2B2DA40 -> 0x2B2DB50 (NOT decoded): clean removal of the map offer is not
verified. No script-state test anywhere: a pass on a mission whose script runs switches its content off under it
(not analysed; idle offers only).
Load path (findings/loadpath.md; loadpath_blocks.py, loadpath_check.py; C1-C6 confirmed). 08d17348 f_76F8A3 (run once
by the service host e435bf6c f_978CC through T17881.v18) RESUMES the saved ScriptFlow unless (a) store byte T3869+76
is 0 (s10 = f_1002C0, 0x76FA7C) or (b) header Version (+4) and Id (+0) are both 0; only then root start (T4540.s12
0x76FAAF, store.s24 rewrites the lists). Of T3869's own methods only 17ca1d94 f_100328 writes +76 (sets 1, then calls
the multicast at T3869+80; registered by T3869.v34 through _0x06553FFF8EA70F66(f_100328, 12), mask 12 not decoded).
Migration status never leads to a root start (switch 0x76FC5A: cases 0..3 and default -> L_76FC71); IsRunning is not
read (s5(true) after a resume, 0x76FDA3); f_76F8A3 itself reads no other block or header field (callees f_6F353B and
the T4540 methods not checked). A second root restart exists, 08d17348 f_410279 (T20507 MoveNext: stop runner,
s5(false), _0x22844F89B113115E(0), root context, Initialize, s24); no caller, ldftn or vftn found (negative only).
The 2026-11-30 test slots still exist (save-backups/test-slots SARC0001..5 = SP slot-out..slot4-out / fwd-out, md5):
t1 = prologue container + Gone Fishing ScriptFlow, ScriptFlowTaskLog, ScriptInitialSpawn, ScriptGameCompletion,
ScriptWorldEventSequence, story % 0.99 -> 2.97 (Stats_2 and header +0x158); t2 = t1 + header +0x154..+0x15B; t3 = 78
Gone Fishing blocks + the prologue's Inventory_2, Vehicles, ScriptVehicleTracking, Stats_2; t4 = t3 with Gone Fishing
Stats_2, outcome recorded nowhere. Donor = manual save sarc0000-1337 SARC0000 v1 (not autosave v41). All keep the
prologue header time 6b0da2fd and carry a valid ScriptFlow (4099 / 5b5eeffe, 223 ids, all in the graph), so by
f_76F8A3 they would resume Gone Fishing: static analysis does NOT explain the prologue fallback of t1-t3. Either the
store never got that container (new game or another save loaded; cf. 'no visible story save -> NEW GAME') or the story
was reset after the load. Header +0x154 = slot-list data as far as checked: its source [0x78CCD80] is read only by the
header writers 0x289A590 / 0x289B800 / 0x28B8330; the parser 0x28D0450 is called only by the enumerators 0x28D2330 /
0x28D3410 (blob 1: u32 +0 == 6, +4 size, +8 data hash, +0xC header hash, size >= 0x171; savecore writes all); the
reader of the copied +0x154 is not found (its meaning was read off the load menu live: section 'Offline skip'). Position and model are saved twice: PlayerPed e528fe31 {#0c928991,
#4e97df33} and ScriptInitialSpawn ec2a7ce9.#dee94c27 {#2118c848, #72f469e2, #98775f68 time}; they agree in every
game-written save and disagreed in t1 / t2; which one places the player is unknown. One 'flow active' right after
loading a copy of t3 separates the cases: the New-Game 13 (with 5C26B547; vclog-copy 1154) = root start, no data;
the prologue save's 13 (no 5C26B547, plus 92396B93) = another container loaded; Gone Fishing's 223 = resumed (a
later change to root ids = a reset).
Later (2026-12-03): the game opens the story save with the newest header time (section 'Offline skip', (3)), and
t1-t4 kept the prologue's time, the oldest of all saves: where the game picked the save itself, that favours
'another container loaded' (findings/loadpath.md H1). The one-load test above was not run.
Instance (findings/instance.md; instance_check.py 31 asserts ALL OK; C1-C4 confirmed, C5 uncertain). T13046.s1 =
T7817.v9 f_665D29 (only implementer) answers every request with ONE synchronous T198.s0(guid) = T11823.v4 f_6A35EF
(only concrete T198): f_247F32 (filter delegate T11823+16, null from the only ctor f_7006AF; then 48391b87 T222.s7
query, key 0x20d6dc2e3659fd + GUID) -> _0xECBFED88A18A9D7F -> T3937 {GUID, +16 name hash C, +20}, null only if not
found. No content on / off / running / completed read, no script launch, no streaming: idle content gets the record.
Fast path when the store is ready (T198.s5 = T11823 byte +28) AND IS_SCREEN_FADED_OUT AND in-flight +56 < +64*10
(+64 = 80); else queued (f_60E95A), dirty +0 = 1, event +8(this, 1); the pump T7817.v7 f_666138 drains the whole
queue per update (limit +64, x10 faded). Early outs: +60 set (dispose T7817.v14 -> f_756CCD, which also completes all
queued requests with null) or default GUID -> FromResult(null), and the jump then skips completions / Discovery /
stats; a pending request for the same GUID is shared. No timer, the token is never read. Ready +28 = 1 after the
T222.s60 load succeeds and 48391b87 f_ECAF is true (f_338986 0x338A5C), or with no store handle; v10 f_247BCD clears
it. It can hang only if the store is never ready, +60 is set, or the dirty T7817 is never updated: its per-frame
updater is NOT pinned (candidate e435bf6c T1073.v7 thunk f_2CD25 = T7817.v15). Store = zdatb content DB strongly
indicated, not proven (key not in the zdatb; world id G_aae3b70+0xD0 unresolved). Verdict (uncertain): a bare jump
without a fade completes only if that service is updated while dirty and the store is loaded (one update drains all);
fading out first (IS_SCREEN_FADED_OUT = 0x20D007B80AB8D37F, handler 0x3CD4910) gives the synchronous path, but the
fade command natives are not identified. Watchdog: queue count [[obj+8+24]+8+16], dirty [obj+8], ready
[[obj+8+16]+8+28].
Ticker (findings/ticker.md; ticker_check.py 29 checks ALL OK; C1, C3-C5 confirmed, C2 confirmed as mechanism). The
applier Update T3813.v7 (0x628E2A) is called by native code. T3813 implements e435bf6c T2182 (fc074b84560100a3),
bound by case-sensitive joaat names in binder 0x29CE340 (get_RequiresUpdate 6ca0bb69, add_ / remove_
RequiresUpdateChanged 44f71848 / b48b1bbf, Update = uncracked 6db1409b). 08d17348 f_9C2E89 creates the applier
(0x9C3253) and adds it to story000's builder scope (0x9C32A9; story000 0x50428 passes the builder). e435bf6c main loop
T1073.v7 hands that list to _0x584E70EE794A16F5 (0x107ACE; 0x29CC220 -> 0x29CE220 -> host ctor 0x29CED60: owner =
current thread, host+0x51 = config+14, each T2182 registered by 0x29CF910) and calls host.s1(true) (0x108B73;
SetEnabled 0x29D0D20: host+0x50 = 1, G_7BC4D78++). config+14 = builder+18 = 1 (0xE7693, also f_8BD14, 0x2E527; the
only clearer f_8BDB2 has no static caller; Build f_8BDD4 0x8C02F -> 0x8C072). Per frame (inferred): 0x29ED110
(G_7BC4D78 != 0) -> 0x44F550 (host+0x50 / +0x51 == 1; skipped if [G_7BC4FF0+0x6F6] & thread+0x39E, mask = pause by
inference, +0x39E default unknown) -> 0x44F5A0(host, 1) -> 0x29D0DC0 (entry+0x45 RequiresUpdate == 1) -> 0x53171D0
kind 2 -> 0x53172B0 pending bit -> slot task 0x29ED500 -> 0x29E5A80 (thread scope 0x66080; skipped unless thread
state +0x344 is 1/2/3) -> 0x29D0F30 -> 0x51860 Update. The applier sets RequiresUpdate itself when the job starts
(big.asm 0x82C762..0x82C78C). So the game ticks a jump started on the story000 thread; that it runs to the end is
NOT shown (scripts can also reach T3813.v7 through base slot T20431.s7: big.asm 0x40C4E5, uncalled, and 0e8e47d1
0x25F226, whose child is probably not a T3813). Awaits: chooser T13766.s0 cannot block (4 impls, all FromResult);
T18486.s0 = 17ca1d94 T3839 (f_225828 -> f_1E504F -> f_1529F9 WhenAll over a T17616 collection, empty when story000
0x29B1E builds it; what fills it is unknown). Stall fallback (not built): per-frame script_call 0x628E2A argc 1
{applier}. Context swap: runner Initialize T15749.v14 f_31C742 replaces runner+0 (+120, rebuilds +216, resets +224)
and raises +88; executor T12027.v16 f_8D7DF0 -> f_8D95D2 -> f_950BBF unsubscribes f_8D8A86 from every behaviour
command, clears its maps and awaits T12904.s0(false) on every old behaviour (0x950E6B); for content (T4883) that is
f_22ACDD: removes its GUID listener and state subscription, does NOT switch content off or call store.s26.
store.s24 = T3869.v29 f_100007 REPLACES the save's in-progress (+32) and finished (+40) lists (answers 'replace or
merge': the 13 save-finished ids outside the job set are dropped); the ContentId set (+64) is untouched (writers s25
0x148416, s26 0x1932EF; v34 serializer).
Tools built (VH = vicehook repo; REPO = this repo):
- VH src/flow.cpp + console.cpp + README (core ViceHook.dll): 'flow' / 'flow active [N]' / 'flow finished [N]' /
  'flow node' / 'flow guid NODE' (behaviour, GUID, name, type, valid codes, result, listening, Deferred) / 'flow post'
  / 'flow pass NODE [CODE]' (checks: exactly one runner, valid code for the type, waiting test, Deferred with a
  subscriber, story thread importing the behaviour's 17CA1D94; calls 0x14823C with {beh, code, 1}; then F704(C,7),
  B348(C) and next tick D247(C,1,0) when C is in its 19-node chain table, else 'not sent') / 'flow ctl|stop|start' /
  'flow jump NODE.. [flags=30] [restart=1] [timeout=18000]' (refuses if busy or the content store is not loaded;
  StopFlow, set allocation, Jump; flowTick reports every 600 frames and 'done after N frames: IsRunning, active
  nodes a -> b, runner context changed'; calls StartFlow if left stopped). A faulted script_call restores the thread
  state byte, sets g_vmSuspect and refuses every later VM call until the game restarts. Checks: Release + /W4 0
  warnings, selftest PASS (39), reloadtest PASS, vhflow_check.py ALL OK (49). Review of pass 2: ok with 6 minor
  issues; all 6 handled in pass 3. Review of pass 3 (workflow 'vicehook-flow-review', 5 lenses, each finding
  attacked): 15 minor findings, 13 fixed in pass 4, 2 rejected (the story-thread refusal keeps no 'try again': the
  elected thread does not change, so a retry would loop); final read: install. Pass 4: a script call that does not
  return (thread state not 2 after the run, x86 0x3DE7D62) or a faulted newobj also sets suspect; stop / start / jump
  / pass / post refuse up front while suspect; the jump reads the VM heap's collection count (TLS block +0x1470 ->
  +0x3978, incremented at 0x3E1B20D / 0x3E1B347) after the comparer call and refuses with 'a garbage collection ran
  while the set was built' if it changed after newobj or any Add; a restart=1 jump that ends stopped after its
  first frame (f_703f7d null-context exit 0x7040E8) now gets StartFlow too; 'flow post' refuses while a jump is
  watched; listings cut by N end with '(listed N of M: give a larger N)'; NODE arguments are read as hex (0x
  optional); a .run line over 1023 characters is no longer split. A collection started by another OS thread between
  the last count check and Jump's argument copy would still go unseen. Limits:
  nothing ran live (then; flow, active, finished, guid, pass, post, ctl, stop and start ran live 2026-12-02, next
  section; 'flow jump' never); 'idle offers only' is not enforced (no signal decoded); applier / service come from the
  heap scan, not the controller; 'flow post' / 'flow jump' still pick the biggest runner; the fault path has no
  offline test; direct native calls (F704 / B348 / D247) are not covered by the suspect flag.
- REPO research/pso/skipdrive.py (+ skipdrive_test.py): Route R driver. Reads the newest 'flow active' / 'flow
  finished' blocks from ViceConsole.log, checks them against runner_sim's prediction, writes the next lines (flow
  pass / flow post / listings) to ViceConsole.run; STATUS act | wait | done | stop. 'python -I skipdrive.py step
  <ViceConsole.log> <state.json> --run <ViceConsole.run> [--accept]', 'plan <SP>/flow/97d0c460.json', 'selftest'.
  Checks: selftest ok; 7 virtual-game cases ok (lazy 134 steps, eager 38, scratch 140, tryagain 135, nopass 134 with
  one accept; tamper and wrongport stop as they must); plan reaches A03CE927 in 68 steps. Review: 7 issues, all
  fixed, re-check ok. Limits: runner_sim is both the virtual game and the predictor; port check for passes only;
  --accept on a delayed (not lost) action can deliver a result twice (the runner drops events of finished nodes:
  unverified live); a crash between the state and run file writes leaves pending lines to paste by hand.
- REPO test/mkch2.js + test/flowdiff.js: Route S candidates built from the Lab Fees container, in H:/GTA6/save-backups/
  ch2-candidates: one (SARC0006, save_apply's Pipework pass: 241 in progress / 28 finished), play (SARC0007, 17
  results by the sim: 321 / 714, tokens +82 -11) and jump (SARC0008, jump model: 530 / 556, tokens +29 -9); play and
  jump give mtl_wake 3c9b93b4 Discovery 0x140 and DiscoveryOrder [3c9b93b4]; tokens follow the dd87b432 holder rule
  and bucket order. 'node test/mkch2.js <src> one|play|jump <root>', '--selftest <Lab Fees dir>'; 'node
  test/flowdiff.js <dir A> <dir B>'. Checks: mkch2 selftest 9/9; all 3 'verified and wrote'; loadpath_check exit 0
  on all 3; flowdiff selftest (4 real passes) ok; source md5 unchanged. Review: 5 issues; 1-3 fixed, 4 (counter
  456ae73c/03708456 +1 per pass) rejected with evidence (the Prologue pass left it), 5 report-only; re-check ok.
  Limits: play has 11 and jump 57 in-progress entries of types no game-written save ever had in progress; new
  ambient objectives lack ScriptAmbientObjective #af556d70 entries; Discovery 0x140 follows one precedent;
  mission-script flags / ints / stats not written; jump's finished list is the merged set, while the game's jump
  REPLACES it (ticker/C5). Later: these candidates were never loaded in the game; storyskip.js replaced them
  (section 'Offline skip').
- Check scripts (REPO research/pso, python -I, read-only): resultcall_check.py, instance_check.py, ticker_check.py,
  loadpath_blocks.py, loadpath_check.py <container dir> <dump.json> (run it on every built candidate), vhflow_check.py
  <SP> <VH>/src/flow.cpp. resultcall_sketch.cpp is the untested first sketch, superseded by flow.cpp.

## Live tests 2026-12-10: flow arm and Route J (ViceHook 0.4.0)
- VIctory, from the game's autosave 'Recalibration' (tests-20261202/keep-v127-14-missions), real saves parked by
  livetest.ps1 and checked against REALBAK after. 09:58:28 'flow arm 9FD70CAD 553AED00 A03CE927', then 'flow pass
  0xC86B8CD3' (Tourist Trap). flow arm passed Home Sweet Home 09:59:54, Discharge Time 10:01:14 and mtl_wake
  10:02:11, each on the frame it came on (listening 1, runner ticking); no mission started. The game autosaved
  10:03:09 '(Autosave) What's in the Bag?' (kept: save-backups/tests-20261210/keep-arm-chapter2-v93): the chapter 2
  entry of the 2026-12-02 final run, in 4.7 minutes instead of 7 and with no console burst.
- Route J: then 'flow jump 33EE17F7 timeout=6000' (Girls' Trip, three chain steps on): StopFlow, Jump with one id
  (flags 30, restart 1), done after 192 frames, IsRunning true, active nodes 577 -> 689, runner context changed; the
  game's clock went to night and Girls' Trip was active and listening (on offer) half a minute later. What it
  wrote and a save after it: see the next section.

## Live test 2026-12-10 (afternoon): Route J's save (ViceHook 0.5.0 build)
- VIctory, from keep-arm-chapter2-v93. ViceMenu's self-test ran first (spawned a car, the cash cheat took the
  carried cash $146 -> $20,000). 11:30:47 'flow jump 33EE17F7 timeout=6000': done after 177 frames, active nodes
  577 -> 689, as before. The game wrote v95 at 11:30:52, *during* the jump, right after its StopFlow (flow header
  running false, in progress 578 -> 577): not a post-jump save. No autosave followed by itself; the console's
  '_QUEUE_SAVEGAME_OPERATION 0' (what the content behaviours call after a pass, flow.asm 157514/1577d5) wrote v96
  '(Autosave) Overnight Charges' 11:34:20. Kept: save-backups/tests-20261210/jump-v95, jump-v96; the offline twin
  (mkskip.js v93 33EE17F7) in save-backups/skip-candidates/jump-twin-33EE17F7; diffs in H:/GTA6/larp-test/v050.
- v93 -> v96 (flowdiff): in progress 578 -> 537, finished 364 -> 576 (+234 -22), completions +2 (e5de4b4d,
  145c5b23), Discovery 0x1c0 on both and on 0094c57a, story % 30.69 -> 32.67, +0x158 32.670, 702d5a0c = e5de4b4d,
  88b7a27f = 1 on both.
- Twin -> v96: the same story %, +0x158, completions and those Discovery bits. The jump save differs in: 22 old
  finished ids dropped (as decoded: the jump replaces the lists), 22 rows of stat 6c7628d0 reset to 0 (per-mission
  values, up to 1003286), more of the flow moved on (in progress 591 vs 537, finished 375 vs 576, cc9c15c2
  discovered), and the carried cash of the lead (6cd9e9f2@b3634b85) was 0 (v95: 20000; the story step it lands on
  may take it).
- v96 loaded again cleanly (relaunch 11:36: 537 active nodes, IsRunning true, controller idle).
- Verdict: a live jump is no better skip for the editor: it loses the dropped finished ids and the 6c7628d0 rows
  the offline skip keeps, and the editor's page is offline anyway. storyskip.js stays the skip; 'flow jump' stays a
  research tool.

## Live test 2026-12-10 (afternoon): skiploop.ps1 end to end with flow arm
- VIctory, from keep-v127-14-missions, `skiploop.ps1 -Save v127rec -Fresh`. First run (11:38): the driver passed
  Tourist Trap with `flow arm 9FD70CAD 553AED00 A03CE927` in front; ViceHook passed all three (11:38:4x, 11:39:36,
  11:40:39) and the game autosaved the chapter 2 entry, but the loop had stopped watching the arms at the next
  listing and ran out of 'nothing to do' listings (15 in 30 s) while Discharge Time was still to come.
- Fixed (the watch lasts until every armed node is passed or the arm's time is up; 'nothing to do' while a node is
  armed lists again without counting) and run again 11:43: Home Sweet Home 11:43:51, Discharge Time 11:44:34,
  mtl_wake 11:45:32, 'DONE' after 15 steps, no mission started; autosave 11:46:37 '(Autosave) What's in the Bag?'
  (kept: save-backups/tests-20261210/skiploop2-ch2-v94). Against the morning's keep-arm-chapter2-v93: the same
  label, completions, Discovery and story %; 110 fewer in-progress nodes, 29 fewer content GUIDs, 7 fewer tokens
  (not looked into). Logs: H:/GTA6/larp-test/v050.
- larp (updated to dd35cab, run on a copy of its data): ViceHook 0.4.0's self-test passed, 'flow' and 'flow ctl'
  found the runner through the new slot search (program at 0xEA7000000 there, not 0x550000000), and 'flow arm
  531D79BB' passed Doggie Bag (an offer) in the frame it was armed.

## Live tests 2026-12-02: Route R works (17 passes, Lab Fees -> chapter 2 state)
Run by the lead on copies of the Lab Fees container (real saves parked; helpers livetest.ps1, skiploop.ps1,
lt_active.py, maintained in research/live; ViceHook pass 4 build of 12:30). Logs: mods/ViceConsole.log,
SP/lt/skiploop.log, SP/lt/skipstate.json.
- Step 1 (12:44, one result): 'flow' / 'flow ctl' / 'flow finished' / 'flow guid' all answered as predicted (one
  runner, 239 active = the save's list, 27 finished, IsRunning true; dictionary offsets +0x29 / +0x2C confirmed; BE16EF50
  name 5AE70594, 3A0F4AB6 name C8513199, both result 0 listening 1 with a Deferred). 'flow pass 0x3A0F4AB6': 'the
  handler returned', F704 / B348 / D247 sent; 5 s later 239 -> 241 active, gone 3A0F4AB6 9AAB9E18, new 50174ED9
  5A0EE5AD AC748014 C4AD99B0, finished + 09429AED: EXACTLY the simulator's prediction. The game AUTOSAVED 8 s after
  the pass; flowdiff Lab Fees -> that save: label '(Autosave) Lab Fees' -> '(Autosave) Pipework', completion +
  c8513199, tokens + 207ca153, Discovery c8513199 0x140 -> 0x1c0, DiscoveryOrder minus c8513199, stat 702d5a0c =
  c8513199, story % 9.90 -> 10.89 (header +0x158 too), 88b7a27f@c8513199 = 1, 6c7628d0@c8513199 = 67. Against
  candidate 'one' only the % (the model does not raise it), 6c7628d0 and world drift differ: the save model holds.
- Timers do not run during the load-in camera: Brian's text node 08FF1023 appeared only after a key press gave
  control (then at once). Texts are NOT delivered by themselves in this setup (070FC0CB sat for 5 minutes): the
  driver pushes them with 'flow post NODE received' after its grace time.
- Step 2 (12:51-13:30, skipdrive on a fresh copy): all 17 results delivered in the driver's order (BE16EF50 3A0F4AB6
  8D1D5CB9 CF59487D 2BDCBCCF 82F71C77 286E9662 018E507B EA7EAE22 9958F01A CD5BE500 8A13EAEB C0247E09 25012A4D
  C86B8CD3 9FD70CAD 553AED00) plus about 30 posts; STATUS done at step 148: A03CE927 (mtl_wake) active and listening,
  4AEDFD61 active, 8659041E and FD99277F finished; 454 active / 348 finished (model 'play': 321 / 714).
- What the driver's checks got wrong live (all handled in research/live/skiploop.ps1, one fixed in skipdrive.py): the
  runner spreads a port's fan-out over many ticks (budget), so 5 s after a pass the state is BEHIND the prediction for
  up to a minute (Hey Arnold! ~30 s, Buck Me 291 -> 375 nodes ~1 min); list-B ends reach 'finished' late too
  (skipdrive now says 'not finished yet' instead of 'answered on another port'); instant leaves ('characters') and
  nodes below texts / comms items the game delivered itself show up as 'left / appeared, not predicted'; a prediction
  that waits on an undelivered text never comes true (accept, then the driver pushes the text).
- STALL at pass 10 (13:16:47, Building a Life 9958F01A, 20 s after Clear Skies): the handler returned, result 1 was
  stored, but the node stayed active and NOTHING moved for 5.5 minutes, not even a direct 'flow post' (IsRunning true,
  busy 0; a 2-minute timer did not fire; autosaves had stopped at 13:15:55). 'flow stop' + 'flow start' revived the
  runner at once and the queued events applied. Runner object +0x20 was 0 while stalled, 1 after (and the dword at
  +0xEC 0 -> 1): heap snapshots SP/lt/heap (stalled) and SP/lt/heap2 (revived), tools research/live/lt/heapsnap.py and
  heapobj.py. Confounder found afterwards: the workstation had been LOCKED since 13:05:10 (the run went on behind the
  lock for 11 minutes before the stall). The game did not autosave again after 13:15:55, so the chapter 2 state of
  this run exists only in memory. Cause: the next bullet (offline reading of the snapshots: findings/stall_*.md).
- CAUSE OF THE STALL, found the same afternoon (the lock was a red herring): the pause menu showed 'Chapter 1 - Building a Life' with Retry Checkpoint / Restart
  Mission. Building a Life had STARTED BY ITSELF the moment its content came on (the player stood at its start),
  before the driver's pass 20 s later. While a mission is in progress the game holds the runner: runner object
  +0x20 = 0 (1 when free; read live in 3 sessions: 0 during Building a Life, 0 during Home Sweet Home with node
  34D3CFB7 'config=missionactive' active, 1 otherwise), it does not autosave and refuses a manual save ('mission
  is in progress'). A pass given then is stored and queued, not applied; StartFlow forces the runner on while the
  mission script keeps running (the game then never autosaves): do not do that.
- Missions that start by themselves when they become available: Building a Life (9958F01A), Home Sweet Home (9FD70CAD:
  switches to Lucia, 'Grab Jason's stash'), Discharge Time (553AED00: at least when loaded from a save that has it in
  progress), mtl_wake (A03CE927: the CHAPTER II title card and cutscene). They must be passed before they start:
  skiploop.ps1 (research/live) puts a burst of 'flow pass NODE 0' attempts (one round every ~0.15-0.27 s) right behind
  the pass that leads to them; each attempt is refused until the node waits, then passes it. Worked 5 of 5. VH since
  14:34: 'flow pass' and 'flow post' refuse while runner +0x20 is 0 ('the runner is paused (a mission is probably in
  progress): refused, nothing done'); A03CE927 -> 3C9B93B4 added to its name table (15:34 build).
- FINAL RUN (15:36-15:43, from the game's own autosave 'Recalibration', 14 passes, player parked away from the
  house): Tourist Trap passed by the driver 15:36:29, then the burst passed Home Sweet Home 15:37:06, Discharge
  Time 15:39:09 and mtl_wake 15:42:09; no mission started, runner flag 1 throughout. The game AUTOSAVED 15:43:03:
  label '(Autosave) What's in the Bag?', completion 31 (+ bbbbebf6 1a05c1ab f59bc26a 3c9b93b4 and the game's own
  e48c934a eab842ac 0094c57a), story % 30.69, stat 702d5a0c = 3c9b93b4, tokens + 63f7f2eb (FlowChapter2) b09393b7
  cea793f5 d1181256 f5ed0a5f c69b1aa7 ..., - 01612dbb (FlowChapter1) b580be59: the chapter 2 entry exactly as
  decoded. After it: 468 active / 363 finished, 4AEDFD61 active, story mission mtl_ambul 'Ambulance Chaser'
  (4D0DD718) and contact mission 'Overnight Charges' on offer, flow tasks 'Take Care Of Jason' / 'Just Moved In'.
  RELOAD TEST: game closed and started again on that save: 468 / 363 again, Lucia at the Starlet Motel, free roam,
  next autosaves written. Saves kept in H:/GTA6/save-backups/tests-20261202 (keep-CHAPTER2-v128-1543, -v130;
  keep-v117-8-missions, keep-v127-14-missions, keep-v128-16-missions).
- Every save the game wrote during the skips loaded in a fresh session and resumed (v117, v127, v128, v129).
- Emulator, not the save: when the chapter 2 opening was left to play (14:43-14:47), VIctory lost its graphics
  device right after the cutscene (0x887A0006, log victory-nvidia-play-20261202-223616-6412.log). Passing mtl_wake
  as well avoids that scene; the motel itself rendered fine after the reload.
- Not done: step 3 (flow jump) and step 4 (offline candidates) were not needed (saves written offline by storyskip.js
  were load-tested later: section 'Offline skip'); what the skipped missions' own scripts would have written (money,
  items, phone contacts, ScriptContentPersistent flags) was not compared with a played save; a VH command that arms a
  pass inside the plugin (frame-exact) would replace the console burst.

## Live-test procedure (prepared; steps 1-2 were run, see 'Live tests 2026-12-02'; step 3 not run)
What was run (status 2026-12-03): step 1 done 12:44 on 2026-12-02, as predicted; the game's own autosave served as
the saved result. Step 2 done 12:51-13:30 (stall at pass 10, cause: a mission had started by itself), then the final
run 15:36-15:43 from the game's 'Recalibration' autosave reached chapter 2 (results: 'Live tests 2026-12-02'; logs
and snapshots SP/lt; saves H:/GTA6/save-backups/tests-20261202 keep-*). Step 3 (Route J) not run. Step 4 not run with
the mkch2 candidates (save-backups/ch2-candidates were never loaded); saves written offline by storyskip.js were
load-tested instead (section 'Offline skip'). The Lab Fees container named below: a copy (SARC0015 v92) is in
SP/eg/editor/saves/0009000000000001/00000000-0000-0000-0000-00007952987a.
For the lead. Every step: the game is closed while saves are placed; the original Lab
Fees container (saves-hidden-20261201/SARC0015 v92) is never loaded or changed, only copies (the game deletes older
versions of a container on autosave and silently starts a NEW GAME when no story save is visible); deploy the
current VH build. Console lines go one per line into ViceConsole.run (beside ViceHook.dll); output lands in
ViceConsole.log and ViceHook.log. Global abort: a 'script_call faulted' / 'suspect' line -> quit WITHOUT saving; any
'refused' line -> nothing was changed, stop that step and report the line; save only into a new slot.
Order (by risk and information): 1 first (read-only lines, then one result: it tests the primitive Route R rests on,
and its real save checks the save model offline, which makes loading 'one' unnecessary); 2 next (same primitive x17;
gives a real chapter-2 save, the best reference); 3 after (more unknowns: StopFlow, VM allocation, multi-frame job,
T7817 updater, T18486 await, old offers left on; step 2's save is the yardstick); 4 last (no VM calls, but each load
costs a test run and t1-t3 fell back unexplained; correct the candidates offline against step 2's save
first, then load once). If step 1's 'flow guid' refuses, Route R waits for a VH fix: go to 3.
1. Route R, one result (Pipework 3A0F4AB6), copy of Lab Fees. Send: 'flow' / 'flow ctl' / 'flow active 400' /
   'flow finished 100' / 'flow guid 0xBE16EF50' / 'flow guid 0x3A0F4AB6'. Expect: one runner; controller busy 0,
   IsRunning true; 239 active incl. BE16EF50 3A0F4AB6 6D00A899; finished 27 (first live 'flow finished'); for
   3A0F4AB6 'name 0xC8513199 type 0x35D4C724 (codes 0..0) ... result 0 listening 1 deferred 0x..' (BE16EF50: name
   0x5AE70594). Abort if guid says the dictionary 'does not look as expected' (keep the printed count / entry size /
   offsets) or the behaviour is not waiting. Then send 'flow pass 0x3A0F4AB6' / 'wait 5000' / 'flow active 400' /
   'flow finished 100' / 'flow guid 0x3A0F4AB6'. Expect 'calling the result handler 0x14823C with code 0 (port
   0x362E5B2F)', 'the handler returned ...', 'Discovery F704(0xC8513199, 7) sent; stats bus B348 sent', then 'flow
   pass: stats bus D247(0xC8513199, 1, 0) sent'; model (candidate one): 3A0F4AB6 and 9AAB9E18 leave, AC748014
   C4AD99B0 50174ED9 5A0EE5AD appear, F73A481E count 2, finished +09429AED; guid: not active. Look whether 'Collect
   Mandy's Rent' left the map. Abort (no more passes) if 3A0F4AB6 is still active or other ids moved. Save to a new
   slot, quit; offline: 'node test/flowdiff.js <Lab Fees v92> <new>' and '<one dir> <new>'. Expected vs Lab Fees
   (= flowdiff of 'one'): completion + c8513199, tokens + 207ca153, Discovery c8513199 0x140 -> 0x1c0, stat 702d5a0c
   = c8513199, 88b7a27f@c8513199 = 1. Any difference against 'one' is a model error to feed back.
2. Route R to chapter 2, fresh Lab Fees copy (the driver seeds from the Lab Fees dump; continuing after step 1 is
   possible but untested: expect stops and --accept). Delete the old state file; send 'flow active 5000' / 'flow
   finished 5000'; then run 'python -I research/pso/skipdrive.py step <VH dir>/ViceConsole.log <state.json> --run
   <VH dir>/ViceConsole.run' after each new listing until STATUS done or stop. Expect about 17 passes and up to ~40
   posts (lazy model 134 steps; fewer if the world fires nodes itself); done = A03CE927 active. At a stop: a listed
   node with components or a restricted mode = simulator gap -> --accept; a chain content node that left / appeared
   unexpectedly or 'answered on another port' -> stop and report, do not accept. Save to a new slot; flowdiff it
   against Lab Fees and against candidate play; the driver's CHECKLIST lists what Route R does not write.
3. Route J, fresh Lab Fees copy. Send 'flow ctl' / 'flow jump 0xA03CE927' (flags=30 restart=1 timeout=18000 are the
   defaults). Expect 'before: ...' (store loaded), 'StopFlow', 'Jump: set .. with 1 ids, flags 30, restart 1', 'Jump
   returned task .., busy 1', 'busy for N frames' every 600 frames, then 'done after N frames: IsRunning true, active
   nodes 239 -> about 530, runner context changed'. Then 'flow active 5000' / 'flow finished 5000': model ~530 active
   / ~551 finished, A03CE927 and 4AEDFD61 active, 8659041E finished. Known leftovers: BE16EF50 / 3A0F4AB6 content
   stays on (the swap does not switch it off), so their offers may still show; 13 old finished ids drop. Abort:
   'content store is not loaded' -> do not retry; 'a garbage collection ran while the set was built' -> the flow
   was restarted and nothing jumped, one retry is fine; 'still busy after 18000 frames' or IsRunning false -> do not save,
   quit (stall: the fade or the per-frame 0x628E2A fallback is not built). Save to a new slot; flowdiff vs Lab Fees,
   vs candidate jump and vs step 2's save.
4. Route S: 'one' only if step 1 could not produce a save. Then 'play', then 'jump' (one load each; copy the
   candidate container into the live saves folder). After load: 'flow' / 'flow active 5000'. Expect 241 (one), 321
   (play) or 530 (jump) ids, A03CE927 among them for play / jump; check whether mtl_wake shows on the map. If the game
   starts the prologue or a new game: 'flow active 5000' anyway and compare with the loadpath sets (New-Game 13 with
   5C26B547 = the store got no data); do not save.

## Offline skip, the editor and its load tests (2026-12-02)
Engine REPO/storyskip.js (no Node / DOM; the page embeds it, test/mkskip.js is the CLI): runner = runner_sim (R1-R15)
+ the dd87b432 holder-token rule; planner = fullchain's goalsim (per step: what the next chain step still needs, the
world pushes on that way and ONE content result) + R16 (raceFirst, below); writer = findings/savetruth.md 6. Data
storyflow.json from research/pso/storyflow_build.py (graph, behaviours, 93-step chain, 266 missions, menuIndex).
Choice of engine and page design: findings/editorfit.md; chain and gates: findings/fullchain.md.
- First round (build, review, fix; stopped 18:30, finished afterwards). Editor: Complete on Protective Custody reads
  the outcome at click time; missions() calls a record-less mission played only by a result token / a node fed by it
  alone / a chain step another mission needs; Undo refuses once the save changed after the skip. Engine: E1 story %
  = min(100, float32(0.99 x type-1 records)) ($0x56a4ee91 = 1 only), 100 once eb86f9e1 is set, and then +0x158 = the
  total % (the game's end autosaves). E2 verify() judges only what the skip touched (an in-progress entry as the
  source had it is skipped: a read text cb534cdb has mask 0x5) and accepts the token order of a 512-slot table with
  linear probing (keep-CHAPTER2-v130 has 63f7f2eb behind 157bc6eb / 046378ec); 18 game saves had failed it. E3 a
  holder held by its components (R12) gets its token on write (Caught Slipping 6E99A861 was refused). E4
  NO_DISCOVERY (04914e8d 0044803f 9530ab91 never get the 0x1c0 entry) and, when the story ends in the skip, a mission
  still on offer is 0x40 (Thrillbillies 03cdad54: 0x40 in all six end autosaves, 0x140 mid-story). E5 skiptest fails
  on unexplained node differences and on nodes finished only in ours, and checks the end against the game's
  autosaves (d) and the game's own saves (e).
- The 12 skiptest failures: 5 (CH3A -> CH3DC) were the test's lineage: CH3A is the 17:41 autosave of an earlier
  session whose world had finished B5627D2E 08B6757F 2CDE5522 4DC977A2 7B6AFE2D; the step now starts from the
  candidate the 17:54 session loaded (_prev-before-engine-fix/ch3, read only): 0 lines. 6 were an engine defect,
  fixed by R16: before a result the planner tries it on a copy of the runner; when an instant node would cancel
  (list B) a world node whose firing would cancel that node in turn, and the world node can fire by world pushes
  alone (no result, hold or stateful gate), those pushes go first (the game: timer B3806E76 -> message 1A8666A0 ended
  BDCE1EA0 before Home Sweet Home; else the texts toward Maritime Disputes die). Evidence: one race (keep-v117 ..
  CH2); R16 also fires before Making Gainz (518DFA76) in ch5 / end skips, unseen in a game save. 1 (2100AB78) is
  timing: accepted by one named rule (finished only in ours, behind a world node the game has in progress).
- Live results 17:26-18:11 (the lead; game-written autosaves in tests-20261202, read only). (1) mkskip candidates of
  17:25 / 17:54 (engine before the first round's fixes; now skip-candidates/_prev-before-engine-fix): end (from
  keep-CHAPTER2) and end-from-labfees LOADED into free roam, runner ticking, no mission running; the game autosaved
  '(Autosave) The End of the Road' at once (cand-end-autosave-173136, cand-endlf-autosave-173655): 97 records, story %
  96.03 -> 100.0, total 50.17, +0x158 = total %, the load menu with the post-finale card; it reloads unchanged
  (cand-endlf2-autosave-175235). ch3 LOADED, Dealer's Choice on offer, autosave 'Welcome to Vice City' 41 records
  40.59 % (cand-ch3-autosave-174116); then 'flow pass 0xB2150F00 0' live: autosave "Dealer's Choice", 42 records,
  41.58 % (cand-ch3-pass-DealersChoice-autosave-175555): the story goes on from a skipped save. ch4 and ch5 LOADED;
  the chapter's first mission STARTED BY ITSELF (Another Life: cutscene, 'Pick up your phone'; Bird in the Hand: 'Get
  changed at the wardrobe'), both playable; the chapter 2 opening once did the same and the emulator lost its
  graphics after the cutscene. end-from-real-auto (the real autosave) LOADED as a finished story, but the game
  kept the written story % 116.82 (118 records) and listed 58 % (cand-endreal-autosave-175729): fixed by E1. (2)
  Page-made saves (build/editor.html of 17:54 in headless Chrome, research/live/lt/pageskip.js): chapter 2 from Lab
  Fees LOADED ('Discharge Time' autosave, cand-pagech2-autosave-180323), End of story from Lab Fees LOADED (100 %,
  cand-pageendlf-autosave-180509) and from the real saves LOADED (total 58.06 %, cand-pageendreal-autosave-180648).
  (3) The game opens the story save with the NEWEST header time: Unix seconds at blob 0 +0x20 = blob 1 +0x10 (5
  saves); an edited manual save with its old time lost to the newer real autosave, the same save stamped 'now'
  (research/live/lt/stamp.js) won; file times do not matter. (4) The real saves (parked-real-saves then; now
  H:/GTA6/save-backups/real-saves-20261203-before-endgame; chapter 1 before Lab Fees, SARC0000 v1 manual / SARC0015
  v21 autosave) hold 62 / 63 records, nearly all added by the editor's old 'mark done' (610ac10e type 2 is the
  game's); the Lab Fees save has 4 such (Ocean Beach 2625203a, Party Hard f8869e20, Adventures in Babysitting
  87ea06e1, Child's Play 766ee092: absent in openworld-2026-11-30, present in e2e v70 12-01 16:09, inherited by every
  later save of that playthrough). The page refused chapter 2 / 3 on the real saves ('already done'). (5) The load
  menu reads blob 0 +0x154 (= blob 1 +0x18), not the label or +0x158: bits 31-25 min(127, round(1.27 x total %)),
  24-18 the same of story % (127: the menu shows the total), 15-8 an index into the game's mission list (name and text
  shown), 7-0 / 17-16 zero. Index by stat 702d5a0c, read from the autosaves: 03da4607 2, 2d7d2164 5, c8513199 8,
  420623af 18, 1a05c1ab 20, f59bc26a 21, 3c9b93b4 22, 44457a80 35, d1e3e73e 36, 9530ab91 134, 3aa96629 142 (62131f35
  Prologue 1 from the live notes only); the table behind it is not found.
- D1 time: savecore buildContainer takes c.newTime (blob 0 +0x20, blob 1 +0x10, before the checksums); the page
  stamps the story save it rebuilds with changes, mkskip always; an unchanged rebuild keeps both (coretest 'header
  time and load-menu word kept'). Tests: mkskip --selftest (time in both blobs), e2e (the page's download is stamped
  now, both blobs). D1b: the page edits the newest story save by header time, marks it in 'Save files' and offers
  'Edit this save instead' on the others (e2e: newest of 2 on the real saves folder). Found on the way: the page's
  JSON span parser capped a number at 40 characters; the real autosave holds a float -1.7e38 written in full (block
  9653b39d), so the expert tabs failed on it: now a sticky regex without a cap.
- D2 load-menu word: StorySkip.menuWord(G, word, report) = both percentages and the index from menuIndex (the
  source's index when the last mission is not in it: the preview then says the menu shows the old name until the
  first autosave); mkskip and the page write it to +0x154 and blob 1 +0x18 when the records change. Test: skiptest
  (f) rebuilds the word of all 35 game autosaves (slot SARC0015) under tests-20261202 from their own stats exactly.
- D3 records ahead of the story: aheadOf(G, S) = type-1 records of the mission table whose content is in progress
  now or is activated by a play to the end that counts a chain step done only when all its contents finished (no
  record looked at); ids the pass hook adds beside a record not ahead (backfill, Ocean Beach adds) excluded. The
  'already done' refusal, resolve()'s chain and missions() ignore records ahead (state from the flow, aheadRecord
  flag; the page: not done, expert 'record only'); a pass whose record exists keeps that one entry and the hook adds
  nothing (the game's rule). Option dropAhead (page checkbox, ticked by default; mkskip --drop-ahead) removes the
  source's records still ahead in the result (aheadOf there), never one passed; with it a record ahead of a mission
  the skip passes counts as not there, so the hook writes that pass in full (stat 702d5a0c, backfill, Ocean Beach
  adds; same entry, type 1). Without that (review 2, fixed) the real saves' chapter 2 skip named Tourist Trap as last
  mission (load menu kept 'Gone Fishing') and lacked 3 backfill records. Tests (skiptest (g), mkskip --selftest,
  e2e): no record ahead in any game save under tests-20261202 except the Lab Fees 4 above; chapter 2 / 3 work from
  both real saves (24 / 16 records removed, last mission f59bc26a Discharge Time / 44457a80 Welcome to Vice City,
  asserted); 'End of story' with the drop from the real saves gives 120 type-1 records against Lab Fees' 100 (+20
  -0), each named: 13 ids outside the mission table, 6 records of side jobs the way to the end never starts
  (Treasure Hunter - Rivals, Maritime Disputes, Brother to Brother, Bumper to Bumper, Delivery Day, Dubious
  Provenance 490f4e0d), Ambulance Chaser 43449fd5 (passed; the game never records that id); type 2 610ac10e kept;
  story 100 %.
- Second review (of the finished D1-D5): fixed: dropAhead and passed records (D3 above); every story save rebuilt
  with changes is stamped, the edited one now and others now - 1 s, and 'Save files' notes the others (a changed
  older save would else ship with its old time); the page's 'How far this is tested' names only what loaded (chapters
  4 / 5 started their first mission, no autosave seen) and that nothing built by this engine has been loaded (since
  replaced: the page now reports the final load tests below); the chapter note says chapter 3 kept its mission on
  offer; a preview whose story % reaches 100 before the end says why (hand-added records the drop keeps: the game
  counts them too, so the cap stays); e2e checks the header fields after Undo, the stamp of another changed story save
  and that note. Rejected: missions() reads a mission completed in the session without a record or a token as 'not
  yet' (a content node that exited leaves no trace in the save; the save is right, a skip to it is refused with
  nothing changed).
- Final load tests 2026-12-03 00:55-01:18 (the lead; research/live/lt/finalseries.ps1 + cand.ps1, keys file and
  PrintWindow, the screen away; outputs SP/lt). Page-made saves (build/editor.html through
  research/live/lt/pageskip.js) in skip-candidates/final-*, the game's autosaves in
  tests-20261202/cand-final-*-autosave-*. ALL LOADED. final-end-lf (Lab Fees -> end): finished story, free roam,
  autosave '(Autosave) The End of the Road', 100 records kept, story 100 %, +0x154 as written (index 134).
  final-end-real (real autosave -> end, a copy of the real manual save beside it): the game opened the edited save;
  121 records kept, story 100 %; the load menu lists both. final-ch2-real (24 records dropped): free roam, HUD, no
  mission started; autosave 'Discharge Time' 43 %, 45 records kept. final-ch3-real (16 dropped): free roam; autosave
  'Welcome to Vice City' 58 % after 2 minutes, when the city's activities opened (151 new nodes, 30 GUIDs).
  final-ch4-lf: Another Life started by itself (cutscene, runner held), no autosave in 100 s, the load menu still said
  'Lab Fees' (index 5 kept: Ocean Beach is not in the table). final-ch5-lf: loaded, runner ticking, autosave 'Starting
  From Zero' 89 % at once; the game wrote index 90 for it (34a82283, now in menuIndex: 13 entries).
  final-end-real-slot1 (mkskip, slot SARC0001, copies of both real saves beside it): opened; three saves in the load
  menu; the autosave replaced the copy of the real autosave in SARC0015 (v21 -> v22), as any session does.
- Found by that series. Total %: the game's value was 8.003 above ours on every save made from the real autosave
  (its collectables rows are at 100; the old formula 0.5 x story + 0.02 x 986f9d9b + 0.01 x 7f85cc27 + 0.076508
  was fitted on the Lab Fees saves). Now total = 0.5 x story + (source total - 0.5 x source story), from the
  source's own rows d3526971.00000000 / .ae6e9c22: equal to the game's autosave to 1e-5 on final-end-lf,
  final-end-real and final-ch2-real. The rest is never taken below the old formula's terms: the real MANUAL save
  has its story row raised by hand to 61.38 beside the game's old total 1.545 (rest -29.1; an end skip from it
  writes 50.12, the game will say 58.12). Saves built with it came back from the game with +0x154, +0x158 and the
  total row unchanged: final-end-real-slot1 (mkskip) and final2-end-real, made by the page with the total fix,
  index 90 and the new wording, loaded last (01:17, the real manual save beside it: the edited save opened). The
  fallback above came after that load; the final build's save from the same source (final3-end-real) differs from
  final2-end-real in the header time only (flowdiff).
  The first start of the series was wasted: the driver's lock test saw no lock screen in front (a remote session with
  no foreground window at all) and picked the focus-and-keys helper, which sent Alt taps for four minutes.
  research/live/livetest.ps1 now always uses the keys file (gamectl2.ps1); research/gamectl.ps1 sends nothing without
  a real foreground window.
- Not tested: playing missions by hand after a skip, the rewards of skipped missions, other browsers than Chrome.
  Without dropAhead a hand-added record of a passed mission keeps the hook from adding its backfill / stat (3 ids,
  ~3 % mid-story). The mission index behind +0x154 is known for 13 missions; for any other last mission the load
  menu shows the old name until the game's first autosave.

## Not solved
(Answered 2026-12-02: completion / stat writer (T1067 -> T5558); hold rule; most node behaviours; jump token,
allocation, StopFlow effects, async model; exact solver order; what mtl_wake reads directly. Build stage: the Route
R primitive (f_14823C); the jump's instance lookup for idle content (a store lookup, no content state); the applier
ticker (native updatable host); a jump REPLACES the save's in-progress and finished lists; the flow load resumes any
saved state with a non-zero header.)
(Answered by the live tests 2026-12-02/03: Route R works live, Lab Fees -> chapter 2 ('Live tests 2026-12-02');
the run-time dictionary offsets +0x29 / +0x2C (step 1 there); a pass while a mission runs: the game holds the
runner (+0x20 = 0), the pass is queued, not applied, and ViceHook refuses it (the stall bullets there); saves
written offline for chapters 2-5 and the end load and the game autosaves on them except at chapter 4 ('Offline
skip', final load tests); the save the game opens = newest header time, and the load-menu word +0x154
('Offline skip', (3) and (5)).)
- After the skip (2026-12-03): playing missions by hand after a skip (only one live pass, Dealer's Choice on a
  chapter 3 save, was given; past loading, the rest is the model's prediction); the rewards and other writes of the
  skipped missions' own scripts (money, items, phone contacts, ScriptContentPersistent flags) are not written and not
  compared with a played save (the flow's own award cash is now known and the page can add it: findings/wf2.md);
  browsers other than Chrome; the game's mission-list table behind the +0x154 index (16 values known, storyflow.json
  menuIndex; records of a data file of type 0x78, hash D88CCB88, not found; any other last mission keeps the old name
  until the first autosave); a save gone back in the story (rewind) and the new quick changes were not loaded in game;
  the Missions list shows a mission finished in the session that left neither a completion record nor a result token
  as not yet done (a content node that exited leaves no trace in the save), and a skip to it is refused with nothing
  changed (second review, 'Offline skip').
- ViceHook: the flow commands are released in 0.4.0 (2026-12-10), and 'flow arm' (a pass armed inside the plugin,
  given on the frame the node comes on) replaces skiploop.ps1's console bursts there. skiploop.ps1 with 'flow arm'
  ran end to end on 2026-12-10 (afternoon, after a fix: 'Live test 2026-12-10 (afternoon): skiploop.ps1').
- Route R: whether the map offer disappears after the content-off (0x2B2DB50 not decoded); the
  real-path D247 argument (f_17AE5E inst.+56.+64) vs C; the T5043 stat path (f_288B7C); content name hash for nodes
  outside the 19-node chain (needs the T13046.s0 lookup); effect of the 833d9a19 request natives
  (_0x3A5FF20611E0852E / _0x95B2FC8B4221753B); binder T20563 lifetime.
- Route J (two live runs 2026-12-10 and a save after the second: 'Route J's save'; not a skip for the editor): who updates the dirty T7817 service (candidate e435bf6c T1073.v7
  f_2CD25); fade command natives; store ready byte in a live session; what fills T3839's WhenAll collection
  (T18486.s0); whether anything switches the old offers (BE16EF50 / 3A0F4AB6) and 587765de GUIDs off after the swap;
  consumer of runner+216 / +224; T2182 s3 name; frame phase of 0x29ED110 / 0x29ED500, pause mask, default of
  thread+0x39E; GC safety of the native-held set; G_9E25738 non-zero live; ApplyPort option bits 64 / 256 / 512 (flags
  32 / 128 / 256), ApplyPort of fea4e5f0 / dd87b432 / 8ea8f71f.
- Load path / Route S: why t1-t3 fell back to the prologue (one 'flow active' after loading a t3 copy decides; the
  newest-header-time rule makes 'another container loaded' likely, note in 'Build stage'); t4's outcome; event mask
  12 of _0x06553FFF8EA70F66; what starts f_410279; PlayerPed vs ScriptInitialSpawn;
  only 6 of ~745 programs searched for 702d5a0c and reset natives.
- Save model: which script sets Discovery 0x80 on a real pass (f_14823C does not); DiscoveryOrder rule and the 0x140
  writer for a newly offered mission; counter 456ae73c/03708456; per-node blocks for new nodes (ScriptAmbientObjective
  #af556d70); whether flag-8 restored nodes set themselves up; the never-in-progress types in play / jump.
- What _0x2383CE86E9D52467 does with the chapter hash; callvirt paths and 106 unnamed natives under motelwakeup.
- Components the offline simulator cannot evaluate (a2859f09, 52b05455, 3ca0f5d9, area / clock / character); the
  restricted executor mode; who sets flag 2 for simple types; enum 48391b87:T2158 values; 770aec34 / 74a2f7b1 rules.

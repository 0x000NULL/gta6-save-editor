# branch — behaviour classes of the branch / condition node family (offline, 2026-12-01)

Status 2026-12-03: still holds; the content behaviour T4883 and the GUID -> mission map (table C) are what
storyflow.json and REPO/storyskip.js use. The last open point of section 9 is answered: a bare PostNodeEvent writes no
completion and no result tokens (FLOW.md corrections), so the live skip of 2026-12-02 called the result handler
f_14823C instead ('flow pass', resultcall.md), and its passes wrote what the game writes. SP (the research
scratch folder) is now H:/GTA6/research-scratch.

Build 1.0.2.1. Sources: script programs 08d17348 (runtime library), 17ca1d94 (flow node types and
behaviours), 5b5eeffe (story000), the exe image, extracted story000 data, four dumped saves. Nothing was run
in the game. SP = scratch folder, REPO = save editor repo. GUESS = not proven.

## 0. What is new

1. How a node type gets its behaviour is solved for all 164 node types of the graph (table A at the end).
2. The "branch" nodes are not conditions. Types 35d4c724, 5ccd7730, 16a2ba4b, 3a48571f, b5dacfe6, 587765de
   share one behaviour (17ca1d94:T4883). Property f22c0512 is a 16-byte content GUID. The node switches that
   content on (story mission, contact mission, flow task, secret ...) and waits. When the content ends with
   result code c the node posts `option(c+1)` (`completed` for the one-output type) with kind 0.
3. GUID -> content is solved: `story000_script.rpf/7f57d08aa7bc5701.rpf/2df2f9204443fc32.zdatb` has a 24-byte
   record `{GUID, u32 name hash, u32 kind hash}`; kind = joaat("storymission") etc.; for missions the name
   hash is joaat(mission id) = the ScriptGameCompletion id in the save. Result: the mission -> node map
   (table C), e.g. mtl_wake = node A03CE927, mtl_drive = 33EE17F7, Lab Fees = AA6777D0.
4. a47.json is wrong for every property that is not 32 bits wide. "f22c0512 on 26 of 141" came from that;
   in the file it is on all 141. `branch_props.py` reads the stores correctly.
5. The real condition types decide at once from saved state: 8bc1ed56 = bool flag (save block c5c89169),
   cda832e2 = token present (save block 8496351d).
6. Ports option3 = 35749c75, option4 = 46dd3f46, option5 = f9c1a50c (joaat). All 13 port hashes are named.

## 1. Mechanism: type hash -> data object -> behaviour -> command

Offsets are code offsets; `python SP/re-vm/vmdis.py <prog> <off>` prints a function of 08d17348 / 17ca1d94;
for story000 grep SP/re-vm/story000.asm (its function starts are not all known to vmdis).

### 1.1 Registration: 5b5eeffe:f_3eccf
It builds closure 5b5eeffe:T45 (the 91 services) and a builder 08d17348:T4932 with four dictionaries:

| field | key | value |
|---|---|---|
| +0 | u64 type hash = native `_0xED16F67F17EC96DA(typeof T)` | node data factory (`newstruct T`) |
| +8 | Type | node behaviour factory (lambda in story000) |
| +16 / +24 | same pair | node COMPONENT data / behaviour |

40 registrations are inlined (typeof, hash native, `T6214.s18`, `T2045.s18`), the rest are calls to generic
helpers `Register<T>(builder, factory)` in 17ca1d94 / 08d17348 / 0e8e47d1 (e.g. 17ca1d94:f_1d3434). The
factory is the `ldftn` just before: a lambda doing `newstruct <behaviour class>` with its services (type
5ccd7730: 5b5eeffe:f_2a406). The function ends with 08d17348:f_f2204 = build registry 08d17348:T24837.
`branch_behaviours.py` resolves all of it: 265 registrations (215 node, 50 component); each of the 164 graph
type hashes has exactly one (hash of the data-factory class = graph type hash).

### 1.2 Executor 08d17348:T12027
- v11 = f_8D6F23 (node becomes active) -> f_25108F: unless dictionary +32 has the node, factory `this+16`
  (T1737, impl T27172.v5 = f_58C395) does `registry.s0(nodeDesc.data.GetType(), out behaviour)`
  (T24837.v6 = f_50243D: dictionary +8, invoke factory), and `s1` / dictionary +24 per component.
  nodeDesc 08d17348:T15850: +0 id, +8 data object, +16 components.
- Data classes: vtable slot 4 = Deserialize(reader e435bf6c:T1542; s2 = 32-bit, s5 = bool, s8 = 16-byte id)
  reads properties by hash: this proves which property feeds which field.
- f_8D7F50: `cmd = behaviour.Execute(data, nodeId, info, ct)` = interface 08d17348:T24330 slot 0 (vtable
  slot 4), then f_8D8A86(cmd). info: +0 id, +4 ActivationCount, +8 u16 fired-port mask, +12 max
  activations, +16/+17 flag bytes.
- T24330 slot 1 (vtable slot 5) = ApplyPort(data, nodeId, port, ct) -> Task<bool>. Only call site:
  08d17348:6EEF7C in async state machine f_6EED91 (started by f_79947F; reached from T5385.v6 f_7EC69C and
  T1089.v52 f_80D994). It builds the behaviour with the same factory and calls ApplyPort per port: a built-in
  "apply the side effects of port P without running the node". Trigger NOT traced (lead for a skip tool).
- Base 08d17348:T26027 (waiting behaviours; shared Execute f_547341): +0 node id, +8 pending Deferred, +24
  event; Execute calls slot 7 (OnExecute); slot 6 = ApplyPort body; slot 11 = IsRunnable(data, id) (sets
  ActiveNode flag bit 2); slots 9/10 = stop handlers. f_5473E0(port, kind) builds PostEvent; f_5474CB(cmd)
  completes the pending Deferred.
- "Decide at once" bases (17ca1d94:T704, T3981 ...): Execute = `port = slot6(data)`; PostEvent(node, port,
  kind 0); slot 7 = ApplyPort body.

### 1.3 Commands (dispatch 08d17348:f_8D8A86)
| class | meaning |
|---|---|
| T15867 PostEvent | +0 node, +4 NodeEvent{node, kind, port, flag} -> runner PostNodeEvent. kind 0 = exit, port 0 = no output |
| T22700 Deferred | stay active; executor subscribes itself to +8 and stores it (+80). T26171 adds NodeEvents posted at once |
| T5640 Delay | +4 ms: node goes to timer queue +96 at GET_SYSTEM_TIME()+delay (re-run path not traced). T4476 adds NodeEvents |
| T6282 | node id into set +88 (re-run on next node update, v12) |
| T4869 | closure through +48 |
| T10533 / T23885 | no-ops |

## 2. Property stores: a47.json is only right for 32-bit values
Two stores in the graph root (struct a16a1668 at +0x30 keyed by node id; 3b433088 at +0x180 keyed by u16),
each `map<property, map<key, value>>` per value type. psojson.py lays every inner map out as 8-byte entries.
Real entry sizes (LSCH templates): u32 / hash / float / bool = 8 (a47.json ok); vec3 store 597d7f35 = 0x20,
16-byte id store b35dbac1 = 0x14, u64 stores c217e50b / c90a8c94 = 0x10, array stores (b741c17d, ef922539,
9da91182 ...) = 0x18: all WRONG in a47.json. `branch_props.py <zmt> <out.json>` uses the right template;
check: identical to a47.json on the four 32-bit stores (38,779 values, 0 differences), and all 1,095 keys of
store b35dbac1 are real node ids. f22c0512 then has 1,006 values: every node of 35d4c724 (402), 5ccd7730
(141), 587765de (83), 16a2ba4b (39), b5dacfe6 (24), 3a48571f (9), 23bc0e20 (258), plus 41 of 9d0a8bb4,
4 of 3c22aef7, 4 of e823dd2a, 1 of fc17e504.

## 3. Content family: 17ca1d94:T4883
Data types (cast chain in f_147360): T2201 = 587765de, T1316 = 35d4c724, T2293 = 5ccd7730, T537 = 16a2ba4b,
T1430 = 3a48571f, T4424 = b5dacfe6. Lambdas 5b5eeffe:f_2a340 / 2a3a3 / 2a406 / 2a469 / 2a4cc / 2a52f.

### 3.1 Fields (Deserialize, e.g. T2293.v4 = 17ca1d94:f_96D3B)
| field | property | use |
|---|---|---|
| +0 (16 B) | f22c0512 | content GUID |
| +16 u8 | fbd0ae3c | if set: native `_0x2BAF357063FBEB02(guid)` at switch-on (sets byte +0x51 of the native content object; meaning unknown) |
| +20 | 833d9a19 | `_0x3A5FF20611E0852E([h],1)` at switch-on, `_0x95B2FC8B4221753B([h],1)` at the end (request / release, not decoded) |
| +24 | 6b2d33c9 | token added on ANY result |
| +28 / +32 / +36 / +40 / +44 | dffe57d6 / d8d93120 / 320f66aa / b071b9a5 / 6f85d81e | token added on result 1 / 2 / 3 / 4 / 5 |
"token added" = f_147562: native `_0xDB9375109C264048(&{hash, 10, 0x72F9F10C})`. These are outputs, not
conditions; cda832e2 nodes test them (section 5).

### 3.2 Behaviour (v7 Execute f_14831B, v10 stop f_14858B, v12 result f_22AD73 -> f_14823C -> f_1478E4)
1. First run: add self to the listener list of the GUID (service +48), subscribe f_148183 at the content
   manager (+32).
2. 587765de only (byte +117): `if (!_0x4EF42D5028285F5F(guid)) { _0x7467DC6EF5A16C74(guid, 1); store.s25(guid); }`
   and return PostEvent(node, port 0, kind 0): switch on and leave.
3. Others: `if (!_0x4EF42D5028285F5F(guid)) { _0x7467DC6EF5A16C74(guid, 1); if (fbd0ae3c) _0x2BAF357063FBEB02(guid); }`,
   request 833d9a19 once, return Deferred T22700 (wait).
4. Result: dispatcher 17ca1d94:T4917 (f_14A681) gets script event 08d17348:T10152 `{i32 code, i32, i32}` for a
   content instance, maps handle -> GUID (`_0xCF9E785D13044A44`) and calls T19260.s0 on each listener.
   f_14823C: ignore if a result is stored (+112); release 833d9a19; switch the content off; result = code+1
   for code 0..4; f_1478E4 adds tokens and posts through f_5473E0(port, kind 0):

| result | 35d4c724 | 5ccd7730 | 16a2ba4b | 3a48571f | b5dacfe6 |
|---|---|---|---|---|---|
| 1 | completed | option1 | option1 | option1 | option1 |
| 2 | - | option2 | option2 | option2 | option2 |
| 3 | - | - | option3 | option3 | option3 |
| 4 | - | - | - | option4 | option4 |
| 5 | - | - | - | - | option5 |
5. f_148183 (per GUID, bool) flips byte +16 and raises event +24 -> executor f_8D7A9B (ActiveNode flag bit 2).
6. Stop v10: release, unlisten, `if (_0x4EF42D5028285F5F(guid)) _0x7467DC6EF5A16C74(guid, 0)`.
T10152 is raised by the content's own script through a completion delegate (0e8e47d1:f_2273F9 at 2276FD,
227CF2: `{0, 0, 1}`) and forwarded by the content manager (17ca1d94:f_17AE5E). What code 1..4 means per
content was not decoded. Natives (by their x86): `_0x4EF42D5028285F5F` = GUID key in global maps RVA
0xA922C10 / 0x7BD6170 (content is on); `_0x7467DC6EF5A16C74` -> RVA 0x1D1EA70 (switch on / off).

## 4. Content GUID -> name and kind
- Every f22c0512 value is found exactly once in the zdatb (1,004 of 1,006 node values; missing: 587765de
  nodes 590B7831, 9324EE19) as `{GUID, name hash, kind hash}`, in 26 runs of 24-byte records between file
  offsets 0x23F80 and 0x8CBA0. The rest of the container was not decoded.
- Kinds (hash = joaat(word), brute-forced with words from the game text):

| kind | name | nodes | name hash is |
|---|---|---|---|
| 303b6e25 | storymission | 101 | joaat(mission id) (99 with title text) |
| 98eb7fe1 | contactmission | 25 | com_* ids |
| 9258e032 | charactermission | 115 | csc_* / css_* ids |
| cbde051f | flowtask | 30 | task ids ("Gear Up" 5cb7db5c / ab5b5242, "Just a Scratch" d244cb70) |
| 3e163046 | activity | 271 | "Long Loop", "Airport Run" (23bc0e20 nodes) |
| 03574a55 / dabc6e56 / 702a90e5 | contactinteraction / contacttip / contact | 37 / 3 / 1 | ci_* ... |
| 543d81c2 | hangout | 3 | |
| 9b8f9a35 / 06031d29 / 881750f6 | secret / discoverable / puzzle | 54 / 95 / 41 | |
| aef8ab2c | aftermath | 26 | "Collect Felipe's Gift" |
| 360d78e7 / 59a76cd8 | switchopportunity / switchscene (both probable: 2-word hits) | 5 / 3 | |
| 042879f4 | NOT NAMED | 160 | no text; 62 of the 141 branch nodes |
| 36b5336d | NOT NAMED | 31 | map regions ("Port Gellhorn") on 9d0a8bb4 nodes |
| 85e2c250, 843a7830 | NOT NAMED | 2, 1 | |
  Exe table `{kind, group}` at RVA 0x632F198: storymission, contactmission, switchscene, charactermission,
  aftermath, contacttip -> 84a17480; hangout -> 336fb15c; 042879f4 -> b33662fa (groups not named).
- Proof from saves (flowsum.load / `branch_conditions.py SP --save ... --completions`): all 10 completion ids
  of the Lab Fees save are name hashes of content nodes. Step by step:

| save | new completion id | node leaving the in-progress list | successors |
|---|---|---|---|
| Gear Up b22133b2 | 5cb7db5c | 941FF956 branch2 flowtask:5cb7db5c | option1 targets 226D81E4, 8296E0A4, 13153CBB finished; option2 target 9D6E8379 never |
| Just a Scratch 65d0da8d | d244cb70 | 1F918674 branch2 flowtask:d244cb70 | option1 targets C4BB8543, D4C46B13 finished; option2 target 96AA13E3 never; token 2e8e0a97 (its dffe57d6) appears |
| Lab Fees 97d0c460 | 2d7d2164 = joaat("com_kbos_shop") | AA6777D0 branch2 contactmission | target 29F527AD finished; token 827e616c (its 6b2d33c9) appears |
  So a normal completion = code 0 = option1. (Save 6b214962 "Gone Fishing" has an edited completion block,
  62 ids; only its flow lists and token list are used.)

## 5. Nodes that decide at once
- **8bc1ed56 (69)**, 17ca1d94:T2382 (base T704), data +0 = e9806307. f_9B0FA: `r = 08d17348:f_46C2CD(store,
  hash)` (list at store+88 of `{u32 hash, u8 value}`); option2 if found and true, else option1; PostEvent
  kind 0 at once. ApplyPort f_9B13D: `f_979D38(store, hash, port == option2)`. Saved (matching ids, not
  traced through the save code): block c5c89169, `$0x24d043f2/$0xc5c89169/$0x45a134ec/$0x7e28a2a9` =
  `[{$0x6098a50e hash, $0xf4e53011 bool}]`; Lab Fees: 0ccbcfb0 true, 5001e083 true, 1830634d / bb5ff01f /
  c796ccdb false. e9806307 is also on 933d1311 (13) and 9228d3ca (1): GUESS writers.
- **cda832e2 (80)**, 17ca1d94:T3216 (base T3981), data +0 = 6e4a88bf. f_CCA11: hash not a member of enum
  typeof(0x93) -> option1; else native `_0xD0D3FDB70A5FEE95(hash)` true -> option2, false -> option1; kind 0
  at once. Exe: RVA 0x3CCF7C0 -> 0xFCE80 = lookup in a global table of 12-byte entries (RVA 0x9DF7A30).
  ApplyPort f_CCA6D: option2 adds (`_0xDB9375109C264048`), option1 removes (`_0x622C67FF3C2BDB16`). Saved:
  block 8496351d, `$0x7a47cb05/$0x8496351d/$0x87fcfc4b` = `[{$0x964561c1 hash, $0xc4a17a2d, $0x75ccd129}]`
  (38 in Lab Fees). Same ids: fea4e5f0 (314 nodes, GUESS add), dd87b432 property 7bf6dc5f (GUESS remove:
  node 81D817B1 / token 0c6c428e), content result tokens.
- Lab Fees save: 68 of 69 flag nodes -> option1 (ED6EE8D3, flag 0ccbcfb0 -> option2); 79 of 80 token nodes
  -> option1. List: SP/wf1/branch/conditions_labfees.txt.

## 6. 23bc0e20 (258): 17ca1d94:T5394 (base T1130 -> T26027)
Data: +0 = 370f752a, +4 = f22c0512 (activity GUID), +20 = 47cd519f. f_26B963: `if _0x91F71D5FF7D9FD87(370f752a,
guid, 47cd519f)` -> PostEvent(node, continue 304d4edd, kind 0) at once, else watcher (+40, f_16D876) and
Deferred. ApplyPort f_16DA8A: `_0xBAF8F65A463DFB9E(370f752a, guid, 47cd519f)`. 47cd519f: 5bf7f75e "finished"
(78), 6d65fff1 "first" (69), afe8c284 "third" (38), ff6220a6 "failed" (9), d56f86b2 "dnf" (8), 9d6d8fb4 not
named (56). 370f752a: 21 values, not named.

## 7. Lab Fees state: the seven nodes (all 5ccd7730)
| node | content | waiting since | option1 -> | option2 -> | real game now |
|---|---|---|---|---|---|
| 25E81D6D | 042879f4:7642d722 | first save | 5CE1BDE9 | - | no answer until the content is done; code 0 -> option1 |
| 2ED49067 | secret:3906c500 | first save | - | 11B8AF79 | no answer; only code 1 has an effect |
| 839F7715 | discoverable:9cbe4a93 | first save | DE954C59 | FD951CE5 (wait discoverable:79150a10) | no answer |
| C0652382 | secret:45b8cb2c | first save | 5AFA8D9C | 39395C05 (token 2b9951ca) + 5AFA8D9C | no answer |
| F5EF3697 | contactinteraction:5eefc6c0 | Lab Fees save | 20B74C80 (flag 1830634d = false -> option1) + EE91FE5B | 812F8453 (flag bb5ff01f = false -> option1) + EE91FE5B | no answer |
| 58AF23B4 | contactinteraction:e44f89a1 | not in the save (appeared in live round 6) | EE32B871 | B8812037 (flag bb5ff01f) | not active |
| 941FF956 | flowtask:5cb7db5c (Gear Up) | active only in the first save | 226D81E4, 8296E0A4, 13153CBB | 9D6E8379 | answered option1 when Gear Up was done |
None is the main-story gate; they are optional content, so forcing option1 unlocked side content only.
Mission-kind content nodes waiting in the Lab Fees save: 3A0F4AB6 (contactmission c8513199 "Pipework"),
BE16EF50 (com_kbos_colat "Unwanted Attention"), 6D00A899 (flowtask d59833e0) and six of kind 042879f4
(44EFB688, 5B9F4357, 648E3855, E4DE1750, 25E81D6D, DB99C6CE). Feng Shui (2BDCBCCF) and the chapter 2 nodes
are not active. Link reachability only (ignores trigger rules): 5CDC3D51 (active, 1868b8dd) -> E63E07BF ->
0F6F5FC9 -> D71B4DEC -> 2BDCBCCF Feng Shui; mtl_wake's A03CE927 is >= 26 links from any active node.
Chapter 2: mtl_wake A03CE927, mtl_ambul 4D0DD718, mtl_drive 33EE17F7, mtl_pain 2485051D, mtl_mont 2C0933CE,
mtl_cont AF9FDBBE, ho_par_frint A0E1218E. No node carries com_mech_intr, mtl_check or bil_motel in f22c0512:
com_mech_intr does have a zdatb record (contactmission, GUID 44c4152e16a9d911a77f4ba101c21041, file offset
0x39048) but that GUID is nowhere in the graph file; mtl_check and bil_motel have no GUID record at all.

## 8. Tools and re-check
- `python branch_behaviours.py SP` (table A); `python -I branch_props.py <a47ff4c987bc8103.zmt> out.json`;
  `python -I branch_conditions.py SP --check | [--save SP/flow/97d0c460.json] [--only 5ccd7730] [--missions]
  [--completions]`.
- SP/wf1/branch: props.json, behaviours.txt/json, conditions.txt, conditions_labfees.txt, missions.txt,
  guidinfo.json, *.asm, nat.py, exefind.py, kindbrute*.py, ctx.py.

## 9. Open
Kinds 042879f4 / 36b5336d / 85e2c250 / 843a7830 and the group hashes; zdatb container; meaning of codes
1..4 per content; 9d6d8fb4 and 370f752a; trigger of the ApplyPort machine; list B links; native names;
whether a bare PostNodeEvent on a mission node leaves the game consistent (it skips the completion id and
the result tokens, which only a real result event writes): NOT tested.

## Table A: node / component type -> data type -> behaviour class -> methods
Output of `python branch_behaviours.py SP`. kind: node or comp(onent); nodes = count in the graph; Execute / ApplyPort =
interface 08d17348:T24330 slots 0 / 1 (component behaviours use another interface, shown as None); the last column is the
behaviour vtable from slot 4 on (for T26027-derived classes: 6 = ApplyPort body, 7 = OnExecute, 9 / 10 = stop, 11 = IsRunnable).

```
kind hash             nodes data-type          behaviour          base               Execute(s0)           ApplyPort(s1)         factory            | behaviour vtable (slot=offset, own module unless prefixed)
comp 04d39f78559426a5     0 17ca1d94:T116      17ca1d94:T2776     17ca1d94:T2567     None                  None                  5b5eeffe:f_2acd7   | 4=1f5edf 5=b1f7e 6=b1f5d 7=a4c43 8=a4c81 9=a4c20 10=a4cc2
comp 0645455341f96aef     0 17ca1d94:T156      17ca1d94:T2749     17ca1d94:T4059     None                  None                  5b5eeffe:f_2aee1   | 4=1f5b57 5=b12eb 6=b1264 7=10afe4 8=10b022 9=10afc1 10=10b063
comp 0e2f49a9f53b5200     0 17ca1d94:T353      17ca1d94:T562      17ca1d94:T1176     None                  None                  5b5eeffe:f_2b31f   | 4=21ee0 5=21f39 6=499a4 7=49916 8=49954 9=498f3 10=49995
comp 1bb642a26f45f70f     0 17ca1d94:T660      17ca1d94:T5058     17ca1d94:T1235     None                  None                  5b5eeffe:f_2acaf   | 4=22cf2a 5=15440d 6=22d320 7=4dcae 8=4dcec 9=4dc8b 10=4dd2d
comp 1c89947274609f5b     0 17ca1d94:T681      17ca1d94:T3983     17ca1d94:T1621     None                  None                  5b5eeffe:f_2b199   | 4=2168f8 5=106b0b 6=6782c 7=6779e 8=677dc 9=6777b 10=6781d
comp 1d7e06dcc267608f     0 17ca1d94:T700      17ca1d94:T2701     17ca1d94:T5660     None                  None                  5b5eeffe:f_21fff   | 4=ad158 5=ad265 6=17f664 7=17f5d6 8=17f614 9=17f5b3 10=17f655
comp 1df048845dd65674     0 17ca1d94:T707      17ca1d94:T4511     17ca1d94:T5082     None                  None                  5b5eeffe:f_2ae6c   | 4=224c47 5=12b971 6=12b8fc 7=155db0 8=155dee 9=155d8d 10=155e2f
comp 24590be8f83d7802     0 17ca1d94:T854      17ca1d94:T1187     17ca1d94:T5667     None                  None                  5b5eeffe:f_2ae1c   | 4=1d7b46 5=4a056 6=1d8073 7=17fd8e 8=17fdcc 9=17fd6b 10=17fe0d
comp 283d52aa91f1f53a     0 17ca1d94:T935      b6cb0ceb:T4608     ('B', 0)           None                  None                  5b5eeffe:f_2ad6d   | 4=b9107 5=b90d2 6=b8e66 7=b8e75 8=b8ef6 9=b8fe1 10=1e0580 11=b901e 12=b92d3 13=b8eac 14=b8eb8 15=b913c 16=b9221 17=b93cf 18=b9009 19=b8e66 20=b8e83 21=b8e8a 22=b8fc6 23=b8fe1 24=1e0617 25=b91cc 26=b9277 27=b9331 28=b93cf 29=b8e6e 30=b8e7c 31=b8ecb 32=b8edd 33=b8e66 34=b8eac
comp 2c03ba326d745270     0 17ca1d94:T1045     17ca1d94:T849      17ca1d94:T5598     None                  None                  5b5eeffe:f_2b1b2   | 4=1c9924 5=34d3e 6=34d78 7=17b785 8=17b7c3 9=17b762 10=17b804
comp 3967cc5154dd6b1d     0 17ca1d94:T1406     17ca1d94:T1297     17ca1d94:T3069     None                  None                  5b5eeffe:f_2b164   | 4=50eac 5=50f0d 6=50f3a 7=c3853 8=c3891 9=c3830 10=c38d2
comp 3c6526247239da57     0 17ca1d94:T1488     17ca1d94:T642      17ca1d94:T3195     None                  None                  5b5eeffe:f_2b014   | 4=1c493b 5=294b8d 6=28c73 7=caabb 8=caaf9 9=caa98 10=cab3a
comp 3ca0f5d944fe1da8     0 17ca1d94:T1492     17ca1d94:T1236     17ca1d94:T932      None                  None                  5b5eeffe:f_2b180   | 4=1d88c2 5=4de83 6=3aeb9 7=3ae2b 8=3ae69 9=3ae08 10=3aeaa
comp 3e86e6a04d86277b     0 17ca1d94:T1540     17ca1d94:T3355     17ca1d94:T4779     None                  None                  5b5eeffe:f_2ad0f   | 4=dd1c0 5=dd337 6=14158b 7=1414fd 8=14153b 9=1414da 10=14157c
comp 42c3d9705ad54e32     0 17ca1d94:T1646     08d17348:T19947    08d17348:T5378     None                  None                  5b5eeffe:f_21f86   | 4=3f1799 5=3f17a6 6=1095a4 7=109622 8=1096b4 9=109700 10=109721 11=1097bb 12=109870 13=1098a0 14=1098fe 15=1097dc 16=109820 17=10994c 18=109960 19=109888 20=3f17ec
comp 49ee282e73d5dfe2     0 17ca1d94:T1821     17ca1d94:T5282     17ca1d94:T3705     None                  None                  5b5eeffe:f_2b267   | 4=232507 5=232818 6=165a29 7=f03da 8=f0418 9=f03b7 10=f0459
comp 4ed2034f721159be     0 17ca1d94:T1950     17ca1d94:T3536     17ca1d94:T1780     None                  None                  5b5eeffe:f_21fe3   | 4=e60fd 5=e6159 6=70ce0 7=70c52 8=70c90 9=70c2f 10=70cd1
comp 511d4adb019b8eb5     0 17ca1d94:T2013     17ca1d94:T1238     17ca1d94:T5571     None                  None                  5b5eeffe:f_2b1ce   | 4=4e179 5=4e2fd 6=1796a4 7=179616 8=179654 9=1795f3 10=179695
comp 51364d9dd23f4bf4     0 17ca1d94:T2017     17ca1d94:T4221     17ca1d94:T3762     None                  None                  5b5eeffe:f_2b306   | 4=116df8 5=116e51 6=fa22a 7=fa19c 8=fa1da 9=fa179 10=fa21b
comp 522b65c8179f104d     0 17ca1d94:T2038     17ca1d94:T869      17ca1d94:T4896     None                  None                  5b5eeffe:f_21fc7   | 4=36274 5=3651b 6=149758 7=1496ca 8=149708 9=1496a7 10=149749
comp 52b054550009a39d     0 08d17348:T9389     08d17348:T24810    08d17348:T14535    None                  None                  5b5eeffe:f_2b0f4   | 4=73bad8 5=50115f 6=501185 7=2d350c 8=2d354e 9=2d34e9 10=2d3588
comp 54beaf53072b99f7     0 17ca1d94:T2108     17ca1d94:T1077     17ca1d94:T2345     None                  None                  5b5eeffe:f_2adf4   | 4=1d46c7 5=4336a 6=432db 7=993f3 8=99431 9=993d0 10=99472
comp 582592e3de183286     0 17ca1d94:T2192     17ca1d94:T5170     17ca1d94:T5596     None                  None                  5b5eeffe:f_21ff1   | 4=15c376 5=15c3d6 6=17b73b 7=17b6ad 8=17b6eb 9=17b68a 10=17b72c
comp 5917cd3159f607fb     0 17ca1d94:T2210     17ca1d94:T4376     17ca1d94:T3302     None                  None                  5b5eeffe:f_2b338   | 4=2d76d5 5=1204ea 6=2d7a10 7=d8cea 8=d8d28 9=d8cc7 10=d8d69
comp 5dea859783506fb1     0 17ca1d94:T2323     0e8e47d1:T6385     17ca1d94:T1765     None                  None                  5b5eeffe:f_2b2c3   | 4=2d8b09 5=1bfb69 6=1bfb96 7=17ca1d94:7021d 8=17ca1d94:7025b 9=17ca1d94:701fa 10=17ca1d94:7029c
comp 680a00a754d752df     0 17ca1d94:T2539     0e8e47d1:T1302     17ca1d94:T3215     None                  None                  5b5eeffe:f_2b280   | 4=2397a9 5=5c126 6=5c153 7=17ca1d94:cc97a 8=17ca1d94:cc9b8 9=17ca1d94:cc957 10=17ca1d94:cc9f9
comp 6a179f4c9470da5c     0 17ca1d94:T2584     17ca1d94:T3471     17ca1d94:T1987     None                  None                  5b5eeffe:f_2201b   | 4=e3d2c 5=e3d88 6=811f7 7=81169 8=811a7 9=81146 10=811e8
comp 78efe9450d296608     0 17ca1d94:T2936     17ca1d94:T341      17ca1d94:T409      None                  None                  5b5eeffe:f_22045   | 4=13e25 5=13f35 6=19c6f 7=19be1 8=19c1f 9=19bbe 10=19c60
comp 893e4d6887a6a55f     0 17ca1d94:T3323     17ca1d94:T2886     17ca1d94:T297      None                  None                  5b5eeffe:f_2b148   | 4=1f6bd0 5=b7ff3 6=1f6c63 7=113d3 8=11411 9=113b0 10=11452
comp 8dfd2a2cc31cb769     0 17ca1d94:T3431     17ca1d94:T866      17ca1d94:T1839     None                  None                  5b5eeffe:f_2b351   | 4=2482b6 5=3610e 6=1ca55e 7=75e26 8=75e64 9=75e03 10=75ea5
comp 8e19ad20a6140e7e     0 17ca1d94:T3435     17ca1d94:T1782     17ca1d94:T2174     None                  None                  5b5eeffe:f_22053   | 4=70ce9 5=70dcd 6=8cc08 7=8cb7a 8=8cbb8 9=8cb57 10=8cbf9
comp 8e38e8eae8276a22     0 17ca1d94:T3438     17ca1d94:T4933     17ca1d94:T601      None                  None                  5b5eeffe:f_2aeb9   | 4=22b673 5=14b3b7 6=14b596 7=24396 8=243d4 9=24373 10=24415
comp 901ce345282e517c     0 17ca1d94:T3483     17ca1d94:T4918     17ca1d94:T4504     None                  None                  5b5eeffe:f_2af22   | 4=22b554 5=291e2d 6=14ab1e 7=12aad1 8=12ab0f 9=12aaae 10=12ab50
comp 915fdf5939a84ac9     0 17ca1d94:T3516     17ca1d94:T362      17ca1d94:T5070     None                  None                  5b5eeffe:f_2ae44   | 4=1b89a7 5=14979 6=1b8f0b 7=155887 8=1558c5 9=155864 10=155906
comp 9a5ca8e9da0db18f     0 17ca1d94:T3758     17ca1d94:T1833     17ca1d94:T3796     None                  None                  5b5eeffe:f_2aefa   | 4=2a6b7a 5=2a6d28 6=2a6ca1 7=fba8b 8=fbac9 9=fba68 10=fbb0a
comp a2859f09933962e4     0 08d17348:T18558    08d17348:T22955    08d17348:T5177     None                  None                  5b5eeffe:f_22029   | 4=496141 5=496479 6=fd1d6 7=fd14b 8=fd18d 9=fd128 10=fd1c7
comp a321f50180e62e2c     0 17ca1d94:T3959     17ca1d94:T4277     17ca1d94:T3703     None                  None                  5b5eeffe:f_2b383   | 4=21d27e 5=119bde 6=119b2c 7=f0320 8=f035e 9=f02fd 10=f039f
comp abcb62ed19e2bfd7     0 17ca1d94:T4184     17ca1d94:T6055     17ca1d94:T2087     None                  None                  5b5eeffe:f_2200d   | 4=19c1dc 5=19c2fb 6=86f5e 7=86ed0 8=86f0e 9=86ead 10=86f4f
comp aea71d17e094c38f     0 17ca1d94:T4255     17ca1d94:T5256     17ca1d94:T2371     None                  None                  5b5eeffe:f_2b247   | 4=231e75 5=164a70 6=1649e9 7=9ab4d 8=9ab8b 9=9ab2a 10=9abcc
comp b18b520fa5bb927d     0 17ca1d94:T4317     0e8e47d1:T1923     17ca1d94:T5792     None                  None                  5b5eeffe:f_2ae94   | 4=24f999 5=30de4a 6=7c1d4 7=17ca1d94:1884e9 8=17ca1d94:188527 9=17ca1d94:1884c6 10=17ca1d94:188568
comp be73c28d1126ab42     0 17ca1d94:T4634     17ca1d94:T4102     17ca1d94:T4055     None                  None                  5b5eeffe:f_2b206   | 4=10fe54 5=10ff00 6=10ace9 7=10ac5b 8=10ac99 9=10ac38 10=10acda
comp bfbf76483773a0a5     0 17ca1d94:T4668     17ca1d94:T4798     17ca1d94:T3567     None                  None                  5b5eeffe:f_2b1ea   | 4=22a495 5=1424be 6=14252e 7=e70d0 8=e710e 9=e70ad 10=e714f
comp c35fdab1e8288140     0 17ca1d94:T4757     17ca1d94:T1081     17ca1d94:T226      None                  None                  5b5eeffe:f_2b21f   | 4=1d4989 5=43886 6=43a5b 7=d2ce 8=d30c 9=d2ab 10=d34d
comp c7e512eed507f7e6     0 17ca1d94:T4852     17ca1d94:T2045     17ca1d94:T3059     None                  None                  5b5eeffe:f_22037   | 4=85e26 5=85f48 6=c30f1 7=c3063 8=c30a1 9=c3040 10=c30e2
comp d1e2e360212de8ba     0 17ca1d94:T5071     17ca1d94:T4443     17ca1d94:T2750     None                  None                  5b5eeffe:f_2b110   | 4=221ab8 5=123e3a 6=221ba3 7=b1387 8=b13c5 9=b1364 10=b1406
comp dbba558eb050edb6     0 17ca1d94:T5306     17ca1d94:T966      17ca1d94:T6194     None                  None                  5b5eeffe:f_2adbe   | 4=1cc963 5=3ca53 6=3ca80 7=1ad801 8=1ad83f 9=1ad7de 10=1ad880
comp f110cc4b6e81dd97     0 17ca1d94:T5863     b6cb0ceb:T4608     ('B', 0)           None                  None                  5b5eeffe:f_2ad2b   | 4=b9107 5=b90d2 6=b8e66 7=b8e75 8=b8ef6 9=b8fe1 10=1e0580 11=b901e 12=b92d3 13=b8eac 14=b8eb8 15=b913c 16=b9221 17=b93cf 18=b9009 19=b8e66 20=b8e83 21=b8e8a 22=b8fc6 23=b8fe1 24=1e0617 25=b91cc 26=b9277 27=b9331 28=b93cf 29=b8e6e 30=b8e7c 31=b8ecb 32=b8edd 33=b8e66 34=b8eac
comp f3c54a394ce4ea0b     0 17ca1d94:T5926     17ca1d94:T4968     17ca1d94:T975      None                  None                  5b5eeffe:f_2acf3   | 4=22c5c1 5=14e7a1 6=14e887 7=3d4f1 8=3d52f 9=3d4ce 10=3d570
comp f4be1f98943680a6     0 17ca1d94:T5954     17ca1d94:T3336     17ca1d94:T6224     None                  None                  5b5eeffe:f_2b36a   | 4=2c2ef6 5=dc214 6=2c30b4 7=1aeb8e 8=1aebcc 9=1aeb6b 10=1aec0d
comp fa28d8ab6fb5887b     0 17ca1d94:T6091     17ca1d94:T921      17ca1d94:T2024     None                  None                  5b5eeffe:f_2b12c   | 4=1cc1ca 5=3a9a7 6=1cc255 7=83edd 8=83f1b 9=83eba 10=83f5c
node a46faa0e1aff04c3  3388 17ca1d94:T3997     17ca1d94:T3371     17ca1d94:T945      17ca1d94:f_3b26b      17ca1d94:f_3b342      5b5eeffe:f_21c35   | 4=3b26b 5=3b342 6=dec30 7=dec42
node 599aa6bd74f08a8c  1616 17ca1d94:T2226     17ca1d94:T733      17ca1d94:T216      08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2947b   | 4=08d17348:547341 5=08d17348:5473bd 6=cc6c 7=cc4e 8=08d17348:547622 9=2e06b 10=cc8a 11=ccd8 12=2e481 13=2e0f5 14=2e4c7 15=2e59d 16=cd07
node d65a6753fd8fadc9  1205 08d17348:T24556    08d17348:T18648    08d17348:T28198    08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21be1   | 4=547341 5=5473bd 6=5c11bd 7=5c119f 8=547622 9=5473d7 10=5c11db 11=5c1229 12=5c1251 13=3b084f 14=3b09d7 15=3b098b 16=3b09b1
node 1868b8dd8cac6a0d   746 08d17348:T2819     08d17348:T27261    08d17348:T5237     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21bd3   | 4=547341 5=5473bd 6=102dd3 7=102db5 8=547622 9=5473d7 10=102df1 11=102e3f 12=102e67 13=58fb06 14=58fc98 15=58fc4c 16=58fc72
node 8ea8f71f7cf3a042   498 17ca1d94:T3449     0e8e47d1:T974      17ca1d94:T3286     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a0e0   | 4=08d17348:547341 5=08d17348:5473bd 6=17ca1d94:d881a 7=17ca1d94:d87fc 8=08d17348:547622 9=396534 10=17ca1d94:d8838 11=17ca1d94:d8886 12=17ca1d94:d88ae 13=39573a 14=39631c 15=39659e 16=41271
node 35d4c7240a9e5aac   402 17ca1d94:T1316     17ca1d94:T4883     08d17348:T26027    08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a3a3   | 4=08d17348:547341 5=08d17348:5473bd 6=22ada0 7=14831b 8=08d17348:547622 9=22acdd 10=14858b 11=14752a 12=22ad73
node cb534cdb70184ca5   353 17ca1d94:T4925     17ca1d94:T3608     08d17348:T26027    08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a5e6   | 4=08d17348:547341 5=08d17348:5473bd 6=20e03b 7=20d45e 8=08d17348:547622 9=20e11d 10=20de0f 11=e9ece
node 17ccc125edf2c9d2   340 17ca1d94:T571      17ca1d94:T2507     17ca1d94:T2666     17ca1d94:f_1f2776     17ca1d94:f_aa3ed      5b5eeffe:f_29725   | 4=1f2776 5=aa3ed 6=28fc26 7=28fc7c 8=a1f89
node fea4e5f071cfda09   314 17ca1d94:T6195     17ca1d94:T5733     17ca1d94:T2971     17ca1d94:f_bae4f      17ca1d94:f_baf26      5b5eeffe:f_21bfd   | 4=bae4f 5=baf26 6=18390d 7=183966
node 23bc0e2067bbcb8d   258 17ca1d94:T834      17ca1d94:T5394     17ca1d94:T1130     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a010   | 4=08d17348:547341 5=08d17348:5473bd 6=45fcc 7=45fae 8=08d17348:547622 9=233235 10=45fea 11=46038 12=46060 13=26b963 14=16d9ec 15=16da8a 16=46067
node b4be0e40dcbd42fc   244 17ca1d94:T4393     17ca1d94:T1846     17ca1d94:T4195     17ca1d94:f_115a95     17ca1d94:f_115b6c     5b5eeffe:f_2961e   | 4=115a95 5=115b6c 6=7712e 7=77158
node b72f3453a67d7d8a   234 17ca1d94:T4454     17ca1d94:T3677     17ca1d94:T1239     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_29643   | 4=08d17348:547341 5=08d17348:5473bd 6=4e48c 7=4e46e 8=08d17348:547622 9=ee4b5 10=4e4aa 11=4e4f8 12=4e520 13=20f34a 14=ee3aa 15=ee3d7 16=ee446
node 835d31c912d1f66e   217 17ca1d94:T3181     17ca1d94:T2465     17ca1d94:T687      17ca1d94:f_2aba8      17ca1d94:f_2ac7f      5b5eeffe:f_293e5   | 4=2aba8 5=2ac7f 6=9ee25 7=9ee5e
node dd87b432a17b1797   196 17ca1d94:T5351     17ca1d94:T3801     17ca1d94:T2120     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21c0b   | 4=08d17348:547341 5=08d17348:5473bd 6=88085 7=88067 8=08d17348:547622 9=08d17348:5473d7 10=880a3 11=880f1 12=88119 13=2138d7 14=fbc0c 15=213a21 16=fbba2
node 2f5a98ef235161ae   188 17ca1d94:T1131     17ca1d94:T958      17ca1d94:T4163     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2958a   | 4=08d17348:547341 5=08d17348:5473bd 6=113fb7 7=113f99 8=08d17348:547622 9=29d718 10=113fd5 11=114023 12=3c436 13=29d4cd 14=29d61b 15=3c47b 16=114052
node dc63277907ca3439   155 17ca1d94:T5320     17ca1d94:T4201     17ca1d94:T1653     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21da1   | 4=08d17348:547341 5=08d17348:5473bd 6=68b94 7=68b76 8=08d17348:547622 9=1160f4 10=68bb2 11=68c00 12=68c28 13=115f5d 14=116032 15=1160a8 16=1160ce
node 3ebc1e63dcde6b8b   143 17ca1d94:T1547     17ca1d94:T3081     17ca1d94:T1232     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_295bb   | 4=08d17348:547341 5=08d17348:5473bd 6=4d7e6 7=4d7c8 8=08d17348:547622 9=2bec25 10=4d804 11=4d852 12=c43b9 13=2be4ec 14=2beac5 15=c4423 16=4d881
node 5ccd7730774944e5   141 17ca1d94:T2293     17ca1d94:T4883     08d17348:T26027    08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a406   | 4=08d17348:547341 5=08d17348:5473bd 6=22ada0 7=14831b 8=08d17348:547622 9=22acdd 10=14858b 11=14752a 12=22ad73
node f5daaedb83ca79dd   124 17ca1d94:T5985     17ca1d94:T3522     17ca1d94:T6081     17ca1d94:f_19ef64     17ca1d94:f_19f03b     5b5eeffe:f_21f6a   | 4=19ef64 5=19f03b 6=e54c9 7=e5507
node 97d8d62d366fa0e8   113 17ca1d94:T3692     17ca1d94:T2060     17ca1d94:T424      17ca1d94:f_1a834      17ca1d94:f_1a90b      5b5eeffe:f_21d77   | 4=1a834 5=1a90b 6=861d7 7=86265
node 2b21ea5e26409d27   111 17ca1d94:T1022     17ca1d94:T3285     17ca1d94:T817      17ca1d94:f_339b3      17ca1d94:f_33a8a      5b5eeffe:f_2abb1   | 4=339b3 5=33a8a 6=d8754 7=d87c3
node 3110876715756af4   100 17ca1d94:T1186     17ca1d94:T4479     17ca1d94:T3836     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21d85   | 4=08d17348:547341 5=08d17348:5473bd 6=fdd8e 7=fdd70 8=08d17348:547622 9=08d17348:5473d7 10=fddac 11=fddfa 12=fde22 13=12933d 14=12949a 15=129557 16=12957d
node 96a8381300bb324e    88 17ca1d94:T3659     17ca1d94:T555      17ca1d94:T6094     17ca1d94:f_19f164     17ca1d94:f_19f23b     5b5eeffe:f_21ea6   | 4=19f164 5=19f23b 6=21695 7=217af
node fe2a2aafb37e2463    87 17ca1d94:T6181     17ca1d94:T140      17ca1d94:T604      08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_29679   | 4=08d17348:547341 5=08d17348:5473bd 6=2444b 7=2442d 8=08d17348:547622 9=08d17348:5473d7 10=24469 11=244b7 12=244df 13=548f 14=55c2 15=5555 16=244e6
node 587765de85fce63c    83 17ca1d94:T2201     17ca1d94:T4883     08d17348:T26027    08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a340   | 4=08d17348:547341 5=08d17348:5473bd 6=22ada0 7=14831b 8=08d17348:547622 9=22acdd 10=14858b 11=14752a 12=22ad73
node cda832e2e5e4bec6    80 17ca1d94:T4974     17ca1d94:T3216     17ca1d94:T3981     17ca1d94:f_106867     17ca1d94:f_10693e     5b5eeffe:f_21f24   | 4=106867 5=10693e 6=cca11 7=cca6d
node 5b5fb3449de98c07    79 17ca1d94:T2259     17ca1d94:T4607     17ca1d94:T1784     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_296e8   | 4=08d17348:547341 5=08d17348:5473bd 6=70e6f 7=70e51 8=08d17348:547622 9=13261d 10=70e8d 11=70edb 12=13260d 13=2276e5 14=132551 15=1326e0 16=70f0a
node 8bc1ed564994ce54    69 17ca1d94:T3388     17ca1d94:T2382     17ca1d94:T704      17ca1d94:f_2ba1c      17ca1d94:f_2baf3      5b5eeffe:f_2a131   | 4=2ba1c 5=2baf3 6=9b0fa 7=9b13d
node 3b9bf9ead06717c1    67 17ca1d94:T1465     17ca1d94:T5499     17ca1d94:T3612     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_3e9f9   | 4=08d17348:547341 5=08d17348:5473bd 6=eb386 7=eb368 8=08d17348:547622 9=08d17348:5473d7 10=eb3a4 11=eb3f2 12=eb41a 13=1728db 14=172999 15=23345e 16=eb421
node 6ed504043f38198d    65 17ca1d94:T2696     17ca1d94:T521      17ca1d94:T2542     17ca1d94:f_a3625      17ca1d94:f_a36fc      5b5eeffe:f_29fad   | 4=a3625 5=a36fc 6=1fd7e 7=1fe34
node 61a532d5107267d4    62 17ca1d94:T2404     17ca1d94:T4701     17ca1d94:T1570     17ca1d94:f_24cda3     17ca1d94:f_635a2      5b5eeffe:f_2ac3d   | 4=24cda3 5=635a2 6=26769d 7=137a64
node 9fbbadd61552dc31    62 17ca1d94:T3880     17ca1d94:T2001     17ca1d94:T3831     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_290c9   | 4=08d17348:547341 5=08d17348:5473bd 6=fd198 7=fd17a 8=08d17348:547622 9=08d17348:5473d7 10=fd1b6 11=fd204 12=fd22c 13=1e8934 14=83106 15=831b6 16=831dc
node ce3f76348cf58517    58 17ca1d94:T4991     17ca1d94:T5225     17ca1d94:T5805     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a78d   | 4=08d17348:547341 5=08d17348:5473bd 6=188d00 7=188ce2 8=08d17348:547622 9=1630bc 10=188d1e 11=188d6c 12=188d94 13=16310f 14=163201 15=16328c 16=1632b2
node 0a09362ee26b1d60    54 17ca1d94:T254      17ca1d94:T3760     17ca1d94:T2903     17ca1d94:f_b842b      17ca1d94:f_b8502      5b5eeffe:f_21d4d   | 4=b842b 5=b8502 6=fa0de 7=fa0f0
node 86ea4bc735b566c9    54 17ca1d94:T3259     17ca1d94:T3747     17ca1d94:T3301     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21ede   | 4=08d17348:547341 5=08d17348:5473bd 6=d8c06 7=d8be8 8=08d17348:547622 9=08d17348:5473d7 10=d8c24 11=d8c72 12=d8c9a 13=f3b5f 14=f3bf7 15=f3c4a 16=d8ca1
node 72d5b19ecf23049c    52 17ca1d94:T2777     17ca1d94:T4987     17ca1d94:T4046     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a7f8   | 4=08d17348:547341 5=08d17348:5473bd 6=10a537 7=10a519 8=08d17348:547622 9=2df121 10=10a555 11=10a5a3 12=10a5cb 13=2def58 14=2df090 15=1502e5 16=10a5d2
node cb860fb089452b43    45 08d17348:T23320    08d17348:T24258    08d17348:T8150     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a2b4   | 4=547341 5=5473bd 6=1936a2 7=193684 8=547622 9=5473d7 10=1936c0 11=19370e 12=193736 13=4e19cc 14=4e1a80 15=4e1add 16=19373d
node e3f0759d28b5f6a0    43 17ca1d94:T5527     17ca1d94:T588      17ca1d94:T83       08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2ab79   | 4=08d17348:547341 5=08d17348:5473bd 6=3850 7=3832 8=08d17348:547622 9=08d17348:5473d7 10=386e 11=38bc 12=38e4 13=23d3b 14=23e2b 15=23f1d 16=38eb
node 9d0a8bb4aea6be69    41 08d17348:T17917    08d17348:T8859     08d17348:T6828     08d17348:f_157c71     08d17348:f_157d48     5b5eeffe:f_2a070   | 4=157c71 5=157d48 6=1b3ffd 7=1b4075
node 49269997b11e4efd    40 17ca1d94:T1804     17ca1d94:T3608     08d17348:T26027    08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a592   | 4=08d17348:547341 5=08d17348:5473bd 6=20e03b 7=20d45e 8=08d17348:547622 9=20e11d 10=20de0f 11=e9ece
node 16a2ba4ba3d0c830    39 17ca1d94:T537      17ca1d94:T4883     08d17348:T26027    08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a469   | 4=08d17348:547341 5=08d17348:5473bd 6=22ada0 7=14831b 8=08d17348:547622 9=22acdd 10=14858b 11=14752a 12=22ad73
node b23d20907371556a    39 17ca1d94:T4334     17ca1d94:T217      17ca1d94:T5945     17ca1d94:f_196388     17ca1d94:f_19645f     5b5eeffe:f_2ab95   | 4=196388 5=19645f 6=cd2d 7=cd9c
node dd9259e492d89acc    37 08d17348:T25372    08d17348:T26626    08d17348:T18286    08d17348:f_39f529     08d17348:f_39f600     5b5eeffe:f_21cc1   | 4=39f529 5=39f600 6=56afd3 7=56aff8
node 199510138cab7541    34 17ca1d94:T610      17ca1d94:T4764     17ca1d94:T3808     17ca1d94:f_fc072      17ca1d94:f_fc149      5b5eeffe:f_294dc   | 4=fc072 5=fc149 6=14021d 7=14023f
node 87876b39932b9263    34 17ca1d94:T3277     17ca1d94:T4571     17ca1d94:T1902     17ca1d94:f_7bf1c      17ca1d94:f_7bff3      5b5eeffe:f_29cbb   | 4=7bf1c 5=7bff3 6=12e9ee 7=12ea4f
node d6a4221db182323a    34 17ca1d94:T5179     17ca1d94:T4007     17ca1d94:T4503     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21efa   | 4=08d17348:547341 5=08d17348:5473bd 6=12a9ed 7=12a9cf 8=08d17348:547622 9=08d17348:5473d7 10=12aa0b 11=12aa59 12=12aa81 13=108c60 14=108dee 15=108e1b 16=12aa88
node 04d9f8ecb1ded448    32 17ca1d94:T119      17ca1d94:T570      17ca1d94:T900      08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a324   | 4=08d17348:547341 5=08d17348:5473bd 6=38a78 7=38a5a 8=08d17348:547622 9=08d17348:5473d7 10=38a96 11=38ae4 12=38b0c 13=29a184 14=2296e 15=22948 16=38b13
node bb9aaa1419475fd7    30 17ca1d94:T4562     17ca1d94:T277      17ca1d94:T4123     17ca1d94:f_111731     17ca1d94:f_111808     5b5eeffe:f_21e44   | 4=111731 5=111808 6=fc4d 7=fc71
node b41c7b269b7295ea    28 17ca1d94:T4379     17ca1d94:T3643     17ca1d94:T5996     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2aaa5   | 4=08d17348:547341 5=08d17348:5473bd 6=198a38 7=198a1a 8=08d17348:547622 9=08d17348:5473d7 10=198a56 11=198aa4 12=198acc 13=ec398 14=ec4ce 15=ec534 16=198ad3
node a1726db35ac09fc1    26 17ca1d94:T3916     17ca1d94:T4665     17ca1d94:T5326     17ca1d94:f_166fc4     17ca1d94:f_16709b     5b5eeffe:f_2992d   | 4=166fc4 5=16709b 6=1359b1 7=2870f4
node cb2e34cdc366e49a    26 17ca1d94:T4921     17ca1d94:T2340     17ca1d94:T1923     17ca1d94:f_7c9fa      17ca1d94:f_7cad1      5b5eeffe:f_2ac96   | 4=7c9fa 5=7cad1 6=99201 7=9928f
node f05743e8f22560af    25 17ca1d94:T5842     17ca1d94:T2237     17ca1d94:T922      08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_293fe   | 4=08d17348:547341 5=08d17348:5473bd 6=3aa66 7=3aa48 8=08d17348:547622 9=08d17348:5473d7 10=3aa84 11=3aad2 12=3aafa 13=90bad 14=90c2b 15=90c66 16=3ab01
node b5dacfe62a7d6ea8    24 17ca1d94:T4424     17ca1d94:T4883     08d17348:T26027    08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a52f   | 4=08d17348:547341 5=08d17348:5473bd 6=22ada0 7=14831b 8=08d17348:547622 9=22acdd 10=14858b 11=14752a 12=22ad73
node 796697aa191abd2f    23 17ca1d94:T2946     17ca1d94:T1579     17ca1d94:T4529     17ca1d94:f_12c6aa     17ca1d94:f_12c781     5b5eeffe:f_294f5   | 4=12c6aa 5=12c781 6=655a8 7=65609
node da783ed1c652dd46    23 17ca1d94:T5275     17ca1d94:T3834     17ca1d94:T1416     17ca1d94:f_5889c      17ca1d94:f_58973      5b5eeffe:f_21d69   | 4=5889c 5=58973 6=fd597 7=fd736
node 0e6afcf95a0e3219    22 17ca1d94:T358      17ca1d94:T1930     17ca1d94:T1075     17ca1d94:f_42ff9      17ca1d94:f_430d0      5b5eeffe:f_29fd8   | 4=42ff9 5=430d0 6=7cec1 7=7cf3f
node bd4865ce24aaf798    22 17ca1d94:T4606     17ca1d94:T2224     17ca1d94:T1962     17ca1d94:f_7f76b      17ca1d94:f_7f842      5b5eeffe:f_29d0f   | 4=7f76b 5=7f842 6=8fd60 7=8fe3c
node 37789ae5480e449c    21 17ca1d94:T1362     17ca1d94:T2246     17ca1d94:T925      17ca1d94:f_3ac0b      17ca1d94:f_3ace2      5b5eeffe:f_2abe9   | 4=3ac0b 5=3ace2 6=91702 7=9175c
node 81c1de883ede8318    21 08d17348:T14782    08d17348:T26901    08d17348:T26457    08d17348:f_5615d6     08d17348:f_5616ad     5b5eeffe:f_29ff4   | 4=5615d6 5=5616ad 6=57a174 7=57a196
node 9ecdb0966c45bf68    20 17ca1d94:T3862     17ca1d94:T2647     17ca1d94:T5288     17ca1d94:f_165bb0     17ca1d94:f_165c87     5b5eeffe:f_2a739   | 4=165bb0 5=165c87 6=a93bd 7=a941d
node fd6790df848733a8    20 17ca1d94:T6161     17ca1d94:T3814     17ca1d94:T615      17ca1d94:f_26802      17ca1d94:f_268d9      5b5eeffe:f_2a701   | 4=26802 5=268d9 6=fcd59 7=fcdc8
node 89dccab8274868ea    19 17ca1d94:T3338     17ca1d94:T5728     17ca1d94:T4459     17ca1d94:f_124e37     17ca1d94:f_124f0e     5b5eeffe:f_2aa89   | 4=124e37 5=124f0e 6=183877 7=1838ba
node 40836152c8480d3c    18 17ca1d94:T1593     17ca1d94:T2232     17ca1d94:T4884     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21ec2   | 4=08d17348:547341 5=08d17348:5473bd 6=1486cb 7=1486ad 8=08d17348:547622 9=08d17348:5473d7 10=1486e9 11=148737 12=14875f 13=90972 14=90a9c 15=90b03 16=90b29
node f7d90ee0b8418288    18 17ca1d94:T6044     17ca1d94:T1759     17ca1d94:T5949     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21d07   | 4=08d17348:547341 5=08d17348:5473bd 6=1965a8 7=19658a 8=08d17348:547622 9=08d17348:5473d7 10=1965c6 11=196614 12=19663c 13=6ff1c 14=6ff98 15=6ffcb 16=196643
node bc982eec4958ef9b    17 17ca1d94:T4583     17ca1d94:T4574     17ca1d94:T4733     17ca1d94:f_138e12     17ca1d94:f_138ee9     5b5eeffe:f_21f40   | 4=138e12 5=138ee9 6=12eaf7 7=12ebab
node b6d12ced873f80a9    16 17ca1d94:T4446     17ca1d94:T2444     17ca1d94:T3775     17ca1d94:f_fae2c      17ca1d94:f_faf03      5b5eeffe:f_293a7   | 4=fae2c 5=faf03 6=9dfc3 7=9dff6
node a4a8db73c5e77119    15 17ca1d94:T4004     17ca1d94:T3335     17ca1d94:T774      08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a6d9   | 4=08d17348:547341 5=08d17348:5473bd 6=3024a 7=3022c 8=dc145 9=08d17348:5473d7 10=30268 11=302b6 12=302de 13=2c2881 14=2c2dec 15=dc154 16=dc1d8
node d07db4dc1a107df0    15 17ca1d94:T5046     17ca1d94:T1661     17ca1d94:T4332     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2aa52   | 4=08d17348:547341 5=08d17348:5473bd 6=11c76a 7=11c74c 8=08d17348:547622 9=2a5dd3 10=11c788 11=11c7d6 12=11c7fe 13=2a5910 14=69102 15=24ddd5 16=11c805
node b194b164528baded    14 17ca1d94:T4319     17ca1d94:T3891     17ca1d94:T6099     17ca1d94:f_19f414     17ca1d94:f_19f4eb     5b5eeffe:f_21eec   | 4=19f414 5=19f4eb 6=1014e3 7=1015ac
node 58ac6609437beb76    13 17ca1d94:T2203     17ca1d94:T2383     17ca1d94:T4286     17ca1d94:f_119ed5     17ca1d94:f_119fac     5b5eeffe:f_29417   | 4=119ed5 5=119fac 6=9b1a7 7=9b1ce
node 67abefa7a6607599    13 17ca1d94:T2529     17ca1d94:T2993     17ca1d94:T5443     17ca1d94:f_17056d     17ca1d94:f_170644     5b5eeffe:f_21eb4   | 4=17056d 5=170644 6=bf78c 7=bf7d8
node 933d1311f27245ff    13 17ca1d94:T3572     17ca1d94:T545      17ca1d94:T1546     17ca1d94:f_615c0      17ca1d94:f_61697      5b5eeffe:f_2a871   | 4=615c0 5=61697 6=21622 7=21648
node e49121b971ae5889    13 17ca1d94:T5543     17ca1d94:T201      17ca1d94:T4482     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_3ea3e   | 4=08d17348:547341 5=08d17348:5473bd 6=129665 7=129647 8=08d17348:547622 9=08d17348:5473d7 10=129683 11=1296d1 12=1296f9 13=c5b7 14=c5ef 15=240482 16=129700
node d241308ac5472355    12 08d17348:T24104    08d17348:T19534    08d17348:T28978    08d17348:f_5e9251     08d17348:f_5e9328     5b5eeffe:f_2a8fd   | 4=5e9251 5=5e9328 6=3dddc0 7=3dddf2
node 06801be903da6e05    11 08d17348:T771      08d17348:T3121     08d17348:T8896     08d17348:f_1b6e9f     08d17348:f_1b6f76     5b5eeffe:f_2a92f   | 4=1b6e9f 5=1b6f76 6=950e4 7=9528a
node 07228b6baa6c0f5e    11 17ca1d94:T182      17ca1d94:T3218     17ca1d94:T2932     17ca1d94:f_1f6f53     17ca1d94:f_b950d      5b5eeffe:f_29f4b   | 4=1f6f53 5=b950d 6=283f97 7=283fe4
node 35a6102bac061a71    11 17ca1d94:T1305     17ca1d94:T1517     17ca1d94:T5311     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2aac1   | 4=08d17348:547341 5=08d17348:5473bd 6=166a7d 7=166a5f 8=08d17348:547622 9=5fbb6 10=166a9b 11=166ae9 12=166b11 13=1dd10a 14=5fb45 15=5f9fd 16=166b18
node 8b17245927575616    11 0e8e47d1:T3817     0e8e47d1:T1675     0e8e47d1:T2138     0e8e47d1:f_8a50e      0e8e47d1:f_8a5e5      5b5eeffe:f_2a2d0   | 4=8a50e 5=8a5e5 6=306663 7=3066cb
node 910b5c0d65ab8947    11 08d17348:T16581    08d17348:T22453    08d17348:T21969    08d17348:f_45b281     08d17348:f_45b358     5b5eeffe:f_21ceb   | 4=45b281 5=45b358 6=47834b 7=478370
node 9c1df6dd6daba7aa    11 17ca1d94:T3798     17ca1d94:T3133     17ca1d94:T1954     17ca1d94:f_7ecd0      17ca1d94:f_7eda7      5b5eeffe:f_296ab   | 4=7ecd0 5=7eda7 6=c5bb5 7=c5c33
node a9d9d69823f04cc4    11 17ca1d94:T4135     17ca1d94:T5717     17ca1d94:T5579     17ca1d94:f_179aca     17ca1d94:f_179ba1     5b5eeffe:f_21c27   | 4=179aca 5=179ba1 6=1834a3 7=183525
node c673abb0216f7151    11 17ca1d94:T4819     17ca1d94:T5984     17ca1d94:T5463     17ca1d94:f_233359     17ca1d94:f_17193f     5b5eeffe:f_29a1f   | 4=233359 5=17193f 6=292c2f 7=292c85 8=1984cf
node 17e6e1e00596be7a    10 17ca1d94:T573      17ca1d94:T5885     17ca1d94:T5052     17ca1d94:f_22ce3e     17ca1d94:f_1542ff     5b5eeffe:f_29829   | 4=22ce3e 5=1542ff 6=292b7c 7=292bd2 8=193834
node 3a48571f839379a0     9 17ca1d94:T1430     17ca1d94:T4883     08d17348:T26027    08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a4cc   | 4=08d17348:547341 5=08d17348:5473bd 6=22ada0 7=14831b 8=08d17348:547622 9=22acdd 10=14858b 11=14752a 12=22ad73
node 46a3aa4ee113f19b     9 17ca1d94:T1744     17ca1d94:T5018     17ca1d94:T4428     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21daf   | 4=08d17348:547341 5=08d17348:5473bd 6=122512 7=1224f4 8=08d17348:547622 9=08d17348:5473d7 10=122530 11=12257e 12=1225a6 13=1523be 14=1524d0 15=15257f 16=1525a5
node a026ad94cb081e8f     9 17ca1d94:T3889     17ca1d94:T5572     17ca1d94:T4656     17ca1d94:f_13551d     17ca1d94:f_1355f4     5b5eeffe:f_21f78   | 4=13551d 5=1355f4 6=1796ad 7=1796d0
node bcc729860242158e     9 17ca1d94:T4587     17ca1d94:T361      17ca1d94:T1070     17ca1d94:f_4247b      17ca1d94:f_42552      5b5eeffe:f_21c19   | 4=4247b 5=42552 6=1485d 7=148e1
node 27cb992f30bd0fdd     8 17ca1d94:T923      17ca1d94:T4468     17ca1d94:T3554     17ca1d94:f_e66af      17ca1d94:f_e6786      5b5eeffe:f_2a6a7   | 4=e66af 5=e6786 6=12503d 7=125062
node 4946951228caa367     8 17ca1d94:T1807     17ca1d94:T1268     17ca1d94:T5554     17ca1d94:f_1782c1     17ca1d94:f_178398     5b5eeffe:f_29d63   | 4=1782c1 5=178398 6=4f79d 7=4f87b
node b51a2b0f1584e1ce     8 17ca1d94:T4407     17ca1d94:T5468     17ca1d94:T2313     17ca1d94:f_97966      17ca1d94:f_97a3d      5b5eeffe:f_29c9f   | 4=97966 5=97a3d 6=1719fb 7=171a51
node e27bb851ff398241     8 17ca1d94:T5494     0e8e47d1:T2243     17ca1d94:T5109     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_291a8   | 4=08d17348:547341 5=08d17348:5473bd 6=17ca1d94:157243 7=17ca1d94:157225 8=08d17348:547622 9=08d17348:5473d7 10=17ca1d94:157261 11=17ca1d94:1572af 12=17ca1d94:1572d7 13=8cd8a 14=8ce9c 15=8cf1e 16=8cf44
node 8c92cd03bf996c11     7 17ca1d94:T3410     17ca1d94:T1311     17ca1d94:T375      17ca1d94:f_152be      17ca1d94:f_15395      5b5eeffe:f_2923e   | 4=152be 5=15395 6=51aa5 7=1d9965
node aa86b07e315365b1     7 17ca1d94:T4153     17ca1d94:T566      17ca1d94:T5523     17ca1d94:f_174557     17ca1d94:f_17462e     5b5eeffe:f_29692   | 4=174557 5=17462e 6=2212c 7=22149
node 62d73203c7c7b91f     6 17ca1d94:T2424     17ca1d94:T2241     17ca1d94:T180      17ca1d94:f_b617       17ca1d94:f_b6ee       5b5eeffe:f_29d7f   | 4=b617 5=b6ee 6=90e10 7=90f0e
node b5522ff57101ca9e     6 17ca1d94:T4414     17ca1d94:T4893     17ca1d94:T4563     17ca1d94:f_12e68c     17ca1d94:f_12e763     5b5eeffe:f_21d93   | 4=12e68c 5=12e763 6=1492fa 7=149355
node c5f50286c8bca27f     6 17ca1d94:T4812     17ca1d94:T5140     17ca1d94:T4813     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a84c   | 4=08d17348:547341 5=08d17348:5473bd 6=14290c 7=1428ee 8=08d17348:547622 9=08d17348:5473d7 10=14292a 11=142978 12=1429a0 13=15a585 14=15a7c9 15=15a882 16=15a8a8
node 372c532dfa52f076     5 17ca1d94:T1352     17ca1d94:T1798     17ca1d94:T3325     17ca1d94:f_207132     17ca1d94:f_dbe6b      5b5eeffe:f_2a9e0   | 4=207132 5=dbe6b 6=24e9c2 7=27fc22
node 66682881b38b08ad     5 17ca1d94:T2505     17ca1d94:T1852     17ca1d94:T3281     17ca1d94:f_d7687      17ca1d94:f_d775e      5b5eeffe:f_2a054   | 4=d7687 5=d775e 6=77623 7=77645
node b891afdcc2dd5a3d     5 17ca1d94:T4490     17ca1d94:T4672     17ca1d94:T1674     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21df5   | 4=08d17348:547341 5=08d17348:5473bd 6=6ae4f 7=6ae31 8=08d17348:547622 9=08d17348:5473d7 10=6ae6d 11=6aebb 12=6aee3 13=136008 14=1363ad 15=136361 16=136387
node cb62622b63524b29     5 17ca1d94:T4926     17ca1d94:T751      17ca1d94:T4965     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2aa27   | 4=08d17348:547341 5=08d17348:5473bd 6=14e63e 7=14e620 8=08d17348:547622 9=08d17348:5473d7 10=14e65c 11=14e6aa 12=14e6d2 13=2eb63 14=2ec72 15=2ed36 16=14e6d9
node d711b90ec67bf188     5 17ca1d94:T5185     17ca1d94:T3882     17ca1d94:T2220     17ca1d94:f_1ebc44     17ca1d94:f_8fb06      5b5eeffe:f_290fb   | 4=1ebc44 5=8fb06 6=25fe88 7=25fed5
node eaca5170d12ac2c5     5 17ca1d94:T5683     17ca1d94:T3082     17ca1d94:T2869     17ca1d94:f_b65bf      17ca1d94:f_b6696      5b5eeffe:f_2a038   | 4=b65bf 5=b6696 6=c4449 7=c446b
node 0a1711459970f052     4 17ca1d94:T256      17ca1d94:T1756     17ca1d94:T2603     17ca1d94:f_a6b76      17ca1d94:f_a6c4d      5b5eeffe:f_29430   | 4=a6b76 5=a6c4d 6=6e664 7=6e6a9
node 3c22aef73c4bc138     4 17ca1d94:T1480     17ca1d94:T5789     17ca1d94:T3928     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21f16   | 4=08d17348:547341 5=08d17348:5473bd 6=104217 7=1041f9 8=08d17348:547622 9=08d17348:5473d7 10=104235 11=104283 12=1042ab 13=1882b9 14=18834a 15=188393 16=1042b2
node 42f78b3d92a43db0     4 17ca1d94:T1655     17ca1d94:T3868     17ca1d94:T3096     17ca1d94:f_c4dfe      17ca1d94:f_c4ed5      5b5eeffe:f_21c7b   | 4=c4dfe 5=c4ed5 6=ff7e6 7=ff7f8
node 4920affcce4494d1     4 17ca1d94:T1803     17ca1d94:T71       17ca1d94:T5460     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a771   | 4=08d17348:547341 5=08d17348:5473bd 6=1717e4 7=1717c6 8=08d17348:547622 9=367e 10=171802 11=171850 12=171878 13=1b1aa9 14=35dd 15=36a5 16=3714
node 5b921995c8f9121c     4 17ca1d94:T2263     0e8e47d1:T640      17ca1d94:T4818     17ca1d94:f_142d47     17ca1d94:f_142e1e     5b5eeffe:f_2a0fc   | 4=17ca1d94:142d47 5=17ca1d94:142e1e 6=267a2 7=267c2
node 632cc2376b5c2d64     4 17ca1d94:T2435     17ca1d94:T1135     17ca1d94:T805      17ca1d94:f_330b3      17ca1d94:f_3318a      5b5eeffe:f_29306   | 4=330b3 5=3318a 6=46b80 7=46ba0
node 92bae128e46cecef     4 17ca1d94:T3558     17ca1d94:T4726     17ca1d94:T5135     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a7dc   | 4=08d17348:547341 5=08d17348:5473bd 6=15a47f 7=15a461 8=08d17348:547622 9=08d17348:5473d7 10=15a49d 11=15a4eb 12=15a513 13=138736 14=138839 15=1388c1 16=1388e7
node e823dd2a9a539af1     4 17ca1d94:T5632     17ca1d94:T3359     17ca1d94:T2228     17ca1d94:f_90200      17ca1d94:f_902d7      5b5eeffe:f_21bef   | 4=90200 5=902d7 6=dda4f 7=dda82
node fe8bf44938d61daa     4 17ca1d94:T6193     17ca1d94:T1410     17ca1d94:T6158     17ca1d94:f_1a9653     17ca1d94:f_1a972a     5b5eeffe:f_29d9b   | 4=1a9653 5=1a972a 6=5813b 7=58195
node 017110817110e700     3 17ca1d94:T37       17ca1d94:T1641     17ca1d94:T2484     17ca1d94:f_a08e1      17ca1d94:f_a09b8      5b5eeffe:f_29449   | 4=a08e1 5=a09b8 6=68859 7=68891
node 0ade31df78fdd98f     3 17ca1d94:T280      0e8e47d1:T4246     17ca1d94:T1017     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a118   | 4=08d17348:547341 5=08d17348:5473bd 6=17ca1d94:3e8b3 7=17ca1d94:3e895 8=08d17348:547622 9=29bd37 10=17ca1d94:3e8d1 11=17ca1d94:3e91f 12=17ca1d94:3e947 13=123f6f 14=4018c2 15=401b47 16=17ca1d94:3e94e
node 1f4d7e69626f0507     3 17ca1d94:T731      17ca1d94:T4481     17ca1d94:T4231     17ca1d94:f_11712c     17ca1d94:f_117203     5b5eeffe:f_29db7   | 4=11712c 5=117203 6=1295a3 7=1295eb
node 30e5236831dd0e51     3 17ca1d94:T1183     17ca1d94:T4610     17ca1d94:T1299     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_29cf3   | 4=08d17348:547341 5=08d17348:5473bd 6=51768 7=5174a 8=08d17348:547622 9=08d17348:5473d7 10=51786 11=517d4 12=517fc 13=132714 14=1328db 15=13298f 16=1329b5
node 4a8dd6936d6ae13f     3 17ca1d94:T1835     17ca1d94:T3433     17ca1d94:T487      17ca1d94:f_242ea8     17ca1d94:f_1ec37      5b5eeffe:f_29cd7   | 4=242ea8 5=1ec37 6=20a5e7 7=e1a6a
node b0e836712952005a     3 17ca1d94:T4306     17ca1d94:T2027     17ca1d94:T5761     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_29382   | 4=08d17348:547341 5=08d17348:5473bd 6=18644a 7=18642c 8=08d17348:547622 9=841c6 10=186468 11=1864b6 12=1864de 13=1e8aa5 14=840ee 15=84139 16=8418b
node ea5c4b15e37e8344     3 17ca1d94:T5677     17ca1d94:T2082     17ca1d94:T5780     17ca1d94:f_18771c     17ca1d94:f_1877f3     5b5eeffe:f_21d3f   | 4=18771c 5=1877f3 6=86b64 7=86b88
node 0347376fefc0dbf8     2 17ca1d94:T74       17ca1d94:T502      17ca1d94:T3311     17ca1d94:f_d9438      17ca1d94:f_d950f      5b5eeffe:f_21c89   | 4=d9438 5=d950f 6=1f1a0 7=1f1be
node 037a2875562e102e     2 08d17348:T410      08d17348:T1658     08d17348:T10064    08d17348:f_1ec5ac     08d17348:f_1ec683     5b5eeffe:f_2a916   | 4=1ec5ac 5=1ec683 6=4ccde 7=4cd0e
node 0d9e2d1b0f798c9c     2 17ca1d94:T340      17ca1d94:T828      17ca1d94:T421      17ca1d94:f_1a578      17ca1d94:f_1a64f      5b5eeffe:f_21cb3   | 4=1a578 5=1a64f 6=33d3a 7=33d67
node 28450e1e0415de6e     2 17ca1d94:T938      17ca1d94:T526      17ca1d94:T5085     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_293c0   | 4=08d17348:547341 5=08d17348:5473bd 6=1560d2 7=1560b4 8=08d17348:547622 9=08d17348:5473d7 10=1560f0 11=15613e 12=156166 13=1bfa41 14=20450 15=204be 16=20505
node 3e72c8b868bb5c02     2 17ca1d94:T1538     17ca1d94:T878      17ca1d94:T2067     17ca1d94:f_1e90a1     17ca1d94:f_86378      5b5eeffe:f_29b58   | 4=1e90a1 5=86378 6=294e2a 7=294e77
node 4036c152aa797b7e     2 17ca1d94:T1585     17ca1d94:T2252     17ca1d94:T4517     17ca1d94:f_12bda5     17ca1d94:f_12be7c     5b5eeffe:f_21ca5   | 4=12bda5 5=12be7c 6=91e8d 7=91ead
node 62b83456dd233b68     2 17ca1d94:T2421     17ca1d94:T3101     17ca1d94:T3931     17ca1d94:f_104353     17ca1d94:f_10442a     5b5eeffe:f_2a08c   | 4=104353 5=10442a 6=c4fe0 7=c4ff2
node 652f76ed93bce205     2 17ca1d94:T2477     0e8e47d1:T4183     17ca1d94:T824      17ca1d94:f_33bed      17ca1d94:f_33cc4      5b5eeffe:f_290e2   | 4=17ca1d94:33bed 5=17ca1d94:33cc4 6=11e857 7=11e893
node 7d48e66e5b7ae975     2 17ca1d94:T3038     17ca1d94:T1851     17ca1d94:T4973     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2950e   | 4=08d17348:547341 5=08d17348:5473bd 6=14eb12 7=14eaf4 8=08d17348:547622 9=775c1 10=14eb30 11=77477 12=14eba6 13=1e5bf4 14=7747e 15=77526 16=14ebad
node 8f0807829de4d57f     2 17ca1d94:T3460     17ca1d94:T2268     17ca1d94:T5119     17ca1d94:f_158d99     17ca1d94:f_158e70     5b5eeffe:f_29369   | 4=158d99 5=158e70 6=9277f 7=927a6
node a4b3475b4037491c     2 17ca1d94:T4009     0e8e47d1:T5737     17ca1d94:T2084     17ca1d94:f_86bc0      17ca1d94:f_86c97      5b5eeffe:f_291c1   | 4=17ca1d94:86bc0 5=17ca1d94:86c97 6=18f355 7=18f39b
node b4f21af3e5472f0e     2 17ca1d94:T4399     17ca1d94:T5440     17ca1d94:T264      17ca1d94:f_f066       17ca1d94:f_f13d       5b5eeffe:f_29257   | 4=f066 5=f13d 6=2332e4 7=233301
node e044d4f79dac45c3     2 17ca1d94:T5442     17ca1d94:T348      17ca1d94:T1097     17ca1d94:f_43eba      17ca1d94:f_43f91      5b5eeffe:f_29225   | 4=43eba 5=43f91 6=1419b 7=141bb
node ef14bff9569d1dd9     2 17ca1d94:T5802     17ca1d94:T4773     17ca1d94:T6226     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_296c4   | 4=08d17348:547341 5=08d17348:5473bd 6=1aec62 7=1aec44 8=08d17348:547622 9=1410e2 10=1aec80 11=141081 12=1aecf6 13=140d0c 14=140ffc 15=1410bc 16=1aecfd
node f4ba5a8b75c63cde     2 17ca1d94:T5953     17ca1d94:T3210     17ca1d94:T4409     17ca1d94:f_121eb0     17ca1d94:f_121f87     5b5eeffe:f_2a68e   | 4=121eb0 5=121f87 6=cb808 7=cb828
node fb4e0fbb0cfba0a7     2 17ca1d94:T6122     17ca1d94:T4714     17ca1d94:T6147     17ca1d94:f_23e60f     17ca1d94:f_1a908d     5b5eeffe:f_29344   | 4=23e60f 5=1a908d 6=228a93 7=228ae0
node fc588bad7d923fff     2 17ca1d94:T6142     17ca1d94:T2393     17ca1d94:T2105     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2aa0b   | 4=08d17348:547341 5=08d17348:5473bd 6=87945 7=87927 8=08d17348:547622 9=08d17348:5473d7 10=87963 11=879b1 12=879d9 13=9bd54 14=9be51 15=9be93 16=9bf05
node 2650618e953a03e6     1 17ca1d94:T886      17ca1d94:T3153     17ca1d94:T2242     17ca1d94:f_91020      17ca1d94:f_910f7      5b5eeffe:f_2ac7a   | 4=91020 5=910f7 6=c60ec 7=c652a
node 2a6bd59d540c33f4     1 17ca1d94:T1003     17ca1d94:T5631     17ca1d94:T1066     17ca1d94:f_41e39      17ca1d94:f_41f10      5b5eeffe:f_29270   | 4=41e39 5=41f10 6=17de47 7=17de6f
node 3d9916a23dde7511     1 17ca1d94:T1516     17ca1d94:T5990     17ca1d94:T4887     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21f4e   | 4=08d17348:547341 5=08d17348:5473bd 6=14882b 7=14880d 8=08d17348:547622 9=08d17348:5473d7 10=148849 11=148897 12=1488bf 13=198500 14=198676 15=1987c0 16=1987e6
node 4d0fcceeadfda4d5     1 17ca1d94:T1903     17ca1d94:T5266     17ca1d94:T4378     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a830   | 4=08d17348:547341 5=08d17348:5473bd 6=120724 7=120706 8=08d17348:547622 9=08d17348:5473d7 10=120742 11=120790 12=1207b8 13=164ffb 14=1653a7 15=16535b 16=165381
node 4d559aaefd9d3888     1 17ca1d94:T1914     17ca1d94:T4398     17ca1d94:T4219     17ca1d94:f_116cc6     17ca1d94:f_116d9d     5b5eeffe:f_291f3   | 4=116cc6 5=116d9d 6=121b2c 7=121b49
node 535f02c05cb9878d     1 17ca1d94:T2076     17ca1d94:T4539     17ca1d94:T2314     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_29462   | 4=08d17348:547341 5=08d17348:5473bd 6=97ab6 7=97a98 8=08d17348:547622 9=08d17348:5473d7 10=97ad4 11=97b22 12=97b4a 13=12ce7e 14=12cf0e 15=12cf5b 16=97b51
node 54f97fb418f87c3f     1 17ca1d94:T2115     17ca1d94:T1374     17ca1d94:T2015     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a9c4   | 4=08d17348:547341 5=08d17348:5473bd 6=837f8 7=837da 8=08d17348:547622 9=08d17348:5473d7 10=83816 11=83864 12=8388c 13=565e7 14=5678d 15=56896 16=568bc
node 5a8957fac7b14108     1 17ca1d94:T2244     0e8e47d1:T6137     17ca1d94:T1110     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2ac05   | 4=08d17348:547341 5=08d17348:5473bd 6=17ca1d94:44b73 7=17ca1d94:44b55 8=08d17348:547622 9=1abf0d 10=17ca1d94:44b91 11=17ca1d94:44bdf 12=17ca1d94:44c07 13=1abdfe 14=1abe80 15=1abec1 16=1abee7
node 74a2f7b1a394e574     1 08d17348:T13232    08d17348:T3948     08d17348:T6903     08d17348:f_15a935     08d17348:f_15aa0c     5b5eeffe:f_21cf9   | 4=15a935 5=15aa0c 6=62a5bf 7=c13af
node 770aec342dceed5b     1 17ca1d94:T2878     17ca1d94:T4837     17ca1d94:T193      17ca1d94:f_bcde       17ca1d94:f_bdb5       5b5eeffe:f_21f5c   | 4=bcde 5=bdb5 6=143ffe 7=144124
node 791877bdb4e20e50     1 17ca1d94:T2937     0e8e47d1:T5450     17ca1d94:T1578     17ca1d94:f_65476      17ca1d94:f_6554d      5b5eeffe:f_2ac21   | 4=17ca1d94:65476 5=17ca1d94:6554d 6=17eedc 7=17eef7
node 7d32751986a28c87     1 17ca1d94:T3036     17ca1d94:T2719     17ca1d94:T1304     17ca1d94:f_5183b      17ca1d94:f_51912      5b5eeffe:f_21e52   | 4=5183b 5=51912 6=adabd 7=adad7
node 80770cf1ceecb081     1 17ca1d94:T3112     17ca1d94:T1760     17ca1d94:T4622     17ca1d94:f_13329a     17ca1d94:f_133371     5b5eeffe:f_29c13   | 4=13329a 5=133371 6=6fff1 7=70011
node 8444885f2c749f81     1 17ca1d94:T3196     17ca1d94:T3122     17ca1d94:T313      17ca1d94:f_11bfe      17ca1d94:f_11cd5      5b5eeffe:f_2abcd   | 4=11bfe 5=11cd5 6=c597a 7=c599a
node 84bca83bfe048109     1 17ca1d94:T3207     17ca1d94:T3370     17ca1d94:T5951     17ca1d94:f_196669     17ca1d94:f_196740     5b5eeffe:f_29289   | 4=196669 5=196740 6=deb88 7=debc8
node 8592a4d42582012c     1 17ca1d94:T3235     17ca1d94:T3586     17ca1d94:T1986     17ca1d94:f_81014      17ca1d94:f_810eb      5b5eeffe:f_29c4b   | 4=81014 5=810eb 6=e949d 7=e94e1
node 86b0ea7c0abe3cf3     1 17ca1d94:T3252     17ca1d94:T4772     17ca1d94:T1004     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21dbd   | 4=08d17348:547341 5=08d17348:5473bd 6=3e15d 7=3e13f 8=08d17348:547622 9=08d17348:5473d7 10=3e17b 11=3e1c9 12=3e1f1 13=14084e 14=140944 15=1409aa 16=1409d0
node 887a861353a340a9     1 17ca1d94:T3296     17ca1d94:T3298     17ca1d94:T987      17ca1d94:f_3d886      17ca1d94:f_3d95d      5b5eeffe:f_292ed   | 4=3d886 5=3d95d 6=d8a7f 7=d8a91
node 8c2bd999e8f6253c     1 17ca1d94:T3396     17ca1d94:T4961     17ca1d94:T364      17ca1d94:f_14c38      17ca1d94:f_14d0f      5b5eeffe:f_2aada   | 4=14c38 5=14d0f 6=14e149 7=22c40b
node 9228d3caa21c5f54     1 17ca1d94:T3546     17ca1d94:T114      17ca1d94:T5910     17ca1d94:f_19565d     17ca1d94:f_195734     5b5eeffe:f_2a88d   | 4=19565d 5=195734 6=4577 7=4592
node 97c56bbe95a9004f     1 17ca1d94:T3689     17ca1d94:T1273     17ca1d94:T3037     17ca1d94:f_c1189      17ca1d94:f_c1260      5b5eeffe:f_21f32   | 4=c1189 5=c1260 6=4faa5 7=4fb31
node 9e78a8055536758e     1 17ca1d94:T3854     17ca1d94:T722      17ca1d94:T2811     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21ed0   | 4=08d17348:547341 5=08d17348:5473bd 6=b3291 7=b3273 8=08d17348:547622 9=08d17348:5473d7 10=b32af 11=b32fd 12=b3325 13=2c3b3 14=2c433 15=2c46a 16=b332c
node a52390c52368059a     1 17ca1d94:T4019     17ca1d94:T3709     17ca1d94:T7        17ca1d94:f_183        17ca1d94:f_25a        5b5eeffe:f_29bf7   | 4=183 5=25a 6=f048c 7=f04ac
node af3d1bb79dffec2f     1 17ca1d94:T4271     0e8e47d1:T2552     17ca1d94:T3002     17ca1d94:f_c013c      17ca1d94:f_c0213      5b5eeffe:f_2a814   | 4=17ca1d94:c013c 5=17ca1d94:c0213 6=a3d0c 7=a3d27
node b753a9936155a070     1 17ca1d94:T4458     17ca1d94:T2330     17ca1d94:T4371     17ca1d94:f_120030     17ca1d94:f_120107     5b5eeffe:f_29c83   | 4=120030 5=120107 6=98fee 7=99025
node e9eb8af7845fcf13     1 17ca1d94:T5663     0e8e47d1:T733      17ca1d94:T3781     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a7c0   | 4=08d17348:547341 5=08d17348:5473bd 6=17ca1d94:faf9d 7=17ca1d94:faf7f 8=08d17348:547622 9=08d17348:5473d7 10=17ca1d94:fafbb 11=17ca1d94:fb009 12=17ca1d94:fb031 13=228167 14=228219 15=30abd 16=30ae3
node fc17e504b2685797     1 17ca1d94:T6138     17ca1d94:T1652     17ca1d94:T2079     17ca1d94:f_86a32      17ca1d94:f_86b09      5b5eeffe:f_21c51   | 4=86a32 5=86b09 6=68ae8 7=68b25
node fe89aea0b3f8cc99     1 17ca1d94:T6192     17ca1d94:T1358     17ca1d94:T1825     17ca1d94:f_750d7      17ca1d94:f_751ae      5b5eeffe:f_21d5b   | 4=750d7 5=751ae 6=55d49 7=55d9d
node fecdd4056de434b2     1 17ca1d94:T6204     17ca1d94:T1738     17ca1d94:T3638     17ca1d94:f_ebc3d      17ca1d94:f_ebd14      5b5eeffe:f_29c67   | 4=ebc3d 5=ebd14 6=6d3db 7=6d412
node 014da38b92e1fe9d     0 17ca1d94:T33       17ca1d94:T5039     17ca1d94:T4556     17ca1d94:f_225c39     17ca1d94:f_12dd3f     5b5eeffe:f_29dd3   | 4=225c39 5=12dd3f 6=288ad1 7=288b27
node 06dc647634774d32     0 17ca1d94:T172      17ca1d94:T5375     17ca1d94:T162      17ca1d94:f_a393       17ca1d94:f_a46a       5b5eeffe:f_29558   | 4=a393 5=a46a 6=16a64d 7=16a68e
node 07e9711709fadffa     0 17ca1d94:T199      17ca1d94:T1317     17ca1d94:T4506     17ca1d94:f_12ab68     17ca1d94:f_12ac3f     5b5eeffe:f_2920c   | 4=12ab68 5=12ac3f 6=5311d 7=5312f
node 08d50aa1042d8c1a     0 17ca1d94:T218      17ca1d94:T396      17ca1d94:T3501     17ca1d94:f_e4a1b      17ca1d94:f_e4af2      5b5eeffe:f_2a755   | 4=e4a1b 5=e4af2 6=17140 7=171a4
node 1024a07785fb1b97     0 17ca1d94:T400      17ca1d94:T6115     17ca1d94:T3999     17ca1d94:f_1087a1     17ca1d94:f_108878     5b5eeffe:f_21dd9   | 4=1087a1 5=108878 6=1a5b22 7=1a5b74
node 12e4628994bbcdc0     0 17ca1d94:T461      17ca1d94:T4339     17ca1d94:T6231     17ca1d94:f_1af4e9     17ca1d94:f_1af5c0     5b5eeffe:f_21e60   | 4=1af4e9 5=1af5c0 6=11ca2d 7=11ca6e
node 15f2c5aa126c4bd5     0 08d17348:T2568     08d17348:T17160    08d17348:T12104    08d17348:f_2543f7     08d17348:f_2544ce     5b5eeffe:f_21cdd   | 4=2543f7 5=2544ce 6=3660de 7=36612f
node 18ddc65ffea916ff     0 17ca1d94:T594      17ca1d94:T1697     17ca1d94:T4033     17ca1d94:f_109fe8     17ca1d94:f_10a0bf     5b5eeffe:f_2a0c4   | 4=109fe8 5=10a0bf 6=6b5aa 7=6b5bc
node 1b571ecd3a6c7f1b     0 17ca1d94:T648      17ca1d94:T5712     17ca1d94:T1613     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21c6d   | 4=08d17348:547341 5=08d17348:5473bd 6=668b5 7=66897 8=08d17348:547622 9=08d17348:5473d7 10=668d3 11=66921 12=66949 13=182b99 14=182c18 15=182c3e 16=182c64
node 209e09a3c832bb6f     0 17ca1d94:T767      17ca1d94:T3644     17ca1d94:T3528     17ca1d94:f_e557d      17ca1d94:f_e5654      5b5eeffe:f_29c2f   | 4=e557d 5=e5654 6=ec55a 7=ec59e
node 2772b3657bfa7d4d     0 17ca1d94:T917      17ca1d94:T4941     17ca1d94:T2276     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_21de7   | 4=08d17348:547341 5=08d17348:5473bd 6=936f9 7=936db 8=08d17348:547622 9=08d17348:5473d7 10=93717 11=93765 12=9378d 13=14bd26 14=14be8b 15=14be3f 16=14be65
node 2a161d7869f9af61     0 0e8e47d1:T1157     0e8e47d1:T5727     0e8e47d1:T161      08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a2ec   | 4=08d17348:547341 5=08d17348:5473bd 6=c52f 7=c511 8=08d17348:547622 9=08d17348:5473d7 10=c54d 11=c59b 12=c5c3 13=2ce428 14=18cb08 15=18cbfc 16=18cc22
node 2e3df66f5076ff55     0 17ca1d94:T1101     17ca1d94:T3531     17ca1d94:T3593     17ca1d94:f_e9663      17ca1d94:f_e973a      5b5eeffe:f_21d31   | 4=e9663 5=e973a 6=e5751 7=e5770
node 31f6b817039777ac     0 17ca1d94:T1209     17ca1d94:T272      17ca1d94:T3324     17ca1d94:f_dbd39      17ca1d94:f_dbe10      5b5eeffe:f_2a8c5   | 4=dbd39 5=dbe10 6=f53e 7=f564
node 33112d05d5be9f82     0 17ca1d94:T1241     17ca1d94:T5481     17ca1d94:T3018     17ca1d94:f_c0b59      17ca1d94:f_c0c30      5b5eeffe:f_2a6c0   | 4=c0b59 5=c0c30 6=171f17 7=171f29
node 37db83feea0d28cd     0 17ca1d94:T1371     17ca1d94:T4874     17ca1d94:T3535     17ca1d94:f_e5fcb      17ca1d94:f_e60a2      5b5eeffe:f_21d15   | 4=e5fcb 5=e60a2 6=146bb9 7=146c12
node 40dcadba42115d9a     0 17ca1d94:T1601     17ca1d94:T3914     17ca1d94:T1037     17ca1d94:f_3fdeb      17ca1d94:f_3fec2      5b5eeffe:f_21c43   | 4=3fdeb 5=3fec2 6=1030f1 7=10312e
node 47a6a2b682f4d599     0 17ca1d94:T1771     17ca1d94:T5901     17ca1d94:T6150     17ca1d94:f_1a91ec     17ca1d94:f_1a92c3     5b5eeffe:f_2a71d   | 4=1a91ec 5=1a92c3 6=1945e8 7=19465b
node 4c464ec6eca682ef     0 17ca1d94:T1884     17ca1d94:T3608     08d17348:T26027    08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2a63a   | 4=08d17348:547341 5=08d17348:5473bd 6=20e03b 7=20d45e 8=08d17348:547622 9=20e11d 10=20de0f 11=e9ece
node 530aa6e36f105803     0 17ca1d94:T2063     17ca1d94:T6176     17ca1d94:T87       17ca1d94:f_3da1       17ca1d94:f_3e78       5b5eeffe:f_2a8e1   | 4=3da1 5=3e78 6=1ab927 7=1ab939
node 61556be1b4bd0133     0 17ca1d94:T2394     0e8e47d1:T3134     17ca1d94:T395      17ca1d94:f_1700e      17ca1d94:f_170e5      5b5eeffe:f_21e7c   | 4=17ca1d94:1700e 5=17ca1d94:170e5 6=d2ece 7=d2f2d
node 62004d642509a10a     0 17ca1d94:T2410     17ca1d94:T6052     17ca1d94:T5188     17ca1d94:f_15d4da     17ca1d94:f_15d5b1     5b5eeffe:f_292bb   | 4=15d4da 5=15d5b1 6=19c04f 7=19c0c6
node 652a853e57e3c04c     0 17ca1d94:T2476     17ca1d94:T693      17ca1d94:T3913     17ca1d94:f_102fbf     17ca1d94:f_103096     5b5eeffe:f_21c5f   | 4=102fbf 5=103096 6=2b82c 7=2b83e
node 663469356285c936     0 17ca1d94:T2503     17ca1d94:T1850     17ca1d94:T4179     17ca1d94:f_11459f     17ca1d94:f_114676     5b5eeffe:f_292a2   | 4=11459f 5=114676 6=772bd 7=772eb
node 6d5ac1e86da80efc     0 17ca1d94:T2665     17ca1d94:T5973     17ca1d94:T1848     17ca1d94:f_7718b      17ca1d94:f_77262      5b5eeffe:f_21e36   | 4=7718b 5=77262 6=197711 7=1977bd
node 7706f79abdd1bcfc     0 17ca1d94:T2877     17ca1d94:T299      17ca1d94:T5013     17ca1d94:f_1521b5     17ca1d94:f_15228c     5b5eeffe:f_21e8a   | 4=1521b5 5=15228c 6=11556 7=11568
node 8a988262eb45ddba     0 0e8e47d1:T3804     0e8e47d1:T5677     0e8e47d1:T1770     0e8e47d1:f_74edc      0e8e47d1:f_74fb3      5b5eeffe:f_29120   | 4=74edc 5=74fb3 6=18a25a 7=18a3d2
node 8d6f0deccc928e29     0 17ca1d94:T3421     0e8e47d1:T2503     17ca1d94:T6016     17ca1d94:f_19a2ce     17ca1d94:f_19a3a5     5b5eeffe:f_2918f   | 4=17ca1d94:19a2ce 5=17ca1d94:19a3a5 6=a0488 7=a04ae
node 9e7c14cc837cc774     0 0e8e47d1:T4322     0e8e47d1:T3433     0e8e47d1:T3615     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_29145   | 4=08d17348:547341 5=08d17348:5473bd 6=f04ef 7=f04d1 8=08d17348:547622 9=08d17348:5473d7 10=f050d 11=f055b 12=f0583 13=e1eb6 14=e1f7e 15=e1fe8 16=f058a
node 9f3d6c372b18a2b9     0 17ca1d94:T3872     17ca1d94:T268      17ca1d94:T1127     17ca1d94:f_45cc1      17ca1d94:f_45d98      5b5eeffe:f_21c97   | 4=45cc1 5=45d98 6=f24f 7=f271
node a487cde1a956d202     0 17ca1d94:T3998     0e8e47d1:T5018     17ca1d94:T2663     17ca1d94:f_aa1e8      17ca1d94:f_aa2bf      5b5eeffe:f_2a308   | 4=17ca1d94:aa1e8 5=17ca1d94:aa2bf 6=15d0b7 7=15d145
node aa9ac97de85d060f     0 17ca1d94:T4158     17ca1d94:T4074     17ca1d94:T4437     17ca1d94:f_123c50     17ca1d94:f_123d27     5b5eeffe:f_29d2b   | 4=123c50 5=123d27 6=10c758 7=10c76a
node ac38473c63d13a30     0 17ca1d94:T4196     17ca1d94:T904      17ca1d94:T2697     17ca1d94:f_ad026      17ca1d94:f_ad0fd      5b5eeffe:f_292d4   | 4=ad026 5=ad0fd 6=38bc1 7=38bee
node c0d84a704f177411     0 17ca1d94:T4694     17ca1d94:T1412     17ca1d94:T3846     17ca1d94:f_fe233      17ca1d94:f_fe30a      5b5eeffe:f_21e98   | 4=fe233 5=fe30a 6=58203 7=58215
node cff46667183b84b8     0 17ca1d94:T5030     17ca1d94:T5476     17ca1d94:T1447     17ca1d94:f_5a800      17ca1d94:f_5a8d7      5b5eeffe:f_21e28   | 4=5a800 5=5a8d7 6=171abb 7=171acd
node d004432e051d9696     0 17ca1d94:T5033     17ca1d94:T740      17ca1d94:T5150     17ca1d94:f_15bd4f     17ca1d94:f_15be26     5b5eeffe:f_21dcb   | 4=15bd4f 5=15be26 6=2e684 7=2e6bb
node d35fc63b6b4b965a     0 17ca1d94:T5108     17ca1d94:T5547     17ca1d94:T475      17ca1d94:f_1e503      17ca1d94:f_1e5da      5b5eeffe:f_21f08   | 4=1e503 5=1e5da 6=175ef4 7=175fed
node d5ff4dfd18d118ee     0 17ca1d94:T5172     17ca1d94:T859      17ca1d94:T4067     17ca1d94:f_10be2e     17ca1d94:f_10bf05     5b5eeffe:f_2a8a9   | 4=10be2e 5=10bf05 6=35318 7=35335
node d74fdc433a1cb6b0     0 08d17348:T24666    08d17348:T26969    08d17348:T12706    08d17348:f_273387     08d17348:f_27345e     5b5eeffe:f_21ccf   | 4=273387 5=27345e 6=57e3f0 7=57e464
node da80ca7dc31f8351     0 17ca1d94:T5276     17ca1d94:T6012     17ca1d94:T2732     17ca1d94:f_b0d1b      17ca1d94:f_b0df2      5b5eeffe:f_21bc5   | 4=b0d1b 5=b0df2 6=199ab0 7=199ad1
node dacb118cb7780fc3     0 17ca1d94:T5285     17ca1d94:T4728     17ca1d94:T4124     17ca1d94:f_218f6c     17ca1d94:f_111863     5b5eeffe:f_29e8f   | 4=218f6c 5=111863 6=2872dc 7=287332
node db3f13eb31788e66     0 0e8e47d1:T5934     0e8e47d1:T3933     0e8e47d1:T1258     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_2916a   | 4=08d17348:547341 5=08d17348:5473bd 6=5a4ab 7=5a48d 8=08d17348:547622 9=2936fb 10=5a4c9 11=5a517 12=5a53f 13=2935fd 14=2936ca 15=1063db 16=5a546
node dd9b757a9cd9bca3     0 17ca1d94:T5354     17ca1d94:T5861     17ca1d94:T4591     17ca1d94:f_1308ab     17ca1d94:f_130982     5b5eeffe:f_21e6e   | 4=1308ab 5=130982 6=1929b5 7=192a34
node df838286c60ee43b     0 17ca1d94:T5421     17ca1d94:T4128     17ca1d94:T3729     17ca1d94:f_f283c      17ca1d94:f_f2913      5b5eeffe:f_291da   | 4=f283c 5=f2913 6=111e21 7=111e53
node e1af3dbcaa41daff     0 17ca1d94:T5477     17ca1d94:T2695     17ca1d94:T2240     17ca1d94:f_90cde      17ca1d94:f_90db5      5b5eeffe:f_21d23   | 4=90cde 5=90db5 6=acf30 7=acf42
node eb65c0ad5faa0962     0 17ca1d94:T5700     17ca1d94:T6080     17ca1d94:T3047     17ca1d94:f_c18ec      17ca1d94:f_c19c3      5b5eeffe:f_29571   | 4=c18ec 5=c19c3 6=19eece 7=19ef0f
node f47045a97c0fb5d2     0 17ca1d94:T5942     17ca1d94:T4453     17ca1d94:T2730     17ca1d94:f_b0be9      17ca1d94:f_b0cc0      5b5eeffe:f_2953f   | 4=b0be9 5=b0cc0 6=124884 7=1248e5
node f7e71d37e3ac67ab     0 17ca1d94:T6045     17ca1d94:T2661     17ca1d94:T970      08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_29d47   | 4=08d17348:547341 5=08d17348:5473bd 6=3d2c0 7=3d2a2 8=08d17348:547622 9=08d17348:5473d7 10=3d2de 11=3d32c 12=3d354 13=aa00b 14=aa10b 15=aa17b 16=aa1a1
node f8db47cfb9a4ca43     0 17ca1d94:T6059     17ca1d94:T2582     17ca1d94:T2760     08d17348:f_547341     08d17348:f_5473bd     5b5eeffe:f_29f91   | 4=08d17348:547341 5=08d17348:5473bd 6=b16cd 7=b16af 8=08d17348:547622 9=08d17348:5473d7 10=b16eb 11=b1739 12=b1761 13=a5540 14=a56d3 15=a5740 16=b1768
node fc471b5f547d0483     0 17ca1d94:T6140     17ca1d94:T1941     17ca1d94:T3803     17ca1d94:f_fbd3a      17ca1d94:f_fbe11      5b5eeffe:f_2931f   | 4=fbd3a 5=fbe11 6=7d14f 7=7d1eb
node ff2c56d766a191b3     0 17ca1d94:T6216     17ca1d94:T2449     17ca1d94:T5912     17ca1d94:f_19578f     17ca1d94:f_195866     5b5eeffe:f_2a0a8   | 4=19578f 5=195866 6=9e03d 7=9e064

registrations: 265 (node 215, comp 50); graph node types 164, of which without registration: 0 []
```

## Table B: all 141 nodes of type 5ccd7730 (marks = Lab Fees save 97d0c460)
Output of `python -I branch_conditions.py SP --save SP/flow/97d0c460.json --only 5ccd7730`. Format: node, class, content
kind:name hash [mission id "title"], flag51 = fbd0ae3c, req = 833d9a19, tok* / tok1 / tok2 = result tokens, then the wiring
(B: = link list B). The other types (402 wait nodes etc.) are in SP/wf1/branch/conditions.txt or from the same tool.

```
00AEBD97 branch2   content 042879f4:5553dc8d | option1->1BD25E60
00B8D0EE branch2   content 042879f4:1ebbc873 | option1->88C1FF4E,ECEA8F99,621EEB17 ; option2->88C1FF4E
0140C5A4 branch2   content 042879f4:e41e8e3b | option1->ED676134 ; option2->A3BD1C76
01A90CF1 branch2   content charactermission:b032b1ad "Aerial Application" | option1->314EA190,272B9A07 B:D9181F44 ; option2->272B9A07,B6D903B6
03BCA411 branch2   content charactermission:5da914ef | option1->3DBB20D0,D5DE25CB,61F70AC7,63E0D5EA ; option2->3DBB20D0,5BC37484
05681F50 branch2   content contactinteraction:d36173d3 | option1->- B:FAB8A41E ; option2->1F466D62 B:FAB8A41E
0A0B68D6 branch2   content 042879f4:862bf0ab | option1->FF56A98D ; option2->6B4D5BB9
0B3A5731 branch2   content 042879f4:1cf59925 | option1->C3106C8F,1D7012B1 ; option2->C3106C8F,47B9DF5C
0F4331A7 branch2   content 042879f4:9f7ba29e | option1->1BD25E60
0F9674A9 branch2   content charactermission:b0fa3900 tok*=3f9ccdf0 | option1->2B15B1F6 ; option2->BC5A5CB8
1165386E branch2   content 042879f4:f0498dea | option1->FF56A98D ; option2->6B4D5BB9
154A7D81 branch2   content 042879f4:3b60e40d | option2->0FEB127E
1654C7A8 branch2   content storymission:3ad0562c "Dubious Provenance" tok*=1ae45d93 tok1=4462e3cf tok2=06866d6f | option1->662282A2,590BF686 B:7F06C74C ; option2->662282A2,2DEFE183 B:7F06C74C
18F3B1E4 branch2   content storymission:f17f1279 ant_srch "Dubious Provenance" tok*=b20fea48 | option1->D468D394,B12C1228 ; option2->D468D394,E823D4F8
199B60CC branch2   content 042879f4:3f45bef7 | option1->FF56A98D ; option2->6B4D5BB9
1E937D02 branch2   content charactermission:5f4ae7b9 "Climbing the Cellerichain" | option1->1CAE8724 B:24A895F7 ; option2->D6899108 B:24A895F7
1EC7958D branch2   content contactmission:69804b7d com_show_trailer "Delivery Day" | option1->057564A0 ; option2->37088537
1ECEA8B9 branch2   content 042879f4:753e0af7 | option2->0FEB127E
1F918674 branch2   content flowtask:d244cb70 "Just a Scratch" flag51=1 tok1=2e8e0a97 | option1->C4BB8543 B:D4C46B13 ; option2->96AA13E3
1FEC4F23 branch2   content 042879f4:9fbe27f9 | option1->1BD25E60
204D4D1E branch2   content 042879f4:825bb9e7 | option1->1BD25E60
24069D6F branch2   content charactermission:5cdf28ed tok*=6233e18b | option1->AC3D8DD2 ; option2->4A687C29
24A6B445 branch2   content 042879f4:bc6f349f | option1->7C2DCBF8 ; option2->46B77526
25E81D6D branch2   content 042879f4:7642d722 [WAITING in save] | option1->5CE1BDE9
26BB448D branch2   content 042879f4:f9173650 | option1->759DF1C0 ; option2->FB97DF70
2C260DE2 branch2   content 042879f4:034abced | option2->0FEB127E
2D6E7C0D branch2   content 042879f4:e395caa2 | option1->EB39D15D ; option2->- B:62FC6A9E,985F8659
2ED49067 branch2   content secret:3906c500 [WAITING in save] | option2->11B8AF79
3000CE91 branch2   content 042879f4:c82e476e | option1->759DF1C0 ; option2->FB97DF70
31E2287F branch2   content 042879f4:5a0741c1 | option1->7C2DCBF8 ; option2->46B77526
344A3218 branch2   content 042879f4:f145139a | option1->759DF1C0,7D9606A3 ; option2->FB97DF70
390EC5B1 branch2   content charactermission:71fc5129 | option1->FDCB790D B:30AA0EEB,18BC5D25,44F6C016 ; option2->456143C2,0B398F79 B:D0BB271E,18BC5D25,44F6C016
399BD93D branch2   content contactinteraction:b1890000 tok1=c80e4f67 tok2=0c7da2c0 | option1->EBB87DA7 ; option2->01038C7D
3C2471D2 branch2   content flowtask:7a153725 tok*=22198067 | option1->2007106D ; option2->186104A8
3CF5D21B branch2   content storymission:73bfc775 clb_steal "Ride or Die" tok*=77cb958c | option1->7487E901 B:5FF04E83 ; option2->7487E901 B:5FF04E83
3D52B52E branch2   content contactinteraction:6acf45b4 | option1->- B:F2B858DE ; option2->A8B5456E B:F2B858DE
3DB6C2DA branch2   content 042879f4:d2e45ea3 | option1->FF56A98D ; option2->6B4D5BB9
3E62899A branch2   content 042879f4:6579488a | option2->0FEB127E
427A4991 branch2   content storymission:3d819159 air_hack "Delivery Method" tok*=fd0b12ab tok1=357d9db6 tok2=38f0c63b | option1->C2013ECA,10C2F778 B:3708E9B5 ; option2->3708E9B5,2E6FC3CA B:C2013ECA
427F2E80 branch2   content 042879f4:f7f3e32d | option1->1BD25E60
491D8680 branch2   content contactmission:e77dd015 "If the Clothes Fit" | option1->1A3C1FFB,88652CDF,DF90B57B,B8061755 ; option2->88652CDF,DF90B57B B:1A3C1FFB
4C758A86 branch2   content 042879f4:e7ec0371 | option1->7C2DCBF8 ; option2->46B77526
4D0DD718 branch2   content storymission:43449fd5 mtl_ambul "Ambulance Chaser" tok*=4955d40c | option1->1E74554C,10CF19EE B:E697BF60 ; option2->791DE719,003B6974,8F3D9C4E B:E53A03BC,E697BF60
502AF934 branch2   content 042879f4:5090265b | option1->7C2DCBF8 ; option2->46B77526
57D683F2 branch2   content hangout:abd9a24f | option1->A5E1675B ; option2->878D7A7F
5816F4A6 branch2   content charactermission:bc0c6be8 | option1->ED561F4A ; option2->4F175063
58AF23B4 branch2   content contactinteraction:e44f89a1 | option1->EE32B871 ; option2->B8812037
5B2FAC83 branch2   content storymission:641c4974 mny_car "Company Cars" flag51=1 tok*=f6318cec | option1->7F7CC809 ; option2->1B1C0462
5B4288FA branch2   content charactermission:2d34b0c8 tok1=6b74d72e | option1->EE27BF5D,B710DCB5
5EEA29C2 branch2   content 042879f4:6a125d79 | option2->0FEB127E
62FC6A9E branch2   content 042879f4:5d01f694 | option1->EB39D15D ; option2->- B:2D6E7C0D,985F8659
645C2B9A branch2   content 042879f4:60509528 | option2->0FEB127E
65286458 branch2   content 042879f4:b7594c36 | option2->0FEB127E
65BFF777 branch2   content contactmission:e5de4b4d "Overnight Charges" flag51=1 tok*=680bc7d8 | option1->4086E6A3,CC91B93E,19058790 B:01B3D1EC ; option2->4086E6A3,CC91B93E,A3C2A10A B:01B3D1EC
65D0387F branch2   content 042879f4:3fa6dc0d | option1->759DF1C0,7D9606A3 ; option2->FB97DF70
67CA843A branch2   content 042879f4:a44e62f4 | option1->759DF1C0 ; option2->FB97DF70
685D8EAA branch2   content 042879f4:a0b5c019 | option1->7C2DCBF8 ; option2->46B77526
6D790E0C branch2   content 042879f4:b33cb5ff | option1->1BD25E60
6D872CB6 branch2   content hangout:62d1ddec tok*=623f33b8 tok1=5bdb6bf4 tok2=804d0692 | option1->3A79FFF2 ; option2->3E77911A
6F300E2B branch2   content 042879f4:e98bd850 | option1->7C2DCBF8 ; option2->46B77526
6F6B1A5D branch2   content storymission:2fad3b86 "Child's Play" tok1=a4a6b781 | option1->7783F363 B:157B9595 ; option2->157B9595,53771CA4
7050A4E9 branch2   content charactermission:1e47609f "Lucia Tutorial Meditation" | option1->F80E769A,2CC76962 B:0FAA04E6,F39E2ADE,34FB193B
7298C361 branch2   content 042879f4:1b12e8cf | option2->0FEB127E
73087E8F branch2   content charactermission:028f9e1c csc_srs_bybst "Brother to Brother" tok*=4f3544f3 | option1->0675CCE6,93148720 B:DACC6756,BD0E4EF6,9B650705,2FC4B754 ; option2->93148720 B:BD0E4EF6,DACC6756,9B650705,2FC4B754
730AAD38 branch2   content 042879f4:24fa72f2 | option1->ED676134 ; option2->A3BD1C76
73DF3F31 branch2   content 042879f4:5cf84886 | option1->1BD25E60
7848EBE2 branch2   content contactinteraction:30902e37 | option2->1F466D62
79303117 branch2   content 042879f4:0edb7859 | option1->759DF1C0 ; option2->FB97DF70
7A1F9D93 branch2   content 042879f4:d80ce4cc | option2->0FEB127E
7F06C74C branch2   content storymission:d3fdd3be "Dubious Provenance" tok*=1ae45d93 tok1=4462e3cf tok2=06866d6f | option1->590BF686,662282A2 ; option2->662282A2,2DEFE183
7FDA4839 branch2   content 042879f4:cb4e7a82 | option1->759DF1C0,7D9606A3 ; option2->FB97DF70
839F7715 branch2   content discoverable:9cbe4a93 [WAITING in save] | option1->DE954C59 ; option2->FD951CE5
8584206E branch2   content storymission:03da4607 int_chase "Gone Fishing" tok*=d5ca3351 | option1->B9FBF8F1 ; option2->EE93853D
86241177 branch2   content contactmission:489055b6 com_up_bbwor "Blood Sweat and Gear" flag51=1 tok*=ea353491 tok1=46202baf tok2=d1e49895 | option1->521D2964 ; option2->797224AC
8A13EAEB branch2   content storymission:30f17e42 int_air "Swamped" tok*=5f86dcdf | option1->8354DB84 ; option2->0540E582
8A7DD197 branch2   content storymission:2b2ca2c9 ban_safe "Safe Word" flag51=1 tok*=99b80d1e tok1=f0fb52c5 | option1->23B8D99F,2B43009B ; option2->23B8D99F,5CB94574
8B4CA7DE branch2   content contactmission:9d45afc5 "Overnight Charges" tok*=680bc7d8 tok1=c294d359 tok2=c294d359 | option1->CC91B93E,19058790 ; option2->CC91B93E,A3C2A10A
8D1D5CB9 branch2   content contactmission:21d03e4f com_kbos_radr "Hey Arnold!" tok*=9086d055 | option1->25223D5A,25C7AE27 B:8E758F9C ; option2->25223D5A,8E758F9C B:25C7AE27
9006DDC1 branch2   content charactermission:8b8f432d tok1=1cd651af | option1->8B74E5B0 ; option2->CCCDF502,1FD8B950
925A5A57 branch2   content 042879f4:30e7435a | option1->759DF1C0,7D9606A3 ; option2->FB97DF70
936215A5 branch2   content 042879f4:fb94f515 | option1->FF56A98D ; option2->6B4D5BB9
941FF956 branch2   content flowtask:5cb7db5c | option1->226D81E4,8296E0A4,13153CBB ; option2->9D6E8379
9A792B6C branch2   content 042879f4:346fc925 | option1->DC6411E2
9B2C209D branch2   content 042879f4:34bdeeb3 | option1->7C2DCBF8 ; option2->46B77526
9CC9E03D branch2   content activity:32a92202 "Check Out the Car Meet" | option1->325D8CC9,7D10D8A3 ; option2->325D8CC9,EC8C858F
9E85318E branch2   content charactermission:ab1b9db3 tok1=6b74d72e | option1->6ACB4E68,B710DCB5
9FD70CAD branch2   content storymission:1a05c1ab bil_house "Home Sweet Home" tok*=fa118c2a | option1->8C85F8FB,AC8CA80C ; option2->AC924830,3D9FC276
A1D31FC6 branch2   content 042879f4:8600913b | option1->7C2DCBF8 ; option2->46B77526
A2B2F7F5 branch2   content charactermission:90622fbc tok*=3f9ccdf0 | option1->2B15B1F6 ; option2->BC5A5CB8
A2C3E9CE branch2   content charactermission:454c9a54 tok*=16a383ca | option1->2F8A786F ; option2->2F8A786F,30D0D919
A38E9FC2 branch2   content 042879f4:3162bbfb | option1->7D9606A3,759DF1C0 ; option2->FB97DF70
A436F655 branch2   content 042879f4:6df2e506 | option1->7C2DCBF8 ; option2->46B77526
A698A102 branch2   content 042879f4:4933bdba | option1->1BD25E60
A80D1D0C branch2   content contactinteraction:861c8ac9 | option1->E82DB8C0 ; option2->1F466D62,E82DB8C0
A82AAEF8 branch2   content charactermission:e97d8b07 | option1->ED561F4A ; option2->4F175063
A85AA16C branch2   content puzzle:a7010085 | option1->440A7F0A
A8F64135 branch2   content 042879f4:fac11d43 | option1->759DF1C0 ; option2->FB97DF70
A921D7E7 branch2   content 042879f4:d234ef56 | option1->7C2DCBF8 ; option2->46B77526
A99F1F88 branch2   content charactermission:5f5aa1da | option1->ED561F4A ; option2->4F175063
AA6777D0 branch2   content contactmission:2d7d2164 com_kbos_shop "Lab Fees" tok*=827e616c | option1->29F527AD ; option2->29F527AD
AAAC9F8A branch2   content storymission:ef2899ea clb_tower "Bricked Up" tok*=f435c853 | option1->F022E705 ; option2->17F7DB7C
ACFD0B83 branch2   content storymission:de5b4ebf "Dubious Provenance" tok*=2ce32795 | option1->A703C2C3,12851D90 ; option2->A703C2C3,47441767
B082E600 branch2   content 042879f4:15b436f4 | option1->1BD25E60
B3D95257 branch2   content charactermission:3d8b5d44 csc_srs_ropes "Bumper to Bumper" tok1=7545820c | option1->9CF49B0A,B4501511,112FC483,59BFE1E0 B:8E72FE2B,ECECA4A6,41A4E899 ; option2->B5CD3FC2 B:8E72FE2B,ECECA4A6,41A4E899
B446B706 branch2   content contactinteraction:2065c7b6 | option2->1F466D62
BA4040D2 branch2   content 042879f4:a822cea8 | option2->0FEB127E
BAC3B1A5 branch2   content storymission:404ec96f air_truck "Power Play" tok*=f2cdcab5 tok1=bb0b16e7 tok2=66b3b70d | option1->0D43B884,B0BDED99 ; option2->0D43B884 B:B0BDED99
BC294FC0 branch2   content charactermission:8eac8c4d | option1->DDABF7D3,9F3CC299,DDC3ED3C ; option2->DDABF7D3,9F3CC299
BCB6A27A branch2   content contactinteraction:ee48602f | option1->E82DB8C0 ; option2->1F466D62,E82DB8C0
BF972A57 branch2   content charactermission:ec6ad8fd tok*=6233e18b | option1->ADD059E3 ; option2->4A687C29
C0247E09 branch2   content contactmission:10be4c94 com_kbos_clean "Don Gone" tok*=8c5f9fc8 | option1->33F297DE ; option2->33F297DE
C0652382 branch2   content secret:45b8cb2c [WAITING in save] | option1->5AFA8D9C ; option2->39395C05,5AFA8D9C
C4006BED branch2   content storymission:d39f75a7 clb_promo "Watch It" tok*=7e743053 | option1->5BAF6362 ; option2->ACBFF8E6
C52336CA branch2   content charactermission:4705fc2b tok*=16a383ca | option1->8921BAE9 B:7342857E,A2C3E9CE ; option2->8921BAE9,30D0D919 B:7342857E,A2C3E9CE
C6C1BE17 branch2   content 042879f4:5b09a922 | option1->FF56A98D ; option2->6B4D5BB9
C7660B1A branch2   content 042879f4:c4297d3c | option1->1BD25E60
C8DC351C branch2   content charactermission:4a4d3b03 | option1->- B:989680C5,D9B8091B,0BFCA10A,AC1C7AE3,2CCB4FA6,F770884B ; option2->- B:989680C5,D9B8091B,0BFCA10A,EFBCA831,EFBCA831,AC1C7AE3,AC1C7AE3,2CCB4FA6,F770884B
C90CB045 branch2   content charactermission:f518f032 tok*=3f9ccdf0 | option1->2B15B1F6 ; option2->BC5A5CB8
CDCA69F0 branch2   content storymission:03cdad54 mtl_mud "Thrillbillies" tok*=412d4a54 | option1->6C060DCB,8E8F5728 ; option2->2B1B62EB,8E8F5728
D0BB271E branch2   content charactermission:a9d3bf31 | option1->4F1659B3 B:BEA574A9,261BB8A2,887EE0FB ; option2->0B398F79,456143C2 B:BEA574A9
D313657C branch2   content 042879f4:6ff18e6e | option1->759DF1C0,7D9606A3 ; option2->FB97DF70
D67687FC branch2   content charactermission:45376922 "Aerial Application" | option1->314EA190,272B9A07 ; option2->B6D903B6 B:01A90CF1
D6DDC66D branch2   content 042879f4:7f79e3b7 | option1->46E63150,BBF756FA ; option2->46E63150,A173A049
D737BF42 branch2   content storymission:dd0de1f0 bil_preg "VC Baby" flag51=1 tok*=7638bfcb | option1->B0CEF5E7,D497CB39,6D3AB11D ; option2->B0CEF5E7,787EF8F4 B:6D3AB11D
D9561AF5 branch2   content 042879f4:f1656ad3 | option1->7D9606A3,759DF1C0 ; option2->FB97DF70
DADC2468 branch2   content 042879f4:370d8034 | option2->0FEB127E
DC22BF6B branch2   content 042879f4:03e602f9 | option2->0FEB127E
DDE63EAE branch2   content storymission:ae78970f ant_chase "Dubious Provenance" tok*=2ce32795 | option1->12851D90,9A49C7A1 ; option2->9A49C7A1,47441767
DF3057AC branch2   content 042879f4:c6fa8f50 | option2->0FEB127E
E3D25BEB branch2   content 042879f4:f5c0f746 | option1->FF56A98D ; option2->6B4D5BB9
E697BF60 branch2   content aftermath:d5c39cb8 "Ambulance Chaser" tok1=0fff5dad | option1->41F06BC5,1E74554C,791DE719 B:8633FD4C,4911E84B ; option2->8633FD4C,8F3D9C4E B:E53A03BC
E6C723EB branch2   content charactermission:e7cb8e2f | option1->ED561F4A ; option2->4F175063
E75ECAA2 branch2   content contactinteraction:dc198547 | option2->1F466D62
E7AB7B4F branch2   content 042879f4:f6541a65 | option1->FF56A98D ; option2->6B4D5BB9
E8C790EC branch2   content contactinteraction:da1df6e9 | option1->4AB1FFA4 ; option2->A8909940
EA7EAE22 branch2   content storymission:fe5bfe97 int_plnsh "Clear Skies" tok*=17ea551d | option1->9519A623,9E16F860 ; option2->9519A623
F2AC3541 branch2   content contactinteraction:c500859b | option2->1F466D62
F2B858DE branch2   content contactinteraction:bc0efd60 | option1->- B:3D52B52E ; option2->A8B5456E B:3D52B52E
F5EF3697 branch2   content contactinteraction:5eefc6c0 [WAITING in save] | option1->20B74C80,EE91FE5B ; option2->812F8453,EE91FE5B
F729F426 branch2   content storymission:7acf21d1 bil_preci "Protective Custody" flag51=1 tok*=8de80995 | option1->79791CD0,59E7B22C,65B92D7F B:94173328 ; option2->35697AD2,59E7B22C,3954E4C0 B:94173328
FAB8A41E branch2   content contactinteraction:d92f6ce2 | option1->- B:05681F50 ; option2->1F466D62 B:05681F50
```

## Table C: mission -> flow node (content nodes of kind storymission / contactmission / charactermission / flowtask)
Output of `python -I branch_conditions.py SP --missions`. Columns: kind, mission id (when known in missiontext.json),
name hash (= ScriptGameCompletion id), then the node line.

```
charactermission -                0018a952  FE30D3AA branch3   content charactermission:0018a952 "Climbing the Cellerichain" tok*=e1c80ba2 | option3->953BB3DA,C9AD5C69 B:FEB8636E,337A246E ; option1->B7815426,953BB3DA,7BEF9162 B:FEB8636E,337A246E ; option2->B7815426,953BB3DA,D7E98907 B:FEB8636E,337A246E
charactermission -                07acfa38  7D0D6AAE wait1     content charactermission:07acfa38 "AudaCity Stunts: Downtown" tok*=12811bf1 | completed->6D28FDE8,FA9E860A
charactermission -                0a6cd599  3580E071 wait1     content charactermission:0a6cd599 "Meditation Outro" | completed->6644A811
charactermission -                0f5efaae  572D8934 wait1     content charactermission:0f5efaae | completed->B795183F,0B060355,3C09EB93,80CB7779
charactermission -                1b32e06f  01928BEE branch4   content charactermission:1b32e06f | option3->4D070AD5,B4880376,121C6E6A,43807250,E29931DD ; option4->4D070AD5,121C6E6A,43807250,A2C4E272 ; option1->4D070AD5,514F6AE9,121C6E6A,43807250,E29931DD B:C0742DE7 ; option2->2F3374E7,4D070AD5,121C6E6A,43807250,E29931DD
charactermission -                1d39bcd7  34FB193B wait1     content charactermission:1d39bcd7 "Lucia Tutorial Meditation 02" | completed->197E03FB,5D098907,0BC5A13F
charactermission -                1e47609f  7050A4E9 branch2   content charactermission:1e47609f "Lucia Tutorial Meditation" | option1->F80E769A,2CC76962 B:0FAA04E6,F39E2ADE,34FB193B
charactermission -                2180a887  1E722157 wait1     content charactermission:2180a887 | completed->21F49ADB
charactermission -                21c05ebd  CA9FE4B1 wait1     content charactermission:21c05ebd | completed->52D5BF58
charactermission -                26b8a96d  9F49ABFB wait1     content charactermission:26b8a96d | completed->B795183F,3C09EB93,80CB7779,0B060355
charactermission -                27464a5e  767AF876 wait1     content charactermission:27464a5e | completed->21F49ADB
charactermission -                2d34b0c8  5B4288FA branch2   content charactermission:2d34b0c8 tok1=6b74d72e | option1->EE27BF5D,B710DCB5
charactermission -                2e5ff1f3  D4A3EF99 wait1     content charactermission:2e5ff1f3 tok*=38b8671c | completed->477F424C,4FE009D7,7580A88B,B72A24FE,4AD6293A
charactermission -                2ea58211  6F22C05D wait1     content charactermission:2ea58211 | completed->61614FB2,FC386F9B
charactermission -                2f3e2b40  CB438CFA wait1     content charactermission:2f3e2b40 | completed->453A9D11 B:B724AFB3
charactermission -                35d2b794  BC739A75 wait1     content charactermission:35d2b794 "Pick Up the Deviant" | completed->5E7E1DA1,7950AE83
charactermission -                3d19a36e  E329558E wait1     content charactermission:3d19a36e | completed->21F49ADB
charactermission -                3fff0e2d  4A8A2D73 wait1     content charactermission:3fff0e2d | completed->21F49ADB
charactermission -                40850eec  5E66F85A wait1     content charactermission:40850eec "Red Rocks Meditation" | completed->D207FF0B
charactermission -                45376922  D67687FC branch2   content charactermission:45376922 "Aerial Application" | option1->314EA190,272B9A07 ; option2->B6D903B6 B:01A90CF1
charactermission -                454c9a54  A2C3E9CE branch2   content charactermission:454c9a54 tok*=16a383ca | option1->2F8A786F ; option2->2F8A786F,30D0D919
charactermission -                4705fc2b  C52336CA branch2   content charactermission:4705fc2b tok*=16a383ca | option1->8921BAE9 B:7342857E,A2C3E9CE ; option2->8921BAE9,30D0D919 B:7342857E,A2C3E9CE
charactermission -                4a4d3b03  C8DC351C branch2   content charactermission:4a4d3b03 | option1->- B:989680C5,D9B8091B,0BFCA10A,AC1C7AE3,2CCB4FA6,F770884B ; option2->- B:989680C5,D9B8091B,0BFCA10A,EFBCA831,EFBCA831,AC1C7AE3,AC1C7AE3,2CCB4FA6,F770884B
charactermission -                4d084334  CCCDF502 wait1     content charactermission:4d084334 "Climbing the Cellerichain" tok*=1cd651af | completed->8B74E5B0 B:1FD8B950
charactermission -                4dc7a971  5CABCFC1 wait1     content charactermission:4dc7a971 "Jutting Cliff Meditation" | completed->D207FF0B
charactermission -                4e937275  A038AC1D wait1     content charactermission:4e937275 "Pick Up the Kit Car" | completed->857D5429,B3A6F0B7 B:65ADC8DE,912F90CE
charactermission -                4f771861  81774A5A wait1     content charactermission:4f771861 | completed->B795183F,0B060355,3C09EB93,80CB7779
charactermission -                55414619  5C799F59 wait1     content charactermission:55414619 | completed->B795183F,0B060355,3C09EB93,80CB7779
charactermission -                5683b21c  C981B3A2 branch3   content charactermission:5683b21c | option3->55F88ABD ; option1->55F88ABD,B61AB500,701B71E6 ; option2->55F88ABD,74179C99
charactermission -                5cdf28ed  24069D6F branch2   content charactermission:5cdf28ed tok*=6233e18b | option1->AC3D8DD2 ; option2->4A687C29
charactermission -                5da914ef  03BCA411 branch2   content charactermission:5da914ef | option1->3DBB20D0,D5DE25CB,61F70AC7,63E0D5EA ; option2->3DBB20D0,5BC37484
charactermission -                5f4ae7b9  1E937D02 branch2   content charactermission:5f4ae7b9 "Climbing the Cellerichain" | option1->1CAE8724 B:24A895F7 ; option2->D6899108 B:24A895F7
charactermission -                5f5aa1da  A99F1F88 branch2   content charactermission:5f5aa1da | option1->ED561F4A ; option2->4F175063
charactermission -                5f895769  420D4E5F wait1     content charactermission:5f895769 | completed->FDCB790D B:30AA0EEB
charactermission -                63a9e2ea  B8997E7B wait1     content charactermission:63a9e2ea | completed->B795183F,0B060355,3C09EB93,80CB7779
charactermission -                63c2d583  E9AE2E0B wait1     content charactermission:63c2d583 "Swamp Meditation" | completed->D207FF0B
charactermission -                64048fc1  AA31EBAC wait1     content charactermission:64048fc1 | completed->915FEF2D,23932230,BEA76662,D465CEAE,8F7A454C
charactermission -                6404c17c  0BD0775A wait1     content charactermission:6404c17c | completed->B795183F,0B060355,3C09EB93,80CB7779
charactermission -                64c2deb8  F1306EC9 wait1     content charactermission:64c2deb8 tok*=1719400c | completed->477F424C,4FE009D7,7580A88B,B72A24FE,4AD6293A
charactermission -                64f9d7d5  A54D9AF2 wait1     content charactermission:64f9d7d5 "Worn Stone Meditation" | completed->D207FF0B
charactermission -                66e63152  2E52C93F wait1     content charactermission:66e63152 | completed->72921C31 B:44D296D7,1CC28243,0499C494
charactermission -                6cf9718d  9737FFD0 wait1     content charactermission:6cf9718d | completed->21F49ADB
charactermission -                6d0ff04b  04D74313 branch5   content charactermission:6d0ff04b | option3->77328C20 ; option4->47A14107 ; option1->BDF9A711,A044D460,23E0B28A ; option2->BDF9A711,23E0B28A,A044D460 ; option5->BDF9A711
charactermission -                700e5cf5  04EA5AB7 branch4   content charactermission:700e5cf5 | option3->B4880376 ; option4->A2C4E272 ; option1->514F6AE9 ; option2->A2C4E272
charactermission -                7190711e  2A4822B9 wait1     content charactermission:7190711e "Water Wheel Meditation" | completed->D207FF0B
charactermission -                71fc5129  390EC5B1 branch2   content charactermission:71fc5129 | option1->FDCB790D B:30AA0EEB,18BC5D25,44F6C016 ; option2->456143C2,0B398F79 B:D0BB271E,18BC5D25,44F6C016
charactermission -                72437268  D88DF72A wait1     content charactermission:72437268 "Smooth Sand Meditation" | completed->D207FF0B
charactermission -                7884441a  55527DFA wait1     content charactermission:7884441a | completed->21F49ADB
charactermission -                78acbaf5  0B8F732B branch5   content charactermission:78acbaf5 | option3->E0BB9643,463BC6AB,56B21BD8,C7F321BC,0C9F44BE ; option4->8F17B4B8,2971C022,E0BB9643,463BC6AB,0C9F44BE ; option1->E0BB9643,463BC6AB,A8A0B90B,D609B6F6,4094E8C8 ; option2->E0BB9643,463BC6AB,118011FC,D2C7DF7C,4094E8C8 ; option5->CBC7F8E3,1A70D2F3,E0BB9643,463BC6AB,0C9F44BE
charactermission -                7aa1eeb6  85B7DED5 wait1     content charactermission:7aa1eeb6 | completed->B795183F,0B060355,3C09EB93,80CB7779
charactermission -                8037df2a  B0A38666 wait1     content charactermission:8037df2a | completed->272B9A07,12B29883,D8734E5B,EC181322,A0BBAC72,37B49DFE B:25156C6B,72A4F954
charactermission -                82c3e446  D9181F44 wait1     content charactermission:82c3e446 "Aerial Application" | completed->314EA190,272B9A07
charactermission -                83598d66  64E2D10E branch5   content charactermission:83598d66 | option3->77328C20 ; option4->47A14107,BDF9A711 ; option1->BDF9A711,23E0B28A,A044D460 ; option2->8D9BDBF7,DBB24F0F ; option5->BDF9A711
charactermission -                87759ce8  4AAAE4B5 wait1     content charactermission:87759ce8 "Waterfall Meditation" | completed->D207FF0B
charactermission -                8b8f432d  9006DDC1 branch2   content charactermission:8b8f432d tok1=1cd651af | option1->8B74E5B0 ; option2->CCCDF502,1FD8B950
charactermission -                8eac8c4d  BC294FC0 branch2   content charactermission:8eac8c4d | option1->DDABF7D3,9F3CC299,DDC3ED3C ; option2->DDABF7D3,9F3CC299
charactermission -                900bf652  02D89377 branch4   content charactermission:900bf652 tok1=e1c80ba2 tok2=e1c80ba2 tok3=e1c80ba2 | option3->C9AD5C69,953BB3DA B:337A246E ; option4->FE30D3AA,FEB8636E B:337A246E ; option1->B7815426,7BEF9162,953BB3DA B:337A246E ; option2->B7815426,D7E98907,953BB3DA B:337A246E
charactermission -                90622fbc  A2B2F7F5 branch2   content charactermission:90622fbc tok*=3f9ccdf0 | option1->2B15B1F6 ; option2->BC5A5CB8
charactermission -                950c3815  423031CC wait1     content charactermission:950c3815 "Seaside Meditation" | completed->D207FF0B
charactermission -                a21f22b2  40023181 branch3   content charactermission:a21f22b2 tok*=5193ad67 | option3->2294994F ; option1->DFD87F5E,8F1AED2D,1C99C002 ; option2->2E0083F2,9FCB64FE,1C99C002
charactermission -                a3bc7019  66672A36 wait1     content charactermission:a3bc7019 "Veteran Hunted" tok*=42629361 | completed->61483138,1F191D82,0EF53C96,92ECAFCC,F8AF839F,9CD4680F,E2004828,28B5C594,7C219B7C,5F3AB8E8,DD4CBF4B,E42314BE,345CCEBA,A8C8A71A B:6634E229
charactermission -                a58e25ef  F4297B22 branch5   content charactermission:a58e25ef | option3->BC6F7DA9,B1A93EB3 ; option4->52B23D19,B1A93EB3 ; option1->296AA364,B1A93EB3 ; option2->77D83A5F,B1A93EB3 ; option5->017629B8,B1A93EB3
charactermission -                a9ada678  AB30BA86 wait1     content charactermission:a9ada678 "Pick Up the Mamba GT" | completed->857D5429,AE42426A B:236316BF,3CE60483
charactermission -                a9d3bf31  D0BB271E branch2   content charactermission:a9d3bf31 | option1->4F1659B3 B:BEA574A9,261BB8A2,887EE0FB ; option2->0B398F79,456143C2 B:BEA574A9
charactermission -                ab1b9db3  9E85318E branch2   content charactermission:ab1b9db3 tok1=6b74d72e | option1->6ACB4E68,B710DCB5
charactermission -                ab5dd424  5CC06D4B branch5   content charactermission:ab5dd424 | option3->BC6F7DA9,B1A93EB3 ; option4->52B23D19,B1A93EB3 ; option1->296AA364,B1A93EB3 ; option2->77D83A5F,B1A93EB3 ; option5->017629B8,B1A93EB3
charactermission -                af6367fa  A1B3E551 wait1     content charactermission:af6367fa | completed->21F49ADB
charactermission -                b032b1ad  01A90CF1 branch2   content charactermission:b032b1ad "Aerial Application" | option1->314EA190,272B9A07 B:D9181F44 ; option2->272B9A07,B6D903B6
charactermission -                b0fa3900  0F9674A9 branch2   content charactermission:b0fa3900 tok*=3f9ccdf0 | option1->2B15B1F6 ; option2->BC5A5CB8
charactermission -                b7fc0b89  BD0A420B wait1     content charactermission:b7fc0b89 | completed->B795183F,0B060355,3C09EB93,80CB7779
charactermission -                b8ac868a  6ABA5177 wait1     content charactermission:b8ac868a tok*=7e1e3b35 | completed->477F424C,4FE009D7,7580A88B,B72A24FE,4AD6293A
charactermission -                ba5f3b0f  9F7E7AD5 branch4   content charactermission:ba5f3b0f | option3->B4880376 ; option4->A2C4E272 ; option1->514F6AE9 ; option2->72D93A76
charactermission -                ba85d260  C10AE38A wait1     content charactermission:ba85d260 "Pick Up the Transgressor" | completed->1AABD5B0,D0AE81CC,857D5429,BA50A011,1251CB81
charactermission -                bb0ffb33  FCC153D8 branch3   content charactermission:bb0ffb33 | option3->55F88ABD ; option1->55F88ABD,B61AB500,F6D813EF ; option2->55F88ABD,74179C99
charactermission -                bc0c6be8  5816F4A6 branch2   content charactermission:bc0c6be8 | option1->ED561F4A ; option2->4F175063
charactermission -                c298a9a3  85E346AF wait1     content charactermission:c298a9a3 | no outputs
charactermission -                c6a4785b  2E9AD343 branch3   content charactermission:c6a4785b | option3->D6899108 ; option1->1CAE8724 ; option2->7EB81572,0253B4D4 B:41F4952C
charactermission -                cbc12cb3  9D391944 wait1     content charactermission:cbc12cb3 tok*=444f1f4c | completed->477F424C,4FE009D7,7580A88B,B72A24FE,4AD6293A
charactermission -                cef46b49  8A571D20 wait1     content charactermission:cef46b49 "Read the Label" tok*=8c61880e | completed->D7B19599,6FA526B8,181BDAC7 B:CFA2FB3E
charactermission -                cf53a2e1  B4C0596E wait1     content charactermission:cf53a2e1 | no outputs
charactermission -                d211fef6  9966545C branch5   content charactermission:d211fef6 | option3->DB622B44,F8370DFB ; option4->325A3B3D,F8370DFB ; option1->C5419C02,F8370DFB ; option2->360AE126,F8370DFB ; option5->A9D2FC0F,F8370DFB
charactermission -                d3661f7e  D57E1F9A wait1     content charactermission:d3661f7e "Tip Line Photo" | completed->909B8F55 B:9319D016,8DC214DE,0996717A,DEE453C4
charactermission -                daf120c1  9CE73934 wait1     content charactermission:daf120c1 "AudaCity Stunts: VCIA" tok*=b3402398 | completed->FA9E860A,6D28FDE8
charactermission -                dc2fced7  D4D493BC branch4   content charactermission:dc2fced7 | option3->B4880376 ; option4->A2C4E272 ; option1->514F6AE9 ; option2->A2C4E272
charactermission -                e43aa821  51B9CEB4 wait1     content charactermission:e43aa821 "Pick Up the Riata" | completed->857D5429,F6B6C887 B:826D7A3D,36892C07
charactermission -                e7cb8e2f  E6C723EB branch2   content charactermission:e7cb8e2f | option1->ED561F4A ; option2->4F175063
charactermission -                e80be548  6B46D728 wait1     content charactermission:e80be548 tok*=6a4c37c0 | completed->477F424C,4FE009D7,7580A88B,B72A24FE,4AD6293A
charactermission -                e97d8b07  A82AAEF8 branch2   content charactermission:e97d8b07 | option1->ED561F4A ; option2->4F175063
charactermission -                ec6ad8fd  BF972A57 branch2   content charactermission:ec6ad8fd tok*=6233e18b | option1->ADD059E3 ; option2->4A687C29
charactermission -                f19a609c  8E2C223F branch5   content charactermission:f19a609c | option3->DB622B44,F8370DFB ; option4->325A3B3D,F8370DFB ; option1->C5419C02,F8370DFB ; option2->360AE126,F8370DFB ; option5->A9D2FC0F,F8370DFB
charactermission -                f1b62404  81D9FD4C wait1     content charactermission:f1b62404 | completed->21F49ADB
charactermission -                f518f032  C90CB045 branch2   content charactermission:f518f032 tok*=3f9ccdf0 | option1->2B15B1F6 ; option2->BC5A5CB8
charactermission -                fb3e9a66  F113EA2E branch4   content charactermission:fb3e9a66 | option3->B4880376 ; option4->A2C4E272 ; option1->514F6AE9 ; option2->72D93A76
charactermission -                fcadd54c  72D5EF60 wait1     content charactermission:fcadd54c | completed->B795183F,0B060355,3C09EB93,80CB7779
charactermission csc_dig_data     41183694  3515AEE3 wait1     content charactermission:41183694 csc_dig_data "Lawyer Up" tok*=00a07adc | completed->AE6E944E,8EE95FA9,BE79E9D5,A2635766,F0885568,81156948,38898C61,DD91EBB6,65DEF96A,CBA417A8,875E6F93,6A6AFEA3
charactermission csc_drt_cnvy     94e786df  AB2090A3 branch3   content charactermission:94e786df csc_drt_cnvy "Twist Wrist, Smash, Grab" tok*=b4c018f2 | option3->3B25811F ; option1->C3D2DA54 ; option2->2E31A6CC
charactermission csc_drt_final    5efd1f79  48AEC03A wait1     content charactermission:5efd1f79 csc_drt_final "Hometown Heroes" | completed->23F3EA9E,454CCEDD,C7CBBEB1,DE3BD794,F50DD8C5,7500DF5F,160B3EFF,D1C16121,CDBFEA4C,089F44AA
charactermission csc_drt_mall     845ad609  3778FCBE branch3   content charactermission:845ad609 csc_drt_mall "Mall Rats" tok*=387c9e29 | option3->B7997336,A49E0753 ; option1->A49E0753,E4346EDA ; option2->A49E0753,B0B5F7B0
charactermission csc_drt_prep     408331e8  C9C24DE2 wait1     content charactermission:408331e8 csc_drt_prep "The Impaler" tok*=373b1da3 | completed->0E16067A,70DAAE1A
charactermission csc_eco_whale    dfdfe85f  5C2DDF0A branch3   content charactermission:dfdfe85f csc_eco_whale "" tok*=981621ba | option3->1124BEEC B:5C65CCA6 ; option1->1124BEEC B:945F6FCA ; option2->C07FCB0D,1124BEEC
charactermission csc_mlm_initi    d06a1205  3F16B037 wait1     content charactermission:d06a1205 csc_mlm_initi "PEACH!" tok*=629ebacb | completed->88D230F5,4F7EF984,08687F16,26810A4B,887985F6,A780309B,F0F0DF4D B:F10255BE,B3BDFE42,ACC5B0E6,D467DAC2
charactermission csc_mlm_wrhs     b16a68e5  B97E0D5F wait1     content charactermission:b16a68e5 csc_mlm_wrhs "Puff Puff Pass" | completed->97AC7F58,82001C96,520C5AC2,F9DF00E1,60F2A951,10811EBD,95BC9024,D49A798C,10A44B13 B:D03B63CD,5AE5B011,40293AA8,6EE697A0,7E94E333,F5CC95DD,89911F28,913A22D8
charactermission csc_mom_flip     07134551  6BECA975 wait1     content charactermission:07134551 csc_mom_flip "Mami Knows Best" req=2b87f4bd tok*=126d5b90 | completed->D6F7955A,785A394B,264643E3,1B7B3556,46A58592,4A50152D,B8055598 B:4270E51E,F786EA09
charactermission csc_mom_msevn    02a29f45  1C44A526 wait1     content charactermission:02a29f45 csc_mom_msevn "South Leonida Real Estate" req=bcc73ec7 | completed->CA77954F,D0874D64,5145B454,762180FC,9FCEC958,CF5556AD,853CD55F B:264643E3,82A32EDA
charactermission csc_srs_bybst    028f9e1c  73087E8F branch2   content charactermission:028f9e1c csc_srs_bybst "Brother to Brother" tok*=4f3544f3 | option1->0675CCE6,93148720 B:DACC6756,BD0E4EF6,9B650705,2FC4B754 ; option2->93148720 B:BD0E4EF6,DACC6756,9B650705,2FC4B754
charactermission csc_srs_ropes    3d8b5d44  B3D95257 branch2   content charactermission:3d8b5d44 csc_srs_ropes "Bumper to Bumper" tok1=7545820c | option1->9CF49B0A,B4501511,112FC483,59BFE1E0 B:8E72FE2B,ECECA4A6,41A4E899 ; option2->B5CD3FC2 B:8E72FE2B,ECECA4A6,41A4E899
charactermission csc_stu_party    45a85dea  85CECCC6 wait1     content charactermission:45a85dea csc_stu_party "The AudaCity" req=7ae36157 tok*=8495a6ed | completed->31E6FB71,7CD98529,A7EB3C5A,F1CE5088,24C1810D,2B19C393,1C93749C,9A8453D9,4B38BE68 B:9957542D,1D13C2C1,28D39C9D
charactermission csc_stu_plane    612225c1  353F29E8 wait1     content charactermission:612225c1 csc_stu_plane "Catching a Whale" req=a709eec7 tok*=e1a07365 | completed->8F95FA48,8507D34B,1B424804,A9CE46E9 B:07017565
charactermission csc_trh_chart    617a1865  CF59487D wait1     content charactermission:617a1865 csc_trh_chart "Island Dreams" req=90b13294 tok*=7d9e5e2f | completed->DAC30084,7626E32E,9B22FE24,45394B1D,CEF16BC5,7A5AE1F3,084A2FC0,3FE360EE,B4A23A4F,AFFCB345,90F763F0,5920FCBB,33AC5558 B:2E870644,1DD679A8,AADF0726
charactermission csc_trh_plane    8acced29  FD33344D wait1     content charactermission:8acced29 csc_trh_plane "Maritime Disputes" req=0f38a3d7 tok*=d1c14f5e | completed->2101AF31,41F17F8C,F74A35CF,6BB17A5D,E3F62354 B:A7442CD3
charactermission csc_trh_rival    8286bde8  435658D4 wait1     content charactermission:8286bde8 csc_trh_rival "Treasure Hunter - Rivals" req=0f6ca714 tok*=38590107 | completed->F26EC3B6,EFF30787,195F6201,6161F8F3 B:56A750D3,DE8A7222,B3C21A91,4B853459,E5813D5C,0508B83F,053D7706
charactermission css_farmtr       d1d619dd  3B1E5B12 wait1     content charactermission:d1d619dd css_farmtr "Buddy...?" tok*=f9c4b114 | completed->59419C63,85E346AF,272B9A07,3E9CEECA,58DEA95B,54B92ECC,34438AAD
charactermission css_mmgmp        cc35fe30  C0742DE7 branch4   content charactermission:cc35fe30 css_mmgmp "Skunk Apeology 101" | option3->121C6E6A,B4880376,4D070AD5,43807250,E29931DD ; option4->121C6E6A,4D070AD5,43807250,A2C4E272 ; option1->121C6E6A,514F6AE9,4D070AD5,43807250,E29931DD B:01928BEE ; option2->2F3374E7,121C6E6A,4D070AD5,43807250,E29931DD
charactermission css_ufoara       c9b60901  577749AF wait1     content charactermission:c9b60901 css_ufoara "Non-Disclosure Agreement" | completed->52D5BF58
contactmission   -                04914e8d  DC43C745 wait1     content contactmission:04914e8d "Here, Kitty Kitty" tok*=8e2c0385 | completed->DE734612,2D00E55B,62EE9700,840C8C4F,F393749F B:58069B8F
contactmission   -                0aabbf63  92B06BCD branch3   content contactmission:0aabbf63 "Bad Driver!" tok*=eda1e48e | option3->F9185FCC,4D70DE2E,293B2B56 ; option1->F9185FCC,D69C9C96,293B2B56 B:8D627070 ; option2->F9185FCC,8D627070,4D70DE2E
contactmission   -                1ec55585  BCDC8945 wait1     content contactmission:1ec55585 | completed->DB476D02
contactmission   -                2be94893  2A54BD24 wait1     content contactmission:2be94893 "Car Service" tok*=12ba2163 | completed->7494757E,D8282E73,A8A79518,CD1455A9,332B3363,7EBE35E1,B69FE9F2,3D4C9426 B:59DE2EA2
contactmission   -                32ec17ab  24291CCB wait1     content contactmission:32ec17ab | completed->DB476D02
contactmission   -                3aa96629  018E507B wait1     content contactmission:3aa96629 "Down to Earth" tok*=8eea5213 | completed->8522E315,288C1A14,F32CFCF5,2DE49D6F,FBE18F19,8B63361D,88B3E525,D59D295C,81FC5E6A B:CA53DC23,070FC0CB,742C2C55
contactmission   -                3b96ea90  80117A7F wait1     content contactmission:3b96ea90 | completed->DB476D02
contactmission   -                74ed2fe5  0EFCBAEF wait1     content contactmission:74ed2fe5 "The Last Mile: Over and Out" tok*=5d6f2155 | completed->D019DA8B
contactmission   -                8d14cfe4  4AAD5602 wait1     content contactmission:8d14cfe4 "The Last Mile: Stormy Weather" tok*=18cf70fc | completed->A0521BFA
contactmission   -                8da04fdf  A3D087E0 wait1     content contactmission:8da04fdf tok*=5697be8e | completed->0C4A28DF,78D54E99
contactmission   -                9d45afc5  8B4CA7DE branch2   content contactmission:9d45afc5 "Overnight Charges" tok*=680bc7d8 tok1=c294d359 tok2=c294d359 | option1->CC91B93E,19058790 ; option2->CC91B93E,A3C2A10A
contactmission   -                c8513199  3A0F4AB6 wait1     content contactmission:c8513199 "Pipework" req=2defbb0e tok*=207ca153 | completed->9F1D7978,9C572EF4,AC748014,50174ED9,5BBC5E57
contactmission   -                e5de4b4d  65BFF777 branch2   content contactmission:e5de4b4d "Overnight Charges" flag51=1 tok*=680bc7d8 | option1->4086E6A3,CC91B93E,19058790 B:01B3D1EC ; option2->4086E6A3,CC91B93E,A3C2A10A B:01B3D1EC
contactmission   -                e77dd015  491D8680 branch2   content contactmission:e77dd015 "If the Clothes Fit" | option1->1A3C1FFB,88652CDF,DF90B57B,B8061755 ; option2->88652CDF,DF90B57B B:1A3C1FFB
contactmission   -                ee5fe964  3F58776F wait1     content contactmission:ee5fe964 tok*=151051e4 | completed->DCAF736E
contactmission   com_cbo_cbint    ce6ef82c  3F7D2082 wait1     content contactmission:ce6ef82c com_cbo_cbint "Boobie Time" tok*=2009caf1 | completed->4E6DCC8E,0C3DBBF3,FB8F713B,83931834,5E0A8B95,039D9C61,2292EBE9,B370E4C9,CC606582,B90E9B90 B:02A56384,4B135081,08BCB0FC
contactmission   com_deal_intr    4f235ee9  D0D962A8 wait1     content contactmission:4f235ee9 com_deal_intr "Tyrone" | completed->5D88176B,367A97DE,47E1377B,58069B8F,DC43C745 B:5460FD66
contactmission   com_kbos_clean   10be4c94  C0247E09 branch2   content contactmission:10be4c94 com_kbos_clean "Don Gone" tok*=8c5f9fc8 | option1->33F297DE ; option2->33F297DE
contactmission   com_kbos_colat   5ae70594  BE16EF50 wait1     content contactmission:5ae70594 com_kbos_colat "Unwanted Attention" req=ac6d38d4 tok*=541ffca3 | completed->D55E735E,3D7D67F2,1D3D679D,3504C7E5,71564050,492FA6C0,4FE665EC,6154332B
contactmission   com_kbos_radr    21d03e4f  8D1D5CB9 branch2   content contactmission:21d03e4f com_kbos_radr "Hey Arnold!" tok*=9086d055 | option1->25223D5A,25C7AE27 B:8E758F9C ; option2->25223D5A,8E758F9C B:25C7AE27
contactmission   com_kbos_shop    2d7d2164  AA6777D0 branch2   content contactmission:2d7d2164 com_kbos_shop "Lab Fees" tok*=827e616c | option1->29F527AD ; option2->29F527AD
contactmission   com_sfh_fltpk    69342474  9958F01A wait1     content contactmission:69342474 com_sfh_fltpk "Building a Life" tok*=292a4d8a | completed->15FAA718,D3979D94,F4D33E7D,3D422C21,6C685E4F,025F38C0,96A1BF0B,2FA8D4FD B:5CE5C3E4
contactmission   com_show_trailer 69804b7d  1EC7958D branch2   content contactmission:69804b7d com_show_trailer "Delivery Day" | option1->057564A0 ; option2->37088537
contactmission   com_up_bbwor     489055b6  86241177 branch2   content contactmission:489055b6 com_up_bbwor "Blood Sweat and Gear" flag51=1 tok*=ea353491 tok1=46202baf tok2=d1e49895 | option1->521D2964 ; option2->797224AC
flowtask         -                145c5b23  2ED28E2C wait1     content flowtask:145c5b23 "Just Moved In" | completed->392E41C5,42B1FC11,454C17B5
flowtask         -                1612ef39  C6BB4257 wait1     content flowtask:1612ef39 | completed->42ABB2EA B:C4C1DCAD
flowtask         -                2007429b  B928CB97 wait1     content flowtask:2007429b "Collect your '55 Vapid Stanier" flag51=1 | completed->DEBB86A3
flowtask         -                2590efe8  8B6D9DB7 wait1     content flowtask:2590efe8 "Collect your Dominator Buggy" | completed->334AF1E2
flowtask         -                2f344561  9B64B0C9 wait1     content flowtask:2f344561 tok*=6f2bd4d7 | completed->2600AAD3 B:BC5C15DB
flowtask         -                30d513e9  80685507 wait1     content flowtask:30d513e9 "Pick Up Groceries" | completed->8DE02BDD
flowtask         -                4719bf87  090B368B switch-on content flowtask:4719bf87 | no outputs
flowtask         -                50f6730a  8B6C9445 wait1     content flowtask:50f6730a "Risen From the Ashes" | completed->23DDA1FD
flowtask         -                5c0b9ce8  0EA3EE18 wait1     content flowtask:5c0b9ce8 "Behind on Payments" tok*=e83988a6 | completed->B98204AE
flowtask         -                5cb7db5c  941FF956 branch2   content flowtask:5cb7db5c | option1->226D81E4,8296E0A4,13153CBB ; option2->9D6E8379
flowtask         -                5d1ff79c  6F40F559 wait1     content flowtask:5d1ff79c tok*=8bf8c178 | no outputs
flowtask         -                5dcd3cd3  556D6294 wait1     content flowtask:5dcd3cd3 "Dre'Quan's Gift" tok*=66568447 | no outputs
flowtask         -                64957eea  CCD62768 wait1     content flowtask:64957eea "Keepsake" tok*=93f15254 | completed->F51E7A8B
flowtask         -                7a153725  3C2471D2 branch2   content flowtask:7a153725 tok*=22198067 | option1->2007106D ; option2->186104A8
flowtask         -                7ad3b9c8  DCF93FD1 wait1     content flowtask:7ad3b9c8 tok*=d4075cd0 | no outputs
flowtask         -                7d0390a1  C32DF869 wait1     content flowtask:7d0390a1 "Behind on Payments" flag51=1 tok*=f1b20399 | completed->B98204AE
flowtask         -                818a3186  B093FCCD wait1     content flowtask:818a3186 | no outputs
flowtask         -                8c9379f4  93812CA8 wait1     content flowtask:8c9379f4 "Collect your Venturas BLVD Elegy" | completed->14DC1578
flowtask         -                8cfa0575  C0EEA94F wait1     content flowtask:8cfa0575 "Explore Capri Together" | no outputs
flowtask         -                ab1bcfad  D1A409AF wait1     content flowtask:ab1bcfad | completed->C2725B28,89CB6CF4 B:A766A876
flowtask         -                ab5b5242  9D6E8379 wait1     content flowtask:ab5b5242 "Gear Up" | completed->226D81E4,8296E0A4,13153CBB
flowtask         -                cc9c15c2  5B56FAC9 wait1     content flowtask:cc9c15c2 "Behind on Payments" flag51=1 tok*=705c3c5b | completed->B98204AE
flowtask         -                d244cb70  1F918674 branch2   content flowtask:d244cb70 "Just a Scratch" flag51=1 tok1=2e8e0a97 | option1->C4BB8543 B:D4C46B13 ; option2->96AA13E3
flowtask         -                d59833e0  6D00A899 wait1     content flowtask:d59833e0 | completed->7057065C,E816154B B:4CCAE202
flowtask         -                d87e30f8  2292A831 wait1     content flowtask:d87e30f8 "Behind on Payments" tok*=695e5c83 | completed->B98204AE
flowtask         -                dd3cb651  D04CA003 wait1     content flowtask:dd3cb651 "Go Home and Sleep" | completed->5B1F23FE
flowtask         -                e48c934a  D4C46B13 wait1     content flowtask:e48c934a "Just a Scratch" tok*=2e8e0a97 | completed->C4BB8543
flowtask         -                f51ef13e  3DBD93B8 branch4   content flowtask:f51ef13e "Flowers For a Lady" flag51=1 tok1=0d1ee2d5 tok2=0d1ee2d5 tok3=0d1ee2d5 | option3->0F70C11F,DB6250D0 ; option4->C9E198A1 ; option1->C1D181A4,DB6250D0 ; option2->E04CFF0D,DB6250D0
flowtask         -                ff9d7107  E762D7FA wait1     content flowtask:ff9d7107 "It's a Date!" | no outputs
storymission     -                030b538d  8C9868E8 wait1     content storymission:030b538d "Play Nurse" tok*=a55312b1 | completed->DC3F346B B:22DBB40B
storymission     -                0f9ed9c2  E825169C wait1     content storymission:0f9ed9c2 tok*=a55312b1 | completed->9D34A637
storymission     -                14108683  35697AD2 wait1     content storymission:14108683 "The End of the Road" tok*=1b2a8436 | completed->0057BCB7,E70017EB
storymission     -                23bf8778  54204C4D wait1     content storymission:23bf8778 "Checking Out" tok*=4ab0cc3b | completed->B9B1AA7E B:CFF805D4
storymission     -                2fad3b86  6F6B1A5D branch2   content storymission:2fad3b86 "Child's Play" tok1=a4a6b781 | option1->7783F363 B:157B9595 ; option2->157B9595,53771CA4
storymission     -                32367abd  E095F276 wait1     content storymission:32367abd "Ocean Beach" flag51=1 tok*=8f7df0dd | completed->13A716DD
storymission     -                360a9f27  10FFCE8D wait1     content storymission:360a9f27 "VCIA Takedown" flag51=1 tok*=8bc45883 | completed->8346C95E
storymission     -                36e707dc  8DBD397B wait1     content storymission:36e707dc "Fully Catered" tok*=5bc6d720 | completed->7D3C5DB2
storymission     -                3ad0562c  1654C7A8 branch2   content storymission:3ad0562c "Dubious Provenance" tok*=1ae45d93 tok1=4462e3cf tok2=06866d6f | option1->662282A2,590BF686 B:7F06C74C ; option2->662282A2,2DEFE183 B:7F06C74C
storymission     -                6c107a05  D734A81D wait1     content storymission:6c107a05 "VCIA Takedown" flag51=1 tok*=8bc45883 | completed->8346C95E
storymission     -                6d9884b6  FDB3F3EC wait1     content storymission:6d9884b6 | completed->5B78B0F1
storymission     -                7e930962  76020812 wait1     content storymission:7e930962 "Coming Home" tok*=89f544f8 | completed->F2072CA0
storymission     -                8a13959c  69F1DEC8 wait1     content storymission:8a13959c "The End of the Road" flag51=1 | completed->FC6228EF
storymission     -                8d56c37d  6DA1950F wait1     content storymission:8d56c37d "Crosstown Traffic" flag51=1 tok*=2b367df3 | completed->DA056C49 B:C3253109
storymission     -                9530ab91  9897C896 wait1     content storymission:9530ab91 "The End of the Road" | completed->C9F04FCD
storymission     -                96f9a142  5CBA76FA wait1     content storymission:96f9a142 "The End of the Road" tok*=1438f539 | completed->90F3F919
storymission     -                97cd310b  90F3F919 wait1     content storymission:97cd310b "The End of the Road" flag51=1 | completed->FC6228EF
storymission     -                9fd04b65  79791CD0 wait1     content storymission:9fd04b65 "The End of the Road" tok*=1b2a8436 | completed->5CBA76FA,E70017EB
storymission     -                a28a5f4d  D9573744 wait1     content storymission:a28a5f4d "Fully Catered" tok*=5bc6d720 | completed->7D3C5DB2 B:A2F7B784,A6268C01
storymission     -                af46f8c6  BF3459D5 wait1     content storymission:af46f8c6 "Fully Catered" tok*=5bc6d720 | completed->7D3C5DB2
storymission     -                bbbbebf6  C86B8CD3 wait1     content storymission:bbbbebf6 "Tourist Trap" tok*=f09324e6 | completed->DA6E7107
storymission     -                c90e04b5  9A2D377C wait1     content storymission:c90e04b5 "Dubious Provenance" tok*=324b81e7 | completed->49E5F9DB
storymission     -                c943252b  57992DCC wait1     content storymission:c943252b "Tourist Trap" tok*=f09324e6 | completed->DA6E7107
storymission     -                d30cf4ae  C3253109 wait1     content storymission:d30cf4ae "Crosstown Traffic" flag51=1 tok*=2b367df3 | completed->DA056C49 B:6DA1950F
storymission     -                d3fdd3be  7F06C74C branch2   content storymission:d3fdd3be "Dubious Provenance" tok*=1ae45d93 tok1=4462e3cf tok2=06866d6f | option1->590BF686,662282A2 ; option2->662282A2,2DEFE183
storymission     -                de5b4ebf  ACFD0B83 branch2   content storymission:de5b4ebf "Dubious Provenance" tok*=2ce32795 | option1->A703C2C3,12851D90 ; option2->A703C2C3,47441767
storymission     -                e0f59574  CFF805D4 wait1     content storymission:e0f59574 "Checking Out" req=db1761c0 tok*=4ab0cc3b | completed->B9B1AA7E
storymission     -                e5a812fe  82F71C77 wait1     content storymission:e5a812fe "Coming Home" flag51=1 tok*=89f544f8 | completed->F2072CA0 B:F19D69C2,1836A231
storymission     -                ea21629b  898411BC wait1     content storymission:ea21629b "Play Nurse" tok*=a55312b1 | completed->B8D765C9 B:2F1C1D22
storymission     -                f8fb7acc  0057BCB7 wait1     content storymission:f8fb7acc "The End of the Road" tok*=944eb491 | completed->69F1DEC8
storymission     air_beach        1b5b1c56  AFDA6AF7 wait1     content storymission:1b5b1c56 air_beach "Cash Injections" tok*=b4645145 | completed->5C5AFA0E,0D9DD3E4,876C3717,9B0C5C64 B:022519AD,7B16CE19,52EC0D46,FC412F76
storymission     air_bus          6fb30a0f  877CB7AC wait1     content storymission:6fb30a0f air_bus "Amateur Hour" tok*=b46e560b | completed->BE72539C,85D2AB3C,22C3E086,7AF5B81B,22168CA8 B:E5A95258
storymission     air_drone        0a980553  1FDF224F wait1     content storymission:0a980553 air_drone "Close Surveillance" tok*=80880698 | completed->405B6E54,E6B33BEF,71BD75C2
storymission     air_gang         6f300b0f  A6757BD6 wait1     content storymission:6f300b0f air_gang "Dirty Work" tok*=4b093614 | completed->6E068BA9,22864F73,73EB0C87,7CA1BAA5,E90625F1,A68B8608,A6A2B0A1,B737FA71,CF995BD2,520E2758 B:5FA4ED17,59D86895,2E797FD6,9F4FCD48
storymission     air_hack         3d819159  427A4991 branch2   content storymission:3d819159 air_hack "Delivery Method" tok*=fd0b12ab tok1=357d9db6 tok2=38f0c63b | option1->C2013ECA,10C2F778 B:3708E9B5 ; option2->3708E9B5,2E6FC3CA B:C2013ECA
storymission     air_recru        e3b184f3  23DCA5C3 wait1     content storymission:e3b184f3 air_recru "Team Building" tok*=88c3c326 | completed->3E70F8C3,EE9905AE,254B6608,8D4B9B8A B:4BAE6492,4FC99F03,4176FE22,6B6A812D,27E65B40
storymission     air_scope        c9bb6db9  20AEA9DC wait1     content storymission:c9bb6db9 air_scope "Too Much Baggage" tok*=dc0fd12c | completed->B1A99D17,A35D9C5A,9CD3A594,829D25B2,25FED155,6D7AC6D1
storymission     air_tail         c78679a8  9545B768 wait1     content storymission:c78679a8 air_tail "Heavy Lifting" tok*=ecf02357 | completed->77C3A5A6,8A1BD59F,61D67BF9,91A5D173,44CB9E78,43B498F5,0D8E751A,7BA823D2,E7D9ACBA,518B4AEE B:CFF48A7F,CFD91240
storymission     air_train        5184743f  F4E396F2 wait1     content storymission:5184743f air_train "Making Gainz" tok*=92f23978 | completed->4FC99F03,249B3196,59D86895,A68D063D,89EC03B9,59005E81,92DA4430,61069B3F,C4DA7DCD,B3193BC0 B:E291790B,26424F44,05050ED4
storymission     air_truck        404ec96f  BAC3B1A5 branch2   content storymission:404ec96f air_truck "Power Play" tok*=f2cdcab5 tok1=bb0b16e7 tok2=66b3b70d | option1->0D43B884,B0BDED99 ; option2->0D43B884 B:B0BDED99
storymission     ant_chase        ae78970f  DDE63EAE branch2   content storymission:ae78970f ant_chase "Dubious Provenance" tok*=2ce32795 | option1->12851D90,9A49C7A1 ; option2->9A49C7A1,47441767
storymission     ant_give         490f4e0d  79A9F8C7 wait1     content storymission:490f4e0d ant_give "Dubious Provenance" req=09f37278 tok*=ca077eeb | completed->8B377EE4
storymission     ant_srch         f17f1279  18F3B1E4 branch2   content storymission:f17f1279 ant_srch "Dubious Provenance" tok*=b20fea48 | option1->D468D394,B12C1228 ; option2->D468D394,E823D4F8
storymission     ban_carte        b9f57af0  685239C0 branch3   content storymission:b9f57af0 ban_carte "The Missing Link" tok*=15f85a70 | option3->09D8D94A B:5CAB8A27 ; option1->09D8D94A,8A33636B B:5CAB8A27 ; option2->09D8D94A B:5CAB8A27
storymission     ban_explo        ee41dcf6  8E675A9F branch3   content storymission:ee41dcf6 ban_explo "Company Property" tok*=e5f444f0 | option3->E5DF069E ; option1->E5DF069E ; option2->E5DF069E
storymission     ban_final        e9816d77  B90DD244 branch5   content storymission:e9816d77 ban_final "The Cartel Heist" tok*=bd58c8d0 tok1=b2971243 tok2=5282babe tok3=11e00279 tok4=9f19a1c4 tok5=226780d8 | option3->F161316E,AD901B2A ; option4->F161316E,AD901B2A ; option1->D170DBEE,AD901B2A ; option2->F161316E,AD901B2A ; option5->F161316E,AD901B2A
storymission     ban_pkbmb        6bf5fc36  85EB6AB9 wait1     content storymission:6bf5fc36 ban_pkbmb "Hidden Charges" flag51=1 req=4a0e2ce8 tok*=ba9aa0e2 | completed->4B5C27C1 B:94B33251,3B7FE2FF,DD88CB5F,02319F4A
storymission     ban_rescu        5288aa0f  FA81A355 wait1     content storymission:5288aa0f ban_rescu "Security Expert" tok*=14d86442 | completed->6F2536D3,29619D34,C3451075,2BFBF514,DDB85A7F,035891DF,B6001F6E,624DCB01 B:FDABB8CA
storymission     ban_safe         2b2ca2c9  8A7DD197 branch2   content storymission:2b2ca2c9 ban_safe "Safe Word" flag51=1 tok*=99b80d1e tok1=f0fb52c5 | option1->23B8D99F,2B43009B ; option2->23B8D99F,5CB94574
storymission     ban_setup        1fb50a82  C7C740D8 wait1     content storymission:1fb50a82 ban_setup "Sinfrontera National Bank" flag51=1 tok*=3d382b4f | completed->04F8666E,FDABB8CA,AC9D799E,68E72B71,FA81A355,27B3EA00,7905F0BC B:7D263498,E1B1642F,0724307A
storymission     bil_boss         74367573  12D68F90 wait1     content storymission:74367573 bil_boss "Taking Liberties" flag51=1 tok*=7b741bbb | completed->574978E3,754ACE8F
storymission     bil_confr        34a82283  D56CD134 wait1     content storymission:34a82283 bil_confr "Starting From Zero" tok*=69a0a34b | completed->3F93FAFB,C81BDC10,7542F644,0EAC9E52,AE4BC24D,C2C72DE4,755140F7,6580CEC0 B:4CE03B7A
storymission     bil_fun          a4f1724d  CD5BE500 wait1     content storymission:a4f1724d bil_fun "Day Release" tok*=bdcf1f58 | completed->2D8B2E5F B:CBDF322A
storymission     bil_house        1a05c1ab  9FD70CAD branch2   content storymission:1a05c1ab bil_house "Home Sweet Home" tok*=fa118c2a | option1->8C85F8FB,AC8CA80C ; option2->AC924830,3D9FC276
storymission     bil_law          b55619a6  A03CAEC5 wait1     content storymission:b55619a6 bil_law "Honest Abe" flag51=1 tok*=887afa04 | completed->A42DE3A4,5CEF4EF5,4FE5D8EF,13C3F7D1,8E3022F9,EBB50ED6,E922E5B9,62D97A37,9074300A B:2DCB1ED1,592610E1,9792D13D
storymission     bil_preci        7acf21d1  F729F426 branch2   content storymission:7acf21d1 bil_preci "Protective Custody" flag51=1 tok*=8de80995 | option1->79791CD0,59E7B22C,65B92D7F B:94173328 ; option2->35697AD2,59E7B22C,3954E4C0 B:94173328
storymission     bil_preg         dd0de1f0  D737BF42 branch2   content storymission:dd0de1f0 bil_preg "VC Baby" flag51=1 tok*=7638bfcb | option1->B0CEF5E7,D497CB39,6D3AB11D ; option2->B0CEF5E7,787EF8F4 B:6D3AB11D
storymission     bil_red          5c5386eb  6E99A861 wait1     content storymission:5c5386eb bil_red "Caught Slipping" tok*=c6c87a5e | completed->7049EC44 B:6EFF6D9F,3FDC4F42,E0674FAA,779D4D7E
storymission     bil_wheel        f59bc26a  553AED00 wait1     content storymission:f59bc26a bil_wheel "Discharge Time" tok*=dfe68ce1 | completed->0FE54419,42E63528,E55719E7,17089703 B:903530AD,95775FFF
storymission     clb_deal         d1e3e73e  B2150F00 branch3   content storymission:d1e3e73e clb_deal "Dealer's Choice" tok*=ad3e3f7c tok1=8b8fda4d tok2=ab056270 tok3=e7c4f3ad | option3->E7777C1B ; option1->60082CA5 ; option2->2DE0F68B
storymission     clb_evi          71431e6f  E6700EEA wait1     content storymission:71431e6f clb_evi "Fresh Evidence" tok*=6f4e9948 | completed->33DF7AC2,0D0D5DC2,6DC87353,6B9F13DE,4D0E76D3,14693C4C,4DCEFEC7,3485FAE2,EABA00BB,A4142EF1 B:30349E3E,44B726FE,D67E211C
storymission     clb_heli         b8033a30  D897FCC6 wait1     content storymission:b8033a30 clb_heli "Photo/Shoot" tok*=9f903fc2 | completed->3BE87689,96116D70,26C8238C,6A0D088E,EFBEF497,DFCE9CA5,AE756398,FF21BBB4 B:593E7A2B,E0220C48,D57915D2,D4E2B240
storymission     clb_meet         44457a80  ED45730F wait1     content storymission:44457a80 clb_meet "Welcome to Vice City" tok*=a78e2e2a | completed->269B5509,3CF1259C,FB455357,05D83608,A3AAEF27,99FB6E39,6C56188C,6E9EC151,71272645,B46AE94D,123F497D,105C5730
storymission     clb_party        125aa80e  E187592C branch3   content storymission:125aa80e clb_party "Headliners" tok*=bb3263c7 | option3->4DEF4C62 ; option1->09337CEC ; option2->3BF2A8FA
storymission     clb_promo        d39f75a7  C4006BED branch2   content storymission:d39f75a7 clb_promo "Watch It" tok*=7e743053 | option1->5BAF6362 ; option2->ACBFF8E6
storymission     clb_scuff        ff79e6ec  180036EA wait1     content storymission:ff79e6ec clb_scuff "Top Billing" flag51=1 tok*=6f27c82a | completed->65770B73,4E63FC9A,98D9713C,352803BF,B053F276,70002329,6C11473E,94272E45,D415B608,18237A57,9516ADDB,6D89B6C0,A5DFD612,B8126502,2C871795,750CBC2E,942228E4,1BAABE5C,8D420B3A,CFCC1044,E371903A,E94392AB B:5D4A2A21,87E549D5,381EC954,6E7D9B49
storymission     clb_steal        73bfc775  3CF5D21B branch2   content storymission:73bfc775 clb_steal "Ride or Die" tok*=77cb958c | option1->7487E901 B:5FF04E83 ; option2->7487E901 B:5FF04E83
storymission     clb_tower        ef2899ea  AAAC9F8A branch2   content storymission:ef2899ea clb_tower "Bricked Up" tok*=f435c853 | option1->F022E705 ; option2->17F7DB7C
storymission     clb_video        b5c5cbea  1541778F wait1     content storymission:b5c5cbea clb_video "Cooties" tok*=6680498e | completed->176E59A4,7965E8AE,4ADF5D47,028D6F5B,2ED56920,2E76D29D,DF8E0D80,EBAB08F5,BC550936 B:56D5B545,9D290300,880B7595,F1DD35A5,DDE832EA
storymission     coa_dog          58ca4532  531D79BB wait1     content storymission:58ca4532 coa_dog "Doggie Bag" flag51=1 tok*=658279ec | completed->AD000308,64EE0031
storymission     coa_helis        5f04e6e1  5D9F71F5 wait1     content storymission:5f04e6e1 coa_helis "Bird in the Hand" flag51=1 tok*=e6176ba5 | completed->2E7E18C6,E31CA708,9FCDCF58,DC76DD87,F4635068,CEFCEBEF,39A281B0,DF8B4564,FA461F9E,6421E9A9,85550139
storymission     coa_raid         3e56d9e3  807C964B wait1     content storymission:3e56d9e3 coa_raid "Operation Savage Glory" flag51=1 tok*=0c5a17bb | completed->AD348D02,2B141B9C,CC9DE064,27D5DED8,E5EF033D,3D8E89AD,3A5F0B2A,549A560F,6A660503,7CCF3A78,71DED6A1,1D7BA5B7,3A845545,BC0873ED,BCE009E0,511A116B,57DD47BE,F91B83BB,639C2476,26254F12,8FCE606A,1ECE8589,24B4E79B,EADEABA6,CD193692,E3335C67,2E4BFC20,698A9A41 B:07483957,74B2865E,3AFC4070
storymission     coa_ship         050f6e37  2D95FB88 wait1     content storymission:050f6e37 coa_ship "Operation Savage Glory" flag51=1 tok*=1a241c70 | completed->807C964B
storymission     com_sfh_mvfn     2f494854  2BDCBCCF wait1     content storymission:2f494854 com_sfh_mvfn "Feng Shui" tok*=d93496ca | completed->15AD66E4,12B5BB4D,72FA6378,3EB0EB76,27AB68B9,B7BC462F B:B873EA13,F19FE0A2,777077F2,D6A4A86F,04AE7365,BCE6B20B,C71475B4
storymission     ho_par_frint     2c9251ad  A0E1218E wait1     content storymission:2c9251ad ho_par_frint "Coffee Break" tok*=b9864f97 | completed->18805ED4,A705A5FD,E6273AFF,6C6FB9BB B:2D4253C1,7ADAAECB
storymission     ho_par_keyco     420623af  25012A4D wait1     content storymission:420623af ho_par_keyco "Recalibration" req=15546557 tok*=242ced76 | completed->AC93CBD5,615404AE,806C6AEB B:AC7679C0,1C7CAC89,BAE892FD,B05CE12F
storymission     int_air          30f17e42  8A13EAEB branch2   content storymission:30f17e42 int_air "Swamped" tok*=5f86dcdf | option1->8354DB84 ; option2->0540E582
storymission     int_bank         07560abe  286E9662 wait1     content storymission:07560abe int_bank "Buck Me" tok*=a33185e6 | completed->2BD85D2A,5A89F908,9218C062,44D8E428,1567A6A8,973C42E5,270F9A9B,72E0E9BE,85B358C1,796DDDEC,6CF973D4,091306E0,91A06FF8,170ADE40,A331289D B:C65226F6,361322C2,2979EA22,0C117FE7,F62C7ED0,371EC5A8,7D86F455,7A1F97AF,48120342,5F575E43
storymission     int_chase        03da4607  8584206E branch2   content storymission:03da4607 int_chase "Gone Fishing" tok*=d5ca3351 | option1->B9FBF8F1 ; option2->EE93853D
storymission     int_cred         98c85f2a  5C26B547 wait1     content storymission:98c85f2a int_cred "Prologue" | completed->92396B93
storymission     int_plnsh        fe5bfe97  EA7EAE22 branch2   content storymission:fe5bfe97 int_plnsh "Clear Skies" tok*=17ea551d | option1->9519A623,9E16F860 ; option2->9519A623
storymission     int_prolo        62131f35  92396B93 wait1     content storymission:62131f35 int_prolo "Prologue" tok*=5e9c6225 | completed->5D1D08E1,5E6B8BCA,65BCF702
storymission     mny_car          641c4974  5B2FAC83 branch2   content storymission:641c4974 mny_car "Company Cars" flag51=1 tok*=f6318cec | option1->7F7CC809 ; option2->1B1C0462
storymission     mny_escrt        87ea06e1  F6CC073B wait1     content storymission:87ea06e1 mny_escrt "Adventures in Babysitting" tok*=359f2348 | completed->8CDE37FB,AF89209B,E083E830,16A55564,3414204F,44E8A45C,A3311AC6,40C397A4,C7AE8344,3149230C,B2129A28,DB676926,19EDDFDB
storymission     mny_hotel        2625203a  14145070 wait1     content storymission:2625203a mny_hotel "Ocean Beach" tok*=8f7df0dd | completed->13A716DD
storymission     mny_kidnp        766ee092  53771CA4 wait1     content storymission:766ee092 mny_kidnp "Child's Play" tok*=a4a6b781 | completed->7783F363 B:157B9595
storymission     mny_kidnp        766ee092  7D77DE74 wait1     content storymission:766ee092 mny_kidnp "Child's Play" tok*=a4a6b781 | completed->7783F363 B:BF2DAA4A,21770BBD,6F6B1A5D,157B9595,782A5EF9
storymission     mny_party        f8869e20  A898E844 wait1     content storymission:f8869e20 mny_party "Party Hard" tok*=a4529593 | completed->16D9E076,35701ACA,23579212,D0B67AFB,EF69DE44,242015D2,D0AC8952,730A48CD,0FEFCD69,BBE33AFD,EDB68854,3265D8E5,D0742E82,7E26093F,7800519B,929DAF68,169CEAF1,518DFA76,4FFBAD1E,BFC115CE,37C9E6F5 B:3E8295A1
storymission     mtl_ambul        43449fd5  4D0DD718 branch2   content storymission:43449fd5 mtl_ambul "Ambulance Chaser" tok*=4955d40c | option1->1E74554C,10CF19EE B:E697BF60 ; option2->791DE719,003B6974,8F3D9C4E B:E53A03BC,E697BF60
storymission     mtl_cont         f7fabd00  AF9FDBBE branch3   content storymission:f7fabd00 mtl_cont "Afternoon Delight" tok*=08f551a3 | option1->EF150D63,19CF1F81,362F8A18 ; option2->EF150D63,1F31CE2D,362F8A18
storymission     mtl_drive        80c53aad  33EE17F7 wait1     content storymission:80c53aad mtl_drive "Girls' Trip" flag51=1 tok*=543e347c | completed->D52ECE58,1D27AAA3,35717F00,B54EA586,121F39DD,1D2426B7,847CECF3,C902BF63,DFFA4967,77DA6D0E,6B49919E,B06D17D4,53D88F2E,F18B40B3,AF37C265,17C9784A,0A545C1D,0C4F16B8,C88B9392,970E7956 B:C4F9FCCC,73AB82F2,E09C3968,9CBFE46A,D1BE2605,8E3E7AE6
storymission     mtl_mont         9b42c930  2C0933CE branch3   content storymission:9b42c930 mtl_mont "Breakfast Run" tok*=fe86c6b5 | option3->C2503828 ; option1->602EDF45,C1D91E9C ; option2->C26C1434,DBF4DECB
storymission     mtl_mud          03cdad54  CDCA69F0 branch2   content storymission:03cdad54 mtl_mud "Thrillbillies" tok*=412d4a54 | option1->6C060DCB,8E8F5728 ; option2->2B1B62EB,8E8F5728
storymission     mtl_pain         91e56ead  2485051D wait1     content storymission:91e56ead mtl_pain "Slam Dunk" tok*=e5acee13 | completed->294E480F,84AB19DF,CF0CDBDB,3892588C,89DEBC18,80D21A66,74D416E5,AAB6502B,7BAD1359,2AEB1304 B:B2C70ABE,F7E2913E,3F956FF7,F94399E3
storymission     mtl_wake         3c9b93b4  A03CE927 wait1     content storymission:3c9b93b4 mtl_wake "What's in the Bag?" tok*=c69b1aa7 | completed->AC2FABD0,C429A40C,1FCE2916,A8697186,0C30054B,558C532A,1A3C626E,8C799FCE,41EDC95E,8EB6794A,49AB5B9A,2A9676EB,1A868EC5,88B17847,BD60820B,1905D1A5,1C2B181D,E781F55B,EBE4ACC1,270962AB,4AE8A30B,A194D149,41A5F7B5,295C6E32,ED6EE8D3,CA3F57F9,502D0E0D
storymission     rob_bank         75c603d9  85AD5E13 branch3   content storymission:75c603d9 rob_bank "Credit Check" tok*=91b32020 | option3->0C06E985,61357171 ; option1->A3DD28D0,9B274562 ; option2->DE68824C,80E62908
storymission     rob_death        10a6af1b  905FCFFC wait1     content storymission:10a6af1b rob_death "Sunset" flag51=1 tok*=f200b035 | completed->D9AA693E,0FEEF0F1,BC78CB94,8FE75B55,EB461CA7,26775174,E154291A,019ED14D,22AC1D3B,38931CD6,0901559B,2BADABF7,CDEB4705 B:5D65C0AE,C52FC934,8902249C,7B7284DC,2DA69E7B,70A9F083
storymission     rob_drive        e0b68a56  10BB0C98 wait1     content storymission:e0b68a56 rob_drive "First Impressions" tok*=822b884a | completed->E57457D5,C772C804,24BB9796,2007EB57,E6A5DE94,EC20978A,BBC04C28,831C1743,B772DCFC,C1B050F5,C7B44BF5,8B9F72C9,D6393D7E,A671753D,44766797,B093FCCD,6D7113E9,B965DA86,66F23815 B:7644E821,533A6BA7,FEA50946
storymission     rob_veh          b68ccbec  2AEA11A4 wait1     content storymission:b68ccbec rob_veh "Meet the Heders" flag51=1 tok*=a8d3757d | completed->0B0CAC64,6123D74A,B959667A,65992E3F,2DE987FB,97DD1C31,7B73911C,9C798098,20A9CB6F,9BF9DF9A,E58A7F05,6BD51A81,89939FB9 B:CE7CA3AE,5A915670,00E10433
storymission     sfh_taxi         0044803f  F43E37C2 wait1     content storymission:0044803f sfh_taxi "Another Life" flag51=1 tok*=623a5515 | completed->B030D528,4E7C4955,E039810C,A4B7A2A1,47276397,D1902E49,F711FD7A,29844381,AFF80203
```

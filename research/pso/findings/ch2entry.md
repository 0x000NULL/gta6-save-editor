# ch2entry: what the first chapter-2 mission (mtl_wake) needs from the save, and the save delta from Lab Fees

Status 2026-12-03: confirmed in the game (FLOW.md 'Live tests 2026-12-02', final run): the chapter-2 autosave lost
FlowChapter1 01612dbb and gained FlowChapter2 63f7f2eb, and passing mtl_wake added the backfill ids of section 2.3
(the game's own e48c934a eab842ac 0094c57a among them). The live run delivered Route P's 17 results with 'flow pass';
Route J was never run. Section 4's story % guess holds (0.99 per type-1 record, savetruth.md 8); the +0x154 index is
still not computable from the 132 ids, but 13 values read from game saves are in savetruth.md 8. SP (the research
scratch folder) is now H:/GTA6/research-scratch.

Offline only (exe, script programs, extracted data, dumped saves). Nothing was run in the game. 2026-12-02, build 1.0.2.1.
SP = scratch folder, R = REPO/research/pso, W = SP/wf1/ch2entry. Program listings in SP/wf1/scripts/*.asm (17ca1d94 =
gamemodes, 0e8e47d1 = gamemodes.story000, b63fe7d7 = mission framework), W/motelwakeup.asm (new, `dumpall.py 2ac6bea2`).

## 0. Results

1. **The completion writer is found** (was open in mission.md / exe.md / jump.md). Completion entries are added by
   17ca1d94 `T1067.v15` (f_41f6b) and `T1067.v16` (f_4202f) into the completion store 17ca1d94 `T5558` (interface
   08d17348 `T6285`, elements 48391b87 `T811` = the ScriptGameCompletion element type of exe.md 4). Only ids accepted by
   gamemodes.story000 `T3985.v5` (f_109e09, 132 ids) are added, with CompletionType 1. Two callers:
   - the real content result: T4883 f_14823c (17ca1d94 0x148312) -> f_299ef -> T5378.s1 -> T1067.v16;
   - **the jump's content ApplyPort**: f_1d5794 (0x1d5815) -> f_124bba (0x124cd4) -> f_2993a -> T5378.s0 -> T1067.v15.
   So the built-in jump DOES write completion ids for the mission content it plays.
2. **The add hook** `T3985.v7` (f_10aa55) runs for every newly added id: `STAT_ID_SET_INT({702d5a0c, 0, 5b5eeffe}, id)`
   unless the stat already holds that id or 9530ab91. So stat 702d5a0c@story000 = the last newly completed id.
   Special cases: when **mtl_wake (3c9b93b4) itself** is added, 9 more ids are force-added (section 2.3).
3. **What mtl_wake reads before gameplay** (section 1): the mission script `motelwakeup` (2ac6bea2) has no completion,
   flag-store, stat, or mission-id-flag read. The only save-backed reads found on its direct call tree are ContentTags tests:
   - token 56bddf05 (framework start, sets mission flag bit 18);
   - **FlowChapter1..5** (01612dbb, 63f7f2eb, 35c1167e, 47b03a5c, 98175b29), tested in that order, the first present wins.
   Also two keys cf9ad7ab / d0ae4e5a through a script proxy whose store was not traced.
   Consequence: a chapter-2 save must drop FlowChapter1 and add FlowChapter2. The real fan-out does both (section 3).
4. **Save delta**, two routes, both reaching A03CE927 (section 4, table). Completions: the same 17 ids in both routes,
   27 entries in all. Stat 702d5a0c = f59bc26a in both. The flow lists differ a lot (active after the route: 218 in common,
   103 only in route P, 423 only in route J).

## 1. mtl_wake: launch, intro, main script, and what they read

- Scripts: only `motelwakeup` (program 2ac6bea2, file 873a45f9de932367, 0x601a bytes, 23 types) carries mission id
  3c9b93b4. Its info function f_15c4 returns: layout 377f7b8e, program 2ac6bea2, first stage c0ace5d8, mission 3c9b93b4,
  +24 95e174b3, +28 3, +32 2, audio d2f350eb. No program has 3c9b93b4 in a 4-cell intro descriptor (missions.tsv), so
  **mtl_wake has no intro script**.
  - Mission class T22 (base b63fe7d7:T151). Stage classes T5, T10, T18, T20.
  - Overrides: v4 f_1a04 (start), v5 f_4ab6, v9 f_1df4, v12 info, v13 f_1563, v14 f_1679, v28, v67, v70, v86.
  - The pass call is f_469c @0x476f: `b63fe7d7:f_20055(this, 0, 0, fd05b310)` (endcalls.txt).
- Launch: 17ca1d94 T1063.v11 (f_1d4110) -> f_17a886 -> natives `_0xE77C20FCE7C8AA9F()` and `_0x03029916C19AE4B1`.
  - Before that it calls `T319.s27` and `_0x21B255C247FD2A6A(entity, any)`.
  - None of these are the state readers listed below. Their semantics were not decoded.
- Natives in motelwakeup (329 call sites, full list: `grep -o "native [^ ]*" W/motelwakeup.asm | sort | uniq -c`):
  - No `_0x9F423A432B425A7F`, `_0xD0D3FDB70A5FEE95`, `_0x85CF5CC01E0013D5` or STAT_* native.
  - None of its callvirts hit T6285 (completion store) or 08d17348 f_46c2cd (flow-flag read). The xrefs callers of
    T6285.s0-s5 are only in 17ca1d94, 0e8e47d1 and c3607fd5.
  - Player-state reads: `_INVENTORY_GET_FULL_INVENTORY_ITEM_DATA`, `GET_PED_AMMO_BY_TYPE` / `SET_PED_AMMO_BY_TYPE`
    (it saves and restores ammo).
  - One write in the content-native block: `_0xFF8B3ED722711A96(bd49aa16, 1)` (f_dc). bd49aa16 is a key in the save
    container `$0x7a47cb05/$0x3000010d` list (value false in Lab Fees). Its meaning was not decoded.
- Direct-call closure (`W/reach.py`, calls only, not callvirts, depth 5, 186 functions) from all motelwakeup functions.
  The only state-read native it reaches is `_0xD0D3FDB70A5FEE95` (ContentTags test):
  - b63fe7d7 `f_17cdd` (framework start, called from T22.v4 f_1a04 @0x1a2b unless this+0 bit 30):
    - @0x17ff1 tests token **56bddf05**. If `(+248).T20138.s14()` or `.s8()` is true, or the token is present, it sets
      mission flag bit 18.
    - @0x17f04 / 0x17f78 reads keys **cf9ad7ab** and **d0ae4e5a** through `(+128) 08d17348:T2422.s29`. The only
      implementer is T2769.v33, which proxies through T26392 (message 2aa2d757), so the store was not traced.
    - When a key reads (true, 1), it touches persistent character player_jason (072b3ff4) or d058819f, then clears the
      key with T2422.s27(key, 0).
  - 08d17348 `f_2b0d6e`, called from b63fe7d7 `f_c48e` @0xc596, which motelwakeup f_138 calls @0x14c:
    - It returns the first present of FlowChapter1 -> 142fa77f, FlowChapter2 -> 629e69cf, FlowChapter3 -> e23f7b21,
      FlowChapter4 -> 9bfaca63, FlowChapter5 -> 83c72575, or 0 if none is present.
    - The result goes to `_0x2383CE86E9D52467`, whose meaning was not decoded.
- In the 11 save dumps (SP/flow/*.json): 56bddf05, cf9ad7ab, d0ae4e5a, the three v13 hashes 99955120 / 036a9e03 /
  de3fce5d (sent to worldevents f_3304) and the v14 hash e8551ac9 appear nowhere. So in a real chapter-1 save they hold
  their default values.
- Not covered: everything reached only through callvirts, beyond the T6285 / f_46c2cd check above (the b63fe7d7 T151 base
  methods called virtually: s12, s13, s14, s20, s66, s70; bab1b2fb; 48391b87 T3111).

**Script-written flags / int keys / tokens that mtl_wake reads:** none of the 13 flags or 6 int keys that Lab Fees wrote
(save.md 13.3) is referenced by motelwakeup or by its direct call tree. The tokens it reads are FlowChapter1..5
(written by the flow; real chapter-2 values: FlowChapter2 present, FlowChapter1 absent) and 56bddf05 (absent in every
dump; no node property in props.json holds it, checked with the fan-out tool's property dump).

## 2. The completion writer (new)

### 2.1 Store
17ca1d94 T5558 (vtable 178527, 178562, 1785bb, 178629, ...) implements 08d17348 T6285:
- s0 f_178527(id, type): `f_557ca5(dict, id)` (get or add the T811 element), `elem.+4 |= type`, then invokes the +8
  delegate;
- s1 f_178562(id, mask): `(elem.+4 & mask) == mask`;
- s2: count of elements with the mask;
- s3: list of the ids with the mask.

### 2.2 Writers
17ca1d94 T1067 (base of 0e8e47d1 T3985 and T6456; interface 17ca1d94 T5378 at vtable 15):
- v15 f_41f6b(record): `if this.s4(record)`: id = record.+16 (the name field of the 24-byte zdatb record
  {GUID, name, kind}), then the same steps as v16;
- v16 f_4202f(id): `if this.s5(id) && !store.s1(id, this.+8)`:
  - if type == 1: `_0x17B3E5EBDB922FB6(... ae6e9c22 ... id ...)`;
  - `store.s0(id, this.+8)`, `this.s7(id)`, `this.+32 = 1`, invoke `+40`.
- f_420f3 is the same body, reached from f_4219b (a 2c-struct event with +4 == 1 and +8 == 7).

Types:
- T3985 is built at 0e8e47d1 0x150baa with +8 = 1 (type 1).
- T6456 is built at 0x150bff with +8 = 2 and text 9f37c0dd "Optional Tasks Completed" (type 2).

### 2.3 T3985 (type 1)
- v4: `s5(record.+16)`.
- v5 f_109e09: membership in 132 ids. Tool: `ch2entry_delta.py <SP> filter` -> W/completion_filter.json.
  - All 10 completions of the Lab Fees save are in it, and so are the 4 other passes' ids.
  - All 23 mission nodes of the chain (with mtl_wake) are in it.
  - The edited Gone Fishing save (62 ids) has 18 ids outside it (edited, or type 2 / another writer).
- v6: returns 100.
- v7 f_10aa55 (hook): sets the stat as above.
  - id 3c9b93b4 (mtl_wake) also does `store.s0(x, 1)` for e48c934a, 2d7d2164 (Lab Fees), 5ae70594 (Unwanted Attention),
    21d03e4f (Hey Arnold!), c8513199 (Pipework), 10be4c94 (Don Gone), 420623af (Recalibration), 0094c57a and eab842ac
    ("Donnie's Drop").
  - id 2625203a / 32367abd (Ocean Beach) adds f17f1279 and conditionally ae78970f, 3ad0562c, c90e04b5
    (Dubious Provenance).
  - ids 96f9a142 / f8fb7acc call `_0x58BECE7D02A750A7`.
  - v11 tests f8fb7acc / 96f9a142.

### 2.4 Callers
- Real result: 17ca1d94 T4883 f_14823c, the last call at 0x148312: `f_299ef(this.+72, guid)` ->
  `T13046.s0(guid)` -> record -> each listener `T5378.s1(record.+16)`.
- Jump ApplyPort: f_1d5794 @0x1d5815 -> f_124bba (async):
  - `T13046.s1(guid)` -> record;
  - `f_2993a(+72, record)` -> each listener T5378.s0(record);
  - `_0xF7049FB4CE6EA969(name, 7)`, `_0xB3482A05B38622A2(name)`, then after an await `_0xD247C0815238CA93(name, 1, 0)`.
  - jump.md 5 had the natives; the listener -> completion link is new.

### 2.5 `_0xF7049FB4CE6EA969(id, n)` (x86)
- Handler 0x3CD8A00 -> 0x3CDC790: n 0..6 go to per-flag setters; n >= 7 goes to 0x2F6BD70.
- 0x2F6BD70: find id in map [0x9E25070] / [0x9E25078] (the map `_0x9F423A432B425A7F` reads, exe.md 3) -> 0x165EF50 ->
  0x165EFD0 sets bit n of the dword array at record+0x10, with change notifications.
- For n == 7 and the bit still clear, 0x165EFA0 first raises an event (0x2EFF090).
- So `(name, 7)` sets 0x80. That is the "passed" bit seen in Discovery FlagState on every pass (save.md 13.5 / 14.1).
- Identifying this map with the Discovery save block is INFERENCE: same key (name hash), same bit; the serialiser was not
  traced.

## 3. Chapter 1 -> 2 fan-out (553AED00 completed)

Tools: `ch2entry_delta.py <SP> fanout` (W/fanout.txt) and W/props_fanout.py (W/fanout_props.txt).

553AED00 completed:
- list A: 0FE54419 (a46faa0e, no components = pass-through), 42E63528 (d65a6753, threshold 1), E55719E7 (86ea4bc7,
  buildings [12662]), 17089703 (a46faa0e);
- list B: 903530AD, 95775FFF (40836152).

0FE54419 continue -> 59 list-A targets. With their property effects:

| target | type | effect |
|---|---|---|
| 5976C7C5 | fea4e5f0 | token + **b09393b7 = FlowChapter1Complete** |
| 14E8343C, 5FAD5E83 | fea4e5f0 | tokens + cea793f5, + d1181256 (names unknown) |
| 4AEDFD61 | dd87b432 | holder starts, token + **63f7f2eb = FlowChapter2** |
| E3445B35 | dd87b432 | holder starts, token + f5ed0a5f |
| 20 x 0a09362e | "game shape" | c5795549 = one hash each (W/fanout_props.txt) |
| 47E731CE | 07228b6b | 7bcb9f09 = 4fdf20e8 "Jason's Keys House", character player_jason |
| C861C1ED, D2536149, 74548CA4 | 2b21ea5e | radio stations (22f807b6: c93a6878 "V-Rock", ca57d81c, 9b76ac83) |
| 7D7374DF | cb534cdb | text message 134946dd ("Ey hope u good man. Heard about what went down from Cal...") |
| 6 x 17ccc125, 5 x b4be0e40, 2 x 9c1df6dd, 2 x 3b9bf9ea (script keys dc4fe951, 105edfc1), 8b172459 x2, d711b90e, 3e72c8b8, cb860fb0, 835d31c9, dd9259e4, fd6790df, 96a83813, 632cc237, 42f78b3d, 01711081, 86ea4bc7 89A4C2F0, 1868b8dd 165A41BC | | not decoded here |

17089703 continue: list B = 8659041E (dd87b432, token **01612dbb = FlowChapter1**) and FD99277F (dd87b432, token b580be59).
Both are active in the Lab Fees save and both tokens are in it. Ending a dd87b432 removes its token (one observed case,
save.md 13.3: 81D817B1 / 0c6c428e), so the fan-out gives **-01612dbb, -b580be59**.

## 4. Save delta from 97d0c460 (Lab Fees): Route J (built-in jump) and Route P (play the 17)

`cd <SP>; python -I <R>/ch2entry_delta.py <SP> routes` (about 2 min) -> W/routes.json, W/routes.log.
- Route J = `jump_plan.Jump.run([A03CE927], 30)`. It starts from the ROOT, not from the save: the job has its own
  dictionaries.
- Route P = `mapdata_deps.cmd_sim` (17 chain results, every gate opens). Its final state was captured with a profiler
  hook; mapdata_deps itself was not changed.

| field | Route J (jump) | Route P (play the 17) | derivable |
|---|---|---|---|
| A03CE927 in progress | yes (count 1) | yes | yes |
| ScriptFlow in progress | +471 / -69 (+78 23bc0e20 activity gates, +53 587765de, +69 a46faa0e ...) | +201 / -119 | J: yes (jump_plan model); P: yes, given the "world cooperates" assumption (mapdata.md 6) |
| ScriptFlow finished | +496; 13 entries of the save are NOT in the job's set (13153CBB, 226D81E4, 29F527AD, 37B4413B, 4B9E365A, 6154332B, 8296E0A4, 97EBDC2C, 986F62AD, B6B614B8, C4BB8543, D3EA08DD, E417FFE4) | +687, none dropped | J: whether the game replaces or merges the finished list is NOT checked; P: yes |
| ScriptGameCompletion type 1 | +17, the same 17 as P (ApplyPort -> f_124bba -> T1067.v15, section 2.4). Already-completed nodes played again (Prologue x2, Gone Fishing, Gear Up, Lab Fees, Just a Scratch) are skipped by the s1 test | +17 (T4883 f_14823c -> T1067.v16) | yes: name hash of the zdatb record of each played content node, filtered by the 132 ids, list sorted by signed id |
| completion ids added (game order) | 5ae70594 c8513199 21d03e4f 617a1865 2f494854 e5a812fe 07560abe 3aa96629 fe5bfe97 69342474 a4f1724d 30f17e42 10be4c94 420623af bbbbebf6 1a05c1ab f59bc26a | same | yes. Variant choice: e5a812fe (Coming Home 82F71C77) and bbbbebf6 (Tourist Trap C86B8CD3); the other variants would give 7e930962 / c943252b |
| completion list after (27, sorted by signed id) | 87ea06e1 98c85f2a a4f1724d bbbbebf6 c8513199 d244cb70 e5a812fe f59bc26a f8869e20 fe5bfe97 03da4607 07560abe 10be4c94 1a05c1ab 21d03e4f 2625203a 2d7d2164 2f494854 30f17e42 3aa96629 420623af 5ae70594 5cb7db5c 617a1865 62131f35 69342474 766ee092 | same | yes |
| Stats_2 702d5a0c@story000 | f59bc26a (Discharge Time) | f59bc26a | yes (hook f_10aa55; order of adds = play order) |
| Discovery FlagState[name] | OR 0x80 for every content played (`_0xF7049FB4CE6EA969(name, 7)`), not filtered | OR 0x80 per pass (save.md, 4 of 4); writer on the real path NOT traced | J: yes if the map is the Discovery block (inference); P: by rule |
| Discovery 0x40 offer / DiscoveryOrder | - | - | no (save.md 14.2) |
| ContentTags | +17 result tokens only (17ea551d 207ca153 242ced76 292a4d8a 541ffca3 5f86dcdf 7d9e5e2f 89f544f8 8c5f9fc8 8eea5213 9086d055 a33185e6 bdcf1f58 d93496ca dfe68ce1 f09324e6 fa118c2a). ApplyPort of fea4e5f0 / dd87b432 is not decoded, so FlowChapter1Complete / FlowChapter2 and the other node tokens are UNKNOWN on this route | +102 (result tokens + fea4e5f0 + dd87b432 starts), among them b09393b7, 63f7f2eb, f5ed0a5f, cea793f5, d1181256. The sim does not remove tokens: add -01612dbb and -b580be59 by hand (section 3) | P: yes (graph), except script-written tokens; J: result tokens only |
| ScriptContentPersistent flags / ints | not written by any decoded path | 17 missions' script-written flags and ints: unknown (save.md 13.3: 12 of 13 flags had no graph writer) | no; mtl_wake does not read them (section 1) |
| content GUID set $0x93206268 | 53 587765de nodes end in the jump's active set; whether their Execute runs (GUID added) after the jump is not known | not produced (structure_sim does not log the 587765de it runs) | open |
| header +0x154 | idx = index of f59bc26a in the runtime table at [[0x7BDBFF0]+0x20], plus two percentages (exe.md 4) | same | no. Neither the sorted nor the signed order of the 132 ids reproduces the known indices 5 / 0x77 / 0x79 / 2 |
| header +0x158, d3526971 story % | +0.99 per pass is the observed step (save.md); 17 x 0.99 is a GUESS | same | no |
| stat 88b7a27f@S, 6c7628d0@S | per pass: 0 -> 1, mission time | same | first: yes (S = C for missions); second: no |

## 5. Dead ends / limits

- Hash names: only FlowChapter1 / FlowChapter2 / FlowChapter1Complete were matched by joaat guesses. 56bddf05, cf9ad7ab,
  d0ae4e5a, cea793f5, d1181256, f5ed0a5f, b580be59 and bd49aa16 are unnamed.
- Route J tokens: only the content result tokens are certain. Route P: script-written tokens and flags of the 17 missions
  are not derivable.
- The direct-call closure does not follow callvirts or delegates. A save read hidden behind an interface call in the
  framework would be missed. The completion store and the flow-flag read were checked separately through xrefs.

## 6. Files

- `R/ch2entry_delta.py` (new): filter / fanout / routes / selftest.
- W/motelwakeup.asm, W/b63_f17cdd.asm, W/f_109e09.asm (listings);
- W/reach.py (direct-call closure; run from SP/re-vm);
- W/props_fanout.py;
- W/completion_filter.json, W/fanout.txt, W/fanout_props.txt, W/routes.json, W/routes.log.

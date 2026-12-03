# save: what a mission pass writes, and how ScriptFlow maps to runtime state

Status 2026-12-03: sections 13-15 stand; the game's own saves of 2026-12-02 (savetruth.md) and the load tests of
offline-built saves (FLOW.md 'Offline skip, the editor and its load tests') confirmed the model. Answered since
(section 16): nodes written into a save set themselves up on load (built saves loaded and resumed, savetruth.md 5);
the header word +0x154 and the story % (0.99 per type-1 record, capped at 100) are in savetruth.md 8. The maintained
writer is `write()` in REPO/storyskip.js; save_apply.py is the prototype. `<SP>` (the research scratch folder) is now
H:/GTA6/research-scratch.

Status 2026-12-02: sections 1-12 are the first pass's notes (re-checked where a claim depends on them);
sections 13-16 are the finished part: new facts, the field list of a pass (14), the prototype `save_apply.py`
and its test (15), open points (16).

Study `save`, 2026-12-01, offline only (no game launch). Everything here was checked against the dumps, the
script listings (`<SP>/re-vm/big.asm` = program 08d17348, `flow.asm` = 17ca1d94) or the extracted archives; what
is inference is marked GUESS. `<SP>` = the research scratch folder, `<R>` = `research/pso` in this repo.

Files written
- `<R>/save_passdelta.md`: per transition, every changed field class of the 82 blocks, tagged PASS / FLOW / ROAM.
- `<R>/save_diff.py`: aligned diff of two story dumps (keys, parallel arrays, stats names). `--selftest`.
- `<R>/save_passdelta.py` + `<R>/save_transitions.tsv`: generator of the tables in `save_passdelta.md`.
- `<R>/save_flow.py`: ScriptFlow reader and the checks below (`lists`, `delta`, `finished`, `indeg`, `guids`, `content`).
- `<R>/save_guidtab.py`: content table (GUID, content id, type) out of `2df2f9204443fc32.zdatb`.
- `<R>/save_recipe_test.py`: the skipped-mission recipe scored on paper against a real pass.
- `<R>/save_apply.py` (2026-12-02): the prototype of section 15; `<R>/save_owners.py`, `<R>/save_guidcheck.py`: checks of
  section 13; `<SP>/wf1/save/v2/`: their scratch copies and `test.txt`.
- `<SP>/wf1/save/`: dumps of 11 more backed-up saves (`dumps/`), leaf-level diffs (`d-*.txt`), `guidtab.json`,
  exploratory scripts (`saves.py` registry, `flowx.py`, `flowdelta.py`, `wave.py`, `xref.py`, `stats_tab.py`).

Commands below are run from `<SP>` (so `a47.json`, `flow/`, `cur.json` resolve), with `F=<R>/save_flow.py`.

## 1. Material

Besides the ten dumps of `<SP>/flow/index.txt` there are game-written saves in `H:/GTA6/save-backups` that were not
dumped before; I dumped them (read only) with `names/dumpstory.js` into `<SP>/wf1/save/dumps/`: `ch1-v2`, `ow-v3`,
`gf-s0` (the unedited Gone Fishing), `v41`, `lf-v93`, `stop-v101`, `agp-v14`, `at-v9`, `bft-v21`, `bft-s0`, `hid-s0`.
The table of saves is at the top of `save_passdelta.md`. Three points that change how the old dumps must be read:

- `flow/6b214962` ("Gone Fishing") is the EDITED copy (59 completions added, cash, collectibles). The clean one is
  `dumps/gf-s0.json` (= `<SP>/story-gf.json`).
- `flow/674e3004` ("Forward test") is an edited game save; Gear Up / Just a Scratch / Lab Fees descend from it, so
  they all carry the 4 edited completions mny_escrt, mny_party, mny_hotel, mny_kidnp.
- The four "Skip test" dumps are transplants (prologue blocks + Gone Fishing flow blocks), not game saves.
- `<SP>/cur.json` = `bft-v21` (before the first live test); `agp-v14` is the autosave after `flow post 0x9A9828EC
  0x362E5B2F` and `flow post 0x941FF956 0xBC3BAA01` (`<SP>/post-log.txt` line 25) on that edited line.

## 2. The ScriptFlow block, field by field

Schema (`editor-schema.json`, struct e85bf3d8 / b1c573d9) and the script class that fills it: 17ca1d94:T3869, the
implementation of IFlowState (08d17348:T15219). Vtable index = interface slot + 5.

| save field | struct | T3869 field | written by | read by |
|---|---|---|---|---|
| `$0x34a340f1` {Version 4099, Id 5b5eeffe, Name, IsRunning, #35500787, #0b7eba0f} | 20 B | +8 | v29 (rewrite all) | getters v5-v14 |
| `$0xaabfe8db` [] {Id i32, ActivationCount i16, `$0x7c27f103` i16} | 8 B | +32 | v23 (s18) | v18 (s13) |
| `$0xe528edb8` [] {Id} | 4 B | +40 | v24 (s19) | v19 (s14) |
| `$0xab5cbcd4` [] {#a809de4f, TriggeredResult, LastActivationIndex} | 12 B | +48 | v27 (s22) | v20 |
| `$0x7abacb52` [] {#a809de4f, TriggeredResult, #58b8514d, #4c968e5e} | 16 B | +56 | v28 (s23) | v21 |
| `$0x93206268` [] {ContentId GUID} | 16 B | +64 | v30 (s25) add, v31 (s26) remove | v22 (s17) contains |
| `$0xd0b8cea6` [] {ContentId} (outer struct) | 16 B | ? | never non-empty in 21 saves | |

`$0xab5cbcd4` and `$0x7abacb52` hold one all-zero entry in every save: not used up to Lab Fees.

Store methods, from `flow.asm` (line numbers of the `=== f_...` headers):
- `f_ffd1f` T3869.v23 (line 343087), "save node": builds {Id = ActiveNode.desc.id, i16 = ActiveNode+12, i16 =
  ActiveNode+20} and inserts it in the sorted in-progress list (08d17348:f_601c9a).
- `f_ffd60` v24 (343111), "node finished": removes the id from the in-progress list, adds it to the finished list.
- `f_ffe7d` v25 (343219) and `f_ffdff` v26 (343170): remove from the in-progress list only.
- `f_ffa04` v18 (342831), load: for each saved entry, GetNode(Id); if the node exists, ActiveNode(desc, max =
  definition.s6(id), count, mask, 0, 0, 1) via 08d17348:f_582be0. The last argument sets ActiveNode flag bit 3
  (value 8). So a node restored from a save differs from a freshly activated one (f_31cb0c passes 0, 0, 0) by
  that flag. What each node behaviour does differently for a restored node was NOT traced.
- commit: 08d17348:f_38b1ae (T17881, big.asm line 1274293) calls s18 for the tick's activated and updated nodes, s19
  for finished ids, s21 for removed ids, s20 for exited nodes, s22 / s23 for the two small lists.

## 3. `$0x7c27f103` is the fired-port mask

It is ActiveNode+20 (u16), not the flag word at +16 (NOTES.md had both; the store writes +20, see f_ffd1f).
Bits are assigned by 08d17348:f_38bb2b (big.asm line 1275155), a switch on the port hash:

| bit | port | bit | port |
|---|---|---|---|
| 0x0001 | read 44db7dcc | 0x0080 | activated 84b14d71 |
| 0x0002 | option4 46dd3f46 | 0x0100 | fail 894a7a12 |
| 0x0004 | received aa19692e | 0x0200 | option1 bc3baa01 |
| 0x0008 | unlocked 19759604 | 0x0400 | option2 ce764e76 |
| 0x0010 | continue 304d4edd | 0x0800 | pass e1c0e231 |
| 0x0020 | option3 35749c75 | 0x1000 | option5 f9c1a50c |
| 0x0040 | completed 362e5b2f | | |

The event handler f_7b7d8d ORs the bit in when a still-active node fires a port (`7b83c3 call f_38bb2b ... or ...
stfld.i16 +20`). So the value says which outputs a node that is STILL in progress has already fired:

- 0: nothing fired yet (3,945 of 4,072 in-progress entries over 21 saves).
- 4 = received: a message node whose message was delivered (type 49269997: 18 entries, cb534cdb: 1). At Gear Up
  node 175BEB0B went 0 -> 4 and its `received` list-B target E01BA59E entered the finished list.
- 8 = unlocked, 136 = unlocked + activated: only on type 8ea8f71f (ambient objective), 6 and 102 entries. The
  value is fixed by the node's property e64e0807: 1 -> 136 (102 of 102), 0 -> 8 (6 of 6).
  It matches `ScriptAmbientObjective #af556d70[Id = property 1abb5826]`: mask 8 -> State 1 (3 entries) or 2 with a
  `#94a3467d` task entry (3); mask 136 -> State 2 with a task entry (90) or State 3, Flags 65 = done (2).
  A node not in progress has State 0, or State 3 once completed.

`python $F lists a47.json flow/*.json wf1/save/dumps/*.json` prints the table.

## 4. ActivationCount counts inbound signals

- ActiveNode+12 starts at 1 (f_31cb0c) and is incremented by f_31cca1 each time a list-A link reaches a node that
  is already active, while it is below ActiveNode+8 (the "max activations" the definition returns, s6).
- The graph node field `#b5184450` equals the number of inbound list-A links for all 13,339 nodes
  (`python $F indeg a47.json`). GUESS: that field is what s6 / native _0xD23AE8BF4D6DF467 returns (the native was
  not disassembled); the one observed count fits it.
- In 4,072 in-progress entries the count is 1 except on one node: 4FE665EC (type 1868b8dd, 19 inbound links) has
  18 in the three Lab Fees saves. Its 19 sources are 18 nodes of type 87876b39 (one per Pay 'n' Spray; they ran at
  the Lab Fees pass and their 18 shops are new in `ScriptShops #87ffdb7d`) and BE16EF50 (the com_kbos_colat
  "Unwanted Attention" node, still in progress). So 1868b8dd is a join that waits for all its inputs, and the
  count is its progress. `save_recipe_test.py` predicts exactly (18, 0) for it.
- At Lab Fees all 8 in-progress nodes with more than one inbound link are 1868b8dd joins.

## 5. The finished list: two kinds of tombstone

Code (08d17348):
- f_7b892a (activate the i-th list-A target of a fired port, big.asm line 2685968): `if active: re-activate
  (f_31cca1); elif finished.TryGetValue(target): return` -> a finished node is never activated again. Then, when
  native _0x5200D00C0C67AB21(target) == 0: type a46faa0e passes straight on (`continue` 0x304d4edd queued); type
  d65a6753 with property 0xCED85689 <= 1 does the same and, when s6(target) > 1, is put in the finished dictionary.
- f_7ff57f (propagate one fired port, line 2770106): index < count A -> f_7b892a; else the list-B target is handed
  to f_7b84ee unless already finished.
- f_7b84ee (line 2685647): removes that node from the active dictionary if present and ALWAYS adds it to
  finished; then walks a set of dependents (T5125.s0): those with a T2819 behaviour or a pending port fire are
  finished too, the others go to the "removed" list (they vanish). The dependents set was not decoded.
- f_7b7d8d kind 3 adds to finished when count < max; no finished node in the saves needs that path.

So list A = nodes to start, **list B = nodes to terminate** when the port fires, and the finished list is the
set of nodes that must not start (again).

Data: over 23 dumps there are 77 distinct finished nodes (`python $F finished a47.json flow/*.json
wf1/save/dumps/*.json auto-new.json cur.json`):
- 30 are d65a6753 gates, all with ced85689 = 1 and more than one inbound link, none ever seen in progress, none a
  list-B target: the "fired once" marker of an OR-gate.
- 47 are list-B targets of some port (types 599aa6bd 19, cb534cdb 6, dd87b432 5, 35d4c724 4, a46faa0e 3, ...),
  all with exactly one inbound link. Many were never in the in-progress list (terminated before they started).
- no exception.

Nodes that leave the in-progress list WITHOUT entering finished either exited through a port (event kind 0) with
no remaining way to be re-activated (one inbound link), or were dropped as dependents of a terminated node
(example: A48E92B4, list-B target of 651143EA `continue`, vanished at Lab Fees without being finished: 651143EA
did not fire, it was itself dropped). The second case cannot be told from the first in a save.

2,952 of the 13,339 nodes are a list-B target; list-B links exist on ports continue 3,348, completed 344,
received 108, option1 96, option2 90, pass 39, 35749c75 23, fail 17, activated 8, read 6.

## 6. The 22 ContentId GUIDs

(2026-12-02: superseded in part by section 13.1: all 22 (23 on the edited line) are the GUIDs of 587765de nodes;
the 4-byte-prefix join below came from the a47.json width bug, lead L5.)

- The list is a set with add / remove / contains: IFlowState s25 (T3869.v30 `f_100159`: append when absent), s26
  (v31: remove), s17 (v22: find). The only add call in big.asm / flow.asm / story000.asm (the other 742 programs were not searched) is in
  17ca1d94:f_14831b (T4883.v7, flow.asm line 439624): `if
  (!native _0x4EF42D5028285F5F(guid)) { native _0x7467DC6EF5A16C74(guid, 1); state.s25(guid) }`; the only remove
  is f_1932a3 (line 539871): `if (state.s17(guid)) { native _0x7467DC6EF5A16C74(guid, 0); state.s26(guid) }`.
  So it is the set of contents the flow has switched ON (and must switch on again after a load). GUESS for the
  natives' names: "is content enabled" and "enable content".
- Timeline: 1 zero GUID up to `ow`; 22 from `gf` on (the open-world unlock), same 22 in the same order through
  `stop101`; a 23rd (a096157e-...) on the edited line from `autonew` on.
- `2df2f9204443fc32.zdatb` holds 3,083 records {GUID, u32 content id, u32 type} in 35 runs (`save_guidtab.py`),
  all GUIDs and ids distinct, 23 type words. The content id is a text key for many types, and it IS the id used by
  `ScriptGameCompletion` and by `Discovery FlagState`:

  | type | records | what (from the English text of the ids) |
  |---|---|---|
  | 303b6e25 | 104 | story missions (69 known mission ids: int_*, mtl_*, air_*, ...) |
  | 98eb7fe1 | 37 | com_* jobs (com_kbos_shop Lab Fees, com_kbos_colat Unwanted Attention, Pipework c8513199) |
  | 9258e032 | 120 | side content (csc_*, css_*, meditations) |
  | 85e2c250 | 24 | css_mis* ("Investigate the Old Hangar") |
  | cbde051f | 102 | errands / reminders ("Fix Up the House"); Gear Up 5cb7db5c and Just a Scratch d244cb70 are here |
  | 06031d29 / 9b8f9a35 / 881750f6 | 96 / 60 / 57 | world opportunities ("Explore La Costa Hotel", "Investigate the Laptop", "Locked Research Site") |
  | 3e163046, 36b5336d, 8a6a62bf, 702a90e5, dabc6e56, aef8ab2c, 360d78e7 | | activities, map regions, properties, places, vehicles, small jobs |
  | 042879f4, f3ecdeee, 583b726f, 843a7830, 03574a55, 81b1b9d0, 543d81c2, 5b7b1429 | 1212, 383, 293, ... | no text |

- The 22 saved GUIDs: 21 are in the table, with types 9b8f9a35 (10), 06031d29 (7), 881750f6 (4); number 3
  (1f548334-...) is not in the file. Their content ids have no text and occur nowhere else in a47 / dada / m52 /
  the saves, so their names stay unknown; by type they are open-world opportunities switched on at the unlock.
  `python $F guids a47.json wf1/save/guidtab.json flow/97d0c460.json`.
- New link found on the way: the node property `f22c0512` (property group #b35dbac1) is a GUID; `a47.json` keeps
  only its first 4 bytes, and 199 node rows match the first 4 bytes of a table GUID (3,077 of 3,083 prefixes are
  unique): types 35d4c724 (93), 23bc0e20 (45), 5ccd7730 (26), 587765de (13), 16a2ba4b (10), 9d0a8bb4 (5). Three of
  the 22 saved GUIDs are the f22c0512 of 587765de nodes (B632C816, 8A89BF44, DCCB07C2). Examples that matter:
  BE16EF50 (35d4c724) = com_kbos_colat "Unwanted Attention"; 941FF956 (5ccd7730) = content 5cb7db5c (Gear Up);
  9958F01A = com_sfh_fltpk; C0247E09 = com_kbos_clean; 9FD70CAD = bil_house; 839F7715 = content 9cbe4a93 (type
  06031d29). Only 21 of the 101 known mission ids that are in the table have such a node; the chapter 2 ids
  (mtl_wake, mtl_ambul, mtl_drive, com_mech_intr, mtl_pain, mtl_mont, ho_par_frint, mtl_cont) are in the table
  but no node carries their GUID in this property. mtl_check, bil_motel, int_priso, bil_pick are not in the table.
  `python $F content a47.json wf1/save/guidtab.json com_kbos_colat mtl_wake 5cb7db5c`.

## 7. Other blocks that hold per-node state

Value join between in-progress nodes and the other 81 blocks (`<SP>/wf1/save/xref.py`, 7 saves; hits / nodes):

| node type . property | save field | hits |
|---|---|---|
| dd87b432 . 7bf6dc5f | `ContentTags[].TagId` | 127 / 127 (and absent once the node is finished: 23 of 23 node-save pairs in game-written saves) |
| 8ea8f71f . 1abb5826 | `ScriptAmbientObjective #af556d70[].Id` | 47 / 47 |
| cb62622b . 1d462c1d | `ScriptFlowTaskLog #17c865dc[].ObjectiveLabel` | 35 / 35 |
| 23bc0e20 . 370f752a | `ContentPools[].$key` | 21 / 21 |
| 35d4c724 . 833d9a19 | `OpportunityDataStorage[].$key` | 9 / 9 |
| 49269997 / cb534cdb . 6b48279f | `ScriptTextMessage #2c453141[].Hash` | 7 / 7, 9 / 13 |
| 35a6102b . 0f50ee8c | `ScriptSocialMedia` PostId | 7 / 7 |
| node id of 599aa6bd, a46faa0e, 72d5b19e | `ScriptCachedTimer #fe1d55ef[].HashId` (Progress 0..1) | 9 / 12 for 599aa6bd |
| f05743e8 . a1f1fcb8, d0143872 | `ScriptCellphoneSim` SimId, ContactId | 1 / 1 |
| 87876b39 . e9fdbafa | `ScriptShops #87ffdb7d[].Id` | 18 / 18 at Lab Fees (the nodes are never in progress) |
| fea4e5f0, cda832e2 . 6e4a88bf | `ContentTags[].TagId` (set once; node never in progress) | 6 tags |
| 5ccd7730 . 6b2d33c9 / dffe57d6 | `ContentTags[].TagId`, appears when the node resolves | d5ca3351, 2e8e0a97, 827e616c |

An ambient objective's Id is also what `ScriptGameCompletion` and `Discovery` record when it is completed:
610ac10e (node AD9C2525) on the edited line, FlagState 0xC0.

`Discovery FlagState[content id].StateFlags`: 0x100 registered, 0x140 on offer, 0x1C0 done (bit 0x80), for the
contents of types 303b6e25 / 98eb7fe1 / cbde051f; `DiscoveryOrder` is the list of contents on offer.

## 8. What a pass writes

See `save_passdelta.md` (signature table, per-pass lists, generated tables). The facts behind it:

- Every real pass removed exactly one node of type 5ccd7730 from the in-progress list, and the rest of the flow
  delta is what that node's option1 reaches: Gone Fishing 8584206E, Gear Up 941FF956, Just a Scratch 1F918674, Lab
  Fees AA6777D0. For 941FF956 and 1F918674 the save shows option1 fired (their option2 targets 9D6E8379 and
  96AA13E3 did not start); AA6777D0 has the same target on both ports. 5ccd7730 nodes in progress: `gf` 1F918674,
  25E81D6D, 2ED49067, 839F7715, 941FF956, AA6777D0, C0652382; `labfees` 25E81D6D, 2ED49067, 839F7715, C0652382,
  F5EF3697. So at least for these four contents the 5ccd7730 node is the content's OUTCOME node (FLOW.md's first
  reading "a mission node" was closer than its correction for them). How AA6777D0 is tied to com_kbos_shop is not
  in the node's properties (only 6b2d33c9 = tag 827e616c); 941FF956 is tied to Gear Up by its GUID.
- Real pass and forced post of the SAME node (941FF956 option1): same flow result; the forced one wrote no
  completion entry, none of the five stats, no Discovery change, no ScriptContentPersistent key.
- Completion entry without the node: `gfed` has com_kbos_shop and com_kbos_colat marked completed by the editor;
  26 minutes of play later AA6777D0 and BE16EF50 are still in progress.
- What did react to the edited save by itself (`gfed -> autonew`, 3 s of play): 18 a46faa0e gates and one
  objective node left the in-progress list; 12 message nodes (texts about symbols on manholes and "N0de") and one
  gate started. GUESS: those gates wait on collectible counts (the edit set 722 collectible flags). Every
  in-progress a46faa0e node has a component (`#e7a3009e` non-empty, 65 of 65); a46faa0e nodes without one are
  passed straight through by f_7b892a.

## 9. Recipe for a consistent skipped mission, and its paper test

To reproduce what the game writes for a pass of content C (stat scope S, outcome node N):

1. `ScriptGameCompletion`: insert {C, CompletionType 1}, keep the list sorted by signed id.
2. `Stats_2`: `IntData #702d5a0c.#00000000@story000` = C; `#456ae73c #88b7a27f.#00000000@S` = 1; `#97232209
   #6c7628d0.#00000000@S` = any positive time; `FloatData #d3526971.story@story000` += 0.99; `#d3526971.#00000000`
   += 0.495. Header +0x158 = the story value (the editor already does this pair).
3. `Discovery`: `FlagState[C].StateFlags |= 0x80`; drop C from `DiscoveryOrder`.
4. `ScriptFlow`: take N out of the in-progress list and run its option1 forward with these rules: list-A target =
   activate, list-B target = finished (and out of the in-progress list); finished nodes do not activate; a46faa0e
   without components and d65a6753 without components and ced85689 <= 1 pass on at once (the gate is finished when
   it has more than one inbound link); 1868b8dd counts and passes on at its inbound count; node types that never
   wait run at once; everything else is added with ActivationCount 1 and mask 0, except 8ea8f71f: mask 0x88 when
   e64e0807 = 1, else 0x08.
5. For every node the run starts or terminates, its entry in the block of section 7 (objective entry, tag, timer,
   shop, contact, message, opportunity, task-log line), and the Discovery entries of the missions newly on offer.

Paper test (`save_recipe_test.py`; nothing is written), Just a Scratch -> Lab Fees, node types learned from the
three EARLIER saves only:

    python <R>/save_recipe_test.py a47.json flow/65d0da8d.json flow/97d0c460.json 2d7d2164 AA6777D0 option1 \
        --learn wf1/save/dumps/gf-s0.json flow/b22133b2.json flow/65d0da8d.json

- Steps 1-3: 8 of 8 checked fields right (completion entry and order, the five stats, the Discovery flag).
- Step 4: of the 27 nodes the game newly has in progress, 21 predicted right, including 4FE665EC with count 18 and
  all seven objective masks; 6 missed: DB99C6CE (type 3a48571f, first seen in this save, taken for a node that
  does not wait), 3A0F4AB6 and 9AAB9E18 (behind timers that had run out by the time of the save), 14B98790,
  1577D01B, 60046CE5 (started by other nodes that left: a phone call and two timers). 3 extra: the timer gates
  23921192, 308CBA5D, 8990612A, which the game had already passed. Finished: 6 predicted, 6 right; 2 more in the
  save come from elsewhere (81D817B1, 11652002). Gone: AA6777D0 right; 6 other nodes left for other reasons.
- Same test on the other passes: Just a Scratch (1F918674): in progress 2 of 2, finished 9 of 9, gone 4 of 4,
  stats all right. Gear Up (941FF956): finished 3 of 3, in progress 1 right + 2 extra (8A9AE4A8 a timer gate,
  8FFEEA42, a 35d4c724 node that is in progress after the forced post of the same node but not in the game's own
  Gear Up save); the total-% stat wrong (2.04 predicted, 4.097 written: the
  game recomputed it over the 4 edited completions). Gone Fishing (8584206E, types from all saves): in progress
  9 of 9 + 3 extra, finished 3 of 3, gone 2 of 2.
- NOT covered by the test (the recipe has no rule for them): step 5 itself, i.e. at Lab Fees the 8
  ScriptAmbientObjective entries, 19 shops, 4 tags, contact, 3 messages, Pipework's Discovery entry, the
  opportunity; and everything the mission script wrote: 14 ScriptContentPersistent keys, the Robbery history,
  UnlockInfo a91daa7f, ScriptFence, the money, the header word +0x154, 278 gameplay stats.

What cannot be derived offline today
- N for a given mission. Known: the four above, and the GUID link for 26 of the 141 nodes of type 5ccd7730.
- The ScriptContentPersistent key hashes of a mission (per-mission names, not in any table I searched) and
  whether later content reads them.
- Whether a node inserted in the in-progress list of a save behaves as "already set up" (restore flag 8, section 2)
  or sets itself up; i.e. whether step 5 is needed or harmful. Needs the node behaviours or a live test.
- The header word +0x154 (see 10) and the mission's stat scope S when it is not C (Gear Up, Just a Scratch: the
  second id is a text key with the same title; no table linking the two was found).
- Rewards and world changes made by the mission script (inventory, unlocks, Robbery, positions).

## 10. Header and clock

- Blob 0 +0x152 is 1 on autosaves and 0 on manual saves; +0x15c is the slot number (15 autosave, 0 and 1 for
  SARC0000 / SARC0001), in the 14 game-written containers (the edited test saves keep their source's values).
- +0x154 (copied to blob 1 +0x18): prologue 00 6c 04 02; ch1 00 01 0c 02; ow, gf, v41, fwd 00 02 10 04; gearup
  00 77 28 0a; scratch 00 79 2c 0c; labfees, lf93, stop101 00 05 34 0c; cur, agp14, at9 00 02 38 63. It changes
  only when a completion is added, never in free roam or under forced posts. Byte 1 is the same whenever the
  last-mission stat is the same (2 for int_chase on both lines, 5 Lab Fees, 0x77 Gear Up, 0x79 Just a Scratch, 1
  int_prolo, 0x6c int_cred). Bytes 2-3 grow with the completions (62 edited completions -> 0x63 in byte 3). The
  formula was not found.
- +0x158 float = stat `#d3526971.story@story000` in all 14 game-written containers.
- Clock: `SimpleVariables` and `Persistence` both hold #c8893d05 hour, #fb8c5018 minute, #ae65d6cb second,
  #dbcb068b day, #bb64a995 = 6, #9ebbbabf = 2019 (notes.tsv says "not the clock"; it is).
  `ScriptInitialSpawn #dee94c27/#98775f68` is the same instant as Unix time (1563724047 = 2019-07-21 15:47:27 at
  Just a Scratch, 1563756584 = 2019-07-22 00:49:44 at Lab Fees), so the month field is zero-based. `#ebeb1c7f`
  there and header +0x20 are the real-world time of the save.

## 11. Dead ends

- Names of the 22 saved contents: ids have no text and no other occurrence.
- Link between a content's two ids (5cb7db5c / cc31ef42): cc31ef42 and 349c946f occur in the zdatb only in the
  position records ({id, u32, x, y, z}, e.g. cc31ef42 at -2145, -5531, 5), never next to the content id.
- `#730a7cfe` in dada.json is not the "waits" switch (26 in-progress a46faa0e nodes have 0).
- The rule "a node with a single port that left the list has fired it" is unsound (dependents are dropped
  silently); it gave 10 right predictions of finished nodes out of 11.

## 12. Open

- The dependents set of a terminated node (T5125.s0 in f_7b84ee).
- Which script call records the completion (the five stats and the Discovery bit) and which posts the outcome
  node; whether a 5ccd7730 node with a GUID watches its content or is posted by the mission script.
- Restore behaviour of each node type (flag 8).
- Header +0x154; native names for the GUID enable / test pair.

## 13. New facts (2026-12-02), folded in from leads L2-L6 and re-checked on the dumps

Commands run from `<SP>`; `R=<repo>/research/pso`.

### 13.1 The saved content GUID set = GUIDs switched on by 587765de nodes
- Code (`flow.asm` line 439624, f_14831b = T4883.v7, OnExecute of all six content types): when data byte +117 is
  set, `if (!_0x4EF42D5028285F5F(guid)) { _0x7467DC6EF5A16C74(guid, 1); IFlowState(T15219).s25(guid) }` then a
  PostEvent and return (switch on and leave). When +117 is clear, the content is switched on WITHOUT s25 and the
  node waits. s25 is the only add to `$0x93206268` (section 6).
- Data (`python $R/save_guidcheck.py`, 23 dumps): every saved GUID is the f22c0512 of a 587765de node (22 of 22, 23
  of 23 on the edited line, 0 before the open-world unlock); no in-progress content node (72-78 per save) has its
  GUID in the set. GUID byte order: the dump prints the GUID string; `uuid.UUID(s).bytes_le.hex()` equals the
  props.json value.
- So: the set lists the fire-and-forget contents (secrets, discoverables, world opportunities: kinds 9b8f9a35,
  06031d29, 881750f6) that must be switched on again after a load; waiting content nodes need no entry. It did
  not change in any of the four passes.

### 13.2 Completion id = the content name of the outcome node
For all four passes the new `ScriptGameCompletion` id equals the name hash of the zdatb record of the outcome node's
f22c0512 GUID (`wf1/save/guidtab.json`): 8584206E -> 03da4607 (storymission, int_chase), 941FF956 -> 5cb7db5c
(flowtask), 1F918674 -> d244cb70 (flowtask), AA6777D0 -> 2d7d2164 (contactmission, com_kbos_shop). `save_apply.py`
derives it this way and gets the completion list exactly right (order included) 4 of 4. Kinds seen completing:
storymission 303b6e25, contactmission 98eb7fe1, flowtask cbde051f (plus one ambient objective, 610ac10e, on the
edited line). Whether other kinds (charactermission ...) write a completion was not observed.

### 13.3 Tokens (block 8496351d = ContentTags) and flags (block c5c89169 = ScriptContentPersistent)
`python $R/save_owners.py` lists, per pass, every changed token / flag / int key and every node property that holds
that hash. ("R" there means reachable over all ports, which covers most of the graph: a weak test.)

| pass | token / flag change | writer found | derivable offline |
|---|---|---|---|
| Gone Fishing | +d5ca3351 | 6b2d33c9 (any-result token) of the outcome node 8584206E | yes |
| | +2249a5a0 | fea4e5f0 node EBCDE777 (6e4a88bf), downstream of the pass | yes |
| | +1ef87d70, +be89ffd1, -42ee1da9, flag 33b01850 = false | no node property holds them | no (mission script) |
| Gear Up | +41052e0c, +598568a8 | none | no |
| | +c7dabc96 | only a TESTER holds it (cda832e2 F2111A63) | no |
| | flag 5001e083 = true | 933d1311 node 997AD156 (e9806307 = 5001e083, 1e720953 = 1), reached from message node 175BEB0B `received` -> merge 4B9E365A; that message was read in the interval, it is not part of the pass | yes, given the message event |
| | flag 872afa6a = true, int fe24ddb4 = game time | none | no |
| Just a Scratch | +2e8e0a97 | dffe57d6 (result-1 token) of 1F918674 | yes |
| | -1ef87d70, flags 1ba8a055 / 81400c19 = true, int 8568687f | none | no |
| Lab Fees | +827e616c | 6b2d33c9 of AA6777D0 | yes |
| | +6d955702, +a9f1591f | 7bf6dc5f of dd87b432 nodes 14EA089F, 0F1B61CC started by the pass | yes |
| | +84d9fb5e | fea4e5f0 5F5E3654, behind timer gate EC47B925 (already waiting before the pass) | yes, given the timer |
| | -0c6c428e | dd87b432 81D817B1 terminated (list B) by D5A254D2, behind area gate 23921192 that the pass started | yes, given the gate |
| | 8 flags: 1d31b904, 2f9118f4, 8f76657c, 942ac224, b83f121c = true; 1830634d, bb5ff01f, c796ccdb = false; 6 ints | none writes them; the three false ones are TESTED by 8bc1ed56 nodes | no |

So 933d1311 is the flow's "set flag" node (property e9806307 = key, 1e720953 = value): one real case checked.
Twelve of the thirteen flag changes and seven of the fifteen token changes have no writer anywhere in the graph's
properties: the mission script writes them (plus the int keys).

### 13.4 Finished list
Unchanged reading (section 5): list-B targets (terminated) plus d65a6753 merges with more than one input. The
prototype predicts 21 of 26 new finished entries from the pass alone and 26 of 26 (1 extra) once the interval's
events are replayed; no finished entry was ever removed.

### 13.5 Discovery
In the four saves of the line, every waiting content node of mission kind has a `Discovery FlagState` entry (0x100
registered or 0x140 on offer) except 6D00A899 (flowtask d59833e0, no entry); the passed one gets 0x1C0. Gear Up
moved 5ae70594 0x140 -> 0x100 and d244cb70 0x100 -> 0x140: which mission is on offer is decided elsewhere (GUESS:
the mission or a content manager), not by a node. Writer not traced.

## 14. Deliverable 1: what changes when ONE content of mission kind is passed

Built from the four real transitions (Gone Fishing ch1-v2 -> ow-v3, Gear Up fwd -> gearup, Just a Scratch
gearup -> scratch, Lab Fees scratch -> labfees; `save_passdelta.md` has every leaf). C = completion id = content
name, N = outcome content node, S = stat scope (= C for storymission / contactmission).

### 14.1 Derivable from the flow graph and the content database
| block / field | change | rule (tool) |
|---|---|---|
| ScriptFlow `$0xaabfe8db` in progress | N removed; nodes started by N's port added with ActivationCount 1 (joins: count of inputs received) and mask 0 (8ea8f71f: 0x88 / 0x08 by e64e0807); nodes terminated removed | runner rules, `save_apply.py` |
| ScriptFlow `$0xe528edb8` finished | list-B targets of the fired ports, multi-input d65a6753 merges passed | `save_apply.py` |
| ScriptFlow `$0x93206268` GUIDs | + GUID of every 587765de reached (none in these 4 passes) | `save_apply.py` |
| ScriptGameCompletion `#7ed0c5af` | + {C, CompletionType 1}, sorted by signed id | `save_apply.py` (C from f22c0512 -> zdatb) |
| ContentTags | + result tokens of N (6b2d33c9; dffe57d6..6f85d81e by result); + 6e4a88bf of fea4e5f0 reached; +/- 7bf6dc5f of dd87b432 started / terminated | `save_apply.py` |
| ScriptContentPersistent `#7e28a2a9` | flags of 933d1311 reached (key e9806307, value 1e720953) | `save_apply.py` |
| Stats_2 `#702d5a0c.#00000000@story000` | = C | recipe, section 9 |
| Stats_2 `#88b7a27f@S` | 0 -> 1 | S = C for missions; for flowtasks S is the title text key (cc31ef42, 349c946f), link to C not found |
| Stats_2 `#d3526971.story@story000`, header +0x158 | +0.99 (same on all 4 passes; per-mission weight not decoded) | recipe |
| Discovery `FlagState[C]` / `DiscoveryOrder` | OR 0x80; C dropped from the order | recipe |
| header label | mission title = text at joaat(mission id) (flowtasks: text at S) | names/texttab.py |
| per-node blocks of section 7 | ambient objectives, cached timers, shops, messages, task log, opportunities, contacts of nodes started / terminated | owner properties known (section 7), NOT in the prototype |

### 14.2 Mission-specific, not derivable offline today
| block / field | what |
|---|---|
| ContentTags | tokens the mission script sets / clears (7 of the 15 token changes; table 13.3) |
| ScriptContentPersistent `#7e28a2a9`, `#0924889d` | flags (12 of 13) and int keys (timestamps, counters) of the mission script |
| Stats_2 `#6c7628d0@S` | mission time in ms |
| Stats_2 `#d3526971.#00000000@story000` | total %, recomputed by the game over all completions (+0.495 / +0.545 / +2.55) |
| Stats_2 other | about 280 gameplay stats (distance, kills, pickups) |
| header +0x154 | word; byte 1 follows the last mission, formula unknown |
| Discovery | which other content goes on / off offer (0x40 bit), `Discovered` list, new FlagState entries of contents that start later |
| rewards / world | Inventory, wallet, UnlockInfo, PlayerDiscoverables, Robbery, ScriptFence, ScriptShops entries the script changes, persistent world state |
| interval events | gates that open on time / place / game clock, messages read, calls taken: they move the flow on before the next save; the prototype takes them as input (`--event`), it cannot guess them |

A real pass and a forced post of the same node (941FF956) differ exactly by the rows "ScriptGameCompletion" to
"header label" of 14.1 and by all of 14.2 (section 8): posting the node writes only the flow, the node-owned tokens /
flags and the per-node blocks.

## 15. Deliverable 2: `save_apply.py` and its test

`<R>/save_apply.py DUMP NODE[:CODE] ... [--event NODE:PORT ...] [--out pred.json]` predicts, from a decoded dump,
the in-progress list (Id, ActivationCount, mask), the finished list, the completion list, the tokens, the flags
and the content GUID set after the listed content results. `--test` replays the four real passes; node types that
wait are learnt only from the saves written BEFORE each pass. Two modes: "pass only" (the prediction) and an
ORACLE mode that also fires what the later save shows happened in the interval (gates opened, nodes that left
through their only port, ports ORed into masks) - a diagnosis of the rules, not a prediction.

`cd <SP>; python <R>/save_apply.py --test -v` (about 2 minutes; output kept in `<SP>/wf1/save/v2/test.txt`):

| field (right / missed / extra) | Gone Fishing | Gear Up | Just a Scratch | Lab Fees | total, pass only | total, oracle (4 passes) |
|---|---|---|---|---|---|---|
| in progress added | 9/1/0 | 1/3/2 | 2/0/0 | 22/5/3 | 34/9/5 | 40/3/1 |
| in progress removed | 2/0/0 | 1/3/0 | 4/2/0 | 3/4/0 | 10/9/0 | 17/2/0 |
| (count, mask) of predicted entries present in the save | 9/0 | 1/1 | 2/0 | 22/0 | 34 right, 1 wrong | 41/0 |
| finished added | 3/0/0 | 3/3/0 | 9/0/0 | 6/2/0 | 21/5/0 | 26/0/1 |
| completion list, exact | yes | yes | yes | yes | 4/4 | 4/4 |
| tokens added | 2/2/0 | 0/3/0 | 1/0/0 | 3/1/0 | 6/6/0 | 7/5/0 |
| tokens removed | 1/1/0 | 0/0/0 | 0/1/0 | 0/1/0 | 1/3/0 | 2/2/0 |
| flags | 0/1 | 0/2 | 0/2 | 0/8 | 0/13 | 1/12 |
| content GUID set, exact | yes | yes | yes | yes | 4/4 (unchanged in all four) | 4/4 |

The "(count, mask)" miss in Gear Up is 175BEB0B (mask 0 -> 4 = `received`, the message read in the interval).

Reading:
- Everything the prototype predicts from the pass alone is right except 5 extra in-progress nodes, all waiting
  nodes the game had already passed before the save: gates 8A9AE4A8 (area), 23921192 (area), 308CBA5D,
  8990612A (timer), and 8FFEEA42 (a 35d4c724 node that the game never started in its own Gear Up save).
- What it misses comes from the interval, not from the pass: with the interval's events replayed, Lab Fees is
  26/27 added, 7/7 removed, 8/8 finished, tokens 4/4 added and 1/1 removed. The one left (14B98790, type
  f05743e8) is a type never seen waiting before Lab Fees, so the learnt type list treats it as instant.
- Gone Fishing's miss 05F4FA67 (31108767) comes over 7BE3C8DB (97d8d62d) from a node the pass does not reach;
  not traced. Gear Up's oracle residue (A7517504 finished instead of in progress, 9DAE1D31) was not traced.
- Flags: all misses but one are mission-script writes (13.3); the prototype cannot predict them by design.
- Open-world unlock (`ow -> gf`, no pass, oracle mode only, last block of `--test`): GUID set 22/22 exact through
  the 587765de rule. Its node lists are poor when waiting types are learnt only from the three earlier saves
  (168 right / 27 missed / 12 extra added); learnt from all saves, the same replay gave 195 / 0 / 1 (ad hoc run,
  not in `--test`).

Limits (also in the file header): activity gates (23bc0e20) and timer / area / clock gates are taken as waiting;
multi-port node types not known to wait are not followed (noted); the per-node blocks of section 7, stats,
Discovery and the header are not produced; in-progress and finished lists are in signed-id order in the saves,
ContentTags order is not (looks hashed), so tokens are compared as a set.

## 16. Open
- Restore behaviour of nodes written into a save (ActiveNode flag 8, section 2): whether a node inserted by an
  editor sets itself up on load (map blips, content switch-on) - decides whether a save-side skip works without
  the built-in jump (lead L8).
- The stat scope S of flowtasks, the header word +0x154, the Discovery offer logic.
- Mission-script writes (13.3 / 14.2) per mission: only readable from each mission's script, not from the graph.
- The f05743e8 / 31108767 / b72f3453 cases above.

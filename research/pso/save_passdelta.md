# What a real mission pass writes to the story save

Offline analysis, 2026-12-01 (study `save`). All 82 story blocks were diffed between every pair of consecutive
game-written saves that exist on this PC. The tables at the end are generated; the sections before them are the
reading of those tables. Full notes: `findings/save.md`.

Rebuild: `python save_passdelta.py save_transitions.tsv --text <scratch folder>/alltext.pkl --md save_passdelta.md`
(the dumps named in `save_transitions.tsv` must exist). One transition, leaf by leaf:
`python save_diff.py OLD.json NEW.json --text <scratch folder>/alltext.pkl --max 100000`.

## The saves

Game clock = `SimpleVariables` (#c8893d05 hour, #fb8c5018 minute, #ae65d6cb second, #dbcb068b day, #bb64a995 month - 1,
#9ebbbabf year); it is 2019-07-DD. "Play" = stat `#fcf37417.#00000000@story000` (ms). Each label is the last mission passed.

| key | label | game clock | play (s) | completions | in progress / finished | what it is |
|---|---|---|---|---|---|---|
| prologue | (Autosave) Prologue | d20 11:28:00 | 242 | 1 | 13 / 1 | autosave v1 |
| ch1 | (Autosave) Prologue | d21 08:00:00 | 358 | 2 | 24 / 1 | autosave v2, chapter 1 starts |
| ow | (Autosave) Gone Fishing | d21 10:01:01 | 1395 | 3 | 32 / 3 | autosave v3, written at the pass of Gone Fishing |
| gf | Gone Fishing | d21 10:43:07 | 1642 | 3 | 223 / 4 | manual save, open world unlocked |
| v41 | (Autosave) Gone Fishing | d22 06:13:39 | 8937 | 3 | 222 / 4 | autosave v41: two hours of free roam from `gf` |
| fwd | Forward test | d21 11:45:00 | 2017 | 7 | 223 / 4 | EDITED: a game save 6 min after `gf` plus 4 completions |
| gearup | (Autosave) Gear Up | d21 14:31:11 | 2976 | 8 | 223 / 10 | autosave v70 (played on from `fwd`) |
| scratch | Just a Scratch | d21 15:47:27 | 3441 | 9 | 219 / 19 | manual save |
| labfees | (Autosave) Lab Fees | d22 00:49:45 | 5098 | 10 | 239 / 27 | autosave v92 |
| lf93 | (Autosave) Lab Fees | d22 01:22:52 | 5163 | 10 | 239 / 28 | autosave v93, live test: one branch node forced |
| stop101 | (Autosave) Lab Fees | d22 03:32:46 | 5498 | 10 | 237 / 61 | autosave v101, end of the live tests |
| gfed | Gone Fishing | d21 10:43:07 | 1642 | 62 | 223 / 4 | EDITED copy of `gf`: 59 completions, cash, collectibles |
| autonew | - | d21 10:43:37 | 1645 | 62 | 217 / 6 | first autosave after loading `gfed` |
| cur | (Autosave) Gone Fishing | d21 14:52:16 | 3195 | 63 | 209 / 20 | autosave v21 on the edited line |
| agp14 | (Autosave) Gone Fishing | d21 15:08:59 | 3290 | 63 | 214 / 23 | after `flow post` 9A9828EC completed and 941FF956 option1 |

The "real sequence" asked for is gf -> (fwd) -> gearup -> scratch -> labfees. `fwd` is not a clean game save: the
editor had added 4 completions (mny_escrt, mny_party, mny_hotel, mny_kidnp) and +3.96 % before the player went on,
so those 4 ids are in every later save. By construction (`test/mkforward.js`) the edit touched only the completion
list, the story % stat, the header float, the slot name and the label.

The Lab Fees autosave was written long after the pass: the mission's own timestamps in `ScriptContentPersistent`
are 16:58:50 and 16:59:16 on day 21, the save is 00:49:45 on day 22. So that transition holds about 8 game hours
of free roam on top of the pass. Just a Scratch: timestamp 15:46:29, save 15:47:27 (58 s). Gear Up: 13:50:45, save
14:31:11.

## Method

`save_diff.py` aligns lists by their key member (ids, hashes), parallel arrays by row, and resolves `Stats_2` through
its name tables, so an insertion is one change. `save_passdelta.py` groups the changed leaves into field classes
(path without keys and indices; stats by metric) and tags each class by the kinds of transition it changes in:

- **ROAM**: it changes in `gf -> v41` (no mission, no forced node). Free-roam noise.
- **FLOW**: not ROAM, but it changes in a transition where flow nodes fired and no mission passed (the open-world
  unlock `ow -> gf`, the forced posts, the game's reaction to the edited save). Written by flow nodes.
- **PASS**: it changes only across real passes. Candidate for "written by the mission itself".

Limits: one free-roam baseline and four mission passes. A PASS tag on player-driven data (inventory, clothes,
kills) only means the player did that during a mission and not in the baseline.

## Result: the pass signature

Fields that changed in ALL four mission passes (Gone Fishing, Gear Up, Just a Scratch, Lab Fees) and in no
free-roam transition. C = content id of the mission (the `ScriptGameCompletion` id), S = its stat scope id.

| block | field | what the game wrote | forced node post writes it? |
|---|---|---|---|
| ScriptGameCompletion | `#7ed0c5af[]` | new entry {C, CompletionType 1}, list sorted by signed id | no |
| Stats_2 | `IntData #702d5a0c.#00000000@story000` | C (last mission passed) | no |
| Stats_2 | `#456ae73c #88b7a27f.#00000000@S` | 0 -> 1 | no |
| Stats_2 | `#97232209 #6c7628d0.#00000000@S` | 0 -> mission time in ms (169186, 86094, 233338) | no |
| Stats_2 | `FloatData #d3526971.story@story000` | +0.99 | no |
| Stats_2 | `FloatData #d3526971.#00000000@story000` | recomputed total: +0.495 at Just a Scratch and Lab Fees, +0.545 at Gone Fishing, +2.55 at Gear Up (where the 4 edited completions were first counted) | no |
| Discovery | `FlagState[C].StateFlags` | 0x140 -> 0x1C0 (bit 0x80 = done) | no |
| Discovery | `DiscoveryOrder` | C removed from the list of missions on offer | no |
| ScriptContentPersistent | `#0924889d` ints, `#7e28a2a9` bools | new keys: a game-clock timestamp and flags set to true (3 keys for Gear Up and Just a Scratch, 14 for Lab Fees); key hashes are per mission and not named | no |
| ScriptFlow | in progress / finished lists | one node of type 5ccd7730 leaves (8584206E, 941FF956, 1F918674, AA6777D0), its option1 fires (AA6777D0: both options lead to the same node), the graph runs on | yes, same lists |
| ContentTags | `[]` | the tag held in the outcome node's property 6b2d33c9 / dffe57d6 appears (d5ca3351 at Gone Fishing, 2e8e0a97 at Just a Scratch, 827e616c at Lab Fees); tags of fea4e5f0 / dd87b432 nodes come and go | fea4e5f0 / dd87b432 tags: yes. Outcome-node tag: not tested (no forced node had that property) |
| header (blob 0) | label, +0x154, +0x158 | label = mission title; +0x158 = the story % float; +0x154 word changes (byte 1 follows the last mission: 2 int_chase, 5 Lab Fees, 0x77 Gear Up, 0x79 Just a Scratch) | no (label and word stay) |

"Forced node post" column: the same Gear Up outcome node 941FF956 was once passed by the game (`fwd -> gearup`) and
once forced with ViceHook `flow post 0x941FF956 0xBC3BAA01` (`cur -> agp14`). The forced post produced the flow part
only: `ScriptGameCompletion`, the five stats, `Discovery` and `ScriptContentPersistent` did not change at all
(`python save_recipe_test.py a47.json cur.json wf1/save/dumps/agp-v14.json 5cb7db5c 941FF956 option1 --scope cc31ef42`:
R1-R3 all "WRONG" = not written; R4: finished 3 of 3, in progress 2 of 2 plus one timer gate too many). The reverse also holds: `gfed` got completion entries for com_kbos_shop and com_kbos_colat from
the editor, the game then ran 26 minutes, and their flow nodes (AA6777D0, BE16EF50) are still in progress in `cur`
and `agp14`. So a pass is two independent writes: the mission records its completion, and it posts its outcome node.

For Gear Up and Just a Scratch C and S differ: C = 5cb7db5c / d244cb70 (content type cbde051f in the content table),
S = cc31ef42 / 349c946f (text keys "Gear Up" / "Just a Scratch"; also the ids of their map positions in
`2df2f9204443fc32.zdatb`). For missions (Gone Fishing 03da4607, Lab Fees 2d7d2164) C = S = joaat(mission id).

### Written by flow nodes during the pass (FLOW classes, with the node that owns the entry)

| block | field | owner |
|---|---|---|
| ScriptAmbientObjective | `#af556d70[Id]` {State, Flags}, `#94a3467d[Id]` | node type 8ea8f71f, property 1abb5826 = Id. State 1 = unlocked (mask 8), 2 = active (mask 0x88), 3 = done |
| ContentTags | `[TagId]` | dd87b432 (7bf6dc5f): tag exists while the node is in progress; fea4e5f0 / cda832e2 (6e4a88bf): set once |
| ScriptCachedTimer | `#fe1d55ef[HashId]` Progress | HashId = id of an a46faa0e / 72d5b19e node that waits on a timer |
| ScriptShops | `#87ffdb7d[Id]` | 87876b39 (e9fdbafa = shop): 18 Pay 'n' Spray entries at Lab Fees |
| ScriptCellphoneSim | `#3c6eac0e[ContactId]` | f05743e8 (a1f1fcb8 sim, d0143872 contact) |
| ScriptTextMessage | `#2c453141[]` Hash, Status; `#9f05e695` thread order | 599aa6bd / cb534cdb / 49269997 (6b48279f = message text key) |
| OpportunityDataStorage | `[$key]` | 35d4c724 property 833d9a19 |
| ScriptFlowTaskLog | `#17c865dc[]` ObjectiveLabel | cb62622b (1d462c1d) |
| Discovery | new `FlagState` entries 0x100 / 0x140, `Discovered` | missions put on offer: 5cb7db5c, 5ae70594, 2d7d2164 at Gone Fishing; d244cb70 0x100 -> 0x140 at Gear Up; c8513199 "Pipework" at Lab Fees |
| ScriptTutorials, ScriptNewsApp, ScriptSocialMedia | ids added | not traced to node types |

### Per pass, the mission-specific part

- **Gear Up** (C 5cb7db5c, S cc31ef42): UnlockInfo +5e3316e5, +b5704d02, +f238661c, +e685e32f (flags 15/15/14/14),
  PlayerDiscoverables +e685e32f, tags +41052e0c +c7dabc96 +598568a8, FlagState[5ae70594 Unwanted Attention]
  0x140 -> 0x100 and [d244cb70] 0x100 -> 0x140, persistent keys fe24ddb4 (time), 872afa6a, 5001e083.
- **Just a Scratch** (C d244cb70, S 349c946f): tag +2e8e0a97, -1ef87d70; persistent keys 8568687f (time), 81400c19,
  1ba8a055; `ScriptShops #1f2ee471[0]` (Coastal Auto Care) cleared; 9 nodes finished.
- **Lab Fees** (C = S = 2d7d2164): tags -0c6c428e +6d955702 +a9f1591f +84d9fb5e +827e616c; Discovered +c8513199
  +afb47cad (Brian's Lockup); `ScriptFence` FenceKey afb47cad; `Robbery` history for location 7b762a37 and
  Knowledge 0cc48d99; UnlockInfo a91daa7f 0 -> 6; 14 persistent keys; wallet +27 (stat pickups +27); 8 new ambient
  objectives; 19 shops; contact dfa7f6e3 enabled; 27 nodes newly in progress, 8 newly finished.

### Free-roam noise (ROAM; ignore when judging a pass)

SimpleVariables / Persistence clock, PlayerPed position, ScriptInitialSpawn, RadioStations history, Vehicles blob,
ScriptVehicleTracking, Audio zones, WorldEvents_2 cooldowns, NonInteractiveEvents and InGameMedia countdowns,
PlayerAppearance dirt, ScriptCharacterPhysique times, ScriptTemperament, ScriptEntityInteraction TimeLeft,
ScriptAmbientObjective #a7840733, Inventory claims and positions, most Stats_2 (distance, time, kills, hits),
Challenges scores, ScriptSocialMedia / ScriptNewsApp posts that arrive with time, ScriptCachedTimer progress.

<!-- generated -->

Generated by `save_passdelta.py` from 14 transitions. Tags: **PASS** = the field class changes only across real mission passes; **FLOW** = it also changes when flow nodes fire without a pass; **ROAM** = it also changes in plain free roam (noise). `~` changed, `+` added, `-` removed leaves; one example per class.

| transition | kind | blocks changed | PASS-only classes | FLOW classes | ROAM classes | note |
|---|---|---|---|---|---|---|
| Prologue -> chapter 1 start | pass | 34 | 86 | 26 | 78 | completion +int_prolo (62131f35); autosaves v1 -> v2 |
| chapter 1 start -> Gone Fishing passed | pass | 43 | 176 | 30 | 105 | completion +int_chase (03da4607); autosave v3 written right after the pass |
| Gone Fishing passed -> open world | flow | 30 | 0 | 39 | 66 | no pass; 4.1 min of play; the flow goes from 32 to 223 nodes in progress (open-world unlock) |
| open world -> free roam (v41) | roam | 25 | 0 | 0 | 121 | no pass, no forced node; 121.6 min of play from the same point: the free-roam baseline |
| open world -> Forward test (edited) | edit | 25 | 2 | 4 | 89 | 6.3 min of play, then the editor added 4 completions (mny_escrt, mny_party, mny_hotel, mny_kidnp) and +3.96 % to the story stat |
| Forward test -> Gear Up passed | pass | 35 | 81 | 28 | 94 | completion +5cb7db5c (Gear Up); 16.0 min of play; relationship 36 -> 80 is an editor test, not the pass |
| Gear Up -> Just a Scratch passed | pass | 31 | 60 | 24 | 82 | completion +d244cb70 (Just a Scratch); 7.7 min of play |
| Just a Scratch -> Lab Fees passed | pass | 36 | 100 | 31 | 96 | completion +2d7d2164 (com_kbos_shop, Lab Fees); 27.6 min of play |
| Lab Fees -> next autosave (v93) | flow | 20 | 0 | 12 | 44 | no pass; 65 s; live test: branch node 839F7715 forced to option1 |
| v93 -> end of the live tests (v101) | flow | 21 | 0 | 19 | 47 | no pass; 5.6 min; branch nodes 25E81D6D, C0652382, F5EF3697, 58AF23B4 forced, then every new node pushed |
| open world -> edited copy (62 completions) | edit | 4 | 3 | 2 | 3 | editor only: 59 completions added, cash, 722 collectibles, story stat |
| edited copy -> first autosave after loading it | flow | 20 | 0 | 16 | 61 | no pass; 3 s of play: what the game does by itself when it loads the edit |
| first autosave -> 26 min later (edited line) | pass | 28 | 3 | 27 | 67 | completion +610ac10e: an ambient objective (activity), not a mission; 25.8 min of play |
| edited line -> after two forced posts | flow | 27 | 0 | 24 | 82 | no pass; 96 s; forced: 9A9828EC completed, 941FF956 (the Gear Up outcome node) option1 |

## Prologue -> chapter 1 start (pass)
completion +int_prolo (62131f35); autosaves v1 -> v2

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| FogOfWar | world state | PASS | `/#31bfd061[]/#bf2c8a79` |  | 4 | 29 | /#31bfd061[#bf2c8a79=67929fd1]/#bf2c8a79: 1737662417 (0x67929fd1) |
| FogOfWar | world state | PASS | `/#31bfd061[]/?regionType` |  | 4 | 29 | /#31bfd061[#bf2c8a79=67929fd1]/?regionType: 1 |
| SimpleVariables | time | PASS | `/#d0186cd3` | 1 |  |  | 1783618505 (0x6a4fdbc9) -> 1051469866 (0x3eac282a) |
| SimpleVariables | time | PASS | `/#48981adb` | 1 |  |  | 1872588170 (0x6f9d6d8a) -> 3612088291 (0xd74c17e3) |
| SimpleVariables | time | ROAM | `/#c8893d05` | 1 |  |  | 11 -> 8 |
| SimpleVariables | time | ROAM | `/#fb8c5018` | 1 |  |  | 28 -> 0 |
| SimpleVariables | time | ROAM | `/#dbcb068b` | 1 |  |  | 20 -> 21 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620{}/#c5730137` | 93 |  |  | Id=c0000002]/#fc8f2620{?Guids=6253480954643811596}/#c5730137: 6 -> 7 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620{}` |  | 20 |  | ?InventoryId=c0000002]/#fc8f2620{?Guids=8395326936396604351}: {#c5730137=5, #be8e255c=736994378, #12ae4287=3510683575, ?Quantities=1} |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620/?EquippedFlags[]` |  | 20 |  | entories[?InventoryId=c0000002]/#fc8f2620/?EquippedFlags[+0]: false |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/?Guids[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/?Guids[+0]: 8395326936396612137 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/#c5730137[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/#c5730137[+0]: 30 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/#be8e255c[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/#be8e255c[+0]: 3589628528 (0xd5f56270) |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/#12ae4287[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/#12ae4287[+0]: 576059957 (0x2255fa35) |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/?Quantities[]` |  | 1 |  | Inventories[?InventoryId=c0000002]/#6ebbccb1/?Quantities[+0]: 1 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/?EquippedFlags[]` |  | 1 |  | entories[?InventoryId=c0000002]/#6ebbccb1/?EquippedFlags[+0]: true |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/?ModShops[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/?ModShops[+0]: 0 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/?ParkingSpots[]` |  | 1 |  | ventories[?InventoryId=c0000002]/#6ebbccb1/?ParkingSpots[+0]: 0 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/#851442d9[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/#851442d9[+0]: 1132238284 (0x437c95cc) |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/#b3d46c50[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/#b3d46c50[+0]: 0 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/#a5a2cfed[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/#a5a2cfed[+0]: 0 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/?SaveKeys[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/?SaveKeys[+0]: 554386956 (0x210b460c) |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/#28ce0fff[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/#28ce0fff[+0]: 2048 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/Owners[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/Owners[+0]: 120274932 (0x072b3ff4) |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/Properties[]` |  | 1 |  | ?Inventories[?InventoryId=c0000002]/#6ebbccb1/Properties[+0]: 0 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/#a0481ea1[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/#a0481ea1[+0]: 0 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/#cba9e511[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/#6ebbccb1/#cba9e511[+0]: 0 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/?LastUsedFlags[]` |  | 1 |  | entories[?InventoryId=c0000002]/#6ebbccb1/?LastUsedFlags[+0]: true |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1/?LastRadioStations[]` |  | 1 |  | ries[?InventoryId=c0000002]/#6ebbccb1/?LastRadioStations[+0]: 0 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4{}/#c5730137` | 3 |  |  | Id=c0000002]/#c500ddf4{?Guids=6253480954643811751}/#c5730137: 35 -> 39 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#9098d12e{}/#c5730137` | 11 |  |  | Id=c0000002]/#9098d12e{?Guids=6253480954643811749}/#c5730137: 1 -> 0 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#9098d12e{}` |  | 50 |  | ?InventoryId=c0000002]/#9098d12e{?Guids=8395326936396604041}: {#c5730137=0, #be8e255c=1702170547, #12ae4287=755611221, ?Quantities=1, #9dac6294=0} |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/Items[]` |  | 93 | 22 | /?Inventories[?InventoryId=c0000002]/Items[+9]: 2 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/?ParentGuids[]` | 2 | 18 | 10 | /?Inventories[?InventoryId=c0000002]/?ParentGuids[+0]: 6253480954643811748 |
| Inventory_2 | inventory / money | FLOW | `/?Inventories[]/#9098d12e/?EquippedFlags[]` |  | 50 |  | ntories[?InventoryId=c0000002]/#9098d12e/?EquippedFlags[+11]: false |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}/?NumClaims` | 12 |  |  | ventoryId=c0000002]/#767f4a33{#1234eb01=9a14ea5d}/?NumClaims: 1 -> 2 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}` |  | 11 |  | ntories[?InventoryId=c0000002]/#767f4a33{#1234eb01=f4a0b45a}: {?NumClaims=1} |
| UnlockInfo_2_0 | unlocks | FLOW | `{}/#d681b464` | 1 |  |  | {#c17a88eb=a9e71827}/#d681b464: 0 -> 2 |
| UnlockInfo_2_0 | unlocks | FLOW | `{}` |  | 4 |  | {#c17a88eb=5a9a00a4}: {#d681b464=15} |
| UnlockInfo_2_1 | unlocks | FLOW | `{}/#d681b464` | 4 |  |  | {#c17a88eb=711ebc42}/#d681b464: 0 -> 15 |
| UnlockInfo_2_1 | unlocks | FLOW | `{}` |  | 1 |  | {#c17a88eb=7332ab2e}: {#d681b464=15} |
| PlayerPed | player | PASS | `/#4e97df33` | 1 |  |  | 3495461279 (0xd058819f) -> 120274932 (0x072b3ff4) |
| PlayerPed | player | ROAM | `/Position/$x` | 1 |  |  | -2755.419678 -> -5365.063477 |
| PlayerPed | player | ROAM | `/Position/$y` | 1 |  |  | -2915.059814 -> 3482.206787 |
| PlayerPed | player | ROAM | `/Position/$z` | 1 |  |  | 12.293657 -> 66.828415 |
| PlayerPed | player | ROAM | `/#0834e1d0` | 1 |  |  | 130.0 -> 170.0 |
| PlayerDiscoverables_2 | world state | PASS | `[]{}` |  | 13 |  | [#53786a88=0]{?NameHashes=417a8ccf}: {Flags=1} |
| RadioStations | world state | ROAM | `/#b850c717[]/?HistorySpace[]` |  | 72 |  | /#b850c717[1]/?HistorySpace[+0]: 1354054031 (0x50b5398f) |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 20 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 1320120846 (0x4eaf720e) -> 2143513346 (0x7fc36b02) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.245283 -> 0.480573 |
| RadioStations | world state | ROAM | `/RadioStations[]/#59d49364[]/?HistorySpace[]` |  | 63 |  | fd=f3992334]/#59d49364[#2a02e6b1=2be42a81]/?HistorySpace[+0]: 2391526884 (0x8e8bcde4) |
| RadioStations | world state | ROAM | `/RadioStations[]/#b04c93ed/?HistorySpace[]` |  | 31 |  | adioStations[#8df2d2fd=f2082835]/#b04c93ed/?HistorySpace[+0]: 2649716670 (0x9def77be) |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 6 |  |  | /RadioStations[#8df2d2fd=a9a65866]/#e935988b: 736373377 (0x2be42a81) -> 1759311660 (0x68dcf72c) |
| Vehicles | vehicles | PASS | `[]/id` |  | 1 |  | [id=210b460c]/id: 554386956 (0x210b460c) |
| Vehicles | vehicles | PASS | `[]/version` |  | 1 |  | [id=210b460c]/version: 1 |
| Vehicles | vehicles | ROAM | `[]/crc` |  | 1 |  | [id=210b460c]/crc: 3134285008 (0xbad164d0) |
| Vehicles | vehicles | ROAM | `[]/bytes[]` |  | 822 |  | [id=210b460c]/bytes[0]: 54 |
| Persistence | time | ROAM | `/#c8893d05` | 1 |  |  | 11 -> 8 |
| Persistence | time | ROAM | `/#fb8c5018` | 1 |  |  | 28 -> 0 |
| Persistence | time | ROAM | `/#dbcb068b` | 1 |  |  | 20 -> 21 |
| Audio | world state | PASS | `/#09244cb9[]/?ZoneVariables[]/#68c841ea` |  |  | 1 | /#09244cb9[#179de28f=aa997090]/?ZoneVariables[0]/#68c841ea: 2834343000 (0xa8f0a458) |
| Audio | world state | PASS | `/#09244cb9[]/?ZoneVariables[]/?VariableValue` |  |  | 1 | 9244cb9[#179de28f=aa997090]/?ZoneVariables[0]/?VariableValue: 1.0 |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  |  | 7 | /#09244cb9[#179de28f=93f59fb7]/#179de28f: 2482347959 (0x93f59fb7) |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` | 3 |  | 7 | /#09244cb9[#179de28f=93f59fb7]/#2777c4ad: false |
| OpportunityDataStorage | unlocks | FLOW | `[]/$key` |  | 1 |  | [$key=0x4fdf20e8]/$key: "0x4fdf20e8"  <text "Jason's Keys House"> |
| OpportunityDataStorage | unlocks | FLOW | `[]/flags` |  | 1 |  | [$key=0x4fdf20e8]/flags: 1 |
| OpportunityDataStorage | unlocks | FLOW | `[]/owner` |  | 1 |  | [$key=0x4fdf20e8]/owner: 1 |
| ContentTags | unlocks | FLOW | `[]/?TagId` |  | 8 |  | [?TagId=0x5e9c6225]/?TagId: "0x5e9c6225" |
| ContentTags | unlocks | FLOW | `[]/#c4a17a2d` |  | 8 |  | [?TagId=0x5e9c6225]/#c4a17a2d: 0 |
| ContentTags | unlocks | FLOW | `[]/#75ccd129` |  | 8 |  | [?TagId=0x5e9c6225]/#75ccd129: 0 |
| Discovery | world state | FLOW | `/?FlagState[]/Name` |  | 3 |  | /?FlagState[Name=0x4fdf20e8]/Name: "0x4fdf20e8"  <text "Jason's Keys House"> |
| Discovery | world state | FLOW | `/?FlagState[]/?StateFlags` |  | 3 |  | /?FlagState[Name=0x4fdf20e8]/?StateFlags: 128 |
| Discovery | world state | FLOW | `/?DiscoveryOrder[]` |  | 1 |  | /?DiscoveryOrder[+0]: "0x03da4607"  <mission int_chase "Gone Fishing"> |
| Discovery | world state | ROAM | `/Discovered[]` |  | 3 | 6 | /Discovered[-0]: "0x095b7c6a"  <name stripclub> |
| Discovery | world state | ROAM | `/#713b0597[]/Name` |  | 2 | 27 | /#713b0597[Name=0x9978380b]/Name: "0x9978380b" |
| Discovery | world state | ROAM | `/#713b0597[]/Hash` |  | 2 | 27 | /#713b0597[Name=0x9978380b]/Hash: 2543687716 (0x979d9824) |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$bits` |  | 2 | 27 | /#713b0597[Name=0x9978380b]/Discovered/$bits: 6 |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$content` |  | 2 | 27 | /#713b0597[Name=0x9978380b]/Discovered/$content: "int_array" |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$data[]` | 32 | 2 | 39 | /#713b0597[Name=0x9978380b]/Discovered/$data[0]: "0x00000028" |
| WorldEvents_2 | world state | PASS | `/#4eaa5ba8/#126c38b0[]` |  |  | 4 | /#4eaa5ba8/#126c38b0[-0]: 3547716793 (0xd375dcb9) |
| WorldEvents_2 | world state | PASS | `/#4eaa5ba8/#3fe7456c[]` |  |  | 4 | /#4eaa5ba8/#3fe7456c[-0]: 35748 |
| WorldEvents_2 | world state | PASS | `/#4eaa5ba8/#2db5fcdb[]` |  |  | 4 | /#4eaa5ba8/#2db5fcdb[-0]: 0 |
| WorldEvents_2 | world state | PASS | `/#4eaa5ba8/Categories[]` |  |  | 4 | /#4eaa5ba8/Categories[-0]: 0 |
| WorldEvents_2 | world state | FLOW | `/#948aee30[]` |  | 2 | 1 | /#948aee30[-0]: 16023068214568547992 |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 2 |  |  | /?CooldownGroups{Names=4fdc9a4f}/#3fe7456c: 23734 -> 137328 (0x00021870) |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}` |  | 3 | 1 | /?CooldownGroups{Names=f28fabee}: {#3fe7456c=53734} |
| Stats_2 | stats | PASS | `#40ee3695/#70e5cd16` | 2 |  |  | /#40ee3695/#70e5cd16.#8870468e@#25350e5c: 0 -> 3995823235 (0xee2b6c83)  <text "Healthy"> |
| Stats_2 | stats | PASS | `#40ee3695/#875b5e28` | 2 |  |  | /#40ee3695/#875b5e28.#8870468e@#25350e5c: 0 -> 669051492 (0x27e0ea64)  <name healthy> |
| Stats_2 | stats | PASS | `#456ae73c/#88b7a27f` | 1 |  |  | /#456ae73c/#88b7a27f.#00000000@int_prolo: 0 -> 1 |
| Stats_2 | stats | PASS | `#97232209/#6c7628d0` | 1 |  |  | /#97232209/#6c7628d0.#00000000@int_prolo: 0 -> 55766 |
| Stats_2 | stats | PASS | `?IntData/#29bf0dee` | 1 |  |  | /?IntData/#29bf0dee.muscle@#25350e5c: 0 -> 2 |
| Stats_2 | stats | PASS | `?IntData/#2c89e9c5` | 4 |  |  | /?IntData/#2c89e9c5.#00775f17@#b3634b85: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#6a2101ee` | 1 |  |  | /?IntData/#6a2101ee.muscle@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#702d5a0c` | 1 |  |  | /?IntData/#702d5a0c.#00000000@story000: -1731698902 (0x98c85f2a)  <mission int_cred "Prologue"> -> 1645420341 (0x62131f35)  <mission int_prolo "Prolog |
| Stats_2 | stats | PASS | `?IntData/studied` | 3 |  |  | /?IntData/studied.#2b12592f@story000: 1 -> 2 |
| Stats_2 | stats | FLOW | `?FloatData/#d3526971` | 3 |  |  | /?FloatData/#d3526971.#00000000@story000: 0.5 -> 1.0 |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 2 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 0 -> 116595 (0x0001c773) |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#b3634b85: 1563758193 (0x5d350e71) -> 1563864813 (0x5d36aeed) |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 0 -> 116595 (0x0001c773) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 241583 (0x0003afaf) -> 358178 (0x00057722) |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 3 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 0 -> 3040 |
| Stats_2 | stats | ROAM | `#97232209/time` | 8 |  |  | /#97232209/time.#8b00064c@#b3634b85: 40996 -> 127796 (0x0001f334) |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 2 -> 8 |
| Stats_2 | stats | ROAM | `?IntData/#8f831c79` | 6 |  |  | /?IntData/#8f831c79.#8b00064c@#b3634b85: 1 -> 2 |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/#65121749` | 1 |  |  | [$key=0xd058819f]/#cabbe057[1]/#65121749: "0x815e5587" -> "0xaa4393dc" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/?Asset/?Drawable` | 3 |  |  | /#cabbe057[1]/States[?StateName=0x44e21c90]/?Asset/?Drawable: "0x6d4ab587693d571a" -> "0x779ccb8a8cefa03d" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/?Asset/Normal` | 3 |  |  | 9f]/#cabbe057[1]/States[?StateName=0x44e21c90]/?Asset/Normal: "0x8fb944b69c22783e" -> "0x1bbc11140b617f74" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/?Asset/Material` | 3 |  |  | ]/#cabbe057[1]/States[?StateName=0x44e21c90]/?Asset/Material: "0x0a25aab11280cb10" -> "0x652d4168935244f6" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/#1d52bc91` | 3 |  |  | 58819f]/#cabbe057[1]/States[?StateName=0x44e21c90]/#1d52bc91: "0x9c572c78" -> "0x00000000" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/#12f85293[]/$key` |  |  | 3 | tates[?StateName=0x44e21c90]/#12f85293[$key=0x179c8d5c]/$key: "0x179c8d5c" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/#12f85293[]/Item` |  |  | 3 | tates[?StateName=0x44e21c90]/#12f85293[$key=0x179c8d5c]/Item: "0x1c9594f8" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/?Asset/Albedo` | 1 |  |  | 9f]/#cabbe057[1]/States[?StateName=0x7f1615e5]/?Asset/Albedo: "0x2e67967223889f9d" -> "0x952e9bd87d7684fe" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/#c4d75d79` | 1 |  |  | [$key=0xd058819f]/#cabbe057[1]/#c4d75d79: 0 -> 255 |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/#f4fb3dec` | 1 |  |  | [$key=0xd058819f]/#cabbe057[1]/#f4fb3dec: 0 -> 255 |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/#ab5d2a85` | 1 |  |  | [$key=0xd058819f]/#cabbe057[1]/#ab5d2a85: 0 -> 255 |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/#e13ebaf8` | 1 |  |  | [$key=0xd058819f]/#cabbe057[1]/#e13ebaf8: "0xec2c2325" -> "0x24e54838" |
| PlayerAppearance | player | PASS | `[]/#3d5b2169[]/?CurrentLevel` | 4 |  |  | [$key=0xd058819f]/#3d5b2169[$key=0x186c51d3]/?CurrentLevel: 0 -> -1 |
| PlayerAppearance | player | PASS | `[]/#3d5b2169[]/#da6c7318` | 4 |  |  | [$key=0xd058819f]/#3d5b2169[$key=0x186c51d3]/#da6c7318: 0.159722 -> 0.0 |
| PlayerAppearance | player | FLOW | `[]/#cabbe057[]/#12f85293[]/Item` | 5 |  |  | [$key=0xd058819f]/#cabbe057[1]/#12f85293[3]/Item: "0xd01f630c"  <name wrap> -> "0x5b14313e" |
| PlayerAppearance | player | ROAM | `[]/?SavedOutfits[]/#fb5bb20d[]/#65121749` | 6 | 52 | 25 | [$key=0x1116fccb]/#fb5bb20d[?StateName=0x44e21c90]/#65121749: "0x0ef64932" -> "0xafec22c6" |
| PlayerAppearance | player | ROAM | `[]/?SavedOutfits[]/#fb5bb20d[]/?StateName` | 2 | 52 | 25 | $key=0x1116fccb]/#fb5bb20d[?StateName=0x502d63b8]/?StateName: "0x502d63b8" |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 128 -> 0 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#0a320cad` | 1 |  |  | [$key=0xd058819f]/#86a96822/#0a320cad: 0.406203 -> 0.0 |
| PlayerAppearance | player | ROAM | `[]/#3d5b2169[]/#2fac2352` | 4 |  |  | [$key=0xd058819f]/#3d5b2169[$key=0x186c51d3]/#2fac2352: 1563675393 (0x5d33cb01) -> 1563863613 (0x5d36aa3d) |
| PlayerAppearance | player | ROAM | `[]/#3d5b2169[]/#2e28c832` | 4 |  |  | [$key=0xd058819f]/#3d5b2169[$key=0x186c51d3]/#2e28c832: 1563675393 (0x5d33cb01) -> 1563863613 (0x5d36aa3d) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 12 | 1 | /#b1c573d9/#aabfe8db[Id=92396b93]/Id: -1841730669 (0x92396b93) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 12 | 1 | /#b1c573d9/#aabfe8db[Id=92396b93]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` |  | 12 | 1 | /#b1c573d9/#aabfe8db[Id=92396b93]/#7c27f103: 0 |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?ArticleId` |  | 9 | 1 | /#fd98f03c[-0]/?ArticleId: "0x00000000" |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?postFlags` |  | 9 | 1 | /#fd98f03c[-0]/?postFlags: 0 |
| ScriptSocialMedia | phone / messages | PASS | `/#362c6e84[]/?AccountId` |  | 15 | 1 | /#362c6e84[-0]/?AccountId: "0x00000000" |
| ScriptSocialMedia | phone / messages | ROAM | `/#362c6e84[]/#cb172033` |  | 15 | 1 | /#362c6e84[-0]/#cb172033: 0 |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/?PostId` | 329 |  |  | /#480afae2[0]/?PostId: "0x00000000" -> "0x5709ac56" |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/#56350faf` | 286 |  |  | /#480afae2[0]/#56350faf: 0 -> 2097184 (0x00200020) |
| ScriptSocialMedia | phone / messages | ROAM | `/#86d3b6b4[]/#42766640` |  | 12 | 1 | /#86d3b6b4[-0]/#42766640: "0x00000000" |
| ScriptSocialMedia | phone / messages | ROAM | `/#86d3b6b4[]/?PostId` |  | 12 | 1 | /#86d3b6b4[-0]/?PostId: "0x00000000" |
| ScriptSocialMedia | phone / messages | ROAM | `/#58dbe7f0[]/?PostIndex` |  | 54 |  | /#58dbe7f0[?PostIndex=139]/?PostIndex: 139 |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Hash` | 151 |  |  | /#2c453141[330]/Hash: 0 -> -1595943844 (0xa0dfd45c) |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Status` | 151 |  |  | /#2c453141[330]/Status: 0 -> 1056784 (0x00102010) |
| ScriptTextMessage | phone / messages | FLOW | `/#9f05e695[]/Hash` | 9 |  |  | /#9f05e695[0]/Hash: 0 -> 1692665013 (0x64e404b5) |
| ScriptCellphoneSim | phone / messages | FLOW | `/#30aa3b16[]/#553929af` | 2 |  |  | /#30aa3b16[?SimId=0x87435872]/#553929af: "0x00000000" -> "0x64e404b5" |
| ScriptCellphoneSim | phone / messages | FLOW | `/#3c6eac0e[]/?ContactId` |  | 17 | 1 | /#3c6eac0e[-0]/?ContactId: 0 |
| ScriptCellphoneSim | phone / messages | FLOW | `/#3c6eac0e[]/#26ca8c5c` |  | 17 | 1 | /#3c6eac0e[-0]/#26ca8c5c: false |
| ScriptCellphoneSim | phone / messages | FLOW | `/#3c6eac0e[]/#6c35465f[]` |  | 20 |  | /#3c6eac0e[+0]/#6c35465f[0]: "0x87435872" |
| ScriptCellphoneSim | phone / messages | ROAM | `/#30aa3b16[]/#11b4931e` | 2 |  |  | /#30aa3b16[?SimId=0x87435872]/#11b4931e: 0 -> 2 |
| ScriptContentPersistent | world state | PASS | `/#7e28a2a9[]/Key` |  | 1 |  | /#7e28a2a9[Key=0x0ccbcfb0]/Key: "0x0ccbcfb0" |
| ScriptContentPersistent | world state | PASS | `/#7e28a2a9[]/Value` |  | 1 |  | /#7e28a2a9[Key=0x0ccbcfb0]/Value: true |
| ScriptOutfits | inventory / money | PASS | `/#49c1a68a[]/?InventoryId` |  | 5 | 1 | /#49c1a68a[-0]/?InventoryId: 0 |
| ScriptOutfits | inventory / money | PASS | `/#49c1a68a[]/?ItemCategory` |  | 5 | 1 | /#49c1a68a[-0]/?ItemCategory: 0 |
| ScriptOutfits | inventory / money | PASS | `/#49c1a68a[]/Item` |  | 5 | 1 | /#49c1a68a[-0]/Item: 0 |
| ScriptOutfits | inventory / money | PASS | `/#3614fa8b[]/?KitHash` | 1 |  |  | /#3614fa8b[?InventoryId=c0000002]/?KitHash: -2124524153 (0x815e5587) -> -1438411812 (0xaa4393dc) |
| ScriptCharacterPhysique | player | FLOW | `/#2c2a78ac[]/#84e05b57` | 3 |  |  | /#2c2a78ac[#dc34ebfa=9]/#84e05b57: 1563622071 (0x5d32fab7) -> 1565078329 (0x5d493339) |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563622080 (0x5d32fac0) -> 1563696000 (0x5d341b80) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1563622055 (0x5d32faa7) -> 1565078313 (0x5d493329) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563622080 (0x5d32fac0) -> 1563696000 (0x5d341b80) |
| ScriptVehicleTracking | vehicles | PASS | `/#0e889caa[]/#fc9de891` | 1 |  |  | /#0e889caa[#19c179a3=0]/#fc9de891: 0 -> 1132238284 (0x437c95cc) |
| ScriptVehicleTracking | vehicles | PASS | `/#e2508dec[]/#fc9de891` | 1 |  |  | /#e2508dec[0]/#fc9de891: 0 -> 1132238284 (0x437c95cc) |
| ScriptVehicleTracking | vehicles | PASS | `/#7babc747[]/#fc9de891` | 1 |  |  | /#7babc747[Owner=072b3ff4]/#fc9de891: -1 -> 1132238284 (0x437c95cc) |
| ScriptVehicleTracking | vehicles | PASS | `/#3d57e495/#4bdf9597` | 1 |  |  | 2 -> 1 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$x` | 1 |  |  | /#e2508dec[0]/Position/$x: 0.0 -> -2339.146973 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$y` | 1 |  |  | /#e2508dec[0]/Position/$y: 0.0 -> -5535.504883 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$z` | 1 |  |  | /#e2508dec[0]/Position/$z: 0.0 -> 2.0 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Heading` | 1 |  |  | /#e2508dec[0]/Heading: 0.0 -> 3.13 |
| ScriptTutorials | unlocks | FLOW | `/#f97544d0[]/Id` |  | 9 |  | /#f97544d0[Id=0x91cc3070]/Id: "0x91cc3070" |
| ScriptAmbientObjective | objective log | PASS | `/#f0bdb803[]/Id` | 1 |  |  | /#f0bdb803[#af496451=0]/Id: "0x00000000" -> "0x829a9fec" |
| ScriptAmbientObjective | objective log | PASS | `/#f0bdb803[]/Flags` | 1 |  |  | /#f0bdb803[#af496451=0]/Flags: 0 -> 11 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?CharacterHash` |  | 1 | 1 | /#b77ca06f[?OutfitName=73bdf999]/?CharacterHash: -799506017 (0xd058819f) |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?OutfitName` |  | 1 | 1 | /#b77ca06f[?OutfitName=73bdf999]/?OutfitName: 1941830041 (0x73bdf999) |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#477567c0` |  | 1 | 1 | /#b77ca06f[?OutfitName=73bdf999]/#477567c0: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?ReplaceAll` |  | 1 | 1 | /#b77ca06f[?OutfitName=73bdf999]/?ReplaceAll: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/Slot` |  | 1 | 1 | /#b77ca06f[?OutfitName=73bdf999]/Slot: 0 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#8eb9f985` |  | 1 | 1 | /#b77ca06f[?OutfitName=73bdf999]/#8eb9f985: 0 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#2bc9c355` |  | 1 | 1 | /#b77ca06f[?OutfitName=73bdf999]/#2bc9c355: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#de26ece4` |  | 1 | 1 | /#b77ca06f[?OutfitName=73bdf999]/#de26ece4: 2 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?KitHash` |  | 1 | 1 | /#b77ca06f[?OutfitName=73bdf999]/?KitHash: "0x00000000" |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?HashState` |  | 1 | 1 | /#b77ca06f[?OutfitName=73bdf999]/?HashState: "0x44e21c90"  <name base> |
| ScriptInitialSpawn | player | PASS | `/#dee94c27/?LastPlayerCharacter` | 1 |  |  | -799506017 (0xd058819f) -> 120274932 (0x072b3ff4) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$x` | 1 |  |  | -2755.419678 -> -5365.063477 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$y` | 1 |  |  | -2915.059814 -> 3482.206787 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$z` | 1 |  |  | 12.293676 -> 66.828415 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563622080 (0x5d32fac0) -> 1563696000 (0x5d341b80) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796055803 (0x6b0da2fb) -> 1796071435 (0x6b0de00b) |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/#ea0ddfb4` |  | 1 |  | /#7ed0c5af[#ea0ddfb4=0x62131f35]/#ea0ddfb4: "0x62131f35"  <mission int_prolo "Prologue"> |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/?CompletionType` |  | 1 |  | /#7ed0c5af[#ea0ddfb4=0x62131f35]/?CompletionType: 1 |
| ScriptWorldEventSequence | world state | PASS | `/#d1537274/?SourceContent` | 1 |  |  | "707a0de9-7d7c-457e-b074-5c54b3437213" -> "e95f442d-9d00-41b4-ad4b-a4af46cf6e27" |
| ScriptWorldEventSequence | world state | PASS | `/#d1537274/?TargetContent` | 1 |  |  | "e95f442d-9d00-41b4-ad4b-a4af46cf6e27" -> "0771a91a-fd59-4ccb-9b26-0fe91ddc7281" |
| ScriptTemperament | player | PASS | `/#e333f7bf/#f9c436a3` | 1 |  |  | 0 -> 411 |
| ScriptRadioFlow | phone / messages | PASS | `/#bc15b440[]/?StationId` |  | 1 |  | /#bc15b440[?StationId=0xa7e557a1]/?StationId: "0xa7e557a1"  <text "VCRR"> |
| ScriptRadioFlow | phone / messages | PASS | `/#bc15b440[]/?TrackId` |  | 1 |  | /#bc15b440[?StationId=0xa7e557a1]/?TrackId: "0x42c5aeda" |
| ScriptRadioFlow | phone / messages | PASS | `/#bc15b440[]/Unlocked` |  | 1 |  | /#bc15b440[?StationId=0xa7e557a1]/Unlocked: true |

## chapter 1 start -> Gone Fishing passed (pass)
completion +int_chase (03da4607); autosave v3 written right after the pass

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| FogOfWar | world state | PASS | `/#31bfd061[]/#bf2c8a79` |  | 42 | 5 | /#31bfd061[-0]/#bf2c8a79: 2306811097 (0x897f24d9) |
| FogOfWar | world state | PASS | `/#31bfd061[]/?regionType` |  | 42 | 5 | /#31bfd061[-0]/?regionType: 1 |
| SimpleVariables | time | ROAM | `/#c8893d05` | 1 |  |  | 8 -> 10 |
| SimpleVariables | time | ROAM | `/#fb8c5018` | 1 |  |  | 0 -> 1 |
| SimpleVariables | time | ROAM | `/#ae65d6cb` | 1 |  |  | 0 -> 1 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620{}/#c5730137` | 85 |  |  | Id=c0000002]/#fc8f2620{?Guids=8395326936396604351}/#c5730137: 5 -> 6 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620{}` |  | 28 | 1 | InventoryId=c0000002]/#fc8f2620{?Guids=-5966038591054957986}: {#c5730137=52, #be8e255c=2084597891  <text "Cash">, #12ae4287=3461647605, ?Quantities=20 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620/?EquippedFlags[]` |  | 30 | 3 | ntories[?InventoryId=c0000002]/#fc8f2620/?EquippedFlags[+99]: false |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1{}/#c5730137` | 1 |  |  | Id=c0000002]/#6ebbccb1{?Guids=8395326936396612137}/#c5730137: 30 -> 29 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1{}/#28ce0fff` | 1 |  |  | Id=c0000002]/#6ebbccb1{?Guids=8395326936396612137}/#28ce0fff: 2048 -> 2064 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1{}/?LastRadioStations` | 1 |  |  | 02]/#6ebbccb1{?Guids=8395326936396612137}/?LastRadioStations: 0 -> 1817730028 (0x6c585bec)  <text "Emotion 98.3"> |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4{}/#c5730137` | 1 |  |  | Id=c0000002]/#c500ddf4{?Guids=6253480954643811751}/#c5730137: 39 -> 19 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4{}` |  | 5 |  | InventoryId=c0000002]/#c500ddf4{?Guids=-5966038591056015863}: {#c5730137=19, #be8e255c=908866430, #12ae4287=2054733901, ?Quantities=1, #4b22373a=0, #c |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4/?EquippedFlags[]` |  | 5 |  | entories[?InventoryId=c0000002]/#c500ddf4/?EquippedFlags[+3]: false |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4/#c84eb3e9[]` |  | 5 |  | /?Inventories[?InventoryId=c0000002]/#c500ddf4/#c84eb3e9[+3]: true |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4/#0882cd47[]` |  | 5 |  | /?Inventories[?InventoryId=c0000002]/#c500ddf4/#0882cd47[+3]: true |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4/#590ad213[]` |  | 5 |  | /?Inventories[?InventoryId=c0000002]/#c500ddf4/#590ad213[+3]: false |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/Items[]` | 6 | 37 | 5 | /?Inventories[?InventoryId=c0000002]/Items[+98]: 1553 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/?ParentGuids[]` | 1 | 42 | 32 | /?Inventories[?InventoryId=c0000002]/?ParentGuids[+5]: -5966038591056015862 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#62edb0ef[]` |  | 5 |  | /?Inventories[?InventoryId=c0000002]/#62edb0ef[+0]: "0x362c337e" |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#9098d12e{}/#9dac6294` | 10 |  |  | Id=c0000003]/#9098d12e{?Guids=8395326936396603685}/#9dac6294: 0 -> 1155669136 (0x44e21c90)  <name base> |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#1085013f{}/#c5730137` | 1 |  |  | Id=c0000003]/#1085013f{?Guids=6253480954643811756}/#c5730137: 3 -> 5 |
| Inventory_2 | inventory / money | FLOW | `/?Inventories[]/#9098d12e/?EquippedFlags[]` | 6 |  |  | entories[?InventoryId=c0000003]/#9098d12e/?EquippedFlags[13]: false -> true |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}/?NumClaims` | 12 |  |  | ventoryId=c0000002]/#767f4a33{#1234eb01=9a14ea5d}/?NumClaims: 2 -> 3 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}` |  | 33 |  | ntories[?InventoryId=c0000002]/#767f4a33{#1234eb01=68869244}: {?NumClaims=1} |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#c500ddf4{}/#c0251e62` | 1 |  |  | Id=c0000003]/#c500ddf4{?Guids=6253480954643812534}/#c0251e62: 4294967295 (0xffffffff) -> 0 |
| UnlockInfo_2_0 | unlocks | FLOW | `{}/#d681b464` | 44 |  |  | {#c17a88eb=57df0168}/#d681b464: 0 -> 9 |
| UnlockInfo_2_0 | unlocks | FLOW | `{}` |  | 21 |  | {#c17a88eb=33a00291}: {#d681b464=14} |
| UnlockInfo_2_1 | unlocks | FLOW | `{}/#d681b464` | 42 |  |  | {#c17a88eb=21d08936}/#d681b464: 0 -> 9 |
| UnlockInfo_2_1 | unlocks | FLOW | `{}` |  | 12 |  | {#c17a88eb=7bcb8955}: {#d681b464=14} |
| PlayerPed | player | ROAM | `/Position/$x` | 1 |  |  | -5365.063477 -> -2351.14209 |
| PlayerPed | player | ROAM | `/Position/$y` | 1 |  |  | 3482.206787 -> -5526.396973 |
| PlayerPed | player | ROAM | `/Position/$z` | 1 |  |  | 66.828415 -> 6.997311 |
| PlayerDiscoverables_2 | world state | PASS | `[]{}` |  | 2 |  | [#53786a88=3]{?NameHashes=ba1a380d}: {Flags=3} |
| PlayerDiscoverables_2 | world state | PASS | `[]/?NameHashes[]` |  | 2 |  | [#53786a88=5]/?NameHashes[+0]: 1805201134 (0x6b992eee) |
| PlayerDiscoverables_2 | world state | PASS | `[]/Flags[]` |  | 2 |  | [#53786a88=5]/Flags[+0]: 1 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#f4a5b041/$w` |  | 10 |  | /#cb9a5ac1[+0]/#f4a5b041/$w: 0.136072 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#2aa50671` |  | 10 |  | /#cb9a5ac1[+0]/#2aa50671: 1.172084 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#ca6f9daa` |  | 10 |  | /#cb9a5ac1[+0]/#ca6f9daa: 1.0 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/displacement` |  | 10 |  | /#cb9a5ac1[+0]/displacement: 0.0 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#942ad2e8` |  | 10 |  | /#cb9a5ac1[+0]/#942ad2e8: 0.0 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#fca27961` |  | 10 |  | /#cb9a5ac1[+0]/#fca27961: -0.095399 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#0eb31d82` |  | 10 |  | /#cb9a5ac1[+0]/#0eb31d82: 0.995398 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#9567aaed` |  | 10 |  | /#cb9a5ac1[+0]/#9567aaed: -0.009054 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#02f4d220` |  | 10 |  | /#cb9a5ac1[+0]/#02f4d220: -0.02788 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#4e02682e` |  | 10 |  | /#cb9a5ac1[+0]/#4e02682e: -0.011764 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#20418cad` |  | 10 |  | /#cb9a5ac1[+0]/#20418cad: -0.999542 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#989020e4` |  | 10 |  | /#cb9a5ac1[+0]/#989020e4: 0 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#54dc6dce` |  | 10 |  | /#cb9a5ac1[+0]/#54dc6dce: "0xe9658037" |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#ca4ba271` |  | 10 |  | /#cb9a5ac1[+0]/#ca4ba271: "0x5fca6cff" |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#5d1ec27e` |  | 10 |  | /#cb9a5ac1[+0]/#5d1ec27e: false |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#5d25c290` |  | 10 |  | /#cb9a5ac1[+0]/#5d25c290: false |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#f3041fc4` |  | 10 |  | /#cb9a5ac1[+0]/#f3041fc4: 38 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/#f4a5b041/$x` |  | 10 |  | /#cb9a5ac1[+0]/#f4a5b041/$x: 0.131204 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/#f4a5b041/$y` |  | 10 |  | /#cb9a5ac1[+0]/#f4a5b041/$y: 0.035278 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/#f4a5b041/$z` |  | 10 |  | /#cb9a5ac1[+0]/#f4a5b041/$z: -0.01477 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/rotation` |  | 10 |  | /#cb9a5ac1[+0]/rotation: 78.111366 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/age` |  | 10 |  | /#cb9a5ac1[+0]/age: 79.613037 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/#bdd63bb7` |  | 10 |  | /#cb9a5ac1[+0]/#bdd63bb7: 4149546581 (0xf7550e55) |
| RadioStations | world state | ROAM | `/#1d8112f1[]` | 2 |  |  | /#1d8112f1[84]: 0 -> 1 |
| RadioStations | world state | ROAM | `/#b850c717[]/?HistorySpace[]` |  | 108 |  | /#b850c717[1]/?HistorySpace[+0]: 1702637076 (0x657c2e14) |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 18 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 2143513346 (0x7fc36b02) -> 476030366 (0x1c5fa59e) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.480573 -> 0.865891 |
| RadioStations | world state | ROAM | `/RadioStations[]/#59d49364[]/?HistorySpace[]` |  | 82 | 10 | fd=f3992334]/#59d49364[#2a02e6b1=2be42a81]/?HistorySpace[+0]: 3891326047 (0xe7f0ec5f) |
| RadioStations | world state | ROAM | `/RadioStations[]/#b04c93ed/?HistorySpace[]` |  | 70 | 6 | adioStations[#8df2d2fd=f3992334]/#b04c93ed/?HistorySpace[+0]: 3760856243 (0xe02a1cb3) |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 4 |  |  | /RadioStations[#8df2d2fd=a9a65866]/#e935988b: 1759311660 (0x68dcf72c) -> 736373377 (0x2be42a81) |
| RadioStations | world state | ROAM | `/RadioStations[]/#37d7b549` | 1 |  |  | /RadioStations[#8df2d2fd=6c585bec]/#37d7b549: 0.0 -> 87.612007 |
| Vehicles | vehicles | ROAM | `[]/crc` | 1 |  |  | [id=210b460c]/crc: 3134285008 (0xbad164d0) -> 2245285653 (0x85d45715) |
| Vehicles | vehicles | ROAM | `[]/bytes[]` | 12 | 2535 | 15 | [id=210b460c]/bytes[0]: 54 -> 14 |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/?isComplete` | 1 |  |  | d4be2]/?savedChallenges[?challengeId=0xaf850e8d]/?isComplete: false -> true |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/$type` | 3 |  |  | d]/?savedChallenges[?challengeId=0x4554012f]/#b7440b46/$type: "0x209f39e2"  <name NULL> -> 1716046905 (0x6648cc39) |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/score` |  | 3 |  | d]/?savedChallenges[?challengeId=0x4554012f]/#b7440b46/score: 2.8619 |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/#f489d8ba` |  | 3 |  | lenges[?challengeId=0x4554012f]/#b7440b46/sourceId/#f489d8ba: "0xd27ac355"  <name dist> |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/?ItemId` |  | 3 |  | allenges[?challengeId=0x4554012f]/#b7440b46/sourceId/?ItemId: "0x5da2a411" |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/#24d122e8` |  | 3 |  | lenges[?challengeId=0x4554012f]/#b7440b46/sourceId/#24d122e8: "0x25350e5c" |
| Persistence | time | ROAM | `/#c8893d05` | 1 |  |  | 8 -> 10 |
| Persistence | time | ROAM | `/#fb8c5018` | 1 |  |  | 0 -> 1 |
| Persistence | time | ROAM | `/#ae65d6cb` | 1 |  |  | 0 -> 1 |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` | 2 | 4 | 4 | /#09244cb9[#179de28f=0f2d5978]/#2777c4ad: false -> true |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  | 4 | 4 | /#09244cb9[#179de28f=117abc38]/#179de28f: 293256248 (0x117abc38) |
| ContentTags | unlocks | FLOW | `[]/?TagId` |  | 4 | 2 | [?TagId=0x08bf977a]/?TagId: "0x08bf977a" |
| ContentTags | unlocks | FLOW | `[]/#c4a17a2d` |  | 4 | 2 | [?TagId=0x08bf977a]/#c4a17a2d: 0 |
| ContentTags | unlocks | FLOW | `[]/#75ccd129` |  | 4 | 2 | [?TagId=0x08bf977a]/#75ccd129: 0 |
| Discovery | world state | FLOW | `/?FlagState[]/?StateFlags` | 1 | 4 |  | /?FlagState[Name=0x03da4607]/?StateFlags: 320 -> 448 |
| Discovery | world state | FLOW | `/?FlagState[]/Name` |  | 4 |  | /?FlagState[Name=0x5cb7db5c]/Name: "0x5cb7db5c" |
| Discovery | world state | FLOW | `/?DiscoveryOrder[]` |  | 3 | 1 | /?DiscoveryOrder[-0]: "0x03da4607"  <mission int_chase "Gone Fishing"> |
| Discovery | world state | ROAM | `/Discovered[]` |  | 6 |  | /Discovered[+0]: "0xa17b80f7" |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$data[]` | 15 | 30 | 4 | /#713b0597[Name=0x43d760cb]/Discovered/$data[0]: "0x00000080" -> "0x00000002" |
| Discovery | world state | ROAM | `/#713b0597[]/Name` |  | 18 | 4 | /#713b0597[Name=0xe69efb52]/Name: "0xe69efb52" |
| Discovery | world state | ROAM | `/#713b0597[]/Hash` |  | 18 | 4 | /#713b0597[Name=0xe69efb52]/Hash: 2401488097 (0x8f23cce1) |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$bits` |  | 18 | 4 | /#713b0597[Name=0xe69efb52]/Discovered/$bits: 16 |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$content` |  | 18 | 4 | /#713b0597[Name=0xe69efb52]/Discovered/$content: "int_array" |
| WorldEvents_2 | world state | PASS | `/#4eaa5ba8/#126c38b0[]` |  | 17 |  | /#4eaa5ba8/#126c38b0[+0]: 3547716793 (0xd375dcb9) |
| WorldEvents_2 | world state | PASS | `/#4eaa5ba8/#3fe7456c[]` |  | 17 |  | /#4eaa5ba8/#3fe7456c[+0]: 8855 |
| WorldEvents_2 | world state | PASS | `/#4eaa5ba8/#2db5fcdb[]` |  | 17 |  | /#4eaa5ba8/#2db5fcdb[+0]: 0 |
| WorldEvents_2 | world state | PASS | `/#4eaa5ba8/Categories[]` |  | 17 |  | /#4eaa5ba8/Categories[+0]: 0 |
| WorldEvents_2 | world state | PASS | `/#4355c489/#126c38b0[]` |  | 1 |  | /#4355c489/#126c38b0[+0]: 1045522558 (0x3e51687e) |
| WorldEvents_2 | world state | PASS | `/#4355c489/#781a1d67[]` |  | 1 |  | /#4355c489/#781a1d67[+0]: 0 |
| WorldEvents_2 | world state | PASS | `/#4355c489/#da3b659a[]` |  | 1 |  | /#4355c489/#da3b659a[+0]: 0 |
| WorldEvents_2 | world state | PASS | `/#4355c489/#144f6d73[]` |  | 1 |  | /#4355c489/#144f6d73[+0]: 1 |
| WorldEvents_2 | world state | FLOW | `/#948aee30[]` |  | 12 | 1 | /#948aee30[-0]: 4894952205345648144 |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}` |  | 2 | 3 | /?CooldownGroups{Names=a49e591c}: {#3fe7456c=19461} |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 2 |  |  | /?CooldownGroups{Names=b2f598b6}/#3fe7456c: 179958 (0x0002bef6) -> 147110 (0x00023ea6) |
| PlayerCharacter | player | PASS | `/?attributeSet[]/#177caa16` | 1 |  |  | /?attributeSet[Name=0x257e5bac]/#177caa16: -25.0 -> -19.0 |
| PlayerCharacter | player | FLOW | `/?attributeSet[]/attributes[]` | 2 |  |  | /?attributeSet[Name=0x2fe5af54]/attributes[17]: 0 -> 9 |
| Enterprises | world state | PASS | `/Data[]/Id` |  | 1 |  | /Data[Id=96c8a5c5]/Id: 2529732037 (0x96c8a5c5) |
| Enterprises | world state | PASS | `/Data[]/Status` |  | 1 |  | /Data[Id=96c8a5c5]/Status: 1074 |
| Enterprises | world state | PASS | `/Data[]/#bb844da3` |  | 1 |  | /Data[Id=96c8a5c5]/#bb844da3: 0 |
| Enterprises | world state | PASS | `/Data[]/#09dc9dac` |  | 1 |  | /Data[Id=96c8a5c5]/#09dc9dac: 0 |
| Enterprises | world state | PASS | `/Data[]/#1bf795a5` |  | 1 |  | /Data[Id=96c8a5c5]/#1bf795a5: 0 |
| Enterprises | world state | PASS | `/Data[]/#917ad392` |  | 1 |  | /Data[Id=96c8a5c5]/#917ad392: 0 |
| Enterprises | world state | PASS | `/Data[]/#a515c4cc` |  | 1 |  | /Data[Id=96c8a5c5]/#a515c4cc: 0 |
| Enterprises | world state | PASS | `/Data[]/?RobbedTimestamp` |  | 1 |  | /Data[Id=96c8a5c5]/?RobbedTimestamp: 0 |
| Enterprises | world state | PASS | `/Data[]/?CooldownTimestamp` |  | 1 |  | /Data[Id=96c8a5c5]/?CooldownTimestamp: -1 |
| Enterprises | world state | PASS | `/Data[]/#61616409` |  | 1 |  | /Data[Id=96c8a5c5]/#61616409: 1564068104 (0x5d39c908) |
| Enterprises | world state | PASS | `/Data[]/#7145cc56` |  | 1 |  | /Data[Id=96c8a5c5]/#7145cc56: 1564068104 (0x5d39c908) |
| Enterprises | world state | PASS | `/Data[]/?TipId` |  | 1 |  | /Data[Id=96c8a5c5]/?TipId: 0 |
| Enterprises | world state | PASS | `/Data[]/#8182a437` |  | 1 |  | /Data[Id=96c8a5c5]/#8182a437: 0 |
| Enterprises | world state | PASS | `/Data[]/#716d040c` |  | 1 |  | /Data[Id=96c8a5c5]/#716d040c: 0 |
| Enterprises | world state | PASS | `/Data[]/#4d168bcb` |  | 1 |  | /Data[Id=96c8a5c5]/#4d168bcb: 0 |
| Enterprises | world state | PASS | `/Data[]/?ContentFlags` |  | 1 |  | /Data[Id=96c8a5c5]/?ContentFlags: 0 |
| Enterprises | world state | PASS | `/Data[]/#0a2e4b1c` |  | 1 |  | /Data[Id=96c8a5c5]/#0a2e4b1c: 0 |
| Enterprises | world state | PASS | `/Data[]/?TasksUnlocked` |  | 1 |  | /Data[Id=96c8a5c5]/?TasksUnlocked: true |
| Enterprises | world state | PASS | `/#3ee0477d[]/?IsKnown` | 1 |  |  | /#3ee0477d[Id=7f850cc4]/?IsKnown: false -> true |
| Enterprises | world state | PASS | `/#3ee0477d[]/?EscalationTimestamp` | 1 |  |  | /#3ee0477d[Id=7f850cc4]/?EscalationTimestamp: 0 -> 1563703200 (0x5d3437a0) |
| Enterprises | world state | PASS | `/#3ee0477d[]/#b3d8cbee` | 1 |  |  | /#3ee0477d[Id=7f850cc4]/#b3d8cbee: 0 -> 1 |
| Enterprises | world state | PASS | `/#3ee0477d[]/?EscalationSource` | 1 |  |  | /#3ee0477d[Id=7f850cc4]/?EscalationSource: 0 -> 64636423 (0x03da4607)  <mission int_chase "Gone Fishing"> |
| NonInteractiveEvents | world state | PASS | `/#c82b5cf9[]/$key` |  | 1 |  | /#c82b5cf9[$key=9132277961591328464]/$key: 9132277961591328464 |
| NonInteractiveEvents | world state | ROAM | `/#c82b5cf9[]/$value` |  | 1 |  | /#c82b5cf9[$key=9132277961591328464]/$value: 17631044 (0x010d0744) |
| Robbery | world state | PASS | `/History/#205b6247[]/$key` |  | 1 |  | /History/#205b6247[$key=b147bf50]/$key: 2974269264 (0xb147bf50) |
| Robbery | world state | PASS | `/History/#205b6247[]/#a3ae1222[]` |  | 2 |  | /History/#205b6247[$key=b147bf50]/#a3ae1222[0]: 1901931669 (0x715d2c95)  <name donnie> |
| Robbery | world state | PASS | `/History/#205b6247[]/#52f97399` |  | 1 |  | /History/#205b6247[$key=b147bf50]/#52f97399: 1563730203 (0x5d34a11b) |
| Robbery | world state | PASS | `/History/#205b6247[]/#28e017d8` |  | 1 |  | /History/#205b6247[$key=b147bf50]/#28e017d8: 0 |
| Robbery | world state | PASS | `/History/#205b6247[]/#874f575a` |  | 1 |  | /History/#205b6247[$key=b147bf50]/#874f575a: 0 |
| Robbery | world state | PASS | `/History/#205b6247[]/#2f3d7ea9` |  | 1 |  | /History/#205b6247[$key=b147bf50]/#2f3d7ea9: 0 |
| Robbery | world state | PASS | `/History/?LocationRecords[]/$key` |  | 1 |  | /History/?LocationRecords[$key=b147bf50]/$key: 2974269264 (0xb147bf50) |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#018b370f` |  | 1 |  | /History/?LocationRecords[$key=b147bf50]/#018b370f: 2139425988 (0x7f850cc4)  <name kingfishers> |
| Robbery | world state | PASS | `/History/?LocationRecords[]/Position/$x` |  | 1 |  | /History/?LocationRecords[$key=b147bf50]/Position/$x: -3488.930908 |
| Robbery | world state | PASS | `/History/?LocationRecords[]/Position/$y` |  | 1 |  | /History/?LocationRecords[$key=b147bf50]/Position/$y: -4487.178711 |
| Robbery | world state | PASS | `/History/?LocationRecords[]/Position/$z` |  | 1 |  | /History/?LocationRecords[$key=b147bf50]/Position/$z: 8.4245 |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#fb87ee78` |  | 1 |  | /History/?LocationRecords[$key=b147bf50]/#fb87ee78: "0x20d8bcc1" |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#b66a6d72` |  | 1 |  | /History/?LocationRecords[$key=b147bf50]/#b66a6d72: "0xcd34d4ac" |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#5f642e1b` |  | 1 |  | /History/?LocationRecords[$key=b147bf50]/#5f642e1b: "0x00000000" |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#b90290fe[]/#52f97399` |  | 1 |  | story/?LocationRecords[$key=b147bf50]/#b90290fe[0]/#52f97399: 1563730203 (0x5d34a11b) |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#b90290fe[]/#d7a98cee` |  | 1 |  | story/?LocationRecords[$key=b147bf50]/#b90290fe[0]/#d7a98cee: 1 |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#b90290fe[]/#4803c017[]` |  | 1 |  | ry/?LocationRecords[$key=b147bf50]/#b90290fe[0]/#4803c017[0]: "0x000000C1" |
| Stats_2 | stats | PASS | `#40ee3695/#0213173c` | 2 |  |  | /#40ee3695/#0213173c.zombix@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/#08027dc6` | 2 |  |  | /#40ee3695/#08027dc6.#00000000@#25350e5c: 0 -> 2 |
| Stats_2 | stats | PASS | `#40ee3695/#17ae107f` | 1 |  |  | /#40ee3695/#17ae107f.#486453f9@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/#25515669` | 2 |  |  | /#40ee3695/#25515669.#00000000@#25350e5c: 0 -> 6 |
| Stats_2 | stats | PASS | `#40ee3695/#2fd044fc` | 2 |  |  | /#40ee3695/#2fd044fc.#00000000@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/#6d8621f6` | 2 |  |  | /#40ee3695/#6d8621f6.#00000000@#25350e5c: 0 -> 6 |
| Stats_2 | stats | PASS | `#40ee3695/#7023075a` | 1 |  |  | /#40ee3695/#7023075a.#00000000@story000: 0 -> 2 |
| Stats_2 | stats | PASS | `#40ee3695/#70e5cd16` | 8 |  |  | /#40ee3695/#70e5cd16.#8b00064c@#25350e5c: 0 -> 1258983059 (0x4b0a8e93)  <text "'70 Vapid Ganado"> |
| Stats_2 | stats | PASS | `#40ee3695/#875b5e28` | 8 |  |  | /#40ee3695/#875b5e28.#8b00064c@#25350e5c: 0 -> 451015921 (0x1ae1f4f1) |
| Stats_2 | stats | PASS | `#40ee3695/#93df68c5` | 1 |  |  | /#40ee3695/#93df68c5.#00000000@story000: 0 -> 1817730028 (0x6c585bec)  <text "Emotion 98.3"> |
| Stats_2 | stats | PASS | `#40ee3695/#9b521a7c` | 1 |  |  | /#40ee3695/#9b521a7c.#00000000@story000: 0 -> 2898027529 (0xacbc6409)  <text "Worldwide FM"> |
| Stats_2 | stats | PASS | `#40ee3695/#b6cff7dd` | 1 |  |  | /#40ee3695/#b6cff7dd.#69697274@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#456ae73c/#03708456` | 1 |  |  | /#456ae73c/#03708456.#00000000@story000: 2 -> 3 |
| Stats_2 | stats | PASS | `#456ae73c/#88b7a27f` | 1 |  |  | /#456ae73c/#88b7a27f.#00000000@int_chase: 0 -> 1 |
| Stats_2 | stats | PASS | `#97232209/#1558568c` | 1 |  |  | /#97232209/#1558568c.#00000000@story000: 0 -> 1652 |
| Stats_2 | stats | PASS | `#97232209/#2b5d6907` | 1 |  |  | /#97232209/#2b5d6907.binoculars@story000: 0 -> 59850 |
| Stats_2 | stats | PASS | `#97232209/#42cf676b` | 2 |  |  | /#97232209/#42cf676b.#00000000@#25350e5c: 0 -> 104104 (0x000196a8) |
| Stats_2 | stats | PASS | `#97232209/#5e5558db` | 1 |  |  | /#97232209/#5e5558db.#00000000@story000: 1447 -> 15962 |
| Stats_2 | stats | PASS | `#97232209/#6c7628d0` | 1 |  |  | /#97232209/#6c7628d0.#00000000@int_chase: 0 -> 1003286 (0x000f4f16) |
| Stats_2 | stats | PASS | `#97232209/#9a78dc10` | 1 |  |  | /#97232209/#9a78dc10.#6910f770@story000: 0 -> 29866 |
| Stats_2 | stats | PASS | `#97232209/#d5188146` | 4 |  |  | /#97232209/#d5188146.#00000000@#25350e5c: 0 -> 20 |
| Stats_2 | stats | PASS | `#97232209/#f9493ff6` | 1 |  |  | /#97232209/#f9493ff6.#00000000@story000: 0 -> 14515 |
| Stats_2 | stats | PASS | `?BoolData/#0f4a0603` | 2 |  |  | /?BoolData/#0f4a0603.#ecf8f604@story000: false -> true |
| Stats_2 | stats | PASS | `?BoolData/#c0e2f2f6` | 1 |  |  | /?BoolData/#c0e2f2f6.#00000000@#96c8a5c5: false -> true |
| Stats_2 | stats | PASS | `?BoolData/acquired` | 1 |  |  | /?BoolData/acquired.prybar@story000: false -> true |
| Stats_2 | stats | PASS | `?FloatData/#0b275ac6` | 1 |  |  | /?FloatData/#0b275ac6.#00000000@story000: 0.0 -> 142.42424 |
| Stats_2 | stats | PASS | `?FloatData/#31c0cec0` | 1 |  |  | /?FloatData/#31c0cec0.#69697274@story000: 0.0 -> 9.174739 |
| Stats_2 | stats | PASS | `?FloatData/#48757301` | 1 |  |  | /?FloatData/#48757301.#00000000@story000: 0.0 -> 100.0 |
| Stats_2 | stats | PASS | `?FloatData/#5c287245` | 1 |  |  | /?FloatData/#5c287245.#6910f770@story000: 0.0 -> 146.176041 |
| Stats_2 | stats | PASS | `?FloatData/#63090322` | 1 |  |  | /?FloatData/#63090322.#00000000@story000: 0.0 -> 2.019738 |
| Stats_2 | stats | PASS | `?FloatData/#ea5d9ff6` | 4 |  |  | /?FloatData/#ea5d9ff6.#00000000@story000: 0.0 -> 165.657104 |
| Stats_2 | stats | PASS | `?IntData/#0076aebf` | 10 |  |  | /?IntData/#0076aebf.#064dadad@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#2c89e9c5` | 4 |  |  | /?IntData/#2c89e9c5.#00775f17@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#39e665be` | 2 |  |  | /?IntData/#39e665be.#336165a1@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#702d5a0c` | 1 |  |  | /?IntData/#702d5a0c.#00000000@story000: 1645420341 (0x62131f35)  <mission int_prolo "Prologue"> -> 64636423 (0x03da4607)  <mission int_chase "Gone Fis |
| Stats_2 | stats | PASS | `?IntData/#89230bdc` | 1 |  |  | /?IntData/#89230bdc.#00000000@story000: 1 -> 9 |
| Stats_2 | stats | PASS | `?IntData/#8f8b4b2d` | 1 |  |  | /?IntData/#8f8b4b2d.hit@story000: 0 -> 5 |
| Stats_2 | stats | PASS | `?IntData/#b72095e7` | 10 |  |  | /?IntData/#b72095e7.#064dadad@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#c53cd33b` | 2 |  |  | /?IntData/#c53cd33b.#60a6bcea@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#c6f6a787` | 10 |  |  | /?IntData/#c6f6a787.#064dadad@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#da2d2c14` | 2 |  |  | /?IntData/#da2d2c14.#336165a1@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/hits` | 2 |  |  | /?IntData/hits.#372c1581@story000: 0 -> 6 |
| Stats_2 | stats | PASS | `?IntData/incapacitations` | 10 |  |  | /?IntData/incapacitations.#064dadad@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/studied` | 6 |  |  | /?IntData/studied.#1022c6ab@story000: 0 -> 1 |
| Stats_2 | stats | FLOW | `?FloatData/#d3526971` | 4 |  |  | /?FloatData/#d3526971.#00000000@story000: 1.0 -> 1.545 |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 10 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 116595 (0x0001c773) -> 1153337 (0x00119939) |
| Stats_2 | stats | ROAM | `#97232209/#24b5dd5e` | 1 |  |  | /#97232209/#24b5dd5e.#00000000@story000: 235736 (0x000398d8) -> 1003286 (0x000f4f16) |
| Stats_2 | stats | ROAM | `#97232209/#2b48c234` | 3 |  |  | /#97232209/#2b48c234.#1ae1f4f1@story000: 0 -> 1796074062 (0x6b0dea4e) |
| Stats_2 | stats | ROAM | `#97232209/#6cd9e9f2` | 1 |  |  | /#97232209/#6cd9e9f2.#00000000@#25350e5c: 0 -> 407 |
| Stats_2 | stats | ROAM | `#97232209/#86022ec8` | 3 |  |  | /#97232209/#86022ec8.#1ae1f4f1@#25350e5c: 0 -> 130906 (0x0001ff5a) |
| Stats_2 | stats | ROAM | `#97232209/#89ed7597` | 3 |  |  | /#97232209/#89ed7597.#1ae1f4f1@story000: 0 -> 137483 (0x0002190b) |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#25350e5c: 0 -> 82319 (0x0001418f) |
| Stats_2 | stats | ROAM | `#97232209/#b1779a3c` | 2 |  |  | /#97232209/#b1779a3c.#362c337e@story000: 0 -> 669328 (0x000a3690) |
| Stats_2 | stats | ROAM | `#97232209/#b2b08393` | 1 |  |  | /#97232209/#b2b08393.#00000000@#25350e5c: 0 -> 2480 |
| Stats_2 | stats | ROAM | `#97232209/#bb210f95` | 3 |  |  | /#97232209/#bb210f95.#1ae1f4f1@story000: 0 -> 130906 (0x0001ff5a) |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 116595 (0x0001c773) -> 1153337 (0x00119939) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 358178 (0x00057722) -> 1394920 (0x001548e8) |
| Stats_2 | stats | ROAM | `#97232209/#e0555cdd` | 3 |  |  | /#97232209/#e0555cdd.#6910f770@story000: 0 -> 149652 (0x00024894) |
| Stats_2 | stats | ROAM | `#97232209/#fac57990` | 1 |  |  | /#97232209/#fac57990.#00000000@#25350e5c: 0 -> 2887 |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 2 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 3040 -> 1039782 (0x000fdda6) |
| Stats_2 | stats | ROAM | `#97232209/time` | 24 |  |  | /#97232209/time.#1187e909@#25350e5c: 0 -> 3671 |
| Stats_2 | stats | ROAM | `?FloatData/#095d24e4` | 3 |  |  | /?FloatData/#095d24e4.#1ae1f4f1@story000: 0.0 -> 2816.500244 |
| Stats_2 | stats | ROAM | `?FloatData/#1bddb906` | 1 |  |  | /?FloatData/#1bddb906.#00000000@story000: 0.0 -> 45.655876 |
| Stats_2 | stats | ROAM | `?FloatData/#2315af12` | 6 |  |  | /?FloatData/#2315af12.#6910f770@#25350e5c: 0.0 -> 3298.412109 |
| Stats_2 | stats | ROAM | `?FloatData/dist` | 33 |  |  | /?FloatData/dist.#1187e909@#25350e5c: 0.0 -> 7.365034 |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 8 -> 32 |
| Stats_2 | stats | ROAM | `?IntData/#8f831c79` | 20 |  |  | /?IntData/#8f831c79.#5da2a411@#25350e5c: 0 -> 2 |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/#65121749` | 2 |  |  | [$key=0x072b3ff4]/#cabbe057[0]/#65121749: "0x00000000" -> "0xc8c19db6" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/?StateName` |  | 6 |  | b3ff4]/#cabbe057[0]/States[?StateName=0x44e21c90]/?StateName: "0x44e21c90"  <name base> |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/#46d26d93` |  | 6 |  | 2b3ff4]/#cabbe057[0]/States[?StateName=0x44e21c90]/#46d26d93: "0x00000000" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/?Asset/?Drawable` |  | 6 |  | /#cabbe057[0]/States[?StateName=0x44e21c90]/?Asset/?Drawable: "0x0666e65bdca46dd8" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/?Asset/Albedo` |  | 6 |  | f4]/#cabbe057[0]/States[?StateName=0x44e21c90]/?Asset/Albedo: "0x2e67967223889f9d" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/?Asset/Normal` |  | 6 |  | f4]/#cabbe057[0]/States[?StateName=0x44e21c90]/?Asset/Normal: "0xeeba77b68767ea42" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/?Asset/Material` |  | 6 |  | ]/#cabbe057[0]/States[?StateName=0x44e21c90]/?Asset/Material: "0x2803295871b12195" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/#1d52bc91` |  | 6 |  | 2b3ff4]/#cabbe057[0]/States[?StateName=0x44e21c90]/#1d52bc91: "0x00000000" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/#12f85293[]/$key` |  | 6 |  | #cabbe057[0]/States[?StateName=0x44e21c90]/#12f85293[0]/$key: "0x002f77d9" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/States[]/#12f85293[]/Item` |  | 6 |  | #cabbe057[0]/States[?StateName=0x44e21c90]/#12f85293[0]/Item: "0xd1dd639f" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/Category` | 2 |  |  | [$key=0x072b3ff4]/#cabbe057[0]/Category: "0x00000000" -> "0x9925c067"  <text "Hat"> |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/#a41d353b` | 2 |  |  | [$key=0x072b3ff4]/#cabbe057[0]/#a41d353b: 15 -> 0 |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/#e13ebaf8` | 2 |  |  | [$key=0x072b3ff4]/#cabbe057[0]/#e13ebaf8: "0x00000000" -> "0x4ec27031" |
| PlayerAppearance | player | PASS | `[]/#cabbe057[]/#12f85293[]/$key` |  | 28 |  | [$key=0x072b3ff4]/#cabbe057[0]/#12f85293[+0]/$key: "0x002f77d9" |
| PlayerAppearance | player | PASS | `[]/#fb82c1d0` | 1 |  |  | [$key=0x072b3ff4]/#fb82c1d0: false -> true |
| PlayerAppearance | player | FLOW | `[]/#cabbe057[]/#12f85293[]/Item` | 2 | 28 |  | [$key=0x072b3ff4]/#cabbe057[0]/#12f85293[+0]/Item: "0xc9ea0b3b" |
| PlayerAppearance | player | ROAM | `[]/?SavedOutfits[]/#fb5bb20d[]/#65121749` |  | 10 | 6 | s[$key=0x3db5f65a]/#fb5bb20d[#65121749=0x6324c736]/#65121749: "0x6324c736" |
| PlayerAppearance | player | ROAM | `[]/?SavedOutfits[]/#fb5bb20d[]/?StateName` | 2 | 10 | 6 | [$key=0x3db5f65a]/#fb5bb20d[#65121749=0x6324c736]/?StateName: "0x44e21c90"  <name base> |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 0 -> 5 |
| PlayerAppearance | player | ROAM | `[]/#3d5b2169[]/#2fac2352` | 8 |  |  | [$key=0x072b3ff4]/#3d5b2169[$key=0x186c51d3]/#2fac2352: 0 -> 82258 (0x00014152) |
| PlayerAppearance | player | ROAM | `[]/#3d5b2169[]/#2e28c832` | 8 |  |  | [$key=0x072b3ff4]/#3d5b2169[$key=0x186c51d3]/#2e28c832: 0 -> 82258 (0x00014152) |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#7f35453e` | 1 |  |  | [$key=0xd058819f]/#86a96822/#7f35453e: 0 -> 1254 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/?Dirtiness` | 1 |  |  | [$key=0xd058819f]/#86a96822/?Dirtiness: 0 -> 917 |
| ScriptFlow | flow | FLOW | `/#b1c573d9/#e528edb8[]/Id` |  | 3 | 1 | /#b1c573d9/#e528edb8[-0]/Id: 0 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 10 | 2 | /#b1c573d9/#aabfe8db[Id=8584206e]/Id: -2054938514 (0x8584206e) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 10 | 2 | /#b1c573d9/#aabfe8db[Id=8584206e]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` |  | 10 | 2 | /#b1c573d9/#aabfe8db[Id=8584206e]/#7c27f103: 0 |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?ArticleId` |  | 6 |  | /#fd98f03c[?ArticleId=0x4fbab6c2]/?ArticleId: "0x4fbab6c2" |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?postFlags` |  | 6 |  | /#fd98f03c[?ArticleId=0x4fbab6c2]/?postFlags: 0 |
| ScriptSocialMedia | phone / messages | ROAM | `/#362c6e84[]/#cb172033` | 2 |  |  | /#362c6e84[?AccountId=0x8fc5ed6e]/#cb172033: 2 -> 65538 (0x00010002) |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/?PostId` | 16 |  |  | /#480afae2[146]/?PostId: "0x00000000" -> "0xc606d37f" |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/#56350faf` | 2 |  |  | /#480afae2[146]/#56350faf: 0 -> 131072 (0x00020000) |
| ScriptSocialMedia | phone / messages | ROAM | `/#86d3b6b4[]/#42766640` |  | 2 |  | /#86d3b6b4[+12]/#42766640: "0x257e5bac"  <name jason> |
| ScriptSocialMedia | phone / messages | ROAM | `/#86d3b6b4[]/?PostId` |  | 2 |  | /#86d3b6b4[+12]/?PostId: "0xc606d37f" |
| ScriptSocialMedia | phone / messages | ROAM | `/#58dbe7f0[]/?PostIndex` |  | 16 |  | /#58dbe7f0[?PostIndex=147]/?PostIndex: 147 |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Hash` | 2 |  |  | /#2c453141[355]/Hash: 0 -> 441369255 (0x1a4ec2a7)  <text "Shop's at the market behind Wonder Whale"> |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Status` | 2 |  |  | /#2c453141[355]/Status: 0 -> 1056784 (0x00102010) |
| ScriptTextMessage | phone / messages | FLOW | `/#9f05e695[]/Hash` | 4 |  |  | /#9f05e695[0]/Hash: 1692665013 (0x64e404b5) -> -3541083 (0xffc9f7a5) |
| ScriptCellphoneSim | phone / messages | FLOW | `/#30aa3b16[]/#553929af` | 1 |  |  | /#30aa3b16[?SimId=0x87435872]/#553929af: "0x64e404b5" -> "0xffc9f7a5" |
| ScriptCellphoneSim | phone / messages | ROAM | `/#30aa3b16[]/#11b4931e` | 1 |  |  | /#30aa3b16[?SimId=0x87435872]/#11b4931e: 2 -> 10 |
| ScriptContentPersistent | world state | PASS | `/#7e28a2a9[]/Key` |  | 1 |  | /#7e28a2a9[Key=0x33b01850]/Key: "0x33b01850" |
| ScriptContentPersistent | world state | PASS | `/#7e28a2a9[]/Value` |  | 1 |  | /#7e28a2a9[Key=0x33b01850]/Value: false |
| ScriptShops | inventory / money | PASS | `/#322ce802/AllDisabled` | 1 |  |  | true -> false |
| ScriptShops | inventory / money | PASS | `/#87ffdb7d[]/Id` |  | 2 |  | /#87ffdb7d[Id=0xb6854c5f]/Id: "0xb6854c5f"  <text "Island Dreams Boat Charters"> |
| ScriptFence | inventory / money | PASS | `/#c25cfb09[]/?PositionKey` |  | 4 | 1 | /#c25cfb09[-0]/?PositionKey: "0x00000000" |
| ScriptFence | inventory / money | PASS | `/#c25cfb09[]/#822551e9` |  | 4 | 1 | /#c25cfb09[-0]/#822551e9: 0 |
| ScriptFence | inventory / money | PASS | `/#c25cfb09[]/?VehicleModel` |  | 4 | 1 | /#c25cfb09[-0]/?VehicleModel: 0 |
| ScriptFence | inventory / money | PASS | `/#c25cfb09[]/#32b988c0` |  | 4 | 1 | /#c25cfb09[-0]/#32b988c0: 0 |
| ScriptFence | inventory / money | PASS | `/#c25cfb09[]/?SavedFlags` |  | 4 | 1 | /#c25cfb09[-0]/?SavedFlags: 0 |
| ScriptOutfits | inventory / money | PASS | `/#49c1a68a[]/?InventoryId` |  | 6 |  | /#49c1a68a[+5]/?InventoryId: 3221225475 (0xc0000003) |
| ScriptOutfits | inventory / money | PASS | `/#49c1a68a[]/?ItemCategory` |  | 6 |  | /#49c1a68a[+5]/?ItemCategory: -2061583405 (0x851ebbd3) |
| ScriptOutfits | inventory / money | PASS | `/#49c1a68a[]/Item` |  | 6 |  | /#49c1a68a[+5]/Item: -926835274 (0xc8c19db6) |
| ScriptOutfits | inventory / money | PASS | `/#3614fa8b[]/?InventoryId` |  | 6 |  | /#3614fa8b[+1]/?InventoryId: 3221225475 (0xc0000003) |
| ScriptOutfits | inventory / money | PASS | `/#3614fa8b[]/?ItemCategory` |  | 6 |  | /#3614fa8b[+1]/?ItemCategory: -515561895 (0xe1452659) |
| ScriptOutfits | inventory / money | PASS | `/#3614fa8b[]/?KitHash` |  | 6 |  | /#3614fa8b[+1]/?KitHash: 193176560 (0x0b83a3f0) |
| ScriptCharacterPhysique | player | FLOW | `/#2c2a78ac[]/#84e05b57` | 3 |  |  | /#2c2a78ac[#dc34ebfa=9]/#84e05b57: 1565078329 (0x5d493339) -> 1565085528 (0x5d494f58) |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563696000 (0x5d341b80) -> 1563703260 (0x5d3437dc) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1565078313 (0x5d493329) -> 1565085563 (0x5d494f7b) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563696000 (0x5d341b80) -> 1563703260 (0x5d3437dc) |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$x` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$x: -2339.146973 -> -2338.618408 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$y` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$y: -5535.504883 -> -5536.712891 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$z` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$z: 2.0 -> 2.279789 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Heading` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Heading: 3.13 -> 6.282647 |
| ScriptTutorials | unlocks | FLOW | `/#f97544d0[]/Id` |  | 13 |  | /#f97544d0[Id=0x87be3f7f]/Id: "0x87be3f7f" |
| ScriptTutorials | unlocks | ROAM | `/kdlmlsl[]/Id` | 1 |  |  | /kdlmlsl[0]/Id: "0x00000000" -> "0xfeea0af2" |
| ScriptAppearanceDirector | player | PASS | `/#c021de9b[]/#2fe4e8d4` |  | 1 |  | /#c021de9b[?CharacterHash=072b3ff4]/#2fe4e8d4: "0x9d26590d" |
| ScriptAppearanceDirector | player | PASS | `/#c021de9b[]/#689d1aff` |  | 1 |  | /#c021de9b[?CharacterHash=072b3ff4]/#689d1aff: 0 |
| ScriptAppearanceDirector | player | PASS | `/#c021de9b[]/?CharacterHash` |  | 1 |  | /#c021de9b[?CharacterHash=072b3ff4]/?CharacterHash: 120274932 (0x072b3ff4) |
| ScriptAppearanceDirector | player | PASS | `/#c021de9b[]/?LastActiveSlot` |  | 1 |  | /#c021de9b[?CharacterHash=072b3ff4]/?LastActiveSlot: 1 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?CharacterHash` |  | 1 |  | /#b77ca06f[?OutfitName=a3eeda33]/?CharacterHash: 120274932 (0x072b3ff4) |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?OutfitName` |  | 1 |  | /#b77ca06f[?OutfitName=a3eeda33]/?OutfitName: -1544627661 (0xa3eeda33) |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#477567c0` |  | 1 |  | /#b77ca06f[?OutfitName=a3eeda33]/#477567c0: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?ReplaceAll` |  | 1 |  | /#b77ca06f[?OutfitName=a3eeda33]/?ReplaceAll: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/Slot` |  | 1 |  | /#b77ca06f[?OutfitName=a3eeda33]/Slot: 1 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#8eb9f985` |  | 1 |  | /#b77ca06f[?OutfitName=a3eeda33]/#8eb9f985: 0 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#2bc9c355` |  | 1 |  | /#b77ca06f[?OutfitName=a3eeda33]/#2bc9c355: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#de26ece4` |  | 1 |  | /#b77ca06f[?OutfitName=a3eeda33]/#de26ece4: 2 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?KitHash` |  | 1 |  | /#b77ca06f[?OutfitName=a3eeda33]/?KitHash: "0x00000000" |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?HashState` |  | 1 |  | /#b77ca06f[?OutfitName=a3eeda33]/?HashState: "0x44e21c90"  <name base> |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$x` | 1 |  |  | -5365.063477 -> -2351.14209 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$y` | 1 |  |  | 3482.206787 -> -5526.396973 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$z` | 1 |  |  | 66.828415 -> 6.997311 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563696000 (0x5d341b80) -> 1563703260 (0x5d3437dc) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796071435 (0x6b0de00b) -> 1796074356 (0x6b0deb74) |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/#ea0ddfb4` |  | 1 |  | /#7ed0c5af[#ea0ddfb4=0x03da4607]/#ea0ddfb4: "0x03da4607"  <mission int_chase "Gone Fishing"> |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/?CompletionType` |  | 1 |  | /#7ed0c5af[#ea0ddfb4=0x03da4607]/?CompletionType: 1 |
| ScriptWorldEventSequence | world state | PASS | `/#d1537274/?SourceContent` | 1 |  |  | "e95f442d-9d00-41b4-ad4b-a4af46cf6e27" -> "00000000-0000-0000-0000-000000000000" |
| ScriptWorldEventSequence | world state | PASS | `/#d1537274/?TargetContent` | 1 |  |  | "0771a91a-fd59-4ccb-9b26-0fe91ddc7281" -> "00000000-0000-0000-0000-000000000000" |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/?HashId` |  | 4 | 1 | /#fe1d55ef[-0]/?HashId: 0 |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/Progress` |  | 4 | 1 | /#fe1d55ef[-0]/Progress: 0.0 |
| ScriptTemperament | player | ROAM | `/#e333f7bf/#8dfb2ce6` | 1 |  |  | 0 -> 724 |
| ScriptMediaDisplay | phone / messages | PASS | `/#f717d168[]/?EntityIndex` | 1 |  |  | /#f717d168[0]/?EntityIndex: "00000000-0000-0000-0000-000000000000" -> "694f4062-12e1-288b-0000-0000bad249e6" |
| ScriptMediaDisplay | phone / messages | PASS | `/#f717d168[]/Channel` | 1 |  |  | /#f717d168[0]/Channel: "0x00000000" -> "0x63b37718"  <text "Weazel"> |
| ScriptMediaDisplay | phone / messages | PASS | `/#f717d168[]/Volume` | 1 |  |  | /#f717d168[0]/Volume: 0.0 -> -18.0 |
| ScriptSportsActivities | world state | FLOW | `/#07b07d11[]/Id` |  | 4 | 1 | /#07b07d11[-0]/Id: "0x00000000" |
| ScriptRadioFlow | phone / messages | PASS | `/#bc15b440[]/?StationId` |  | 7 |  | /#bc15b440[?TrackId=0x4ab68b88]/?StationId: "0x48548c26"  <text "Media Player"> |
| ScriptRadioFlow | phone / messages | PASS | `/#bc15b440[]/?TrackId` |  | 7 |  | /#bc15b440[?TrackId=0x4ab68b88]/?TrackId: "0x4ab68b88" |
| ScriptRadioFlow | phone / messages | PASS | `/#bc15b440[]/Unlocked` |  | 7 |  | /#bc15b440[?TrackId=0x4ab68b88]/Unlocked: true |

## Gone Fishing passed -> open world (flow)
no pass; 4.1 min of play; the flow goes from 32 to 223 nodes in progress (open-world unlock)

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| SimpleVariables | time | ROAM | `/#fb8c5018` | 1 |  |  | 1 -> 43 |
| SimpleVariables | time | ROAM | `/#ae65d6cb` | 1 |  |  | 1 -> 7 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}` |  | 2 |  | ntories[?InventoryId=c0000002]/#767f4a33{#1234eb01=792aa834}: {?NumClaims=1} |
| UnlockInfo_2_0 | unlocks | FLOW | `{}/#d681b464` | 1 |  |  | {#c17a88eb=7ade4a3f}/#d681b464: 0 -> 15 |
| PlayerPed | player | ROAM | `/Position/$x` | 1 |  |  | -2351.14209 -> -2351.748779 |
| PlayerPed | player | ROAM | `/Position/$y` | 1 |  |  | -5526.396973 -> -5520.631836 |
| PlayerPed | player | ROAM | `/Position/$z` | 1 |  |  | 6.997311 -> 5.972898 |
| RadioStations | world state | FLOW | `/#d92a3060[]` |  | 1 |  | /#d92a3060[+0]: "0x9bbe4ecb" |
| RadioStations | world state | ROAM | `/#1d8112f1[]` | 1 |  |  | /#1d8112f1[0]: 2 -> 3 |
| RadioStations | world state | ROAM | `/#b850c717[]/?HistorySpace[]` |  | 24 |  | /#b850c717[1]/?HistorySpace[+0]: 1001702965 (0x3bb4c635) |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 19 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 476030366 (0x1c5fa59e) -> 879823348 (0x347109f4) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.865891 -> 0.704896 |
| RadioStations | world state | ROAM | `/RadioStations[]/#b04c93ed/?HistorySpace[]` | 20 | 16 | 1 | adioStations[#8df2d2fd=f2082835]/#b04c93ed/?HistorySpace[+0]: 2649716671 (0x9def77bf) |
| RadioStations | world state | ROAM | `/RadioStations[]/#59d49364[]/?HistorySpace[]` |  | 13 | 1 | fd=e3d4f136]/#59d49364[#2a02e6b1=68dcf72c]/?HistorySpace[+0]: 674812250 (0x2838d15a) |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 3 |  |  | /RadioStations[#8df2d2fd=bd3ee99f]/#e935988b: 736373377 (0x2be42a81) -> 0 |
| Persistence | time | ROAM | `/#fb8c5018` | 1 |  |  | 1 -> 43 |
| Persistence | time | ROAM | `/#ae65d6cb` | 1 |  |  | 1 -> 7 |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  | 2 |  | /#09244cb9[#179de28f=54a71be4]/#179de28f: 1420237796 (0x54a71be4) |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` |  | 2 |  | /#09244cb9[#179de28f=54a71be4]/#2777c4ad: true |
| ContentPools | unlocks | FLOW | `[]/$key` |  | 1 |  | [$key=0x1db1d389]/$key: "0x1db1d389" |
| OpportunityDataStorage | unlocks | FLOW | `[]/$key` |  | 4 |  | [$key=0x2913c629]/$key: "0x2913c629"  <name brian> |
| OpportunityDataStorage | unlocks | FLOW | `[]/flags` |  | 4 |  | [$key=0x2913c629]/flags: 1 |
| OpportunityDataStorage | unlocks | FLOW | `[]/owner` |  | 4 |  | [$key=0x2913c629]/owner: 2 |
| ContentTags | unlocks | FLOW | `[]/?TagId` |  | 11 | 1 | [?TagId=0x1ef87d70]/?TagId: "0x1ef87d70" |
| ContentTags | unlocks | FLOW | `[]/#c4a17a2d` |  | 11 | 1 | [?TagId=0x1ef87d70]/#c4a17a2d: 1563705000 (0x5d343ea8) |
| ContentTags | unlocks | FLOW | `[]/#75ccd129` |  | 11 | 1 | [?TagId=0x1ef87d70]/#75ccd129: 0 |
| Discovery | world state | FLOW | `/?FlagState[]/Name` |  | 1 |  | /?FlagState[Name=0xd244cb70]/Name: "0xd244cb70"  <text "Just a Scratch"> |
| Discovery | world state | FLOW | `/?FlagState[]/?StateFlags` |  | 1 |  | /?FlagState[Name=0xd244cb70]/?StateFlags: 256 |
| Discovery | world state | ROAM | `/Discovered[]` |  | 1 |  | /Discovered[+2]: "0x48d6f312" |
| Discovery | world state | ROAM | `/#713b0597[]/Name` |  |  | 1 | /#713b0597[Name=0x48d6f312]/Name: "0x48d6f312" |
| Discovery | world state | ROAM | `/#713b0597[]/Hash` |  |  | 1 | /#713b0597[Name=0x48d6f312]/Hash: 1565518569 (0x5d4feae9) |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$bits` |  |  | 1 | /#713b0597[Name=0x48d6f312]/Discovered/$bits: 6 |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$content` |  |  | 1 | /#713b0597[Name=0x48d6f312]/Discovered/$content: "int_array" |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$data[]` |  |  | 1 | /#713b0597[Name=0x48d6f312]/Discovered/$data[0]: "0x0000001A" |
| WorldEvents_2 | world state | FLOW | `/#948aee30[]` |  | 165 | 8 | /#948aee30[-0]: 1598108724351971613 |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}` |  | 1 | 3 | /?CooldownGroups{Names=b2f598b6}: {#3fe7456c=147110} |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 1 |  |  | /?CooldownGroups{Names=96c8a5c5}/#3fe7456c: 12085608 (0x00b86968) -> 11838794 (0x00b4a54a) |
| WorldEvents_2 | world state | ROAM | `/#4eaa5ba8{}` |  | 5 | 17 | /#4eaa5ba8{#126c38b0=d375dcb9,#3fe7456c=8855,Categories=0}: {#2db5fcdb=0} |
| WorldEvents_2 | world state | ROAM | `/#4355c489{}` |  | 1 |  | /#4355c489{#126c38b0=6cfa55b7}: {#781a1d67=0, #da3b659a=0, #144f6d73=1} |
| NonInteractiveEvents | world state | FLOW | `/?InstanceCooldowns[]/$key` |  | 1 |  | /?InstanceCooldowns[$key=10f05dba]/$key: 284188090 (0x10f05dba) |
| NonInteractiveEvents | world state | ROAM | `/?InstanceCooldowns[]/$value` |  | 1 |  | /?InstanceCooldowns[$key=10f05dba]/$value: 14204325 (0x00d8bda5) |
| NonInteractiveEvents | world state | ROAM | `/#c82b5cf9[]/$value` | 1 |  |  | /#c82b5cf9[$key=9132277961591328464]/$value: 17631044 (0x010d0744) -> 17384230 (0x01094326) |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 2 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 1153337 (0x00119939) -> 1400084 (0x00155d14) |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#25350e5c: 82319 (0x0001418f) -> 84845 (0x00014b6d) |
| Stats_2 | stats | ROAM | `#97232209/#b1779a3c` | 2 |  |  | /#97232209/#b1779a3c.#362c337e@story000: 669328 (0x000a3690) -> 916075 (0x000dfa6b) |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 1153337 (0x00119939) -> 1400084 (0x00155d14) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 1394920 (0x001548e8) -> 1641667 (0x00190cc3) |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 2 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 1039782 (0x000fdda6) -> 1286529 (0x0013a181) |
| Stats_2 | stats | ROAM | `#97232209/time` | 4 |  |  | /#97232209/time.#c357dc5a@#25350e5c: 425647 (0x00067eaf) -> 672394 (0x000a428a) |
| Stats_2 | stats | ROAM | `?FloatData/dist` | 6 |  |  | /?FloatData/dist.#c357dc5a@#25350e5c: 367.920868 -> 382.647888 |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 32 -> 35 |
| Stats_2 | stats | ROAM | `?IntData/#8f831c79` | 2 |  |  | /?IntData/#8f831c79.walking@#25350e5c: 67 -> 71 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 5 -> 1333067 (0x0014574b) |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#0a320cad` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#0a320cad: 0.0 -> 0.131496 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#7f35453e` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#7f35453e: 0 -> 32 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/?Dirtiness` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/?Dirtiness: 0 -> 32 |
| ScriptFlow | flow | FLOW | `/#b1c573d9/#e528edb8[]/Id` |  | 1 |  | /#b1c573d9/#e528edb8[Id=97374694]/Id: -1757985132 (0x97374694) |
| ScriptFlow | flow | FLOW | `/#b1c573d9/#93206268[]/ContentId` |  | 22 | 1 | /#b1c573d9/#93206268[-0]/ContentId: "00000000-0000-0000-0000-000000000000" |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 195 | 4 | /#b1c573d9/#aabfe8db[Id=97374694]/Id: -1757985132 (0x97374694) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 195 | 4 | /#b1c573d9/#aabfe8db[Id=97374694]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` |  | 195 | 4 | /#b1c573d9/#aabfe8db[Id=97374694]/#7c27f103: 0 |
| ScriptFlowTaskLog | objective log | FLOW | `/#17c865dc[]/?ObjectiveLabel` |  | 5 | 1 | /#17c865dc[-0]/?ObjectiveLabel: "0x00000000" |
| ScriptFlowTaskLog | objective log | FLOW | `/#17c865dc[]/#212d5801` |  | 5 | 1 | /#17c865dc[-0]/#212d5801: "0x00000000" |
| ScriptFlowTaskLog | objective log | FLOW | `/#17c865dc[]/Completed` |  | 5 | 1 | /#17c865dc[-0]/Completed: false |
| ScriptSocialMedia | phone / messages | ROAM | `/#362c6e84[]/#cb172033` | 5 |  |  | /#362c6e84[?AccountId=0x8fc5ed6e]/#cb172033: 65538 (0x00010002) -> 2 |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/?PostId` | 4 |  |  | /#480afae2[3]/?PostId: "0x00000000" -> "0x369c6b7c" |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/#56350faf` | 3 |  |  | /#480afae2[3]/#56350faf: 0 -> 131074 (0x00020002) |
| ScriptSocialMedia | phone / messages | ROAM | `/#86d3b6b4[]/#42766640` |  | 4 |  | /#86d3b6b4[+14]/#42766640: "0x2fe5af54"  <name lucia> |
| ScriptSocialMedia | phone / messages | ROAM | `/#86d3b6b4[]/?PostId` |  | 4 |  | /#86d3b6b4[+14]/?PostId: "0x369c6b7c" |
| ScriptSocialMedia | phone / messages | ROAM | `/#58dbe7f0[]/?PostIndex` |  | 4 |  | /#58dbe7f0[?PostIndex=4]/?PostIndex: 4 |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Hash` | 66 |  |  | /#2c453141[96]/Hash: 0 -> -365061455 (0xea3d9ab1)  <text "Did you get that guy's number??"> |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Status` | 66 |  |  | /#2c453141[96]/Status: 0 -> 1056784 (0x00102010) |
| ScriptTextMessage | phone / messages | FLOW | `/#9f05e695[]/Hash` | 13 |  |  | /#9f05e695[0]/Hash: -3541083 (0xffc9f7a5) -> 34543627 (0x020f180b) |
| ScriptCellphoneSim | phone / messages | FLOW | `/#30aa3b16[]/#553929af` | 2 |  |  | /#30aa3b16[?SimId=0x87435872]/#553929af: "0xffc9f7a5" -> "0x020f180b" |
| ScriptCellphoneSim | phone / messages | FLOW | `/#3c6eac0e[]/?ContactId` |  | 1 |  | /#3c6eac0e[?ContactId=3ef528fe]/?ContactId: 1056254206 (0x3ef528fe) |
| ScriptCellphoneSim | phone / messages | FLOW | `/#3c6eac0e[]/#6c35465f[]` |  | 1 |  | /#3c6eac0e[?ContactId=3ef528fe]/#6c35465f[0]: "0x1786051b" |
| ScriptCellphoneSim | phone / messages | FLOW | `/#3c6eac0e[]/#26ca8c5c` |  | 1 |  | /#3c6eac0e[?ContactId=3ef528fe]/#26ca8c5c: false |
| ScriptCellphoneSim | phone / messages | ROAM | `/#30aa3b16[]/#11b4931e` | 1 |  |  | /#30aa3b16[?SimId=0x1786051b]/#11b4931e: 2 -> 10 |
| ScriptShops | inventory / money | FLOW | `/#1f2ee471[]/?ShopId` | 1 |  |  | /#1f2ee471[0]/?ShopId: "0x00000000" -> "0xfab575e7"  <text "Coastal Auto Care"> |
| ScriptShops | inventory / money | FLOW | `/#1f2ee471[]/#c2e5dc0d` | 1 |  |  | /#1f2ee471[0]/#c2e5dc0d: "0x00000000" -> "0x9e3613e8" |
| ScriptCharacterPhysique | player | FLOW | `/#2c2a78ac[]/#84e05b57` | 1 |  |  | /#2c2a78ac[#dc34ebfa=1]/#84e05b57: 1565344789 (0x5d4d4415) -> 1565347321 (0x5d4d4df9) |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563703260 (0x5d3437dc) -> 1563705787 (0x5d3441bb) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1565085563 (0x5d494f7b) -> 1565088095 (0x5d49595f) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563703260 (0x5d3437dc) -> 1563705787 (0x5d3441bb) |
| ScriptEntityInteraction | world state | FLOW | `/#8bd0696d[]/Id` |  | 2 |  | /#8bd0696d[Id=0xbc48fc28]/Id: "0xbc48fc28" |
| ScriptEntityInteraction | world state | FLOW | `/#8bd0696d[]/?BlockersCount` |  | 2 |  | /#8bd0696d[Id=0xbc48fc28]/?BlockersCount: 1 |
| ScriptAmbientInteraction | world state | FLOW | `/#e010903d[]/Id` |  | 1 |  | /#e010903d[Id=0x9b43ef95]/Id: "0x9b43ef95" |
| ScriptAmbientInteraction | world state | FLOW | `/#5e202b2a[]/Id` |  | 5 | 1 | /#5e202b2a[-0]/Id: "0x00000000" |
| ScriptTutorials | unlocks | FLOW | `/#f97544d0[]/Id` |  | 2 |  | /#f97544d0[Id=0x29e329fe]/Id: "0x29e329fe" |
| ScriptTutorials | unlocks | ROAM | `/kdlmlsl[]/Id` |  | 1 |  | /kdlmlsl[Id=0x66f733c6]/Id: "0x66f733c6" |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/Id` |  | 5 | 1 | /#af556d70[-0]/Id: "0x00000000" |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/Flags` |  | 5 | 1 | /#af556d70[-0]/Flags: 0 |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/State` |  | 5 | 1 | /#af556d70[-0]/State: 0 |
| ScriptAmbientObjective | objective log | FLOW | `/#94a3467d[]/Id` |  | 5 | 1 | /#94a3467d[-0]/Id: "0x00000000" |
| ScriptAmbientObjective | objective log | FLOW | `/#94a3467d[]/?CompletedTasks` |  | 5 | 1 | /#94a3467d[-0]/?CompletedTasks: 0 |
| ScriptAmbientObjective | objective log | ROAM | `/#af556d70[]/#a7840733` |  | 5 | 1 | /#af556d70[-0]/#a7840733: 0 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$x` | 1 |  |  | -2351.14209 -> -2351.748779 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$y` | 1 |  |  | -5526.396973 -> -5520.631836 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$z` | 1 |  |  | 6.997311 -> 5.972898 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563703260 (0x5d3437dc) -> 1563705787 (0x5d3441bb) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796074356 (0x6b0deb74) -> 1796074651 (0x6b0dec9b) |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/?HashId` |  | 2 | 2 | /#fe1d55ef[?HashId=5659dcde]/?HashId: 1448729822 (0x5659dcde) |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/Progress` | 2 | 2 | 2 | /#fe1d55ef[?HashId=5659dcde]/Progress: 0.200833 |
| ScriptTemperament | player | ROAM | `/#e333f7bf/#8dfb2ce6` | 1 |  |  | 724 -> 967 |
| ScriptSportsActivities | world state | FLOW | `/#07b07d11[]/Id` |  | 1 |  | /#07b07d11[Id=0x3b87e6a5]/Id: "0x3b87e6a5" |

## open world -> free roam (v41) (roam)
no pass, no forced node; 121.6 min of play from the same point: the free-roam baseline

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| SimpleVariables | time | ROAM | `/#c8893d05` | 1 |  |  | 10 -> 6 |
| SimpleVariables | time | ROAM | `/#fb8c5018` | 1 |  |  | 43 -> 13 |
| SimpleVariables | time | ROAM | `/#ae65d6cb` | 1 |  |  | 7 -> 39 |
| SimpleVariables | time | ROAM | `/#dbcb068b` | 1 |  |  | 21 -> 22 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#fc8f2620{}/?Quantities` | 2 |  |  | =c0000002]/#fc8f2620{?Guids=8395326936396603326}/?Quantities: 2480 -> 20000 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#c500ddf4{}/Locations` | 1 |  |  | d=c0000002]/#c500ddf4{?Guids=-5966038591056015863}/Locations: 0 -> 3221225474 (0xc0000002) |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}/?NumClaims` | 12 |  |  | ventoryId=c0000002]/#767f4a33{#1234eb01=9a14ea5d}/?NumClaims: 3 -> 5 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#c500ddf4{}/#c0251e62` | 1 |  |  | Id=c0000003]/#c500ddf4{?Guids=6253480954643812534}/#c0251e62: 0 -> 4294967295 (0xffffffff) |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}` |  | 1 |  | ntories[?InventoryId=c0000003]/#767f4a33{#1234eb01=bc302a01}: {?NumClaims=1} |
| PlayerPed | player | ROAM | `/Position/$x` | 1 |  |  | -2351.748779 -> -2350.38208 |
| PlayerPed | player | ROAM | `/Position/$y` | 1 |  |  | -5520.631836 -> -5529.572754 |
| PlayerPed | player | ROAM | `/Position/$z` | 1 |  |  | 5.972898 -> 7.000596 |
| PlayerPed | player | ROAM | `/#0834e1d0` | 1 |  |  | 170.0 -> 167.487976 |
| RadioStations | world state | ROAM | `/#1d8112f1[]` | 5 |  |  | /#1d8112f1[85]: 0 -> 1 |
| RadioStations | world state | ROAM | `/#b850c717[]/?HistorySpace[]` |  | 120 |  | /#b850c717[1]/?HistorySpace[+0]: 3890672535 (0xe7e6f397) |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 20 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 879823348 (0x347109f4) -> 2236924160 (0x8554c100) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.704896 -> 0.089314 |
| RadioStations | world state | ROAM | `/RadioStations[]/#59d49364[]/?HistorySpace[]` | 1 | 98 | 13 | fd=f3992334]/#59d49364[#2a02e6b1=949f37d0]/?HistorySpace[-0]: 2517200486 (0x96096e66) |
| RadioStations | world state | ROAM | `/RadioStations[]/#b04c93ed/?HistorySpace[]` | 35 | 131 | 70 | adioStations[#8df2d2fd=f3992334]/#b04c93ed/?HistorySpace[-0]: 3760856243 (0xe02a1cb3) |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 5 |  |  | /RadioStations[#8df2d2fd=e3d4f136]/#e935988b: 736373377 (0x2be42a81) -> 3572848061 (0xd4f555bd) |
| RadioStations | world state | ROAM | `/RadioStations[]/#37d7b549` | 1 |  |  | /RadioStations[#8df2d2fd=6c585bec]/#37d7b549: 87.612007 -> 97.970276 |
| Vehicles | vehicles | ROAM | `[]/crc` | 1 |  |  | [id=210b460c]/crc: 2245285653 (0x85d45715) -> 2278320748 (0x87cc6a6c) |
| Vehicles | vehicles | ROAM | `[]/bytes[]` | 11 | 1 | 2521 | [id=210b460c]/bytes[0]: 14 -> 54 |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/$type` | 1 |  |  | 7]/?savedChallenges[?challengeId=0x3421d80f]/#b7440b46/$type: "0x209f39e2"  <name NULL> -> 1716046905 (0x6648cc39) |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/score` |  | 1 |  | 7]/?savedChallenges[?challengeId=0x3421d80f]/#b7440b46/score: 85.639603 |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/#f489d8ba` |  | 1 |  | lenges[?challengeId=0x3421d80f]/#b7440b46/sourceId/#f489d8ba: "0xea5d9ff6" |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/?ItemId` |  | 1 |  | allenges[?challengeId=0x3421d80f]/#b7440b46/sourceId/?ItemId: "0x00000000" |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/#24d122e8` |  | 1 |  | lenges[?challengeId=0x3421d80f]/#b7440b46/sourceId/#24d122e8: "0x5b5eeffe"  <name story000> |
| Persistence | time | ROAM | `/#c8893d05` | 1 |  |  | 10 -> 6 |
| Persistence | time | ROAM | `/#fb8c5018` | 1 |  |  | 43 -> 13 |
| Persistence | time | ROAM | `/#ae65d6cb` | 1 |  |  | 7 -> 39 |
| Persistence | time | ROAM | `/#dbcb068b` | 1 |  |  | 21 -> 22 |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` | 4 |  | 3 | /#09244cb9[#179de28f=f006a964]/#2777c4ad: true -> false |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  |  | 3 | /#09244cb9[#179de28f=39ab9c97]/#179de28f: 967548055 (0x39ab9c97) |
| Discovery | world state | ROAM | `/Discovered[]` |  |  | 1 | /Discovered[-2]: "0x48d6f312" |
| Discovery | world state | ROAM | `/#713b0597[]/Name` |  | 3 |  | /#713b0597[Name=0x3da6786c]/Name: "0x3da6786c" |
| Discovery | world state | ROAM | `/#713b0597[]/Hash` |  | 3 |  | /#713b0597[Name=0x3da6786c]/Hash: 2029607381 (0x78f959d5) |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$bits` |  | 3 |  | /#713b0597[Name=0x3da6786c]/Discovered/$bits: 19 |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$content` |  | 3 |  | /#713b0597[Name=0x3da6786c]/Discovered/$content: "int_array" |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$data[]` |  | 4 |  | /#713b0597[Name=0x3da6786c]/Discovered/$data[0]: "0x00000008" |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}` |  |  | 1 | /?CooldownGroups{Names=4d542e0d}: {#3fe7456c=404325} |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 1 |  |  | /?CooldownGroups{Names=96c8a5c5}/#3fe7456c: 11838794 (0x00b4a54a) -> 4542898 (0x004551b2) |
| WorldEvents_2 | world state | ROAM | `/#4eaa5ba8{}` |  | 9 | 5 | 4eaa5ba8{#126c38b0=6cfa55b7,#3fe7456c=000281e5,Categories=1}: {#2db5fcdb=0} |
| WorldEvents_2 | world state | ROAM | `/#4355c489{}` |  | 2 |  | /#4355c489{#126c38b0=f845ef03}: {#781a1d67=0, #da3b659a=1, #144f6d73=2} |
| NonInteractiveEvents | world state | ROAM | `/?InstanceCooldowns[]/$value` | 1 |  |  | /?InstanceCooldowns[$key=10f05dba]/$value: 14204325 (0x00d8bda5) -> 6908429 (0x00696a0d) |
| NonInteractiveEvents | world state | ROAM | `/#c82b5cf9[]/$value` | 1 |  |  | /#c82b5cf9[$key=9132277961591328464]/$value: 17384230 (0x01094326) -> 10088334 (0x0099ef8e) |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 4 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 1400084 (0x00155d14) -> 8695075 (0x0084ad23) |
| Stats_2 | stats | ROAM | `#97232209/#24b5dd5e` | 1 |  |  | /#97232209/#24b5dd5e.#00000000@story000: 1003286 (0x000f4f16) -> 7170270 (0x006d68de) |
| Stats_2 | stats | ROAM | `#97232209/#2b48c234` | 1 |  |  | /#97232209/#2b48c234.#1ae1f4f1@story000: 1796074062 (0x6b0dea4e) -> 1796074990 (0x6b0dedee) |
| Stats_2 | stats | ROAM | `#97232209/#6cd9e9f2` | 1 |  |  | /#97232209/#6cd9e9f2.#00000000@#25350e5c: 407 -> 10407 |
| Stats_2 | stats | ROAM | `#97232209/#86022ec8` | 1 |  |  | /#97232209/#86022ec8.#1ae1f4f1@#25350e5c: 130906 (0x0001ff5a) -> 140079 (0x0002232f) |
| Stats_2 | stats | ROAM | `#97232209/#89ed7597` | 1 |  |  | /#97232209/#89ed7597.#1ae1f4f1@story000: 137483 (0x0002190b) -> 149378 (0x00024782) |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#25350e5c: 84845 (0x00014b6d) -> 155099 (0x00025ddb) |
| Stats_2 | stats | ROAM | `#97232209/#b1779a3c` | 2 |  |  | /#97232209/#b1779a3c.#362c337e@story000: 916075 (0x000dfa6b) -> 8211423 (0x007d4bdf) |
| Stats_2 | stats | ROAM | `#97232209/#b2b08393` | 1 |  |  | /#97232209/#b2b08393.#00000000@#25350e5c: 2480 -> 20000 |
| Stats_2 | stats | ROAM | `#97232209/#bb210f95` | 1 |  |  | /#97232209/#bb210f95.#1ae1f4f1@story000: 130906 (0x0001ff5a) -> 140079 (0x0002232f) |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 1400084 (0x00155d14) -> 8695075 (0x0084ad23) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 1641667 (0x00190cc3) -> 8937015 (0x00885e37) |
| Stats_2 | stats | ROAM | `#97232209/#e0555cdd` | 1 |  |  | /#97232209/#e0555cdd.#69697274@story000: 138534 (0x00021d26) -> 149655 (0x00024897) |
| Stats_2 | stats | ROAM | `#97232209/#fac57990` | 1 |  |  | /#97232209/#fac57990.#00000000@#25350e5c: 2887 -> 30407 |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 2 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 1286529 (0x0013a181) -> 8581877 (0x0082f2f5) |
| Stats_2 | stats | ROAM | `#97232209/time` | 6 |  |  | /#97232209/time.#8b00064c@#25350e5c: 174622 (0x0002aa1e) -> 235041 (0x00039621) |
| Stats_2 | stats | ROAM | `?FloatData/#095d24e4` | 1 |  |  | /?FloatData/#095d24e4.#1ae1f4f1@story000: 2816.500244 -> 2942.023926 |
| Stats_2 | stats | ROAM | `?FloatData/#1bddb906` | 1 |  |  | /?FloatData/#1bddb906.#00000000@story000: 45.655876 -> 44.169849 |
| Stats_2 | stats | ROAM | `?FloatData/#2315af12` | 2 |  |  | /?FloatData/#2315af12.#69697274@#25350e5c: 2816.500244 -> 2942.023926 |
| Stats_2 | stats | ROAM | `?FloatData/dist` | 7 |  |  | /?FloatData/dist.#1ae1f4f1@story000: 2816.500244 -> 2942.023926 |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 35 -> 71 |
| Stats_2 | stats | ROAM | `?IntData/#53f5b035` | 4 |  |  | /?IntData/#53f5b035.#00000000@#25350e5c: 0 -> 1 |
| Stats_2 | stats | ROAM | `?IntData/#8f831c79` | 4 |  |  | /?IntData/#8f831c79.#8b00064c@#25350e5c: 1 -> 2 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 1333067 (0x0014574b) -> 13943414929442941696 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#0a320cad` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#0a320cad: 0.131496 -> 0.0 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#1fb56dd2` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#1fb56dd2: 0.0 -> -2.831240622038764e+38 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#7f35453e` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#7f35453e: 32 -> 0 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/?Dirtiness` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/?Dirtiness: 32 -> 0 |
| PlayerAppearance | player | ROAM | `[]/#3d5b2169[]/#2fac2352` | 4 |  |  | [$key=0x072b3ff4]/#3d5b2169[$key=0x186c51d3]/#2fac2352: 82258 (0x00014152) -> 85495 (0x00014df7) |
| PlayerAppearance | player | ROAM | `[]/#3d5b2169[]/#2e28c832` | 4 |  |  | [$key=0x072b3ff4]/#3d5b2169[$key=0x186c51d3]/#2e28c832: 82258 (0x00014152) -> 85495 (0x00014df7) |
| PlayerAppearance | player | ROAM | `[]/?SavedOutfits[]/#fb5bb20d[]/#65121749` |  |  | 5 | s[$key=0x9d26590d]/#fb5bb20d[#65121749=0x0bf1ad68]/#65121749: "0x0bf1ad68" |
| PlayerAppearance | player | ROAM | `[]/?SavedOutfits[]/#fb5bb20d[]/?StateName` |  |  | 5 | [$key=0x9d26590d]/#fb5bb20d[#65121749=0x0bf1ad68]/?StateName: "0x00000000" |
| PlayerAppearance | player | ROAM | `[]/#6a7e136d` | 1 |  |  | [$key=0xd058819f]/#6a7e136d: "0xebb951c3" -> "0x9d26590d" |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 3 | 4 | /#b1c573d9/#aabfe8db[Id=9dae1d31]/Id: -1649533647 (0x9dae1d31) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 3 | 4 | /#b1c573d9/#aabfe8db[Id=9dae1d31]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` |  | 3 | 4 | /#b1c573d9/#aabfe8db[Id=9dae1d31]/#7c27f103: 0 |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?ArticleId` |  | 12 |  | /#fd98f03c[?ArticleId=0x3d6f22d2]/?ArticleId: "0x3d6f22d2" |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?postFlags` |  | 12 |  | /#fd98f03c[?ArticleId=0x3d6f22d2]/?postFlags: 0 |
| ScriptSocialMedia | phone / messages | ROAM | `/#362c6e84[]/#cb172033` | 6 |  |  | /#362c6e84[?AccountId=0x8a3561d9]/#cb172033: 2 -> 65538 (0x00010002) |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/?PostId` | 19 |  |  | /#480afae2[4]/?PostId: "0x00000000" -> "0xdd56ba1a" |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/#56350faf` | 5 |  |  | /#480afae2[4]/#56350faf: 0 -> 131074 (0x00020002) |
| ScriptSocialMedia | phone / messages | ROAM | `/#86d3b6b4[]/#42766640` |  | 6 |  | /#86d3b6b4[+18]/#42766640: "0x257e5bac"  <name jason> |
| ScriptSocialMedia | phone / messages | ROAM | `/#86d3b6b4[]/?PostId` |  | 6 |  | /#86d3b6b4[+18]/?PostId: "0x7422223a" |
| ScriptSocialMedia | phone / messages | ROAM | `/#58dbe7f0[]/?PostIndex` |  | 19 |  | /#58dbe7f0[?PostIndex=1735]/?PostIndex: 1735 |
| ScriptCellphoneSim | phone / messages | ROAM | `/#30aa3b16[]/#11b4931e` | 1 |  |  | /#30aa3b16[?SimId=0x87435872]/#11b4931e: 10 -> 26 |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563705787 (0x5d3441bb) -> 1563776019 (0x5d355413) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1565088095 (0x5d49595f) -> 1565158299 (0x5d4a6b9b) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#168792d9` | 1 |  |  | 0 -> 3 |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563705787 (0x5d3441bb) -> 1563776019 (0x5d355413) |
| ScriptCharacterPhysique | player | ROAM | `/#211db048[]/#84e05b57` | 1 |  |  | /#211db048[0]/#84e05b57: 0 -> 1563707300 (0x5d3447a4) |
| ScriptCharacterPhysique | player | ROAM | `/#211db048[]/#eacdf214` | 1 |  |  | /#211db048[0]/#eacdf214: 0 -> 3 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$x` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$x: -2338.618408 -> -2339.148438 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$y` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$y: -5536.712891 -> -5535.505371 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$z` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$z: 2.279789 -> 2.282802 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Heading` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Heading: 6.282647 -> 3.12983 |
| ScriptTutorials | unlocks | ROAM | `/kdlmlsl[]/Id` |  | 1 |  | /kdlmlsl[Id=0x31cc08a2]/Id: "0x31cc08a2" |
| ScriptAmbientObjective | objective log | ROAM | `/#af556d70[]/#a7840733` | 5 |  |  | /#af556d70[Id=0x0827422f]/#a7840733: 1401 -> 1766 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?CharacterHash` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?CharacterHash: 120274932 (0x072b3ff4) |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?OutfitName` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?OutfitName: 0 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#477567c0` |  | 1 |  | /#b77ca06f[?OutfitName=0]/#477567c0: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?ReplaceAll` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?ReplaceAll: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/Slot` |  | 1 |  | /#b77ca06f[?OutfitName=0]/Slot: 2 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#8eb9f985` |  | 1 |  | /#b77ca06f[?OutfitName=0]/#8eb9f985: 0 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#2bc9c355` |  | 1 |  | /#b77ca06f[?OutfitName=0]/#2bc9c355: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#de26ece4` |  | 1 |  | /#b77ca06f[?OutfitName=0]/#de26ece4: 2 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?KitHash` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?KitHash: "0x00000000" |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?HashState` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?HashState: "0x44e21c90"  <name base> |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$x` | 1 |  |  | -2351.748779 -> -2350.38208 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$y` | 1 |  |  | -5520.631836 -> -5529.572754 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$z` | 1 |  |  | 5.972898 -> 7.000596 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563705787 (0x5d3441bb) -> 1563776019 (0x5d355413) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796074651 (0x6b0dec9b) -> 1796083008 (0x6b0e0d40) |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/?HashId` |  | 3 | 4 | /#fe1d55ef[-0]/?HashId: -41919198 (0xfd805d22) |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/Progress` |  | 3 | 4 | /#fe1d55ef[-0]/Progress: 0.213968 |
| ScriptTemperament | player | ROAM | `/#e333f7bf/#8dfb2ce6` | 1 |  |  | 967 -> 8221 |

## open world -> Forward test (edited) (edit)
6.3 min of play, then the editor added 4 completions (mny_escrt, mny_party, mny_hotel, mny_kidnp) and +3.96 % to the story stat

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| SimpleVariables | time | ROAM | `/#c8893d05` | 1 |  |  | 10 -> 11 |
| SimpleVariables | time | ROAM | `/#fb8c5018` | 1 |  |  | 43 -> 45 |
| SimpleVariables | time | ROAM | `/#ae65d6cb` | 1 |  |  | 7 -> 0 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#fc8f2620{}/?Quantities` | 2 |  |  | =c0000002]/#fc8f2620{?Guids=8395326936396603326}/?Quantities: 2480 -> 20000 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#c500ddf4{}/Locations` | 1 |  |  | d=c0000002]/#c500ddf4{?Guids=-5966038591056015863}/Locations: 0 -> 3221225474 (0xc0000002) |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}/?NumClaims` | 12 |  |  | ventoryId=c0000002]/#767f4a33{#1234eb01=9a14ea5d}/?NumClaims: 3 -> 5 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#c500ddf4{}/#c0251e62` | 1 |  |  | Id=c0000003]/#c500ddf4{?Guids=6253480954643812534}/#c0251e62: 0 -> 4294967295 (0xffffffff) |
| PlayerPed | player | ROAM | `/Position/$x` | 1 |  |  | -2351.748779 -> -2338.7854 |
| PlayerPed | player | ROAM | `/Position/$y` | 1 |  |  | -5520.631836 -> -5535.53125 |
| PlayerPed | player | ROAM | `/Position/$z` | 1 |  |  | 5.972898 -> 2.430049 |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 19 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 879823348 (0x347109f4) -> 3336739599 (0xc6e29b0f) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.704896 -> 0.634012 |
| RadioStations | world state | ROAM | `/RadioStations[]/#59d49364[]/?HistorySpace[]` |  | 14 | 15 | fd=f3992334]/#59d49364[#2a02e6b1=949f37d0]/?HistorySpace[-0]: 2517200486 (0x96096e66) |
| RadioStations | world state | ROAM | `/RadioStations[]/#b04c93ed/?HistorySpace[]` | 30 | 15 | 1 | adioStations[#8df2d2fd=f3992334]/#b04c93ed/?HistorySpace[+0]: 3154705270 (0xbc08fb76) |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 4 |  |  | /RadioStations[#8df2d2fd=bd3ee99f]/#e935988b: 0 -> 736373377 (0x2be42a81) |
| Vehicles | vehicles | ROAM | `[]/crc` | 1 |  |  | [id=210b460c]/crc: 2245285653 (0x85d45715) -> 2669512128 (0x9f1d85c0) |
| Vehicles | vehicles | ROAM | `[]/bytes[]` | 5 | 1 | 2521 | [id=210b460c]/bytes[0]: 14 -> 54 |
| Persistence | time | ROAM | `/#c8893d05` | 1 |  |  | 10 -> 11 |
| Persistence | time | ROAM | `/#fb8c5018` | 1 |  |  | 43 -> 45 |
| Persistence | time | ROAM | `/#ae65d6cb` | 1 |  |  | 7 -> 0 |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  |  | 6 | /#09244cb9[#179de28f=39ab9c97]/#179de28f: 967548055 (0x39ab9c97) |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` |  |  | 6 | /#09244cb9[#179de28f=39ab9c97]/#2777c4ad: false |
| ContentTags | unlocks | FLOW | `[]/?TagId` |  | 1 |  | [?TagId=0x1ef87d70]/?TagId: "0x1ef87d70" |
| ContentTags | unlocks | FLOW | `[]/#c4a17a2d` |  | 1 |  | [?TagId=0x1ef87d70]/#c4a17a2d: 1563711061 (0x5d345655) |
| ContentTags | unlocks | FLOW | `[]/#75ccd129` |  | 1 |  | [?TagId=0x1ef87d70]/#75ccd129: 0 |
| Discovery | world state | ROAM | `/#713b0597[]/Name` |  | 1 |  | /#713b0597[Name=0x3da6786c]/Name: "0x3da6786c" |
| Discovery | world state | ROAM | `/#713b0597[]/Hash` |  | 1 |  | /#713b0597[Name=0x3da6786c]/Hash: 2029607381 (0x78f959d5) |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$bits` |  | 1 |  | /#713b0597[Name=0x3da6786c]/Discovered/$bits: 19 |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$content` |  | 1 |  | /#713b0597[Name=0x3da6786c]/Discovered/$content: "int_array" |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$data[]` |  | 1 |  | /#713b0597[Name=0x3da6786c]/Discovered/$data[0]: "0x00000008" |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 2 |  |  | /?CooldownGroups{Names=4d542e0d}/#3fe7456c: 404325 (0x00062b65) -> 28289 |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}` |  | 1 |  | /?CooldownGroups{Names=efb0e07b}: {#3fe7456c=103730} |
| WorldEvents_2 | world state | ROAM | `/#4eaa5ba8{}` |  | 31 | 5 | 4eaa5ba8{#126c38b0=6cfa55b7,#3fe7456c=000281e5,Categories=1}: {#2db5fcdb=0} |
| WorldEvents_2 | world state | ROAM | `/#4355c489{}` |  | 2 |  | /#4355c489{#126c38b0=f845ef03}: {#781a1d67=0, #da3b659a=1, #144f6d73=2} |
| NonInteractiveEvents | world state | ROAM | `/?InstanceCooldowns[]/$value` | 1 |  |  | /?InstanceCooldowns[$key=10f05dba]/$value: 14204325 (0x00d8bda5) -> 13828289 (0x00d300c1) |
| NonInteractiveEvents | world state | ROAM | `/#c82b5cf9[]/$value` | 1 |  |  | /#c82b5cf9[$key=9132277961591328464]/$value: 17384230 (0x01094326) -> 17008194 (0x01038642) |
| Stats_2 | stats | FLOW | `?FloatData/#d3526971` | 1 |  |  | /?FloatData/#d3526971.story@story000: 2.97 -> 6.93 |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 2 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 1400084 (0x00155d14) -> 1775242 (0x001b168a) |
| Stats_2 | stats | ROAM | `#97232209/#6cd9e9f2` | 1 |  |  | /#97232209/#6cd9e9f2.#00000000@#25350e5c: 407 -> 10407 |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#25350e5c: 84845 (0x00014b6d) -> 88566 (0x000159f6) |
| Stats_2 | stats | ROAM | `#97232209/#b1779a3c` | 2 |  |  | /#97232209/#b1779a3c.#362c337e@story000: 916075 (0x000dfa6b) -> 1291574 (0x0013b536) |
| Stats_2 | stats | ROAM | `#97232209/#b2b08393` | 1 |  |  | /#97232209/#b2b08393.#00000000@#25350e5c: 2480 -> 20000 |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 1400084 (0x00155d14) -> 1775242 (0x001b168a) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 1641667 (0x00190cc3) -> 2017166 (0x001ec78e) |
| Stats_2 | stats | ROAM | `#97232209/#fac57990` | 1 |  |  | /#97232209/#fac57990.#00000000@#25350e5c: 2887 -> 30407 |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 2 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 1286529 (0x0013a181) -> 1662028 (0x00195c4c) |
| Stats_2 | stats | ROAM | `#97232209/time` | 8 |  |  | /#97232209/time.#8b00064c@#25350e5c: 174622 (0x0002aa1e) -> 194836 (0x0002f914) |
| Stats_2 | stats | ROAM | `?FloatData/dist` | 6 |  |  | /?FloatData/dist.#c357dc5a@#25350e5c: 382.647888 -> 384.204376 |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 35 -> 41 |
| Stats_2 | stats | ROAM | `?IntData/#8f831c79` | 6 |  |  | /?IntData/#8f831c79.#8b00064c@#25350e5c: 1 -> 2 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 1333067 (0x0014574b) -> 18123008396847340573 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#0a320cad` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#0a320cad: 0.131496 -> 0.105426 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#1fb56dd2` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#1fb56dd2: 0.0 -> -1.348541444961018e+36 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#7f35453e` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#7f35453e: 32 -> 0 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/?Dirtiness` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/?Dirtiness: 32 -> 0 |
| PlayerAppearance | player | ROAM | `[]/#3d5b2169[]/#2fac2352` | 4 |  |  | [$key=0x072b3ff4]/#3d5b2169[$key=0x186c51d3]/#2fac2352: 82258 (0x00014152) -> 84928 (0x00014bc0) |
| PlayerAppearance | player | ROAM | `[]/#3d5b2169[]/#2e28c832` | 4 |  |  | [$key=0x072b3ff4]/#3d5b2169[$key=0x186c51d3]/#2e28c832: 82258 (0x00014152) -> 84928 (0x00014bc0) |
| PlayerAppearance | player | ROAM | `[]/?SavedOutfits[]/#fb5bb20d[]/#65121749` |  |  | 5 | s[$key=0x9d26590d]/#fb5bb20d[#65121749=0x0bf1ad68]/#65121749: "0x0bf1ad68" |
| PlayerAppearance | player | ROAM | `[]/?SavedOutfits[]/#fb5bb20d[]/?StateName` |  |  | 5 | [$key=0x9d26590d]/#fb5bb20d[#65121749=0x0bf1ad68]/?StateName: "0x00000000" |
| PlayerAppearance | player | ROAM | `[]/#6a7e136d` | 1 |  |  | [$key=0xd058819f]/#6a7e136d: "0xebb951c3" -> "0x9d26590d" |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 2 | 2 | /#b1c573d9/#aabfe8db[Id=5d49997a]/Id: 1565104506 (0x5d49997a) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 2 | 2 | /#b1c573d9/#aabfe8db[Id=5d49997a]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` |  | 2 | 2 | /#b1c573d9/#aabfe8db[Id=5d49997a]/#7c27f103: 0 |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?ArticleId` |  | 2 |  | /#fd98f03c[?ArticleId=0x3d6f22d2]/?ArticleId: "0x3d6f22d2" |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?postFlags` |  | 2 |  | /#fd98f03c[?ArticleId=0x3d6f22d2]/?postFlags: 0 |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/?PostId` | 1 |  |  | /#480afae2[1734]/?PostId: "0x00000000" -> "0xfa853e0b" |
| ScriptSocialMedia | phone / messages | ROAM | `/#58dbe7f0[]/?PostIndex` |  | 1 |  | /#58dbe7f0[?PostIndex=1735]/?PostIndex: 1735 |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563705787 (0x5d3441bb) -> 1563709499 (0x5d34503b) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1565088095 (0x5d49595f) -> 1565091797 (0x5d4967d5) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563705787 (0x5d3441bb) -> 1563709499 (0x5d34503b) |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$x` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$x: -2338.618408 -> -2339.148438 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$y` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$y: -5536.712891 -> -5535.505371 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$z` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$z: 2.279789 -> 2.282802 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Heading` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Heading: 6.282647 -> 3.12983 |
| ScriptAmbientObjective | objective log | ROAM | `/#af556d70[]/#a7840733` | 5 |  |  | /#af556d70[Id=0x0827422f]/#a7840733: 1401 -> 1955 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?CharacterHash` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?CharacterHash: 120274932 (0x072b3ff4) |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?OutfitName` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?OutfitName: 0 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#477567c0` |  | 1 |  | /#b77ca06f[?OutfitName=0]/#477567c0: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?ReplaceAll` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?ReplaceAll: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/Slot` |  | 1 |  | /#b77ca06f[?OutfitName=0]/Slot: 2 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#8eb9f985` |  | 1 |  | /#b77ca06f[?OutfitName=0]/#8eb9f985: 0 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#2bc9c355` |  | 1 |  | /#b77ca06f[?OutfitName=0]/#2bc9c355: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#de26ece4` |  | 1 |  | /#b77ca06f[?OutfitName=0]/#de26ece4: 2 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?KitHash` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?KitHash: "0x00000000" |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?HashState` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?HashState: "0x44e21c90"  <name base> |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$x` | 1 |  |  | -2351.748779 -> -2339.148438 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$y` | 1 |  |  | -5520.631836 -> -5535.505371 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$z` | 1 |  |  | 5.972898 -> 2.282802 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563705787 (0x5d3441bb) -> 1563709499 (0x5d34503b) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796074651 (0x6b0dec9b) -> 1796084454 (0x6b0e12e6) |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/#ea0ddfb4` |  | 4 |  | /#7ed0c5af[#ea0ddfb4=0x87ea06e1]/#ea0ddfb4: "0x87ea06e1"  <mission mny_escrt "Adventures in Babysitting"> |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/?CompletionType` |  | 4 |  | /#7ed0c5af[#ea0ddfb4=0x87ea06e1]/?CompletionType: 1 |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/Progress` | 2 | 1 | 2 | /#fe1d55ef[?HashId=fd805d22]/Progress: 0.213968 -> 0.502977 |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/?HashId` |  | 1 | 2 | /#fe1d55ef[?HashId=5d49997a]/?HashId: 1565104506 (0x5d49997a) |
| ScriptTemperament | player | ROAM | `/#e333f7bf/#8dfb2ce6` | 1 |  |  | 967 -> 1333 |
| ScriptMediaDisplay | phone / messages | EDIT | `/#f717d168[]/#dab2b616` | 1 |  |  | ?EntityIndex=694f4062-12e1-288b-0000-0000bad249e6]/#dab2b616: false -> true |

## Forward test -> Gear Up passed (pass)
completion +5cb7db5c (Gear Up); 16.0 min of play; relationship 36 -> 80 is an editor test, not the pass

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| SimpleVariables | time | ROAM | `/#c8893d05` | 1 |  |  | 11 -> 14 |
| SimpleVariables | time | ROAM | `/#fb8c5018` | 1 |  |  | 45 -> 31 |
| SimpleVariables | time | ROAM | `/#ae65d6cb` | 1 |  |  | 0 -> 11 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620{}/#c5730137` | 103 |  |  | Id=c0000002]/#fc8f2620{?Guids=8395326936396604351}/#c5730137: 6 -> 7 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620{}` |  | 32 | 2 | ?InventoryId=c0000002]/#fc8f2620{?Guids=8395326936396603325}: {#c5730137=34, #be8e255c=2084597891  <text "Cash">, #12ae4287=3461647605, ?Quantities=12 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620/?EquippedFlags[]` |  | 32 | 2 | ntories[?InventoryId=c0000002]/#fc8f2620/?EquippedFlags[-11]: false |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1{}/#c5730137` | 1 |  |  | Id=c0000002]/#6ebbccb1{?Guids=8395326936396612137}/#c5730137: 29 -> 36 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4{}/#c5730137` | 5 |  |  | Id=c0000002]/#c500ddf4{?Guids=6253480954643811751}/#c5730137: 19 -> 9 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4{}` |  | 2 |  | ?InventoryId=c0000002]/#c500ddf4{?Guids=-314658412368799713}: {#c5730137=9, #be8e255c=3867534127, #12ae4287=2054733901, ?Quantities=1, #4b22373a=0, #c |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4/?EquippedFlags[]` |  | 2 |  | entories[?InventoryId=c0000002]/#c500ddf4/?EquippedFlags[+5]: false |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4/#c84eb3e9[]` |  | 2 |  | /?Inventories[?InventoryId=c0000002]/#c500ddf4/#c84eb3e9[+5]: true |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4/#0882cd47[]` |  | 2 |  | /?Inventories[?InventoryId=c0000002]/#c500ddf4/#0882cd47[+5]: true |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4/#590ad213[]` |  | 2 |  | /?Inventories[?InventoryId=c0000002]/#c500ddf4/#590ad213[+5]: false |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/Items[]` | 3 | 39 | 7 | /?Inventories[?InventoryId=c0000002]/Items[+97]: 5 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/?ParentGuids[]` | 36 | 3 | 1 | /?Inventories[?InventoryId=c0000002]/?ParentGuids[5]: -5966038591056015862 -> -314658412368799712 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#62edb0ef[]` |  | 2 |  | /?Inventories[?InventoryId=c0000002]/#62edb0ef[+3]: "0xe685e32f" |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#1085013f{}/#c5730137` | 1 |  |  | Id=c0000003]/#1085013f{?Guids=6253480954643811756}/#c5730137: 5 -> 6 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}/?NumClaims` | 12 |  |  | ventoryId=c0000002]/#767f4a33{#1234eb01=9a14ea5d}/?NumClaims: 5 -> 8 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}` |  | 7 |  | ntories[?InventoryId=c0000002]/#767f4a33{#1234eb01=aa344b7b}: {?NumClaims=1} |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#fc8f2620{}/?Quantities` | 2 |  |  | =c0000003]/#fc8f2620{?Guids=8395326936396603324}/?Quantities: 10407 -> 8192 |
| UnlockInfo_2_0 | unlocks | FLOW | `{}` |  | 3 |  | {#c17a88eb=5e3316e5}: {#d681b464=15} |
| UnlockInfo_2_1 | unlocks | FLOW | `{}` |  | 1 |  | {#c17a88eb=e685e32f}: {#d681b464=14} |
| PlayerPed | player | ROAM | `/Position/$x` | 1 |  |  | -2338.7854 -> -2335.490479 |
| PlayerPed | player | ROAM | `/Position/$y` | 1 |  |  | -5535.53125 -> -5534.707031 |
| PlayerPed | player | ROAM | `/Position/$z` | 1 |  |  | 2.430049 -> 3.034777 |
| PlayerPed | player | ROAM | `/#0834e1d0` | 1 |  |  | 170.0 -> 138.309433 |
| PlayerDiscoverables_2 | world state | PASS | `[]{}` |  | 1 |  | [#53786a88=5]{?NameHashes=e685e32f}: {Flags=1} |
| RadioStations | world state | ROAM | `/#1d8112f1[]` | 1 |  |  | /#1d8112f1[115]: 0 -> 1 |
| RadioStations | world state | ROAM | `/#b850c717[]/?HistorySpace[]` |  | 36 |  | /#b850c717[1]/?HistorySpace[+0]: 2630516615 (0x9cca7f87) |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 19 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 3336739599 (0xc6e29b0f) -> 3652143543 (0xd9af49b7) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.634012 -> 0.748332 |
| RadioStations | world state | ROAM | `/RadioStations[]/#59d49364[]/?HistorySpace[]` | 9 | 44 |  | fd=f3992334]/#59d49364[#2a02e6b1=2be42a81]/?HistorySpace[+0]: 476030366 (0x1c5fa59e) |
| RadioStations | world state | ROAM | `/RadioStations[]/#b04c93ed/?HistorySpace[]` | 70 | 32 | 7 | adioStations[#8df2d2fd=f3992334]/#b04c93ed/?HistorySpace[+0]: 2297765777 (0x88f51f91) |
| RadioStations | world state | ROAM | `/RadioStations[]/#37d7b549` | 1 |  |  | /RadioStations[#8df2d2fd=6c585bec]/#37d7b549: 87.612007 -> 236.695297 |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 3 |  |  | /RadioStations[#8df2d2fd=bd4f1e73]/#e935988b: 736373377 (0x2be42a81) -> 2493462480 (0x949f37d0) |
| Vehicles | vehicles | ROAM | `[]/crc` | 1 |  |  | [id=210b460c]/crc: 2669512128 (0x9f1d85c0) -> 2500222691 (0x95065ee3) |
| Vehicles | vehicles | ROAM | `[]/bytes[]` | 10 | 2488 |  | [id=210b460c]/bytes[0]: 54 -> 238 |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/?saveParams[]/$type` |  | 2 |  | nges[?challengeId=0x0147271e]/#b7440b46/?saveParams[0]/$type: 3423802967 (0xcc131657) |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/?saveParams[]/score` |  | 2 |  | nges[?challengeId=0x0147271e]/#b7440b46/?saveParams[0]/score: 1 |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/?saveParams[]/sourceId/#f489d8ba` |  | 2 |  | geId=0x0147271e]/#b7440b46/?saveParams[0]/sourceId/#f489d8ba: "0x7afe7032"  <name studied> |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/?saveParams[]/sourceId/?ItemId` |  | 2 |  | engeId=0x0147271e]/#b7440b46/?saveParams[0]/sourceId/?ItemId: "0x803e392c"  <name weapons> |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/?saveParams[]/sourceId/#24d122e8` |  | 2 |  | geId=0x0147271e]/#b7440b46/?saveParams[0]/sourceId/#24d122e8: "0x5b5eeffe"  <name story000> |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/$type` | 5 |  |  | 2]/?savedChallenges[?challengeId=0xe37df98c]/#b7440b46/$type: "0x209f39e2"  <name NULL> -> 3423802967 (0xcc131657) |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/score` | 3 | 3 |  | 2]/?savedChallenges[?challengeId=0xe37df98c]/#b7440b46/score: 1 |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/#f489d8ba` |  | 3 |  | lenges[?challengeId=0xe37df98c]/#b7440b46/sourceId/#f489d8ba: "0xe37df98c" |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/?ItemId` |  | 3 |  | allenges[?challengeId=0xe37df98c]/#b7440b46/sourceId/?ItemId: "0x00000000" |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/#24d122e8` |  | 3 |  | lenges[?challengeId=0xe37df98c]/#b7440b46/sourceId/#24d122e8: "0x00000000" |
| Collectibles_2 | world state | PASS | `/?UniqueCollectibles{}/?stateFlags` | 5 |  |  | /?UniqueCollectibles{keys=0b71fac8}/?stateFlags: 0 -> 1 |
| Collectibles_2 | world state | FLOW | `/?UniqueCollectibles{}/#a7cc5745` | 5 |  |  | /?UniqueCollectibles{keys=0b71fac8}/#a7cc5745: 0 -> 1 |
| Persistence | time | ROAM | `/#c8893d05` | 1 |  |  | 11 -> 14 |
| Persistence | time | ROAM | `/#fb8c5018` | 1 |  |  | 45 -> 31 |
| Persistence | time | ROAM | `/#ae65d6cb` | 1 |  |  | 0 -> 11 |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  | 1 | 54 | /#09244cb9[#179de28f=4028a42b]/#179de28f: 1076405291 (0x4028a42b) |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` | 1 | 1 | 54 | /#09244cb9[#179de28f=4028a42b]/#2777c4ad: true |
| ContentTags | unlocks | FLOW | `[]/#c4a17a2d` | 1 | 3 |  | [?TagId=0x1ef87d70]/#c4a17a2d: 1563711061 (0x5d345655) -> 1563720454 (0x5d347b06) |
| ContentTags | unlocks | FLOW | `[]/?TagId` |  | 3 |  | [?TagId=0x41052e0c]/?TagId: "0x41052e0c" |
| ContentTags | unlocks | FLOW | `[]/#75ccd129` |  | 3 |  | [?TagId=0x41052e0c]/#75ccd129: 0 |
| Discovery | world state | FLOW | `/?FlagState[]/?StateFlags` | 3 |  |  | /?FlagState[Name=0x5cb7db5c]/?StateFlags: 320 -> 448 |
| Discovery | world state | FLOW | `/?DiscoveryOrder[]` | 1 |  |  | /?DiscoveryOrder[2]: "0x5cb7db5c" -> "0xd244cb70"  <text "Just a Scratch"> |
| Discovery | world state | ROAM | `/Discovered[]` | 5 |  |  | /Discovered[2]: "0x48d6f312" -> "0x5cb7db5c" |
| Discovery | world state | ROAM | `/#713b0597[]/Name` |  | 2 |  | /#713b0597[Name=0x71e580f6]/Name: "0x71e580f6" |
| Discovery | world state | ROAM | `/#713b0597[]/Hash` |  | 2 |  | /#713b0597[Name=0x71e580f6]/Hash: 804821610 (0x2ff89a6a) |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$bits` |  | 2 |  | /#713b0597[Name=0x71e580f6]/Discovered/$bits: 48 |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$content` |  | 2 |  | /#713b0597[Name=0x71e580f6]/Discovered/$content: "int_array" |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$data[]` |  | 3 |  | /#713b0597[Name=0x71e580f6]/Discovered/$data[0]: "0x00100000" |
| WorldEvents_2 | world state | FLOW | `/#948aee30[]` | 5 |  | 1 | /#948aee30[14]: 1598108724351971613 -> 7930436846221347180 |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}` |  | 6 | 2 | /?CooldownGroups{Names=4d542e0d}: {#3fe7456c=28289} |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 1 |  |  | /?CooldownGroups{Names=96c8a5c5}/#3fe7456c: 11462758 (0x00aee866) -> 10502427 (0x00a0411b) |
| WorldEvents_2 | world state | ROAM | `/#4eaa5ba8{}` |  | 47 | 31 | /#4eaa5ba8{#126c38b0=49c054ef,#3fe7456c=6457,Categories=0}: {#2db5fcdb=0} |
| WorldEvents_2 | world state | ROAM | `/#4355c489{}` |  | 5 |  | /#4355c489{#126c38b0=beffb303}: {#781a1d67=0, #da3b659a=1, #144f6d73=2} |
| PlayerCharacter | player | PASS | `/?attributeSet[]/#177caa16` | 1 |  |  | /?attributeSet[Name=0x257e5bac]/#177caa16: -19.0 -> -20.5 |
| PlayerCharacter | player | PASS | `/relationship` | 1 |  |  | 36 -> 80 |
| PlayerCharacter | player | PASS | `/?relationshipLevel` | 1 |  |  | 1 -> 2 |
| InGameMedia | phone / messages | PASS | `[]/#0c43340f` |  | 2 |  | [#0c43340f=0xea84802d]/#0c43340f: "0xea84802d" |
| InGameMedia | phone / messages | FLOW | `[]/#b6929ed2` |  | 2 |  | [#0c43340f=0xea84802d]/#b6929ed2: 35929035 (0x02243bcb) |
| NonInteractiveEvents | world state | FLOW | `/?InstanceCooldowns[]/$key` |  | 1 |  | /?InstanceCooldowns[$key=4040a19f]/$key: 1077977503 (0x4040a19f) |
| NonInteractiveEvents | world state | ROAM | `/?InstanceCooldowns[]/$value` | 1 | 1 |  | /?InstanceCooldowns[$key=10f05dba]/$value: 13828289 (0x00d300c1) -> 12867958 (0x00c45976) |
| NonInteractiveEvents | world state | ROAM | `/#c82b5cf9[]/$value` | 1 |  |  | /#c82b5cf9[$key=9132277961591328464]/$value: 17008194 (0x01038642) -> 16047863 (0x00f4def7) |
| Stats_2 | stats | PASS | `#40ee3695/#0213173c` | 2 |  |  | /#40ee3695/#0213173c.ammo@#25350e5c: 0 -> 12 |
| Stats_2 | stats | PASS | `#40ee3695/#03b84cfa` | 1 |  |  | /#40ee3695/#03b84cfa.#00000000@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/#151386ec` | 2 |  |  | /#40ee3695/#151386ec.#00000000@#25350e5c: 0 -> 7 |
| Stats_2 | stats | PASS | `#40ee3695/#1b53d367` | 2 |  |  | /#40ee3695/#1b53d367.#00000000@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/#7023075a` | 1 |  |  | /#40ee3695/#7023075a.#00000000@story000: 2 -> 4 |
| Stats_2 | stats | PASS | `#40ee3695/#70e5cd16` | 4 |  |  | /#40ee3695/#70e5cd16.vehicle@#25350e5c: 501781629 (0x1de8947d)  <text "Lure Predator L35P"> -> 1258983059 (0x4b0a8e93)  <text "'70 Vapid Ganado"> |
| Stats_2 | stats | PASS | `#40ee3695/#74c692bb` | 3 |  |  | /#40ee3695/#74c692bb.#00000000@#25350e5c: 0 -> 4 |
| Stats_2 | stats | PASS | `#40ee3695/#875b5e28` | 5 |  |  | /#40ee3695/#875b5e28.gunshop@story000: 0 -> 3184228430 (0xbdcb784e)  <text "Chuck's Tackle & Shot"> |
| Stats_2 | stats | PASS | `#40ee3695/#a10a1181` | 1 |  |  | /#40ee3695/#a10a1181.#e685e32f@story000: 0 -> 9 |
| Stats_2 | stats | PASS | `#40ee3695/#baf4b822` | 1 |  |  | /#40ee3695/#baf4b822.#5dd25bac@story000: 0 -> 8 |
| Stats_2 | stats | PASS | `#40ee3695/#c278b779` | 2 |  |  | /#40ee3695/#c278b779.#00000000@#25350e5c: 0 -> 7 |
| Stats_2 | stats | PASS | `#40ee3695/#d283bea7` | 1 |  |  | /#40ee3695/#d283bea7.#bdcb784e@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/hits` | 1 |  |  | /#40ee3695/hits.#00000000@story000: 0 -> 8 |
| Stats_2 | stats | PASS | `#456ae73c/#2bd4360b` | 1 |  |  | /#456ae73c/#2bd4360b.#e685e32f@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#456ae73c/#88b7a27f` | 1 |  |  | /#456ae73c/#88b7a27f.#00000000@#cc31ef42: 0 -> 1 |
| Stats_2 | stats | PASS | `#456ae73c/purchased` | 1 |  |  | /#456ae73c/purchased.#bae82443@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#97232209/#2bacc26b` | 2 |  |  | /#97232209/#2bacc26b.#e685e32f@#25350e5c: 0 -> 29051 |
| Stats_2 | stats | PASS | `#97232209/#2f267fd9` | 1 |  |  | /#97232209/#2f267fd9.#5dd25bac@story000: 0 -> 2355 |
| Stats_2 | stats | PASS | `#97232209/#3e05e88b` | 1 |  |  | /#97232209/#3e05e88b.#e685e32f@story000: 0 -> 1905 |
| Stats_2 | stats | PASS | `#97232209/#42cf676b` | 2 |  |  | /#97232209/#42cf676b.#00000000@#25350e5c: 104104 (0x000196a8) -> 108542 (0x0001a7fe) |
| Stats_2 | stats | PASS | `#97232209/#4771a1ee` | 6 |  |  | /#97232209/#4771a1ee.#0655c839@#25350e5c: 0 -> 53800 |
| Stats_2 | stats | PASS | `#97232209/#699a156c` | 2 |  |  | /#97232209/#699a156c.weapon@#25350e5c: 0 -> 29051 |
| Stats_2 | stats | PASS | `#97232209/#6c7628d0` | 1 |  |  | /#97232209/#6c7628d0.#00000000@#cc31ef42: 0 -> 169186 (0x000294e2) |
| Stats_2 | stats | PASS | `#97232209/#92ddc340` | 2 |  |  | /#97232209/#92ddc340.#00000000@#25350e5c: 0 -> 12503 |
| Stats_2 | stats | PASS | `#97232209/#a34c03a5` | 6 |  |  | /#97232209/#a34c03a5.#0655c839@#25350e5c: 0 -> 53800 |
| Stats_2 | stats | PASS | `#97232209/#a7f4ef5e` | 1 |  |  | /#97232209/#a7f4ef5e.#e685e32f@story000: 0 -> 450 |
| Stats_2 | stats | PASS | `#97232209/#d5a6fb7a` | 1 |  |  | /#97232209/#d5a6fb7a.#5dd25bac@story000: 0 -> 2355 |
| Stats_2 | stats | PASS | `#97232209/#f5f071e8` | 4 |  |  | /#97232209/#f5f071e8.#6c6d502c@#25350e5c: 0 -> 1905 |
| Stats_2 | stats | PASS | `?BoolData/#77c40f64` | 1 |  |  | /?BoolData/#77c40f64.#e685e32f@story000: false -> true |
| Stats_2 | stats | PASS | `?FloatData/#0583da02` | 3 |  |  | /?FloatData/#0583da02.#00000000@#25350e5c: 0.0 -> 9.706613 |
| Stats_2 | stats | PASS | `?FloatData/#1f53c8ef` | 2 |  |  | /?FloatData/#1f53c8ef.#00000000@story000: 0.0 -> 31.690567 |
| Stats_2 | stats | PASS | `?FloatData/#48757301` | 2 |  |  | /?FloatData/#48757301.#00000000@story000: 100.0 -> 481.807068 |
| Stats_2 | stats | PASS | `?FloatData/#aca35019` | 2 |  |  | /?FloatData/#aca35019.#00000000@#25350e5c: 0.0 -> 58.333332 |
| Stats_2 | stats | PASS | `?FloatData/accuracy` | 1 |  |  | /?FloatData/accuracy.#e685e32f@story000: 0.0 -> 58.333332 |
| Stats_2 | stats | PASS | `?IntData/#0076aebf` | 10 |  |  | /?IntData/#0076aebf.#064dadad@#25350e5c: 1 -> 3 |
| Stats_2 | stats | PASS | `?IntData/#151386ec` | 1 |  |  | /?IntData/#151386ec.#e685e32f@story000: 0 -> 7 |
| Stats_2 | stats | PASS | `?IntData/#2387f7c1` | 1 |  |  | /?IntData/#2387f7c1.#e685e32f@story000: 0 -> 6 |
| Stats_2 | stats | PASS | `?IntData/#2c89e9c5` | 4 |  |  | /?IntData/#2c89e9c5.#00775f17@#25350e5c: 1 -> 2 |
| Stats_2 | stats | PASS | `?IntData/#39e665be` | 2 |  |  | /?IntData/#39e665be.#336165a1@story000: 1 -> 2 |
| Stats_2 | stats | PASS | `?IntData/#5762a638` | 2 |  |  | /?IntData/#5762a638.weapon@#25350e5c: 0 -> 2 |
| Stats_2 | stats | PASS | `?IntData/#702d5a0c` | 1 |  |  | /?IntData/#702d5a0c.#00000000@story000: 64636423 (0x03da4607)  <mission int_chase "Gone Fishing"> -> 1555553116 (0x5cb7db5c) |
| Stats_2 | stats | PASS | `?IntData/#87217f52` | 2 |  |  | /?IntData/#87217f52.#c06bbbd7@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#89230bdc` | 1 |  |  | /?IntData/#89230bdc.#00000000@story000: 9 -> 10 |
| Stats_2 | stats | PASS | `?IntData/#8f8b4b2d` | 3 |  |  | /?IntData/#8f8b4b2d.#427538c3@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#a10a1181` | 1 |  |  | /?IntData/#a10a1181.weapon@story000: 0 -> 9 |
| Stats_2 | stats | PASS | `?IntData/#b72095e7` | 10 |  |  | /?IntData/#b72095e7.#064dadad@#25350e5c: 1 -> 4 |
| Stats_2 | stats | PASS | `?IntData/#c6f6a787` | 10 |  |  | /?IntData/#c6f6a787.#064dadad@#25350e5c: 1 -> 4 |
| Stats_2 | stats | PASS | `?IntData/#f0be0038` | 6 |  |  | /?IntData/#f0be0038.#0655c839@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/headshots` | 8 |  |  | /?IntData/headshots.#00000000@#25350e5c: 0 -> 2 |
| Stats_2 | stats | PASS | `?IntData/hits` | 2 |  |  | /?IntData/hits.#7bcb8955@story000: 0 -> 8 |
| Stats_2 | stats | PASS | `?IntData/incapacitations` | 11 |  |  | /?IntData/incapacitations.#064dadad@#25350e5c: 1 -> 3 |
| Stats_2 | stats | PASS | `?IntData/kills` | 30 |  |  | /?IntData/kills.#00000000@#25350e5c: 0 -> 2 |
| Stats_2 | stats | PASS | `?IntData/misses` | 2 |  |  | /?IntData/misses.#00000000@#25350e5c: 0 -> 5 |
| Stats_2 | stats | PASS | `?IntData/shots` | 6 |  |  | /?IntData/shots.#00000000@#25350e5c: 0 -> 12 |
| Stats_2 | stats | PASS | `?IntData/studied` | 2 |  |  | /?IntData/studied.#8dc8c123@story000: 2 -> 3 |
| Stats_2 | stats | FLOW | `?FloatData/#d3526971` | 7 |  |  | /?FloatData/#d3526971.#00000000@story000: 1.545 -> 4.096508 |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 6 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 1775242 (0x001b168a) -> 2733660 (0x0029b65c) |
| Stats_2 | stats | ROAM | `#97232209/#2b48c234` | 1 |  |  | /#97232209/#2b48c234.#1ae1f4f1@story000: 1796074062 (0x6b0dea4e) -> 1796140869 (0x6b0eef45) |
| Stats_2 | stats | ROAM | `#97232209/#6cd9e9f2` | 1 |  |  | /#97232209/#6cd9e9f2.#00000000@#25350e5c: 10407 -> 8192 |
| Stats_2 | stats | ROAM | `#97232209/#86022ec8` | 1 |  |  | /#97232209/#86022ec8.#1ae1f4f1@#25350e5c: 130906 (0x0001ff5a) -> 180602 (0x0002c17a) |
| Stats_2 | stats | ROAM | `#97232209/#89ed7597` | 1 |  |  | /#97232209/#89ed7597.#1ae1f4f1@story000: 137483 (0x0002190b) -> 191981 (0x0002eded) |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#25350e5c: 88566 (0x000159f6) -> 98564 (0x00018104) |
| Stats_2 | stats | ROAM | `#97232209/#b1779a3c` | 3 |  |  | /#97232209/#b1779a3c.#362c337e@story000: 1291574 (0x0013b536) -> 2250510 (0x0022570e) |
| Stats_2 | stats | ROAM | `#97232209/#bb210f95` | 1 |  |  | /#97232209/#bb210f95.#1ae1f4f1@story000: 130906 (0x0001ff5a) -> 180602 (0x0002c17a) |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 1775242 (0x001b168a) -> 2733660 (0x0029b65c) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 2017166 (0x001ec78e) -> 2976102 (0x002d6966) |
| Stats_2 | stats | ROAM | `#97232209/#e0555cdd` | 1 |  |  | /#97232209/#e0555cdd.#69697274@story000: 138534 (0x00021d26) -> 190962 (0x0002e9f2) |
| Stats_2 | stats | ROAM | `#97232209/#fac57990` | 1 |  |  | /#97232209/#fac57990.#00000000@#25350e5c: 30407 -> 28192 |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 2 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 1662028 (0x00195c4c) -> 2620964 (0x0027fe24) |
| Stats_2 | stats | ROAM | `#97232209/time` | 14 |  |  | /#97232209/time.#68ab84b5@#25350e5c: 47858 -> 58961 |
| Stats_2 | stats | ROAM | `?FloatData/#095d24e4` | 1 |  |  | /?FloatData/#095d24e4.#1ae1f4f1@story000: 2816.500244 -> 3416.905029 |
| Stats_2 | stats | ROAM | `?FloatData/#1bddb906` | 1 |  |  | /?FloatData/#1bddb906.#00000000@story000: 45.655876 -> 40.229561 |
| Stats_2 | stats | ROAM | `?FloatData/#2315af12` | 2 |  |  | /?FloatData/#2315af12.#69697274@#25350e5c: 2816.500244 -> 3416.905029 |
| Stats_2 | stats | ROAM | `?FloatData/dist` | 18 |  |  | /?FloatData/dist.#1ae1f4f1@story000: 2816.500244 -> 3416.905029 |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 41 -> 53 |
| Stats_2 | stats | ROAM | `?IntData/#53f5b035` | 4 |  |  | /?IntData/#53f5b035.#00000000@#25350e5c: 0 -> 2 |
| Stats_2 | stats | ROAM | `?IntData/#8f831c79` | 12 |  |  | /?IntData/#8f831c79.#68ab84b5@#25350e5c: 12 -> 14 |
| PlayerAppearance | player | FLOW | `[]/#cabbe057[]/#12f85293[]/Item` | 8 |  |  | [$key=0x072b3ff4]/#cabbe057[0]/#12f85293[4]/Item: "0x1c2b2213" -> "0xec8426cf" |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 18123008396847340573 -> 5 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#0a320cad` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#0a320cad: 0.105426 -> 0.159554 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#1fb56dd2` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#1fb56dd2: -1.348541444961018e+36 -> 0.0 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#7f35453e` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#7f35453e: 0 -> 43 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/?Dirtiness` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/?Dirtiness: 0 -> 43 |
| ScriptFlow | flow | FLOW | `/#b1c573d9/#e528edb8[]/Id` |  | 6 |  | /#b1c573d9/#e528edb8[Id=8296e0a4]/Id: -2104041308 (0x8296e0a4) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 4 | 4 | /#b1c573d9/#aabfe8db[Id=941ff956]/Id: -1809843882 (0x941ff956) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 4 | 4 | /#b1c573d9/#aabfe8db[Id=941ff956]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` | 1 | 4 | 4 | /#b1c573d9/#aabfe8db[Id=941ff956]/#7c27f103: 0 |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?ArticleId` |  | 1 |  | /#fd98f03c[?ArticleId=0xb3a43bbc]/?ArticleId: "0xb3a43bbc" |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?postFlags` |  | 1 |  | /#fd98f03c[?ArticleId=0xb3a43bbc]/?postFlags: 0 |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/?PostId` | 2 |  |  | /#480afae2[715]/?PostId: "0x00000000" -> "0x6f4ad702" |
| ScriptSocialMedia | phone / messages | ROAM | `/#58dbe7f0[]/?PostIndex` |  | 2 |  | /#58dbe7f0[?PostIndex=716]/?PostIndex: 716 |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Hash` | 1 |  |  | /#2c453141[1908]/Hash: 0 -> -455534673 (0xe4d917af)  <text "Hey this is Joey from Coastal Auto Care. Cal mentioned your car might "> |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Status` | 1 |  |  | /#2c453141[1908]/Status: 0 -> 4198432 (0x00401020) |
| ScriptTextMessage | phone / messages | FLOW | `/#9f05e695[]/Hash` | 14 |  |  | /#9f05e695[0]/Hash: 34543627 (0x020f180b) -> -335127312 (0xec065cf0) |
| ScriptCellphoneSim | phone / messages | FLOW | `/#30aa3b16[]/#553929af` | 1 |  |  | /#30aa3b16[?SimId=0x87435872]/#553929af: "0x020f180b" -> "0xec065cf0" |
| ScriptCellphoneSim | phone / messages | ROAM | `/#30aa3b16[]/#11b4931e` | 1 |  |  | /#30aa3b16[?SimId=0x87435872]/#11b4931e: 10 -> 26 |
| ScriptContentPersistent | world state | PASS | `/#0924889d[]/Key` |  | 1 |  | /#0924889d[Key=0xfe24ddb4]/Key: "0xfe24ddb4" |
| ScriptContentPersistent | world state | PASS | `/#0924889d[]/Value` |  | 1 |  | /#0924889d[Key=0xfe24ddb4]/Value: 1563717045 (0x5d346db5) |
| ScriptContentPersistent | world state | PASS | `/#7e28a2a9[]/Key` |  | 2 |  | /#7e28a2a9[Key=0x872afa6a]/Key: "0x872afa6a" |
| ScriptContentPersistent | world state | PASS | `/#7e28a2a9[]/Value` |  | 2 |  | /#7e28a2a9[Key=0x872afa6a]/Value: true |
| ScriptCharacterPhysique | player | FLOW | `/#2c2a78ac[]/#84e05b57` | 1 |  |  | /#2c2a78ac[#dc34ebfa=1]/#84e05b57: 1565347321 (0x5d4d4df9) -> 1565347666 (0x5d4d4f52) |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563709499 (0x5d34503b) -> 1563719470 (0x5d34772e) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1565091797 (0x5d4967d5) -> 1565101774 (0x5d498ece) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#168792d9` | 1 |  |  | 0 -> 5 |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563709499 (0x5d34503b) -> 1563719470 (0x5d34772e) |
| ScriptCharacterPhysique | player | ROAM | `/#211db048[]/#84e05b57` |  | 3 | 1 | /#211db048[-0]/#84e05b57: 0 |
| ScriptCharacterPhysique | player | ROAM | `/#211db048[]/#eacdf214` |  | 3 | 1 | /#211db048[-0]/#eacdf214: 0 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$z` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$z: 2.282802 -> 2.282804 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Heading` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Heading: 3.12983 -> 3.129832 |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/Id` | 1 |  |  | /#a432f0fd[Character=0x00000000]/Id: "0x00000000" -> "0xbaebdc60" |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/?TimeLeft` | 1 |  |  | /#a432f0fd[Character=0x00000000]/?TimeLeft: 0 -> 2293649 (0x0022ff91) |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/?IsBlocked` | 1 |  |  | /#a432f0fd[Character=0x00000000]/?IsBlocked: false -> true |
| ScriptTutorials | unlocks | FLOW | `/#f97544d0[]/Id` |  | 1 | 2 | /#f97544d0[Id=0x87be3f7f]/Id: "0x87be3f7f" |
| ScriptTutorials | unlocks | ROAM | `/kdlmlsl[]/Id` |  | 6 |  | /kdlmlsl[Id=0xa1ac2009]/Id: "0xa1ac2009" |
| ScriptAmbientObjective | objective log | ROAM | `/#af556d70[]/#a7840733` | 5 |  |  | /#af556d70[Id=0x0827422f]/#a7840733: 1955 -> 2851 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$x` | 1 |  |  | -2339.148438 -> -2335.490479 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$y` | 1 |  |  | -5535.505371 -> -5534.707031 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$z` | 1 |  |  | 2.282802 -> 3.034777 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563709499 (0x5d34503b) -> 1563719470 (0x5d34772e) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796084454 (0x6b0e12e6) -> 1796141342 (0x6b0ef11e) |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/#ea0ddfb4` |  | 1 |  | /#7ed0c5af[#ea0ddfb4=0x5cb7db5c]/#ea0ddfb4: "0x5cb7db5c" |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/?CompletionType` |  | 1 |  | /#7ed0c5af[#ea0ddfb4=0x5cb7db5c]/?CompletionType: 1 |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/?HashId` |  | 3 | 2 | /#fe1d55ef[?HashId=fd805d22]/?HashId: -41919198 (0xfd805d22) |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/Progress` | 1 | 3 | 2 | /#fe1d55ef[?HashId=fd805d22]/Progress: 0.502977 |
| ScriptTemperament | player | ROAM | `/#e333f7bf/#8dfb2ce6` | 1 |  |  | 1333 -> 2254 |

## Gear Up -> Just a Scratch passed (pass)
completion +d244cb70 (Just a Scratch); 7.7 min of play

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| SimpleVariables | time | ROAM | `/#c8893d05` | 1 |  |  | 14 -> 15 |
| SimpleVariables | time | ROAM | `/#fb8c5018` | 1 |  |  | 31 -> 47 |
| SimpleVariables | time | ROAM | `/#ae65d6cb` | 1 |  |  | 11 -> 27 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620{}/#c5730137` | 87 |  |  | Id=c0000002]/#fc8f2620{?Guids=8395326936396604351}/#c5730137: 7 -> 8 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620{}` |  | 8 |  | InventoryId=c0000002]/#fc8f2620{?Guids=-2928719753527548490}: {#c5730137=6, #be8e255c=2957324893, #12ae4287=786378828, ?Quantities=1} |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620/?EquippedFlags[]` |  | 8 |  | ntories[?InventoryId=c0000002]/#fc8f2620/?EquippedFlags[+11]: false |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#6ebbccb1{}/#28ce0fff` | 1 |  |  | Id=c0000002]/#6ebbccb1{?Guids=8395326936396612137}/#28ce0fff: 2064 -> 2080 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#c500ddf4{}/#c5730137` | 6 |  |  | Id=c0000002]/#c500ddf4{?Guids=6253480954643811751}/#c5730137: 9 -> 10 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/Items[]` | 2 | 20 | 12 | /?Inventories[?InventoryId=c0000002]/Items[-97]: 5 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/?ParentGuids[]` | 19 |  |  | /?Inventories[?InventoryId=c0000002]/?ParentGuids[6]: -5966038591056015862 -> 8395326936396612137 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#fc8f2620{}/?Quantities` | 1 |  |  | =c0000003]/#fc8f2620{?Guids=8395326936396603324}/?Quantities: 8192 -> 5892 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}` |  | 1 |  | ntories[?InventoryId=c0000003]/#767f4a33{#1234eb01=664fe71d}: {?NumClaims=1} |
| PlayerPed | player | ROAM | `/Position/$x` | 1 |  |  | -2335.490479 -> -2893.853516 |
| PlayerPed | player | ROAM | `/Position/$y` | 1 |  |  | -5534.707031 -> -6429.33252 |
| PlayerPed | player | ROAM | `/Position/$z` | 1 |  |  | 3.034777 -> 4.856252 |
| PlayerPed | player | ROAM | `/#0834e1d0` | 1 |  |  | 138.309433 -> 112.47673 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#f4a5b041/$w` |  | 10 |  | /#cb9a5ac1[+0]/#f4a5b041/$w: 0.136072 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#2aa50671` |  | 10 |  | /#cb9a5ac1[+0]/#2aa50671: 1.172084 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#ca6f9daa` |  | 10 |  | /#cb9a5ac1[+0]/#ca6f9daa: 1.0 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/displacement` |  | 10 |  | /#cb9a5ac1[+0]/displacement: 0.0 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#942ad2e8` |  | 10 |  | /#cb9a5ac1[+0]/#942ad2e8: 0.0 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#fca27961` |  | 10 |  | /#cb9a5ac1[+0]/#fca27961: -0.095399 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#0eb31d82` |  | 10 |  | /#cb9a5ac1[+0]/#0eb31d82: 0.995398 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#9567aaed` |  | 10 |  | /#cb9a5ac1[+0]/#9567aaed: -0.009054 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#02f4d220` |  | 10 |  | /#cb9a5ac1[+0]/#02f4d220: -0.02788 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#4e02682e` |  | 10 |  | /#cb9a5ac1[+0]/#4e02682e: -0.011764 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#20418cad` |  | 10 |  | /#cb9a5ac1[+0]/#20418cad: -0.999542 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#989020e4` |  | 10 |  | /#cb9a5ac1[+0]/#989020e4: 0 |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#54dc6dce` |  | 10 |  | /#cb9a5ac1[+0]/#54dc6dce: "0xe9658037" |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#ca4ba271` |  | 10 |  | /#cb9a5ac1[+0]/#ca4ba271: "0x5fca6cff" |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#5d1ec27e` |  | 10 |  | /#cb9a5ac1[+0]/#5d1ec27e: false |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#5d25c290` |  | 10 |  | /#cb9a5ac1[+0]/#5d25c290: false |
| PersChars | world state | PASS | `/#cb9a5ac1[]/#f3041fc4` |  | 10 |  | /#cb9a5ac1[+0]/#f3041fc4: 38 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/#f4a5b041/$x` |  | 10 |  | /#cb9a5ac1[+0]/#f4a5b041/$x: 0.127929 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/#f4a5b041/$y` |  | 10 |  | /#cb9a5ac1[+0]/#f4a5b041/$y: 0.034965 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/#f4a5b041/$z` |  | 10 |  | /#cb9a5ac1[+0]/#f4a5b041/$z: -0.014675 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/rotation` |  | 10 |  | /#cb9a5ac1[+0]/rotation: 126.352242 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/age` |  | 10 |  | /#cb9a5ac1[+0]/age: 48.577026 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/#bdd63bb7` |  | 10 |  | /#cb9a5ac1[+0]/#bdd63bb7: 3752326883 (0xdfa7f6e3) |
| RadioStations | world state | ROAM | `/#b850c717[]/?HistorySpace[]` |  | 48 |  | /#b850c717[1]/?HistorySpace[+0]: 3625334019 (0xd8163503) |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 20 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 3652143543 (0xd9af49b7) -> 2312096146 (0x89cfc992) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.748332 -> 0.31475 |
| RadioStations | world state | ROAM | `/RadioStations[]/#59d49364[]/?HistorySpace[]` |  | 39 |  | fd=f3992334]/#59d49364[#2a02e6b1=2be42a81]/?HistorySpace[+0]: 2312096146 (0x89cfc992) |
| RadioStations | world state | ROAM | `/RadioStations[]/#b04c93ed/?HistorySpace[]` | 130 | 8 | 1 | adioStations[#8df2d2fd=f3992334]/#b04c93ed/?HistorySpace[+0]: 3346517529 (0xc777ce19) |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 6 |  |  | /RadioStations[#8df2d2fd=5869fb39]/#e935988b: 736373377 (0x2be42a81) -> 2493462480 (0x949f37d0) |
| RadioStations | world state | ROAM | `/RadioStations[]/#37d7b549` | 1 |  |  | /RadioStations[#8df2d2fd=6c585bec]/#37d7b549: 236.695297 -> 384.859955 |
| Vehicles | vehicles | ROAM | `[]/crc` | 1 |  |  | [id=210b460c]/crc: 2500222691 (0x95065ee3) -> 3352852660 (0xc7d878b4) |
| Vehicles | vehicles | ROAM | `[]/bytes[]` | 13 | 76 | 2592 | [id=210b460c]/bytes[0]: 238 -> 26 |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/score` | 2 | 3 |  | d]/?savedChallenges[?challengeId=0x552bd329]/#b7440b46/score: 273.803497 -> 282.871674 |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/$type` | 3 |  |  | 6]/?savedChallenges[?challengeId=0xc58c59c7]/#b7440b46/$type: "0x209f39e2"  <name NULL> -> 3423802967 (0xcc131657) |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/#f489d8ba` |  | 3 |  | lenges[?challengeId=0xc58c59c7]/#b7440b46/sourceId/#f489d8ba: "0xa10a1181" |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/?ItemId` |  | 3 |  | allenges[?challengeId=0xc58c59c7]/#b7440b46/sourceId/?ItemId: "0xdd245b9c"  <name vehicle> |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/#24d122e8` |  | 3 |  | lenges[?challengeId=0xc58c59c7]/#b7440b46/sourceId/#24d122e8: "0x5b5eeffe"  <name story000> |
| Persistence | time | ROAM | `/#c8893d05` | 1 |  |  | 14 -> 15 |
| Persistence | time | ROAM | `/#fb8c5018` | 1 |  |  | 31 -> 47 |
| Persistence | time | ROAM | `/#ae65d6cb` | 1 |  |  | 11 -> 27 |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` | 1 | 5 |  | /#09244cb9[#179de28f=18cb589d]/#2777c4ad: true -> false |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  | 5 |  | /#09244cb9[#179de28f=1ba43e01]/#179de28f: 463748609 (0x1ba43e01) |
| ContentTags | unlocks | FLOW | `[]/?TagId` |  | 1 | 1 | [?TagId=0x1ef87d70]/?TagId: "0x1ef87d70" |
| ContentTags | unlocks | FLOW | `[]/#c4a17a2d` |  | 1 | 1 | [?TagId=0x1ef87d70]/#c4a17a2d: 1563720454 (0x5d347b06) |
| ContentTags | unlocks | FLOW | `[]/#75ccd129` |  | 1 | 1 | [?TagId=0x1ef87d70]/#75ccd129: 0 |
| Discovery | world state | FLOW | `/?FlagState[]/?StateFlags` | 1 |  |  | /?FlagState[Name=0xd244cb70]/?StateFlags: 320 -> 448 |
| Discovery | world state | FLOW | `/?DiscoveryOrder[]` |  |  | 1 | /?DiscoveryOrder[-2]: "0xd244cb70"  <text "Just a Scratch"> |
| Discovery | world state | ROAM | `/#713b0597[]/Name` |  |  | 1 | /#713b0597[Name=0x48d6f312]/Name: "0x48d6f312" |
| Discovery | world state | ROAM | `/#713b0597[]/Hash` |  |  | 1 | /#713b0597[Name=0x48d6f312]/Hash: 1565518569 (0x5d4feae9) |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$bits` |  |  | 1 | /#713b0597[Name=0x48d6f312]/Discovered/$bits: 6 |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$content` |  |  | 1 | /#713b0597[Name=0x48d6f312]/Discovered/$content: "int_array" |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$data[]` |  |  | 1 | /#713b0597[Name=0x48d6f312]/Discovered/$data[0]: "0x0000003E" |
| WorldEvents_2 | world state | FLOW | `/#948aee30[]` | 2 |  | 2 | /#948aee30[37]: 11754949410137901663 -> 2370596914613451342 |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 4 |  |  | /?CooldownGroups{Names=1a704378}/#3fe7456c: 6977237 (0x006a76d5) -> 6512400 (0x00635f10) |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}` |  | 1 | 3 | /?CooldownGroups{Names=b2f598b6}: {#3fe7456c=77237} |
| WorldEvents_2 | world state | ROAM | `/#4eaa5ba8{}` |  | 91 | 43 | 4eaa5ba8{#126c38b0=49c054ef,#3fe7456c=0001e37f,Categories=0}: {#2db5fcdb=0} |
| PlayerCharacter | player | PASS | `/relationship` | 1 |  |  | 80 -> 69 |
| PlayerCharacter | player | PASS | `/?relationshipJason` | 1 |  |  | 0 -> 1 |
| PlayerCharacter | player | FLOW | `/?attributeSet[]/attributes[]` | 2 |  |  | /?attributeSet[Name=0x257e5bac]/attributes[17]: 0 -> 1 |
| InGameMedia | phone / messages | FLOW | `[]/#b6929ed2` | 2 |  |  | [#0c43340f=0xea84802d]/#b6929ed2: 35929035 (0x02243bcb) -> 35464198 (0x021d2406) |
| NonInteractiveEvents | world state | ROAM | `/?InstanceCooldowns[]/$value` | 2 |  |  | /?InstanceCooldowns[$key=10f05dba]/$value: 12867958 (0x00c45976) -> 12403121 (0x00bd41b1) |
| NonInteractiveEvents | world state | ROAM | `/#c82b5cf9[]/$value` | 1 |  |  | /#c82b5cf9[$key=9132277961591328464]/$value: 16047863 (0x00f4def7) -> 15583026 (0x00edc732) |
| Stats_2 | stats | PASS | `#40ee3695/#151386ec` | 2 |  |  | /#40ee3695/#151386ec.#00000000@#25350e5c: 7 -> 8 |
| Stats_2 | stats | PASS | `#40ee3695/#5ebb4b3c` | 3 |  |  | /#40ee3695/#5ebb4b3c.#00000000@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/#74c692bb` | 2 |  |  | /#40ee3695/#74c692bb.#00000000@#25350e5c: 4 -> 6 |
| Stats_2 | stats | PASS | `#40ee3695/#875b5e28` | 1 |  |  | /#40ee3695/#875b5e28.#5c8bc9a8@story000: 0 -> 4206196199 (0xfab575e7)  <text "Coastal Auto Care"> |
| Stats_2 | stats | PASS | `#40ee3695/#a10a1181` | 1 |  |  | /#40ee3695/#a10a1181.#1ae1f4f1@story000: 0 -> 4 |
| Stats_2 | stats | PASS | `#40ee3695/#b6cff7dd` | 1 |  |  | /#40ee3695/#b6cff7dd.#69697274@story000: 1 -> 5 |
| Stats_2 | stats | PASS | `#40ee3695/#baf4b822` | 1 |  |  | /#40ee3695/#baf4b822.#5c8bc9a8@story000: 0 -> 4 |
| Stats_2 | stats | PASS | `#40ee3695/#c278b779` | 2 |  |  | /#40ee3695/#c278b779.#00000000@#25350e5c: 7 -> 8 |
| Stats_2 | stats | PASS | `#40ee3695/#d283bea7` | 1 |  |  | /#40ee3695/#d283bea7.#fab575e7@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/hits` | 1 |  |  | /#40ee3695/hits.#00000000@story000: 8 -> 9 |
| Stats_2 | stats | PASS | `#456ae73c/#88b7a27f` | 1 |  |  | /#456ae73c/#88b7a27f.#00000000@#349c946f: 0 -> 1 |
| Stats_2 | stats | PASS | `#97232209/#25bbb486` | 1 |  |  | /#97232209/#25bbb486.#1ae1f4f1@story000: 0 -> 2300 |
| Stats_2 | stats | PASS | `#97232209/#2f267fd9` | 1 |  |  | /#97232209/#2f267fd9.#5c8bc9a8@story000: 0 -> 2300 |
| Stats_2 | stats | PASS | `#97232209/#42cf676b` | 2 |  |  | /#97232209/#42cf676b.#00000000@#25350e5c: 108542 (0x0001a7fe) -> 108609 (0x0001a841) |
| Stats_2 | stats | PASS | `#97232209/#6c7628d0` | 1 |  |  | /#97232209/#6c7628d0.#00000000@#349c946f: 0 -> 86094 (0x0001504e) |
| Stats_2 | stats | PASS | `#97232209/#d5a6fb7a` | 1 |  |  | /#97232209/#d5a6fb7a.#5c8bc9a8@story000: 0 -> 2300 |
| Stats_2 | stats | PASS | `#97232209/#f5f071e8` | 4 |  |  | /#97232209/#f5f071e8.#09235861@#25350e5c: 0 -> 2300 |
| Stats_2 | stats | PASS | `?FloatData/#1f53c8ef` | 1 |  |  | /?FloatData/#1f53c8ef.#00000000@story000: 31.690567 -> 65.206741 |
| Stats_2 | stats | PASS | `?FloatData/#31c0cec0` | 1 |  |  | /?FloatData/#31c0cec0.#69697274@story000: 9.174739 -> 1677.575806 |
| Stats_2 | stats | PASS | `?FloatData/#48757301` | 1 |  |  | /?FloatData/#48757301.#00000000@story000: 481.807068 -> 508.611816 |
| Stats_2 | stats | PASS | `?FloatData/#aca35019` | 2 |  |  | /?FloatData/#aca35019.#00000000@#25350e5c: 58.333332 -> 66.666664 |
| Stats_2 | stats | PASS | `?IntData/#151386ec` | 1 |  |  | /?IntData/#151386ec.#4b7a3f97@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#2c89e9c5` | 4 |  |  | /?IntData/#2c89e9c5.#00775f17@#25350e5c: 2 -> 3 |
| Stats_2 | stats | PASS | `?IntData/#702d5a0c` | 1 |  |  | /?IntData/#702d5a0c.#00000000@story000: 1555553116 (0x5cb7db5c) -> -767243408 (0xd244cb70)  <text "Just a Scratch"> |
| Stats_2 | stats | PASS | `?IntData/#a10a1181` | 1 |  |  | /?IntData/#a10a1181.vehicle@story000: 0 -> 4 |
| Stats_2 | stats | PASS | `?IntData/#c278b779` | 1 |  |  | /?IntData/#c278b779.#4b7a3f97@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#f26b06ba` | 1 |  |  | /?IntData/#f26b06ba.#00000000@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/hits` | 1 |  |  | /?IntData/hits.#4b7a3f97@story000: 0 -> 1 |
| Stats_2 | stats | FLOW | `?FloatData/#d3526971` | 2 |  |  | /?FloatData/#d3526971.#00000000@story000: 4.096508 -> 4.591508 |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 6 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 2733660 (0x0029b65c) -> 3198364 (0x0030cd9c) |
| Stats_2 | stats | ROAM | `#97232209/#2b48c234` | 1 |  |  | /#97232209/#2b48c234.#1ae1f4f1@story000: 1796140869 (0x6b0eef45) -> 1796141603 (0x6b0ef223) |
| Stats_2 | stats | ROAM | `#97232209/#6cd9e9f2` | 1 |  |  | /#97232209/#6cd9e9f2.#00000000@#25350e5c: 8192 -> 5892 |
| Stats_2 | stats | ROAM | `#97232209/#86022ec8` | 1 |  |  | /#97232209/#86022ec8.#1ae1f4f1@#25350e5c: 180602 (0x0002c17a) -> 270624 (0x00042120) |
| Stats_2 | stats | ROAM | `#97232209/#89ed7597` | 1 |  |  | /#97232209/#89ed7597.#1ae1f4f1@story000: 191981 (0x0002eded) -> 287340 (0x0004626c) |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#25350e5c: 98564 (0x00018104) -> 103139 (0x000192e3) |
| Stats_2 | stats | ROAM | `#97232209/#b1779a3c` | 2 |  |  | /#97232209/#b1779a3c.#362c337e@story000: 2250510 (0x0022570e) -> 2715214 (0x00296e4e) |
| Stats_2 | stats | ROAM | `#97232209/#bb210f95` | 1 |  |  | /#97232209/#bb210f95.#1ae1f4f1@story000: 180602 (0x0002c17a) -> 270624 (0x00042120) |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 2733660 (0x0029b65c) -> 3198364 (0x0030cd9c) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 2976102 (0x002d6966) -> 3440806 (0x003480a6) |
| Stats_2 | stats | ROAM | `#97232209/#e0555cdd` | 1 |  |  | /#97232209/#e0555cdd.#69697274@story000: 190962 (0x0002e9f2) -> 280849 (0x00044911) |
| Stats_2 | stats | ROAM | `#97232209/#fac57990` | 1 |  |  | /#97232209/#fac57990.#00000000@#25350e5c: 28192 -> 25892 |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 2 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 2620964 (0x0027fe24) -> 3085668 (0x002f1564) |
| Stats_2 | stats | ROAM | `#97232209/time` | 10 |  |  | /#97232209/time.#68ab84b5@#25350e5c: 58961 -> 61147 |
| Stats_2 | stats | ROAM | `?FloatData/#095d24e4` | 1 |  |  | /?FloatData/#095d24e4.#1ae1f4f1@story000: 3416.905029 -> 5329.245117 |
| Stats_2 | stats | ROAM | `?FloatData/#1bddb906` | 1 |  |  | /?FloatData/#1bddb906.#00000000@story000: 40.229561 -> 42.576862 |
| Stats_2 | stats | ROAM | `?FloatData/#2315af12` | 2 |  |  | /?FloatData/#2315af12.#69697274@#25350e5c: 3416.905029 -> 5329.245117 |
| Stats_2 | stats | ROAM | `?FloatData/dist` | 14 |  |  | /?FloatData/dist.#1ae1f4f1@story000: 3416.905029 -> 5329.245117 |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 53 -> 65 |
| Stats_2 | stats | ROAM | `?IntData/#8f831c79` | 8 |  |  | /?IntData/#8f831c79.#68ab84b5@#25350e5c: 14 -> 15 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 5 -> 17871663298559403796 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#0a320cad` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#0a320cad: 0.159554 -> 0.0 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#7f35453e` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#7f35453e: 43 -> 199 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/?Dirtiness` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/?Dirtiness: 43 -> 199 |
| ScriptFlow | flow | FLOW | `/#b1c573d9/#e528edb8[]/Id` |  | 9 |  | /#b1c573d9/#e528edb8[Id=91af3f93]/Id: -1850785901 (0x91af3f93) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 2 | 6 | /#b1c573d9/#aabfe8db[Id=91af3f93]/Id: -1850785901 (0x91af3f93) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 2 | 6 | /#b1c573d9/#aabfe8db[Id=91af3f93]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` |  | 2 | 6 | /#b1c573d9/#aabfe8db[Id=91af3f93]/#7c27f103: 0 |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/?PostId` | 1 |  |  | /#480afae2[1484]/?PostId: "0x00000000" -> "0x1df4eda6" |
| ScriptSocialMedia | phone / messages | ROAM | `/#58dbe7f0[]/?PostIndex` |  | 1 |  | /#58dbe7f0[?PostIndex=1485]/?PostIndex: 1485 |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Hash` | 2 |  |  | /#2c453141[1616]/Hash: 0 -> 1127026103 (0x432d0db7)  <text "Hey Jason. You good? I saw those assholes come at you outside the stor"> |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Status` | 3 |  |  | /#2c453141[1616]/Status: 0 -> 4202562 (0x00402042) |
| ScriptTextMessage | phone / messages | FLOW | `/#9f05e695[]/Hash` | 13 |  |  | /#9f05e695[0]/Hash: -335127312 (0xec065cf0) -> -1064581974 (0xc08bc4aa) |
| ScriptCellphoneSim | phone / messages | FLOW | `/#30aa3b16[]/#553929af` | 1 |  |  | /#30aa3b16[?SimId=0x87435872]/#553929af: "0xec065cf0" -> "0xc08bc4aa" |
| ScriptContentPersistent | world state | PASS | `/#0924889d[]/Key` |  | 1 |  | /#0924889d[Key=0x8568687f]/Key: "0x8568687f" |
| ScriptContentPersistent | world state | PASS | `/#0924889d[]/Value` |  | 1 |  | /#0924889d[Key=0x8568687f]/Value: 1563723989 (0x5d3488d5) |
| ScriptContentPersistent | world state | PASS | `/#7e28a2a9[]/Key` |  | 2 |  | /#7e28a2a9[Key=0x81400c19]/Key: "0x81400c19" |
| ScriptContentPersistent | world state | PASS | `/#7e28a2a9[]/Value` |  | 2 |  | /#7e28a2a9[Key=0x81400c19]/Value: true |
| ScriptShops | inventory / money | FLOW | `/#1f2ee471[]/?ShopId` | 1 |  |  | /#1f2ee471[0]/?ShopId: "0xfab575e7"  <text "Coastal Auto Care"> -> "0x00000000" |
| ScriptShops | inventory / money | FLOW | `/#1f2ee471[]/#c2e5dc0d` | 1 |  |  | /#1f2ee471[0]/#c2e5dc0d: "0x9e3613e8" -> "0x00000000" |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563719470 (0x5d34772e) -> 1563724047 (0x5d34890f) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1565101774 (0x5d498ece) -> 1565106349 (0x5d49a0ad) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563719470 (0x5d34772e) -> 1563724047 (0x5d34890f) |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$x` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$x: -2339.148438 -> -2894.226074 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$y` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$y: -5535.505371 -> -6429.309082 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$z` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$z: 2.282804 -> 4.748964 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Heading` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Heading: 3.129832 -> 3.136085 |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/?TimeLeft` | 1 |  |  | /#a432f0fd[Id=0xbaebdc60]/?TimeLeft: 2293649 (0x0022ff91) -> 1828546 (0x001be6c2) |
| ScriptTutorials | unlocks | FLOW | `/#f97544d0[]/Id` |  |  | 1 | /#f97544d0[Id=0xa2592e4d]/Id: "0xa2592e4d" |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$x` | 1 |  |  | -2335.490479 -> -2894.226074 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$y` | 1 |  |  | -5534.707031 -> -6429.309082 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$z` | 1 |  |  | 3.034777 -> 4.748964 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563719470 (0x5d34772e) -> 1563724047 (0x5d34890f) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796141342 (0x6b0ef11e) -> 1796141873 (0x6b0ef331) |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/#ea0ddfb4` |  | 1 |  | /#7ed0c5af[#ea0ddfb4=0xd244cb70]/#ea0ddfb4: "0xd244cb70"  <text "Just a Scratch"> |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/?CompletionType` |  | 1 |  | /#7ed0c5af[#ea0ddfb4=0xd244cb70]/?CompletionType: 1 |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/Progress` | 3 | 1 | 1 | /#fe1d55ef[?HashId=e907aedf]/Progress: 0.63777 -> 0.882101 |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/?HashId` |  | 1 | 1 | /#fe1d55ef[?HashId=a7517504]/?HashId: -1487833852 (0xa7517504) |
| ScriptTemperament | player | ROAM | `/#e333f7bf/#8dfb2ce6` | 1 |  |  | 2254 -> 2718 |

## Just a Scratch -> Lab Fees passed (pass)
completion +2d7d2164 (com_kbos_shop, Lab Fees); 27.6 min of play

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| SimpleVariables | time | ROAM | `/#c8893d05` | 1 |  |  | 15 -> 0 |
| SimpleVariables | time | ROAM | `/#fb8c5018` | 1 |  |  | 47 -> 49 |
| SimpleVariables | time | ROAM | `/#ae65d6cb` | 1 |  |  | 27 -> 45 |
| SimpleVariables | time | ROAM | `/#dbcb068b` | 1 |  |  | 21 -> 22 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620{}/#c5730137` | 4 |  |  | Id=c0000002]/#fc8f2620{?Guids=6253480954643811615}/#c5730137: 44 -> 42 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620{}` |  | 1 |  | InventoryId=c0000002]/#fc8f2620{?Guids=-6268832814324797296}: {#c5730137=56, #be8e255c=340211563  <text "Handbag">, #12ae4287=13130692, ?Quantities=4} |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/#fc8f2620/?EquippedFlags[]` |  | 1 |  | tories[?InventoryId=c0000002]/#fc8f2620/?EquippedFlags[+146]: false |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/Items[]` |  | 1 |  | /?Inventories[?InventoryId=c0000002]/Items[+168]: 2337 |
| Inventory_2 | inventory / money | PASS | `/?Inventories[]/?ParentGuids[]` | 2 | 2 | 1 | /?Inventories[?InventoryId=c0000002]/?ParentGuids[42]: 6253480954643811656 -> 6253480954643811614 |
| Inventory_2 | inventory / money | FLOW | `/?Inventories[]/#9098d12e/?EquippedFlags[]` | 1 |  |  | entories[?InventoryId=c0000003]/#9098d12e/?EquippedFlags[50]: true -> false |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}/?NumClaims` | 12 |  |  | ventoryId=c0000002]/#767f4a33{#1234eb01=9a14ea5d}/?NumClaims: 8 -> 10 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#fc8f2620{}/?Quantities` | 2 |  |  | =c0000003]/#fc8f2620{?Guids=8395326936396603324}/?Quantities: 5892 -> 5919 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}` |  | 3 |  | ntories[?InventoryId=c0000003]/#767f4a33{#1234eb01=273d6e6f}: {?NumClaims=1} |
| UnlockInfo_2_1 | unlocks | FLOW | `{}/#d681b464` | 1 |  |  | {#c17a88eb=a91daa7f}/#d681b464: 0 -> 6 |
| PlayerPed | player | ROAM | `/Position/$x` | 1 |  |  | -2893.853516 -> -2357.015381 |
| PlayerPed | player | ROAM | `/Position/$y` | 1 |  |  | -6429.33252 -> -5518.101562 |
| PlayerPed | player | ROAM | `/Position/$z` | 1 |  |  | 4.856252 -> 5.97972 |
| PlayerPed | player | ROAM | `/#0834e1d0` | 1 |  |  | 112.47673 -> 170.0 |
| RadioStations | world state | ROAM | `/#1d8112f1[]` | 1 |  |  | /#1d8112f1[85]: 0 -> 1 |
| RadioStations | world state | ROAM | `/#b850c717[]/?HistorySpace[]` |  | 72 |  | /#b850c717[1]/?HistorySpace[+0]: 4066741603 (0xf2658d63) |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 20 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 2312096146 (0x89cfc992) -> 687276165 (0x28f70085) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.31475 -> 0.914656 |
| RadioStations | world state | ROAM | `/RadioStations[]/#59d49364[]/?HistorySpace[]` |  | 57 | 9 | fd=f3992334]/#59d49364[#2a02e6b1=68dcf72c]/?HistorySpace[+0]: 3285807907 (0xc3d97323) |
| RadioStations | world state | ROAM | `/RadioStations[]/#b04c93ed/?HistorySpace[]` | 150 | 11 | 2 | RadioStations[#8df2d2fd=f3992334]/#b04c93ed/?HistorySpace[0]: 3346517529 (0xc777ce19) -> 3923615307 (0xe9dd9e4b) |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 6 |  |  | /RadioStations[#8df2d2fd=5869fb39]/#e935988b: 2493462480 (0x949f37d0) -> 736373377 (0x2be42a81) |
| Vehicles | vehicles | ROAM | `[]/crc` | 1 |  |  | [id=210b460c]/crc: 3352852660 (0xc7d878b4) -> 1586386464 (0x5e8e5620) |
| Vehicles | vehicles | ROAM | `[]/bytes[]` | 12 | 21 | 17 | [id=210b460c]/bytes[0]: 26 -> 30 |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/score` | 3 | 1 |  | 2]/?savedChallenges[?challengeId=0xe37df98c]/#b7440b46/score: 1 -> 2 |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/$type` | 1 |  |  | d]/?savedChallenges[?challengeId=0x6af5279b]/#b7440b46/$type: "0x209f39e2"  <name NULL> -> 3423802967 (0xcc131657) |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/#f489d8ba` |  | 1 |  | lenges[?challengeId=0x6af5279b]/#b7440b46/sourceId/#f489d8ba: "0x2ca26a52" |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/?ItemId` |  | 1 |  | allenges[?challengeId=0x6af5279b]/#b7440b46/sourceId/?ItemId: "0x69697274" |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/#24d122e8` |  | 1 |  | lenges[?challengeId=0x6af5279b]/#b7440b46/sourceId/#24d122e8: "0x5b5eeffe"  <name story000> |
| Persistence | time | ROAM | `/#c8893d05` | 1 |  |  | 15 -> 0 |
| Persistence | time | ROAM | `/#fb8c5018` | 1 |  |  | 47 -> 49 |
| Persistence | time | ROAM | `/#ae65d6cb` | 1 |  |  | 27 -> 45 |
| Persistence | time | ROAM | `/#dbcb068b` | 1 |  |  | 21 -> 22 |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  | 2 | 8 | /#09244cb9[#179de28f=18cb589d]/#179de28f: 415979677 (0x18cb589d) |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` |  | 2 | 8 | /#09244cb9[#179de28f=18cb589d]/#2777c4ad: false |
| OpportunityDataStorage | unlocks | FLOW | `[]/$key` |  | 1 |  | [$key=0x2defbb0e]/$key: "0x2defbb0e" |
| OpportunityDataStorage | unlocks | FLOW | `[]/flags` |  | 1 |  | [$key=0x2defbb0e]/flags: 1 |
| OpportunityDataStorage | unlocks | FLOW | `[]/owner` |  | 1 |  | [$key=0x2defbb0e]/owner: 1 |
| ContentTags | unlocks | FLOW | `[]/?TagId` |  | 4 | 1 | [?TagId=0x0c6c428e]/?TagId: "0x0c6c428e" |
| ContentTags | unlocks | FLOW | `[]/#c4a17a2d` | 1 | 4 | 1 | [?TagId=0x0c6c428e]/#c4a17a2d: 0 |
| ContentTags | unlocks | FLOW | `[]/#75ccd129` |  | 4 | 1 | [?TagId=0x0c6c428e]/#75ccd129: 0 |
| Discovery | world state | FLOW | `/?FlagState[]/?StateFlags` | 1 | 1 |  | /?FlagState[Name=0x2d7d2164]/?StateFlags: 320 -> 448 |
| Discovery | world state | FLOW | `/?FlagState[]/Name` |  | 1 |  | /?FlagState[Name=0xc8513199]/Name: "0xc8513199"  <text "Pipework"> |
| Discovery | world state | FLOW | `/?DiscoveryOrder[]` | 1 |  |  | /?DiscoveryOrder[1]: "0x2d7d2164"  <mission com_kbos_shop "Lab Fees"> -> "0xc8513199"  <text "Pipework"> |
| Discovery | world state | ROAM | `/Discovered[]` |  | 2 |  | /Discovered[+5]: "0xc8513199"  <text "Pipework"> |
| Discovery | world state | ROAM | `/#713b0597[]/Name` |  | 1 |  | /#713b0597[Name=0x48d6f312]/Name: "0x48d6f312" |
| Discovery | world state | ROAM | `/#713b0597[]/Hash` |  | 1 |  | /#713b0597[Name=0x48d6f312]/Hash: 1565518569 (0x5d4feae9) |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$bits` |  | 1 |  | /#713b0597[Name=0x48d6f312]/Discovered/$bits: 6 |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$content` |  | 1 |  | /#713b0597[Name=0x48d6f312]/Discovered/$content: "int_array" |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$data[]` |  | 1 |  | /#713b0597[Name=0x48d6f312]/Discovered/$data[0]: "0x0000003E" |
| WorldEvents_2 | world state | FLOW | `/#4355c489{}/#144f6d73` | 1 |  |  | /#4355c489{#126c38b0=21330593}/#144f6d73: 1 -> 2 |
| WorldEvents_2 | world state | FLOW | `/#948aee30[]` |  | 278 | 81 | /#948aee30[-0]: 6498395088195659838 |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 2 |  |  | /?CooldownGroups{Names=1a704378}/#3fe7456c: 6512400 (0x00635f10) -> 4849624 (0x0049ffd8) |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}` |  |  | 3 | /?CooldownGroups{Names=5f5f6525}: {#3fe7456c=1112400} |
| WorldEvents_2 | world state | ROAM | `/#4eaa5ba8{}` |  | 22 | 91 | /#4eaa5ba8{#126c38b0=82280af1,#3fe7456c=19288,Categories=2}: {#2db5fcdb=0} |
| WorldEvents_2 | world state | ROAM | `/#4355c489{}` |  | 4 |  | /#4355c489{#126c38b0=65c9c077}: {#781a1d67=0, #da3b659a=0, #144f6d73=1} |
| PlayerCharacter | player | PASS | `/?attributeSet[]/#177caa16` | 1 |  |  | /?attributeSet[Name=0x257e5bac]/#177caa16: -20.5 -> -25.5 |
| PlayerCharacter | player | FLOW | `/?attributeSet[]/attributes[]` | 3 |  |  | /?attributeSet[Name=0x2fe5af54]/attributes[17]: 9 -> 0 |
| InGameMedia | phone / messages | FLOW | `[]/#b6929ed2` | 2 |  |  | [#0c43340f=0xea84802d]/#b6929ed2: 35464198 (0x021d2406) -> 33801422 (0x0203c4ce) |
| NonInteractiveEvents | world state | PASS | `/#c82b5cf9[]/$key` |  | 1 |  | /#c82b5cf9[$key=1703792129786431123]/$key: 1703792129786431123 |
| NonInteractiveEvents | world state | FLOW | `/?InstanceCooldowns[]/$key` |  | 4 |  | /?InstanceCooldowns[$key=169b2b76]/$key: 379267958 (0x169b2b76) |
| NonInteractiveEvents | world state | ROAM | `/?InstanceCooldowns[]/$value` | 2 | 4 |  | /?InstanceCooldowns[$key=10f05dba]/$value: 12403121 (0x00bd41b1) -> 10740345 (0x00a3e279) |
| NonInteractiveEvents | world state | ROAM | `/#c82b5cf9[]/$value` | 1 | 1 |  | /#c82b5cf9[$key=9132277961591328464]/$value: 15583026 (0x00edc732) -> 13920250 (0x00d467fa) |
| Robbery | world state | PASS | `/History/#205b6247[]/$key` |  | 1 |  | /History/#205b6247[$key=7b762a37]/$key: 2071341623 (0x7b762a37) |
| Robbery | world state | PASS | `/History/#205b6247[]/#a3ae1222[]` |  | 1 |  | /History/#205b6247[$key=7b762a37]/#a3ae1222[0]: 120274932 (0x072b3ff4) |
| Robbery | world state | PASS | `/History/#205b6247[]/#52f97399` |  | 1 |  | /History/#205b6247[$key=7b762a37]/#52f97399: 1563727818 (0x5d3497ca) |
| Robbery | world state | PASS | `/History/#205b6247[]/#d05327ee[]/#3dbcf2f4` |  | 1 |  | /History/#205b6247[$key=7b762a37]/#d05327ee[0]/#3dbcf2f4: 1 |
| Robbery | world state | PASS | `/History/#205b6247[]/#d05327ee[]/State` |  | 1 |  | /History/#205b6247[$key=7b762a37]/#d05327ee[0]/State: 3 |
| Robbery | world state | PASS | `/History/#205b6247[]/#d05327ee[]/#986a0c3f` |  | 1 |  | /History/#205b6247[$key=7b762a37]/#d05327ee[0]/#986a0c3f: false |
| Robbery | world state | PASS | `/History/#205b6247[]/#cf0f8527[]/#3dbcf2f4` |  | 1 |  | /History/#205b6247[$key=7b762a37]/#cf0f8527[0]/#3dbcf2f4: 0 |
| Robbery | world state | PASS | `/History/#205b6247[]/#cf0f8527[]/State` |  | 1 |  | /History/#205b6247[$key=7b762a37]/#cf0f8527[0]/State: 1 |
| Robbery | world state | PASS | `/History/#205b6247[]/#28e017d8` |  | 1 |  | /History/#205b6247[$key=7b762a37]/#28e017d8: 0 |
| Robbery | world state | PASS | `/History/#205b6247[]/#874f575a` |  | 1 |  | /History/#205b6247[$key=7b762a37]/#874f575a: 0 |
| Robbery | world state | PASS | `/History/#205b6247[]/#2f3d7ea9` |  | 1 |  | /History/#205b6247[$key=7b762a37]/#2f3d7ea9: 0 |
| Robbery | world state | PASS | `/History/?LocationRecords[]/$key` |  | 1 |  | /History/?LocationRecords[$key=7b762a37]/$key: 2071341623 (0x7b762a37) |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#018b370f` |  | 1 |  | /History/?LocationRecords[$key=7b762a37]/#018b370f: 0 |
| Robbery | world state | PASS | `/History/?LocationRecords[]/Position/$x` |  | 1 |  | /History/?LocationRecords[$key=7b762a37]/Position/$x: -2953.502197 |
| Robbery | world state | PASS | `/History/?LocationRecords[]/Position/$y` |  | 1 |  | /History/?LocationRecords[$key=7b762a37]/Position/$y: -6370.469238 |
| Robbery | world state | PASS | `/History/?LocationRecords[]/Position/$z` |  | 1 |  | /History/?LocationRecords[$key=7b762a37]/Position/$z: 3.651193 |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#fb87ee78` |  | 1 |  | /History/?LocationRecords[$key=7b762a37]/#fb87ee78: "0x58719540" |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#b66a6d72` |  | 1 |  | /History/?LocationRecords[$key=7b762a37]/#b66a6d72: "0xb75b9928" |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#5f642e1b` |  | 1 |  | /History/?LocationRecords[$key=7b762a37]/#5f642e1b: "0x00000000" |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#b90290fe[]/#52f97399` |  | 1 |  | story/?LocationRecords[$key=7b762a37]/#b90290fe[0]/#52f97399: 1563727818 (0x5d3497ca) |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#b90290fe[]/#d7a98cee` |  | 1 |  | story/?LocationRecords[$key=7b762a37]/#b90290fe[0]/#d7a98cee: 2 |
| Robbery | world state | PASS | `/History/?LocationRecords[]/#b90290fe[]/#4803c017[]` |  | 1 |  | ry/?LocationRecords[$key=7b762a37]/#b90290fe[0]/#4803c017[0]: "0x00000061" |
| Robbery | world state | PASS | `/#68a2234a/?Knowledge[]/$key` |  | 1 |  | /#68a2234a/?Knowledge[$key=0x0cc48d99]/$key: "0x0cc48d99" |
| Robbery | world state | PASS | `/#68a2234a/?Knowledge[]/#2465df74[]/Type` |  | 2 |  | /#68a2234a/?Knowledge[$key=0x0cc48d99]/#2465df74[0]/Type: 1 |
| Robbery | world state | PASS | `/#68a2234a/?Knowledge[]/#2465df74[]/Data` |  | 2 |  | /#68a2234a/?Knowledge[$key=0x0cc48d99]/#2465df74[0]/Data: 120274932 (0x072b3ff4) |
| Stats_2 | stats | PASS | `#40ee3695/#0213173c` | 2 |  |  | /#40ee3695/#0213173c.ammo@#25350e5c: 12 -> 15 |
| Stats_2 | stats | PASS | `#40ee3695/#077da106` | 1 |  |  | /#40ee3695/#077da106.#00000000@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/#151386ec` | 2 |  |  | /#40ee3695/#151386ec.#00000000@#25350e5c: 8 -> 10 |
| Stats_2 | stats | PASS | `#40ee3695/#17ae107f` | 2 |  |  | /#40ee3695/#17ae107f.#0a88d5d4@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/#1b53d367` | 2 |  |  | /#40ee3695/#1b53d367.#00000000@#25350e5c: 1 -> 2 |
| Stats_2 | stats | PASS | `#40ee3695/#25515669` | 2 |  |  | /#40ee3695/#25515669.#00000000@#25350e5c: 6 -> 9 |
| Stats_2 | stats | PASS | `#40ee3695/#3e766b34` | 1 |  |  | /#40ee3695/#3e766b34.#00000000@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/#6d8621f6` | 2 |  |  | /#40ee3695/#6d8621f6.#00000000@#25350e5c: 6 -> 12 |
| Stats_2 | stats | PASS | `#40ee3695/#7023075a` | 1 |  |  | /#40ee3695/#7023075a.#00000000@story000: 4 -> 7 |
| Stats_2 | stats | PASS | `#40ee3695/#70e5cd16` | 2 |  |  | /#40ee3695/#70e5cd16.weapon@#25350e5c: 3867534127 (0xe685e32f) -> 908866430 (0x362c337e) |
| Stats_2 | stats | PASS | `#40ee3695/#74c692bb` | 2 |  |  | /#40ee3695/#74c692bb.#00000000@#25350e5c: 6 -> 12 |
| Stats_2 | stats | PASS | `#40ee3695/#875b5e28` | 3 |  |  | /#40ee3695/#875b5e28.bar@story000: 0 -> 1893429489 (0x70db70f1)  <text "The Wonder Whale Picnic Area"> |
| Stats_2 | stats | PASS | `#40ee3695/#b6cff7dd` | 1 |  |  | /#40ee3695/#b6cff7dd.#69697274@story000: 5 -> 10 |
| Stats_2 | stats | PASS | `#40ee3695/#c278b779` | 2 |  |  | /#40ee3695/#c278b779.#00000000@#25350e5c: 8 -> 10 |
| Stats_2 | stats | PASS | `#40ee3695/#cc1794f6` | 3 |  |  | /#40ee3695/#cc1794f6.#8b00064c@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/#d283bea7` | 1 |  |  | /#40ee3695/#d283bea7.#70db70f1@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/#eff35cf2` | 2 |  |  | /#40ee3695/#eff35cf2.#00000000@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `#40ee3695/hits` | 1 |  |  | /#40ee3695/hits.#00000000@story000: 9 -> 14 |
| Stats_2 | stats | PASS | `#40ee3695/robbed` | 2 |  |  | /#40ee3695/robbed.#61cf93d6@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `#456ae73c/#03708456` | 1 |  |  | /#456ae73c/#03708456.#00000000@story000: 3 -> 4 |
| Stats_2 | stats | PASS | `#456ae73c/#88b7a27f` | 1 |  |  | /#456ae73c/#88b7a27f.#00000000@#2d7d2164: 0 -> 1 |
| Stats_2 | stats | PASS | `#97232209/#2bacc26b` | 2 |  |  | /#97232209/#2bacc26b.#362c337e@#25350e5c: 0 -> 33720 |
| Stats_2 | stats | PASS | `#97232209/#42cf676b` | 2 |  |  | /#97232209/#42cf676b.#00000000@#25350e5c: 108609 (0x0001a841) -> 114609 (0x0001bfb1) |
| Stats_2 | stats | PASS | `#97232209/#4771a1ee` | 4 |  |  | /#97232209/#4771a1ee.#d52465d7@#25350e5c: 53800 -> 81221 (0x00013d45) |
| Stats_2 | stats | PASS | `#97232209/#66d53921` | 1 |  |  | /#97232209/#66d53921.#00000000@story000: 0 -> 27154 |
| Stats_2 | stats | PASS | `#97232209/#699a156c` | 2 |  |  | /#97232209/#699a156c.weapon@#25350e5c: 29051 -> 33720 |
| Stats_2 | stats | PASS | `#97232209/#6c7628d0` | 1 |  |  | /#97232209/#6c7628d0.#00000000@#2d7d2164: 0 -> 233338 (0x00038f7a) |
| Stats_2 | stats | PASS | `#97232209/#92ddc340` | 2 |  |  | /#97232209/#92ddc340.#00000000@#25350e5c: 12503 -> 18299 |
| Stats_2 | stats | PASS | `#97232209/#d5188146` | 4 |  |  | /#97232209/#d5188146.#00000000@#25350e5c: 20 -> 47 |
| Stats_2 | stats | PASS | `?BoolData/acquired` | 1 |  |  | /?BoolData/acquired.#0a88d5d4@story000: false -> true |
| Stats_2 | stats | PASS | `?FloatData/#1f53c8ef` | 1 |  |  | /?FloatData/#1f53c8ef.#00000000@story000: 65.206741 -> 358.620789 |
| Stats_2 | stats | PASS | `?FloatData/#31c0cec0` | 1 |  |  | /?FloatData/#31c0cec0.#69697274@story000: 1677.575806 -> 2252.824219 |
| Stats_2 | stats | PASS | `?FloatData/#48757301` | 2 |  |  | /?FloatData/#48757301.#00000000@story000: 508.611816 -> 865.478821 |
| Stats_2 | stats | PASS | `?FloatData/#62f052c0` | 2 |  |  | /?FloatData/#62f052c0.#00000000@#25350e5c: 0.0 -> 165.256012 |
| Stats_2 | stats | PASS | `?IntData/#0076aebf` | 21 |  |  | /?IntData/#0076aebf.#064dadad@#25350e5c: 3 -> 4 |
| Stats_2 | stats | PASS | `?IntData/#151386ec` | 1 |  |  | /?IntData/#151386ec.#4b7a3f97@story000: 1 -> 2 |
| Stats_2 | stats | PASS | `?IntData/#2c89e9c5` | 5 |  |  | /?IntData/#2c89e9c5.#00775f17@#25350e5c: 3 -> 4 |
| Stats_2 | stats | PASS | `?IntData/#2ca26a52` | 1 |  |  | /?IntData/#2ca26a52.#69697274@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#5762a638` | 2 |  |  | /?IntData/#5762a638.weapon@#25350e5c: 2 -> 0 |
| Stats_2 | stats | PASS | `?IntData/#60d17e5d` | 4 |  |  | /?IntData/#60d17e5d.#d52465d7@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#6464101c` | 1 |  |  | /?IntData/#6464101c.#00000000@story000: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#702d5a0c` | 1 |  |  | /?IntData/#702d5a0c.#00000000@story000: -767243408 (0xd244cb70)  <text "Just a Scratch"> -> 763175268 (0x2d7d2164)  <mission com_kbos_shop "Lab Fees"> |
| Stats_2 | stats | PASS | `?IntData/#87217f52` | 2 |  |  | /?IntData/#87217f52.#c06bbbd7@#25350e5c: 1 -> 3 |
| Stats_2 | stats | PASS | `?IntData/#89230bdc` | 1 |  |  | /?IntData/#89230bdc.#00000000@story000: 10 -> 13 |
| Stats_2 | stats | PASS | `?IntData/#8f8b4b2d` | 1 |  |  | /?IntData/#8f8b4b2d.hit@story000: 5 -> 6 |
| Stats_2 | stats | PASS | `?IntData/#b72095e7` | 20 |  |  | /?IntData/#b72095e7.#064dadad@#25350e5c: 4 -> 5 |
| Stats_2 | stats | PASS | `?IntData/#c278b779` | 1 |  |  | /?IntData/#c278b779.#4b7a3f97@story000: 1 -> 2 |
| Stats_2 | stats | PASS | `?IntData/#c53cd33b` | 2 |  |  | /?IntData/#c53cd33b.#60a6bcea@story000: 1 -> 7 |
| Stats_2 | stats | PASS | `?IntData/#c6f6a787` | 20 |  |  | /?IntData/#c6f6a787.#064dadad@#25350e5c: 4 -> 5 |
| Stats_2 | stats | PASS | `?IntData/#d358a521` | 2 |  |  | /?IntData/#d358a521.#00000000@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/#f0be0038` | 4 |  |  | /?IntData/#f0be0038.#d52465d7@#25350e5c: 1 -> 2 |
| Stats_2 | stats | PASS | `?IntData/#f26b06ba` | 1 |  |  | /?IntData/#f26b06ba.#00000000@story000: 1 -> 2 |
| Stats_2 | stats | PASS | `?IntData/deaths` | 3 |  |  | /?IntData/deaths.#00000000@#25350e5c: 0 -> 1 |
| Stats_2 | stats | PASS | `?IntData/hits` | 5 |  |  | /?IntData/hits.#372c1581@story000: 6 -> 12 |
| Stats_2 | stats | PASS | `?IntData/incapacitations` | 21 |  |  | /?IntData/incapacitations.#064dadad@#25350e5c: 3 -> 4 |
| Stats_2 | stats | PASS | `?IntData/kills` | 27 |  |  | /?IntData/kills.#00000000@#25350e5c: 2 -> 4 |
| Stats_2 | stats | PASS | `?IntData/misses` | 2 |  |  | /?IntData/misses.#00000000@#25350e5c: 5 -> 8 |
| Stats_2 | stats | PASS | `?IntData/shots` | 6 |  |  | /?IntData/shots.#00000000@#25350e5c: 12 -> 15 |
| Stats_2 | stats | PASS | `?IntData/stolen` | 1 |  |  | /?IntData/stolen.#7493ebe6@story000: 0 -> 1 |
| Stats_2 | stats | FLOW | `?FloatData/#d3526971` | 2 |  |  | /?FloatData/#d3526971.#00000000@story000: 4.591508 -> 5.086508 |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 6 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 3198364 (0x0030cd9c) -> 4854675 (0x004a1393) |
| Stats_2 | stats | ROAM | `#97232209/#2b48c234` | 1 |  |  | /#97232209/#2b48c234.#1ae1f4f1@story000: 1796141603 (0x6b0ef223) -> 1796142619 (0x6b0ef61b) |
| Stats_2 | stats | ROAM | `#97232209/#6cd9e9f2` | 1 |  |  | /#97232209/#6cd9e9f2.#00000000@#25350e5c: 5892 -> 5919 |
| Stats_2 | stats | ROAM | `#97232209/#86022ec8` | 1 |  |  | /#97232209/#86022ec8.#1ae1f4f1@#25350e5c: 270624 (0x00042120) -> 382062 (0x0005d46e) |
| Stats_2 | stats | ROAM | `#97232209/#89ed7597` | 1 |  |  | /#97232209/#89ed7597.#1ae1f4f1@story000: 287340 (0x0004626c) -> 406562 (0x00063422) |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#25350e5c: 103139 (0x000192e3) -> 135676 (0x000211fc) |
| Stats_2 | stats | ROAM | `#97232209/#b1779a3c` | 2 |  |  | /#97232209/#b1779a3c.#362c337e@story000: 2715214 (0x00296e4e) -> 4371946 (0x0042b5ea) |
| Stats_2 | stats | ROAM | `#97232209/#bb210f95` | 1 |  |  | /#97232209/#bb210f95.#1ae1f4f1@story000: 270624 (0x00042120) -> 382062 (0x0005d46e) |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 3198364 (0x0030cd9c) -> 4854675 (0x004a1393) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 3440806 (0x003480a6) -> 5097538 (0x004dc842) |
| Stats_2 | stats | ROAM | `#97232209/#e0555cdd` | 1 |  |  | /#97232209/#e0555cdd.#69697274@story000: 280849 (0x00044911) -> 395488 (0x000608e0) |
| Stats_2 | stats | ROAM | `#97232209/#fac57990` | 1 |  |  | /#97232209/#fac57990.#00000000@#25350e5c: 25892 -> 25919 |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 2 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 3085668 (0x002f1564) -> 4742400 (0x00485d00) |
| Stats_2 | stats | ROAM | `#97232209/time` | 12 |  |  | /#97232209/time.#68ab84b5@#25350e5c: 61147 -> 61684 |
| Stats_2 | stats | ROAM | `?FloatData/#095d24e4` | 1 |  |  | /?FloatData/#095d24e4.#1ae1f4f1@story000: 5329.245117 -> 7325.21875 |
| Stats_2 | stats | ROAM | `?FloatData/#1bddb906` | 1 |  |  | /?FloatData/#1bddb906.#00000000@story000: 42.576862 -> 41.484844 |
| Stats_2 | stats | ROAM | `?FloatData/#2315af12` | 2 |  |  | /?FloatData/#2315af12.#69697274@#25350e5c: 5329.245117 -> 7325.21875 |
| Stats_2 | stats | ROAM | `?FloatData/dist` | 16 |  |  | /?FloatData/dist.#1ae1f4f1@story000: 5329.245117 -> 7325.21875 |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 65 -> 85 |
| Stats_2 | stats | ROAM | `?IntData/#8f831c79` | 10 |  |  | /?IntData/#8f831c79.#68ab84b5@#25350e5c: 15 -> 18 |
| PlayerAppearance | player | ROAM | `[]/?SavedOutfits[]/#fb5bb20d[]/#65121749` |  |  | 1 | s[$key=0x9d26590d]/#fb5bb20d[#65121749=0xc8c19db6]/#65121749: "0xc8c19db6" |
| PlayerAppearance | player | ROAM | `[]/?SavedOutfits[]/#fb5bb20d[]/?StateName` |  |  | 1 | [$key=0x9d26590d]/#fb5bb20d[#65121749=0xc8c19db6]/?StateName: "0x1465a09b" |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 17871663298559403796 -> 28 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#7f35453e` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#7f35453e: 199 -> 1912 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/?Dirtiness` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/?Dirtiness: 199 -> 135 |
| ScriptFlow | flow | FLOW | `/#b1c573d9/#e528edb8[]/Id` |  | 8 |  | /#b1c573d9/#e528edb8[Id=81d817b1]/Id: -2116544591 (0x81d817b1) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 27 | 7 | /#b1c573d9/#aabfe8db[Id=81d817b1]/Id: -2116544591 (0x81d817b1) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 27 | 7 | /#b1c573d9/#aabfe8db[Id=81d817b1]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` |  | 27 | 7 | /#b1c573d9/#aabfe8db[Id=81d817b1]/#7c27f103: 0 |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?ArticleId` |  | 3 |  | /#fd98f03c[?ArticleId=0xf5025c94]/?ArticleId: "0xf5025c94" |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?postFlags` |  | 3 |  | /#fd98f03c[?ArticleId=0xf5025c94]/?postFlags: 0 |
| ScriptSocialMedia | phone / messages | ROAM | `/#362c6e84[]/#cb172033` | 2 |  |  | /#362c6e84[?AccountId=0x8fc5ed6e]/#cb172033: 2 -> 65538 (0x00010002) |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/?PostId` | 8 |  |  | /#480afae2[129]/?PostId: "0x00000000" -> "0x8e2548a0" |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/#56350faf` | 2 |  |  | /#480afae2[438]/#56350faf: 0 -> 131072 (0x00020000) |
| ScriptSocialMedia | phone / messages | ROAM | `/#86d3b6b4[]/#42766640` |  | 2 |  | /#86d3b6b4[+18]/#42766640: "0x257e5bac"  <name jason> |
| ScriptSocialMedia | phone / messages | ROAM | `/#86d3b6b4[]/?PostId` |  | 2 |  | /#86d3b6b4[+18]/?PostId: "0x7422223a" |
| ScriptSocialMedia | phone / messages | ROAM | `/#58dbe7f0[]/?PostIndex` |  | 8 |  | /#58dbe7f0[?PostIndex=412]/?PostIndex: 412 |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Status` | 4 |  |  | /#2c453141[356]/Status: 1052688 (0x00101010) -> 1056784 (0x00102010) |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Hash` | 3 |  |  | /#2c453141[357]/Hash: 0 -> -1283103236 (0xb38565fc)  <text "Dropped that stuff from the boutique"> |
| ScriptTextMessage | phone / messages | FLOW | `/#9f05e695[]/Hash` | 8 |  |  | /#9f05e695[0]/Hash: -1064581974 (0xc08bc4aa) -> -3541083 (0xffc9f7a5) |
| ScriptCellphoneSim | phone / messages | PASS | `/#30aa3b16[]/#13964c2c` | 1 |  |  | /#30aa3b16[?SimId=0x87435872]/#13964c2c: 0 -> 512 |
| ScriptCellphoneSim | phone / messages | FLOW | `/#30aa3b16[]/#553929af` | 1 |  |  | /#30aa3b16[?SimId=0x87435872]/#553929af: "0xc08bc4aa" -> "0xffc9f7a5" |
| ScriptCellphoneSim | phone / messages | FLOW | `/#3c6eac0e[]/#26ca8c5c` | 1 |  |  | /#3c6eac0e[?ContactId=dfa7f6e3]/#26ca8c5c: false -> true |
| ScriptContentPersistent | world state | PASS | `/#0924889d[]/Key` |  | 6 |  | /#0924889d[Key=0xbd27a9b6]/Key: "0xbd27a9b6" |
| ScriptContentPersistent | world state | PASS | `/#0924889d[]/Value` |  | 6 |  | /#0924889d[Key=0xbd27a9b6]/Value: 0 |
| ScriptContentPersistent | world state | PASS | `/#7e28a2a9[]/Key` |  | 8 |  | /#7e28a2a9[Key=0x8f76657c]/Key: "0x8f76657c" |
| ScriptContentPersistent | world state | PASS | `/#7e28a2a9[]/Value` |  | 8 |  | /#7e28a2a9[Key=0x8f76657c]/Value: true |
| ScriptShops | inventory / money | PASS | `/#87ffdb7d[]/Id` |  | 19 |  | /#87ffdb7d[Id=0x92d27ca9]/Id: "0x92d27ca9"  <text "Pay 'n' Spray - Stockyard"> |
| ScriptFence | inventory / money | PASS | `/#a5df1ac7[]/?FenceKey` | 1 |  |  | /#a5df1ac7[?PendingValue=0]/?FenceKey: "0x00000000" -> "0xafb47cad"  <text "Brian's Lockup"> |
| ScriptCharacterPhysique | player | FLOW | `/#2c2a78ac[]/#84e05b57` | 3 |  |  | /#2c2a78ac[#dc34ebfa=9]/#84e05b57: 1565085528 (0x5d494f58) -> 1565087524 (0x5d495724) |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563724047 (0x5d34890f) -> 1563756584 (0x5d350828) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1565106349 (0x5d49a0ad) -> 1565138863 (0x5d4a1faf) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563724047 (0x5d34890f) -> 1563756584 (0x5d350828) |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$x` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$x: -2894.226074 -> -2339.148438 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$y` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$y: -6429.309082 -> -5535.505371 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$z` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$z: 4.748964 -> 2.282804 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Heading` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Heading: 3.136085 -> 3.129832 |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/?TimeLeft` | 1 |  |  | /#a432f0fd[Id=0xbaebdc60]/?TimeLeft: 1828546 (0x001be6c2) -> 167523 (0x00028e63) |
| ScriptTutorials | unlocks | FLOW | `/#f97544d0[]/Id` |  | 5 |  | /#f97544d0[Id=0x8e19c78e]/Id: "0x8e19c78e" |
| ScriptTutorials | unlocks | ROAM | `/kdlmlsl[]/Id` |  | 6 |  | /kdlmlsl[Id=0xb9e89930]/Id: "0xb9e89930" |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/State` | 1 | 8 |  | /#af556d70[Id=0x8a0c2578]/State: 2 -> 0 |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/Id` |  | 8 |  | /#af556d70[Id=0x0d7b4e73]/Id: "0x0d7b4e73" |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/Flags` |  | 8 |  | /#af556d70[Id=0x0d7b4e73]/Flags: 0 |
| ScriptAmbientObjective | objective log | FLOW | `/#94a3467d[]/Id` |  | 6 | 1 | /#94a3467d[Id=0x8a0c2578]/Id: "0x8a0c2578" |
| ScriptAmbientObjective | objective log | FLOW | `/#94a3467d[]/?CompletedTasks` |  | 6 | 1 | /#94a3467d[Id=0x8a0c2578]/?CompletedTasks: 2 |
| ScriptAmbientObjective | objective log | ROAM | `/#af556d70[]/#a7840733` | 5 | 8 |  | /#af556d70[Id=0x0827422f]/#a7840733: 2851 -> 4729 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$x` | 1 |  |  | -2894.226074 -> -2357.015381 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$y` | 1 |  |  | -6429.309082 -> -5518.101562 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$z` | 1 |  |  | 4.748964 -> 5.97972 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563724047 (0x5d34890f) -> 1563756584 (0x5d350828) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796141873 (0x6b0ef331) -> 1796162077 (0x6b0f421d) |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/#ea0ddfb4` |  | 1 |  | /#7ed0c5af[#ea0ddfb4=0x2d7d2164]/#ea0ddfb4: "0x2d7d2164"  <mission com_kbos_shop "Lab Fees"> |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/?CompletionType` |  | 1 |  | /#7ed0c5af[#ea0ddfb4=0x2d7d2164]/?CompletionType: 1 |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/?HashId` |  | 3 | 3 | /#fe1d55ef[?HashId=e907aedf]/?HashId: -385372449 (0xe907aedf) |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/Progress` | 1 | 3 | 3 | /#fe1d55ef[?HashId=e907aedf]/Progress: 0.882101 |
| ScriptTemperament | player | ROAM | `/#e333f7bf/#8dfb2ce6` | 1 |  |  | 2718 -> 4349 |

## Lab Fees -> next autosave (v93) (flow)
no pass; 65 s; live test: branch node 839F7715 forced to option1

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| SimpleVariables | time | ROAM | `/#c8893d05` | 1 |  |  | 0 -> 1 |
| SimpleVariables | time | ROAM | `/#fb8c5018` | 1 |  |  | 49 -> 22 |
| SimpleVariables | time | ROAM | `/#ae65d6cb` | 1 |  |  | 45 -> 52 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}/?NumClaims` | 12 |  |  | ventoryId=c0000002]/#767f4a33{#1234eb01=9a14ea5d}/?NumClaims: 10 -> 11 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/#f4a5b041/$x` | 12 |  |  | /#cb9a5ac1[0]/#f4a5b041/$x: 0.127929 -> 0.131204 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/#f4a5b041/$y` | 12 |  |  | /#cb9a5ac1[0]/#f4a5b041/$y: 0.034965 -> 0.035278 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/#f4a5b041/$z` | 12 |  |  | /#cb9a5ac1[0]/#f4a5b041/$z: -0.014675 -> -0.01477 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/rotation` | 12 |  |  | /#cb9a5ac1[0]/rotation: 126.352242 -> 78.111366 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/age` | 20 |  |  | /#cb9a5ac1[0]/age: 48.577026 -> 79.613037 |
| PersChars | world state | FLOW | `/#cb9a5ac1[]/#bdd63bb7` | 20 |  |  | /#cb9a5ac1[0]/#bdd63bb7: 3752326883 (0xdfa7f6e3) -> 4149546581 (0xf7550e55) |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 20 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 687276165 (0x28f70085) -> 2143513346 (0x7fc36b02) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.914656 -> 0.021002 |
| RadioStations | world state | ROAM | `/RadioStations[]/#b04c93ed/?HistorySpace[]` | 110 | 1 |  | RadioStations[#8df2d2fd=f3992334]/#b04c93ed/?HistorySpace[0]: 3923615307 (0xe9dd9e4b) -> 3154705270 (0xbc08fb76) |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 2 |  |  | /RadioStations[#8df2d2fd=0d1d1def]/#e935988b: 1504683446 (0x59afa5b6) -> 736373377 (0x2be42a81) |
| RadioStations | world state | ROAM | `/RadioStations[]/#59d49364[]/?HistorySpace[]` | 16 | 1 |  | 2fd=cbca9aa8]/#59d49364[#2a02e6b1=d74f5bb8]/?HistorySpace[0]: 342128784 (0x14647890) -> 663756519 (0x27901ee7) |
| Persistence | time | ROAM | `/#c8893d05` | 1 |  |  | 0 -> 1 |
| Persistence | time | ROAM | `/#fb8c5018` | 1 |  |  | 49 -> 22 |
| Persistence | time | ROAM | `/#ae65d6cb` | 1 |  |  | 45 -> 52 |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  | 1 |  | /#09244cb9[#179de28f=f006a964]/#179de28f: 4026968420 (0xf006a964) |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` |  | 1 |  | /#09244cb9[#179de28f=f006a964]/#2777c4ad: true |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 2 |  |  | /?CooldownGroups{Names=1a704378}/#3fe7456c: 4849624 (0x0049ffd8) -> 4782347 (0x0048f90b) |
| WorldEvents_2 | world state | ROAM | `/#4eaa5ba8{}` |  | 34 | 22 | 4eaa5ba8{#126c38b0=0455c0fd,#3fe7456c=00131158,Categories=0}: {#2db5fcdb=0} |
| PlayerCharacter | player | FLOW | `/?attributeSet[]/attributes[]` | 2 |  |  | /?attributeSet[Name=0x257e5bac]/attributes[17]: 1 -> 15 |
| InGameMedia | phone / messages | FLOW | `[]/#b6929ed2` | 2 |  |  | [#0c43340f=0xea84802d]/#b6929ed2: 33801422 (0x0203c4ce) -> 33734145 (0x0202be01) |
| NonInteractiveEvents | world state | ROAM | `/?InstanceCooldowns[]/$value` | 6 |  |  | /?InstanceCooldowns[$key=10f05dba]/$value: 10740345 (0x00a3e279) -> 10673068 (0x00a2dbac) |
| NonInteractiveEvents | world state | ROAM | `/#c82b5cf9[]/$value` | 2 |  |  | /#c82b5cf9[$key=1703792129786431123]/$value: 213129 (0x00034089) -> 145852 (0x000239bc) |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 2 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 4854675 (0x004a1393) -> 4919657 (0x004b1169) |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#25350e5c: 135676 (0x000211fc) -> 137664 (0x000219c0) |
| Stats_2 | stats | ROAM | `#97232209/#b1779a3c` | 2 |  |  | /#97232209/#b1779a3c.#362c337e@story000: 4371946 (0x0042b5ea) -> 4437104 (0x0043b470) |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 4854675 (0x004a1393) -> 4919657 (0x004b1169) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 5097538 (0x004dc842) -> 5162696 (0x004ec6c8) |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 2 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 4742400 (0x00485d00) -> 4807558 (0x00495b86) |
| Stats_2 | stats | ROAM | `#97232209/time` | 2 |  |  | /#97232209/time.#c357dc5a@#25350e5c: 2978800 (0x002d73f0) -> 3043852 (0x002e720c) |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 85 -> 86 |
| PlayerAppearance | player | FLOW | `[]/#cabbe057[]/#12f85293[]/Item` | 8 |  |  | [$key=0x072b3ff4]/#cabbe057[0]/#12f85293[4]/Item: "0xec8426cf" -> "0x1c2b2213" |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 28 -> 17656008588235554371 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#1fb56dd2` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#1fb56dd2: 0.0 -> -1.7080731082891826e+32 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#7f35453e` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#7f35453e: 1912 -> 924 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/?Dirtiness` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/?Dirtiness: 135 -> 1508 |
| ScriptFlow | flow | FLOW | `/#b1c573d9/#e528edb8[]/Id` |  | 1 |  | /#b1c573d9/#e528edb8[Id=de954c59]/Id: -560640935 (0xde954c59) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 1 | 1 | /#b1c573d9/#aabfe8db[Id=839f7715]/Id: -2086701291 (0x839f7715) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 1 | 1 | /#b1c573d9/#aabfe8db[Id=839f7715]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` |  | 1 | 1 | /#b1c573d9/#aabfe8db[Id=839f7715]/#7c27f103: 0 |
| ScriptCharacterPhysique | player | FLOW | `/#2c2a78ac[]/#84e05b57` | 3 |  |  | /#2c2a78ac[#dc34ebfa=9]/#84e05b57: 1565087524 (0x5d495724) -> 1565087584 (0x5d495760) |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563756584 (0x5d350828) -> 1563758570 (0x5d350fea) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1565138863 (0x5d4a1faf) -> 1565140887 (0x5d4a2797) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563756584 (0x5d350828) -> 1563758570 (0x5d350fea) |
| ScriptCharacterPhysique | player | ROAM | `/#211db048[]/#84e05b57` | 3 |  |  | /#211db048[0]/#84e05b57: 1563713139 (0x5d345e73) -> 1563713199 (0x5d345eaf) |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$z` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$z: 2.282804 -> 2.282802 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Heading` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Heading: 3.129832 -> 3.12983 |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/?TimeLeft` | 1 |  |  | /#a432f0fd[Id=0xbaebdc60]/?TimeLeft: 167523 (0x00028e63) -> 101832 (0x00018dc8) |
| ScriptAmbientObjective | objective log | ROAM | `/#af556d70[]/#a7840733` | 11 |  |  | /#af556d70[Id=0x0827422f]/#a7840733: 4729 -> 5097 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563756584 (0x5d350828) -> 1563758570 (0x5d350fea) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796162077 (0x6b0f421d) -> 1796185981 (0x6b0f9f7d) |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/Progress` | 2 |  |  | /#fe1d55ef[?HashId=27a620cb]/Progress: 0.151231 -> 0.158804 |
| ScriptTemperament | player | ROAM | `/#e333f7bf/#8dfb2ce6` | 1 |  |  | 4349 -> 4401 |

## v93 -> end of the live tests (v101) (flow)
no pass; 5.6 min; branch nodes 25E81D6D, C0652382, F5EF3697, 58AF23B4 forced, then every new node pushed

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| SimpleVariables | time | ROAM | `/#c8893d05` | 1 |  |  | 1 -> 3 |
| SimpleVariables | time | ROAM | `/#fb8c5018` | 1 |  |  | 22 -> 32 |
| SimpleVariables | time | ROAM | `/#ae65d6cb` | 1 |  |  | 52 -> 46 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}` |  | 1 |  | ntories[?InventoryId=c0000002]/#767f4a33{#1234eb01=7f5e110a}: {?NumClaims=1} |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 15 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 2143513346 (0x7fc36b02) -> 2236924160 (0x8554c100) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.021002 -> 0.423931 |
| RadioStations | world state | ROAM | `/RadioStations[]/#b04c93ed/?HistorySpace[]` | 106 | 2 | 2 | RadioStations[#8df2d2fd=f3992334]/#b04c93ed/?HistorySpace[0]: 3154705270 (0xbc08fb76) -> 2297765776 (0x88f51f90) |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 1 |  |  | /RadioStations[#8df2d2fd=5869fb39]/#e935988b: 736373377 (0x2be42a81) -> 2896339140 (0xaca2a0c4) |
| Persistence | time | ROAM | `/#c8893d05` | 1 |  |  | 1 -> 3 |
| Persistence | time | ROAM | `/#fb8c5018` | 1 |  |  | 22 -> 32 |
| Persistence | time | ROAM | `/#ae65d6cb` | 1 |  |  | 52 -> 46 |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  |  | 1 | /#09244cb9[#179de28f=f006a964]/#179de28f: 4026968420 (0xf006a964) |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` |  |  | 1 | /#09244cb9[#179de28f=f006a964]/#2777c4ad: true |
| ContentTags | unlocks | FLOW | `[]/?TagId` |  | 2 | 1 | [?TagId=0xa9f1591f]/?TagId: "0xa9f1591f" |
| ContentTags | unlocks | FLOW | `[]/#c4a17a2d` |  | 2 | 1 | [?TagId=0xa9f1591f]/#c4a17a2d: 0 |
| ContentTags | unlocks | FLOW | `[]/#75ccd129` |  | 2 | 1 | [?TagId=0xa9f1591f]/#75ccd129: 0 |
| Discovery | world state | FLOW | `/?FlagState[]/Name` |  | 2 |  | /?FlagState[Name=0x1a132d06]/Name: "0x1a132d06" |
| Discovery | world state | FLOW | `/?FlagState[]/?StateFlags` |  | 2 |  | /?FlagState[Name=0x1a132d06]/?StateFlags: 64 |
| Discovery | world state | FLOW | `/?DiscoveryOrder[]` |  | 2 |  | /?DiscoveryOrder[+2]: "0x1a132d06" |
| Discovery | world state | ROAM | `/Discovered[]` |  | 2 |  | /Discovered[+1]: "0x1a132d06" |
| WorldEvents_2 | world state | FLOW | `/#948aee30[]` |  | 4 |  | /#948aee30[+15]: 3599421573068591219 |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 2 |  |  | /?CooldownGroups{Names=1a704378}/#3fe7456c: 4782347 (0x0048f90b) -> 4447225 (0x0043dbf9) |
| WorldEvents_2 | world state | ROAM | `/#4eaa5ba8{}` |  | 20 | 34 | 4eaa5ba8{#126c38b0=0455c0fd,#3fe7456c=00120a8b,Categories=0}: {#2db5fcdb=0} |
| PlayerCharacter | player | FLOW | `/?attributeSet[]/attributes[]` | 2 |  |  | /?attributeSet[Name=0x257e5bac]/attributes[17]: 15 -> 4 |
| InGameMedia | phone / messages | FLOW | `[]/#b6929ed2` | 2 |  |  | [#0c43340f=0xea84802d]/#b6929ed2: 33734145 (0x0202be01) -> 33399023 (0x01fda0ef) |
| NonInteractiveEvents | world state | ROAM | `/?InstanceCooldowns[]/$value` | 6 |  |  | /?InstanceCooldowns[$key=10f05dba]/$value: 10673068 (0x00a2dbac) -> 10337946 (0x009dbe9a) |
| NonInteractiveEvents | world state | ROAM | `/#c82b5cf9[]/$value` | 2 |  |  | /#c82b5cf9[$key=1703792129786431123]/$value: 145852 (0x000239bc) -> 4294778026 (0xfffd1caa) |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 2 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 4919657 (0x004b1169) -> 5254835 (0x00502eb3) |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#25350e5c: 137664 (0x000219c0) -> 145456 (0x00023830) |
| Stats_2 | stats | ROAM | `#97232209/#b1779a3c` | 2 |  |  | /#97232209/#b1779a3c.#362c337e@story000: 4437104 (0x0043b470) -> 4772237 (0x0048d18d) |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 4919657 (0x004b1169) -> 5254835 (0x00502eb3) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 5162696 (0x004ec6c8) -> 5497829 (0x0053e3e5) |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 2 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 4807558 (0x00495b86) -> 5142691 (0x004e78a3) |
| Stats_2 | stats | ROAM | `#97232209/time` | 2 |  |  | /#97232209/time.#c357dc5a@#25350e5c: 3043852 (0x002e720c) -> 3379091 (0x00338f93) |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 86 -> 94 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 17656008588235554371 -> 5 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#1fb56dd2` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#1fb56dd2: -1.7080731082891826e+32 -> 0.0 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#7f35453e` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#7f35453e: 924 -> 96 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/?Dirtiness` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/?Dirtiness: 1508 -> 447 |
| ScriptFlow | flow | FLOW | `/#b1c573d9/#e528edb8[]/Id` |  | 33 |  | /#b1c573d9/#e528edb8[Id=9e7b7c18]/Id: -1636074472 (0x9e7b7c18) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 4 | 6 | /#b1c573d9/#aabfe8db[Id=c0652382]/Id: -1067113598 (0xc0652382) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 4 | 6 | /#b1c573d9/#aabfe8db[Id=c0652382]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` |  | 4 | 6 | /#b1c573d9/#aabfe8db[Id=c0652382]/#7c27f103: 0 |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/?PostId` | 4 |  |  | /#480afae2[4]/?PostId: "0x00000000" -> "0xdd56ba1a" |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/#56350faf` | 1 |  |  | /#480afae2[4]/#56350faf: 0 -> 131074 (0x00020002) |
| ScriptSocialMedia | phone / messages | ROAM | `/#86d3b6b4[]/#42766640` |  | 2 |  | /#86d3b6b4[+20]/#42766640: "0x2fe5af54"  <name lucia> |
| ScriptSocialMedia | phone / messages | ROAM | `/#86d3b6b4[]/?PostId` |  | 2 |  | /#86d3b6b4[+20]/?PostId: "0xdd56ba1a" |
| ScriptSocialMedia | phone / messages | ROAM | `/#58dbe7f0[]/?PostIndex` |  | 4 |  | /#58dbe7f0[?PostIndex=166]/?PostIndex: 166 |
| ScriptCharacterPhysique | player | FLOW | `/#2c2a78ac[]/#84e05b57` | 1 |  |  | /#2c2a78ac[#dc34ebfa=1]/#84e05b57: 1565373413 (0x5d4db3e5) -> 1565381206 (0x5d4dd256) |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563758570 (0x5d350fea) -> 1563766365 (0x5d352e5d) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1565140887 (0x5d4a2797) -> 1565148680 (0x5d4a4608) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563758570 (0x5d350fea) -> 1563766365 (0x5d352e5d) |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/Id` | 1 |  |  | /#a432f0fd[Character=0x00000000]/Id: "0xbaebdc60" -> "0x00000000" |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/?TimeLeft` | 1 |  |  | /#a432f0fd[Character=0x00000000]/?TimeLeft: 101832 (0x00018dc8) -> 0 |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/?IsBlocked` | 1 |  |  | /#a432f0fd[Character=0x00000000]/?IsBlocked: true -> false |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/Id` |  | 2 |  | /#af556d70[Id=0x1a132d06]/Id: "0x1a132d06" |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/Flags` |  | 2 |  | /#af556d70[Id=0x1a132d06]/Flags: 0 |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/State` |  | 2 |  | /#af556d70[Id=0x1a132d06]/State: 2 |
| ScriptAmbientObjective | objective log | FLOW | `/#94a3467d[]/Id` |  | 2 |  | /#94a3467d[Id=0x1a132d06]/Id: "0x1a132d06" |
| ScriptAmbientObjective | objective log | FLOW | `/#94a3467d[]/?CompletedTasks` |  | 2 |  | /#94a3467d[Id=0x1a132d06]/?CompletedTasks: 0 |
| ScriptAmbientObjective | objective log | ROAM | `/#af556d70[]/#a7840733` |  | 2 |  | /#af556d70[Id=0x1a132d06]/#a7840733: 5209 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563758570 (0x5d350fea) -> 1563766365 (0x5d352e5d) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796185981 (0x6b0f9f7d) -> 1796187632 (0x6b0fa5f0) |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/Progress` | 2 | 1 |  | /#fe1d55ef[?HashId=27a620cb]/Progress: 0.158804 -> 0.188796 |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/?HashId` |  | 1 |  | /#fe1d55ef[?HashId=97a31478]/?HashId: -1750920072 (0x97a31478) |
| ScriptTemperament | player | ROAM | `/#e333f7bf/#8dfb2ce6` | 1 |  |  | 4401 -> 4740 |

## open world -> edited copy (62 completions) (edit)
editor only: 59 completions added, cash, 722 collectibles, story stat

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#fc8f2620{}/?Quantities` | 2 |  |  | =c0000002]/#fc8f2620{?Guids=8395326936396603326}/?Quantities: 2480 -> 52480 |
| Collectibles_2 | world state | PASS | `/?UniqueCollectibles{}/?stateFlags` | 722 |  |  | /?UniqueCollectibles{keys=0b71fac8}/?stateFlags: 0 -> 1 |
| Collectibles_2 | world state | FLOW | `/#a474d047{}` |  | 887 | 887 | /#a474d047{row}: {keys=2453926274, #a7cc5745=0, ?stateFlags=0, #69e24cfe=0, #9607f9af=0} |
| Stats_2 | stats | FLOW | `?FloatData/#d3526971` | 1 |  |  | /?FloatData/#d3526971.story@story000: 2.97 -> 61.38 |
| Stats_2 | stats | ROAM | `#97232209/#6cd9e9f2` | 1 |  |  | /#97232209/#6cd9e9f2.#00000000@#25350e5c: 407 -> 10407 |
| Stats_2 | stats | ROAM | `#97232209/#b2b08393` | 1 |  |  | /#97232209/#b2b08393.#00000000@#25350e5c: 2480 -> 52480 |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/#ea0ddfb4` |  | 59 |  | /#7ed0c5af[#ea0ddfb4=0x80c53aad]/#ea0ddfb4: "0x80c53aad"  <mission mtl_drive "Girls' Trip"> |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/?CompletionType` |  | 59 |  | /#7ed0c5af[#ea0ddfb4=0x80c53aad]/?CompletionType: 1 |

## edited copy -> first autosave after loading it (flow)
no pass; 3 s of play: what the game does by itself when it loads the edit

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| SimpleVariables | time | ROAM | `/#ae65d6cb` | 1 |  |  | 7 -> 37 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#fc8f2620{}/?Quantities` | 1 |  |  | =c0000002]/#fc8f2620{?Guids=8395326936396603326}/?Quantities: 52480 -> 20000 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#c500ddf4{}/Locations` | 1 |  |  | d=c0000002]/#c500ddf4{?Guids=-5966038591056015863}/Locations: 0 -> 3221225474 (0xc0000002) |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}/?NumClaims` | 12 |  |  | ventoryId=c0000002]/#767f4a33{#1234eb01=9a14ea5d}/?NumClaims: 3 -> 4 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#c500ddf4{}/#c0251e62` | 1 |  |  | Id=c0000003]/#c500ddf4{?Guids=6253480954643812534}/#c0251e62: 0 -> 4294967295 (0xffffffff) |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}` |  | 1 |  | ntories[?InventoryId=c0000003]/#767f4a33{#1234eb01=7b905dcb}: {?NumClaims=1} |
| UnlockInfo_2_0 | unlocks | FLOW | `{}/#d681b464` | 1 |  |  | {#c17a88eb=f4595198}/#d681b464: 0 -> 2 |
| PlayerPed | player | ROAM | `/Position/$x` | 1 |  |  | -2351.748779 -> -2353.259766 |
| PlayerPed | player | ROAM | `/Position/$y` | 1 |  |  | -5520.631836 -> -5534.998047 |
| PlayerPed | player | ROAM | `/Position/$z` | 1 |  |  | 5.972898 -> 7.131283 |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 19 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 879823348 (0x347109f4) -> 3652143543 (0xd9af49b7) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.704896 -> 0.412752 |
| RadioStations | world state | ROAM | `/RadioStations[]/#59d49364[]/?HistorySpace[]` |  |  | 13 | fd=f3992334]/#59d49364[#2a02e6b1=949f37d0]/?HistorySpace[-0]: 2517200486 (0x96096e66) |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 4 |  |  | /RadioStations[#8df2d2fd=6c585bec]/#e935988b: 736373377 (0x2be42a81) -> 4284585022 (0xff61943e) |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/?isComplete` | 8 |  |  | 53427]/?savedChallenges[?challengeId=0xcc6427bc]/?isComplete: false -> true |
| Collectibles_2 | world state | FLOW | `/?UniqueCollectibles{}/#a7cc5745` | 722 |  |  | /?UniqueCollectibles{keys=0b71fac8}/#a7cc5745: 0 -> 1 |
| Collectibles_2 | world state | FLOW | `/#a474d047{}` |  | 1 | 1 | /#a474d047{row}: {keys=3140998440, #a7cc5745=0, ?stateFlags=1, #69e24cfe=0, #9607f9af=0} |
| Persistence | time | ROAM | `/#ae65d6cb` | 1 |  |  | 7 -> 37 |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  |  | 6 | /#09244cb9[#179de28f=39ab9c97]/#179de28f: 967548055 (0x39ab9c97) |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` |  |  | 6 | /#09244cb9[#179de28f=39ab9c97]/#2777c4ad: false |
| ContentTags | unlocks | FLOW | `[]/?TagId` |  | 3 |  | [?TagId=0x9cb86a64]/?TagId: "0x9cb86a64" |
| ContentTags | unlocks | FLOW | `[]/#c4a17a2d` |  | 3 |  | [?TagId=0x9cb86a64]/#c4a17a2d: 0 |
| ContentTags | unlocks | FLOW | `[]/#75ccd129` |  | 3 |  | [?TagId=0x9cb86a64]/#75ccd129: 0 |
| Discovery | world state | ROAM | `/Discovered[]` |  |  | 1 | /Discovered[-2]: "0x48d6f312" |
| Discovery | world state | ROAM | `/#713b0597[]/Name` |  | 2 |  | /#713b0597[Name=0x3da6786c]/Name: "0x3da6786c" |
| Discovery | world state | ROAM | `/#713b0597[]/Hash` |  | 2 |  | /#713b0597[Name=0x3da6786c]/Hash: 2029607381 (0x78f959d5) |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$bits` |  | 2 |  | /#713b0597[Name=0x3da6786c]/Discovered/$bits: 19 |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$content` |  | 2 |  | /#713b0597[Name=0x3da6786c]/Discovered/$content: "int_array" |
| Discovery | world state | ROAM | `/#713b0597[]/Discovered/$data[]` |  | 2 |  | /#713b0597[Name=0x3da6786c]/Discovered/$data[0]: "0x00000008" |
| WorldEvents_2 | world state | FLOW | `/#948aee30[]` |  | 1 |  | /#948aee30[+14]: 15132759703452893337 |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 2 |  |  | /?CooldownGroups{Names=4d542e0d}/#3fe7456c: 404325 (0x00062b65) -> 401131 (0x00061eeb) |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}` |  | 3 |  | /?CooldownGroups{Names=a013565d}: {#3fe7456c=57711} |
| WorldEvents_2 | world state | ROAM | `/#4eaa5ba8{}` |  | 23 | 5 | 4eaa5ba8{#126c38b0=6cfa55b7,#3fe7456c=000281e5,Categories=1}: {#2db5fcdb=0} |
| WorldEvents_2 | world state | ROAM | `/#4355c489{}` |  | 1 |  | /#4355c489{#126c38b0=f845ef03}: {#781a1d67=0, #da3b659a=1, #144f6d73=1} |
| NonInteractiveEvents | world state | ROAM | `/?InstanceCooldowns[]/$value` | 1 |  |  | /?InstanceCooldowns[$key=10f05dba]/$value: 14204325 (0x00d8bda5) -> 14201131 (0x00d8b12b) |
| NonInteractiveEvents | world state | ROAM | `/#c82b5cf9[]/$value` | 1 |  |  | /#c82b5cf9[$key=9132277961591328464]/$value: 17384230 (0x01094326) -> 17381036 (0x010936ac) |
| Stats_2 | stats | FLOW | `?FloatData/#d3526971` | 10 |  |  | /?FloatData/#d3526971.#00000000@story000: 1.545 -> 38.75 |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 2 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 1400084 (0x00155d14) -> 1402904 (0x00156818) |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#25350e5c: 84845 (0x00014b6d) -> 84875 (0x00014b8b) |
| Stats_2 | stats | ROAM | `#97232209/#b1779a3c` | 2 |  |  | /#97232209/#b1779a3c.#362c337e@story000: 916075 (0x000dfa6b) -> 919002 (0x000e05da) |
| Stats_2 | stats | ROAM | `#97232209/#b2b08393` | 1 |  |  | /#97232209/#b2b08393.#00000000@#25350e5c: 52480 -> 20000 |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 1400084 (0x00155d14) -> 1402904 (0x00156818) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 1641667 (0x00190cc3) -> 1644594 (0x00191832) |
| Stats_2 | stats | ROAM | `#97232209/#fac57990` | 1 |  |  | /#97232209/#fac57990.#00000000@#25350e5c: 2887 -> 30407 |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 2 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 1286529 (0x0013a181) -> 1289456 (0x0013acf0) |
| Stats_2 | stats | ROAM | `#97232209/time` | 2 |  |  | /#97232209/time.#c357dc5a@#25350e5c: 672394 (0x000a428a) -> 675321 (0x000a4df9) |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 35 -> 36 |
| PlayerAppearance | player | FLOW | `[]/#cabbe057[]/#12f85293[]/Item` | 8 |  |  | [$key=0x072b3ff4]/#cabbe057[0]/#12f85293[4]/Item: "0x1c2b2213" -> "0xec8426cf" |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 1333067 (0x0014574b) -> 5 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#0a320cad` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#0a320cad: 0.131496 -> 0.071926 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#7f35453e` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#7f35453e: 32 -> 0 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/?Dirtiness` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/?Dirtiness: 32 -> 0 |
| PlayerAppearance | player | ROAM | `[]/?SavedOutfits[]/#fb5bb20d[]/#65121749` |  |  | 5 | s[$key=0x9d26590d]/#fb5bb20d[#65121749=0x0bf1ad68]/#65121749: "0x0bf1ad68" |
| PlayerAppearance | player | ROAM | `[]/?SavedOutfits[]/#fb5bb20d[]/?StateName` |  |  | 5 | [$key=0x9d26590d]/#fb5bb20d[#65121749=0x0bf1ad68]/?StateName: "0x00000000" |
| PlayerAppearance | player | ROAM | `[]/#6a7e136d` | 1 |  |  | [$key=0xd058819f]/#6a7e136d: "0xebb951c3" -> "0x9d26590d" |
| ScriptFlow | flow | FLOW | `/#b1c573d9/#e528edb8[]/Id` |  | 2 |  | /#b1c573d9/#e528edb8[Id=ce428b3f]/Id: -834499777 (0xce428b3f) |
| ScriptFlow | flow | FLOW | `/#b1c573d9/#93206268[]/ContentId` |  | 1 |  | 68[ContentId=a096157e-560b-4a99-9f41-de302a646def]/ContentId: "a096157e-560b-4a99-9f41-de302a646def" |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 13 | 19 | /#b1c573d9/#aabfe8db[Id=89500186]/Id: -1991245434 (0x89500186) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 13 | 19 | /#b1c573d9/#aabfe8db[Id=89500186]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` |  | 13 | 19 | /#b1c573d9/#aabfe8db[Id=89500186]/#7c27f103: 0 |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563705787 (0x5d3441bb) -> 1563705817 (0x5d3441d9) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1565088095 (0x5d49595f) -> 1565088122 (0x5d49597a) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563705787 (0x5d3441bb) -> 1563705817 (0x5d3441d9) |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$x` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$x: -2338.618408 -> -2339.148438 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$y` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$y: -5536.712891 -> -5535.505371 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Position/$z` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Position/$z: 2.279789 -> 2.282802 |
| ScriptVehicleTracking | vehicles | ROAM | `/#e2508dec[]/Heading` | 1 |  |  | /#e2508dec[#fc9de891=437c95cc]/Heading: 6.282647 -> 3.12983 |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/Flags` | 1 |  |  | /#af556d70[Id=0xbc36d416]/Flags: 0 -> 65 |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/State` | 1 |  |  | /#af556d70[Id=0xbc36d416]/State: 2 -> 3 |
| ScriptAmbientObjective | objective log | FLOW | `/#94a3467d[]/Id` |  |  | 1 | /#94a3467d[Id=0xbc36d416]/Id: "0xbc36d416" |
| ScriptAmbientObjective | objective log | FLOW | `/#94a3467d[]/?CompletedTasks` |  |  | 1 | /#94a3467d[Id=0xbc36d416]/?CompletedTasks: 0 |
| ScriptAmbientObjective | objective log | ROAM | `/#af556d70[]/#a7840733` | 5 |  |  | /#af556d70[Id=0x0827422f]/#a7840733: 1401 -> 1641 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$x` | 1 |  |  | -2351.748779 -> -2353.259766 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$y` | 1 |  |  | -5520.631836 -> -5534.998047 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$z` | 1 |  |  | 5.972898 -> 7.131283 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563705787 (0x5d3441bb) -> 1563705817 (0x5d3441d9) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796074651 (0x6b0dec9b) -> 1796164119 (0x6b0f4a17) |

## first autosave -> 26 min later (edited line) (pass)
completion +610ac10e: an ambient objective (activity), not a mission; 25.8 min of play

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| SimpleVariables | time | ROAM | `/#c8893d05` | 1 |  |  | 10 -> 14 |
| SimpleVariables | time | ROAM | `/#fb8c5018` | 1 |  |  | 43 -> 52 |
| SimpleVariables | time | ROAM | `/#ae65d6cb` | 1 |  |  | 37 -> 16 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}/?NumClaims` | 12 |  |  | ventoryId=c0000002]/#767f4a33{#1234eb01=9a14ea5d}/?NumClaims: 4 -> 7 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}` |  | 2 |  | ntories[?InventoryId=c0000003]/#767f4a33{#1234eb01=bc302a01}: {?NumClaims=1} |
| PlayerPed | player | ROAM | `/Position/$x` | 1 |  |  | -2353.259766 -> -2347.28418 |
| PlayerPed | player | ROAM | `/Position/$y` | 1 |  |  | -5534.998047 -> -5533.99707 |
| PlayerPed | player | ROAM | `/Position/$z` | 1 |  |  | 7.131283 -> 7.006624 |
| RadioStations | world state | ROAM | `/#1d8112f1[]` | 1 |  |  | /#1d8112f1[115]: 0 -> 1 |
| RadioStations | world state | ROAM | `/#b850c717[]/?HistorySpace[]` |  | 12 |  | /#b850c717[1]/?HistorySpace[+0]: 2938877379 (0xaf2bb5c3) |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 19 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 3652143543 (0xd9af49b7) -> 1483412163 (0x586b12c3) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.412752 -> 0.286269 |
| RadioStations | world state | ROAM | `/RadioStations[]/#b04c93ed/?HistorySpace[]` | 30 | 79 | 31 | adioStations[#8df2d2fd=f3992334]/#b04c93ed/?HistorySpace[+0]: 2297765791 (0x88f51f9f) |
| RadioStations | world state | ROAM | `/RadioStations[]/#59d49364[]/?HistorySpace[]` |  | 30 |  | fd=f2082835]/#59d49364[#2a02e6b1=2be42a81]/?HistorySpace[+0]: 4280617997 (0xff250c0d) |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 4 |  |  | /RadioStations[#8df2d2fd=6c585bec]/#e935988b: 4284585022 (0xff61943e) -> 736373377 (0x2be42a81) |
| Vehicles | vehicles | ROAM | `[]/crc` | 1 |  |  | [id=210b460c]/crc: 2245285653 (0x85d45715) -> 2669512128 (0x9f1d85c0) |
| Vehicles | vehicles | ROAM | `[]/bytes[]` | 5 | 1 | 2521 | [id=210b460c]/bytes[0]: 14 -> 54 |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/?isComplete` | 1 |  |  | d4be2]/?savedChallenges[?challengeId=0xad7995d4]/?isComplete: false -> true |
| Collectibles_2 | world state | FLOW | `/#a474d047{}` |  | 1 | 1 | /#a474d047{row}: {keys=3140998440, #a7cc5745=0, ?stateFlags=1, #69e24cfe=0, #9607f9af=0} |
| Persistence | time | ROAM | `/#c8893d05` | 1 |  |  | 10 -> 14 |
| Persistence | time | ROAM | `/#fb8c5018` | 1 |  |  | 43 -> 52 |
| Persistence | time | ROAM | `/#ae65d6cb` | 1 |  |  | 37 -> 16 |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  | 1 |  | /#09244cb9[#179de28f=18cb589d]/#179de28f: 415979677 (0x18cb589d) |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` |  | 1 |  | /#09244cb9[#179de28f=18cb589d]/#2777c4ad: true |
| ContentTags | unlocks | FLOW | `[]/?TagId` |  | 1 | 2 | [?TagId=0x5d266d88]/?TagId: "0x5d266d88" |
| ContentTags | unlocks | FLOW | `[]/#c4a17a2d` |  | 1 | 2 | [?TagId=0x5d266d88]/#c4a17a2d: 0 |
| ContentTags | unlocks | FLOW | `[]/#75ccd129` |  | 1 | 2 | [?TagId=0x5d266d88]/#75ccd129: 0 |
| Discovery | world state | FLOW | `/?FlagState[]/Name` |  | 2 |  | /?FlagState[Name=0x5e20ff85]/Name: "0x5e20ff85" |
| Discovery | world state | FLOW | `/?FlagState[]/?StateFlags` |  | 2 |  | /?FlagState[Name=0x5e20ff85]/?StateFlags: 64 |
| Discovery | world state | FLOW | `/?DiscoveryOrder[]` |  | 1 |  | /?DiscoveryOrder[+3]: "0x5e20ff85" |
| Discovery | world state | ROAM | `/Discovered[]` |  | 1 |  | /Discovered[+1]: "0x5e20ff85" |
| WorldEvents_2 | world state | FLOW | `/#948aee30[]` |  | 1 |  | /#948aee30[+123]: 12463654226892735872 |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}` |  | 1 | 4 | /?CooldownGroups{Names=4d542e0d}: {#3fe7456c=401131} |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 1 |  |  | /?CooldownGroups{Names=96c8a5c5}/#3fe7456c: 11835600 (0x00b498d0) -> 10284489 (0x009cedc9) |
| WorldEvents_2 | world state | ROAM | `/#4eaa5ba8{}` |  | 20 | 23 | 4eaa5ba8{#126c38b0=6cfa55b7,#3fe7456c=0002756b,Categories=1}: {#2db5fcdb=0} |
| WorldEvents_2 | world state | ROAM | `/#4355c489{}` |  | 3 |  | /#4355c489{#126c38b0=beffb303}: {#781a1d67=0, #da3b659a=1, #144f6d73=2} |
| NonInteractiveEvents | world state | ROAM | `/?InstanceCooldowns[]/$value` | 1 |  |  | /?InstanceCooldowns[$key=10f05dba]/$value: 14201131 (0x00d8b12b) -> 12650020 (0x00c10624) |
| NonInteractiveEvents | world state | ROAM | `/#c82b5cf9[]/$value` | 1 |  |  | /#c82b5cf9[$key=9132277961591328464]/$value: 17381036 (0x010936ac) -> 15829925 (0x00f18ba5) |
| Stats_2 | stats | PASS | `?IntData/#2494118a` | 1 |  |  | /?IntData/#2494118a.#00000000@story000: 0 -> 1 |
| Stats_2 | stats | FLOW | `?FloatData/#d3526971` | 2 |  |  | /?FloatData/#d3526971.#00000000@story000: 38.75 -> 38.809399 |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 2 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 1402904 (0x00156818) -> 2952263 (0x002d0c47) |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#25350e5c: 84875 (0x00014b8b) -> 99804 (0x000185dc) |
| Stats_2 | stats | ROAM | `#97232209/#b1779a3c` | 2 |  |  | /#97232209/#b1779a3c.#362c337e@story000: 919002 (0x000e05da) -> 2469074 (0x0025acd2) |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 1402904 (0x00156818) -> 2952263 (0x002d0c47) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 1644594 (0x00191832) -> 3194666 (0x0030bf2a) |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 2 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 1289456 (0x0013acf0) -> 2839528 (0x002b53e8) |
| Stats_2 | stats | ROAM | `#97232209/time` | 4 |  |  | /#97232209/time.#c357dc5a@#25350e5c: 675321 (0x000a4df9) -> 2225004 (0x0021f36c) |
| Stats_2 | stats | ROAM | `?FloatData/dist` | 6 |  |  | /?FloatData/dist.#c357dc5a@#25350e5c: 382.647888 -> 382.824646 |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 36 -> 56 |
| Stats_2 | stats | ROAM | `?IntData/#53f5b035` | 4 |  |  | /?IntData/#53f5b035.#00000000@#25350e5c: 0 -> 2 |
| Stats_2 | stats | ROAM | `?IntData/#8f831c79` | 2 |  |  | /?IntData/#8f831c79.walking@#25350e5c: 71 -> 72 |
| PlayerAppearance | player | FLOW | `[]/#cabbe057[]/#12f85293[]/Item` | 8 |  |  | [$key=0x072b3ff4]/#cabbe057[0]/#12f85293[4]/Item: "0xec8426cf" -> "0x1c2b2213" |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 5 -> 18374966859414961920 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#0a320cad` | 1 |  |  | [$key=0x072b3ff4]/#86a96822/#0a320cad: 0.071926 -> 0.0 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#1fb56dd2` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#1fb56dd2: 0.0 -> -1.714652191593956e+38 |
| ScriptFlow | flow | FLOW | `/#b1c573d9/#e528edb8[]/Id` |  | 14 |  | /#b1c573d9/#e528edb8[Id=8fd464e6]/Id: -1881905946 (0x8fd464e6) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 6 | 14 | /#b1c573d9/#aabfe8db[Id=9d7450b2]/Id: -1653321550 (0x9d7450b2) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 6 | 14 | /#b1c573d9/#aabfe8db[Id=9d7450b2]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` |  | 6 | 14 | /#b1c573d9/#aabfe8db[Id=9d7450b2]/#7c27f103: 0 |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?ArticleId` |  | 3 |  | /#fd98f03c[?ArticleId=0x3d6f22d2]/?ArticleId: "0x3d6f22d2" |
| ScriptNewsApp | phone / messages | ROAM | `/#fd98f03c[]/?postFlags` |  | 3 |  | /#fd98f03c[?ArticleId=0x3d6f22d2]/?postFlags: 0 |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/?PostId` | 4 |  |  | /#480afae2[715]/?PostId: "0x00000000" -> "0x6f4ad702" |
| ScriptSocialMedia | phone / messages | ROAM | `/#58dbe7f0[]/?PostIndex` |  | 4 |  | /#58dbe7f0[?PostIndex=1735]/?PostIndex: 1735 |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Hash` | 113 |  |  | /#2c453141[813]/Hash: 0 -> -269761744 (0xefebc330)  <text "Saw some markings on the road here, feel like you told me about them o"> |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Status` | 113 |  |  | /#2c453141[813]/Status: 0 -> 1056784 (0x00102010) |
| ScriptTextMessage | phone / messages | FLOW | `/#9f05e695[]/Hash` | 16 |  |  | /#9f05e695[0]/Hash: 34543627 (0x020f180b) -> 1467963590 (0x577f58c6) |
| ScriptCellphoneSim | phone / messages | FLOW | `/#30aa3b16[]/#553929af` | 2 |  |  | /#30aa3b16[?SimId=0x87435872]/#553929af: "0x020f180b" -> "0x577f58c6" |
| ScriptCellphoneSim | phone / messages | FLOW | `/#3c6eac0e[]/?ContactId` |  | 9 |  | /#3c6eac0e[?ContactId=29778443]/?ContactId: 695698499 (0x29778443) |
| ScriptCellphoneSim | phone / messages | FLOW | `/#3c6eac0e[]/#6c35465f[]` |  | 18 |  | /#3c6eac0e[?ContactId=29778443]/#6c35465f[0]: "0x87435872" |
| ScriptCellphoneSim | phone / messages | FLOW | `/#3c6eac0e[]/#26ca8c5c` |  | 9 |  | /#3c6eac0e[?ContactId=29778443]/#26ca8c5c: false |
| ScriptCellphoneSim | phone / messages | ROAM | `/#30aa3b16[]/#11b4931e` | 1 |  |  | /#30aa3b16[?SimId=0x87435872]/#11b4931e: 10 -> 26 |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563705817 (0x5d3441d9) -> 1563720736 (0x5d347c20) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1565088122 (0x5d49597a) -> 1565103019 (0x5d4993ab) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#168792d9` | 1 |  |  | 0 -> 3 |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563705817 (0x5d3441d9) -> 1563720736 (0x5d347c20) |
| ScriptCharacterPhysique | player | ROAM | `/#211db048[]/#84e05b57` | 1 |  |  | /#211db048[0]/#84e05b57: 0 -> 1563715265 (0x5d3466c1) |
| ScriptCharacterPhysique | player | ROAM | `/#211db048[]/#eacdf214` | 1 |  |  | /#211db048[0]/#eacdf214: 0 -> 3 |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/Id` | 1 |  |  | /#a432f0fd[Character=0x00000000]/Id: "0x00000000" -> "0xbaebdc60" |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/?TimeLeft` | 1 |  |  | /#a432f0fd[Character=0x00000000]/?TimeLeft: 0 -> 2303262 (0x0023251e) |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/?IsBlocked` | 1 |  |  | /#a432f0fd[Character=0x00000000]/?IsBlocked: false -> true |
| ScriptTutorials | unlocks | ROAM | `/kdlmlsl[]/Id` |  | 1 |  | /kdlmlsl[Id=0x31cc08a2]/Id: "0x31cc08a2" |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/Id` |  | 2 |  | /#af556d70[Id=0x610ac10e]/Id: "0x610ac10e" |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/Flags` |  | 2 |  | /#af556d70[Id=0x610ac10e]/Flags: 65 |
| ScriptAmbientObjective | objective log | FLOW | `/#af556d70[]/State` |  | 2 |  | /#af556d70[Id=0x610ac10e]/State: 3 |
| ScriptAmbientObjective | objective log | FLOW | `/#94a3467d[]/Id` |  | 1 |  | /#94a3467d[Id=0x5e20ff85]/Id: "0x5e20ff85" |
| ScriptAmbientObjective | objective log | FLOW | `/#94a3467d[]/?CompletedTasks` |  | 1 |  | /#94a3467d[Id=0x5e20ff85]/?CompletedTasks: 0 |
| ScriptAmbientObjective | objective log | ROAM | `/#af556d70[]/#a7840733` | 4 | 2 |  | /#af556d70[Id=0x0827422f]/#a7840733: 1641 -> 2669 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$x` | 1 |  |  | -2353.259766 -> -2347.28418 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$y` | 1 |  |  | -5534.998047 -> -5533.99707 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$z` | 1 |  |  | 7.131283 -> 7.006624 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563705817 (0x5d3441d9) -> 1563720736 (0x5d347c20) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796164119 (0x6b0f4a17) -> 1796168764 (0x6b0f5c3c) |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/#ea0ddfb4` |  | 1 |  | /#7ed0c5af[#ea0ddfb4=0x610ac10e]/#ea0ddfb4: "0x610ac10e" |
| ScriptGameCompletion | completion | PASS | `/#7ed0c5af[]/?CompletionType` |  | 1 |  | /#7ed0c5af[#ea0ddfb4=0x610ac10e]/?CompletionType: 2 |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/?HashId` |  | 5 | 4 | /#fe1d55ef[-0]/?HashId: -41919198 (0xfd805d22) |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/Progress` |  | 5 | 4 | /#fe1d55ef[-0]/Progress: 0.213968 |
| ScriptTemperament | player | ROAM | `/#e333f7bf/#8dfb2ce6` | 1 |  |  | 967 -> 2457 |

## edited line -> after two forced posts (flow)
no pass; 96 s; forced: 9A9828EC completed, 941FF956 (the Gear Up outcome node) option1

| block | category | tag | field class | ~ | + | - | example |
|---|---|---|---|---|---|---|---|
| SimpleVariables | time | ROAM | `/#c8893d05` | 1 |  |  | 14 -> 15 |
| SimpleVariables | time | ROAM | `/#fb8c5018` | 1 |  |  | 52 -> 8 |
| SimpleVariables | time | ROAM | `/#ae65d6cb` | 1 |  |  | 16 -> 59 |
| Inventory_2 | inventory / money | FLOW | `/?Inventories[]/#9098d12e/?EquippedFlags[]` | 6 |  |  | entories[?InventoryId=c0000003]/#9098d12e/?EquippedFlags[13]: true -> false |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}/?NumClaims` | 12 |  |  | ventoryId=c0000002]/#767f4a33{#1234eb01=9a14ea5d}/?NumClaims: 7 -> 4 |
| Inventory_2 | inventory / money | ROAM | `/?Inventories[]/#767f4a33{}` |  | 6 | 2 | ntories[?InventoryId=c0000003]/#767f4a33{#1234eb01=bc302a01}: {?NumClaims=1} |
| UnlockInfo_2_0 | unlocks | FLOW | `{}/#d681b464` | 2 |  |  | {#c17a88eb=298f1645}/#d681b464: 0 -> 2 |
| UnlockInfo_2_0 | unlocks | FLOW | `{}` |  | 3 |  | {#c17a88eb=5e3316e5}: {#d681b464=14} |
| UnlockInfo_2_1 | unlocks | FLOW | `{}/#d681b464` | 2 |  |  | {#c17a88eb=d5998d92}/#d681b464: 0 -> 2 |
| UnlockInfo_2_1 | unlocks | FLOW | `{}` |  | 1 |  | {#c17a88eb=e685e32f}: {#d681b464=14} |
| PlayerPed | player | ROAM | `/Position/$x` | 1 |  |  | -2347.28418 -> -2352.998047 |
| PlayerPed | player | ROAM | `/Position/$y` | 1 |  |  | -5533.99707 -> -5534.138672 |
| PlayerPed | player | ROAM | `/Position/$z` | 1 |  |  | 7.006624 -> 6.998034 |
| RadioStations | world state | ROAM | `/#1d8112f1[]` | 1 |  |  | /#1d8112f1[85]: 0 -> 1 |
| RadioStations | world state | ROAM | `/#b850c717[]/?HistorySpace[]` |  | 60 | 12 | /#b850c717[1]/?HistorySpace[-0]: 2938877379 (0xaf2bb5c3) |
| RadioStations | world state | ROAM | `/RadioStations[]/#8460e9aa` | 20 |  |  | /RadioStations[#8df2d2fd=f3992334]/#8460e9aa: 1483412163 (0x586b12c3) -> 1453851646 (0x56a803fe) |
| RadioStations | world state | ROAM | `/RadioStations[]/#552dcc09` | 23 |  |  | /RadioStations[#8df2d2fd=f3992334]/#552dcc09: 0.286269 -> 0.154757 |
| RadioStations | world state | ROAM | `/RadioStations[]/#59d49364[]/?HistorySpace[]` | 11 | 46 | 23 | fd=f3992334]/#59d49364[#2a02e6b1=2be42a81]/?HistorySpace[+0]: 3821360450 (0xe3c55542) |
| RadioStations | world state | ROAM | `/RadioStations[]/#b04c93ed/?HistorySpace[]` | 125 | 25 | 23 | RadioStations[#8df2d2fd=f3992334]/#b04c93ed/?HistorySpace[0]: 2297765791 (0x88f51f9f) -> 2297765787 (0x88f51f9b) |
| RadioStations | world state | ROAM | `/RadioStations[]/#e935988b` | 3 |  |  | /RadioStations[#8df2d2fd=0d1d1def]/#e935988b: 1504683446 (0x59afa5b6) -> 736373377 (0x2be42a81) |
| Vehicles | vehicles | ROAM | `[]/crc` | 1 |  |  | [id=210b460c]/crc: 2669512128 (0x9f1d85c0) -> 1295592945 (0x4d392df1) |
| Vehicles | vehicles | ROAM | `[]/bytes[]` | 4 |  |  | [id=210b460c]/bytes[814]: 0 -> 168 |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/?saveParams[]/$type` |  | 2 |  | nges[?challengeId=0xa976680f]/#b7440b46/?saveParams[0]/$type: 3423802967 (0xcc131657) |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/?saveParams[]/score` |  | 2 |  | nges[?challengeId=0xa976680f]/#b7440b46/?saveParams[0]/score: 3 |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/?saveParams[]/sourceId/#f489d8ba` |  | 2 |  | geId=0xa976680f]/#b7440b46/?saveParams[0]/sourceId/#f489d8ba: "0xa1a4b648" |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/?saveParams[]/sourceId/?ItemId` |  | 2 |  | engeId=0xa976680f]/#b7440b46/?saveParams[0]/sourceId/?ItemId: "0x8d42de3f" |
| Challenges | stats | FLOW | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/?saveParams[]/sourceId/#24d122e8` |  | 2 |  | geId=0xa976680f]/#b7440b46/?saveParams[0]/sourceId/#24d122e8: "0x5b5eeffe"  <name story000> |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/$type` | 5 |  |  | 7]/?savedChallenges[?challengeId=0x73049a44]/#b7440b46/$type: "0x209f39e2"  <name NULL> -> 3423802967 (0xcc131657) |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/score` |  | 4 |  | 7]/?savedChallenges[?challengeId=0x73049a44]/#b7440b46/score: 3 |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/#f489d8ba` |  | 4 |  | lenges[?challengeId=0x73049a44]/#b7440b46/sourceId/#f489d8ba: "0xa1a4b648" |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/?ItemId` |  | 4 |  | allenges[?challengeId=0x73049a44]/#b7440b46/sourceId/?ItemId: "0x8d42de3f" |
| Challenges | stats | ROAM | `/#0d01aa6b[]/?savedChallenges[]/#b7440b46/sourceId/#24d122e8` |  | 4 |  | lenges[?challengeId=0x73049a44]/#b7440b46/sourceId/#24d122e8: "0x5b5eeffe"  <name story000> |
| Collectibles_2 | world state | FLOW | `/#a474d047{}` |  | 1 | 1 | /#a474d047{row}: {keys=3140998440, #a7cc5745=0, ?stateFlags=0, #69e24cfe=0, #9607f9af=0} |
| Persistence | time | ROAM | `/#c8893d05` | 1 |  |  | 14 -> 15 |
| Persistence | time | ROAM | `/#fb8c5018` | 1 |  |  | 52 -> 8 |
| Persistence | time | ROAM | `/#ae65d6cb` | 1 |  |  | 16 -> 59 |
| Audio | world state | ROAM | `/#09244cb9[]/#179de28f` |  |  | 1 | /#09244cb9[#179de28f=18cb589d]/#179de28f: 415979677 (0x18cb589d) |
| Audio | world state | ROAM | `/#09244cb9[]/#2777c4ad` | 1 |  | 1 | /#09244cb9[#179de28f=18cb589d]/#2777c4ad: true |
| WorldEvents_2 | world state | FLOW | `/#4355c489{}/#144f6d73` | 1 |  |  | /#4355c489{#126c38b0=f845ef03}/#144f6d73: 1 -> 2 |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}` |  |  | 1 | /?CooldownGroups{Names=efb0e07b}: {#3fe7456c=78304} |
| WorldEvents_2 | world state | ROAM | `/?CooldownGroups{}/#3fe7456c` | 1 |  |  | /?CooldownGroups{Names=96c8a5c5}/#3fe7456c: 10284489 (0x009cedc9) -> 10189696 (0x009b7b80) |
| WorldEvents_2 | world state | ROAM | `/#4eaa5ba8{}` |  | 9 | 20 | 4eaa5ba8{#126c38b0=f0c03f9d,#3fe7456c=01afacb0,Categories=2}: {#2db5fcdb=0} |
| WorldEvents_2 | world state | ROAM | `/#4355c489{}` |  | 2 | 3 | /#4355c489{#126c38b0=beffb303}: {#781a1d67=0, #da3b659a=1, #144f6d73=2} |
| NonInteractiveEvents | world state | FLOW | `/?InstanceCooldowns[]/$key` |  | 2 |  | /?InstanceCooldowns[$key=4040a19f]/$key: 1077977503 (0x4040a19f) |
| NonInteractiveEvents | world state | ROAM | `/?InstanceCooldowns[]/$value` | 1 | 2 |  | /?InstanceCooldowns[$key=10f05dba]/$value: 12650020 (0x00c10624) -> 12555227 (0x00bf93db) |
| NonInteractiveEvents | world state | ROAM | `/#c82b5cf9[]/$value` | 1 |  |  | /#c82b5cf9[$key=9132277961591328464]/$value: 15829925 (0x00f18ba5) -> 15735132 (0x00f0195c) |
| Stats_2 | stats | FLOW | `?FloatData/#d3526971` | 2 |  |  | /?FloatData/#d3526971.#00000000@story000: 38.809399 -> 38.866543 |
| Stats_2 | stats | FLOW | `?IntData/#a1a4b648` | 3 |  |  | /?IntData/#a1a4b648.#00000000@story000: 0 -> 4 |
| Stats_2 | stats | ROAM | `#97232209/#18de1a0f` | 2 |  |  | /#97232209/#18de1a0f.#8870468e@#25350e5c: 2952263 (0x002d0c47) -> 3048624 (0x002e84b0) |
| Stats_2 | stats | ROAM | `#97232209/#24b5dd5e` | 1 |  |  | /#97232209/#24b5dd5e.#00000000@story000: 1003286 (0x000f4f16) -> 1648770 (0x00192882) |
| Stats_2 | stats | ROAM | `#97232209/#90739940` | 2 |  |  | /#97232209/#90739940.#00000000@#25350e5c: 99804 (0x000185dc) -> 100804 (0x000189c4) |
| Stats_2 | stats | ROAM | `#97232209/#b1779a3c` | 2 |  |  | /#97232209/#b1779a3c.#362c337e@story000: 2469074 (0x0025acd2) -> 2564845 (0x002722ed) |
| Stats_2 | stats | ROAM | `#97232209/#cfd9cb65` | 2 |  |  | /#97232209/#cfd9cb65.healthy@#25350e5c: 2952263 (0x002d0c47) -> 3048624 (0x002e84b0) |
| Stats_2 | stats | ROAM | `#97232209/#d971ee40` | 1 |  |  | /#97232209/#d971ee40.#00000000@story000: 3194666 (0x0030bf2a) -> 3290437 (0x00323545) |
| Stats_2 | stats | ROAM | `#97232209/#fcf37417` | 2 |  |  | /#97232209/#fcf37417.#00000000@#25350e5c: 2839528 (0x002b53e8) -> 2935299 (0x002cca03) |
| Stats_2 | stats | ROAM | `#97232209/time` | 4 |  |  | /#97232209/time.#c357dc5a@#25350e5c: 2225004 (0x0021f36c) -> 2319322 (0x002363da) |
| Stats_2 | stats | ROAM | `?FloatData/dist` | 6 |  |  | /?FloatData/dist.#c357dc5a@#25350e5c: 382.824646 -> 382.647888 |
| Stats_2 | stats | ROAM | `?IntData/#3d76f5fa` | 1 |  |  | /?IntData/#3d76f5fa.#00000000@story000: 56 -> 49 |
| Stats_2 | stats | ROAM | `?IntData/#53f5b035` | 4 |  |  | /?IntData/#53f5b035.#00000000@#25350e5c: 2 -> 0 |
| Stats_2 | stats | ROAM | `?IntData/#8f831c79` | 2 |  |  | /?IntData/#8f831c79.walking@#25350e5c: 72 -> 71 |
| PlayerAppearance | player | FLOW | `[]/#cabbe057[]/#12f85293[]/Item` | 8 |  |  | [$key=0x072b3ff4]/#cabbe057[0]/#12f85293[4]/Item: "0x1c2b2213" -> "0xec8426cf" |
| PlayerAppearance | player | ROAM | `[]/#6a7e136d` | 1 |  |  | [$key=0x072b3ff4]/#6a7e136d: "0x9d26590d" -> "0x89db5aec" |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#f81f6a06` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#f81f6a06: 18374966859414961920 -> 28 |
| PlayerAppearance | player | ROAM | `[]/#86a96822/#1fb56dd2` | 2 |  |  | [$key=0x072b3ff4]/#86a96822/#1fb56dd2: -1.714652191593956e+38 -> 0.0 |
| PlayerAppearance | player | ROAM | `[]/#3d5b2169[]/#2fac2352` | 4 |  |  | [$key=0x072b3ff4]/#3d5b2169[$key=0x186c51d3]/#2fac2352: 82258 (0x00014152) -> 84935 (0x00014bc7) |
| PlayerAppearance | player | ROAM | `[]/#3d5b2169[]/#2e28c832` | 4 |  |  | [$key=0x072b3ff4]/#3d5b2169[$key=0x186c51d3]/#2e28c832: 82258 (0x00014152) -> 84935 (0x00014bc7) |
| ScriptFlow | flow | FLOW | `/#b1c573d9/#e528edb8[]/Id` |  | 3 |  | /#b1c573d9/#e528edb8[Id=8296e0a4]/Id: -2104041308 (0x8296e0a4) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/Id` |  | 8 | 3 | /#b1c573d9/#aabfe8db[Id=941ff956]/Id: -1809843882 (0x941ff956) |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/ActivationCount` |  | 8 | 3 | /#b1c573d9/#aabfe8db[Id=941ff956]/ActivationCount: 1 |
| ScriptFlow | flow | ROAM | `/#b1c573d9/#aabfe8db[]/#7c27f103` |  | 8 | 3 | /#b1c573d9/#aabfe8db[Id=941ff956]/#7c27f103: 0 |
| ScriptSocialMedia | phone / messages | ROAM | `/#480afae2[]/?PostId` | 1 |  |  | /#480afae2[411]/?PostId: "0x00000000" -> "0x22a04629" |
| ScriptSocialMedia | phone / messages | ROAM | `/#58dbe7f0[]/?PostIndex` |  | 1 |  | /#58dbe7f0[?PostIndex=412]/?PostIndex: 412 |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Status` | 28 |  |  | /#2c453141[814]/Status: 1056784 (0x00102010) -> 1052688 (0x00101010) |
| ScriptTextMessage | phone / messages | FLOW | `/#2c453141[]/Hash` | 99 |  |  | /#2c453141[2682]/Hash: 75522334 (0x0480611e)  <text "What?"> -> -406858819 (0xe7bfd3bd) |
| ScriptTextMessage | phone / messages | FLOW | `/#9f05e695[]/Hash` | 2 |  |  | /#9f05e695[1]/Hash: -1508767476 (0xa612090c) -> -394322467 (0xe87f1ddd) |
| ScriptCellphoneSim | phone / messages | ROAM | `/#30aa3b16[]/#11b4931e` | 1 |  |  | /#30aa3b16[?SimId=0x87435872]/#11b4931e: 26 -> 10 |
| ScriptCharacterPhysique | player | ROAM | `/#149f1b42/#119dc4e7` | 1 |  |  | 1563720736 (0x5d347c20) -> 1563721738 (0x5d34800a) |
| ScriptCharacterPhysique | player | ROAM | `/#539625d9[]/#84e05b57` | 2 |  |  | /#539625d9[#dc34ebfa=9]/#84e05b57: 1565103019 (0x5d4993ab) -> 1565104034 (0x5d4997a2) |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#168792d9` | 1 |  |  | 3 -> 0 |
| ScriptCharacterPhysique | player | ROAM | `/#6e3c5198/#119dc4e7` | 1 |  |  | 1563720736 (0x5d347c20) -> 1563721738 (0x5d34800a) |
| ScriptCharacterPhysique | player | ROAM | `/#211db048[]/#84e05b57` | 1 |  |  | /#211db048[0]/#84e05b57: 1563715265 (0x5d3466c1) -> 0 |
| ScriptCharacterPhysique | player | ROAM | `/#211db048[]/#eacdf214` | 1 |  |  | /#211db048[0]/#eacdf214: 3 -> 0 |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/Id` | 1 |  |  | /#a432f0fd[Character=0x00000000]/Id: "0xbaebdc60" -> "0x00000000" |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/?TimeLeft` | 1 |  |  | /#a432f0fd[Character=0x00000000]/?TimeLeft: 2303262 (0x0023251e) -> 0 |
| ScriptEntityInteraction | world state | FLOW | `/#a432f0fd[]/?IsBlocked` | 1 |  |  | /#a432f0fd[Character=0x00000000]/?IsBlocked: true -> false |
| ScriptTutorials | unlocks | FLOW | `/#f97544d0[]/Id` |  | 1 | 1 | /#f97544d0[Id=0x87be3f7f]/Id: "0x87be3f7f" |
| ScriptTutorials | unlocks | ROAM | `/kdlmlsl[]/Id` |  |  | 1 | /kdlmlsl[Id=0x31cc08a2]/Id: "0x31cc08a2" |
| ScriptAmbientObjective | objective log | ROAM | `/#af556d70[]/#a7840733` | 6 |  |  | /#af556d70[Id=0x0827422f]/#a7840733: 2669 -> 1641 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?CharacterHash` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?CharacterHash: 120274932 (0x072b3ff4) |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?OutfitName` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?OutfitName: 0 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#477567c0` |  | 1 |  | /#b77ca06f[?OutfitName=0]/#477567c0: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?ReplaceAll` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?ReplaceAll: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/Slot` |  | 1 |  | /#b77ca06f[?OutfitName=0]/Slot: 2 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#8eb9f985` |  | 1 |  | /#b77ca06f[?OutfitName=0]/#8eb9f985: 0 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#2bc9c355` |  | 1 |  | /#b77ca06f[?OutfitName=0]/#2bc9c355: true |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/#de26ece4` |  | 1 |  | /#b77ca06f[?OutfitName=0]/#de26ece4: 2 |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?KitHash` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?KitHash: "0x00000000" |
| ScriptAppearanceDirector | player | ROAM | `/#b77ca06f[]/?HashState` |  | 1 |  | /#b77ca06f[?OutfitName=0]/?HashState: "0x44e21c90"  <name base> |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$x` | 1 |  |  | -2347.28418 -> -2352.998047 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$y` | 1 |  |  | -5533.99707 -> -5534.138672 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/?LastSavePosition/$z` | 1 |  |  | 7.006624 -> 6.998034 |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#98775f68` | 1 |  |  | 1563720736 (0x5d347c20) -> 1563721738 (0x5d34800a) |
| ScriptInitialSpawn | player | ROAM | `/#dee94c27/#ebeb1c7f` | 1 |  |  | 1796168764 (0x6b0f5c3c) -> 1796184794 (0x6b0f9ada) |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/?HashId` |  | 4 | 1 | /#fe1d55ef[?HashId=e907aedf]/?HashId: -385372449 (0xe907aedf) |
| ScriptCachedTimer | time | ROAM | `/#fe1d55ef[]/Progress` | 1 | 4 | 1 | /#fe1d55ef[?HashId=e907aedf]/Progress: 0.966383 |
| ScriptTemperament | player | ROAM | `/#e333f7bf/#8dfb2ce6` | 1 |  |  | 2457 -> 2601 |


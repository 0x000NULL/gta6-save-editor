# behavtable: per-type behaviour table from code (offline, 2026-12-02)

Status 2026-12-03: still holds. The table is flowfacts.json `nodeTypes[t].exec` (R14) and reaches the Runner of
REPO/storyskip.js through storyflow.json. The runner it scored predicted the first live pass exactly (FLOW.md 'Live
tests 2026-12-02', step 1); live, texts did not deliver by themselves and timers waited for player control. The open
points at the end are still open (FLOW.md 'Not solved'). SP (the research scratch folder) is now H:/GTA6/research-scratch.

Goal: replace the "types seen waiting in saves" list with a table read from each type's Execute code, and use it in
`runner_sim.py`. Everything here was read from the VM listings (`SP/re-vm/flow.asm` = 17ca1d94, `big.asm` = 08d17348,
`SP/wf1/scripts/0e8e47d1.asm`). Statuses: **code** = read in the listing; **check** = also tested against data.
Nothing here was re-checked by an independent verifier yet.

Tools (stdlib only):
- `behavtable_exec.py <SP> [--show] [--json out] [--type 8ea8f71f]` reads Table A (`SP/wf1/branch/behaviours.json`), finds
  each behaviour's Execute body and lists the commands it builds (T15867 PostEvent{port, kind}, T22700 Deferred,
  T5640 Delay{ms}, T26171 / T4476, the T26027 helpers f_5473e0 / f_547440 / f_54755b) and the natives it calls.
  Output: `SP/wf1/behavtable/exec.json`, `exec.txt`.
- `flowfacts_build.py` now imports it, adds hand readings (`EXEC_HAND`), writes `nodeTypes[t].exec`
  `{mode, ports, rule, kind1, shape, entry, commands}`, a `components` table and the decoded rule R12 to `flowfacts.json`.
- `behavtable_check.py <SP>`: every node ever seen active vs the table (see 4).
- `runner_sim.py` reads `flowfacts.json` exec (no learnt list); new commands `newgame`, `saves`; options `--nobeh`,
  `--elapsed SECS`, `--opengates`.

## 1. Two Execute shapes (code)

- **simple** (146 behaviours, Execute = the class's own wrapper, e.g. cda832e2 `17ca1d94:f_106867`): wrapper calls typed
  slot 6 and builds `PostEvent(node, port = v6(), kind 0)` at 0x1068c5 (`ldarg.2; ldloc.1; push 0; newstruct T15867`).
  So every simple type posts its port and EXITS in the tick it was activated (unless the executor holds it, section 2).
  All 134 such wrappers build T15867 + T10533 (already ran) + T23885 (bad data cast). 12 wrappers build **T4869 {node,
  task}** instead (async: an async state machine, `08d17348:f_1c13a2`), e.g. 17ccc125 award `f_1f2776`, d711b90e `f_1ebc44`:
  the port is posted when the task ends. None of the async types was ever seen active.
- **stateful** (base 08d17348:T26027, Execute = `f_547341`, which calls `T26027.s7`): direct T26027 children
  (T4883 content, T3608 texts) have OnExecute in slot 7; children of a typed generic base have it in typed slot 13
  (slot 7 = thunk). Commands as listed in content.md section 1.

## 2. The executor hold rule (code; 08d17348)

`f_7a5b67(executor, id, out pending, out bit5)` and its inlined copy in `T12027.v11 f_8d6f23` (0x8d70b7..0x8d718b):
```
entry = (executor+176).s6().TryGetValue(id)          // runner's ActiveNode dictionary (T19552.s6 -> T23138.s4)
if !entry or (entry.flags & 2) == 0: not held          // flag value 2 = "runnable": ctor sets it; T26027 types: = s11
bit5 = (executor+24).+8 byte && !(entry.desc.data is T17774 || (executor+24).+16 contains id)   // restricted mode
held = executor+128.TryGetValue(id)  /* Dictionary<int, T4815 set of unsatisfied component conditions> */  || bit5
held -> flags bit5 = bit5, bit0 = bit5 || pending.Count > 0, Execute is NOT run
```
`f_8d6f23` creates the behaviour and components (`f_25108f`), starts every component (`f_8d6e51` -> `T14883.s0` Start ->
`f_8d818a`), then applies the rule; `f_8d7f50` (the only caller of `T24330.s0`, 0x8d7fe8) checks `f_7a5b67` again.
`f_8d818a(executor, cond)`: cond = `{+0 key, +8 node id, +12 satisfied}` (T4668 = polled, +16 = re-poll ms, timer queue
executor+104; T16511 = event based, executor+120). Not satisfied -> key added to executor+128[id]. Satisfied -> key
removed; if the set is empty the entry is removed, bit 5 / bit 0 cleared and **Execute runs** (`call f_8d7f50` at 0x8d8a35),
then bit 4 (ran once). So components are an AND; a node with components is held until all of them hold.
Not traced: what object sits at executor+24 (the restricted mode) and when T26027.s11 is false.

## 3. Components (slot 4 = Start, code)

| component | uses | holds when | how |
|---|---|---|---|
| 8e38e8ea | 1169 | timer hours/minutes/seconds elapsed since Start | persistent timer T15724 (s2 progress >= 1.0 -> done), poll 2500 ms; paused -> poll 1000 ms. No node has a zero timer (422 <= 20 s, 454 <= 10 min, 293 longer) |
| b18b520f | 654 | player character == `character` | VI_GET_PLAYER_CHARACTER_HASH, event |
| 52b05455 | 547 | `#e18f4670` NOT in a set of its service | b6cb0ceb:T58.s25 Contains, events on add/remove; 22 distinct values, not named |
| bfbf7648 | 474 | entitlement `entitlementid` owned | _0x2C61FA994B5D7377, else subscribe |
| 54beaf53 | 373 | player inside `gameshapename` | VI_IS_POINT_IN_AREA(player coords), poll 2500/5000 |
| 1bb642a2 | 279 | in-game days/hours/minutes elapsed | T15724 + VI_GET_CLOCK_EPOCH_SECONDS, poll 2500 |
| 04d39f78 | 176 | token `contenttagid` PRESENT | _0xD0D3FDB70A5FEE95, event on token change (undefined enum value: T10686, never) |
| 915fdf59 | 160 | time spent outside `gameshapename` | persistent timer + VI_IS_POINT_IN_AREA |
| 3ca0f5d9 | 144 | service T20138 state (s0/s2/s8) | event; meaning not decoded |
| f3c54a39 | 50 | token `contenttagid` ABSENT | `_0xD0D3...; push 0; ceq` (0x22c638) |
| 1d7e06dc | 38 | clock within start..end hour:minute | GET_CLOCK_HOURS / MINUTES, poll 2500 |
| 3e86e6a0 | 28 | content `contentid` NOT running | T15439.s9(guid) null -> yes; foregroundonly: !T10992.s4; else T10992.s3 not in {1, 2}; poll 1000 |
| fa28d8ab | 1 | objective state | T22458.s18 / s0, poll 1000 |
| a2859f09 | 14 | enterprise status (enterpriseid, status, checkinverse) | _0xE7175C2A1C48FDFE(id, 6/8/9/10) |
Name check: joaat('contenttagid') = 6e4a88bf = the cda832e2 / fea4e5f0 token property (so the token property is named).
The two 8bc1ed56 nodes that stayed active live (20B74C80, 6D82277F) each carry one 3e86e6a0 with the same contentid
(store2.json `#b35dbac1` f22c0512; the GUID value in store2 is mis-decoded, lead L5, so the content is not identified).

## 4. What each type's Execute does (code) and the cross-check

Mode counts over the 164 types: instant 92, hold 28, wait 23, async 10, branch 5, soon 3, pass 1 (a46faa0e), merge 1,
and 1. Port rules of the types that answer at once with several ports (code):
- 8bc1ed56 `f_9b0fa`: `f_46c2cd(store, e9806307)` -> option2 iff found and true, else option1.
- cda832e2 `f_cca11`: option1 if the token is not a defined value of enum `48391b87:T2158` (`builtin[41].m5`), else
  option2 iff `_0xD0D3FDB70A5FEE95(token)`. The enum's value list was not read (open).
- 97c56bbe `f_4faa5`: option1 if character == 0; else get/create the persistent character and option2 iff
  `_0x39740738427EBD93(perschar)` (native not named).
- 933d1311 `f_21622`: `f_979d38(store, key +0, u8 value +4)` then continue (the save-diff reading is now code).
- 770aec34, 74a2f7b1: several constant ports, rule not read (1 node each).
Previously undecoded waiting types (code): a4a8db73 entity interaction -> completed (callback f_2c29aa posts
completed kind 0 on interaction events -261322194 / -414525413); 72d5b19e launches its contentids (T15439.s10) and posts
completed when they end; 5b5fb344 conversation -> pass / fail; 35a6102b social post action -> continue; b891afdc,
40836152, 5a8957fa, 9e78a805, f05743e8, e27bb851, 3d9916a2 (after creating the persistent character): PostEvent(0, kind 1)
holders; e49121b9 re-runs Execute every 1200 ms and never posts (holder); 8ea8f71f (0e8e47d1 f_39573a): completed at once
if the objective is already complete (T6287.s9) or has no instance, fail if failed (T6287.s10), else T26171 with kind-1
ports unlocked (data +0) / activated (data +1), later completed / fail; 2f5a98ef: Deferred on the comms scheduler T5607;
4920affc: unlockonly = 1 (all 4 nodes) -> T22555.s7(id, 1) and completed at once; 04d9f8ec: f_2e45fa(durationsecs), continue
at once. b72f3453: as content.md (publish stamp, poll 1200).

**Check** (`python behavtable_check.py <SP>`): 319 distinct nodes seen active (saves, lf-live, live rounds, console
listings): 248 are of a type the code says stays (wait / hold / soon / content), 71 are of an instant type but carry
components (held, rule 2), **0 contradictions** (no instant-type node without components was ever seen active).

Full table (generated from flowfacts.json):

| type | nodes | seen active | with comps | shape | mode | exit ports | kind-1 ports | Execute entry | commands found / rule |
|---|---|---|---|---|---|---|---|---|---|
| a46faa0e | 3388 | 69 | 2261 | simple | pass | continue | - | 17ca1d94:f_dec30 | typed v6 returns continue; runner pass-through without components |
| 599aa6bd | 1616 | 20 | 524 | stateful | soon | continue | - | 17ca1d94:f_2e0f5 | delivery scheduler; 0c00c098=1 (2 nodes): the player must read; Deferred , Delay ms=1200, PostEvent port=continue kind=0 |
| d65a6753 | 1205 | 0 | 135 | stateful | merge | continue | - | 08d17348:f_3b084f | library behaviour (runner rules R7 / R8); PostEvent port=0 kind=3, PostEvent port=continue kind=3, T6282  |
| 1868b8dd | 746 | 13 | 73 | stateful | and | continue | - | 08d17348:f_58fb06 | library behaviour (runner rules R7 / R8); PostEvent port=0 kind=2, PostEvent port=continue kind=0, T6282  |
| 8ea8f71f | 498 | 15 | 81 | stateful | wait | completed fail | unlocked activated | 0e8e47d1:f_39573a | objective completed / failed (T6287); completed at once if already complete or no instance; Deferred , PostEvent port=? kind=0, Wait+kind1  |
| 35d4c724 | 402 | 76 | 18 | stateful | wait | - | - | 17ca1d94:f_14831b | Deferred / Delay: waits for an event (see findings); Deferred , PostEvent port=0 kind=0 |
| cb534cdb | 353 | 3 | 118 | stateful | wait | option1 option2 option3 fail | received | 17ca1d94:f_20d45e | player reply; received kind 1 on delivery (self), read kind 1; Deferred , Delay ms=2400, PostEvent port=fail kind=0, PostEvent port=option1 kind=0, PostEvent port=option2 kind=0, PostEvent port=option3 kind=0, Retry+kind1 , Wait+kind1  |
| 17ccc125 | 340 | 0 | 62 | simple | async | - | - | 17ca1d94:f_28fc26 | port computed at run time |
| fea4e5f0 | 314 | 0 | 12 | simple | instant | continue | - | 17ca1d94:f_18390d | typed v6 returns a constant port |
| 23bc0e20 | 258 | 3 | 0 | stateful | wait | continue | - | 17ca1d94:f_26b963 | Deferred / Delay: waits for an event (see findings); Deferred , PostEvent port=continue kind=0 |
| b4be0e40 | 244 | 0 | 21 | simple | instant | continue | - | 17ca1d94:f_7712e | typed v6 returns a constant port |
| b72f3453 | 234 | 7 | 75 | stateful | soon | continue | - | 17ca1d94:f_20f34a | post publish stamp T26045.s6, polled 1.2 s; 0c00c098=1: the player must view; Deferred , Delay ms=1200, PostEvent port=continue kind=0 |
| 835d31c9 | 217 | 0 | 21 | simple | instant | continue | - | 17ca1d94:f_9ee25 | typed v6 returns a constant port |
| dd87b432 | 196 | 23 | 3 | stateful | hold | - | - | 17ca1d94:f_2138d7 | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 2f5a98ef | 188 | 1 | 87 | stateful | wait | - | - | 17ca1d94:f_29d4cd | Deferred / Delay: waits for an event (see findings); Deferred  |
| dc632779 | 155 | 29 | 18 | stateful | hold | - | - | 17ca1d94:f_115f5d | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 3ebc1e63 | 143 | 0 | 27 | stateful | wait | continue | - | 17ca1d94:f_2be4ec | Deferred / Delay: waits for an event (see findings); Deferred , PostEvent port=continue kind=0 |
| 5ccd7730 | 141 | 9 | 10 | stateful | wait | - | - | 17ca1d94:f_14831b | Deferred / Delay: waits for an event (see findings); Deferred , PostEvent port=0 kind=0 |
| f5daaedb | 124 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_e54c9 | typed v6 returns a constant port |
| 97d8d62d | 113 | 0 | 3 | simple | instant | continue | - | 17ca1d94:f_861d7 | typed v6 returns a constant port |
| 2b21ea5e | 111 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_d8754 | typed v6 returns a constant port |
| 31108767 | 100 | 8 | 16 | stateful | hold | - | - | 17ca1d94:f_12933d | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 96a83813 | 88 | 0 | 7 | simple | instant | continue | - | 17ca1d94:f_21695 | typed v6 returns a constant port |
| fe2a2aaf | 87 | 0 | 4 | stateful | instant | continue | - | 17ca1d94:f_548f | posts kind 0 at once; PostEvent port=continue kind=0 |
| 587765de | 83 | 0 | 1 | stateful | instant | - | - | 17ca1d94:f_14831b | switches its content on and ends (no outputs); Deferred , PostEvent port=0 kind=0 |
| cda832e2 | 80 | 0 | 34 | simple | branch | option1 option2 | - | 17ca1d94:f_cca11 | option2 iff token 6e4a88bf is a defined value of enum 48391b87:T2158 (builtin[41].m5) and present (_0xD0D3FDB70A5FEE95) |
| 5b5fb344 | 79 | 2 | 36 | stateful | wait | fail pass | - | 17ca1d94:f_2276e5 | Deferred / Delay: waits for an event (see findings); Deferred , PostEvent port=fail kind=0, PostEvent port=pass kind=0 |
| 8bc1ed56 | 69 | 2 | 9 | simple | branch | option1 option2 | - | 17ca1d94:f_9b0fa | option2 iff flag e9806307 is stored and true (f_46c2cd on ScriptContentPersistent) |
| 3b9bf9ea | 67 | 0 | 28 | stateful | wait | continue | - | 17ca1d94:f_1728db | Deferred / Delay: waits for an event (see findings); Delay ms=1200, PostEvent port=continue kind=0 |
| 6ed50404 | 65 | 0 | 10 | simple | instant | continue | - | 17ca1d94:f_1fd7e | typed v6 returns a constant port |
| 9fbbadd6 | 62 | 0 | 6 | stateful | instant | continue | - | 17ca1d94:f_1e8934 | blocking=0 on all 62 nodes; Deferred , PostEvent port=continue kind=0 |
| 61a532d5 | 62 | 0 | 1 | simple | async | - | - | 17ca1d94:f_26769d | port computed at run time |
| ce3f7634 | 58 | 0 | 9 | stateful | hold | - | - | 17ca1d94:f_16310f | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 86ea4bc7 | 54 | 6 | 1 | stateful | hold | - | - | 17ca1d94:f_f3b5f | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 0a09362e | 54 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_fa0de | typed v6 returns a constant port |
| 72d5b19e | 52 | 5 | 2 | stateful | wait | completed | - | 17ca1d94:f_2def58 | launches its contentids (T15439.s10, callback f_2ded85); completed kind 0 when they end; Deferred  |
| cb860fb0 | 45 | 0 | 0 | stateful | hold | - | - | 08d17348:f_4e19cc | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| e3f0759d | 43 | 6 | 0 | stateful | hold | - | - | 17ca1d94:f_23d3b | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 9d0a8bb4 | 41 | 0 | 0 | simple | instant | continue | - | 08d17348:f_1b3ffd | typed v6 returns a constant port |
| 49269997 | 40 | 1 | 29 | stateful | wait | option1 fail | received | 17ca1d94:f_20d45e | player reply; received kind 1 on delivery (self); Deferred , Delay ms=2400, PostEvent port=fail kind=0, PostEvent port=option1 kind=0, PostEvent port=option2 kind=0, PostEvent port=option3 kind=0, Retry+kind1 , Wait+kind1  |
| b23d2090 | 39 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_cd2d | typed v6 returns a constant port |
| 16a2ba4b | 39 | 0 | 0 | stateful | wait | - | - | 17ca1d94:f_14831b | Deferred / Delay: waits for an event (see findings); Deferred , PostEvent port=0 kind=0 |
| dd9259e4 | 37 | 0 | 2 | simple | instant | continue | - | 08d17348:f_56afd3 | typed v6 returns a constant port |
| 87876b39 | 34 | 0 | 1 | simple | instant | continue | - | 17ca1d94:f_12e9ee | typed v6 returns a constant port |
| d6a4221d | 34 | 0 | 1 | stateful | soon | continue | - | 17ca1d94:f_108c60 | challenge goal poll every 1 s; Delay ms=1000, PostEvent port=continue kind=0 |
| 19951013 | 34 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_14021d | typed v6 returns a constant port |
| 04d9f8ec | 32 | 0 | 3 | stateful | instant | continue | - | 17ca1d94:f_29a184 | posts kind 0 at once; PostEvent port=continue kind=0 |
| bb9aaa14 | 30 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_fc4d | typed v6 returns a constant port |
| b41c7b26 | 28 | 0 | 1 | stateful | hold | - | - | 17ca1d94:f_ec398 | PostEvent(port 0, kind 1): stays active; Delay ms=1200, PostEvent port=0 kind=1 |
| a1726db3 | 26 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_1359b1 | typed v6 returns a constant port |
| cb2e34cd | 26 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_99201 | typed v6 returns a constant port |
| f05743e8 | 25 | 1 | 0 | stateful | hold | - | - | 17ca1d94:f_90bad | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| b5dacfe6 | 24 | 0 | 0 | stateful | wait | - | - | 17ca1d94:f_14831b | Deferred / Delay: waits for an event (see findings); Deferred , PostEvent port=0 kind=0 |
| da783ed1 | 23 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_fd597 | typed v6 returns a constant port |
| 796697aa | 23 | 0 | 2 | simple | instant | continue | - | 17ca1d94:f_655a8 | typed v6 returns a constant port |
| 0e6afcf9 | 22 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_7cec1 | typed v6 returns a constant port |
| bd4865ce | 22 | 0 | 1 | simple | instant | continue | - | 17ca1d94:f_8fd60 | typed v6 returns a constant port |
| 37789ae5 | 21 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_91702 | typed v6 returns a constant port |
| 81c1de88 | 21 | 0 | 0 | simple | instant | continue | - | 08d17348:f_57a174 | typed v6 returns a constant port |
| 9ecdb096 | 20 | 0 | 0 | simple | instant | completed | - | 17ca1d94:f_a93bd | typed v6 returns a constant port |
| fd6790df | 20 | 0 | 0 | simple | instant | completed | - | 17ca1d94:f_fcd59 | typed v6 returns a constant port |
| 89dccab8 | 19 | 0 | 1 | simple | instant | continue | - | 17ca1d94:f_183877 | typed v6 returns a constant port |
| 40836152 | 18 | 1 | 0 | stateful | hold | - | - | 17ca1d94:f_90972 | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| f7d90ee0 | 18 | 0 | 5 | stateful | hold | - | - | 17ca1d94:f_6ff1c | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| bc982eec | 17 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_12eaf7 | typed v6 returns a constant port |
| b6d12ced | 16 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_9dfc3 | typed v6 returns a constant port |
| a4a8db73 | 15 | 6 | 6 | stateful | wait | completed | - | 17ca1d94:f_2c2881 | player entity interaction: callback f_2c29aa posts completed kind 0 on interaction events; Deferred  |
| d07db4dc | 15 | 0 | 6 | stateful | wait | completed | - | 17ca1d94:f_2a5910 | Deferred / Delay: waits for an event (see findings); BadData , Deferred , PostEvent port=completed kind=0 |
| b194b164 | 14 | 0 | 2 | simple | instant | continue | - | 17ca1d94:f_1014e3 | typed v6 returns a constant port |
| e49121b9 | 13 | 1 | 0 | stateful | hold | - | - | 17ca1d94:f_c5b7 | Execute re-run every 1.2 s, never posts; Delay ms=1200 |
| 58ac6609 | 13 | 0 | 4 | simple | instant | continue | - | 17ca1d94:f_9b1a7 | typed v6 returns a constant port |
| 67abefa7 | 13 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_bf78c | typed v6 returns a constant port |
| 933d1311 | 13 | 0 | 1 | simple | instant | continue | - | 17ca1d94:f_21622 | typed v6 returns a constant port |
| d241308a | 12 | 0 | 0 | simple | instant | continue | - | 08d17348:f_3dddc0 | typed v6 returns a constant port |
| 07228b6b | 11 | 0 | 0 | simple | async | - | - | 17ca1d94:f_283f97 | port computed at run time |
| 8b172459 | 11 | 0 | 0 | simple | instant | - | - | 0e8e47d1:f_306663 | port computed at run time |
| 910b5c0d | 11 | 0 | 0 | simple | instant | continue | - | 08d17348:f_47834b | typed v6 returns a constant port |
| 35a6102b | 11 | 1 | 0 | stateful | wait | continue | - | 17ca1d94:f_1dd10a | Deferred / Delay: waits for an event (see findings); Deferred , PostEvent port=continue kind=0 |
| c673abb0 | 11 | 0 | 0 | simple | async | - | - | 17ca1d94:f_292c2f | port computed at run time |
| a9d9d698 | 11 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_1834a3 | typed v6 returns a constant port |
| 9c1df6dd | 11 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_c5bb5 | typed v6 returns a constant port |
| 06801be9 | 11 | 0 | 0 | simple | instant | continue | - | 08d17348:f_950e4 | typed v6 returns a constant port |
| 17e6e1e0 | 10 | 0 | 0 | simple | async | - | - | 17ca1d94:f_292b7c | port computed at run time |
| 3a48571f | 9 | 1 | 0 | stateful | wait | - | - | 17ca1d94:f_14831b | Deferred / Delay: waits for an event (see findings); Deferred , PostEvent port=0 kind=0 |
| bcc72986 | 9 | 0 | 1 | simple | instant | continue | - | 17ca1d94:f_1485d | typed v6 returns a constant port |
| 46a3aa4e | 9 | 0 | 0 | stateful | hold | - | - | 17ca1d94:f_1523be | PostEvent(port 0, kind 1): stays active; Delay ms=1200, PostEvent port=0 kind=1 |
| a026ad94 | 9 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_1796ad | typed v6 returns a constant port |
| b51a2b0f | 8 | 0 | 1 | simple | instant | continue | - | 17ca1d94:f_1719fb | typed v6 returns a constant port |
| 49469512 | 8 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_4f79d | typed v6 returns a constant port |
| e27bb851 | 8 | 0 | 0 | stateful | hold | - | - | 0e8e47d1:f_8cd8a | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 27cb992f | 8 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_12503d | typed v6 returns a constant port |
| 8c92cd03 | 7 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_51aa5 | typed v6 returns a constant port |
| aa86b07e | 7 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_2212c | typed v6 returns a constant port |
| c5f50286 | 6 | 0 | 0 | stateful | hold | - | - | 17ca1d94:f_15a585 | PostEvent(port 0, kind 1): stays active; BadData , PostEvent port=0 kind=1 |
| 62d73203 | 6 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_90e10 | typed v6 returns a constant port |
| b5522ff5 | 6 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_1492fa | typed v6 returns a constant port |
| d711b90e | 5 | 0 | 0 | simple | async | - | - | 17ca1d94:f_25fe88 | port computed at run time |
| b891afdc | 5 | 2 | 0 | stateful | hold | - | - | 17ca1d94:f_136008 | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| eaca5170 | 5 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_c4449 | typed v6 returns a constant port |
| 372c532d | 5 | 0 | 0 | simple | async | - | - | 17ca1d94:f_24e9c2 | port computed at run time |
| cb62622b | 5 | 5 | 5 | stateful | hold | - | - | 17ca1d94:f_2eb63 | PostEvent(port 0, kind 1): stays active; Delay ms=1200, PostEvent port=0 kind=1 |
| 66682881 | 5 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_77623 | typed v6 returns a constant port |
| 42f78b3d | 4 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_ff7e6 | typed v6 returns a constant port |
| 92bae128 | 4 | 0 | 0 | stateful | wait | - | - | 17ca1d94:f_138736 | Deferred / Delay: waits for an event (see findings); Deferred  |
| 5b921995 | 4 | 0 | 0 | simple | instant | - | - | 0e8e47d1:f_267a2 | port computed at run time |
| 3c22aef7 | 4 | 0 | 1 | stateful | hold | - | - | 17ca1d94:f_1882b9 | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 0a171145 | 4 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_6e664 | typed v6 returns a constant port |
| e823dd2a | 4 | 0 | 1 | simple | instant | continue | - | 17ca1d94:f_dda4f | typed v6 returns a constant port |
| fe8bf449 | 4 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_5813b | typed v6 returns a constant port |
| 632cc237 | 4 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_46b80 | typed v6 returns a constant port |
| 4920affc | 4 | 0 | 1 | stateful | instant | completed | - | 17ca1d94:f_1b1aa9 | ambient interaction: unlockonly = 1 on all 4 nodes -> T22555.s7(id, 1) and completed kind 0 at once; Deferred until the interaction only if T22555.s6(id) is already true or unlockonly = 0; Deferred , PostEvent port=completed kind=0 |
| 1f4d7e69 | 3 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_1295a3 | typed v6 returns a constant port |
| 4a8dd693 | 3 | 0 | 0 | simple | async | - | - | 17ca1d94:f_20a5e7 | port computed at run time |
| 0ade31df | 3 | 0 | 1 | stateful | wait | - | - | 0e8e47d1:f_123f6f | no command found by the scanner; Delay ms=0, Delay ms=None, PostEvent port=? kind=0 |
| 30e52368 | 3 | 0 | 0 | stateful | hold | - | - | 17ca1d94:f_132714 | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| ea5c4b15 | 3 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_86b64 | typed v6 returns a constant port |
| b0e83671 | 3 | 0 | 0 | stateful | wait | continue | - | 17ca1d94:f_1e8aa5 | Deferred / Delay: waits for an event (see findings); Deferred , PostEvent port=continue kind=0 |
| 01711081 | 3 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_68859 | typed v6 returns a constant port |
| 037a2875 | 2 | 0 | 0 | simple | instant | continue | - | 08d17348:f_4ccde | typed v6 returns a constant port |
| b4f21af3 | 2 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_2332e4 | typed v6 returns a constant port |
| ef14bff9 | 2 | 0 | 2 | stateful | wait | fail pass | - | 17ca1d94:f_140d0c | Deferred / Delay: waits for an event (see findings); Delay ms=1200, PostEvent port=fail kind=0, PostEvent port=pass kind=0 |
| 62b83456 | 2 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_c4fe0 | typed v6 returns a constant port |
| 7d48e66e | 2 | 0 | 0 | stateful | wait | continue | - | 17ca1d94:f_1e5bf4 | Deferred / Delay: waits for an event (see findings); Deferred , PostEvent port=continue kind=0 |
| a4b3475b | 2 | 0 | 0 | simple | instant | - | - | 0e8e47d1:f_18f355 | port computed at run time |
| fb4e0fbb | 2 | 0 | 0 | simple | async | - | - | 17ca1d94:f_228a93 | port computed at run time |
| 4036c152 | 2 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_91e8d | typed v6 returns a constant port |
| 3e72c8b8 | 2 | 0 | 0 | simple | async | - | - | 17ca1d94:f_294e2a | port computed at run time |
| fc588bad | 2 | 0 | 0 | stateful | hold | - | - | 17ca1d94:f_9bd54 | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 0d9e2d1b | 2 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_33d3a | typed v6 returns a constant port |
| 652f76ed | 2 | 0 | 0 | simple | instant | - | - | 0e8e47d1:f_11e857 | port computed at run time |
| 8f080782 | 2 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_9277f | typed v6 returns a constant port |
| 28450e1e | 2 | 0 | 0 | stateful | wait | continue | - | 17ca1d94:f_1bfa41 | Deferred / Delay: waits for an event (see findings); Deferred , PostEvent port=continue kind=0 |
| 0347376f | 2 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_1f1a0 | typed v6 returns a constant port |
| e044d4f7 | 2 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_1419b | typed v6 returns a constant port |
| f4ba5a8b | 2 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_cb808 | typed v6 returns a constant port |
| 8444885f | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_c597a | typed v6 returns a constant port |
| 791877bd | 1 | 0 | 0 | simple | instant | - | - | 0e8e47d1:f_17eedc | port computed at run time |
| e9eb8af7 | 1 | 0 | 1 | stateful | hold | - | - | 0e8e47d1:f_228167 | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| fe89aea0 | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_55d49 | typed v6 returns a constant port |
| 84bca83b | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_deb88 | typed v6 returns a constant port |
| fecdd405 | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_6d3db | typed v6 returns a constant port |
| 8592a4d4 | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_e949d | typed v6 returns a constant port |
| 54f97fb4 | 1 | 0 | 0 | stateful | hold | - | - | 17ca1d94:f_565e7 | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 86b0ea7c | 1 | 0 | 0 | stateful | hold | - | - | 17ca1d94:f_14084e | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 770aec34 | 1 | 0 | 0 | simple | branch | option1 option2 | - | 17ca1d94:f_143ffe | game state (not decoded) |
| af3d1bb7 | 1 | 0 | 0 | simple | instant | - | - | 0e8e47d1:f_a3d0c | port computed at run time |
| 7d327519 | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_adabd | typed v6 returns a constant port |
| 2a6bd59d | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_17de47 | typed v6 returns a constant port |
| 80770cf1 | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_6fff1 | typed v6 returns a constant port |
| b753a993 | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_98fee | typed v6 returns a constant port |
| 2650618e | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_c60ec | typed v6 returns a constant port |
| a52390c5 | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_f048c | typed v6 returns a constant port |
| 5a8957fa | 1 | 1 | 0 | stateful | hold | - | - | 0e8e47d1:f_1abdfe | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 9228d3ca | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_4577 | typed v6 returns a constant port |
| 4d559aae | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_121b2c | typed v6 returns a constant port |
| 74a2f7b1 | 1 | 0 | 0 | simple | branch | option1 option2 option3 option4 option5 | - | 08d17348:f_62a5bf | selection strategy (not decoded) |
| 4d0fccee | 1 | 0 | 0 | stateful | hold | - | - | 17ca1d94:f_164ffb | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 535f02c0 | 1 | 0 | 0 | stateful | hold | - | - | 17ca1d94:f_12ce7e | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |
| 97c56bbe | 1 | 0 | 0 | simple | branch | option1 option2 | - | 17ca1d94:f_4faa5 | option2 iff character != 0 and _0x39740738427EBD93(persistent character) |
| fc17e504 | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_68ae8 | typed v6 returns a constant port |
| 3d9916a2 | 1 | 1 | 0 | stateful | hold | - | - | 17ca1d94:f_198500 | PostEvent(port 0, kind 1): stays active; Delay ms=800, PostEvent port=0 kind=1 |
| 887a8613 | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_d8a7f | typed v6 returns a constant port |
| 8c2bd999 | 1 | 0 | 0 | simple | instant | continue | - | 17ca1d94:f_14e149 | typed v6 returns a constant port |
| 9e78a805 | 1 | 1 | 0 | stateful | hold | - | - | 17ca1d94:f_2c3b3 | PostEvent(port 0, kind 1): stays active; PostEvent port=0 kind=1 |

## 5. runner_sim.py with the code table (no learnt list, no fitted events)

`python runner_sim.py live|newgame|saves <SP> [--nobeh] [--elapsed S] [--opengates]`:
| test | old (`--nobeh`) | code table | notes |
|---|---|---|---|
| live rounds: removals | 34/35 | 34/35 | miss: 9EF1853B b72f3453 with 1 component ended by itself |
| live rounds: new nodes predicted | 23/33, 6 predicted but absent | 32/33, 1 predicted but absent | the 1 / 1: 64D40C2F a46faa0e held by a2859f09 (enterprise status) which the game passed, so 00D6C4B8 behind it was missed |
| New Game (root + its one event: root 0F050DE2 is a 3b9bf9ea script-key poll, its continue is posted) | 7/13, 5 extra | 13/13, 0 extra | the old match needed 4920affc AF648148 to complete: code says unlockonly=1 -> completed at once |
| 4 save transitions, only the mission result posted (92396B93+8584206E, 941FF956, 1F918674, AA6777D0) | added 14 right / 233 missed / 31 extra; finished 17/27 | 42 / 205 / 8; finished 22/27 | Prologue -> Gone Fishing: 17/212 |
| same, `--elapsed 100000` (every timer component counts as elapsed) | - | **218 / 29 / 12**; finished 22/27; all 218 with the save's exact (count, mask) | Prologue -> Gone Fishing 194/212, 7 extra |
| same, `--opengates` (every component holds; diagnosis) | - | 177 / 70 / 81 | gates do matter: opening all of them over-predicts |
Removals in the save transitions stay at 10 right / 11 missed: those are nodes ended by the player or the world between
the saves (texts read, gates, objectives), not by the posted result. `--elapsed` is one global assumption (the play time
between two saves is longer than every timer), not a per-event fit; with it the live rounds score is unchanged.

## Dead ends / open
- Not read: the enum value list of 48391b87:T2158 (cda832e2 / 04d39f78 answer option1 / never for undefined tokens);
  native names _0x39740738427EBD93 (97c56bbe), _0x2C61FA994B5D7377 (entitlement); 52b05455's set (b6cb0ceb:T58 owner)
  and its 22 values; 3ca0f5d9's service T20138; the restricted mode object at executor+24; when T26027.s11 is false.
- The component GUID (3e86e6a0 contentid) cannot be read from store2.json (wrong 16-byte decode); a component
  property dumper like branch_props.py for the second store is needed to name the content behind 20B74C80 / 6D82277F.
- Branch types 770aec34, 74a2f7b1 (1 node each): ports listed, rule not read. runner_sim answers option1 and logs 'guess'.
- Simple types of 0e8e47d1 with a computed port (8b172459, 5b921995, a4b3475b, 652f76ed, af3d1bb7, 791877bd, a487cde1,
  8d6f0dec, 8a988262, 61556be1): treated as instant through their first graph port; the port expression was not read.
- save_apply.py (from the 'save' study) still uses its learnt wait list; not edited here.

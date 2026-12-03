# passwriter: who writes the completion record, the "last mission" stat and the Discovery bit on a pass, and does the jump's content ApplyPort do it too (offline, 2026-12-02)

Status 2026-12-03: confirmed in the game for the real path (6.1): the first live 'flow pass' (Pipework, 2026-12-02)
wrote completion c8513199, stat 702d5a0c, 88b7a27f = 1 and Discovery 0x140 -> 0x1c0 (FLOW.md 'Live tests
2026-12-02', step 1); ViceHook sent F704 / B348 / D247 itself, so the game's own real-pass caller of F704 is still not
found. REPO/storyskip.js `write()` writes 6.1 offline (savetruth.md 6, 8). The jump side (6.2) was never run.
SP (the research scratch folder) is now H:/GTA6/research-scratch.

Inputs: exe 1.0.2.1 (capstone via SP/re-flow/img.py), listings flow.asm (17ca1d94), big.asm (08d17348),
SP/wf1/scripts/0e8e47d1.asm (gamemodes.story000), xrefs.pkl, consts.npz, the four line saves (flowsum.py).
Re-check tool: `python -I research/pso/passwriter_check.py <exe> <SP>` (stdlib only; byte-checks 45 instructions and
3 vtable slots, re-derives the completion whitelist and checks it against the jump plan). Intermediates: SP/wf1/passwriter/.

## 0. Summary

* **Completion record (ScriptGameCompletion {C, 1})** is written by a SCRIPT component, the story completion tracker
  `17ca1d94:T1067` (instance `0e8e47d1:T3985`, completion type byte 1). The writer is `T6285.s0(id, type)` =
  `17ca1d94:T5558.v4` (f_178527): `dict.GetOrAdd(id).flags |= type`, then a changed-delegate. T5558 owns the
  T811 collection that the save binder serialises (T5558.v11 f_17876a registers getter `08d17348:f_557af8` and setter
  `08d17348:f_74a167` with native `_0x10440F8E0FE74B32(get, set, 4, token 0x8e)`).
* **T3985 is notified by BOTH paths** through the same listener list (field +72 of the content behaviour T4883):
  real result `T4883 f_14823c -> f_299ef -> T5378.s1 -> T1067.v16 (f_4202f)`; jump ApplyPort
  `f_124bba -> f_2993a -> T5378.s0 -> T1067.v15 (f_41f6b)`. Both: if id is in the T3985 whitelist (132 ids,
  `0e8e47d1 f_109e09`) and not yet recorded: native `_0x17B3E5EBDB922FB6` (13 args, hash ae6e7022), `Add(id, 1)`,
  then `T1067.s7` = `T3985.v7` (`0e8e47d1 f_10aa55`): `STAT_ID_SET_INT({702d5a0c, 0, 5b5eeffe story000}, id)` unless the
  stat already holds id or holds 9530ab91 ("The End of the Road").
* **Discovery FlagState |= 0x80** is native `_0xF7049FB4CE6EA969(id, 7)`: the exe sets bit 7 of the flag word of
  the record for id in the swiss map `[0x9E25078]` (the runtime store of the Discovery save block). The jump's content
  ApplyPort calls it for every played content node that yields an instance. In the real pass the caller was not
  pinned (about 20 script sites call it with 7).
* **`_0xD247C0815238CA93` / `_0xB3482A05B38622A2` write none of these.** They post messages 0x45 {id, byte, int} and
  0x43 {id} on the exe's game-event bus; the only subscribers are two stats classes. Effect: stat `88b7a27f@id` raised
  to the byte (1 = passed), `6c7628d0@id` (mission time), `3a59f353@id`, counters `2c89e9c5:*`. Both paths post them
  with the same values (h, 1, 0).
* **Answer: does a jump to A03CE927 (flags 30) leave the chapter-1 missions recorded as completed? YES by code
  reading, with one unverified condition.** All 23 mission / task content nodes the plan plays are in the whitelist,
  so each gets `{C, 1}` + stat 702d5a0c + Discovery 0x80, PROVIDED `T7817.v9.s1(guid)` (an async get-or-create of
  the content's instance) returns an instance for content that is not running. If it returns null, f_124bba skips
  everything (no completion, no Discovery bit, no stats) and only the result tokens are written. Not tested live.

## 1. Correction to the task text

`_0xD247C0815238CA93` handler is **0x4464380** (natcalls rva 71713664), impl stub 0x447C470 (`jmp 0x33305F0`);
`_0xB3482A05B38622A2` handler **0x44643D0**, stub 0x447C460 (`jmp 0x3330440`). 0x4464A80 / 0x447C770 (task text,
mission.md) are wrong addresses (decimal/hex slip). `_0xF7049FB4CE6EA969` handler 0x3CD8A00 is right.

## 2. The three natives (task a)

### 2.1 `_0xD247C0815238CA93(h, b, c)` and `_0xB3482A05B38622A2(h)`: stat events
| step | address | what |
|---|---|---|
| handle -> id | 0xCA3670 | `[0xA922F98]->vf40()->vfA8()` -> map +0x80/+0x88 lookup of resolver 0x54F9A1BE -> `vf20(&out, h)` |
| allocate | 0x3330630 / 0x3330470 | lock-free pool `[0x8568A78]` (233 users: a shared message pool) |
| construct | 0x332C850 / 0x332C7F0 | vtable 0x63EBF60 {+0x10 id, +0x14 byte b, +0x18 int c} / vtable 0x63EBEA0 {+0x10 id} |
| type id | 0x332C870 / 0x332C810 | `mov eax,[0x856981C]` / `[0x85697AC]`; descriptors 0x8569810 / 0x85697A0 registered by the static init 0x32F00F0 with `mov edx,0x45` (0x32F208F) / `0x43` (0x32F1FAD) |
| post | 0x1158AD0 -> 0x1158AE0 | ring at `[0xA922F98]+0x1400` (256 slots); dropped unless `+0x1C != 0` (vf4 of these classes = false) |
| drain | 0x33237D0 | pop 0x3323EB0; local switch 0x3323EF0 (0x43, 0x45: only `[0x8568A30] = 0`); broadcast 0x16F8390 to `this+0x4F0+type*16` subscriber lists |
| subscribe | 0x10D73D0 -> 0x10D7410 | 379 direct call sites; type in r8d |

Subscribers of 0x43 / 0x45 (all subscribe sites resolved, incl. the 23 generic-wrapper sites; 0x1C911B0 and
0x573A380 pass a register I did not resolve):
* class ctor **0x5730940** (vtable 0x63F0C00; 4 counters with key 2c89e9c5 / {775f17, b95219d4, 4f7ef576, 2cc46cbe}):
  - 0x43 -> **0x3314B80**: if stat {88b7a27f, 0, id} exists (0xB18A70): `this+0x78 = id`, `this+0x7C = 0` (timer).
  - 0x45 -> **0x3314BD0**: only if `this+0x78 == id` and byte != 0: old = stat 88b7a27f@id; if old == 0 bump the
    four counters (gated by 0x3303F40(id, kind)); if byte > old: `88b7a27f@id = byte` (0x3314B10),
    `3a59f353@id` from the int (0x33119D0), `6c7628d0@id = this+0x7C` (0x5D518D0); if equal, the same when the int has
    more bits set (popcount); then stat {2c89e9c5, 32d95cb6, x} += 1; `this+0x78 = 0`.
* class ctor 0x5734680 (vtable 0x63F09C0; stat {24b5dd5e, 0, d609028b}): types 0x43, 0x45, 0x40, 0x4C, 0x44, 0x27,
  0x4A, 0x48 -> 0x59DF520 = `this+0x10 = 0` (a counter reset).
This matches save.md 14.1/14.2 (`88b7a27f@S` 0 -> 1, `6c7628d0@S` = mission time). No path from these to the completion
list, Discovery or the enabled-content set `[0x7BD6168/70]`; no write to stat objects 0x8568710 / 0x8568700 seen.

Callers in scripts: D247 at 17ca1d94 f_17ae5e (x2, real result), f_124bba (jump), f_297ab7 (T88.v8); B348 at
f_124bba, f_17ab73, f_2e7077. f_124bba: `B348(h)`, then one awaited frame, then `D247(h, 1, 0)`; real path
`D247(h, ev.+8, ev.+4)` = (h, 1, 0) for the default event `{code, 0, 1}` (field order per mission.md 2.1, not re-checked).

### 2.2 `_0xF7049FB4CE6EA969(id, n)`: per-id flag bit n
0x3CD8A00 -> 0x3CDC790: `n <= 6` -> per-flag jump table; **n > 6 -> 0x2F6BD70**: record = lookup id in swiss map
`[0x9E25078] / cap [0x9E25070]` (0xD0-byte records; 0 -> nothing) -> 0x165EF50(record, n):
0x165EFA0 (n == 7 and bit 0x80 clear -> notify `0x2EFF090(0x9E24FE0, rec[0], rec[8])`), 0x165EFD0 (`flags(+0x10) |= 1<<n`,
then notifications 0x16228F0, 0x1622800, 0x16227A0(old, new)), 0x314900(0x9E24FE0, record).
Map = Discovery: the save builder decrypts the name "Discovery" into 0x78B3167 (0x28A3D19, saveblocks.json buf
126562663) and right after builds that block's handler with vtable 0x62FAB30 (0x28A3D46); its slot 2 = 0x2890420 ->
0x2F6B410 -> 0x2F6B420, which walks `[0x9E25078]`. Bit 7 = 0x80 = the "passed" bit of save.md 13.5 (0x140 -> 0x1C0).
I did not decode the Discovery serializer field by field (that FlagState = record+0x10 is a reading).

## 3. Completion record and stat 702d5a0c (task b)

Script users of `48391b87:T811` (xrefs.pkl, box/cast/newstruct): only generic code (b6cb0ceb T8607 = List<T811>,
T7436 enumerator, T5383 comparer, T2772; 08d17348 T26281 generic holder). No script constructs a T811: entries come
from `08d17348:f_74a167` (setter: copies an array of T811, counting non-empty), registered by 17ca1d94 **T5558.v11**.
T5558 (implements 08d17348:T6285 at slot 4): v4 f_178527 `Add(id, flags)`, v5 `Has(id, flags)`, v6 count, v7 list.
All `T6285.s0` (Add) call sites: 17ca1d94 T1067.v15 f_41f6b, T1067.v16 f_4202f, f_420f3; 0e8e47d1 T3985.v7 f_10aa55
(x4, the mtl_wake backfill below); c3607fd5 T878.v9 f_486aa (not read). T5558 is created in story000 f_4347a.

T1067 (17ca1d94; +8 type byte, +16 holder, +32 changed flag, +40 delegate; interfaces T215 at slot 8, T5378 at 15):
* v15 (= T5378.s0, arg = content instance): `if s4(inst)`: id = `inst.+0(24 bytes).+16`; `if !Has(id,type)`:
  if type == 1 native `_0x17B3E5EBDB922FB6(.., ae6e7022, .., id, 1, ..)`; `Add(id, type)`; `s7(id)`; +32 = 1; invoke +40.
* v16 (= T5378.s1, arg = id): same with `s5(id)`.
* f_420f3(id): same; called from f_4219b, a handler of script event e82c7564 (registered by T1067.v14 / v13 through
  `08d17348:T13364.s1`) whose payload is {id, +4 == 1, +8 == 7} - looks like "flag 7 set on id" (see 2.2); the
  link between the exe notifications of 0x165EFD0 and event e82c7564 was NOT traced.
T3985 (0e8e47d1, created in f_150b2d with `+8 = 1`, `+16 = +48 = holder`): v4 = v5(inst id); v5 f_109e09 = whitelist
(132 ids: story / contact / character missions, flowtasks such as 5cb7db5c Gear Up and d244cb70 Just a Scratch,
some text keys); v7 f_10aa55 = stat 702d5a0c@story000 = id, plus special cases: id == 3c9b93b4 (mtl_wake) adds
{e48c934a, 2d7d2164 Lab Fees, 5ae70594 Unwanted Attention, 21d03e4f Hey Arnold!, c8513199 Pipework, 10be4c94 Don Gone,
420623af Recalibration, 0094c57a, eab842ac} with type 1 (chapter-1 backfill when mtl_wake is recorded); id == 2625203a /
32367abd: Dubious Provenance ids; id == 96f9a142 / f8fb7acc: native `_0x58BECE7D02A750A7(4ef9b888, -1, 1, -1)`.
Saves: every completion id of the four line saves (Gear Up 8, Just a Scratch 9, Lab Fees 10 entries) is in the whitelist.

Second writer of stat 702d5a0c: 17ca1d94 **T5043** (implements 08d17348:T17927). T5043.v4 registers f_291f33 for
content instance events: on T10152 for a GUID (any code) it sets `{702d5a0c, 0, T5043.+16}` to the value cached for
that GUID or, if none, starts f_289802 -> f_2804e3 -> f_27cdb9 -> f_24ee1e -> f_243098 (async GUID -> u32 lookup through
f_1ff083, then the same STAT_ID_SET_INT). T5043.v7 (0x288B7C = T17927.s0) runs the same async chain for a GUID; its only
caller is the content ApplyPort when option bit 4 is set. What T5043.+16 holds (scope) was not read.

## 4. ApplyPort option bits (task c)

* f_1d5794 (content ApplyPort state machine): the ONLY option test is `(opts & 4) == 4` at 0x1D588A ->
  `T17927.s0(behaviour+56, guid, cancel)` (stat 702d5a0c, section 3). Tokens are written unconditionally per class.
* f_124bba: no option test at all. Gate: behaviour +64 (T13046) and +72 (listeners) non-null, and the awaited
  `T13046.s1(guid)` result non-null; then f_2993a (listeners -> completion), F704(h, 7), B348(h), await, D247(h, 1, 0).
* Bits 16 / 32 / 64 / 128 / 256 / 512: not tested in f_22ada0 -> f_1d5794 -> f_124bba. If they matter for content
  nodes it is elsewhere (other behaviours or the job); not searched further.

## 5. Runner Initialize vs load (task d)

`T3830.v6` f_bbd88: `this.+48 = ctx; this.+8.T24109.s1(ctx, this.+16)`. T24109 is implemented by T15749 at slot 13,
so s1 = **T15749.v14 = f_31c742**, the same function the load path uses: it copies the context's active-node
enumeration into +216, resets +224, invokes +88; f_31ce52 then feeds them (5 or 100 per tick) to the +64 delegate.
So a jumped context's active nodes go through the same per-node replay as a load. That +64 is OnNodeActivated
(content switch-on) is taken from the earlier notes, not re-checked here.

## 6. The two field-by-field lists

### 6.1 Real pass of a mission content node N (content C, GUID G)
| field | written by | address |
|---|---|---|
| T10152 {code,..} to parent | mission framework f_20055 | b63fe7d7 (mission.md) |
| stat events | D247(h, b, a) on result | 17ca1d94 f_17ae5e 0x17B0B7/0x17B0CE -> exe 0x3314BD0 |
| 88b7a27f@C = max(old, b), 6c7628d0@C time, 3a59f353@C, counters | exe stats handler | 0x3314BD0 (needs an earlier B348 for C: f_17ab73 / f_2e7077, not traced) |
| 702d5a0c (scope T5043.+16) = C | T5043 on T10152 | 17ca1d94 f_291f33 0x29202F |
| content off, request release | T4883 result | f_14823c 0x148283 / 0x1482A7 |
| tokens 6b2d33c9 + per-result | T4883 f_1478e4 | branch.md |
| port post kind 0 | T4883 f_1478e4 | |
| ScriptGameCompletion {C, 1} | T1067.v16 -> T5558.v4 | f_299ef 0x29A4D -> f_4202f 0x420AF |
| 702d5a0c@story000 = C (+ mtl_wake backfill) | T3985.v7 | 0e8e47d1 f_10aa55 |
| Discovery[C] |= 0x80 | `_0xF7049FB4CE6EA969(C, 7)` | caller NOT pinned (candidates: 17ca1d94 f_76e08, f_cfdc0, f_87e27, f_cf615; 0e8e47d1 f_3dafcf, f_1c6854, f_24a424, f_252ec9, T6245.v9, T255.v8; story000 f_b86d..f_bbb0; 08d17348 f_b2a56, T20833.v7) |

### 6.2 Content node played by a flags-30 jump (ApplyPort, f_22ada0 -> f_1d5794)
| field | written? | address |
|---|---|---|
| instance | `await T13046.s1(G)` (T7817.v9: list +24 lookup, else new T11186 request; IS_SCREEN_FADED_OUT checks) | f_124bba 0x124C03 |
| ScriptGameCompletion {C, 1} | YES if instance and C whitelisted | f_2993a 0x29977 -> T1067.v15 0x41FF7 |
| 702d5a0c@story000 = C | YES, same condition (T3985.v7) | |
| Discovery[C] |= 0x80 | YES if instance (and C has a Discovery record) | F704 at 0x124CE8 |
| 88b7a27f@C = 1, 6c7628d0@C ~ 1 frame, 3a59f353@C = 0, counters | YES if instance (and the stat exists) | B348 0x124CFB, D247 0x124DDF |
| 702d5a0c (T5043 scope) | only with option bit 4 | 0x1D58A7 |
| tokens | YES, unconditional (any-result + port token) | f_1d5794 (jump.md 5) |
| content switch on / off | NO call in ApplyPort | - |
| port post / list A / B | by the job, not ApplyPort | jump.md |
Note: flags 30 gives bit 4 only to the targets' own components (jump.md 6); the T3985 path sets 702d5a0c anyway.

## 7. Dead ends / not done
* The real-pass caller of F704(C, 7) (section 6.1). Next step: check which of the candidates runs on a T10152 or on
  event e82c7564 producers.
* Whether event e82c7564 is raised by the exe when a Discovery flag changes (would make F704(id,7) alone enough to
  add the completion).
* T7817.v9 behaviour for content that is not running (decisive for 6.2), T5043.+16, c3607fd5 T878.v9.
* Who constructs the stats classes 0x5730940 / 0x5734680 (assumed alive in story mode).
* The `_0x17B3E5EBDB922FB6` notification (13 args) was not decoded (UI feed or telemetry).
* Discovery serializer layout (FlagState = record+0x10 is inferred from bit 7 and the save values).

## Files
* research/pso/passwriter_check.py (tool), this file.
* SP/wf1/passwriter/: nat3.asm, l2.asm, l3.asm, h45.asm (x86), calls.py (direct-call scanner), subs_calls.txt (379
  subscribe sites), pool_natives.txt (62 natives posting on the bus), f_10aa55.asm, f_109e09.asm, whitelist.txt,
  t1067.asm, t5558.asm, t663.asm, f_124bba.asm, f_27cdb9.asm, f_291f33.asm, refs_*.pkl.

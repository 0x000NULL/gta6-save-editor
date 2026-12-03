# resultcall: delivering a content result to an active content node from native code (offline, 2026-12-02)

Status 2026-12-03: built as ViceHook 'flow pass' (VH src/flow.cpp, local branch flow-commands; its DLL of 2026-12-02
15:34 is installed) and used live on 2026-12-02: 17 results Lab Fees -> chapter 2, and Dealer's Choice on a skipped
chapter-3 save (FLOW.md 'Live tests 2026-12-02', 'Offline skip, the editor and its load tests'). Found live (section
7): while the content's mission runs the game pauses the runner, so a pass is stored but not applied (stall_tick.md);
'flow pass' now refuses while runner +0x20 is 0. Whether the map offer goes away is still not checked. SP (the
research scratch folder) is now H:/GTA6/research-scratch.

Key `resultcall`. Build 1.0.2.1. Read from the script listings (SP/re-vm flow.asm = 17ca1d94, big.asm = 08d17348),
the two program files (type records, vtables) and the exe (SP/re-flow/img.py, capstone). Nothing was run in game.
Re-check: `python -I research/pso/resultcall_check.py <SP>` (stdlib; 40 checks, prints ALL OK, then the per-node
table of the story chain). Sketch: `research/pso/resultcall_sketch.cpp` (UNTESTED, not in VH). Intermediates:
SP/wf1/resultcall/ (listings of f_8D6F23, f_9C2E89, f_8D8A86, f_124BBA, f_17AE5E, f_1478E4; x86 of the content
switch, IsOn and Dictionary FindEntry). "VM +X" = object offset +8+X; offsets in this file are OBJECT offsets
unless written "VM".

## 0. Answer

Call **17ca1d94 f_14823C(behaviour, cell0, cell1)**, argc 3, retc 0, through script_call (as flow.cpp does for
PostNodeEvent), where `behaviour` is the node's 17ca1d94:T4883 object and cell0/cell1 = the T10152 event
`{i32 code, i32 a, i32 b}` by value (12 bytes in 2 cells): cell0 = code | a<<32, cell1 = b. Only `code` is read.
No allocation and no boxing are needed on the plugin side. This is the function the content's listener method
calls on a real mission end; it does everything the flow node does on a real pass (content off, request release,
stored result, result tokens, port post kind 0, completion listeners = ScriptGameCompletion + stat 702d5a0c@story000).
The port post is QUEUED (pending Deferred -> executor f_8D8A86 -> runner PostNodeEvent 0x6E49F6, the same call
`flow post` makes), so the node leaves on the runner's next tick. Not written by it: Discovery 0x80 and the
stats-bus messages; add them with natives `_0xF7049FB4CE6EA969(C, 7)`, `_0xB3482A05B38622A2(C)` and one frame later
`_0xD247C0815238CA93(C, 1, 0)`, C = content name hash (what the game's jump does).
`this` is found as runner -> binder T20563 -> executor T12027 -> executor dictionary (VM +32) [node] -> T1558.+8.

## 1. Entry point and argument cells (task 1)

| what | where | facts (all checked by resultcall_check.py) |
|---|---|---|
| listener method | T4883 vtable slot 12 = **f_22AD73** (T4883 implements 08d17348:T19260 at slot 12, so T19260.s0 = v12) | `(this, a1, handle, object ev)` argc 4: `castclass 08d17348:T10152`, `unbox.any` into 2 cells, `call f_14823C(this, ev)`; a1 and handle are ignored. Needs a BOXED T10152: avoid. |
| dispatcher | 17ca1d94 T4917 f_14A681 `(this, a1, handle, ev)` | GUID = `_0xCF9E785D13044A44(handle)`; listeners = (this.+8 T4866 Dictionary<GUID, T16766 list>).s27(GUID); `T19260.s0(listener, a1, handle, ev)` each. Needs a running script handle: not usable for idle content. |
| **result handler** | **f_14823C, argc 3 (this + 2 cells), no return value** | see below |

f_14823C (flow.asm line 439552), in order:
1. `if (i32 VM+112 != 0) return` (a result is already stored).
2. `if (i32 VM+100 != 0)`: `_0x95B2FC8B4221753B({VM+100} as a 1-element T3972 array span, 1)` (release request).
   When VM+100 is 0 the release is skipped by the code itself (0x148247..0x14825C).
3. `if (_0x4EF42D5028285F5F(GUID VM+80, 2 cells)) _0x7467DC6EF5A16C74(GUID, 0)` (content off).
4. `code = i32 at arg+0`; `switch(code) 0..4 -> VM+112 = 1..5`; any other code leaves VM+112 as it was (0).
5. `f_1478E4(this)` (argc 1): returns if VM+112 == 0; else `f_147562(this, data, result)` adds tokens
   (`_0xDB9375109C264048`, property 6b2d33c9 on any result + the per-result property), then builds PostEvent
   T15867 {node VM+0, NodeEvent{node, kind 0, port, 0}} and, ONLY IF the pending Deferred VM+8 is non-null, invokes
   the Deferred's delegate (Deferred VM+8) with it. No Deferred -> no post (result stored, tokens added, node stuck).
6. `if (VM+72 != null) f_299EF(VM+72, GUID)` (argc 3): record = (VM+72).+8 T13046.s0(GUID); for each T5378 in
   (VM+72).+0: `s1(record +16 = content name hash)` -> T1067.v16 -> (if in the 132-id whitelist and not yet recorded)
   native `_0x17B3E5EBDB922FB6`, T5558.v4 Add(id, 1) = ScriptGameCompletion, T3985.v7 stat {702d5a0c, 0, 5b5eeffe} = id
   (passwriter.md 3). All synchronous: no await / newtask in f_14823C, f_1478E4, f_147562, f_299EF, f_4202F.

Port per result and data class (f_1478E4 switch, re-read): result 1 -> `completed` 362e5b2f for T1316 (35d4c724),
`option1` bc3baa01 for T2293/T537/T1430/T4424; result 2 -> option2 (T2293, T537, T1430, T4424); 3 -> option3 (T537,
T1430, T4424); 4 -> option4 (T1430, T4424); 5 -> option5 (T4424). T2201 (587765de) has no case.

Cells: VM cells are 8 bytes; a 12-byte struct takes 2 cells, packed little-endian (same as flow.cpp's NodeEvent:
`{node | kind<<32, port}`). The plugin passes `args = {behaviour, code, 1}` (a = 0, b = 1 = the mission framework's
default event `{code, 0, 1}`, mission.md 2.1). f_14823C reads only the first i32 (`ldarga 1; ldind.i32 +0`).

## 2. Finding `this` for an active node (task 2)

| hop | object offset | check before trusting | evidence |
|---|---|---|---|
| runner R | (flow.cpp heap scan) | header = rec(08d17348, 15749) | flow.cpp, proven live |
| active dict | [R+8] state T19552, [state+0x18] Dictionary<int, ActiveNode> | flow.cpp (proven) | |
| ActiveNode value | T27023 hash ebe5bc1b9acfa7fe: VM +0 desc, +8 max, +12 ActivationCount, +16 flags, +20 u16 fired mask (object +8/+16/+20/+24/+28) | from NOTES.md / runner.md, not re-derived; holds NO behaviour pointer | |
| binder B | header = rec(08d17348, **20563**) (hash b4140ac34b09028b, 0x18 bytes of fields); [B+8] == R; [B+16] = [B+24] = executor | f_413D76 stores VM +0/+8/+16; +0 gets the T24109 calls (only T15749 implements T24109), +8/+16 the T29280 / T13534 ones (only T12027 implements T29280); bootstrap f_9C2E89 creates runner, executor (ctor f_8D68AD), binder (f_413D76) and registers the binder with e435bf6c:T391.s13 (0x9C31B8) | resultcall_check |
| executor E | [B+16], header = rec(08d17348, **12027**) (hash 69e1f4d958930ca6) | | |
| behaviour dict | [E+0x28] (VM +32) = 08d17348:T12692 = Dictionary`2<int, T1558>, created in f_8D68AD | f_8D6F23: `executor.+32.s18(node, T1558)`; f_25108F: skip if +32 has the node, else factory -> T1558 | |
| dict layout (builtin Dictionary`2, FindEntry 0x524F790 -> 0x524F840, f = obj+8) | entries array [obj+0x10]; entry i at entries + 0x28 + i*u32[entries+0x10]; i32 hash at +0 (< 0 = free), next at +4; **key at entry + u8 [obj+0x29], value at entry + u16 [obj+0x2C]**; count [obj+0x18] (flow.cpp) | read the two offsets from the object; for <int, T1558> expected key 8, value 16, stride 40 (NOT observed) | x86 0x524F8BA..0x524F9A0 |
| T1558 value (24 bytes) | value+0 desc T15850 (hash 8a50d18e210df3d1; [desc+8] = node id), **value+8 behaviour**, value+16 components | f_25108F `stind.ref +0/+8/+16`; f_8D6F23 `ldind.i64 +8; castclass T26027` | |
| behaviour | one object per active node (factory call per activation; 6 `newstruct T4883` sites in story000 0x2A363..0x2A552, one per content type); header record +0x10 = **c9b96da99e566ec4** (17ca1d94 T4883); program* = [record+0x50] (+0x10 of it = 0x17CA1D94) | | |

T4883 fields (base 08d17348 T26027; Execute f_547341, data init f_147360, OnExecute f_14831B, stop f_14858B):

| VM | object | field | set by |
|---|---|---|---|
| +0 | +0x08 | i32 node id | f_547341 `stfld.i32 +0` |
| +8 | +0x10 | pending Deferred T22700 (hash c6147cc46cf8c868; its VM +0 node id, **VM +8 delegate** = executor f_8D8A86 after the executor saw the Deferred) | f_547341 |
| +32 | +0x28 | content manager (T15439; subscription f_148183) | factory |
| +40 | +0x30 | state store wrapper (587765de path) | factory |
| +48 | +0x38 | listener registry (.+8 = T4866 Dictionary<GUID, T16766 list of T19260>) | factory |
| +56 | +0x40 | T17927 = 17ca1d94 T5043 (stat 702d5a0c, async; v7 = f_288B7C) | factory |
| +64 | +0x48 | T13046 instance provider (jump ApplyPort `s1(guid)`) | factory |
| +72 | +0x50 | completion listeners {+0 list of T5378, +8 T13046} for f_299EF | factory |
| +80 | +0x58 | GUID (16 bytes, property f22c0512) | f_147360 (also from v11 IsRunnable) |
| +96 | +0x68 | u8 fbd0ae3c | f_147360 |
| +100 | +0x6C | i32 "request" = property 833d9a19 of the node (a static hash, not a runtime handle); 0 for 587765de | f_147360 (data +20) |
| +104 | +0x70 | node data object (T1316/T2293/T537/T1430/T4424/T2201; record hash = node type) | f_147360 |
| +112 | +0x78 | i32 stored result (0 = none) | f_14823C |
| +116 | +0x7C | u8 requested (`_0x3A5FF20611E0852E` done) | f_14831B |
| +117 | +0x7D | u8 = 1 for 587765de | f_147360 |
| +118 | +0x7E | u8 registered as GUID listener (1 after first Execute, 0 after stop) | f_14831B / f_14858B |

Not used: executor VM +120 / +128 (held-condition dictionaries, behavtable.md) and +80 (T20961 Deferred per node).
The GUID, request and data are set by f_147360, which v11 IsRunnable also calls right after creation, so a HELD node
(Execute not run) already has a GUID; the reliable "waiting" test is Deferred VM+8 non-null with a non-null delegate,
plus VM+118 == 1 and VM+112 == 0.

## 3. Per content type (task 3)

All six types use the same class T4883 and the same offsets (data classes all keep GUID at data +0, fbd0ae3c +16,
833d9a19 +20). Differences:

| node type | data class (hash) | valid codes | ports |
|---|---|---|---|
| 35d4c724 | T1316 35d4c7240a9e5aac | 0 | completed |
| 5ccd7730 | T2293 5ccd7730774944e5 | 0, 1 | option1, option2 |
| 16a2ba4b | T537 16a2ba4ba3d0c830 | 0..2 | option1..3 |
| 3a48571f | T1430 3a48571f839379a0 | 0..3 | option1..4 |
| b5dacfe6 | T4424 b5dacfe62a7d6ea8 | 0..4 | option1..5 |
| 587765de | T2201 587765de85fce63c | none | switches on and leaves in Execute (VM+117 = 1); never waits; f_1478E4 has no case |

Invalid codes are harmful, not ignored: code > 4 still releases the request and switches the content off but stores
no result and posts nothing; a code in 0..4 above the type's maximum stores a result, adds tokens and runs the
completion listeners but posts no port, so the node stays active and ignores every later result. The plugin must
refuse both (sketch: `maxCode`). The 17 chain steps: 35d4c724 except 8D1D5CB9, EA7EAE22, 8A13EAEB, C0247E09,
9FD70CAD (5ccd7730, codes 0/1); table printed by resultcall_check.py with the content name hashes.

## 4. What a real pass writes that this call does not (task 4; compare passwriter.md 6.1)

| field | f_14823C call | plugin add-on |
|---|---|---|
| content off, request release, result tokens, port post (queued) | YES | - |
| ScriptGameCompletion {C, 1} + stat {702d5a0c, 0, 5b5eeffe} = C (+ mtl_wake backfill) | YES, if VM+72 non-null and C is in the T3985 whitelist and not yet recorded (5ae70594, c8513199 and 3c9b93b4 are in it) | - |
| T10152 to the content instance's subscribers (f_17AE5E: +88/+96/+104, T5043 f_291F33 stat {702d5a0c, 0, T5043.+16}) | NO | optional, async: 17ca1d94 f_288B7C (T5043.v7) argc 4 {[beh+0x40], GUID lo, GUID hi, token 0}, returns a Task; the game calls it only from the content ApplyPort with option bit 4. Scope T5043.+16 not read. Not in the sketch. |
| stats bus 0x45 (88b7a27f@C = 1, 6c7628d0@C time, 3a59f353@C, counters) | NO (real path: `_0xD247C0815238CA93(inst.+56.+64, b, a)` in f_17AE5E) | `_0xB3482A05B38622A2(C)` (0x43 {C}), then >= 1 frame later `_0xD247C0815238CA93(C, 1, 0)` (0x45 {C, 1, 0}), exactly as f_124BBA |
| Discovery FlagState |= 0x80 | NO (real-pass caller not pinned, passwriter 6.1) | `_0xF7049FB4CE6EA969(C, 7)` as f_124BBA 0x124CE8 |
| mission framework side (f_20055: T163.s6, T2422.s31, AF10CDDE / 9A57564F, T381.s16/s17/s4, f_666614) | NO (the script never ran) | none identified as needed |

`x` in the jump (17ca1d94 f_124BBA): the awaited instance's 24-byte record {GUID, name, kind} field +16 (`ldfld.n +0,24;
sfld.i32 3c,+16` before each of the three natives), i.e. **C = the content name hash = joaat(mission id) = the completion
id** (the same field f_299EF hands to the completion listeners). Order: F704(C, 7) (0x124CE8), B348(C) (0x124CFB), await
the e435bf6c static 0x300 next-frame task (0x124D03..0x124DAD), D247(C, 1, 0) (0x124DDF). A plugin gets C offline
(guidinfo.json / table in resultcall_check.py); reading it at run time would need a T13046.s0 call (not worked out).
What `inst.+56.+64` is in the real path (f_17AE5E 0x17B0A3) and whether it equals C: NOT determined.
Safety for content whose script never ran: by passwriter 2.1 / 2.2 the three natives look up C in exe maps (Discovery
record map [0x9E25078]: absent -> nothing; stats handlers act only if stat {88b7a27f, 0, C} exists / was armed by
0x43) and test no script state; the game's jump calls them for content it never runs (when an instance comes back).
Not run live.

## 5. Constraints (task 5)

* **Thread**: the call tree runs code of 17ca1d94, 08d17348, 48391b87 and (T3985) 0e8e47d1; statics are per thread
  and per import. The story000 root (5b5eeffe) imports 08d17348, 0e8e47d1, 17ca1d94, 48391b87, b6cb0ceb, c3607fd5,
  e435bf6c (index.json). Require the current thread's root to import 0x17CA1D94 and 0x0E8E47D1 (sketch `imports`),
  then script_call with the thread state byte set as flow.cpp does. Program* for the FnRef = [T4883 record + 0x50].
* **Re-entrancy**: f_14823C is synchronous; it does not touch runner state directly. Its only runner contact is
  PostNodeEvent (dedupe, enqueue on +168 via f_6BD59E, take the busy token, invoke runner +8), the same function and
  path as the proven `flow post` from ViceHook's tick; before invoking, executor f_8D8A86 calls slot 4 of the node's
  CancellationTokenSource (builtin 60) kept in executor +40 (probably Cancel; not decoded). So calling it from ViceHook's tick has the same exposure as `flow post`
  (proven to work live); calling it while T4917 is mid-dispatch for the same GUID was not analysed.
* **Content on but never run (Lab Fees BE16EF50 / 3A0F4AB6)**: `_0x7467DC6EF5A16C74(guid, 0)` = handler 0x4A918B0 ->
  0x5AAB2C0 (GUID -> content via 0x5258940, flag r8d = 0) -> **0x1D1EA70**: looks the content up in the map
  [0xA922C10]; does nothing unless its byte +0x24 bit 0 is set; off: erases the key from the enabled set
  [0x7BD6168/0x7BD6170] (backward-shift delete, ctrl 0x80, count [0x7BD616C] - 1) - so `_0x4EF42D5028285F5F`
  (0x213C9F0 -> 0x54BFC10, the same set) is false at once - and queues {GUID 16 bytes, on = 0} into the ring
  [0xA922E18] (20-byte entries, 0x58D6470). The ring is drained 13 per call by 0x2B2DA40, which applies
  0x2B2DB50(content, 0) and posts event 0x23A. No script-state test on this path. 0x2B2DB50 (what removes the blip /
  trigger) was NOT decoded. This is the same call the real pass makes; the stop handler v10 (f_14858B) contains the same
  'if on then off' (when v10 runs - executor v14 f_8D79B0 builds a T25162 for the behaviour - was not traced). Whether the "Go See Cal" / "Collect Mandy's Rent" offers disappear cleanly:
  NOT verified (expected from the code, untested).
* **Request field**: VM+100 is the node's static property 833d9a19 (BE16EF50 ac6d38d4, 3A0F4AB6 2defbb0e; props.json),
  never null for these two; it was requested in Execute on load (VM+116). Release of 0 never happens (skipped by the
  code). The native's effect (0x4C177B0 -> 0x4C192A0, a span {ptr, len} + bool) was not decoded. The stop handler
  v10 also releases without testing VM+116; if it runs after a result, that happens on a real pass too.
* **GC**: no object is allocated by the plugin; raw pointers (behaviour, Deferred) are read and passed in one call;
  the VM allocates inside the call (T3972 array, T15867), so nothing read before the call is reused after it.

## 6. Recipe (`flow pass NODE [CODE]`, untested; resultcall_sketch.cpp)

1. Build 1.0.2.1; current script thread's root imports 0x17CA1D94 and 0x0E8E47D1 (story000 thread), else refuse.
2. Runner R and state as in flow.cpp; NODE must be in the active dictionary.
3. Heap-scan for objects with header rec(08d17348, 20563); take B with [B+8] == R; E = [B+16], require header
   rec(08d17348, 12027).
4. D = [E+0x28]; arr = [D+0x10]; n = i32 [D+0x18]; esz = u32 [arr+0x10]; ko = u8 [D+0x29]; vo = u16 [D+0x2C].
   For i < n: e = arr + 0x28 + i*esz; skip if i32 [e] < 0; match u32 [e+ko] == NODE; desc = [e+vo] (header
   rec(08d17348, 15850), u32 [desc+8] == NODE); beh = [e+vo+8].
5. rec = [beh] & 0x00FFFFFFFFFFFFFF; require u64 [rec+0x10] == 0xC9B96DA99E566EC4; prog = [rec+0x50] with
   u32 [prog+0x10] == 0x17CA1D94.
6. Require u32 [beh+0x08] == NODE, u32 [beh+0x78] == 0, u8 [beh+0x7E] == 1, GUID [beh+0x58..0x68] != 0,
   Deferred = [beh+0x10] with header rec(08d17348, 22700) and [Deferred+0x10] != 0.
7. Type check: h = u64 [([[beh+0x70]] & mask) + 0x10]; max code: 35d4c7240a9e5aac 0, 5ccd7730774944e5 1,
   16a2ba4ba3d0c830 2, 3a48571f839379a0 3, b5dacfe62a7d6ea8 4, else refuse. Refuse CODE > max.
8. script_call(thread, {0x14823C, prog}, argc 3, {beh, CODE, 1}, retc 0), thread state byte handled as flow.cpp.
9. Optional extras with C = content name hash of NODE (table): `_0xF7049FB4CE6EA969(C, 7)`, `_0xB3482A05B38622A2(C)`,
   next frame `_0xD247C0815238CA93(C, 1, 0)`.
10. Verify on the next frames with `flow active` (NODE gone, list-A targets of the port present) and `flow finished`
    (NODE not finished: kind 0). Expected tokens / completion: check in the next save (ContentTags, ScriptGameCompletion).
For BE16EF50 (Unwanted Attention) the expected list-A targets of `completed` are D55E735E, 3D7D67F2, 1D3D679D, 3504C7E5,
71564050, 492FA6C0, 4FE665EC, 6154332B (mission.md 3).

## 7. Not determined / dead ends

* Live behaviour of all of the above; in particular whether the offer marker disappears (0x2B2DB50 not decoded) and
  whether calling while the content's script IS running (player accepted the offer / intro started) is safe: the
  content would be switched off under a running script; not analysed. Use on idle offers only.
* The Dictionary stride and offsets for <int, T1558> are read from the object at run time (x86-backed); their values
  (expected 40 / 8 / 16) were not observed.
* Identity of `inst.+56.+64` (real-path D247 argument) vs the content name hash.
* Whether the binder object stays reachable for the whole session (it is registered in the DI container; inferred).
* T5043.+16 (scope of the second 702d5a0c writer); effect of the 833d9a19 request natives.
* Delegate object layout (to reach the executor through the runner's delegates instead of the binder): started on
  VM case 140 (invocation list at obj+0x10), dropped in favour of the binder scan.

## 8. Files

* research/pso/resultcall_check.py: 40 checks (exe bytes, program-file type records / vtables, listing sequences),
  then the story-chain table (node, type, max code, content name hash, wanted result -> code).
* research/pso/resultcall_sketch.cpp: untested ViceHook code for `flow pass` + `resultcallTick` (D247 one frame later).
* SP/wf1/resultcall/: listings and x86 dumps used above.

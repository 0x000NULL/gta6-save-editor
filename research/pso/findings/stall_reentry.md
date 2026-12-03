# stall_reentry: can the plugin's re-entrant VM calls break the runner, and when are they safe (2026-12-02)

Status 2026-12-03: the verdict holds: the plugin's calls did not cause the stall; the game stopped the runner because
Building a Life had started by itself (confirmed live the same afternoon, FLOW.md 'Live tests 2026-12-02';
stall_tick.md). The 'not checked' items stay open. SP (the research scratch folder) is now H:/GTA6/research-scratch.

Key `reentry`. Offline only: VM listings, exe x86 (capstone through `SP/re-flow/img.py`), the two heap snapshots,
the plugin logs. Nothing was read from or sent to the live game. Scratch: `SP/stall/reentry/` (d.py disassembler,
refs.py rip-relative xrefs, scan.py pattern scan, eh.py .pdata handler flags, x1-x3.py VM xrefs, statesites.py /
constscan.py constant scans, t24330_impls.txt, ppid_funcs.txt). Offsets "VM +X" = object +8+X. See also
stall_forensics.md (same incident, heap diff), which reached the same stopper independently.

## 0. Verdict
- The stall is NOT a broken iteration and NOT an exception. The runner was **stopped**: runner VM +24 `running` and
  VM +228 `restored` are cleared together only by T15749.v34 (f_31c892) / v35 (f_31c95d). With the state store's
  IsRunning still 1, the only caller that fits is the controller's callback **f_38b332** (`api.Stop` and nothing else),
  registered in the controller ctor with native `_0x074EB246A5DC4D0B(0xAAF0D7B9, f_38b332, f_38b30f)`; its partner
  f_38b30f (`if IsRunning: api.Start; ctl VM +49 = 0`) never ran. StopFlow + StartFlow revived it because StartFlow
  calls api.Start itself.
- Our calls did not cause it, on the evidence: the pass's own event {9958F01A, 0, completed} is queued BEHIND two
  older, never-applied events (CC638411, D8391255; stall_forensics.md 2), and the pass enqueues synchronously (below),
  so the runner was already stopped when the pass ran at 13:16:47.048. ViceHook.log shows no plugin VM call between
  13:16:27.571 and 13:16:47.048.
- Re-entrant PostNodeEvent / StopFlow / StartFlow are structurally safe for the runner (section 1). The result handler
  ("flow pass") is the one call whose effects on an in-progress executor iteration were not fully read; a cheap guard
  (section 3) excludes every nested context.

## 1. Collections under re-entry (big.asm)
- PostNodeEvent T15749.v30 f_6e49f6 adds to the **event Queue VM +168** (T13601; fields VM +0 array, +8 head,
  +12 tail, +16 count, +20 version). Its de-dup scan is an inlined enumerator {queue, index, version copy, current}
  whose MoveNext (0x6e4aa3..0x6e4b2d) compares only index/count, never the version. Enqueue f_6bd59e: grows the array
  (f_2a0942) when full, writes at tail, count++, version++. Then busy token, then the request-tick delegate VM +8.
- Tick T15749.v6 f_81b5b8 dequeues **inline by index** (0x81b6b1..0x81b6fd): every iteration re-reads array, head and
  count from the queue object; no enumerator, no version check, no re-entrancy flag. An event added during the loop
  (even with a resize) is simply taken later in the same loop or next tick. Same for the link queue VM +152.
- The Dictionary enumerator MoveNext f_12adf6 (used e.g. by Initialize) walks entries by index up to the count and
  skips free slots; no version check. No "collection was modified" check was found on these paths.
- Stop (v34/v35) nested inside a Tick only writes running = 0, restored = 0 and drops the busy token; the Tick's loop
  does not re-test `running`, finishes, and the next Tick returns -1 at once. Start (v31) writes running = 1. Benign.
- The executor's raiser f_8D8A86 (what the Deferred calls): for a T15867 PostEvent it invokes the PostNodeEvent
  delegate inline (0x8d8b6b); for a Deferred it subscribes itself (T20961 dictionary at executor VM +80,
  set_Item/get_Item/Add, interlocked delegate combine) and later delivers the same way. So the pass's port event
  is in the runner queue when our script_call returns. Those executor dictionary writes are what a pass nested inside
  an executor iteration could disturb (no throw possible, see 2; semantic effect not analysed).

## 2. Exceptions in this VM
- There is no throw / catch / leave opcode in the decoder and no exception class among the builtins
  (stall_forensics.md 3). The interpreter 0x3DE2550 writes the thread state byte (+0x10) only once: state 2 on the
  return of the base frame (0x3DE7D62). After every native it leaves its loop if the state is no longer 1
  (case 139, 0x3DE754B). Script code therefore cannot "fault" a task or disable an updatable; managed errors do not
  exist at this level.
- A CPU fault (bad pointer) is the only failure. None of script_call 0x3DE1F10, the interpreter 0x3DE2550, the
  native->script wrapper 0x51860, the host Update caller 0x29D0F30, the slot task 0x29E5A80 / 0x29ED500 or the
  per-frame task 0x29ED110 has an SEH handler (.pdata flags 0, `eh.py`). A fault unwinds to the outermost handler: for
  the plugin that is the `__try` in flow.cpp scriptCall (frames stay pushed: g_vmSuspect, as coded); for the game's
  own host calls it is the task system / crash path, which did not happen.
- When the plugin is the caller, script_call returns normally with state 2 iff the function returned (copies results
  only then, 0x3DE206B); a native that changes the state (WAIT etc.) ends it early with another state (flow.cpp
  kNoResult). 0x51860 does exactly what scriptCall does (save state byte, set 1, call thread vtable +0x88, restore):
  the engine itself makes the same kind of nested call.

## 3. Can the plugin land inside the runner's tick, and how to tell
- Runner Tick (T15749 implements e435bf6c:T375 at vtable 6) and the executor's tick (T12027 implements T375 at
  vtable 4, f_8d92d9) are host entries with flag entry+0x44. Host dispatch 0x29D0DC0 (mode 1, from 0x44F5A0) marks
  per entry: +8 -> kind 4, +0x45 RequiresUpdate -> kind 2, **+0x44 -> kind 8** (0x29D0E1F), all through 0x53171D0; the
  slot tasks then run them through 0x29D0F30 -> 0x51860 -> script_call on the owner thread (ticker.md 1.3). So the
  runner and executor ticks are native->script calls on thread 7, and any PLAYER_PED_ID beneath them reports thread 7.
- None of the 20 runner/executor functions on these paths calls PLAYER_PED_ID directly (f_81b5b8, f_7ff57f, f_7b7d8d,
  f_7b892a, f_31cb0c, f_31cca1, f_7b84ee, f_31ce52, f_6e49f6, executor v4 f_8d92d9, v11-v16, f_8d7f50, f_8d6e51,
  f_8d8a86, f_8d818a, f_950bbf; `ppid_funcs.txt`); nor do the 152 behaviour Execute implementations of T24330.s0
  (`t24330_impls.txt`). Both ticks call behaviour Execute (f_8d7f50 -> T24330.s0) and component code (f_8d6e51,
  T24207.s12 / s24), so an indirect PLAYER_PED_ID below them is possible; NOT proven either way.
- **How to tell from inside the hook** (all read from x86, build 1.0.2.1):
  * `thread +0x60` = nesting count of script_call: inc/dec only in 0x3DE1F10 (0x3DE1FE2 / 0x3DE20A0) and its variant
    0x3DE2250 (0x3DE22A0 / 0x3DE2373), reset in 0x3DE1DD1. The thread's scheduled run (0x34DEB80 -> 0x3DE2550)
    does not touch it. **0 in the hook = the PLAYER_PED_ID came from thread 7's own run**, not from any host
    Tick/Update, state callback (0x29D43D0) or other native->script call. This is the guard.
  * Frame stack: contiguous 0x38-byte frames from `[thread+0x40]` (base) to `[thread+0x48]` (current), limit
    `[thread+0x58]` (call opcode int3s past it, 0x3DE5877). Frame {+0 pc (absolute), +8 program object (+0x10 name
    hash, +0xE8 code base), +0x10 args, +0x18 locals}. In the hook the current frame's +0 is the PLAYER_PED_ID
    instruction (case 139 stores it, 0x3DE74B9); every lower frame's +0 is its return pc (call opcode, 0x3DE586A).
    So `{q32(prog+0x10), pc - q64(prog+0xE8)}` per frame names every active script function; runner Tick = 08D17348
    offsets 0x81B5B8..0x81B887.
  * Same list per OS thread in the game TLS block (the one flow.cpp already finds, `f.tls`): count `+0xF30`, overflow
    `+0xF34`, entries `+0xB30 + 8*i` = {u32 program name hash, u32 offset}; offset = function entry when pushed, the
    call-site offset while that function is calling or in a native (0x3DE24E7, 0x3DE584F, 0x3DE74FB); max 0x80.
- No runner flag marks "inside Tick": busy token bit 0 (VM +144 .+0) is also set whenever work is queued.

Smallest guard: before any flow VM command (post, pass, stop, start, jump), require `q32(thread+0x60) == 0`; else
keep the command and retry at a later PLAYER_PED_ID of the elected thread (today core.cpp ticks only at the first call
of a frame, so the retry needs that gate relaxed while a command waits) with a timeout. First add a one-line log of
`thread+0x60` and the frame list at each flow command: it shows at once whether the ~30 successful posts ran nested.

## 4. The alternatives, against the STALLED snapshot
- (a) the pass itself: its call tree finished (behaviour VM +112 result 1, Deferred still wired to f_8D8A86, the
  completed event queued; stall_forensics.md 5); the same pass applied normally after the revive. Not the cause.
- (b) an await that only StartFlow re-triggers: Tick is synchronous (no state machine); the only thing StartFlow
  changed in the runner is `running` (restored then followed by Tick f_31ce52 with cursor 239 = done). Excluded.
- What paused the flow (lead, not finished): 0xAAF0D7B9 is a derived state. Nothing sets it directly (all 745
  programs scanned: the constant occurs only in the controller ctor, getter 08d17348 f_4fae47 and story000);
  story000 declares it with native `_0xB08642659114809D(parent, 0xAAF0D7B9, 2)` for parents 0xD86D2309
  (getter f_3291d1, 0x306CA), 0x27AEA10D (0x2F597) and the 17ca1d94 statics +0x1C0 (0x3090D) and +0x1C4 (0x30B47).
  States are set by
  native `_0x98681D8AAD9781C2(a, b)` (handler 0x3C10B60 -> 0x2A1F2F0, owner-thread checked) and registered callbacks
  are run by 0x29D43D0 (enters the owner thread, 0x66080). Which game event entered a parent state at ~13:16:41-47,
  and the meaning of rule kind 2, were not decoded; no name was found for any of these hashes (joaat of every exe
  string and a word list).

## Not checked
- Live: whether the plugin's tick actually ran nested (thread+0x60 / frame list were never logged).
- Whether behaviours or components under the two ticks reach PLAYER_PED_ID (only direct calls were checked).
- The store's queue writer (17ca1d94 0xFFF76) enumerator; List enumerators in b6cb0ceb.
- What the result handler's completion listeners do when run inside an executor iteration.

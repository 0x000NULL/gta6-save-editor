# stall_forensics: what the two heap snapshots of the 2026-12-02 runner stall say

Status 2026-12-03: confirmed in the game the same afternoon (FLOW.md 'Live tests 2026-12-02', cause of the stall):
Building a Life had started by itself, and while a mission runs the game stops the runner (+0x20 = 0, read live in 3
sessions), stops autosaving and refuses manual saves. ViceHook 'flow pass' / 'flow post' now refuse while +0x20 is 0,
and the driver passed such missions in a burst before they start. The snapshots are in SP/lt
(H:/GTA6/research-scratch/lt).

Key `forensics`. Offline only: snapshot files, VM listings, plugin logs. Nothing was read from or sent to the live game.
Snapshots: `SP/lt/heap` (STALLED, 13:21) and `SP/lt/heap2` (REVIVED, 13:24, after `flow stop` + `flow start`), one region
0xFAB2C0000 (13.6 MB) each. No object of interest moved between the two: runner, context, controller, API, binder,
executor, queues and the event array have the same addresses in both.
Tool: `SP/stall/forensics/walk.py` (`walk`, `diff`, `queues`, `tasks`, `builtins`; sizes from the program files through
`SP/re-vm`). Raw diff: `SP/stall/forensics/diff_d3.txt`. Builtin type index -> name hash: `bt.py` / `builtins.txt`
(names are joaat of the LOWER-CASE full name, e.g. joaat("system.threading.cancellationtoken") = a00ae351).
Offsets: "VM +X" = object +8+X.

## 1. Diff STALLED -> REVIVED (named roots, depth 3)
Roots: runner FAB63EF30, state FAB7AF040, controller FAB664B30, API FAB651570, binder FAB6D3630 (08d17348:T20563,
VM +0 = runner), executor FAB697BB0 (T12027).

| object | field | stalled | revived | meaning |
|---|---|---|---|---|
| runner | VM +24 (obj +0x20) | 0 | 1 | `running`. Tick v6 0x81b5b8 returns -1 at once while it is 0 |
| runner | VM +228 (obj +0xEC) | 0 | 1 | `restored`. Cursor VM +224 = 239 in both, VM +216 (restore array) null in both |
| API T3830 | VM +72 (obj +0x50) | 0 | 1 | written only by T3830.v14 (= 0, runner stop) and T3830.v13 (= 1, runner start) |
| runner busy token T5359 FAB6D3610 | VM +0 / VM +16 | 1 / 0xD296257C | 0 / 0 | stalled: token held again (PostNodeEvent takes it); revived: released, nothing left to do |
| event queue T13601 FAB6BCB30 | head, tail, count, version | 13, 16, 3, 802 | 37, 37, 0, 847 | |
| link queue T16987 FAB6452B0 | head, tail, count, version | 29, 30, 1, 764 | 28, 28, 0, 825 | |
| pending dict b6cb0ceb:T9535 FAB6DA290 | live entries | 1 (DBA30E56 -> 1) | 0 | |
| active dict T29234 FAB7AF1F0 | count / freeCount | 0x1DD / -1 (477 live) | 0x1E1 / 3 (478 live) | |
| finished dict T14198 FAB7AF220 | count | 0xA9 | 0xB8 | |
| save requester T8660 FAB5F78B0 (controller VM +16; VM +8 = {2000, 60000}) | VM +48, VM +64 | 0x14, 0x96F7 | 0x37, 0xA006 | counters moved only after the revive |

Unchanged: controller VM +48 busy 0, VM +49 0, VM +50 1; state store header IsRunning byte = 1
(17ca1d94:T3869 FAB6515D0, obj +0x1C); runner VM +128 `throttled` = 1 in BOTH; context, delegates, collector, state
store pointers identical. Executor sub-dictionaries changed only by later activity.

## 2. The runner's pending storage in the STALLED snapshot
Event queue (runner VM +168, array FAB67F6D0, 128 x 16 bytes, data +0x28), FIFO order:
```
[13] node CC638411 kind 0 port 304D4EDD (continue) flag 0
[14] node D8391255 kind 0 port 304D4EDD (continue) flag 0
[15] node 9958F01A kind 0 port 362E5B2F (completed) flag 0
```
The 9958F01A event is there ONCE. PostNodeEvent drops an identical queued event (runner.md 5), so the pass at 13:16:47 and
the direct post at 13:18:22 collapse into one entry; the data cannot tell which call produced it.
Two events of other nodes are AHEAD of it: CC638411 (appeared between the 13:16:32 and 13:16:41 listings) and D8391255
(appeared by 13:16:32), both `continue`. They were queued before 13:16:47 and never applied, so the runner had already
stopped ticking BEFORE the pass of 9958F01A. The runner was still applying work at least until CC638411 / DD5543C2 were
activated (13:16:32 .. 13:16:41; the driver noted DD5543C2 late at 13:16:35).
Link queue (VM +152, array of refs FAB87A570): one signal, T1253 FAB87C8F8 = {node DBA30E56, port continue, index 1}:
a signal that a tick started and left half done (budget out or `blocked`); pending dict has DBA30E56 -> 1.
REVIVED: both queues empty, pending dict empty, finished 169 -> 184 (0xB8), active 477 -> 478 live entries (count 0x1E1 minus freeCount 3).

## 3. Failure evidence
- No exception type exists to look for: none of the matched builtin names is an exception class (bt.py tried
  System.Exception and 20 standard exception names, lower-case joaat), and the disassembler has no throw opcode.
  Not excluded: a native-side abort, which would not leave a heap object.
- Tick (T15749.v6 f_81b5b8) is a plain synchronous function (`enter args=1`, no builtin[71].m36 await; builtin[46] is used
  only to complete the busy token's task). There is no state machine of the tick that could be parked. Busy token
  waiter (T5359 VM +8) = 0 in both snapshots.
- Builtin Task headers: 26 qwords match the Task record; 18 have status byte (+0x12) 0, the other 8 are not task
  statuses (likely not objects). No 6 / 7 (faulted / cancelled). Identical in both snapshots. Weak evidence; Task`1
  instantiation records were not resolved.
- The story thread was alive throughout (the plugin ticks on it; every VM call in ViceHook.log returned `ok`).

## 4. Who stopped the runner (code read for the two changed flags)
- Writers of runner VM +24 = 0: only T15749.v34 (f_31c892) and v35 (f_31c95d); both also clear VM +228, drop the busy
  token and invoke OnStopped (VM +104). Exactly the stalled pattern.
  v34 = T24109.s21, called only at 0x7874c3 (f_7874ac, the "root node only" context builder). v35 = T24109.s22, called only
  from T3830.v14 (f_bbe4e), which also writes API VM +72 = 0, as seen. Runner start (s18) is called only from T3830.v13,
  which writes API VM +72 = 1. So T3830.v14 ran after the last start.
- Callers of T3830.v14 (T4540.s10): StopFlow T17881.v5, f_410279 (step T20506), f_6f7ad4 (setup) - all three also write
  IsRunning = false - and **f_38b332**, which does nothing else. IsRunning was true in the stalled snapshot and at
  13:18:21. Every writer of IsRunning = true (v4, v16, f_703f7d, f_76f8a3) also starts the runner when controller VM +49 is 0
  (it is 0). So the only path that fits the data is f_38b332.
- f_38b332 is registered in f_6f7ad4 (0x6f7bbd..0x6f7bfd) with native `_0x074EB246A5DC4D0B(0xAAF0D7B9, f_38b332, f_38b30f)`.
  The second callback f_38b30f is `if (store.IsRunning) api.s9() /*runner start*/; controller VM +49 = 0`. It did not
  run during the 5.5 minutes (it would have restarted the runner). 0xAAF0D7B9 is registered nowhere else in big.asm.
  The runner's own throttle uses the same native with 0xF487B11B (f_31d11d: throttled = 0, f_31d129: throttled = 1).
  The native's meaning and the event name were NOT found (natives json: unnamed, handler rva 0x3C10460).
- ViceHook.log has no plugin VM call between 13:16:27.571 and 13:16:47.048, so no plugin script_call coincides with the stop.

Verdict from the data: not an exception and not the tick waiting. A flag (runner `running`) was cleared by normal game code,
through the 0xAAF0D7B9 "pause" callback, which leaves IsRunning true. Its matching "resume" callback never came.
StopFlow + StartFlow worked because StartFlow calls api.s9 (runner Start) directly.

## 5. Stuck behaviour 0xFAB8952B0 and Deferred 0xFAB908210 (STALLED), against resultcall.md
Behaviour 17ca1d94:T4883: VM +0 node 9958F01A; VM +8 Deferred FAB908210; VM +80 GUID 11DA544F935785C5 DFCC818995AF98B2
(= C58557934F54DA11B298AF958981CCDF); VM +100 request 0; VM +104 data FAB904B30 = T1316 (35d4c724); **VM +112 result = 1**;
VM +116 requested 0; VM +117 0; VM +118 listener registered 1.
Deferred 08d17348:T22700 (size 0x18): VM +0 node 9958F01A; VM +8 delegate FAB8C0BB0 = {code 0x8D8A86 in program 0x550000000,
target executor FAB697BB0}; VM +16 delegate FAB8C0C20 = {code 0x547622, target the behaviour}.
So the handler stored result 1 (= `completed`) and the Deferred still pointed at the executor's f_8D8A86. Invoking that
delegate changes nothing on the Deferred or the behaviour; the only trace is the queued {9958F01A, 0, completed} event,
which is present (section 2). In REVIVED the behaviour's old address is zeroed (object gone or moved).

## Not checked
- The name / trigger of event 0xAAF0D7B9 and native 074EB246A5DC4D0B (x86 at 0x3C10460 not read); which of the two callbacks is
  "enter" and which "leave".
- Whether 17ca1d94 / other programs write the IsRunning byte directly (only T15219.s5 callers were checked).
- Task`1 objects (program-space instantiation records) and the executor's own task state.
- Live memory: not read.

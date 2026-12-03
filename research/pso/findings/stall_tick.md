# stall_tick: how the flow runner ticks, what turns it off and on (2026-12-02, offline + heap snapshots)

Status 2026-12-03: confirmed in the game the same afternoon (FLOW.md 'Live tests 2026-12-02', cause of the stall):
the pause menu showed Building a Life in progress, and runner +0x20 read 0 during Building a Life and Home Sweet Home
and 1 otherwise. The guard built from section 7 is the plain signature: ViceHook 'flow pass' / 'flow post' refuse
while +0x20 is 0. The alternatives of section 7 (refuse on content flag 0x20, feed T5112 code 3 / 4) were not built.
SP (the research scratch folder) is now H:/GTA6/research-scratch.

Investigator key `tick`. Static reading of SP/re-vm/big.asm (08d17348), flow.asm (17ca1d94), story000.asm, the exe
(capstone via SP/re-flow/img.py), and the two GC-heap snapshots SP/lt/heap (stalled, 13:21) and SP/lt/heap2
(revived, 13:24). Nothing was run in the game and the live process was not read.
"VM +X" = object offset +8+X. Scratch: SP/stall/tick/ (d.py, dc.py = exe disassembly; statescan.py/.txt = every
call of the game-state natives in all 745 programs with the constants pushed before it; x_*.txt = exe listings).

## 0. Result in one paragraph
The runner was not "not ticked": it was STOPPED by the game's own "pause the story flow" mechanism. Building a
Life's content (GUID C5855793-4F54-DA11-B298-AF958981CCDF, node 9958F01A) was LAUNCHED by the game (content record
flag 0x20 set). That put its GUID into the flow library's content tracker 17ca1d94:T5112 (set at VM +48), which
acquired game state 0xB0C1D4F1; story000 wires that state to state 0xAAF0D7B9; when 0xAAF0D7B9 switches on, the
exe calls the controller's registered "on" callback f_38B332, which calls the flow API's Stop -> runner Stop (v35):
runner VM +24 running = 0, VM +228 restored = 0, API VM +72 = 0, and the state store's IsRunning is NOT touched.
The matching "off" (content end -> T5112 releases the state -> controller callback f_38B30F -> API Start) never
came: in BOTH snapshots the content still has flag 0x20, T5112 still holds the GUID and the state token. StartFlow
revived the runner because it calls API Start directly and nothing re-fires the "on" callback for a state that is
already on. So the revival overrode the game's pause; the pause itself is still in force at 13:24.

## 1. How the runner ticks (question 1)
Mechanism: the native "updatable host" of ticker.md, Tick group (not the Update group of the applier).
* Runner T15749 interfaces (tinfo 08d17348 15749): e435bf6c:T1378 at slot 4, **T375 at 6 (Tick = v6 0x81B5B8,
  returns int)**, **T1731 at 7..9** (v7 = default e435bf6c f_A8332 `return 1`; v8/v9 = add/remove on VM +8),
  T2075 at 10, T1358 at 12 (v12 0x81B887 = "Tick if a queue is non-empty"), T24109 (IFlowRunner) at 13.
  `688946@3` in the vtable is decimal: e435bf6c code 0xA8332.
* Binder 0x29CE340: T375 = hash 29e12a12edf5ad98 -> G_7BC4D50, method 0x0E8FD377 -> slot G_6962140; T1731 =
  c82d60e34d0a2c44 -> G_7BC4D58, 0xB359C0C9 -> G_6962148 (add_), 0xD331122B -> G_696214C (remove_), 0xED6BB40A ->
  G_6962144 (the bool getter).
* Registration 0x29CF910 (per service object, at host creation, ticker.md 1.2): if T375: entry+0x30 = Tick method;
  if T1731: subscribe the event (add_, VM +8) with ONE native delegate per host (created once at [host+0x38],
  callback G_29D0860), entry+0x47 = getter() (runner: 1). Evidence that the runner is registered: runner VM +8
  (obj +0x10) = 0xFAB73C3D0 = the same native delegate object as T5112's VM +104 (both snapshots).
* Scheduler state per entry: +0x44 (0 asleep, 1 every frame, 2 timed), +0x40 wake time, timed entries in a heap at
  host+0x20. 0x29D0940(host, entry, v) maps v via 0x29D0C50: v >= 0 -> state 2, wake = now + max(v, 1);
  v == -2 -> state 1; other negative (Tick's -1) -> state 0. It returns at once if dword host+0x4C == 0 (meaning
  not decoded).
* Wake: runner raises VM +8 `(this, 0)` in Start (0x31C881), PostNodeEvent (0x6E4BDF) and when it enqueues a link
  signal; native G_29D0860 -> 0x29D0790 finds the entry by sender -> 0x29D0940(.., 0) -> timed, next frame.
* Per frame: native task 0x29ED110 -> 0x44F550 (host enabled, pause mask) -> 0x44F5A0(host, 1) -> 0x29D0DC0: kind 8
  (Tick) for every entry with +0x44 == 1, then 0x29D0E50 pops due timed entries from the heap -> kind 8.
  0x53171D0 kind 8 -> slot table (enabled host) -> slot task 0x29E5A80 on the owner thread -> `+0x44 != 0` ->
  **0x5D1C00**: host+0x44 += 1, entry+0x44 = 0 and +0x40 = 0 BEFORE the call, Tick through script_call 0x51860,
  then 0x29D0940(host, entry, returned int).
* Net: the runner is ticked only when woken; Tick returns 0 while work remains (next frame), -1 when idle or
  stopped (sleep until the next wake event).

## 2. The two fields (question 2)
| object | VM | meaning | writers (all in big.asm) | readers |
|---|---|---|---|---|
| +0x20 | +24 | `running` | v31 Start 0x31C88B (=1); v34 0x31C899 (=0); v35 0x31C964 (=0) | Tick 0x81B5BD (`!running -> return -1`); v17 0x31C38A (getter) |
| +0xEC (byte) | +228 | `restored` (load replay done) | v34 0x31C958 (=0); v35 0x31CA23 (=0); f_31CE52 0x31CE91 / 0x31CF1F (=1) | Tick 0x81B5CD (`!restored -> f_31CE52; return 0`) |
| +0xE8 (dword) | +224 | restore cursor | v14 Initialize 0x31C7C0 (=0); f_31CE52 incfld | f_31CE52 |
| +0xE0 | +216 | ActiveNode[] to replay | v14 (array); f_31CE52 (=null when done) | f_31CE52 |
Snapshot: +216 null and +224 = 0xEF (239 = the save's in-progress count) in BOTH, so the load replay was long
finished; +228 = 0 when stalled only because a Stop wrote it.

v34 and v35 have identical bodies: running = 0; busy token bit 0 cleared, token released (native EB6E2CA502645108)
and its task completed when it was the last holder; OnStopped (+104)(context); restored = 0.
* v34 = T24109.s21: only caller 08d17348 f_7874AC 0x7874C3 (async reset T3830.v16 = T4540.s12; does not touch
  API +72).
* v35 = T24109.s22: only caller T3830.v14 = T4540.s10 (API Stop: runner.s22, API VM +72 = 0).
* T4540.s10 callers (xrefs over all programs): StopFlow 0x38B3D0, f_410279 0x4102A6 (async controller reset),
  controller ctor f_6F7AD4 0x6F7B86, and the lambda **f_38B332** 0x38B338. The first three also write the store's
  IsRunning = 0 (T15219.s5(0)); **f_38B332 does not**.
* Every writer of store IsRunning = 1 (T15219.s5(1): StartFlow, controller v16, jump f_703F7D, load f_76F8A3)
  calls API Start in the same place when controller VM +49 == 0.
* Snapshot (both): API obj +0x50 (VM +72) = 0 stalled / 1 revived; controller VM +48/+49/+50 = 0/0/1 (console
  "+57 0 +58 1" all along); console IsRunning (controller v6 = store header +12) true.
=> The stalled combination (running 0, restored 0, API +72 0, store IsRunning 1, controller +49 0) can only come
from f_38B332 as the last runner-affecting call.

**Exact path that set +0x20 = 0 with IsRunning true:** exe state 0xAAF0D7B9 turns on -> 0x2A20210 ->
0x2A1EF10 calls the first callback of the controller's registration = f_38B332 -> `api.s10()` = T3830.v14 ->
`runner.s22()` = T15749.v35 0x31C95D (`stfld.i8 +24` at 0x31C964).

## 3. The game-state switch that does it
* Controller ctor f_6F7AD4 0x6F7BFD: native `074EB246A5DC4D0B(0xAAF0D7B9, f_38B332, f_38B30F)`.
  f_38B332 (this, arg): `api.s10()`. f_38B30F (this): `if (store.IsRunning) api.s9(); VM +49 = 0`.
  (0xAAF0D7B9 = joaat-style hash, unnamed; also returned by getter 08d17348 f_4FAE47.)
  The runner itself registers 0xF487B11B (0x6E49AD) with f_31D11D (`throttled = 0`) / f_31D129 (`throttled = 1`);
  snapshot throttled = 1 (that state off).
* Exe: handler 0x3C10460 -> 0x2A1F960 stores {thread id, cb1, cb2} in table G_7BC5D48 keyed by hash (slot+0x14),
  and fires cb1 at once if the hash is already in the active set G_7BC5D58.
  `A2BD4F18E965537B(hash)` (0x3C04220 -> 0x2A20210, r8b = 1) = ACQUIRE, returns a token; `EB6E2CA502645108(token)`
  (0x3C06EA0 -> 0xADE020 -> 0x29D3A60) = RELEASE. `B08642659114809D(A, B, mode)` (0x3C04490 -> 0x2A1DFC0) = rule
  "A implies B", table G_7BC5D38 keyed by A (first arg, 0x2A1E009).
  ON: 0x2A20210 looks up the rules of the acquired hash, inserts each target into the active set (0x2A1E8C0) and
  calls 0x2A1EF10(record, ..) = **cb1** (record+4, 0x2A1EFC7). OFF: 0x29D3A60, when a hash leaves the active set,
  calls 0x29D43D0(record) = **cb2** (record+8, 0x29D4482).
  The meaning of `mode` (0 / 1 / 2) and the level compare at 0x2A20678 were not decoded.
* Sources of 0xAAF0D7B9 (statescan.txt; nobody acquires 0xAAF0D7B9 directly): story000 rules with mode 2 from
  0x27AEA10D (0x2F5BF), [17ca1d94 static 0x1C0] = 0x4E0E2F7B (0x30935), [17ca1d94 static 0x1C4] = 0xB0C1D4F1
  (0x30B6F), 0xD86D2309 (= 08d17348 f_3291D1, 0x306D3). Statics set in 17ca1d94 0x2EC431 / 0x2EC45E.
* Acquirers of 0x4E0E2F7B / 0xB0C1D4F1: 17ca1d94 T5112 (content tracker) only. 0x27AEA10D: c3607fd5 0x9C9CA.
  0xD86D2309: 1b8bd131 0x9EB6F.

## 4. T5112 and the content that holds the pause
* T5112 (17ca1d94; also a T375/T1731 updatable, Tick v6 0x157D91) keeps three GUID sets and tokens:
  VM +40 / token +64 (state [0x1C0]), **VM +48 / token +68 (state [0x1C4] = 0xB0C1D4F1, plus native
  37A6A63FE57FA549(1))**, VM +56 / token +72 (state [0x1CC]). f_157377(this, content, code), codes 0..6:
  2 = add to +48 and acquire if first; 3 = remove from +48, when empty set VM +80 = 1 and raise +104 (wake);
  4 = remove from all three sets; T5112 Tick: `if (+80) { release +68; 37A6A63FE57FA549(0); +80 = 0 } return -1`.
* Feeders: per-content listener T3327 (17ca1d94, interface T4094): v7(bool) -> code 2 / 3; v6(old, new) ->
  new == 2: code 5, old == 2: code 4. Content messages f_157B2D (T16668 -> 0/1, T26993 -> 6 then 2, T28870).
  T4094.s7(true) is called only by f_2E7077 mode 1 (content record flag 0x20 set, B348 stats start,
  DC187D6CAD049810(handle, 2)); s7(false) by f_2E7077 mode 0, f_17AB73(false) (from f_234181) and teardown
  f_17AA72 (f_2E7077 mode 2 and two more sites). f_2E7077 is called from T5590.v8 0x2E706E and its queue drain
  f_2E7362.
* Snapshots (identical in both): T5112 0xFAB5F6D30: set +48 count 1, entry {hash 0x499224ED, GUID
  C5855793-4F54-DA11-B298-AF958981CCDF} at 0xFAB639EE0; **token +68 = 0xB0C1A2F1 (held)**; +64 = +72 = 0;
  +80 = +81 = 0. Of the 11 T5755 content records exactly one has flag 0x20: 0xFAB8DC6D0, VM +128 = 0x12C, handle
  VM +72 = 0x2802, VM +8 -> 48391b87:T1116 with the same GUID (Building a Life). Only f_2E7077 mode 1 sets 0x20.
* The plugin's `flow pass` goes through f_14823C, which switches the content off with native 7467DC6EF5A16C74
  (resultcall.md) and does not run f_2E7077 mode 0/2, f_17AA72 or T3327 v6/v7. resultcall.md already lists
  "calling while the content's script IS running ... not analysed".
* Order of launch and pass inside 13:16:46..13:16:52: NOT determined (no log line marks the launch).

## 5. StopFlow / StartFlow down to the runner (question 3)
* StopFlow 0x38B3B8: `if busy(+48) return; if (!+49) api.s10(); store.s5(false); native 22844F89B113115E(0)`.
  api.s10 = T3830.v14: runner v35 (again: running 0, OnStopped invoked again, restored 0), API +72 = 0.
* StartFlow 0x38B381: `if busy return; if (!+49) api.s9(); store.s5(true); native 22844F89B113115E(1)`.
  api.s9 = T3830.v13: `if (ctx(+48) == null) return 0; runner.s18(); API +72 = 1`. runner.s18 = v31 0x31C7E2:
  `if (context == null) return 0`; take the busy token (acquires game state 0xD296257C when it was free); raise +8
  (wake); **running = 1**.
* Next ticks: Tick sees restored 0 -> f_31CE52 with +216 null -> OnRestored(+96)(context) runs a SECOND time (the
  executor's T12027.v17; effect not analysed), restored = 1, return 0; the following Tick drains the queued events
  (9958F01A's completed port and the direct post) -> 169 -> 170 finished.
* Why it revived: StartFlow calls the runner's Start directly; the pause is only an edge callback (cb1 on the
  OFF -> ON transition of 0xAAF0D7B9) and that state was already ON, so nothing stopped it again. The pause itself
  (T5112 token) was still held at 13:24, so: (a) while it stays on, the flow will NOT be paused by later content
  launches that only feed the same state (no new transition); (b) when it finally goes off, f_38B30F calls
  api.s9 again (harmless double Start).

## 6. Early returns / failure modes of Tick (question 4)
| where | condition | returns | scheduler | +24 |
|---|---|---|---|---|
| 0x81B5C3 | running == 0 | -1 | asleep until the next wake; PostNodeEvent wakes it, it returns -1 again (why the 13:18:22 post was "posted" but never applied) | stays 0 (cause, not effect) |
| 0x81B5D3 | restored == 0 | 0 after f_31CE52 (100 replays per tick, 5 when throttled) | next frame | unchanged |
| 0x81B7D0 | a queue still non-empty after the budget | 0 | next frame | unchanged |
| 0x81B87F | both queues empty | -1 (busy token released) | asleep until the next wake | unchanged |
* Exceptions: Tick has no handler and no await (all delegates it invokes, OnUpdated +80 and commit +32 =
  controller f_38B1AE, are synchronous calls). 0x5D1C00 sets the entry asleep BEFORE calling it and then
  reschedules with the int at [rsp+0x38], which the script path does not initialise; what 0x51860 leaves there on
  a fault was NOT checked. Worst case a fault leaves the entry asleep until the next wake event; it never writes
  +24, so a fault cannot produce the stalled signature.
* Not caused by Tick: +24 = 0 only by v34 / v35 (section 2).

## 7. For the guard (critical facts)
* Signature: runner VM +24 == 0 while controller IsRunning (store) == true and controller busy 0 -> the game has
  paused the flow through state 0xAAF0D7B9 (with controller +49 == 0 no other path gives it).
* Cause in this incident: a launched content (T5755 flag 0x20; its GUID in T5112 VM +48; T5112 VM +68 token held)
  that was then passed through f_14823C. The game releases the pause only via the content-end events (T3327 v7
  false / v6 old==2 -> T5112 code 3/4 -> T5112 Tick); the pass does not produce them.
* StartFlow is a blunt override (it also replays OnRestored once). Untested alternatives: refuse `flow pass` when
  the content record has flag 0x20 / the GUID is in T5112 VM +48, or after the pass feed T5112 code 3 or 4 for that
  content (f_157377(T5112, content, 3|4)) so its Tick releases the token and the controller restarts the flow by
  itself.

## Not checked / open
* Meaning of rule `mode`, of host+0x4C (wake requests are dropped when 0) and of entry+0x47.
* Which event launched Building a Life's content and whether it came before or after the pass.
* Whether the mission script of that content is still running; native 37A6A63FE57FA549 and DC187D6CAD049810 not named.
* The autosave stop at 13:15:55 (before Clear Skies' pass) is NOT explained by this chain.
* No live read; the current state of the T5112 token in the running game is unknown.

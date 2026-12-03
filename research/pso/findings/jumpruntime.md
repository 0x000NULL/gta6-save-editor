# jumpruntime: code-backed values for the jump call recipe (2026-12-02, offline)

Status 2026-12-03: code reading, never tested in the game: ViceHook 'flow jump' was built on it (FLOW.md 'Build
stage'; VH local branch flow-commands) but Route J was not run (Route R reached chapter 2 live; the editor now skips
offline). Corrected since: (b) continuations also resume inline (FLOW.md 'Offline decode'); the ticker not found
here is native code (ticker.md). 'Only a live test can confirm' is still unconfirmed. SP (the research
scratch folder) is now H:/GTA6/research-scratch.

Key `jumpruntime`. Builds on findings/jumpcall.md sections 4-7 and jump.md section 1. Everything here was read from
the exe (`SP/re-flow/img.py`, capstone) and the script listings (`SP/re-vm`); nothing was run in the game.
Re-check: `python research/pso/jumpruntime_check.py SP` (stdlib; 18 checks, prints ALL OK).
Intermediates: `SP/wf1/jumpruntime/` (f3decaf0_full.txt = builtin registration disassembly, rage_methods.txt,
e435.asm = full listing of program e435bf6c, f_6a3e7d.asm, f_82c1d1.asm, f_7eb161.asm, f_1db8cc.asm,
f_2b9018.asm, plan_mtlwake_414.txt; helpers bmeth.py (list a builtin type's bound methods), awaits.py, fnat.py,
scanoff.py, optbits.py).
Builtin type index = handle & 0x3FFFFFFF into the 0x88-byte table at exe 0xABC3CB0 (filled by 0x3DECAF0; index
order = SHVI vi_script.h kBuiltinTypes, which I checked for the indices used here against the registration code).
Builtin method entries are 0x20 bytes, filled by one "binder" function per type (call 0x129D500 per method:
edx = joaat(method name), r9d = return type handle, rax = C++ impl).

## (a) CancellationToken

* The token argument (`T17881.v12` arg 3) is ONE 8-byte cell. Both callers pass the CancellationToken their step
  received: 17ca1d94 f_1e0b26 0x1E0C13 `ldthisind.i64 +32` (SM +32 = arg 1 of T4316.v8 Execute, stored by the
  kickoff f_262d0d 0x262D2A) and 08d17348 f_3abcad 0x3ABDB7 (same pattern). f_703f7d keeps it at SM +40 and tests
  it with `addp 40; callbuiltin builtin[59].m0` (0x704039..0x70403E) = address of the cell.
* builtin[59] = System.Threading.CancellationToken: registered at 0x3DEF36C (r8d = 0xA00AE351, record 0xABC5C08 =
  0xABC3CB0 + 59*0x88, value type, 7 methods, table 0x98C9E10 filled by 0x5DBBC50).
  - m0: name 0x65526783 = joaat("get_IsCancellationRequested"), returns Boolean, impl **0x3DF4B10**: reads the
    cell through the address argument; **cell 0 -> returns false** (`test rax,rax; je 0x3DF4B95` -> result 0).
    A non-zero cell is a pointer to a source object (u16 count at +0x18, bitset at +0x10, checked against
    G_aad4518).
  - m1: name 0x3C453205 = joaat("get_None"), returns CancellationToken, impl **0x3DF4400 writes 0**. So the game's
    own `CancellationToken.None` is the cell value 0.
  - m2/m3 = op_Equality / op_Inequality (0x82782F9A / 0xBED37A21), m4/m5 = Equals (0xFA15A6E7).
* Result: **pass token = 0**. It is the default/None token and IsCancellationRequested is false for it, so the
  "cancelled" branch of f_703f7d (0x704042) and the cancel checks in the applier / job are never taken.

## (b) Async: who resumes, on which thread, and how long the jump takes

### Mechanism (exe)
* builtin[46] = System.Threading.Tasks.Task (record 0xABC5520, method table 0x98CA0D0, binder 0x5DBAF80).
  m0 = get_IsCompleted, impl 0x3DF4D90: **completed = byte [task+0x12] in {5,6,7}** (5 = what SetResult writes,
  0xDD2CE0 -> 0xDD2CF0 with dl=5). m2 (impl 0xDD2CE0) completes a task with status 5; m13 = FromResult
  (0x121E480), m12 = get_CompletedTask.
* Await: the builder helper (08d17348 f_5bf0c9 for Task<int>) calls builtin[71].m36 (71 = System.Rage, impl
  0x1074E60 -> 0x1074EA0). That reads the current script thread from TLS (`gs:[0x58]->[0]->[+0x1478]`, 0x1074ED5),
  stores the continuation (boxed state machine) at task+0x18 (0x1074F60) and links the awaiting task to the awaited
  one (0x1074FC0).
* Completion: 0xDD2CF0 sets the status, propagates results to waiting tasks (+0x20 chain), then for a task with
  flag 0x10 looks up its owner thread by the id at task+8 (0x54BFED0 / 0x4F61F30; skipped if thread state +0x344
  == 7) and calls 0xDD2DD0, which **queues the task on that thread's ready list** (0x2098FB0: array +0x308, count
  +0x304, lock +0x318). It resumes inline (0x3DE05B0) only when a TLS flag (+0xB28) or task flag 0x20 asks for it.
* Resume: the script thread's per-frame update **0x3DE1000** calls the drain **0x3DEB730** before (r8b=1,
  0x3DE10CB) and after (0x3DE1189) running the thread body; the drain loops until the ready list is empty and
  resumes each task with 0x3DE05B0 (status 3 + continuation at +0x18 -> 0x20992B0 -> MoveNext).
* So: **every continuation of the jump runs on the script thread that owns the awaiting task (the thread that was
  current when the await was registered), during that thread's own update.** A native caller must call the jump on
  a live, updating script thread; on a thread that is not updated again the continuations never run.

### What the jump awaits (script)
| await | completes | evidence |
|---|---|---|
| T28395.s1 definition (T7219.v5 -> f_32751b) | synchronously: builds T20758 from 4 natives and returns `Task.FromResult` (builtin[46].m13 at 0x3275A6) | big.asm f_32751b |
| T28395.s2 metadata (T7219.v6 -> f_5fc0bb) | async native `_0x9F27CDC3B3F9CCBF` (handler 0x4503E00 -> 0x4515250). If G_9E25738 != 0 it returns a pre-completed task (0xBCCBE0, status 5) = synchronous. Else it queues a load (0x1ACDB30 / 0x192D780) unless 0x4488660(0x61804A0B) is false (then a completed "false" task, 0x3CEB150 -> f_5fc0bb returns null, jump result 1). G_9E25738 is written only by 0x2B31990 (sets it, then releases waiters 0x1FBA640) and zeroed by the static initialiser 0x2ABC5A6 | exe |
| T10889.s0 solver (f_6a3e7d) | **yields one frame every 8500 loop iterations** (0x6A3FCA..0x6A4041: counter SM+48, then await the task of e435bf6c static 0x300) and awaits T13766.s0 (0x6A41EA, not decoded) | big.asm |
| T5077.s0 applier (f_82c1d1) | awaits the job task (0x82C7D4); the job is a state machine (e435bf6c T928) ticked by `T3813.v7` (0x628E2A) -> e435bf6c f_92E13: **one handler call per tick** | big.asm, e435.asm |
| T18486.s0 (T24837.v8 f_5024f4 -> f_390375) | awaits T26130.s0 (0x3903AE), not decoded | big.asm |

* e435bf6c static 0x300 = a TaskCompletionSource (T1344 = TaskCompletionSource`1, created lazily at 0x3F592 /
  0x124D03) that the script main loop (e435bf6c T1073.v7, the loop that sets SET_THIS_THREAD_PRIORITY) completes
  and clears once per frame through f_E7804 (`f_85fe5(tcs, 1)`; called at 0x1088B4, 0x1089E3, 0x108C9E, ...).
  Statics are per thread (SHVI docs/SCRIPT_MODDING.md: one static block per thread at thread+0x18; not re-checked
  by me), so this is "wait for the next frame of the thread running this code".
* Plan handler f_7eb161 (job state 0): while the applier's progress queue is non-empty (T1502.s33 > 0,
  0x7EB221) it returns 255 (end of tick); otherwise it queues the next plan item (f_e25ce at 0x7EB31B, which starts
  the item's async work at once) and loops back (0x7EB331 -> 0x7EB164) in the same tick. So items whose work
  finishes synchronously are played in the same tick; an item that suspends ends the tick.
* Frame waits inside items: content nodes (T4883 ApplyPort f_1d5794 -> f_124bba) await `T13046.s1` (0x124C03) and,
  when a handle comes back, natives `_0xF7049FB4CE6EA969(h,7)`, `_0xB3482A05B38622A2(h)`, then **await the next
  frame** (0x124D03..0x124DAD) before `_0xD247C0815238CA93` (0x124DDF). The jump to mtl_wake (A03CE927, flags 414,
  `jump_plan.py`) plays 23 such content items (1,212 items in all: 143 owners, 527 members, 542 auto-fired).
  The job ctor and f_82c1d1 read `_GET_GAME_TIMER_NON_SCALED_CLIPPED` (0x8259CC, 0x825F7B, 0x82C6CE) - timestamps;
  whether they gate anything was not decoded.
* **Conclusion: the jump does NOT complete inside the call.** It returns a Task after the first suspension; it needs
  at least one applier Update tick per job state (4-6 states) plus one per suspending item, plus at least 23 frames
  for the content items on the mtl_wake route, plus a frame per 8500 solver iterations. Only the definition and
  (once loaded) the metadata loads finish synchronously.
* **Not found:** who calls the applier's Update (T3813.v7 = T2182 slot 3 = T20431 vtable 7). No callvirt / ldftn /
  ldvirtftn in any program references e435bf6c:T2182 or f_628e2a; `T20431.s7` is called only at 08d17348 0x40C4E5
  (f_40c4e0, no static referrer) and 0e8e47d1 0x25F226 (a world/launch update object, field +48). The bootstrap
  f_9c2e89 adds the applier to the e435bf6c:T391 list (0x9C32A9). So the ticking thread / rate is not proven; the
  game's own launcher evidently gets the job ticked, so a jump started on the story thread should progress as the
  game's does.

### Completion test for a native caller
* Returned Task: done when byte [task+0x12] is 5, 6 or 7 (IsCompleted, 0x3DF4D90). For a task produced by the
  builder, f_5bf093 writes the int result to VM field +16 (object +0x18) before completing it; for an immediate
  refusal the builder uses FromResult (m13) whose result layout I did not check. Simpler and code-backed: poll
  controller byte [obj+56] (busy, cleared at the end of f_703f7d 0x7040EC..0x7040F0) and IsRunning.

## (c) Allocating the target set (T8699)

* Case 151 ("newstruct", the op f_1e0b26 uses for T8699 at 0x1E0B72): resolves the token to the program's
  record, then `cmp dword [rec+0x6c],0; js 0x3DE9936` (0x3DE4106..0x3DE410F): if bit 31 is set it replaces rec by
  the value stored for rec in the override hash map (count-1 mask G_aae3870, buckets G_aae3878, 16-byte entries
  {key rec, value rec}, murmur-style mix 0xFF51AFD7ED558CCD / 0xC4CEB9FE1A85EC53), then `call 0x7CD470(&out, rec)`.
  0x7CD470 allocates (0x54FD2C0 size, 0x5369240 alloc), runs the type hook `[rec+0x90]` only if byte
  [rec+0x6D] & 0x40, stores to `*out` and card-marks `out` if it lies in the old space.
* Case 153 ("newobj"): same lookup (js 0x3DE9899), then `0x12D1D40(rec, 0)` returns the object in rax; it has a
  special table (G_98c16e8) for task-like types and then reads [obj+8] as a thread id (a fresh plain object has 0
  there, so nothing happens).
* T8699 (b6cb0ceb): +0x6C = 0x000C0022 in the file -> bit 31 clear, byte +0x6D = 0x00 (no hook). Bit 31 is a
  run-time flag (same test in 0x3CEB150 and VM case 141 per SHVI); I did not find who sets it.
* Recipe: read the runtime record; **if int32 [rec+0x6C] >= 0 use it directly**, else look it up in the override
  map exactly as 0x3DE9936 does (or refuse). Then call **0x7CD470(&out, rec)** - the same helper the game's own
  code path for this type uses (case 151). 0x12D1D40 is equivalent for this type but adds the task special-casing;
  it is not "safer". Neither helper keeps the object alive: GC safety of a raw native pointer stays a live check.

## (d) The game's own call order (launch pipeline)

* 17ca1d94 f_1db8cc (pipeline T877 MoveNext) runs ONE stage per pipeline run: `switch (+60)` at 0x1DB9AE:
  0 -> T2098.s4, 1 -> s5, 2 -> s6, 3 -> s7 (labels +88 = 362873406, -1357417637, -225013444, 483287534; not
  cracked), then runs the collected step list (T7283.s0 -> T23918.s2, 0x1DBC50). For 0e8e47d1 T3027:
  v4 = inherited 142806@import2 (not read), v5 = f_27a6a6 -> f_1543d5, v6 = f_27a708 -> f_13a9be (a wrapper
  with natives `_0xAD99F2BEBF0B1BA8`, `_0xD0D3FDB70A5FEE95` token checks; not decoded), v7 = f_127f65.
* So T3027.v5 (mode 1) and T3027.v7 (mode 3) are **separate pipeline runs**, not one list. One starter, 17ca1d94
  f_2b9018, runs mode 0 (0x2B937A); the other starter f_231b10 passes its own +32. Which launch runs mode 3 before
  mode 1 was not established.
* Within T3027.v5 (f_1543d5) the order is code-backed: T7983{true} (busy token) -> [T11945 warp if `warpplayer` and
  `warplocation`] -> **only if `flowskiptargets` (0x4118ACD2) is present and non-empty** (0x15461C, 0x154626):
  T25144{ids, 414 or 446} (skip, i.e. Jump(restart=false)) -> **T2433{true} = StartFlow** -> T14454 -> T28227;
  then (always, L_1547F5) T7722 ... T20802 ... T5641.s8. StartFlow is appended only together with the skip.
  T3027.v7 (f_127f65) ends with T2433{false} = StopFlow. The step T18447.v8 (f_3a7d55) calls controller
  s0 (StartFlow) or s1 (StopFlow) synchronously, nothing else.
* So the game's skip relies on StopFlow having run in an earlier pipeline run (otherwise f_703f7d refuses because
  IsRunning is true) and on a separate StartFlow step instead of restart=true. Our order (StopFlow, Jump with
  restart=1 or Jump then StartFlow) matches the effects; restart=1 does in f_703f7d exactly what StartFlow does
  (busy=0; if !+49 api.s9; store.s5(true); native `_0x22844F89B113115E(1)`), minus StartFlow's busy check.
* Flags: 30 = 2|4|8|16; 414 = 30|128|256; 446 = 414|32 (+32 when the content GUID equals one of the two constants at
  0x154646 / 0x154696). Per f_ba434 (jump.md) flags 32/128/256 become ApplyPort option bits 64 / 256 / 512 (512 only
  on played, not auto-fired items). The content behaviour T4883 (f_1d5794 / f_124bba) tests only option bit 4.
  **What option bits 64 / 256 / 512 change was not established** (a text scan finds many candidate tests in
  17ca1d94; not narrowed to ApplyPort bodies). Use 30 (objective jump) unless a live test shows 414 is needed.

## (e) Does StopFlow leave anything the jump depends on?

* Controller StopFlow T17881.v5 (0x38B3B8): returns if busy; if !+49 api.s10; store.s5(false); native(0).
* api.s10 = T3830.v14 (f_bbe4e): `runner.s22()` (T15749.v35 f_31c95d: running +24 = 0, release the runner's busy
  token +144 via `_0xEB6E2CA502645108` when its count reaches 0, complete a pending waiter) and api+72 = 0.
  **It does not touch api+48 (the current FlowContext)**, which T3830.v15 reads at 0x3E74C0 (`api.+48.s4()`,
  context info) without a null check, nor the definition / metadata providers. The jump's only state guards are
  controller busy (+48 VM / +56 object) and store.s4 (IsRunning), both satisfied after StopFlow.
* Not checked: whether runner events queued before StopFlow (+152 / +168) survive Initialize(ctx) (T15749.v14).

## Updated recipe (changes against jumpcall.md section 5)

1. Thread: call on a live script thread that keeps being updated (story000 thread). **Code-backed**: continuations
   are queued to the owning thread's ready list and run in its update 0x3DE1000 (section b).
2-3. Runner / controller lookup unchanged.
4. StopFlow 0x38B3B8 (sync). IsRunning -> false. Leaves api+48 intact (section e).
5. Target set: record = typeRecord(b6cb0ceb, 8699); require int32 [rec+0x6C] >= 0 (else override lookup as
   0x3DE9936); allocate with 0x7CD470(&out, rec); init as f_1e0b26; Add per id (T8699.v13 0x1EFC10).
6. Jump 0x7BC90E argc 5 {controller, set, flags, **token 0** (= CancellationToken.None, IsCancellationRequested
   false: 0x3DF4400 / 0x3DF4B10), restart 1}; retc 1 = Task.
7. Completion: **asynchronous, many ticks.** Poll per frame: done when controller byte [obj+56] == 0 again or
   byte [task+0x12] in 5..7. Do not hold raw pointers (set, task) across frames without re-validating them.
8. Flags: 30 (code-backed for the objective jump); 414 adds ApplyPort option bits 256/512 whose effect is unknown.

## Only a live test can confirm
* That the story thread (or whichever thread runs the plugin's script_call) actually ticks the applier (T3813.v7);
  the ticker was not found statically.
* Real duration (ticks / frames) of a chapter-2 jump; whether T13046.s1 waits on screen fade (T7817.v9 checks
  IS_SCREEN_FADED_OUT per jump.md).
* GC safety of the native-held set between allocation and the jump call; whether any override (rec+0x6C bit 31) is
  active for T8699 at run time.
* That G_9E25738 is non-zero in a loaded story session (metadata load synchronous).
* The task result layout for the immediate-refusal path (FromResult).

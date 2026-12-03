# jumpcall: the built-in flow jump, who uses it, and how native code could call it (2026-12-02, offline)

Status 2026-12-03: code reading; the recipe of section 5 (updated in jumpruntime.md) was built as ViceHook 'flow jump'
(VH local branch flow-commands) but never run: Route R ('flow pass') reached chapter 2 live on 2026-12-02 and the editor
now skips offline (REPO/storyskip.js). The live checks of section 7 were not done. SP (the research scratch folder)
is now H:/GTA6/research-scratch; the full rpf-story000 and rpf-packs extracts searched in section 2 were not copied.

Key: `jumpcall`. Program ids: `08d17348` = shared runtime (listing `big.asm`), `17ca1d94` = story flow types
(`flow.asm`), `5b5eeffe` = story000 (`story000.asm`), `0e8e47d1` = story library (no listing; use
`vmdis.py 0e8e47d1 0x<off>`), `b6cb0ceb` = core collections library. "VM field +X" = object offset +8+X.
Re-check tool: `research/pso/jumpcall_check.py SP`. Sketch: `research/pso/jumpcall_sketch.cpp` (untested).
Helpers and intermediates: `SP/wf1/jumpcall/` (`up.py` callers of a call/slot/newobj key, `climb2.py` call chain
upward using the listing headers, `ids.py`/`ids2.py` id comparisons, `bsearch.py` raw byte search, disassembly
snippets `f_703f7d.asm`, `f_3e72a1.asm`, `e8e_1543d5.asm`, `e8e_127f65.asm`, `f_2daee9.asm`, `f_5ee1f1.asm`).

Tool caveat found on the way: `vmdis.py` prints the operand of `push.f32` (op 47, also used for type tokens) without
its low byte (line 142 uses b[1..4]); e.g. `push.f32 0x6c` in 17ca1d94 f_11b3b3 is really token 0x6cdc = 08d17348
T21634. `ldsfld.w`/`ldgfld` operands shown with `{f32}` have the same issue only if they share that path (not checked).

## 1. The jump API (controller 08d17348:T17881)

T17881 implements IFlowController T17986 at vtable 4 (`tinfo.py 08d17348 17881`), so:

| interface slot | vtable | code | what it does (listing) |
|---|---|---|---|
| s0 | v4 | 0x38B381 | StartFlow: if busy return; if !+49 api.s9 (runner Start, T15749.v31); store.s5(true); native `_0x22844F89B113115E(1)` |
| s1 | v5 | 0x38B3B8 | StopFlow: if busy return; if !+49 api.s10 (runner stop, T15749 v35); store.s5(false); native(0) |
| s2 | v6 | 0x38B3ED | IsRunning = store.s4() |
| s8 | v12 | 0x7BC90E | **Jump(ISet<int> targets, int flags, CancellationToken, bool restart) -> Task<int>** |
| s10 | v14 | 0x38B44A | FindNode(predicate): first node of the definition whose data the predicate accepts |
| s12 | v16 | 0x38B340 | resume if +50 and not busy (like StartFlow) |

Fields, from the constructor 08d17348 `f_6f7ad4` (called by the bootstrap `f_9c2e89` at 0x9C32CC, which then
registers the object in the DI container): VM +0 = T3830 flow API, +8 = runner T15749, +16 = T4813 notifier,
+24 = state store (IFlowState T15219, 17ca1d94:T3869 for story000), +32 = ctor arg 5, +40 = new e435bf6c:T1344,
+48 u8 busy, +49 u8 "do not touch the runner", +50 u8 resume flag. Object offsets: +8, +16, +24, +32, +40, +48,
+56, +57, +58.

### Jump body (`f_7bc90e` kickoff -> thunk `f_75b67b` -> MoveNext `f_703f7d`, big.asm line 2468451)
State machine: +24 this, +32 targets, +40 token, +48 flags, +52 restart.
1. `+48 busy` set -> result 1 (refused).
2. `store.s4()` true -> result 1 (refused). **store.s4 = T3869.v9 (`f_ff9b0`) = byte +12 of the header struct at
   T3869+8 = save field `$0x34a340f1.8ef931f5` "IsRunning"** (schema `34a340f1`: 20 bytes, 5@+0, 5@+4, 5@+8,
   bool 8ef931f5 @+12, bool 35500787 @+13, 5@+16; getters v5..v14 read +0,+4,+12,+13,+16). IsRunning is True in all
   10 dumped saves (6 written by the game). So in normal play the jump refuses unless StopFlow ran first.
3. busy = 1; await `api.s11(targets, token, flags)` = T3830.v15 (`f_77a975` -> `f_6f352d` -> `f_3e72a1`).
4. token cancelled (builtin[59].m0 on the token cell) -> busy = 0, api.s9 (runner start), result 0.
5. result context non-null: `api.s2(ctx)` = T3830.v6 (stores ctx at api+48 and calls runner IFlowRunner.s1 =
   T15749.v14 Initialize(ctx, definition)); `store.s24(ctx)` = T3869.v29 (rewrites the whole ScriptFlow save block
   from ctx); `notifier.s0(true, none)` (T4813: implementations T8660 / T12747; GUESS: asks for a save); result 0.
   If restart: busy = 0; if !+49 api.s9 (runner Start); store.s5(true) (IsRunning); native `_0x22844F89B113115E(1)`.
6. null context -> result 1. Always busy = 0 at the end.

### T3830.v15 (`f_3e72a1`, big.asm line 1403494)
returns null if `targets` is empty (b6cb0ceb T6972.s0); awaits definition (`T28395.s1`) and planner metadata
(`T28395.s2`); runs the backward solver `T10889.s0(meta, targets, token)`; if `(flags & 2)` builds the auto-fire
chooser T15386(meta, def); applier `T5077.s0(currentCtx.s4(), plan, def, flags, token, chooser)`; awaits
`T18486.s0()`; returns the applier's new context. The applier (`f_82c1d1`) fails when flags&2 and no chooser,
and passes `(flags&2)==2`, `(flags&4)==4` to `f_825967`; the other flag bits go into the fast-forward job T14500
(field +16) and were not decoded.

Flag values used by the game: **30** (0x1E, objective jump T4316) and **414 / 446** (0x19E / 0x1BE, launch path;
+32 when the launched content GUID is one of two constants in 0e8e47d1 0x154646..0x1546d3).

## 2. Who calls it

Only two call sites of `T17986.s8` exist in all 745 programs (`up.py v:08d17348:17986:8`), and `T4540.s11` has
one (f_703f7d). Both callers are **steps** of a data/config-driven step framework (base 08d17348:T24338, 238
implementers; a step is created from a config object by the factory table at T13558+40, `f_29ebf6`; story000
setup `f_4347a` 0x50831 installs the factory list built by 0e8e47d1 `f_1ce006` from the iterator T6471, 64 entries).

### A. Launch with "flow skip" (generic step T12584, body `f_3abcad`)
* Step T12584 (config 08d17348:T25144: VM +16 int[] node ids, +24 flags) -> `controller.Jump(set(ids), flags,
  token, false)` (restart = **false**).
* T25144 is built by 0e8e47d1 `f_1543d5` (MoveNext of T3027.v5, a stage of the 17ca1d94 pipeline T877 whose stage
  slots T2098.s4..s7 are run by 17ca1d94 `f_1db8cc`). It reads a property bag (b6cb0ceb T8135, keys are joaat of
  lowercase names, cracked here): `warpplayer` (e08f10bd), `warplocation` (2e5d66d0), **`flowskiptargets`
  (4118acd2, int[])**, `replaylaunch` (248b4050), and appends to the step list: T7983{true}, warp T11945 (if
  warpplayer and warplocation), **T25144{flowskiptargets, 414 or 446}**, **T2433{true} = StartFlow** (T2433 is the
  config of step T18447 whose Execute `f_3a7d55` calls StartFlow / StopFlow by its bool), T14454, T28227, T7722 ...
  The sibling stage T3027.v7 (`f_127f65`) appends T7722, `fadeout` (45538a85) handling, T7335 (120000),
  **T2433{false} = StopFlow**. In which order the stage lists run was not determined.
* `flowskiptargets` is written by 08d17348 `f_68153e` (big.asm line 2309746): it runs `controller.FindNode`
  with predicate `f_1fad18` = "node data implements T1888 and its value equals the requested id (T3449 =
  objective node 8ea8f71f, s0 returns the objective id) or implements T7737 and its list contains it (T280)",
  and puts `[that node id]` under `flowskiptargets`, plus `skiptarget` (1bf91a6b), `networkid` (835c2247).
* Chain upward (`climb2.py 08d17348 68153e`): f_68153e <- f_767804 <- f_7a1ffe <- f_7a9c68 <- 17ca1d94 `f_49e46`
  <- **17ca1d94 T1182.v6 / v10** (`f_1d79b6`, `f_1d7a84`): when the UI event channel `feed` (6bad79f2) has a
  message whose action is **`feedaccept`** (98401679), it closes all UI apps (`_CLOSE_ALL_UIAPPS`) and launches
  with the id stored at T1182+24. That id is stored by T1182's event callback `f_1d78fd` (registered by T1182.v4 via
  native `_0x6798EC4CB000A1CB(0x14b6ffaa, cb)`) from events of type 0xb840a88c (+8 int). Those two hashes are not
  cracked. The second caller of f_767804, `f_7e40bc` (08d17348, near T28552), has no static caller in the xref DB.
* **Feature (inference, not proven):** accepting a notification in the phone/UI *feed* launches the content tied to
  an objective and fast-forwards the story flow to that objective's node, with optional player warp and fade;
  the `replaylaunch` key suggests replays use the same launcher. Not dead code (the UI handler and the launcher are
  wired in story000 setup), but which feed items carry an objective id was not traced.

### B. Objective jump step T4316 (17ca1d94; body `f_1e0b26`, flow.asm line 636595)
* Config 08d17348:T21634 (VM +12 int objective id, +16 bool restart), set by T3327.v4 `f_1d0674`.
* Execute (T4316.v8 `f_262d0d`): `controller.FindNode(f_11b3fb)`: node data is T3449 (type 8ea8f71f) with
  objective id == config id and (`unlock` 98bab591 or `activate` e64e0807 true), or T280 whose list holds the id;
  none -> result 4; else `controller.Jump({node}, 30, token, config.restart)`.
* Factory: entry 28 of the 64-entry iterator 0e8e47d1 T6471.v7 (`f_2daee9` case 28 -> 17ca1d94 `f_11b3b3`:
  {typeof T21634, factory f_49517 -> new T4316, +16 = controller}).
* **No producer found:** T21634 is never instantiated by script code (0 newobj/newstruct sites in all programs;
  only one cast). Its type hash bd376ebef7663162 occurs in no extracted uncompressed file other than the program
  itself (`bsearch.py` over rpf-story000, rpf-story000_script, rpf-data, rpf-common, rpf-script, rpf-packs).
  Step configs can also arrive by thread message `run` (1109b569, handler 08d17348 `f_9277e1`, also `cancel`,
  `closed`), and config types are registered with a serializer (08d17348 T29109.v7 `f_5ee1f1`), so a data or
  debug producer may exist that I could not see. Status: reachable framework, producer unknown.

### Save header +0x154
No path from the save header word +0x154 to either caller was found; the jump's inputs are an objective id
(T1182+24 from an event, or T21634 config) or a node-id array (bag / T25144 config).

## 3. Type 8ea8f71f and property 1abb5826
* The names study's dictionary result (`names_hashes.json`, tier A): 1abb5826 = `objective`, 98bab591 = `unlock`,
  e64e0807 = `activate`; `names_types.json` nicknames 8ea8f71f `objective`. The code agrees: T3449 (= 8ea8f71f)
  implements 08d17348 T1888 whose s0 (`e2ddb`) is the id compared by both predicates.
* 477 distinct ids on 502 nodes (498 objective nodes + 4 of 5b921995). 98bab591 = 1 on 482/498, e64e0807 = 1 on
  432/498.
* Comparisons (`SP/wf1/jumpcall/ids.py`, `ids2.py`): content name hashes 0, content kinds 0, registry keys 0,
  node ids 0, completion lists of the 4 game saves 0, text keys 2 (both "Donnie's Drop"); **120 of 477 equal the
  field `#a3a8a292` of registry entries** (messages / tips of types 0ddccd3d 36, 47cee5d8 25, 719258ad 14,
  8ea7fe68 14, 64e404b5 13, c9e6efcc 12, ...; e.g. "i think u should steal peggys scooter..", "Signal is beeping
  near this fishing spot."). So `#a3a8a292` is a reference to an objective (the older "completion id" reading is
  not supported by the saves' completion lists). What string the ids hash was not found.

## 4. Guards: when the jump refuses
* `busy` (controller +48 / object +56): set from the start of a jump until it finishes or is cancelled; StartFlow,
  StopFlow and resume also return early while it is set.
* `IsRunning` (state-store header byte, save `8ef931f5`): true whenever the story flow runs, i.e. always in normal
  play; false only after StopFlow. Who calls StopFlow besides the step T18447 was not traced (T15219.s5 has 7
  call sites: T17881 v4/v5/v16, f_703f7d, T20506.v9, f_6f7ad4 (ctor), f_76f8a3).
* Empty target set or a failed plan (null context) -> result 1, flow left as it was (stopped if you stopped it).

## 5. Call recipe for a native plugin (UNTESTED; style of the proven PostNodeEvent recipe)
1. Thread: a script thread that imports 08d17348; prefer the story000 thread (root program name hash 0x5B5EEFFE)
   because the jump is async and its continuations are driven by the script task machinery of the thread it runs on
   (GUESS). Set thread+0x10 = 1 around each script_call (as flow.cpp does).
2. Runner: as flow.cpp (heap scan for 08d17348 T15749, the one with most active nodes).
3. Controller: heap scan for objects whose header (masked 0x00FFFFFFFFFFFFFF) == typeRecord(08d17348, 17881) and
   whose `[obj+16]` == that runner. Check `[obj+8]` has header typeRecord(08d17348, 3830) and `[obj+32]` header
   typeRecord(17ca1d94, 3869). Refuse if byte `[obj+56]` != 0.
4. StopFlow: script_call {0x38B381 is START, **0x38B3B8 is STOP**, program 08d17348}, argc 1, args {controller}.
   It is synchronous. IsRunning is then false (readable via IsRunning 0x38B3ED, argc 1, ret 1).
5. Target set (an object is required; no entry point takes plain integers: the only two callers build the set
   themselves):
   * comparer = script_call {0x3426C, b6cb0ceb} argc 0, ret 1 (EqualityComparer<int> factory; the game caches it in
     b6cb0ceb static 0x3c8). b6cb0ceb's program pointer: import entry of 08d17348 with name hash 0xB6CB0CEB.
   * set = allocate typeRecord(b6cb0ceb, 8699) with the VM's newobj helper **exe RVA 0x7CD470
     `void(uint64_t* out, TypeRecord* rec)`** (VM case 151 at 0x3DE4115..0x3DE4120 calls it with rcx = &out,
     rdx = record; it does the old-to-young card mark on `out`).
   * init exactly as 17ca1d94 f_1e0b26 0x1E0BD6..0x1E0BFE: VM +16 (obj+24) = comparer, +4 (obj+12) = 0,
     +0 (obj+8) = 0, +8 (obj+16) = -1, +12 (obj+20) = 0.
   * for each target id: script_call {0x1EFC10, b6cb0ceb} = T8699.v13 Add (`f_161789`), argc 2 {set, id}, ret 1.
   * Risk: Add allocates (buckets); a young-space GC there would move the set while the plugin holds a raw pointer.
     Check the header is still the T8699 record after the Adds; a real fix is to keep the set in a VM-visible slot.
6. Jump: script_call {0x7BC90E, 08d17348}, argc 5, args {controller, set, flags, token, restart}, retc 1 (Task).
   flags: 30 (what the objective jump uses) or 414 (launch path). token: one cell; 0 = default token (GUESS: the
   builtin IsCancellationRequested of a default token is false; the builtin table 0xABC3CB0 is filled at run time,
   so not checked). restart: 1 (or 0 and call StartFlow 0x38B381 yourself afterwards).
7. Completion: asynchronous. Done when byte `[controller+56]` is 0 again. Success: the runner's context pointer
   `[runner+8]` is a new FlowContext, IsRunning is true again (restart=1), and the active dictionary is the planned
   state. Failure leaves the flow stopped: call StartFlow. The Task's result (0 ok / 1 refused) can also be read from
   the returned Task object (layout not decoded).
8. Targets: any node ids of the 13,339-node graph; the solver plans backwards from them over the dada metadata
   (structure.md 3.3). What "reached" means for a target (active vs. fired) depends on the undecoded fast-forward
   job T14500.

## 6. Risks: what the game's own launcher does that a bare call skips
* Launch path stage lists (0e8e47d1 T3027.v5 / v7): busy-token step T7983 (step class T7339 uses natives
  `_0xA2BD4F18E965537B` / `_0xEB6E2CA502645108`), optional player warp (T11945 from `warpplayer` /
  `warplocation`), screen fade (`fadeout` key -> T10757), StopFlow and StartFlow steps around the skip, a 120000
  (ms?) step T7335, `_CLOSE_ALL_UIAPPS` before the launch, then the launched content itself (T877 pipeline). A bare
  jump does none of this: no fade, no warp, no mission script launch or cleanup.
* The jump itself rewrites the whole ScriptFlow save block (T3869.v29) and pokes the notifier T4813 (may cause a
  save), and replaces the runner context: nodes that were active and are not on the plan are dropped by the applier
  in ways not decoded (T14500), and content switched on by dropped content nodes (GUID natives, structure L2) may stay
  on. Persistent holders (dd87b432 etc.) and tokens/flags written by skipped nodes are not replayed unless the job
  does it (unknown).
* With restart=0 and no StartFlow afterwards the story stays frozen (IsRunning false is saved by the next save).

## 7. Open
* Order and trigger of the T877 stage lists; who emits the 0x14b6ffaa / 0xb840a88c event that arms T1182.
* Producer of T21634 configs (data or debug); producer of the `run` thread message.
* Flag bits other than 2 and 4; the fast-forward job T14500 (`f_825967`, 0x824143..0x82630a).
* Whether the solver/metadata loads complete synchronously (then the whole jump finishes inside the call).
* Live checks needed: token = 0 accepted; allocation from native code on the script thread; GC safety; thread.

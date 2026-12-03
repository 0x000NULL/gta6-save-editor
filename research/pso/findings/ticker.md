# ticker: who drives the jump's fast-forward job, and what the context swap does to the old state (2026-12-02, offline)

Status 2026-12-03: code reading, never tested in the game: Route J was not run (Route R reached chapter 2 live on
2026-12-02; the editor now skips offline with REPO/storyskip.js). The context-swap result (the jump REPLACES the
save's lists) stands in FLOW.md 'Build stage'. The runner itself is ticked through the same native host
(stall_tick.md). SP (the research scratch folder) is now H:/GTA6/research-scratch.

Key `ticker`. Static only (exe via SP/re-flow/img.py + capstone, script listings in SP). Nothing was run in the game.
Re-check: `python research/pso/ticker_check.py SP` (stdlib, 29 checks, prints ALL OK).
Intermediates: SP/wf1/ticker/ (binder_29ce340.txt, f_29ced60.txt, f_29cf910.txt, f_29e5a80.txt, f_950bbf.asm,
t12904_impls.txt, callers.py = rel32/abs-pointer caller search).

## 1. Who ticks the applier (T3813.v7 Update) - SOLVED

The static search of jumpruntime found no script caller because the caller is NATIVE: the exe binds a set of
e435bf6c "component" interfaces by method-name hash and calls them itself.

### 1.1 The interface
* `e435bf6c:T2182` (hash fc074b84560100a3) is an updatable interface with 4 slots. The exe resolves it at
  0x29CE580 (type record -> G_7BC4D40) and its methods by joaat name (binder 0x29CE340, `mov edx, name` +
  `call 0x5CDA060`, slot index stored to a global):
  | slot | name hash | name (joaat checked) | global | applier impl |
  |---|---|---|---|---|
  | s0 | 6ca0bb69 | get_RequiresUpdate | G_6962124 | 40c478: `return this.+0` |
  | s1 | 44f71848 | add_RequiresUpdateChanged | G_6962128 | 40c482: Delegate.Combine on +8 |
  | s2 | b48b1bbf | remove_RequiresUpdateChanged | G_696212C | 40c4b1 |
  | s3 | 6db1409b | (not cracked; the Update) | G_6962120 | T3813.v7 0x628E2A |
  (name -> slot pairing by the vtable shape; s3 is the only remaining slot.)
  Same binder, other groups: e435bf6c:T388 `OnUpdate` (0xfe3f98a4), T2057 (4 methods, same shape as T2182, flag
  entry+0x46), T375 / T1731 (flag entry+0x44). The flow runner T15749 implements T375 (vtable 6 = 0x81B5B8 Tick)
  and T1731, i.e. the runner Tick is driven by the same machinery (not followed further).
* T3813 (applier) : T20431 implements T2182 at vtable 4 (tinfo 08d17348 3813).
* Update (0x628E2A): job (+32) null -> RequiresUpdate(+0)=0 and raise +8(this,false); job cancelled -> clean up and
  same; else `e435bf6c:f_92E13(job)` (one handler per call).
* The applier sets RequiresUpdate=1 and raises the event (this,true) right after it creates the job:
  f_82c1d1 0x82C762..0x82C78C.

### 1.2 Registration (once, at story000 start)
1. e435bf6c f_E7678 (called by story000 entry 0x51C07 with setup delegate f_4BC06): builder T1397 {+0 scope T1646
   {+0 List T391, +8 built flag}, **+18 = 1** (0xE7693)}; runs setup(builder) synchronously (0xE76C4).
2. setup -> 08d17348 f_9c2e89 (story000 0x50428, arg0 = builder): every service object is added to the scope list
   (`if !list.Contains(x) list.Add(x)`, T391.s29 / s13), the applier at 0x9C32A9. T391 is a List (ifaces
   IEnumerable/ICollection/IList); it is a services list, not an update list.
3. Readiness poll f_DE590 -> f_9C713 -> Build f_8BDD4: copies the list, marks scope built (+8=1, later Adds are
   ignored), returns config T2204 {+0 services, +8 prio, +12 = b+16, +13 = b+17, **+14 = b+18**} (0x8C02F..0x8C072).
   Setter f_8BDB2 (b+18 = 0) has no static caller in any program (xrefs), so story000's config+14 = 1.
4. Main loop e435bf6c T1073.v7 (f_107A19) state 0: `host = native _0x584E70EE794A16F5(copy of service array,
   config+14, hash)` (0x107ACE) -> stored at loop+56. Handler 0x29CC220 -> 0x29CE220 -> ctor 0x29CED60:
   host+0x48 = current script thread, host+0x51 = config+14, host handle appended to global registry
   (count G_7BC4D64, array G_7BC4D68), then for every array element 0x29CF910: if it implements T2182, entry =
   0x29D05A0(host, obj) and 0x193B8D0 stores Update (entry+0x18), calls get_RequiresUpdate (entry+0x45) and
   subscribes RequiresUpdateChanged with native callback 0x29CF6B0 -> 0x29CF630 (`entry+0x45 = arg`).
5. Main loop, on start (0x108B65): `if config+14: host.s1(true)` = native 0x29D0D20 SetEnabled: host obj+0x58
   (= host+0x50) = 1 and global counter G_7BC4D78 += 1; at loop exit host.s1(false) (0x108BF7).

### 1.3 Per frame
* Native task 0x29ED110 (callback registered in the game's task graph by 0x29EB630 at 0x29EBAAC; that setup is
  called from 0x1E00D70): returns at once if G_7BC4D78 == 0; else for each registered host:
  0x44F550(host, mask = byte [G_7BC4FF0+0x6F6]).
* 0x44F550: skip unless host+0x51 == 1 and host+0x50 == 1; skip if `byte [thread+0x39E] & mask` (thread = owner,
  0x4F61F30(host+0x48)). thread+0x39E is written only by SET_THIS_SCRIPT_CAN_BE_PAUSED (0x3EB948C). The mask byte
  is set by 0xB1AE10 -> 0x29E0890 (r8b at 0x29E08A9) from a game-state query; that it is the pause state is
  INFERRED from the pairing with can-be-paused, not decoded. Then 0x44F5A0(host, 1).
* 0x44F5A0 mode 1 -> 0x29D0DC0: for every entry (0x50 bytes, array host+0x10, count host+0xC):
  `+0x45 == 1 && Update != 0 -> 0x53171D0(host, entry, 2)`. Enabled host -> 0x53172B0 only marks kind 2 pending in
  slot table G_6962150[entry+0x4A].+0xE.
* 400 slot tasks (callback 0x29ED500, created in 0x29EB630, 0x29EBD7E) -> 0x29E5A80(slot): drops the pending bits
  if the owner thread's state byte +0x344 is not 1, 2 or 3; else enters the owner script thread's scope
  (0x66080, same helper script_call uses), sets TLS +0xB28 = 1 (the "resume inline" flag of jumpruntime b) and
  calls Update through 0x29D0F30 -> 0x51860 (script call).
* The script main loop's own per-frame `host.s0(mode)` (f_E7804, called with mode 0 or 2 only) never reaches the
  Update group (0x44F5A0 runs it only for mode 1). The applier is ticked only by the native task.

### 1.4 Consequences
* Rate: at most one Update (= one job handler) per run of the slot task, i.e. per frame while RequiresUpdate is
  set. (That 0x29ED110 / the slot tasks run every frame is inferred from their being task-graph nodes; the graph
  scheduling itself was not decoded.)
* Thread: Update runs in the context of the thread that created the host (story000), whatever thread the plugin
  used to start the jump; the job's awaited Task completes there, and the awaiting continuations are queued on the
  thread that registered the await (jumpruntime b).
* Skipped when: story000 host not enabled (config+14; default 1), game in the masked state and story000 can be
  paused (main loop calls SET_THIS_SCRIPT_CAN_BE_PAUSED(0) only if config+12 = builder+16, whose setter f_8BDBE has
  no static caller; the default of thread+0x39E was not read), story000 thread state not in {1,2,3}. Screen fade,
  front end, flow stopped: no test of these in this path (flow running is irrelevant: the applier is a separate
  service).

## 2. The two undecoded awaits
* **T13766.s0 (solver 0x6A41EA)** = alternative chooser for merge owners with more candidates than needed. All four
  implementations (T17801.v4 0x387482 default, T8591.v4 0x1AABF4, T21340.v4 0x43A8E3, T24456.v4 0x4ECD2D, all
  constructed in f_9c2e89 0x9C31F2..0x9C3216) contain no await and return through Task.FromResult
  (builtin[46].m13 = joaat FromResult): **synchronous, cannot block**.
* **T18486.s0 (end of T3830.v15)**: T24837.v8 f_5024f4 -> f_390375 -> `+32 = T16866.s0(T24837.+32)`;
  `+32.T28024.s0().T26130.s0()`. The only T26130 implementation is 17ca1d94:T3839 (built by story000 0x29B0E with an
  empty collection 08d17348:T17616 at +0). Its body f_225828 loops over that collection and awaits, per entry,
  f_1529f9, which collects tasks (T19965.s1) and awaits `Task.WhenAll` (builtin[46].m9, name 803d5279 = joaat
  WhenAll). With no entries it completes at once. **What gets registered in that collection and whether those
  tasks can wait on frames: NOT determined.**

## 3. Conclusion for a plugin
A bare `Jump` (0x7BC90E) called on the story000 thread is driven to completion by the game's normal frame loop: the
applier switches its own RequiresUpdate on, the native host task calls its Update once per frame, and the awaits
resume on story000. Nothing has to be ticked by the caller, provided story000's main loop is running (host created
and enabled) and the game is not in the masked (pause) state. Fallback only if a live test shows the job stalls:
call `T3813.v7` (code offset 0x628E2A, program 08d17348) with argc 1 {applier}, retc 0, through script_call on the
story000 thread once per frame; find the applier by scanning the GC heaps for objects whose +0 is the runtime type
record of 08d17348:T3813 (as flow.cpp does for T15749). This doubles the tick rate while the native path also runs;
the effect of that was not analysed.

## 4. Context swap (f_703f7d step 5)
* `api.s2(ctx)` = T3830.v6 f_BBD88: api+48 = ctx; runner(+8).T24109.s1(ctx, api+16) = T15749.v14 f_31C742:
  runner+120 = arg, **runner+0 = new ctx (plain replace)**, +216 = array of the new ctx's active nodes, +224 = 0,
  invoke event +88 (ctx). No exit / OnNodeExit / finished-list entries for the old nodes.
* The only subscriber of event +88 (T24109.s2, single site 0x413E1E in binder f_413D76) is the executor T12027
  (T29280 slot 5 = T12027.v16 f_8D7DF0). If ctx differs from its +176 it queues f_8D95D2 on its serial queue +72
  (e435bf6c f_DFF76) and stores the new ctx. f_8D95D2 -> f_950BBF tears the old state down:
  clears +168 / +96 / +104 / +112, unsubscribes f_8D818A from every +120 entry and clears it, **unsubscribes
  f_8D8A86 (the PostNodeEvent raiser) from every live behaviour command (+80)** and clears it, runs builtin[60].m4
  on every +40 entry (builtin 60 not named) and clears it, then **awaits `T12904.s0(false)` on every behaviour in
  +32** (node -> behaviour map) and clears +32, +128, +136, +152, +88. So old behaviours are deactivated, not just
  dropped.
* T12904.s0 is implemented by 239 types (211 in 17ca1d94). For the content behaviour T4883 (types 35d4c724 /
  5ccd7730 / 16a2ba4b / 3a48571f / b5dacfe6 / 587765de) it is f_22ACDD: look up its GUID in the GUID -> listener
  Dictionary (T4866 = Dictionary`2: s27 TryGetValue), remove itself (T16766.s12), remove the dictionary entry when
  no listener is left (T4866.s20 = Remove), unsubscribe its content-state handler f_148183 (T15439.s5), return
  CompletedTask. **No content-off native and no store.s26 (GUID remove) in it.** So for the Lab Fees state:
  BE16EF50 / 3A0F4AB6 and the 53 587765de nodes lose their listeners (a later result for those GUIDs reaches no
  node), but their content is not switched off by the swap. Whether anything else switches it off afterwards was
  not determined (the jump's own ApplyPort on the played content items, jump.md 5, runs in the new context).
* `store.s24(ctx)` = T3869.v29 f_100007: writes the definition version, then **clears and refills store+32
  (in-progress: id, count, flags from ctx+16) and store+40 (finished: keys of ctx+24)**: REPLACE, not merge. The
  new ctx comes from the job's fresh dictionaries (jump.md 0), so the save's old finished list is discarded.
  The ContentId GUID set (store+64, $0x93206268; add s25 only from T4883.v7 0x148416, remove s26 only from
  17ca1d94 0x1932EF) is **not touched** by s24 or by the teardown: it keeps the Lab Fees GUIDs (MERGE by
  omission); it grows only if 587765de behaviours Execute again after the jump (open, ch2entry.md).

## Dead ends / not done
* T2182 s3 name 0x6db1409b not cracked (Update/Tick/Process... with 1-3 word combinations fail).
* Task-graph scheduling of 0x29ED110 / 0x29ED500 (phase in the frame, worker vs main thread) not decoded; script
  execution is serialised by the lock byte G_98C1938 (0x29ED52C).
* Meaning of the mask byte [G_7BC4FF0+0x6F6] (inferred pause) and the default of thread+0x39E.
* Who adds entries to T3839's collection (T18486 path); builtin[60] name (hash 9a14255d).
* Consumer of runner+216 / +224 (replay of the new active set) not found by a T15749-limited search.

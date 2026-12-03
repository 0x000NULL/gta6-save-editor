# solverorder: making jump_plan.py exact (offline, 2026-12-02)

Status 2026-12-03: code reading; jump_plan.py stays exact as described. The live test 4 of section 6 was never made:
Route J was not run (Route R reached chapter 2 live on 2026-12-02, and the editor now skips offline with
REPO/storyskip.js), so the predicted jump state is untested. SP (the research scratch folder) is now
H:/GTA6/research-scratch.

Scope: the open approximations of findings/jump.md section 7: the solver's step order (08d17348 f_3f8899), the coverage
test f_3f81c9, the order of ports inside a node (HashSet iteration order), plus what I found on the way: the rule pick of
7ff12a93 owners (T17801.v4, uses an unstable .NET sort) and the timing of the auto-fire pass (f_80f83b). Then a
classification of every difference on `jump_plan.py check`, and the final state for targets {A03CE927}.
All offline, from VM listings (`cd SP/re-vm && python vmdis.py <prog> <hex>`); listings saved in `SP/wf1/solverorder/`.
SP = the research scratch folder. Nothing was run in the game.

## 0. Summary

* f_3f8899, f_3f81c9, the HashSet / Dictionary iteration order and T17801.v4 are now re-implemented exactly in
  `jump_plan.py` (own `solve()`, no longer runner_solver.solve). For all 10 target sets tried (A03CE927, A03CE927 +
  4AEDFD61, the 4 real saves x {content, all}), the exact version gives the SAME steps, plan items (order included),
  active set (ids, counts, masks, dictionary order) and finished set as the old approximation
  (`SP/wf1/solverorder/cmp_old_new.txt`). Reason: no step in these plans has more than one port, and no 7ff12a93 owner
  with need > 1 is on the way (the only places where the order could differ).
* Auto-fire timing (whether an item finishes synchronously) changes the ORDER of auto-fired ApplyPort calls in 3 of the 10
  sets, never the resulting state (`af_models.txt`). So the flow state after a jump is fully determined by the decoded rules.
* Residual against the real saves (`solverorder_residual.py`): every difference falls in one of three classes and none
  needs a model change: (a) the runner continues right after Initialize (587765de, merges, instant node types,
  8ea8f71f unlocked/activated masks), (b) flag bit 2 auto-fires waits the real game still has (one player-in-area gate,
  62D843FC, accounts for 110 of the 134 Lab Fees extras left after Initialize), (c) player progress no target asks for
  (completed side tasks, message replies). Lab Fees content: 222/239 equal (counts equal on all 222), extras 192 -> 134
  after Initialize, finished overlap 7 -> 13.
* {A03CE927}, flags 30: 670 plan items + 542 auto-fired, 641 active / 510 finished; after the runner's immediate
  behaviours 530 active / 551 finished. Adding the chapter-2 marker 4AEDFD61 or Discharge Time 553AED00 as targets changes
  nothing; adding the chapter-1 marker 8659041E keeps 3 extra nodes alive (bad idea); 4AEDFD61 alone does NOT reach
  A03CE927. Definitive item list: `SP/wf1/solverorder/state_A03CE927.json`.

## 1. HashSet / Dictionary iteration order (b6cb0ceb)

`HashSet<int>.Add` = b6cb0ceb f_161789 (T8699.v13; same layout for T10471, T10799, T9480 by their enumerators in
f_3f8899): fields +0 count, +4 lastIndex, +8 freeList, +12 version, +16 comparer, +24 slots {+0 hashCode, +4 next,
+8 value}, +32 buckets. Add: duplicate test over the bucket chain; then `if freeList >= 0: index = freeList` else
`index = lastIndex++` (0x16183b..0x1618c3), growing through f_1616a5 which copies the slots IN PLACE (builtin[20] = Array.Copy
at 0x1616c7) and rebuilds only buckets. Enumerators (e.g. 0x3f8ae6..0x3f8b4c) walk slots 0..lastIndex and skip
`hashCode < 0`. The solver never removes, so every set / dictionary it iterates runs in insertion order. jump_plan.py
keeps all of them as insertion-ordered dicts.

## 2. f_3f8899 (step builder) and f_3f81c9 (coverage), exact

f_3f8899(state, out steps) - locals: 0 Queue<int> (dequeue at 0x3f8972: array +0, head +8, size +16, version +20),
1 HashSet seen, 4 HashSet candidates.
```
steps = new List<T1087>; queue.Enqueue(state.+48 root)
while queue.size != 0:
    x = Dequeue
    rules = state.+32.TryGetValue(x) ?? {}                           (chosen rules of x)
    if !seen.Contains(x):                                            0x3f8a5a
        list = [r for r in rules if meta.s10(x, r) > 0]               (s10 = #d066f3fe count)
        ports = state.+40.TryGetValue(x) ?? {}                        (T9480, insertion order)
        steps.Add(new T1087(x, ports, list, state.+56 targets, meta)); seen.Add(x)
    cand = {}                                                        0x3f8c93
    for (y, ry) in state.+32 (chosen order): if ry.Count > 0: for r in ry: if meta.s8(y, r, out t) and t == x: cand.Add(y)
    for y in cand: if every r in state.+32[y] with meta.s8(y, r, out t) has seen.Contains(t): queue.Enqueue(y)
```
Differences to runner_solver: the game rescans successors of an already-emitted x and enqueues y even when already
seen/queued. That only adds duplicates after each id's first occurrence (an owner is first enqueued exactly when its last
trigger is first dequeued, and seen.Add precedes the scan), so skipping duplicates gives the same step order; jump_plan
does that (the literal version can blow up on diamond-rich graphs). Ports: insertion order instead of sorted.

f_3f81c9(state, steps) -> bool, called after the `steps == owners + 1` test (0x6a4472):
```
cov = Dictionary<int,(owner,rule)>; for t in targets: meta.s2(t) missing -> return false; cov.TryAdd(t, (owner, rule))
for step in steps: for (t, (o, r)) in cov: if step.owner == o and (r == -1 or step.rules.Contains(r)): remove t
return cov.Count == 0
```
(step.rules = the list built above, chosen rules with chain members.) jump_plan.py raises Fail with the same conditions.

## 3. Rule pick for 7ff12a93 owners (T17801.v4, 0x387482) - new

Called when more non-excluded rules than `#ecc3919f` (need) exist. need == 1: the FIRST rule with the smallest
s10 (strict `<`, 0x3874cb). need > 1: List<(rule, count)> sorted with b6cb0ceb ArraySortHelper (T5544.v4 f_21bcbd ->
f_21bd39, PickPivotAndPartition f_e05af) = .NET Framework 4.5 IntroSort: size 2 / 3 by SwapIfGreater (size 3 is NOT
stable), 4..16 insertion sort, > 16 median-of-three partition; depth limit 2 * FloorLog2(capacity); comparison f_d89ea
= count.CompareTo; then the first `need` (Array.Copy) mapped to rule ids (f_d89ff). runner_solver used a stable sort.
Implemented as `net_introsort` / `pick_rules` (heapsort branch not implemented: unreachable for these sizes, asserted).
Data: 1,022 owners need 1; 41 owners need 2..15, with many ties (e.g. 0xa9a8749b needs 6 of 19 rules with 0 members).
None of the 41 lies on the A03CE927 or the 4 save plans, so this changes nothing today; it matters for other targets.

## 4. Auto-fire timing (f_80f83b) - the remaining freedom, and why it does not matter

Each call of the state-1 handler: f_ba2f3 (count +88 into +104), then walk +104 from the start; for the first eligible
node it starts the item through e435bf6c f_e25ce (adds it to the progress list and invokes it at once:
`invoke args=2`, then the continuation set-up f_2e39a). The next loop iteration tests the progress list
(`T1502.s33 > 0` -> return 255, stay). So: if the item completed synchronously, the walk continues with the next
candidate (= jump_plan's "pass" model); if it is still awaiting, the handler returns and the next call re-flushes and
restarts from the beginning ("restart" model). Which ApplyPort awaits really suspend was not decoded.
`jump_plan.py plan|check --af restart` implements the second model. Result (`af_models.txt`): auto-fired set, active set
(ids, counts, masks) and finished set are identical under both models for all 10 target sets; only the ApplyPort call
order differs (A03CE927, and Just a Scratch / Lab Fees with all nodes as targets).
Also checked: the chooser T15386.v4 (f_2ff2d4) never reads the NodeDesc component list (only +0 id and +8 data), so
gates with components are auto-fired like plain relays: the jump skips their waits (section 5 class b).

## 5. Residual on `jump_plan.py check` (content targets), classified

Tool: `python solverorder_residual.py [--save HASH] [-v]` (output `SP/wf1/solverorder/residual_all.txt`).
Step 1 plays what the runner does at once after Initialize (runner.md section 14): pass-through a46faa0e without
components, 587765de (exit), merge / AND library behaviours. Step 2 labels each remaining node from the jump's own log.

Lab Fees (97d0c460), 76 targets:
| class | nodes | evidence |
|---|---|---|
| jump-only, gone after Initialize (runner continued) | 58: 51 587765de, 7 merges | settle step |
| jump-only, behind a wait the real game still has, auto-fired by flag 2 | 112: 110 behind 62D843FC, 1 behind 7A4DC08C, 1 behind A1AF93FE | the gate is ACTIVE in the save; 62D843FC = a46faa0e with condition 54beaf53 (player in area), it unlocks gym / golf / pool activities |
| jump-only, instant types (never in progress in any of 10 dumps) | 16: 37789ae5 x7, fd6790df x3, b23d2090, 9ecdb096, b4be0e40, f5daaedb, 2b21ea5e, bcc72986 | 0 in-progress records over SP/flow/*.json; the runner runs them after Initialize |
| jump-only, content the player completed but no target needs | 2: 941FF956 Gear Up, 1F918674 Just a Scratch | name hash in the save's completion list |
| jump-only, FINISHED in the save | 3: 175BEB0B, E01BA59E (cb534cdb texts), 91AF3F93 | cancelled in the real game by each other's `received` / by gates the jump never fired (player events) |
| jump-only join waiting | 1: D5CF835A (1868b8dd) | its other input C4BB8543 is finished in the save (player progress) |
| save-only, auto-fired by the jump | 9: 8 a46faa0e gates + C7EAE7CA (49269997) | flag 2 skips the wait (same class as above) |
| save-only, cancelled by an auto-fired gate | 1: 5BA69E28 (list B of C3B7471A) | same class |
| save-only, never activated | 7 | C65226F6 <- 0C117FE7 (fd6790df, instant, jump-active) = runner continues; the other 6 lie below Gear Up / Just a Scratch results or below instant b4be0e40 / f5daaedb nodes |
| mask differs on shared nodes | 11 8ea8f71f: jump 0, save 136 (unlocked+activated) or 8 | 8ea8f71f behaviour fires those ports with kind 1 when it runs; 49 save records carry 136 (runner.md section 13) |
| counts | equal on all 222 shared nodes | |
Finished lists: save 27, jump 10 -> 17 after Initialize; shared 7 -> 13. Save-only finished: 13 merges finished by the
runner's merge rule (no list-B predecessor), 5 cancelled by a node that waits in the jump (player reply / result),
1 below a node finished in the save, 1 not reached. Jump-only finished: 651143EA, A48E92B4 (auto item 0EB3FEEC) and
5BA69E28 (auto gate C3B7471A) - flag-2 class. No list-B predecessor of a save-finished node was fired by the jump.
The other three saves give the same picture (residual_all.txt). Mode 'all' (every in-progress node as target) was not
classified.
Limits: class (c) "player progress" is inferred from graph position and completion lists; a model error hiding there
cannot be excluded. The settle step models only behaviours decoded as immediate.

## 6. Final state for targets {A03CE927} (flags 30)

`python solverorder_variants.py` (output `variants.txt`; full state `state_A03CE927.json`: `items` = 1,212 items in
play order [node, plan item / member / owner / auto, ports, options, label], `active` {id: [count, mask]}, `finished`,
`after_initialize`). `python jump_plan.py plan A03CE927` prints the same plan (identical to SP/wf1/jump/plan_A03CE927_full.txt).
* 670 plan items + 542 auto-fired; 641 active, 510 finished. After the immediate runner behaviours: 530 active, 551 finished.
* A03CE927 active (count 1, mask 0); chapter-2 marker 4AEDFD61 active (1/0); chapter-1 marker 8659041E finished;
  553AED00 Discharge Time, 0FE54419, 17089703 played.
* Mission / task content played, in order: Prologue 5C26B547, 92396B93 (completed) > Gone Fishing 8584206E (option1) >
  flowtask 941FF956 Gear Up (option1) > Unwanted Attention BE16EF50 (completed) > Lab Fees AA6777D0 (option1) > Just a
  Scratch 1F918674 (option1) > Pipework 3A0F4AB6 > Hey Arnold! 8D1D5CB9 (option1) > Island Dreams CF59487D > Feng Shui
  2BDCBCCF > Coming Home 82F71C77 > Buck Me 286E9662 > Down to Earth 018E507B > Clear Skies EA7EAE22 (option1) > Building
  a Life 9958F01A > Day Release CD5BE500 > Swamped 8A13EAEB (option1) > Don Gone C0247E09 (option1) > Recalibration
  25012A4D > Tourist Trap C86B8CD3 > Home Sweet Home 9FD70CAD (option1) > Discharge Time 553AED00 (others: completed).
* Mission / task content active after: A03CE927 "What's in the Bag?" and charactermission nodes 6F22C05D, D67687FC
  "Aerial Application", CB438CFA, 390EC5B1, CA9FE4B1.
* Expect in live test 4 (if the jump is called with exactly {A03CE927}, flags 30, and the game's jump matches this model):
  the in-progress list right after the jump = `active` (641), a few seconds later about `after_initialize.active`
  (530) minus whatever gates / instant behaviours run next; 62D843FC-like area gates will NOT be in it (auto-fired).

Target variants (all with flags 30):
| targets | result |
|---|---|
| {A03CE927, 4AEDFD61} | identical to {A03CE927} (4AEDFD61 is active anyway; a target without ports is not played) |
| {A03CE927, 553AED00} | identical |
| {4AEDFD61} | 599+590 items, 626 active; A03CE927 NOT active, 24 other differences: the marker alone does not start mtl_wake |
| {A03CE927, 4AEDFD61, 8659041E} | 8659041E, FD99277F (dd87b432) and 17089703 stay active (8659041E is a target, so the auto-fire block test keeps 17089703 from firing its list B): worse |
| all 8 chapter-2 content nodes | 934+875 items, 870 active, 770 finished: far more side content played / cancelled |

## 7. Open
* The 5 constants of f_85fefd (0xD0BCAC1C, 0x988C61CF, 0x7029D66B, 0xD766C0C6, 0x2AC4F9A7): used only there in all
  three listings (big.asm 0x85ffd9..0x8600ad), not story000 node ids, not text keys in alltext.pkl, not present as u32
  (LE/BE) in any file of SP/rpf-story000_script or SP/rpf-script (`SP/wf1/solverorder/scan_magic.py`). Still unknown;
  irrelevant for story000 targets (b16 stays true).
* f_3f8493 (S1, option bit 4) and the T1087 enumerator quirks were taken from jump.md, not re-checked; they change
  ApplyPort options only, not the flow state.
* Which ApplyPort awaits suspend (only the ApplyPort call order depends on it).
* Heapsort branch of the IntroSort (unreachable for <= 19 rules).

## Files
* `research/pso/jump_plan.py` (edited: exact `solve`, `net_introsort`, `pick_rules`, `--af pass|restart`, selftest asserts).
* `research/pso/solverorder_residual.py`, `research/pso/solverorder_variants.py`.
* `SP/wf1/solverorder/`: listings f_3f81c9.asm, f_3f9591.asm, f_3f94ad.asm, f_2ff2d4.asm, T17801_v4.asm, b6_f_161789.asm,
  b6_sort.asm, b6_sort2.asm, b6_partition.asm; jump_plan_before.py (the version before this work), cmp_old_new.py/.txt,
  af_models.py/.txt, heads.py, residual_all.txt, variants.txt, state_A03CE927.json, plan_A03CE927_exact.txt, scan_magic.py.

# jump: the game's built-in flow jump, end to end (offline, 2026-12-02)

Status 2026-12-03: code reading, never tested in the game: Route J was not run (Route R reached chapter 2 live on
2026-12-02, and the editor now skips offline with REPO/storyskip.js). Answered since: section 7's approximations are
exact in solverorder.md; section 9's ApplyPort completion question in passwriter.md and instance.md; the ticker in
ticker.md. The callers of the jump in the shipped game are still not known. SP (the research scratch folder) is now
H:/GTA6/research-scratch.

Scope: the mechanics behind `08d17348:T17881.v12` ("put the story flow at these nodes"): controller, solver input,
plan enumeration, applier, fast-forward job T14500, the per-node "ApplyPort" (T24330 slot 1), and an offline
re-implementation (`research/pso/jump_plan.py`). Build 1.0.2.1. Everything was read from the script VM listings
(`SP/re-vm/vmdis.py`); nothing was run in the game. SP = the scratch folder; listings I saved: `SP/wf1/jump/*.asm`.
Re-check any listing with `cd SP/re-vm && python vmdis.py 08d17348 <hex offset>`.
The solver itself was decoded by the 'runner' investigator (findings/runner.md section 11, `runner_solver.py`);
I re-used it and checked only the parts I depend on (plan object, step object, f_3f8493).

## 0. Summary

* The jump does NOT start from the current state. The job (T14500) is built with fresh, empty dictionaries
  (ctor `f_6cfb4b`); the only thing it receives from the running flow is the context info {id, version}
  (`T3830.+48.v4` = FlowContext+0). The solver gets (metadata, targets, cancel) only. So the result of a jump to a
  node set is the same from New Game, from the Lab Fees save or from any other save.
* The controller refuses to run while the flow is running or busy (`f_703f7d`: `busy(+48)` or `state.s4()` IsRunning
  -> return 1). On success it calls runner.Initialize(ctx), rewrites the save's in-progress and finished lists
  (`state.s24(ctx)`), requests a save, and (bool argument) restarts the runner.
* Result = nodes activated over list A by the ports the plan (and the auto-fire pass) fires, minus every node in a
  list-B cancel closure, minus nodes the plan passed over; ActivationCount = number of list-A activations; mask =
  fired-port bits. Rule details in section 4.
* Every played node gets its behaviour's ApplyPort (T24330.s1) once per fired port (and first its components'
  T14883.s1). The flow state does not depend on the ApplyPort results.
* Flags (one story caller passes 30 = 2|4|8|16): bit1 (2) = auto-fire every side node that is not player-gated
  until nothing more fires; bit2 (4) = apply the "skip" entry of the targets' own components; bits 3..8 are passed
  through to ApplyPort as option bits 4..9.
* `jump_plan.py plan A03CE927` (mtl_wake, "What's in the Bag?"): 670 plan items + 542 auto-fired items; it passes,
  in this order, the content nodes of Prologue, Gone Fishing, Gear Up, Unwanted Attention, Lab Fees, Just a
  Scratch, Pipework, Hey Arnold!, Island Dreams, Feng Shui, Coming Home, Buck Me, Down to Earth, Clear Skies,
  Building a Life, Day Release, Swamped, Don Gone, Recalibration, Tourist Trap, Home Sweet Home, Discharge Time
  (the walkthrough order of web_order.txt, without "Clean Up After Donnie"), and ends with A03CE927 active
  (count 1, mask 0), 641 active nodes, 510 finished.

## 1. Call chain and arguments (all offsets in program 08d17348)

```
T17881.v12 (0x7bc90e) (this, targets set, int flags, cancel token, bool autostart)    -> f_75b67b -> f_703f7d
  if controller.busy(+48) or state(+24).s4() /*IsRunning*/: return 1                   0x703f98 / 0x703fad
  busy = 1
  ctx = await api(+0).s11(targets, cancel, flags)        /* T3830.v15 0x77a975 -> f_6f352d -> f_3e72a1 */
  if cancel requested: busy = 0; api.s9() /*start runner*/; return 0
  if ctx == null: busy = 0; return 1
  api.s2(ctx)          /* T3830.v6 0xbbd88: api.+48 = ctx; runner.s1(ctx, api.+16 = T10966 cancel collector) */
  state.s24(ctx)       /* rewrite both save lists */;   saveRequest(+16).s0(1, default)
  if autostart: busy = 0; if !+49: api.s9() (start runner); state.s5(true); native _0x22844F89B113115E(1)
  busy = 0; return 0

T3830.v15 body f_3e72a1 (SM +24 targets, +32 api, +40 cancel, +48 flags)
  def  = await api.+0.T28395.s1(cancel);  meta = await api.+0.T28395.s2(cancel);  meta null -> return null
  plan = await api.+24 (T10889).s0(meta, targets, cancel)                 /* solver, T20072.v4 f_6a3e7d */
  chooser = (flags & 2) ? new T15386{+0 meta, +8 def} : null                0x3e747e
  ctx = await api.+32 (T5077 = T3813.v8 0x8338dd).s0(api.+48.v4() /*ctx info*/, plan, api.+16, flags, cancel, chooser)
  await api.+56.T18486.s0();  return ctx

T3813.v8 body f_82c1d1 (SM +24 plan, +32 info, +40 applier, +48 flags, +56 chooser, +64 cancel, +80 collector)
  plan null -> null;  targets = plan.T15304.s0() (= plan+0); any target id 0 -> null
  (flags & 2) and chooser null -> null
  a previous job still running: same targets -> await it and return its result; other targets -> null
  def = await applier.+16.T28395.s1(cancel); null or cancelled -> null; every target must exist (def.s15) else null
  if every target is the root (predicate f_1db0a8): return new FlowContext(info, def, {root: ActiveNode(count 1)}, {})
  job = new T14500(info, targets, collector, chooser, flags, def, plan, cancel)          /* f_6cfb4b */
  f_825967(applier, (flags&2)==2, (flags&4)==4)     /* builds the job state machine, below */
  busy token native _0xA2BD4F18E965537B(0xA0E60489); result = await job.task; release token; return result
```
Job fields (ctor f_6cfb4b): +0 TaskCompletionSource, +8 cancel, +16 flags, +24 targets, +32 info, +40 def,
+48 plan, +56 cancel collector (T5125 = T10966), +64 chooser, +80 Dictionary<int,ports> applied (T22564),
+88 List<NodeDesc> pending list-A activations (T24954), +96 Dictionary<int,int> finished (T14198, the same class as
FlowContext.finished), +104 Dictionary<NodeDesc,int> activation counts (T25096), +112 Dictionary<int,ActiveNode>
active (T29234), +120 Dictionary<int,T24187> stateful behaviours seen.

Job state machine (f_825967; e435bf6c f_92abb = define state, f_8e973 = transition; handler return 0 = trigger 0,
1 = trigger 1, 255 = stay):
```
state 0 f_7eb161 play plan   --0--> (flags&2 ? 1 : 2)   --1--> 6
state 1 f_80f83b auto-fire   --0--> 4                   --1--> 6        (only if flags & 2)
state 4 f_ba404  wait idle   --0--> 2                   --1--> 6        (only if flags & 2)
state 2 f_77947c build active--0--> (flags&4 ? 3 : 5)   --1--> 6
state 3 f_628d61 target comps--0--> 5                   --1--> 6        (only if flags & 4)
state 5 f_779b3e (enter) TCS.SetResult(new FlowContext(info, def, copy(+112), copy(+96)))
state 6 f_ba42c  failed (the TCS was already completed with null by the failing step)
```
Work items are queued on the applier's progress object (e435bf6c f_e25ce) and the handlers return 255 while
it is not empty, so plan items are played one at a time, in plan order.

## 2. The solver's output: the plan (T3577) and its steps (T1087)

Solver pseudo-code: findings/runner.md section 11 (re-implemented in `runner_solver.solve`). Inputs: metadata
(dada), target ids, cancel token. No flow state, no save data: "already passed", "behind" or "ahead of" the current
state does not exist for it. Failure cases (all give a null plan, the jump returns 1 and changes nothing): a target
without metadata; a target's rule excluded by a forbidden port; an owner of kind 7ff12a93 with fewer non-excluded
rules than `#ecc3919f`; any other owner with an excluded rule; steps != chosen owners + 1 (0x6a444c); a target not
covered (f_3f81c9).

Plan object T3577, built at 0x6a4531: `+0 targets, +8 steps (T1087 list, dependency order from the root),
+16 S1 = f_3f8493 result, +24 new empty set, +32 def, +40 index, +48 Current {NodeDesc, ports, b16, b17}`.

`T3577.v5` MoveNext (f_85fefd), per item of the current step:
```
desc = def.GetNode(id); b17 = S1.Contains(id); b16 = (+24).Contains(id)  /* empty set -> false */
if targets.Contains(id) and ports.Count == 0: skip item
if none of 0xD0BCAC1C, 0x988C61CF, 0x7029D66B, 0xD766C0C6, 0x2AC4F9A7 is a target: b16 = true
```
(The five constants are not node ids of the story graph, so b16 is always true for story000.)

Step T1087 (built in f_3f8899 at 0x3f8c2a): `+0 owner, +8 ports the owner must fire (solver +40[owner]),
+16 the owner's chosen rules that have chain members (in choice order), +24 targets, +32 meta`. Its enumerator
(T1087.v5 f_84a056) yields, rule by rule, every chain member `#d066f3fe` {node, port} in order (trigger side first),
then the owner with its port set. When a chain member is a target and the owner fires nothing, the rest of that
rule is skipped, and if it was the last rule the owner is not yielded either (the code reuses the previous rule's
member count for the skip, kept in jump_plan.py).

S1 (f_3f8493): walking the steps backwards, for every node TYPE the first node met (= the last one played) of that
type; chain members between a target and its owner are not counted, and for such a rule the owner id is stored
under the target's type (quirk kept).

## 3. Per-item: options, ApplyPort, link effects

Options int built by f_ba434(desc, b16, b17, flags, autofire):
```
1 | (b16 ? 2) | ((!b17 || target) ? 4) | (autofire ? 8) | (flags&8 ? 16) | (flags&16 ? 32) | (flags&32 ? 64)
  | (flags&64 ? 128) | (flags&128 ? 256) | ((flags&256 && !autofire) ? 512)
```
Played items with flags 30: 55 (or 51 for the last node of its type). Auto-fired items: 1|4|8|flag bits = 61.

Per item (async f_7d944d -> f_79947f -> f_6eed91):
```
(behaviour, components) = applier.+24 (T1737).s1(desc)           -- not found: the whole jump fails (TCS null)
for c in components: await c.T14883.s1({id, options}, cancel)    -- a false result only ends this item early
for port in ports:
    f_a05e8(data, port) must be true (the data class implements that port's interface) -- else the jump fails
    await behaviour.T24330.s1(data, {id, options}, port, cancel)  -- 0x6eef7c, "ApplyPort"
    if behaviour is T24187 (stateful): job.+120[id] = behaviour
f_77a00d(desc, ports):   (called whatever the ApplyPort results were)
    for port: every list-A target -> +88 (one activation each)
              every list-B target b: closure = {b} + T10966.v4(b) (all nodes under b over list A through the
              declared ports, merges d65a6753 = T21780 not entered); each not yet in +96 -> +96 (finished);
              if it had a stateful behaviour that answers T24187.s1 true -> schedule its revert (f_637edc)
job.+80[id] = ports        (the node counts as "played")
```
At the end of state 0 (and at the start of each auto-fire pass, f_ba2f3) +88 is counted into +104.

## 4. State 1 (flag bit 1): auto-fire; state 2: the active set

Auto-fire pass (f_80f83b), repeated until a pass fires nothing:
```
for (desc, count) in +104:                     (dictionary order = order of first activation)
    skip targets, played nodes (+80), finished nodes (+96)
    ports = chooser(desc) else skip             (T15386.v4 f_2ff2d4, below)
    d65a6753 merge: skip if count < threshold (property ced85689);  1868b8dd AND-join: skip if count < max
    skip if any declared port of the node has a list-B target that is a target or has a target under it
         (T10966.v5 f_8bfbc1; the port argument the job passes is not used)
    play it as in section 3 with autofire = 1
```
Chooser T15386 (meta = dada `#2043f8dd`):
```
'#730a7cfe' set (3,662 nodes: 481/498 8ea8f71f, 399/402 35d4c724, 138/141 5ccd7730, all 23bc0e20, dd87b432,
 dc632779, 587765de, ...) -> never auto-fired.  Data class T12912 (23bc0e20, 35a6102b, b0e83671) -> never.
T27477 classes (49269997, 8ea8f71f, 92bae128, 9ecdb096, a4a8db73, cb534cdb, fd6790df):
    not T1924 -> all declared ports
    T1924 (8ea8f71f, cb534cdb, 49269997) -> declared ports minus the "exit" ports, plus one exit port:
        the default port '#ba74bd82' if it is an exit port, else the first exit port
other -> [default '#ba74bd82'] if non-zero, else the first graph port, else the first declared port, else nothing
```
Exit ports (T1924.s4 -> port interface tokens, decoded with f_a0955): 8ea8f71f {completed, fail};
49269997 {option1, fail}; cb534cdb {option1, option2, fail}.
Note: `'#730a7cfe'` means "do not auto-fire" (structure.md called it the auto-fire flag; the chooser returns false
when it is set, 0x2ff385).

Active set (state 2, f_77947c):
```
for (desc, count) in +104:
    skip if finished (+96)
    played = id in +80;  mask = OR f_38bb2b(port) over its played ports;  keep = !played
    if data is T27477 and has exit ports: found = false
        for p in exit ports: if p fired: found = true;  if !found: keep = true     (found is not reset: quirk)
    elif data is T24556 (d65a6753 merge): keep = true
    if !keep: skip
    an = ActiveNode(desc, max = def.s6, count, mask, flags 2);  if merge, not a target, count >= threshold: flags |= 4
    a node id already in +112 -> the jump fails
    +112[id] = an
```
So: 8ea8f71f nodes that fired only unlocked / activated stay active, merges stay active even when played (with
flag 4 = already satisfied; flags are not saved), every other played node leaves, every activated node that was
not played stays (the runner then runs its behaviour on Initialize, as after a load: 587765de nodes exit at once,
a46faa0e gates test their components, content nodes switch their content on).

State 3 (flag bit 2, f_628d61 -> f_34eea0 -> f_33d2e1): for every target that ends active and has components:
`T1737.s2(desc) -> components; c.T14883.s1({id, 4}, cancel)` (their "skip" entry). No change to the lists.

## 5. ApplyPort (T24330.s1) of the important behaviours (what was decoded, and what was not)

* Generic wrapper for T26027-derived behaviours (08d17348 f_5473bd): `this.+0 = id; this.v6(data, {id, options},
  port, cancel)`.
* Content nodes, 17ca1d94:T4883 (35d4c724, 5ccd7730, 16a2ba4b, 3a48571f, b5dacfe6, 587765de) -> f_22ada0 ->
  f_1d5794: (1) f_147360 reads the content GUID into this+80; (2) f_124bba: `await this.+64 (T13046 =
  08d17348:T7817.v9 0x665d29).s1(guid)`; when it returns a handle: notify listeners (f_2993a), natives
  `_0xF7049FB4CE6EA969(handle, 7)`, `_0xB3482A05B38622A2(handle)`, one frame later `_0xD247C0815238CA93(...)`;
  (3) only if options bit 4: `await this.+56 (T17927 = 17ca1d94:T5043.v7 0x288b7c).s0(guid)`; (4) result tokens:
  35d4c724 writes its any-result token (data+24, property 6b2d33c9); 5ccd7730 writes the any-result token and the
  option1 token (data+28) or option2 token (data+32) for the port; the other three classes the same with their
  option3..5 tokens; all through `_0xDB9375109C264048({token, 10, 0x72FA4A0C})` - the same native the live result
  path uses. NOT established: whether this marks the content as completed or writes the save's completion id
  (the three natives are unnamed; T7817.v9 checks IS_SCREEN_FADED_OUT and calls further services).
* 8ea8f71f (behaviour 0e8e47d1:T974, entry 17ca1d94 f_d881a -> T3286.s15 = 0e8e47d1 f_39659e): a switch on the port
  (unlocked 0x19759604, activated, completed, fail), each branch calls the activity-record setter f_43bb84, and
  activated / completed / fail also f_43eb66; completed / fail also f_31d43c and f_1c56c1. What those write was not
  decoded.
* 599aa6bd (T733) and cb534cdb / 49269997 (T3608): see findings/content.md section 6 (message written into the
  phone as read; the reply for the fired option recorded).
* Not decoded: ApplyPort of the condition nodes 8bc1ed56 / cda832e2 (the mtl_wake plan passes 8CA99968 (8bc1ed56)
  and DFD37659 (cda832e2) with option1 without setting a flag or token as far as known), of the joins and of the
  unlock / holder nodes.

## 6. Flags and the bool, bit by bit

| bit (value) | effect | where |
|---|---|---|
| 0 (1) | none found in the jump path | - |
| 1 (2) | create chooser T15386; job states 1 + 4 (auto-fire side nodes to a fixpoint) | f_3e72a1 0x3e747e, f_825967 |
| 2 (4) | job state 3 (targets' own components get their skip entry with options 4) | f_825967, f_628d61 |
| 3 (8) .. 7 (128) | ApplyPort option bits 16 .. 256 | f_ba434 |
| 8 (256) | ApplyPort option bit 512 on played (not auto-fired) items | f_ba434 |
| bool (T17881.v12 arg 4) | after success: start the runner, IsRunning = true, native _0x22844F89B113115E(1) | f_703f7d 0x70409f |

What options 16 / 32 (the story caller's bits 8 and 16) change inside the behaviours was not traced.

## 7. jump_plan.py and its validation

`python jump_plan.py plan [--flags N] [--quiet] NODEHEX..` prints the plan (owner / member / auto, port, options)
and the resulting active (count, mask) and finished sets; `check` jumps to the waiting nodes of the four real saves;
`selftest` runs a synthetic graph with asserts. Runtime < 1 s.

Validation (`python jump_plan.py check`, flags 30; flags 0 in brackets; output `SP/wf1/jump/check_flags30.txt`,
`check_flags0.txt`). "content" = targets are the save's in-progress content nodes (T4883 types);
"all" = targets are all its in-progress nodes. Reached = save in-progress nodes that are active after the jump.

| save | targets | active after jump | save in-progress | reached | ActivationCount equal | mask equal | finished jump / save / both |
|---|---|---|---|---|---|---|---|
| 6b214962 Gone Fishing | content 73 | 400 (213) | 223 | 206 (154) | 206 | 202 | 5 / 4 / 3 |
| b22133b2 Gear Up | content 72 | 400 (213) | 223 | 206 (152) | 206 | 201 | 5 / 10 / 4 |
| 65d0da8d Just a Scratch | content 70 | 400 (210) | 219 | 202 (149) | 202 | 198 | 5 / 19 / 4 |
| 97d0c460 Lab Fees | content 76 | 414 (247) | 239 | 222 (159) | 222 | 211 | 10 / 27 / 7 |
| 97d0c460 Lab Fees | all 239 | 506 | 239 | 214 | 210 | 203 | 194 / 27 / 14 |

Differences, honestly:
* Extra active nodes (192-198 with content targets, Lab Fees): mostly a46faa0e gates (54) and 587765de content
  switches (51) that the runtime processes right after the jump (they exit or wait on components), then side
  content 35d4c724 / 5ccd7730 / 16a2ba4b (35), joins. The real game had finished or never reached those.
* 17 save in-progress nodes not reproduced (Lab Fees, content): 9 are chain members the solver routed through
  (played, so gone) while the player's game reached the target another way; 7 were never activated (alternatives
  the solver did not choose); 1 cancelled by a played port.
* With all in-progress nodes as targets the result is worse (194 finished): targets that must fire for other targets
  are played and leave, and their list-B ports cancel side branches (e.g. the five cb62622b "house repair" nodes).
  That is what the game's own jump would do with such a target set, if my reading is right.
* The jump-only finished nodes (Lab Fees content: 5BA69E28, 651143EA, A48E92B4) are list-B closures of played ports.
* Without flag 2 the jump reaches 52-63 fewer of the saves' nodes: the auto-fire decode moves the result towards
  the real states, which supports it.
* Not validated against a real jump: nobody has run the game's jump. The plan order inside a node's port set uses
  sorted order (the game uses insertion order); the coverage test f_3f81c9 is approximated.

## 8. Jump to A03CE927 (mtl_wake, "What's in the Bag?")

`python jump_plan.py plan --quiet A03CE927` (flags 30): root 0F050DE2, 143 rule owners, 144 steps, 670 played
items (634 continue, 21 completed, 11 option1, 4 received), 542 auto-fired, result 641 active, 510 finished.
Full list: `SP/wf1/jump/plan_A03CE927_full.txt`; mission content annotated: `SP/wf1/jump/annot_A03CE927.txt`
(`python SP/wf1/jump/annot.py A03CE927 30`). Mission / task content nodes played, in plan order:

| node | type | port | content |
|---|---|---|---|
| 5C26B547, 92396B93 | 35d4c724 | completed | storymission "Prologue" (98c85f2a, 62131f35) |
| 8584206E | 5ccd7730 | option1 | storymission "Gone Fishing" |
| 941FF956 | 5ccd7730 | option1 | flowtask 5cb7db5c (Gear Up) |
| BE16EF50 | 35d4c724 | completed | contactmission "Unwanted Attention" |
| AA6777D0 | 5ccd7730 | option1 | contactmission "Lab Fees" |
| 1F918674 | 5ccd7730 | option1 | flowtask "Just a Scratch" |
| 3A0F4AB6 | 35d4c724 | completed | contactmission "Pipework" |
| 8D1D5CB9 | 5ccd7730 | option1 | contactmission "Hey Arnold!" |
| CF59487D | 35d4c724 | completed | charactermission "Island Dreams" |
| 2BDCBCCF | 35d4c724 | completed | storymission "Feng Shui" |
| 82F71C77 | 35d4c724 | completed | storymission "Coming Home" |
| 286E9662 | 35d4c724 | completed | storymission "Buck Me" |
| 018E507B | 35d4c724 | completed | contactmission "Down to Earth" |
| EA7EAE22 | 5ccd7730 | option1 | storymission "Clear Skies" |
| 9958F01A | 35d4c724 | completed | contactmission "Building a Life" |
| CD5BE500 | 35d4c724 | completed | storymission "Day Release" |
| 8A13EAEB | 5ccd7730 | option1 | storymission "Swamped" |
| C0247E09 | 5ccd7730 | option1 | contactmission "Don Gone" |
| 25012A4D | 35d4c724 | completed | storymission "Recalibration" |
| C86B8CD3 | 35d4c724 | completed | storymission "Tourist Trap" |
| 9FD70CAD | 5ccd7730 | option1 | storymission "Home Sweet Home" |
| 553AED00 | 35d4c724 | completed | storymission "Discharge Time" |

Also played: 8ea8f71f 8FEA6D99 completed; condition nodes 8CA99968 (8bc1ed56) option1 and DFD37659 (cda832e2)
option1; four cb534cdb messages `received`. After the jump A03CE927 is active (count 1, mask 0) together with
charactermission nodes 6F22C05D, D67687FC ("Aerial Application"), CB438CFA, 390EC5B1, CA9FE4B1.
For 5ccd7730 nodes the port is the solver's choice (option1 = content result 0); the real story choice may differ.

## 9. Open points

* Whether content ApplyPort records the mission completion id or marks the content completed (section 5); what the
  8ea8f71f ApplyPort setters write; ApplyPort of conditions, joins, holders.
* Who in the shipped game calls the jump (story caller 17ca1d94 T4316.v8 / f_1e0b26 with flags 30; generic
  08d17348 f_3abcad) and how a caller stops the flow first (the controller requires IsRunning == false).
* Meaning of ApplyPort options 16 / 32 inside behaviours; T17927 (option bit 4) and T13046 services.
* The 5 constants in f_85fefd (not story000 node ids; probably node ids of another flow).
* Exactness of the step ordering (runner_solver's f_3f8899 re-implementation) and of f_3f81c9 (approximated).

## Files
* `research/pso/jump_plan.py` (tool), `research/pso/findings/jump.md` (this file).
* `SP/wf1/jump/`: listings f_*.asm (job, handlers, f_6eed91, f_77a00d, f_85fefd, f_6a3e7d, f_3f8899, f_7d944d,
  f_7db009), c_1d5794.asm (content ApplyPort), declared_ports.json (+ declared_ports.py, impl_types.py: node type ->
  port interfaces / T27477 / T1924 / T12912 / T21780), plan_A03CE927*.txt, annot.py, annot_A03CE927.txt,
  check_flags30.txt, check_flags0.txt, diff.py.

# runner: exact semantics of the flow runner (offline, from the VM listing)

Status 2026-12-03: confirmed in the game: the first live pass (2026-12-02) changed the in-progress and finished lists
exactly as runner_sim predicted (FLOW.md 'Live tests 2026-12-02', step 1). The rules live on in runner_sim.py and the
Runner of REPO/storyskip.js (R1-R15 plus the dd87b432 holder-token rule). Live, the game spreads a fan-out over many
ticks (up to a minute), which section 17's 'no tick budget' leaves out. The 'throttle' hash 0xAAF0D7B9 of the dead
ends is the game state that stops the runner while a mission runs (stall_tick.md). SP (the research scratch folder) is
now H:/GTA6/research-scratch.

Status 2026-12-02: finished. Sections 0-11 are from the first (interrupted) run and were re-checked where a claim depends on them;
sections 12-17 answer the follow-up questions (comparison with structure.md / leads L6-L8, event kinds and flag bits, load path,
finished dictionary, joins, simulator score). Listings written this run: SP/wf1/runner/f_7b7d8d.txt, f_7b84ee.txt, f_703f7d.txt.

Scope: script class `T15749` (FlowRunner) in program `0x08d17348`, plus what it touches: definition provider
`T14843`, context `T19552`, active node `T27023`, controller `T17881`, state store `17ca1d94:T3869`, node executor
`T12027`, and the two join behaviours that live in the library (`T18648`, `T27261`). Build 1.0.2.1.
Everything below was read from `SP/re-vm/big.asm` / `vmdis.py` output (code offsets are offsets into the code of
program 08d17348 unless a program is named) and from the x86 of the interpreter and of the native handlers
(`SP/re-flow/img.py`). Bulky listings: `SP/wf1/runner/*.txt`. Tool: `research/pso/runner_sim.py`.

How to re-check a listing: `cd SP/re-vm && python vmdis.py 08d17348 <hex offset>` (or `--at <offset>`).

## 0. VM reading rules that the pseudo-code depends on (checked in the interpreter x86, `SP/re-vm/cases2.txt`)
- Conditional branches compare `a` (deeper) with `b` (top): case 185 `blt` = `a < b` (x86 `cmp [rcx-0x10],[rcx-8]; jge skip`),
  173 `bgt` = `jg`, 179 `bge` = `jge`, 191 `ble` = `jle`, 174 `bgt.un` = `ja`, 165/169 `beq`/`bne`. 159/160 `brfalse`
  (`je`), 162/163 `brtrue` (`jne`).
- 235 `select.i32 A,B` / 234 `select.u8 A,B`: pops a value, pushes B if it is non-zero, else A (`setne cl; mov ecx,[rsp+rcx*4+0x30]`).
- 78 `sfld.i64 Nc,+off`: replaces an N-cell struct on the stack by the field at byte `off` (so `ldlocs4 2,3; sfld.i64 3c,+0` = local 2).
- 368 `reserve a,b`: makes `a` zeroed cells under the top `b-1` cells and pushes their address (temp struct).
- 151 `newstruct T ..nn`: allocates an object; `nn-1` constructor args stay above two copies of the reference.
- op 462 (shown as `op_462 00000400`) is a GC write check in front of `stind`; no stack effect.
- Field offsets are relative to the first field (object header excluded).
- Dictionary slots (script code, e.g. `T29234` = Dictionary<int,ActiveNode>, vtable 0x5f40a6..): s27 TryGetValue,
  s26 ContainsKey, s20 Remove, s18 Add, s15 set_Item, s23 get_Item, s29 Count. List s8 = Add, s23 = Clear. Queue s10 = Count.

## 1. Objects
```
FlowContext T19552   +0 info {+0 id hash, +4 version}  +8 definition (T18834 = T14843)
                     +16 active   Dictionary<int, ActiveNode>      (the save's "in progress")
                     +24 finished Dictionary<int, int>  key = value = node id   (the save's "finished")
                     +32 bool flowComplete
ActiveNode T27023    +0 NodeDesc (T15850: +0 id, +8 node data object of the node's type, +16 component list)
                     +8 i32 max   (= definition "max activations")   +12 i32 count (ActivationCount)
                     +16 i32 flags (runtime only, never saved)       +20 i16 mask of fired ports
        ctor f_582BE0(desc, max, count, mask, b0, b2, b3): flags = 2 | b0 | b2<<2 | b3<<3
FlowRunner T15749    +0 context  +24 running  +120 downstream collector (T10966)  +128 bool "throttled"
                     +136 state store (IFlowState T15219)  +144 busy token
                     +152 Queue<LinkSignal{node,port,index}> (T1253: +0,+4,+8)   +160 Dictionary<int,int> pending signals per node
                     +168 Queue<NodeEvent{node,kind,port,flag}> (16 bytes: +0,+4,+8,+12)
                     +176 activated  +184 updated  +192 exited{id,type}  +200 finished ids  +208 removed ids   (per tick)
                     +216 ActiveNode[] to restore after load, +224 its cursor, +228 bool restored
   delegates (set through IFlowRunner T24109, bound in f_413D76 / f_6F7AD4):
     +8 request-tick  +32 commit (T17881 f_38B1AE)  +40 OnFlowComplete  +48 OnNodeExit (executor v14 0x8d79b0)
     +56 OnNodesCancelled (v13 0x8d7834)  +64 OnNodeActivated (v11 0x8d6f23)  +72 OnNodeReactivated (v12 0x8d7683)
     +80 OnUpdated (v15)  +88 OnInitialized (v16)  +96 OnRestored (v17)  +104 OnStopped (v18)
```
ActiveNode flag bits: bit1 always set by the constructor and rewritten by the executor (0x8d6f76: result of the
behaviour's `T26027.s11`); bit0 set/cleared by the executor (0x8d7203: "blocked / has pending list"); bit2 set by
event kind 2 (0x7b7ef4) and cleared by kind 1 (0x7b7e8f); bit3 = "restored from save" (only set by
`17ca1d94:T3869.v18`, 0xffa8c pushes b3 = 1; the executor copies it into the behaviour's info struct, 0x8d725e);
bit4 = "behaviour ran once" (0x8d731b); bit5 executor (0x8d71a3). None of the flag bits reach the save.

Port hash -> mask bit (`f_38BB2B`, 0x38bb2b; all 13 names are joaat of plain words, option3/4/5 are new):
`read 44db7dcc =1, option4 46dd3f46 =2, received aa19692e =4, unlocked 19759604 =8, continue 304d4edd =0x10,
option3 35749c75 =0x20, completed 362e5b2f =0x40, activated 84b14d71 =0x80, fail 894a7a12 =0x100,
option1 bc3baa01 =0x200, option2 ce764e76 =0x400, pass e1c0e231 =0x800, option5 f9c1a50c =0x1000`; any other hash -> 0.

## 2. Tick = `T15749.v6` (0x81b5b8)
```
if (!running(+24)) return -1
if (!restored(+228)) { f_31CE52(); return 0 }                       // section 8
busy.+0 |= 1; if it was 0 and busy.+16 == 0: busy.+16 = native A2BD4F18E965537B(0xD296257C)
budget = throttled(+128) ? 100 : 1500;  blocked = false               // 0x81b65d
while (budget >= 15):                                                 // 0x81b72f
    if (!blocked && linkQueue.count != 0) { f_7FF57F(&budget, &blocked); continue }   // links first
    if (eventQueue.count == 0) break
    ev = eventQueue.Dequeue()
    if (finished.TryGetValue(ev.node)) continue                      // 0x81b713: events of finished nodes are dropped
    f_7B7D8D(ev, &budget)
OnUpdated?.Invoke(updated)                                            // +80
commit?.Invoke(context, activated, updated, exited, finishedIds, removedIds, linkQueue, eventQueue)   // +32, 0x81b77b
clear the five lists
if (eventQueue.Count > 0 || linkQueue.Count > 0) return 0             // more next tick
release the busy token (native EB6E2CA502645108) and complete its task;  return -1
```
Two queues: link signals have priority; one event is taken only when the link queue is empty (or out of budget).
Both queues are saved every tick (section 7) and restored on load, so a tick cut short by the budget loses nothing.
Budget costs: new active node 70 (30 if its data type implements T28642 and it has no components), re-activation 10,
pass-through 5, event exit 30, list B target 35 or 50; a list B target needs budget >= 35, a new node needs its full cost,
otherwise `blocked` is set and the signal keeps its position (`sig.index += done`, 0x7ff786).
`+128` is switched by two callbacks registered with native 074EB246A5DC4D0B(0xF487B11B, ..) (0x6e49ad): not named.

## 3. Link propagation `f_7FF57F` (0x7ff57f)
```
while (budget > 0 && !blocked && linkQueue.count != 0):
    sig = linkQueue.Peek()
    nA = def.s9(sig.node, sig.port)      // count of list A   (native 9385820775FF5704)
    nB = def.s12(sig.node, sig.port)     // count of list B   (native E0746C9CC3C338A1)
    for (done = 0; budget > 0; done++):
        i = sig.index + done
        if (i >= nA + nB):                                           // 0x7ff5fd: signal finished
            linkQueue.Dequeue(); pending[sig.node] -= 1 (entry removed at 1); f_31CA28() /*flow complete?*/; next signal
        if (i < nA): f_7B892A(sig, i, &budget, &blocked); if (blocked) break      // list A target: ACTIVATE
        else:
            if (budget < 35) { blocked = true; break }
            if (!def.s11(sig.node, sig.port, i - nA, &b)) continue    // list B[i-nA]  (native 65C66DBA6C3C6A4B)
            if (finished.TryGetValue(b)) continue                    // 0x7ff714
            f_7B84EE(def.s1(b), descOf(sig.node), sig.port, &budget) // list B target: CANCEL (section 6)
    if signal not dequeued: sig.index += done
blocked = blocked || budget <= 0
```
So: list A = "activate these", list B = "cancel these (and what hangs below them)". All A targets of a signal are
handled before its B targets; signals are handled in FIFO order (pass-through targets append new signals at the back).

## 4. Activation `f_7B892A` (0x7b892a), `f_31CB0C` (0x31cb0c), `f_31CCA1` (0x31cca1)
```
f_7B892A(sig, i):
    if (!def.s8(sig.node, sig.port, i, &t)) return                  // list A[i]  (native 45E7400267E0181B)
    if (active.ContainsKey(t)) { f_31CCA1(t); budget -= 10; return }                // 0x7b8959 RE-ACTIVATE
    if (finished.TryGetValue(t)) return                              // 0x7b8984 a finished node never comes back
    if (!native 1D3E605C8C266E8F(t, &type)) return                   // node type hash
    pass = mark = false
    if (native 5200D00C0C67AB21(t) == 0):                            // number of components of the node
        if (type == 0xa46faa0e1aff04c3) pass = true                                   // 0x7b89c4
        else if (type == 0xd65a6753fd8fadc9 && native C6396759E4A85D45(t, 0xCED85689, &n) && n <= 1) pass = mark = true
    if (pass):                                                       // 0x7b8a64 PASS-THROUGH, never active
        exited.Add({t, ..}); linkQueue.Enqueue({t, 'continue', 0}); pending[t] += 1
        if (mark && def.s6(t) > 1) { finished[t] = t; finishedIds.Add(t) }             // 0x7b8ae9
        budget -= 5; return
    if (f_31CF2B(type)) { linkQueue.Enqueue({t, 'continue', 0}); pending[t] += 1; return }   // 10 more pass-through types
    desc = def.s2(t, type)
    cost = (desc.data is T28642 && desc.components.Count == 0) ? 30 : 70
    if (budget < cost) { blocked = true; return }
    budget -= cost; f_31CB0C(desc)

f_31CB0C(desc):  an = new ActiveNode(desc, max = def.s6(desc.id), count = 1, mask = 0, flags = 2)       // 0x31cb29
    if (!active.ContainsKey(id)) active.Add(id, an);  activated.Add(an);  OnNodeActivated?.Invoke(desc, an)

f_31CCA1(id):    an = active[id];  if (an.count >= an.max) return                                        // 0x31ccbd
    an.count += 1; active[id] = an; updated.Add(an); OnNodeReactivated?.Invoke(an.desc, an)
    (the loop over the event queue at 0x31cd3a tests kind == 0 AND kind == 2, which is never true: no effect)
```
`max` (`def.s6`, native D23AE8BF4D6DF467, x86 0x2b31b40 reads node entry +0x28 = graph field `#b5184450`) equals the
number of list A links that point at the node, for all 13,339 nodes (checked on a47.json). So:
- A node becomes active on its FIRST incoming signal. It is not an AND-join by itself.
- `count` = how many list A signals reached it while it was active, capped at the in-degree. Nothing happens in the
  runner when count reaches max: later signals are ignored (0x31ccbd). The number is for the node's behaviour
  (the executor hands {id, count, mask, max, restored} to the behaviour on every (re)activation, 0x8d7243 / 0x8d7756).
- The joins are node TYPES:
  - `a46faa0e1aff04c3` (17ca1d94:T3997, 3,388 nodes; 1,127 without components): relay. Without components it fires
    `continue` each time it is signalled and is never active.
  - `d65a6753fd8fadc9` (08d17348:T24556, 1,205 nodes) = N-of-M join, N = property `ced85689` (1 on 1,163 nodes, 2..15 on 42),
    M = in-degree. Without components and N <= 1: passes the first signal on and, when M > 1, is put on the finished list so
    the other inputs are swallowed. With N >= 2 (or with components) it is a real active node; its behaviour
    `T18648.v13` (0x3b084f): `mask > 0 -> PostEvent(port 0, kind 3)`; `count < N -> wait`; else `PostEvent('continue', kind 3)`.
  - `1868b8dd8cac6a0d` (08d17348:T2819, 746 nodes) = all-of-M join; behaviour `T27261.v13` (0x58fb06):
    `count < max -> wait`; `count == max -> PostEvent('continue', kind 0)`; `count > max -> PostEvent(port 0, kind 2)`.
    Seen in the Lab Fees save: node 4FE665EC of this type is in progress with ActivationCount 18, in-degree 19.
  - `f_31CF2B` (0x31cf2b) pass-through types: 8c92cd03bf996c11 (7 nodes), 7706f79abdd1bcfc, c0d84a704f177411,
    aa9ac97de85d060f, 887a861353a340a9 (1), 62b83456dd233b68 (2), 0a09362ee26b1d60 (54), 530aa6e36f105803,
    33112d05d5be9f82, a1726db35ac09fc1 (26).

## 5. Events `f_7B7D8D` (0x7b7d8d); posting = `T15749.v30` (0x6e49f6)
PostNodeEvent(ev): dropped if an identical event is queued, or if an event of the same node with kind 0 or 2 is queued
(0x6e4a83); else enqueue, take the busy token, request a tick.
```
f_7B7D8D(ev):
    if (!active.TryGetValue(ev.node, &an)) return                    // 0x7b7da8: the node must be active
    switch (ev.kind):
    0: EXIT:  OnNodeExit?.Invoke(an.desc); active.Remove(id); exited.Add({id, type}); budget -= 30       // 0x7b7de6
    1: an.flags &= ~4                                                 // stays active                     0x7b7e78
    2: if (an.count < an.max) an.flags |= 4 /*stays active*/ else EXIT                                   // 0x7b7ec2
    3: if (an.mask == 0 && ev.port == 0) -> same as 2                                                    // 0x7b7fad
       else { if (an.count < an.max) { active.Remove(id); [flow complete check];
                                      if (!finished.ContainsKey(id)) { finished.Add(id, id); finishedIds.Add(id) } }   // 0x7b815d
              EXIT }
    if (ev.port == 0) { if (kind is 0, 2 or 3) and linkQueue empty and active.Count == 0: flowComplete = true, OnFlowComplete; return }
    bit = f_38BB2B(ev.port)
    if ((an.mask & bit) == bit) return                               // 0x7b8372: fired already; unknown port (bit 0) -> nothing
    updated.Add(an); an.mask |= bit
    linkQueue.Enqueue({id, ev.port, 0}); pending[id] += 1; busy token; request tick                      // 0x7b83f1
```
- kind 0 = "fire the port and leave" (246 of the 298 PostEvent construction sites, plus helper f_5473E0 whose 10 callers
  all pass 0), kind 1 = "fire the port and stay" (48 sites), kind 3 only in JOIN `T18648` (2 sites), kind 2 only in AND
  `T27261` (1 site). Tally of every `newstruct T15867` site in all 745 programs (the kind is the last constructor argument).
- A port fires at most once per activation (mask). A node that left by kind 0 is NOT finished: a later signal makes a
  fresh ActiveNode (count 1, mask 0).
- The finished dictionary gets an id in exactly four places: 0x7b8b11 (1-of-M join with M > 1), 0x7b815d (kind 3 while
  count < max), 0x7b85e9 (list B target), 0x7b87fd (downstream of a list B target, see 6). Its value is the id.
  It is consulted in three places: 0x7b8984 (no activation), 0x7ff714 (no second cancel), 0x81b713 (events dropped).
  It is a tombstone list ("inputs that arrive later must not start this node again"), not a "done" list.

## 6. List B = cancel: `f_7B84EE` (0x7b84ee) with `T10966.v4` (0x8bfad0)
```
f_7B84EE(target b):
    if (active.TryGetValue(b)) { active.Remove(b); f_31CA28() }
    if (!finished.ContainsKey(b)) { finished.Add(b, b); finishedIds.Add(b) }                 // 0x7b85e9
    set = {}; if (!T10966.v4(desc(b), def, &set)) { OnNodesCancelled(..); budget -= 35; return }
    for d in set:
        fin = (data(d) is T2819 /*all-of-M join*/) || pending.ContainsKey(d)                 // 0x7b8757
        if (active.TryGetValue(d)) { active.Remove(d); f_31CA28() }
        if (fin) { if (!finished.ContainsKey(d)) { finished.Add(d, d); finishedIds.Add(d) } }
        else removedIds.Add(d)                                                               // 0x7b87d9: only dropped from "in progress"
    budget -= set empty ? 35 : 50;  OnNodesCancelled?.Invoke(removed ActiveNodes, descs)     // +56
T10966.v4(desc, def, set):                // downstream walk
    for port in f_A07E6(desc.data):       // the ports the node's data TYPE declares (marker interfaces), 0xa07e6
        for t in list A(desc.id, port):
            if (data(t) is T21780) continue          // only the N-of-M join type implements it: joins stop the walk
            set.Add(t); recurse(t)                   // no "already seen" test in the game
```
`f_A07E6` port list: T979 continue, T11877 option1, T21191 option2, T9167 option3, T25449 pass, T5490 fail, T28965 unlocked,
T25097 activated, T26372 completed, T13125 read, T12545 received. option4 / option5 are not in it. For 162 of the 164
node types every port used in a47.json is declared this way; the two exceptions (b5dacfe6, 3a48571f) only add option4/5.

## 7. Commit and save format: `T17881 f_38B1AE` (0x38b1ae) -> state store `17ca1d94:T3869`
```
state.s22(linkQueue); state.s23(eventQueue)          // whole queues rewritten each tick   (17ca1d94 0xffefb / 0xfff76)
for an in activated: state.s18(an)                   // upsert {Id, (i16)count, (i16)mask}  (0xffd1f)
for an in updated:   state.s18(an)
for id in finishedIds: state.s19(id)                 // drop from in-progress, insert into finished (0xffd60)
for id in removedIds:  state.s21(id)                 // drop from in-progress (0xffdff)
for e in exited:       state.s20(e.id, e.type)       // drop from in-progress (0xffe7d)
if anything was activated or exited: request a save (T4813.s0)
```
- In-progress record = 8 bytes {i32 Id, i16 ActivationCount (ActiveNode+12), i16 mask (ActiveNode+20)}. The save field
  `$0x7c27f103` that FLOW.md calls "flags" is the FIRED-PORT MASK: 4 = received, 8 = unlocked, 136 = unlocked|activated,
  0 = nothing fired yet. (In the saves: 136 and 8 only on type 8ea8f71f, 4 on message types cb534cdb / 49269997.)
- Both lists are kept sorted by signed Id (binary search `f_24989`, 0x24989; insert `f_601C9A`, `f_6899EB`).
- Save header (T3869+8): +0 Version (4099), +4 Id (0x5b5eeffe), +12 IsRunning, +13 "definition changed", +16 i32.
- Also saved: pending link signals `$0xab5cbcd4` {node, port, index} and pending events `$0x7abacb52`
  {node, port, kind, flag}; `f_7B7CA8` (0x7b7ca8) puts them back into the runner queues on load.
- What is in "finished" in real saves (10 dumps, 81 entries): 32 are 1-of-M joins with M > 1, 48 are list B targets of
  some (node, port), 1 is not in the story000 graph (other flow). No exception. No dump has an active pass-through node.

## 8. Load
`T17881.v18` -> `f_76F8A3` (0x76f8a3):
```
await api.s0(); await state.s27()
if (state.s10() && (state.Id != 0 || state.Version != 0)):          // 0x76fa77: there is saved flow state
    await state.s28(definition.id, definition.version)                // 17ca1d94 f_11C876: if Id/Version differ: header+13 = 1;
                                                                      //   then the per-flow migrator T189.s0 (story000: 5b5eeffe T20.v4 0x257eb)
    ctx = new FlowContext(info, def, state.s13(def), state.s14(def))  // f_7B934E 0x7b934e
    api.s2(ctx) -> runner.v14 Initialize(ctx, T10966);  runner.Start; state.IsRunning = true
else: ctx = root node only (f_7874AC: ActiveNode(root, max 0, count 1)); api.s2(ctx); state.s24(ctx)
```
- `state.s13` (17ca1d94 T3869.v18, 0xffa04): for every in-progress record whose Id still exists in the graph:
  `new ActiveNode(desc, max = def.s6(id), count = record.count, mask = record.mask, b0 = 0, b2 = 0, b3 = 1)`.
  `state.s14` (0xffabc): finished ids that still exist in the graph. Unknown ids are silently skipped. Nothing else is checked:
  no link is re-evaluated, counts are not compared with max, finished/active overlap is not tested.
- `runner.v14` (0x31c742) copies the active nodes into `+216`; while `+228` is false every Tick only runs `f_31CE52`
  (0x31ce52): `OnNodeActivated(desc, an)` for 100 nodes per tick (5 when throttled), then `OnRestored(ctx)`, `+228 = true`.
  So EVERY in-progress node gets its behaviour started again through the same executor entry as a fresh activation
  (`T12027.v11` 0x8d6f23), with info.restored = 1 and the saved count and mask.
- The story000 migrator (5b5eeffe 0x257eb) patches old saves by editing the two lists directly (e.g. saved version < 4099:
  "finished has 262800614, finished lacks 427688955, in-progress lacks 2086633654 and 1884333289 -> insert in-progress
  {751266146, count 1, mask 0}"). The developers themselves move the story by rewriting these lists.

## 9. Does the runtime read the trigger rules (dada `#3ed8929d`)?  The runner: no. The library: yes, in a path solver.
Definition provider `T14843` (interface T18834) wraps only graph natives (getter x86 0x19f8490 -> object [0x9E25720]):
```
s0  root node            D55730B001DAFE90 (obj+0x18) + 1D3E605C8C266E8F          s1 GetNode(id)   1D3E605C8C266E8F (type hash, entry+8)
s2  GetNode(id, type)    -                                                       s3 type hash     1D3E605C8C266E8F
s4  node count           655434928AD8173A (obj+0x24)                             s5 node by index 8C7E3B143C915291
s6  max activations      D23AE8BF4D6DF467 (entry+0x28)
s7/s8 list A item        9385820775FF5704 count, 45E7400267E0181B item           s9  list A count
s10/s11 list B item      E0746C9CC3C338A1 count, 65C66DBA6C3C6A4B item           s12 list B count
s13 ports of a node      62AEE2205EAFFC15 count, 452DF102B925F743 item           s14 info {id, version}   s15 desc cache
(f_2E3E74 NodeDesc factory: 5200D00C0C67AB21 component count (entry+0x34), A879DC766CAD02DF component type)
```
None of the runner functions (sections 2-6) calls anything else: the runner follows link lists A/B only.
But a SECOND definition object exists ([0x9E25738], getter x86 0x450db00) and it is the dada file: +0 `#e6e17f14`, +4 version,
+0x10 sorted map of 0x28-byte items = `#2043f8dd`, +0x28 sorted map of 0x20-byte items = `#3ed8929d` whose rule records are
0x40 bytes {+0 id, +4 trigger {node, port}, +0x10 `#b5e276ad`, +0x20 `#d066f3fe`, +0x30 `#7a73e7d4`}. Script class
`T25131` (interface T5208, 0x516748..) wraps its natives:
```
s2 A04DB08D465E063D (node) -> #7263d15a {#15c49498, #fbb54295}     s3 6AB115D955C103DB -> #730a7cfe      s4 11B15EEA1371A386 -> #ba74bd82[0]
s5 C1C129DDC33173A2 -> #ecc3919f (how many rules are needed)        s6 4120447EF3E09F9E -> #2210f816 (rule kind)
s7 EA6D2F94BF0EA4A4 + 48C6960883FA7617 -> rule ids of a node         s8 67EA04702D722FD5 / s9 0872A3BC859C70FC -> trigger node / port of a rule
s10/s11 AFEFEECB03608D2A -> #d066f3fe items                          s12 96151F28F799DF19 + 1F92EB6E86D71533 + 7BD20023EF9828A2 -> #b5e276ad items
s13/s14 4F82B1292711B1BA -> #7a73e7d4                              s15 310E70095B7F69CA (node, PORT) -> #80c1c929[node][port] = [{owner, rule id}]
```
(third sorted map at object +0x40 = `#80c1c929`, x86 0x2b326f0.)
Its only consumer chain is `T20072.v4` (0x7c4434) -> `f_6A3E7D` (async, 629 lines): a BACKWARD PATH SOLVER (section 11).
It is reached from `T17881.v12` (0x7bc90e, IFlowController T17986.s8) -> `f_703F7D` (0x703f7d):
```
if (busy(+48) || state.IsRunning) return                              // 0x703f96 / 0x703fad: only while the flow is NOT running
ctx = await api.s11(targets, cancel, flags)                           // T3830.v15 0x77a975 -> f_6F352D -> f_3E72A1:
                                                                      //   plan = T24930.v4 -> T20072 solver; ctx = T3813.v8 -> f_82C1D1 (plan player, not decoded)
if (ctx != null) { api.s2(ctx) /*runner.Initialize*/; state.s24(ctx) /*rewrite both save lists, 17ca1d94 0x100007*/;
                   request save; if (autostart) { api.s9() /*Start*/; state.IsRunning = true } }
```
Callers of T17986.s8: 08d17348 f_3ABCAD (<- f_65513A) and 17ca1d94 f_1E0B26 (<- f_24C343 <- T4316.v8 0x262d0d). The latter first
calls T17986.s10 (T17881.v14 0x38b44a = "first node whose desc satisfies a predicate") with predicate 17ca1d94 f_11B3FB:
node data is T3449 (type 8ea8f71f) with property 1abb5826 == wanted id and bool property 98baa391 or e64e0e87 set, or node
data is T280 (type 0ade31df78fdd98f) whose list contains the id; then `s8({node}, flags 30, cancel, autostart)`.
(98baa391 / e64e0e87 do not occur as columns in a47.json `#eab9e422`, the store the node getters read (x86 0x5ec2f10 = object+0x30),
so with the shipped data only the T280 branch can match. Not followed further.)
So the game contains its own "put the story at these nodes" function; the rules are its input.

## 10. Sanity check against the live rounds (`python runner_sim.py live`)
`runner_sim.py` implements sections 2-6 (no budget) and the two join behaviours; other nodes stay active until posted.
Start = the Lab Fees save (its 239 in-progress ids are exactly round 0 `before`), 11 rounds, 27 forced posts (kind 0):
- 27 of 27 posted nodes left the active set.
- 34 of the 35 nodes that disappeared are predicted (27 posted + list B cancels: 7222EBE2, 0F3EAD0D, CDFF3850, 0F1B61CC,
  A22833A9, 00649113, 046885A8, all active list B targets of a fired port). The one extra (9EF1853B, type b72f3453,
  round 3) is a node that completed by itself. No node predicted to leave was still there.
- 33 nodes appeared: 23 are activated directly by the model (through relays and 1-of-M joins), 3 are reached through a
  node the model activated and that was gone again 15-20 s later (completed by itself), 7 are reached from freshly
  activated 8ea8f71f nodes that stay active and fire `unlocked` / `activated` with kind 1 (01641788 in round 1,
  81892AA2 in round 8). 0 unexplained.
- 6 nodes the model activated were not there at the snapshot (completed by themselves): 0DAE8039, 66DCF8B7, 07CB9A25,
  9B0E8447, 7DCAF639, B0DB869A.
Output: `SP/wf1/runner/live_replay.txt`.

## 11. The path solver (what was decoded) and two experiments with it
Data model, checked on dada.json + a47.json (`python runner_checks.py`, line 4):
- `#3ed8929d` = "rule owners" (7,150 nodes: joins, relays with several inputs, branch nodes, ..). A rule of an owner is one
  incoming CHAIN: `#2aed1825` trigger {node, port} -> `#d066f3fe` chain members [{node, port}] in order -> the owner.
  For 10,703 of 10,703 rules the `#d066f3fe` nodes are exactly the nodes whose `#2043f8dd/#7263d15a` = {owner, rule id};
  for 10,611 the sequence trigger.port -> member -> .. -> owner is a list-A chain in a47.json. Owners have `#7263d15a` = {self, -1}.
- `#b5e276ad` [{node, ports}] = ports that must NOT fire if this chain is used; `#80c1c929` [node][port] = rules that need that port.
- `#2210f816` kinds: 021f098a root (1), 7ff12a93 = "`#ecc3919f` of the rules" (1,063 owners, all of type d65a6753),
  506c1c9b (475), 7fc5e913 (3,106), 4f485502 (2,505): the solver treats the last three alike (all rules needed).
Solver `f_6A3E7D` (state object: +24 work queue, +32 chosen rules per owner, +40 ports to fire per node, +64 forbidden ports per node):
```
for t in targets: (o, r) = meta.s2(t); if r == -1: queue.Enqueue(o) else if excluded(o, r): FAIL else choose(o, r)        // 0x6a3f0b
while queue (8,500 nodes per frame):  x = Dequeue; kind = meta.s6(x) (missing: FAIL)                                       // 0x6a4068
    root: state.root = x
    7ff12a93: need = meta.s5(x); cands = rules of x not excluded; fewer than need: FAIL; exactly need: take them;
              more: strategy.s0(cands, x, need, ..) (T13766; default T17801.v4 0x387482 = fewest chain members first)
    else:     every rule of x: excluded -> FAIL, else choose
excluded(o, r)  f_3F90C1: some forbidden (node, port) lists (o, r) in `#80c1c929`
choose(o, r)    f_3F9591: add to chosen (already there: stop); forbidden += rule.`#b5e276ad` (f_3F92A6);
                fire[trigger.node] += trigger.port (f_3F94AD); enqueue trigger.node unless queued
steps = f_3F8899: owners in dependency order from the root (an owner is emitted when the trigger nodes of all its chosen rules
        are emitted); each step {node, ports to fire, chosen rules that have chain members}; FAIL unless steps == chosen + 1  // 0x6a444c
f_3F81C9: every target must be covered by a step;  f_3F8493: walking the steps backwards, the LAST node of every node TYPE
plan T3577 {targets, steps, that set, .., definition}                                                                      // 0x6a4531
```
Not decoded: the plan player (T14500, f_82C1D1 679 lines, T3778.v5 f_77942F 972 lines, f_77A00D, f_80F566) that turns the
plan into a FlowContext, and the other strategies (T24456, T21340, T8591; chosen by bootstrap argument 8).

`runner_solver.py` re-implements the solver part. Results (all offline):
- `selfcheck`: the in-progress set of each of the 9 story saves, given as targets, solves without conflict, reaches the root and
  passes the game's own completeness test (steps == owners + 1): e.g. Lab Fees 239 targets -> 369 owners, 370 steps.
- `replay` (experiment, my own forward player = runner_sim, ports unlocked/activated/received posted with kind 1, others kind 0):
  starting from the ROOT NODE ONLY, playing the steps reaches a state that contains every in-progress node of the save
  (223/223, 219/219, 239/239; "only save" = 0 in all 9) plus 54-88 extra active nodes (side nodes that the real game finished
  by itself), and its finished set is a subset of the save's (22 of 27 for Lab Fees).
- `advance A B` (experiment): from real save A, post only what is still playable towards save B's in-progress set:
  Gone Fishing -> Gear Up 11 posts, 223/223 reached, 6 extra; Gear Up -> Just a Scratch 2 posts, 219/219, 3 extra, finished
  19 = the real 19; Just a Scratch -> Lab Fees 36 posts, 239/239, 24 extra, finished 25 of the real 27.
- `advance 97d0c460 2CDE0C56` (a chapter 2 node, property da74d0e2 = joaat('mtl_drive')): 374 posts, target active, but
  573 other nodes active and 478 finished: without the behaviours that finish side nodes the state bloats. The post list is
  usable as a live script (the game's own behaviours then tidy up), not as a save to write blindly.

## 12. Point-by-point comparison with the 'structure' investigator (leads L6-L8), resolved on the listing
| point | structure / L6-L8 | runner (this file) | resolution (code) |
|---|---|---|---|
| list A target active already | count++ while < max, behaviour runs again | same | f_31CCA1 0x31ccbd `count >= max -> return`; OnNodeReactivated (+72) = executor v12 0x8d7683 |
| list A target finished | nothing | same | 0x7b898f `T14198.s27` on context+24 |
| a46faa0e without components | pass-through, never active | same | 0x7b89c4; `5200D00C0C67AB21` = component count |
| d65a6753, no components, ced85689 <= 1 | pass-through; finished "if max > 1" (structure.md) / "its id is then finished" (L6 summary) | finished ONLY when max > 1 | 0x7b8ae9 `def.s6(t) > 1` then `set_Item` 0x7b8b20. L6's short form drops the `max > 1` condition; structure.md has it |
| d65a6753 otherwise | stays active, `continue` kind 3 when count reaches threshold | same, plus: kind 3 puts the id on the finished list only while count < max; mask > 0 -> PostEvent(port 0, kind 3) | T18648.v13 0x3b084f (info+8 mask > 0; info+4 count >= data+0 N); f_7B7D8D 0x7b7fce `count < max` -> 0x7b816c Add |
| 1868b8dd | AND-join, `continue` kind 0 at count == max | same; NOT finished after firing (kind 0) | T27261.v13 0x58fb06; kind 0 path 0x7b7de6 has no finished write |
| `#b5184450` | = in-degree on d65a6753 / 1868b8dd, 1 elsewhere, 0 root | = in-degree on all 13,339 nodes | same statement (other nodes have in-degree 1); `runner_checks.py` line 1 |
| list B target | removed from active, written to finished | same | 0x7b85e0 / 0x7b85f8 |
| below a list B target | L6 summary: "together with everything below it ... terminated ids go to the finished dictionary" | removed from active; FINISHED only if the node's data class is T2819 (= 1868b8dd) or it has a pending link signal (+160); every other one goes to the 'removed' list only and can be activated again later | 0x7b8757 `castclass T2819`, 0x7b876b `T9535.s26` on +160, 0x7b87d9 -> removedIds (+208) -> state.s21 (drops from in-progress, does NOT add to finished). structure.md section 1 says the same as this file; only the L6 summary is wrong |
| walk below a list B target | stops at classes implementing T21780 (only d65a6753) | same; follows only the ports the data TYPE declares (f_A07E6: no option4/option5); no visited set | T10966.v4 0x8bfb41; `T8699.s13` result popped at 0x8bfb5d |
| kind 2 | "internal" | count < max -> stay active with flag bit 2; else exit (only poster: T27261 when count > max, which cannot happen because count is capped) | 0x7b7ec2 |
| L8 jump | runs solver + applier | same chain, plus a guard: it returns at once while the flow controller is busy (+48) or the flow state says IsRunning | f_703F7D 0x703f96 (+48), 0x703fad `T15219.s4` = 17ca1d94 T3869.v9 0xff9b0 = header byte +12 (IsRunning). Stop = T17986.s1 = T17881.v5 0x38b3b8 writes IsRunning = 0. The story caller 17ca1d94 f_1E0B26 does not call Stop itself |
No other difference was found.

## 13. (a) Event kinds, ActiveNode flag bits, and the save's per-node "flags" field
Event kinds (f_7B7D8D, `switch` at 0x7b7dd6; ev = {+0 node, +4 kind, +8 port, +12 flag}):
| kind | node must be active | effect on the node | finished? | port fired? |
|---|---|---|---|---|
| 0 | yes (0x7b7da8) | OnNodeExit, removed from active, `exited` list (0x7b7de6) | no | yes, if port != 0 and not fired before |
| 1 | yes | stays active, flag bit 2 cleared (0x7b7e78) | no | yes |
| 2 | yes | count < max: stays active, flag bit 2 set (0x7b7ef4); else as kind 0 | no | yes |
| 3 | yes | mask == 0 and port == 0: as kind 2 (0x7b7fc8). Else: if count < max -> id added to finished (0x7b816c); then as kind 0 | only if count < max | yes |
After the switch (0x7b820a): port == 0 -> only the "flow complete" test (kinds 0, 2, 3); else bit = f_38BB2B(port); `(mask & bit) == bit` -> nothing (0x7b8372; an unknown port gives bit 0 and is dropped); else `updated.Add`, `mask |= bit` (0x7b83cc), link signal {node, port, 0} enqueued (0x7b83f1). The port fires even when the node already left (kind 0): the ActiveNode object is still in hand.
Who posts which kind: tally of `newstruct T15867` (see section 5): kind 0 246 sites, kind 1 48, kind 3 two (T18648), kind 2 one (T27261).

ActiveNode `+16` flag bits (runtime only):
| bit | set / cleared at | meaning (as far as read) |
|---|---|---|
| 0 | ctor arg b0 (f_582BE0 0x582bfb); executor v11 0x8d7203 / 0x8d7221 | node is held: a pending component-wait object (executor +128, `T3401.s27`) with items, or the bit-5 condition; the behaviour was NOT executed |
| 1 | ctor always (`flags = 2` at f_31CB0C); executor 0x8d6f79: result of `T26027.s11` | not named |
| 2 | ctor arg b2; event kind 2 (0x7b7ef4) / kind 1 clears (0x7b7e8f) | "waiting" after kind 2 |
| 3 | ctor arg b3 = 1 only in the load path (17ca1d94 T3869.v18 0xffa8c) | restored from save; passed to the behaviour as info+16 (0x8d725e) |
| 4 | executor 0x8d731b after the behaviour ran | behaviour ran once; passed as info+17 |
| 5 | executor 0x8d71a3 / 0x8d71c1 | hold condition from `T23138.s4` (not decoded) |
Behaviour info struct built at 0x8d7243 and 0x8d7756: `{+0 id, +4 count, +8 i16 mask, +12 max, +16 restored, +17 ranOnce}` (T18648 reads +4 and +8, T27261 reads +4 and +12).

Save per-node field `$0x7c27f103` = the FIRED-PORT MASK (confirms the 'save' investigator). The commit writes in-progress records
only through 17ca1d94 `T3869.v23` f_FFD1F: `{+0 i32 ActiveNode.desc.id, +4 i16 ActiveNode+12 (count), +6 i16 ActiveNode+20 (mask)}`
(0xffd31..0xffd52); load reads the same three fields back into the ActiveNode ctor (0xffa44 / 0xffa7e / 0xffa84). The flag word (+16) is never written.
Bit -> port (f_38BB2B 0x38bb2b, constants in the listing; names = joaat of the word):
`0x1 read 44db7dcc, 0x2 option4 46dd3f46, 0x4 received aa19692e, 0x8 unlocked 19759604, 0x10 continue 304d4edd, 0x20 option3 35749c75,
0x40 completed 362e5b2f, 0x80 activated 84b14d71, 0x100 fail 894a7a12, 0x200 option1 bc3baa01, 0x400 option2 ce764e76, 0x800 pass e1c0e231,
0x1000 option5 f9c1a50c`. Inverse table f_38BDAD (0x38bdad). Saved values: 136 = unlocked|activated (49 records, all type 8ea8f71f),
8 = unlocked (2, 8ea8f71f), 4 = received (9 on 49269997, 1 on cb534cdb). 60 of these 61 records have a bit for a port that has NO link in
a47.json (e.g. 8ea8f71f with only `completed` linked): a port fires and is recorded even when nothing listens.

## 14. (b) What happens on load
1. `T17881.v18` -> f_76F8A3 (section 8). If the save has flow state, 17ca1d94 f_11C876 compares saved Id/Version with the definition and
   calls the per-flow migrator `T189.s0` (story000: list edits by hand, section 8).
2. Context = `state.s13` (T3869.v18 f_FFA04) + `state.s14` (T3869.v19 f_FFABC). Validation: a record is dropped silently when
   `T18834.s1` (GetNode) returns null for its id (0xffa61 / 0xffb09). Nothing else: count is not compared with max, the mask is not
   compared with the node's ports, active/finished overlap is not tested, no link is re-evaluated.
3. Runner `v14` (0x31c742) stores the restored ActiveNodes at +216. Until all are replayed, Tick only runs f_31CE52 (0x81b5b8 -> 0x31ce52):
   for each restored node `OnNodeActivated(+64)(desc, an)`, 100 per tick (5 when throttled), then OnRestored (+96), `+228 = 1`.
   OnNodeActivated is the SAME delegate a fresh activation calls (f_31CB0C 0x31cc80); the runner adds it with T15749.v24 (f_31C507, vtable
   slot 24 = T24109.s11). f_413D76 binds `ldvirtftn <token>000000` (slot 0 of an 8-slot interface of its 2nd argument) to T24109.s11;
   the executor T12027 implements the 8-slot interface T29280 at vtable 11..18, slot 0 = `T12027.v11` f_8D6F23. (The token 0x6072 itself
   was not resolved to T29280; the match is by slot count and by the earlier binding notes in SP/re-vm/NOTES.md.)
   Content nodes in progress in the 10 dumps: 35d4c724 598 records, 5ccd7730 58, 587765de 0 (consistent with point 5).
4. Executor v11 for a restored node: (i) creates its components anew: for every component descriptor `f_8D6E51` -> `T14883.s0` (new
   component object) and registers it (executor +112, `T8993.s18`) - there is no "restored" branch, so component state (timer start etc.)
   is whatever the component's own code makes of a fresh start (not checked per component type); (ii) if a hold condition is met (bit 0 /
   5 above) it returns without running the behaviour; (iii) else f_8D7F50 -> `T24330.s0` = the behaviour's Execute with
   info {count and mask from the save, restored = 1, ranOnce = 0} (0x8d7fe8).
5. Content nodes (17ca1d94 T4883, Execute v7 f_14831B): the code reads no field of the info struct (only args 1-2 go to f_147360), so a
   restored content node runs exactly as a fresh one: `if (!_0x4EF42D5028285F5F(guid)) _0x7467DC6EF5A16C74(guid, 1)` (0x1484a1 / 0x1484b7)
   = the content is switched on again if it is not on, and the node waits (Deferred T22700). 587765de nodes are never in progress (they
   leave with kind 0 on their first run).
6. Saved queues: pending link signals `$0xab5cbcd4` and events `$0x7abacb52` are put back into the runner queues (f_7B7CA8 0x7b7ca8).
So a save edited to contain node X "in progress" makes the game run X's behaviour (and arm its components) at load, with the saved count
and mask. A save edited to contain X "finished" makes every later list A signal to X, and every event of X, a no-op.

## 15. (c) The finished dictionary (context +24, `T14198` = Dictionary<int,int>, value = the id)
Writes (all `if (!ContainsKey(id)) Add(id, id)` except the first, which uses set_Item; each also appends to finishedIds +200 -> state.s19):
| where | condition |
|---|---|
| f_7B892A 0x7b8b20 | list A reached a d65a6753 node with no components, `ced85689` present and <= 1, and max activations (in-degree) > 1 |
| f_7B7D8D 0x7b816c | kind 3 event with (mask != 0 or port != 0) on a node whose count < max (only T18648 posts kind 3) |
| f_7B84EE 0x7b85f8 | the node is a list B target of a fired (node, port) |
| f_7B84EE 0x7b880c | the node is below a list B target (T10966 walk) AND (data class T2819 = 1868b8dd OR it has a pending link signal) |
Reads in the runner: 0x7b898f (f_7B892A: no activation), 0x7ff720 (f_7FF57F: list B target already finished -> skipped), 0x81b713 (Tick:
event of a finished node dropped). Elsewhere in 08d17348: T19552.v8 f_7085AE (context clone), T19552.v5 f_3DEAF2 (Count, with +32);
17ca1d94 T4631.v29 f_133A9A enumerates it (a state writer). The fast-forward job's dictionary at (+32).+96 (f_77947C, f_77A00D,
f_779B3E, f_80F83B) is a different object. No call removes an id: the only T14198 slots called in big.asm / flow.asm / story000.asm are
s15 (2), s18 (4), s26 (7), s27 (3), s29 (1), s41 (3: clone / enumerate). An id leaves "finished" only if the save list is edited
(the story000 migrator does that) or the context is rebuilt (the jump, section 11).
Real saves (10 dumps, 81 entries, `runner_checks.py` line 2): 48 list B targets, 32 1-of-M joins with M > 1, 1 id from another graph; no
kind-3 or below-B entries occur.

## 16. (d) Max activations and the two multi-input types: confirmed (sections 4, 12). Summary
- `max` = `def.s6` = node entry +0x28 = `#b5184450` = list A in-degree (13,339 of 13,339). Count is capped at max (0x31ccbd) and only
  rises while the node stays active; it restarts at 1 when the node is activated again after leaving.
- d65a6753 (N = `ced85689`, M = in-degree): no components and N <= 1 -> pass-through, finished when M > 1. Else active; each input
  re-runs T18648: count >= N -> `continue` kind 3 -> finished if N < M (so the remaining inputs are dropped) -> exit.
- 1868b8dd: active on the first input; each input re-runs T27261: count == M -> `continue` kind 0 -> exit, not finished.
  A cancelled input never arrives, so an AND-join one of whose inputs was cancelled waits forever (unless it is itself below the
  cancelled node, then it is finished by 0x7b880c).

## 17. Simulator status
`runner_sim.py` matches sections 2-6, 13 and 16 (no tick budget; behaviours modelled only for d65a6753 / 1868b8dd; other nodes stay
active until posted). `python runner_sim.py selftest` passes. `python runner_sim.py live` (11 rounds, 27 forced kind-0 posts, start = Lab
Fees save = round 0 `before`): removals 34 of 35 observed predicted, 0 predicted removals wrong; activations 29 predicted, 23 seen, the 6
others gone by the snapshot (instant behaviours); 10 observed activations not predicted, all reachable from nodes whose behaviour fired
by itself (3 via predicted nodes that completed, 7 via 8ea8f71f nodes firing unlocked/activated). Unexplained: 0.

## Dead ends / not done
- The executor (`T12027`) beyond its entry points; which behaviour class serves which node type (other than the joins) - see branch.md Table A.
- The hold condition of executor v11 (`T23138.s4`, `T3401.s27`, flag bits 0 and 5) and flag bit 1 (`T26027.s11`) are not named.
- Whether each component type restores its own progress at load (timer start, clock) was not checked: the executor creates them fresh.
- Who calls `T4316.v8` (the story-side caller of the jump) and whether the flow is stopped at that moment: not traced.
- The plan player behind IFlowController.s8 (section 11) and what its flags (30 at the one story-flow call site) select.
- Names of the two "throttle" hashes (0xF487B11B, 0xAAF0D7B9), of busy-token hash 0xD296257C, of the rule kinds
  (7ff12a93, 506c1c9b, 7fc5e913, 4f485502, 021f098a) and of the `push.f32 0x33` type that makes an exit request a flagged save.
- Budget interplay was read, not simulated. `runner_sim.py` treats a tick as "run until both queues are empty".
- The kind-1 port set used by the experiments (unlocked, activated, received) is inferred from save masks, not from the
  behaviours; the game's player asks the behaviour (T24187.s1, called at 0x77a2e1).
- Nothing here was run in the game.

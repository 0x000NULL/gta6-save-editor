# instance: what the jump's content ApplyPort gets from `T13046.s1(guid)`, and whether it can stall (offline, 2026-12-02)

Status 2026-12-03: code reading, never tested in the game. Route J (the built-in jump) was not run: Route R ('flow
pass') reached chapter 2 live on 2026-12-02 and the editor now skips offline (REPO/storyskip.js). ViceHook's 'flow
jump' exists only in the uncommitted VH working tree. The answer here stands as FLOW.md's correction of the jump path.
SP (the research scratch folder) is now H:/GTA6/research-scratch.

Key `instance`. Offline only: listings big.asm (08d17348), flow.asm (17ca1d94), story000.asm, a new dump of
e435bf6c ("scriptbase", SP/wf1/instance/e435bf6c.asm), tinfo.py / impls.py / xrefs.pkl, exe via re-flow/img.py.
Re-check tool: `python -I research/pso/instance_check.py <SP>/re-vm/big.asm` (31 instruction asserts, all pass).
VM field offsets as printed in the listings (object offset = +8 + X).

## 0. Answer in short

* `T13046.s1(guid)` (T7817.v9, f_665d29) is a throttled wrapper around ONE synchronous lookup:
  `T198.s0(guid)` = `T11823.v4` (f_6a35ef) = query a data store for the entity whose component holds `guid`, read
  its 24-byte record `{GUID, u32 +16, u32 +20}` and return it wrapped in a T3937, or null if no entity matches.
  The record layout is the content-database record (name hash at +16, the field f_124bba / T1067.v15 use as the
  completion / Discovery id). **Nothing in this path reads whether the content is switched on, running or
  completed, starts a script, or requests streaming.** Natives in the whole path: IS_SCREEN_FADED_OUT and
  `_0xECBFED88A18A9D7F` (generic ECS component read), plus 48391b87:T222.s7 (the query).
* So for cases (a) on-but-idle, (b) off, (c) already completed, (d) running the value is the SAME: the record if
  the GUID is in the store, else null. The store is filled by an async load at service start (T11823.v11,
  `T222.s60`) and its record shape matches the zdatb content database, so all content GUIDs should be found.
  That the store IS the zdatb (2df2f9204443fc32.zdatb) is strongly indicated, not proven byte-for-byte.
* IS_SCREEN_FADED_OUT does not make the request wait for a fade. It only picks the path:
  faded out (and store ready) -> lookup done at once inside the call (task already complete);
  not faded -> request queued, answered at the next update of the T7817 service (pump v7). No timeout, and
  the cancellation token argument is ignored.
* Stall: possible only if (1) the store never becomes ready (T11823 +28 stays 0: load failed or not finished;
  the pump then returns early on every update and the queue is never served) or (2) the T7817 service is never
  updated while it is dirty. Both hold in a normal loaded story session as far as can be read offline (real
  passes, which use the synchronous `s0` on the same store, do record completions), but the per-frame driver
  of the update was not pinned.
* Conclusion for a bare native jump to A03CE927, flags 30, no fade: completions, 702d5a0c, Discovery 0x80 and the
  stats events ARE written (provided the store holds the 23 GUIDs, see 3), each content item costing at least
  one service update instead of finishing in the same tick. A fade-out before the jump makes every lookup
  synchronous (the game's own launcher fades; that is what the fast path is for). Never set T7817 +60.

## 1. T7817.v9 (= T13046.s1), f_665d29, instruction by instruction

T7817 fields (from f_5bdeb4 construction and the methods): +0 u8 dirty, +8 delegate "update requested"
(T5986 base: e435bf6c:T2057 s0 = IsDirty, s1/s2 = add/remove handler, s3 = Update = v7), +16 the store (T198),
+24 queue of pending requests (ring: +0 array, +8 head, +16 count, +20 version), +40 second queue (s3/s4
query requests, not used by the content path), +56 in-flight counter, +60 u8 disposed, +64 limit = **80**
(f_5bdeb4 0x5BDEB9 `push 80`). Only one construction site of T7817 (f_5bdeb4, called from f_7006af, called
from story000 f_4347a), whose store is a new T11823 (f_7006af 0x700712). T13046 has one implementer (T7817),
T198 one concrete implementer (T11823; T716 abstract base) - impls.py.

| offset | what |
|---|---|
| 665d31 | `if this.+60` -> FromResult(null) (665d61..665d7b) |
| 665d50 | `if guid == default` -> FromResult(null) |
| 665d7d..665e9a | scan queue +24: a pending T11186 with the same GUID -> return ITS task (duplicate requests share one) |
| 665ea4 | `req = new T11186{guid, +16 = new TCS (b6cb0ceb:T10149)}` |
| 665ed4 | `if store.s5()` (T11823.v9 f_247f28 = byte +28 "ready") |
| 665edd | `&& IS_SCREEN_FADED_OUT()` |
| 665eee..665f0d | `&& this.+56 < (IS_SCREEN_FADED_OUT() ? +64*10 : +64)` (800 when faded) |
| 665f13..665f4d | then: +56++, `r = store.s0(guid)` (SYNCHRONOUS), +56--, `req.s1(r, this)` = TCS.SetResult(r), return the (completed) task |
| 665f4f..665f9c | else: `f_60e95a(+24, req)` enqueue; if !dirty: dirty = 1, invoke +8(this, 1); return the pending task |

The fourth argument (f_124bba passes this.+48, a token) is never read (only `ldargs4 0,3` / `1,2`).
T13046.s0 (T7817.v8, f_1815d1) is just `store.s0(guid)` - the synchronous form the REAL pass uses
(17ca1d94 f_299ef 0x299F9).

T11186 (base T5994, iface T18323 at slot 5): s0 = f_1289e0 (its GUID), s1 = f_22416e (SetResult(arg) or null),
s2 = f_224195 (SetResult(null)), task getter T5994.s4 = f_22415f. b6cb0ceb f_1a3653 = `if !task.IsCompleted:
task.+16 = value; complete`; f_17e673 reads task.+16 (what f_124bba reads at 0x124CAD).

## 2. The pump T7817.v7 (f_666138) and the shutdown T7817.v14 (f_756ccd)

* v7: return if +60; return if `!store.s5()` (not ready: requests stay queued); `limit = faded ? +64*10 : +64`;
  `while (+56 < limit && queue.count)`: dequeue, `r = store.s0(guid)`, `req.s1(r, this)` (the +56 dec / inc
  around it is net zero, so one update drains the whole queue); then the +40 queue; if both empty and +56 == 0:
  dirty = 0, invoke +8(this, 0).
* v15 (f_1815e3, e435bf6c:T1358 slot) = `if dirty: v7()`. e435bf6c T1073.v7 (scriptbase host lifecycle,
  0x10831F) registers the thunk f_2cd25 (`T1358.s0`) for a list of services; that this list is updated every
  frame is **not pinned** (T1886 consumer not followed).
* v14 (f_7902f8 -> f_756ccd, e435bf6c:T971 slot; the thunk f_2ce7e calling `T971.s0` is registered later in the same
  T1073.v7 at 0x108D74 - reading it as the shutdown stage is an interpretation): +60 = 1,
  dirty = 0, raise (this, 0), then every queued request gets `T18323.s2` = SetResult(null). So **+60 is the
  "disposed" flag, set only at service shutdown; a shutdown completes pending requests with null, it does not
  leave them hanging.** Nothing for a caller to arrange; setting +60 by hand would make every lookup null.

## 3. The store T11823 (what "instance" really is)

* f_7006af: `_0x90AF79FF69428A0E(&id)` (handler 0x3C091A0 -> 0x3C31410: `*out = *(int*)(G_aae3b70 + 0xD0)`),
  `_0x48850716AEC19525()`, T1096{.., 0xBE40D704}, `new T11823{+0 store handle pair, +8 id, +12 true, +16 filter null}`.
* v11 (f_6a35a4 -> f_338986; slot of interface 08d17348:T1622, an async-init interface): if +8 != default: `await T222.s60(...)` (load);
  if the load fails (48391b87 f_ecaf false) return false, ready stays 0; else `+24 = f_247c08()` (entity count),
  **`+28 = 1` (ready)** at 0x338A5C. v10 (f_247bcd, Dispose): T222.s65 release, +28 = 0.
* v4 = s0 (f_6a35ef): `f_247f32(guid, &entity)`: filter delegate +16 (null here); query `T222.s7` with a one-item
  filter {0x20d6dc2e3659fd, boxed GUID} (0x247F7C); first hit -> entity; none -> return **null** (0x6A3740).
  Then `_0xECBFED88A18A9D7F(store, entity, typeof(..), &rec24)` (handler 0x3CD9870 -> 0x3CDB8A0: archetype
  bitset test, copy component data; a generic ECS GetComponent); returns `new T3937{rec24 = {GUID, +16, +20}, store,
  entity}`. If the component read fails the record is zeroed but the object is still non-null (edge case).
* f_124bba uses `rec.+16` for F704(id, 7) / B348 / D247 and T1067.v15 uses the same +16 as completion id
  (passwriter.md, ch2entry.md 2.4): that is the name hash of the 24-byte zdatb record {GUID, name, kind}.
* The zdatb itself is a paged columnar (ECS chunk) file (assets_zdatb.py: 29 pages of {cols, rows}), i.e. a
  serialized data world - consistent with T222.s60 loading it. The constant 0x20d6dc2e3659fd is in neither the
  zdatb nor the exe image (searched as 8 and 4 bytes); the exact column it addresses was not identified.
* The two content-node GUIDs missing from the zdatb (587765de nodes 590B7831, 9324EE19, branch.md 4) are not in
  flowfacts.json, so not among the jump plan's played items (grep).

## 4. What the jump's content step does per case (flags 30)

| content state | `T13046.s1` result | f_124bba writes |
|---|---|---|
| any (a)-(d), GUID in store, faded out | record, task complete inside the call | completion {C,1} if whitelisted + 702d5a0c, Discovery 0x80, B348 now, D247 one frame later, tokens |
| any (a)-(d), GUID in store, NOT faded | record, at the next T7817 update | the same, at least one update later |
| GUID not in store | null | tokens only (exit 0x124DE7) |
| store not ready (+28 = 0) | never (queued) | **job stalls at this item, controller busy, flow stopped** |
| T7817 disposed (+60) | null at once | tokens only |

No script start, no streaming request, nothing to clean up from the lookup itself (natives listed in 0).
Running content (d) is NOT stopped by the lookup; ApplyPort does not switch content on or off (passwriter 6.2).

## 5. Recipe for a native caller (ViceHook `flow jump`)

1. Optional fast path, as the game's launcher: fade the screen out first and wait until IS_SCREEN_FADED_OUT
   (0x20D007B80AB8D37F, handler 0x3CD4910) is true; then every content lookup completes synchronously.
   **The fade-out / fade-in command natives are not named in natcalls.json (no DO_SCREEN_FADE_*), not
   identified here.** Without a fade the jump still completes, one service update per content item.
2. StopFlow, Jump(set, 30, token 0, restart 1) as in jumpruntime.md. Do not touch T7817 +60.
3. Watchdog: if the controller busy byte stays set for many seconds, read the T7817 object (found through
   T4883.+64 of any content behaviour, or by type record h32 e24e46b3 as flow.cpp finds the runner): queue
   count `[obj+8+24] -> +8+16`, dirty `[obj+8+0]`, store `[obj+8+16]` and its ready byte `[store+8+28]`.
   ready == 0 or a non-empty queue that never drains = the stall described in 4.
4. Fade back in afterwards if step 1 faded out.

## 6. Not determined
* Who updates the T7817 service every frame (the T1358 list built in e435bf6c T1073.v7 is the candidate).
* That the T11823 store is exactly the zdatb content database (strong match of layout and use; the query
  constant 0x20d6dc2e3659fd and the world id from `G_aae3b70+0xD0` were not resolved).
* The fade-out / fade-in natives.
* 48391b87:T222.s7 / s60 internals (query and load), the 24-byte component type passed to ECBF.

## Files
* research/pso/instance_check.py (31 asserts on big.asm).
* SP/wf1/instance/e435bf6c.asm (scriptbase listing, made with re-vm/dumpall.py).

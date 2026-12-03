# loadpath: what the game does with a save's story state on load; why the 2026-11-30 transplants fell back

Status 2026-12-03: sections 1-2 stand; saves built offline loaded and resumed (savetruth.md 5, FLOW.md 'Offline skip,
the editor and its load tests'). Settled since: the game opens the story save with the newest header time (blob 0
+0x20; file times do not matter), and the load menu reads +0x154, showing bits 24-18 (story %) as section 3 inferred,
or the total % when they are 127 (savetruth.md 8). That answers section 6's '+0x20 time' row and, in section 7, which
save the game loads and who reads +0x154. Why t1-t3 fell back to the prologue is still open (FLOW.md 'Not solved').
SP (the research scratch folder) is now H:/GTA6/research-scratch.

Key `loadpath`, 2026-12-02, offline only (no game, no emulator, nothing written outside this repo's research folder
and `SP/wf1/loadpath/`). `SP` = the research scratch folder. Programs: 08d17348 = flow runtime (`SP/re-vm/big.asm`),
17ca1d94 = story flow types (`flow.asm`), e435bf6c = service host. "store" = IFlowState 08d17348:T15219, implemented
for story000 by 17ca1d94:T3869 (vtable offset 5, so `s<n>` = `v<n+5>`).

Tools written: `research/pso/loadpath_blocks.py` (which reference save each block of a save was copied from),
`research/pso/loadpath_check.py` (checks a save against the load-path conditions below).
Intermediates: `SP/wf1/loadpath/` (dumps `*.json` of every save named below, `*.src` = container paths,
`*.blocks.txt` provenance tables, `hdr.js` / `hdrdiff.js` header dumps, `check_all.txt`, `stats_pro_gf.txt`,
`riprefs_hdr.pkl`, `read154.txt`).

## 1. The test slots of 2026-11-30 (data, all checked)

Dumped with `names/dumpstory.js` (read only): `test-slots/SARC0001..5`, `sarc0015-before-skiptest/v41` (`skip`),
`prologue-2026-11-30/SARC0015/v1` (`pro`), `chapter1.../v2` (`ch1`), `openworld.../v3` (`ow`),
`sarc0000-1337/SARC0000/v1` (`s1337`, the manual "Gone Fishing" save, block-identical to `wf1/save/dumps/gf-s0.json`),
and the Lab Fees v92 (`lf`). The five test slots are byte-identical to `SP/slot-out`, `slot2-out`, `slot3-out`,
`slot4-out`, `fwd-out` (md5 of blob 0), i.e. the dumps `flow/67fa1ff5`, `44ee7b2a`, `b632e93a`, `08ed52df`, `674e3004`.

    python research/pso/loadpath_blocks.py SP/wf1/loadpath/t3.json pro=.../pro.json gf=SP/wf1/save/dumps/gf-s0.json ... --names names-certain.json

| slot (mtime) | label | made of | header |
|---|---|---|---|
| SARC0001 (16:04) `t1` | Skip test | prologue container; from gf: ScriptFlow, ScriptFlowTaskLog, ScriptInitialSpawn, ScriptGameCompletion, ScriptWorldEventSequence; Stats_2 = prologue's with only `d3526971.story@story000` 0.99 -> 2.97 (save_diff) | prologue's (+0x154 = 02046c00), +0x158 = 2.97 |
| SARC0002 (16:08) `t2` | Skip test 2 | block-identical to t1 | as t1 but +0x154 (and blob 1 +0x18) = gf's 04100200 |
| SARC0003 (16:11) `t3` | Skip test 3 | mkslot3.js: 78 blocks = gf; from the prologue: Inventory_2, Vehicles, ScriptVehicleTracking, Stats_2 (Garages and ScriptBankLedger are equal in both saves) | gf's +0x154..0x15b |
| SARC0004 (16:16) `t4` | Skip test 4 | mkslot3.js `stats`: 79 blocks = gf; from the prologue: Inventory_2, Vehicles, ScriptVehicleTracking | gf's +0x154..0x15b |
| SARC0005 (16:21) `t5` | Forward test | a game save 6 min after gf + edits (23 blocks match no reference) | its own; +0x158 = 6.93 |

- Outcomes on record: commit bc51b7b (2026-11-30 16:14) says t1 "loaded the prologue", t2 "reached the later point
  briefly then fell back", t3 ("76 of 82 blocks") "still fell back". **t4 was made after that commit; no outcome is
  recorded anywhere** (the memory note "likely Stats_2" is a guess). t5 loaded and was played on (Gear Up autosave v70).
- In t1..t4 every other header byte is the prologue's: real-time stamp +0x20 = 6b0da2fd (= the prologue autosave's),
  +0x152 = 1, +0x15c = 15. Against `skip` (gf autosave v41) t3/t4 differ only in +0x20, the slot name and sizes /
  checksums (`node SP/wf1/loadpath/hdrdiff.js REPO *.src`). JSAV ver / ncode / nscript / gaps are equal in all saves.
  t5 also has +0x152 = 1 / +0x15c = 15 in slot SARC0005 and loaded: that mismatch is harmless.
- `loadpath_check.py` on all of them (`check_all.txt`): every ScriptFlow is {Version 4099, Id 5b5eeffe, IsRunning true},
  no id outside the graph, no id both in progress and finished. t1..t4 carry gf's 223 in-progress ids.
- The prologue save is NOT a New Game: its 13 in-progress ids are the 13 New-Game ids (`SP/vclog-copy.txt` line 1154)
  minus 5C26B547 (int_cred, done) plus 92396B93 (int_prolo content, running). PlayerPed model there is d058819f;
  gf / Lab Fees use 072b3ff4. In t1/t2 PlayerPed (prologue model, prologue position) and ScriptInitialSpawn (gf)
  disagree; in t3/t4 both are gf's.

## 2. Flow load (code, checked)

`T17881.v18` (0x7bc96f) -> MoveNext `f_76f8a3` (big.asm line 2598555). T17881.v18 is interface e435bf6c:T420.s0
(T17881 iface map: T420 at vtable 18); the only caller of T420.s0 is the service host e435bf6c f_978cc (0x978ed)
(<- f_b2244): the load runs once when the script services initialise.

    await api.s0(); await store.s27()                     // s27 = T3869.v32 f_1002af: completed task
    if (store.s10() && (store.s2() != 0 || store.s0() != 0))    // 0x76fa7c / 0x76fa8a / 0x76fa9b
        status = await store.s28(def.id, def.version)     // 17ca1d94 f_11c876: if Id/Version differ: hdr+13 = 1,
                                                          // hdr+16 = new version, migrator T189.s0; status -> +72
        switch (status) { 0,1,2,3,default -> 0x76fc71 }  // vmdis 08d17348 0x76fc5a: ALL cases the same target
        ctx = context from the saved lists (f_6f353b; s13 / s14, unknown ids dropped)
        api.s2(ctx) (runner Initialize); if !busy { if !+49 runner Start; store.s5(true) (IsRunning); native _0x22844F89B113115E(1) }
    else
        ctx = api.s12(..) = root node only; api.s2(ctx); store.s24(ctx) (rewrites the ScriptFlow lists)  // 0x76faaf..0x76fb77
    notifier f_85fe5(1)

- s0 = T3869.v5 f_ff978 = header +0 (Version), s2 = v7 f_ff994 = header +4 (Id), s10 = v15 f_1002c0 = **byte
  T3869+76**. The only store to +76 among T3869's own methods is `f_100328` (flow.asm has other `stfld.i8 +76` on other objects, not attributed) (0x10032f `stfld.i8 +76` = 1, then it invokes
  the delegate list at +80). f_100328 is registered in T3869.v34 (`f_213ff5`, 0x214175..0x214185) with
  `native _0x06553FFF8EA70F66(delegate, 12)`, next to the binders of the header struct (`_0x4EA87858C27B335A`) and
  the lists (`_0x10440F8E0FE74B32`). So +76 = "the save system has called back"; f_100328 ignores which event.
  The native's x86 path (0x450B390 -> 0x17B6790 -> 0x17B67B0 -> 0x17B6800) is a generic delegate registration;
  what event mask 12 means was NOT decoded (other stores register 3, 4, 7, 11, 15).
- Consequences: the flow starts from the ROOT (= New Game, the prologue) only if the store never got the callback or
  the delivered header has Version == 0 and Id == 0. IsRunning, header +13 / +16, the migration result, other blocks
  and the container header are not read on this path. IsRunning is forced true after a resume.
- A second root path exists: `f_410279` (big.asm line 1461922), the MoveNext of state machine T20507 (T20507 vtable
  slot 5 = 0x410279): if not busy { if !+49 runner stop (api.s10); store.s5(false); native _0x22844F89B113115E(0) };
  root context (api.s12); api.s2(ctx); store.s24(ctx). It is a "restart the story from the root" routine of the
  controller. **No starter found**: xrefs.pkl has no call / ldftn of 0x410279, no other listing names it, and
  T20507 is referenced only by the awaiter inside f_410279 itself (`grep T20507 big.asm`). Its trigger is unknown.
- The only other callers of the controller's Start/Stop slots are the step T18447.v8 f_3a7d55 (config byte -> StartFlow
  or StopFlow), already known from jumpcall.md.

## 3. Other blocks and the header on load (code + data)

- Stat 702d5a0c (last completed mission): in big.asm / flow.asm / story000.asm / 0e8e47d1 / b63fe7d7 / c3607fd5
  (the other ~739 programs not searched) it occurs 4 times: the setter 0e8e47d1 f_10aa55 (known) and three readers in
  flow.asm (`f_243098` 0x2431d2, `f_27cdb9` 0x27ce60, `f_291f33` 0x29202f) that each build {702d5a0c, 0, scope =
  obj+16}, check `_0x964673CA0A45364F(scope)` and STAT_ID_IS_VALID, and return (STAT_ID_GET_INT == wanted id): an
  equality test, nothing that restarts anything.
- No script native with SAVE / LOAD / NEW_GAME / RESTART / CHECKPOINT / REPLAY / RESPAWN in its name that could reset
  the story occurs in those six listings (only savegame queue / status, load-scene, collision, conversation).
- Header +0x154 (word {b0, idx 10 bits, pA 7 bits, pB 7 bits}, exe.md 4): the runtime copy [0x78CCD80] is read only
  by the save-header writers f_289a590 / f_289b800 / f_28b8330 (rip-relative scan of the whole .text for 0x78CCD80,
  0x78CB7FC, 0x78B49E0; `riprefs_hdr.pkl`). The header reader 0x28D0450 has exactly two callers (rel32 scan):
  0x28D2330 and 0x28D3410, the storage enumerators. 0x28D3410 accepts a container only if blob 1 (0x128 bytes) has
  u32 +0 == 6, +4 == data size (<= limit), +8 == hash of the data (0x4DD1900), +0xC == header hash (0x28D1930), data
  size >= 0x171; then it parses the header and copies it into the slot table (rbp+0x650); state 7, else 1. No reader
  of the copied header's +0x154 on the load path was found; 352 generic `mov r32, [reg+0x154]` exist in the exe
  (`read154.txt`), not attributed. So, as far as checked, +0x154 / +0x158 are slot-list metadata.
  Supporting data (inference): the Forward test had +0x158 = 6.93 but +0x154 pA = 4, and the load menu showed 3%
  (memory note 2026-12-01); 4 / 1.27 = 3.15. Lab Fees: pA 13 -> 10%, +0x158 9.9. So the menu % most likely comes from
  pA of +0x154, and t2's "later point briefly" is most simply the load screen / menu showing idx 2 (int_chase).
- savecore.buildContainer writes every field 0x28D3410 checks; t5 and the edited `gfed` prove such containers load.

## 4. Player side

- Position and character are saved twice: PlayerPed `e528fe31` {#0c928991 position, #4e97df33 ped model,
  #0834e1d0 heading?} and ScriptInitialSpawn `ec2a7ce9`.#dee94c27 {#2118c848 position, #72f469e2 model, #98775f68 game
  time (unix), #ebeb1c7f real time}. In game-written saves the two agree (lf, pro, s1337; t5 within 0.3 m).
  Which one places the player on load was NOT determined. Prologue model d058819f, chapter 1 / Lab Fees 072b3ff4.
- No mission-checkpoint logic that compares the story state with the world state was found on the flow side: the
  runner restarts every saved in-progress content node (runner.md section 14); content nodes read no restore info.

## 5. Why the transplants fell back - what the code allows

With ScriptFlow = gf's (Version 4099, Id 5b5eeffe, 223 valid ids) the load code above resumes gf's state; it cannot
produce the prologue. So for t1..t3 the observed prologue means one of:

| # | hypothesis | for | against |
|---|---|---|---|
| H1 | the store got no data from that container: the game started a New Game or loaded/used another container (+76 never set -> root) | the only root condition in the load code; "no save visible -> NEW GAME" is known behaviour; all t1..t4 carry the prologue's real-time stamp, the oldest of all saves | t2's header was evidently shown (load screen) |
| H2 | the container loaded, the gf flow resumed, then something reset the story (e.g. f_410279, starter unknown) triggered by one of the prologue-origin parts common to t1..t3: Stats_2 (last mission int_cred, 0.99/2.97 %), Inventory_2, Vehicles, ScriptVehicleTracking, header time | "reached the later point briefly then fell back" (t2, t3) | no trigger found; the stat 702d5a0c readers are plain tests |
| H3 | t1 was resumed as-is but looked like the prologue because 76 blocks (PlayerPed, world, clock) were the prologue's | explains t1 alone | does not explain t3 |

One-load test that separates them (lead, with permission): copy t3 to a free slot (`test-slots` is read-only),
load it with ViceHook, run `flow active` at once and again after the fall-back:
- New-Game set (contains 5C26B547, 51B24FAF, ... , 13 ids) -> root start -> H1;
- 13 ids with 92396B93 and without 5C26B547 -> the prologue save's own state -> another container was loaded (H1 variant);
- 223 gf ids first, then root ids -> H2 (then load t4: if it stays, Stats_2 is the trigger; else Inventory/Vehicles).

## 6. For the candidate-save builder

Build from the Lab Fees container itself (all non-story blocks, header time, PlayerPed / InitialSpawn, Inventory,
Stats_2 stay consistent with each other). Then, with evidence:

| field | needed? | evidence |
|---|---|---|
| ScriptFlow header Version / Id = 4099 / 5b5eeffe | REQUIRED non-zero (0/0 = root start); equal avoids the migrator | f_76f8a3 0x76fa7c..0x76faa1, f_11c876 |
| in-progress / finished ids | must be graph ids (else silently dropped); counts and masks as the model says | runner.md 14, f_ffa04 |
| IsRunning | not needed (forced true on resume) | 0x76fda3 |
| container: blob 1 {6, size, data hash, header hash}, signature | REQUIRED; savecore.buildContainer does it | 0x28D3410; t5 / gfed loaded |
| header +0x154 / +0x158 | display (slot list, load menu %), as far as checked; set +0x158 = story stat and pA = p(+0x158) for a correct menu; idx not computable | section 3 |
| header +0x152 / +0x15c / slot name | harmless when mismatched | t5 loaded with 1 / 15 in SARC0005 |
| header +0x20 time | unknown effect; keep the source save's or newer (if the game picks the newest save, an old stamp loses) | inference, untested |
| ScriptGameCompletion, Stats_2 702d5a0c / d3526971, Discovery, ContentTags | not read by the flow load; consistency for menus and later scripts (passwriter.md, ch2entry.md) | section 3; forward test kept them |
| PlayerPed vs ScriptInitialSpawn | keep them equal (both from the source save) | game saves always agree |

Check a built candidate: `python research/pso/loadpath_check.py <container dir> <dump.json> SP/a47.json`
(exit 1 if the flow would start at the root).

## 7. Open
- Event mask 12 of `_0x06553FFF8EA70F66` and when the save system fires it (load only, or also new game).
- Who starts the root-reset f_410279 (T20507).
- Whether anything reads the header table's +0x154 at load (352 unattributed reads).
- Outcome of t4; which of PlayerPed / ScriptInitialSpawn places the player; how the game chooses which save to load at
  boot (by header time, container version or file time).

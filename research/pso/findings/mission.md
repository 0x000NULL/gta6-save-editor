# mission: the life cycle of a mission as content (offer, marker, result, what a pass writes)

Status 2026-12-03: sections 0-2 stand. Section 3's ways to a pass were replaced by the content node's result handler
f_14823C ('flow pass', resultcall.md), used live on 2026-12-02. Section 8's first item is answered for the completion
record and stat 702d5a0c (ch2entry.md 2, passwriter.md); the real-pass writer of Discovery 0x80 is still open. The
offer file under SP/rpf-story000 was not copied to H:/GTA6/research-scratch (only three story000.rpf assets were):
extract it again with vicerpf.

Study `mission`, 2026-12-02, offline only (no game, no emulator). Resumed from an unfinished attempt of
2026-12-01 (tools `mission_*.py`, scratch `SP/wf1/mission/`). Everything below was re-checked in this run unless it
says otherwise. `SP` = the scratch folder, `R` = `REPO/research/pso`.

Caution about the earlier attempt: its `missions_table.txt` and `mission_content.py` used a GUID column
(`cols_mapdata.json`) that does NOT agree with the correct dump (`SP/wf1/branch/props.json`, lead L5). Example:
it tied Lab Fees to node A038AC1D; the correct dump and the save both say AA6777D0. Do not use those two outputs
for GUID -> node; use `SP/wf1/branch/guidinfo.json` (branch) instead. `mission_ext.py`, `mission_descr.py` and the
new tools below do not depend on that column.

## 0. Summary

1. Offer labels come from DATA, not from scripts: `story000.rpf/595bff1ff5668f53.rpf/87b4d574e51be485.zmt`, root
   member `Tasks` = map content-name-hash -> {Category, default state, `States` map}. The default state holds the
   offer text pair {title, description}; for missions the title is joaat(mission id + "_pm"). The one entry in
   `States` holds the mission title and the in-mission description. 595 entries, 271 with a `States` entry.
2. In the Lab Fees save, of the 79 active nodes that carry a content GUID, exactly two have a `Tasks` entry:
   3A0F4AB6 (contactmission c8513199 Pipework) -> "Collect Mandy's Rent" (bc09a269) and BE16EF50 (contactmission
   5ae70594 com_kbos_colat, Unwanted Attention) -> "Go See Cal" (173f4bae). Flowtask 6D00A899 (d59833e0) has no entry.
   That is exactly what the map showed.
3. Mission end: every mission script ends through the framework routine `b63fe7d7:f_20055(this, close, code, reason)`
   (234 call sites in 142 programs). It boxes `08d17348:T10152 {code, a, b}` and sends it through the mission's
   sink `+120` (worldevents `T40.s8` -> `bab1b2fb:T536.v12` = invoke a delegate). The flow content node
   (`17ca1d94:T4883`, `f_14823c`) turns code 0..4 into result 1..5 = completed / option1..option5, switches the content
   off and posts the port with kind 0. Codes used at call sites: literal 0 at 143 sites, 1 at 38, 2 at 10, 3 at 5, 4 at 4,
   the rest computed. Lab Fees' pass stage sends code = ((this+528) & (1<<26)) != 0.
4. The parent side: the content's script instance (`17ca1d94:T5755`, created by `f_17a886` after native
   `_0x03029916C19AE4B1` starts a script; handle at `+72`) drains its event queue in `f_17ae5e`. For a T10152 it calls
   native `_0xD247C0815238CA93(inst.+56.+64, ev.+8, ev.+4)`, then hands (handle, event) to the subscribers; the content
   dispatcher `T4917` (`f_14a681`) maps handle -> content GUID with `_0xCF9E785D13044A44` and calls each listening
   content node. So a mission result reaches the flow only from a running script instance of that content.
5. com_mech_intr, mtl_check, bil_motel (task item 5): mtl_check and bil_motel DO have content records, under other
   name hashes (two variants each), on 35d4c724 nodes; com_mech_intr is started by an 8ea8f71f node whose content id is
   the script name hash joaat("mechanicintro"). Section 5.
6. NOT found: who appends the completion id to ScriptGameCompletion (candidates in section 3.4), and a single native
   that marks a content as passed without its script running.

## 1. Switching content on, and where the marker's name comes from (task item 1)

### 1.1 What the node does (re-checked in flow.asm)
`17ca1d94:f_14831b` (T4883.v7, flow.asm line 439624): `if (!_0x4EF42D5028285F5F(guid)) _0x7467DC6EF5A16C74(guid, 1)`;
the GUID is passed by value as 16 bytes (`ldfld.n +80,16`, native argc 2 / 3). `f_14823c` (result, line 439552) does
`if (_0x4EF42D5028285F5F(guid)) _0x7467DC6EF5A16C74(guid, 0)` before posting. What the exe does inside
`_0x7467DC6EF5A16C74` was not decoded here (branch: handler -> RVA 0x1D1EA70). The save side (save.md section 7):
Discovery `FlagState` 0x140 = on offer, 0x1C0 = done; `DiscoveryOrder` = contents on offer.

### 1.2 The offer definitions file (new)
- File: `SP/rpf-story000/story000.rpf/595bff1ff5668f53.rpf/87b4d574e51be485.zmt` (694,312 bytes, PSO). Found by a raw
  search of all extracted files for the LE bytes of bc09a269 / 173f4bae / cc009838: apart from the 13 language text
  tables (`data.rpf/*/0691181643bace08.bin`) and chance hits in 100 MB blobs, this is the only file holding all three.
- Decoder: `python -I R/mission_offers.py <zmt> --text SP/alltext.pkl [--json out.json] [name hash ...]`. It reuses
  `psojson.Pso` and adds a fallback template for one map of this file that has no Key/Item template.
- Root members: `Locations` (1,189 entries, same item shape, keyed by place hash), `Tasks` (595), `#02169c86` (84,
  {#de7964cb, #9c03c1e5, list of {ItemId, #abb1b7e6, Type}}), `#c550947d` (0), `#887c0f94` (0).
- `Tasks` item (struct 3d75ddf9, 64 bytes): `Category` (enum, value 1 for the missions looked at), `#467f9135`,
  `#4b9a339e` = default state (struct 742dbf88: `#f097b2e5` u32, `#def416fb` u64, `#580b6596` = text struct
  4e8f56a5 {`#e445dda4` title key, `#1762fd81` description key, `#5a2e6f09` u64}), `States` (map enum -> same
  struct), `#a116b594` {`#0e09bdc1`}. The enum value names were not decoded (psojson prints `?60`).
- The exe has these member hashes as parser metadata: 4b9a339e, e445dda4, 1762fd81, f097b2e5, 580b6596, def416fb,
  742dbf88, 3d75ddf9 all occur between file offsets 0x69a1131 and 0x69a1790 of `game_scarlett_master.exe`. So the
  exe parses this file. Which code reads it at run time was not traced.

| content (name) | default = offer | States[...] |
|---|---|---|
| 2d7d2164 Lab Fees | cc009838 "Collect Brian's Rent" / ba784ebd "Visit The Boutique to collect for Brian." | 2d7d2164 "Lab Fees" / e99c1fee |
| 5ae70594 Unwanted Attention | 173f4bae "Go See Cal" / 06e8c64a "Brian wants something taken care of. Meet up with Cal ..." | 5ae70594 / ec632eb7 "Work with Cal to recover a car from a police impound lot for Brian." |
| c8513199 Pipework | bc09a269 "Collect Mandy's Rent" / 242621ca "Another one of Brian's tenants owes him rent. ..." | c8513199 "Pipework" |
| 2f494854 Feng Shui | "Meet Cal" / "Cal wants to hang out. He's waiting at your place." | "Feng Shui" |
| 03da4607 Gone Fishing | "Gone Fishing" / "Donnie took Brian's plane. ..." | "Gone Fishing" |
| 5cb7db5c (Gear Up flowtask) | "Pick Up Another Gun" / "Working for Brian will require some gear ..." | "Gear Up" |
| d244cb70 Just a Scratch | "Fix Your Car" / "The Ganado has seen better days. ..." | (none) |
| 6b92d0ba Moses | dc8a55b6 "Take a Vehicle to Moses" | "Moses" |
| ea21629b, 030b538d (Play Nurse) | b1c98c12 "Check on Jason" = joaat("mtl_check_pm") | a3e62b5f "Play Nurse" |
| 23bf8778, e0f59574 (Checking Out) | af31cc68 "Move to Vice City" = joaat("bil_motel_pm") | 0a2f20f8 "Checking Out" |
| d59833e0 (flowtask on 6D00A899) | no entry | |

joaat checks (python, plain joaat): com_kbos_colat_pm = 173f4bae, com_kbos_neighb_pm = bc09a269, mtl_check_pm =
b1c98c12, bil_motel_pm = af31cc68, com_mech_intr_pm = dc8a55b6. The "_pm" naming (scripts.md section 4) is the
writers' convention; the game reads the key from this file, so no run-time string building is needed (which is why
the scripts study found no `_pm` key in any program, and the exe has no "_pm" / "%s_pm" string: checked).

### 1.3 The Lab Fees save: which label is which
`SP/lf-live.txt` (239 active ids) joined with `SP/wf1/branch/guidinfo.json` (node -> content name, kind) and the
`Tasks` map: 79 active nodes carry a content GUID (secrets, discoverables, puzzles, interactive events, three
activities, one flowtask, two contactmissions). Exactly two have a `Tasks` entry:
- 3A0F4AB6 (35d4c724, contactmission c8513199 Pipework) -> "Collect Mandy's Rent".
- BE16EF50 (35d4c724, contactmission 5ae70594 Unwanted Attention) -> "Go See Cal".
6D00A899 (flowtask d59833e0) and CD0030F3 (8ea8f71f, content id 12cc1ab7) have no entry. So the two labels attach to
the content records of the two waiting contactmissions, through the `Tasks` map of the offer file; not to an
8ea8f71f / ce3f7634 node and not to a phone reminder.

### 1.4 Marker position (lead, partly checked)
The content .zdatb has, besides the 24-byte {GUID, name, kind} records, a second kind of 24-byte record
{u32 name hash, i32, vec3 f32, u32 flags like 0x00060606}: e.g. 6b92d0ba at 0x39ec8 (i32 5, x -6438.1, y 3280.1,
z 4.57), a3e62b5f at 0x5bd08 and 0x5bd20, 0a2f20f8 at 0x3d2b8 / 0x3d2d0, 3c9b93b4 at 0x3a0d8 (i32 -1). Keyed by
joaat(mission id), with world-scale coordinates: very likely trigger / blip positions. Not decoded further; GUESS.

### 1.5 Who launches the script of a content
- `17ca1d94:T1063.v11` (f_1d4110, implements `T2747.s1`): looks the key up in its `+48` dictionary, refuses a zero GUID,
  asks native `_0x21B255C247FD2A6A(guid, &out)`, then calls `f_17a886(this+72, guid, entry.+0, arg4, arg5)`.
- `f_17a886` starts the script with native `_0x03029916C19AE4B1` (6 cells -> status, out handle) and builds the instance
  object `T5755` (handle at +72, owner at +80, +88 / +96 / +104 subscriber lists).
- `T2747.s1` has 12 call sites: 17ca1d94 f_b3940 (shared by T930 / T2090 / T2824 / T5255 .v6), f_b3caf (T2825.v7),
  f_e1106 (T3423.v6), f_153d6b; 0e8e47d1 f_27546, f_152b8f, f_193e64, f_2837a9 (T3440.v21), f_29d172, f_311cf5,
  f_372cff, f_3920d9. Which of them launches mission intro / main scripts was NOT established.

## 2. Mission end -> content result (task item 2)

### 2.1 Mission side (b63fe7d7, the mission framework; listing `SP/wf1/mission/pb63fe7d7.asm` lines 39972-40330)
- `f_20055(this, close, code, reason)`:
  - if `(this+232 shared:T15606).s0()`: event = `T10152 {code, (+240 T163).s4(), (+240).s5()}`, else `{code, 0, 1}`;
    sent with `(this+120 bab1b2fb:T40).s8(box)`.
  - then `(+240).s6()`, `(+128 shared:T2422).s31()`, natives `_0xAF10CDDE830690ED(i)` -> `_0x9A57564FCCB72942(i)` for
    i = 0, 1; `(+208 T5353).s2(.., GET_PLAYER_INDEX())`; `(+136 T7707).s11()`; `_0x4B9F42360C260690(0)`; three
    subscriptions through `shared:T13364.s1` (hashes c57cc72d, 7fda4c5a, d0bd8ebc); if `this+0 & 0x240`:
    `(+224 c3607fd5:T381).s16(T151.s16(), 0-GUID)`; always `T381.s17(T151.s16(), flag, 0-GUID, 1)` and `T381.s4()`;
    `shared:f_666614({+448, reason})`; `T151.s44()`; if close: `(+120).s13()`.
  - `T381` is implemented by `c3607fd5:T3` (s17 -> `T1071.s2`, gamemodes.story000 `T6258.v8` f_432c76) and `T677`.
    f_432c76 reached with depth 3: no completion-looking native (player / ped / timer natives only).
- `f_20408(this, a1, a2, code, reason, a5, a6)` = the pass helper: `T151.s12()`, `T151.s20(0,0,0,0)`, if !a2 send
  `T16261 {4}` on +120, if a6 `f_b724(this, a5)`, then `f_20055(this, a1, code, reason)`.
- `f_20486(this, flag)`: `f_20055(this, 0|1, 0, fd05b310)` (+ a T9920 {500} event and a 550 ms timer when flag);
  one caller (program 88a997d7).
- Lab Fees (`keysbossshoprent` c287757f) pass stage `T18.v7` f_953: on the second tick
  `code = (this+528 & 1<<26) == 1<<26`, `T151.s12()`, `T151.s20(0,0,0,0)`, `+120.s8(T16261 {4})`, `f_b724(this, x)`,
  `f_20055(this, 1, code, fd05b310)`. Re-check: `cd SP/re-vm; python vmdis.py 4b964e7cc9e02659 0x953`.
- All call sites: `python R/mission_endcalls.py SP > SP/wf1/mission/endcalls.txt` (234 sites of f_20055 in 142
  programs, 29 of f_20408). Literal codes: 0 x143, 1 x38, 2 x10, 3 x5, 4 x4; computed elsewhere. Programs with
  several literal codes (alternative endings): e.g. 220b60aa {0,1,2}, 3dbf3026 {0,1,2,4}, 73e0c081 {0..4},
  9a376125 (`motelmontage`, Breakfast Run) {0,1,2}, c61e6c4e {0..3}. What each code means per mission was not decoded.
- Mission FAIL: not traced. No evidence that a failed mission sends T10152 at all (fail -> retry screen is a guess).

### 2.2 Parent side (17ca1d94)
- `f_17b1c7` (`T5590.v6`) drains a ring buffer of (instance, event) pairs and calls `f_17ae5e(this, inst, event)`.
- `f_17ae5e` (flow.asm line 507209): skips unless native `_0x7C9005E835A5EA6D(inst.+72)`; hands the event to `+88` and
  every `+96` subscriber (`T4094.s8`) and to `+104` (`T14620.s1(handle, event)`); for T10152 / T24284 builds a flag
  with `b6cb0ceb:f_128308(1 / 0)`; if `inst.+56` and `f_2a119c(_0xD5EB6B16E95E5493(handle))`: for T10152 native
  `_0xD247C0815238CA93(inst.+56.+64, ev.+8, ev.+4)`, otherwise `_0xD247C0815238CA93(inst.+56.+64, 0, 0)`; then
  `08d17348:f_666614({fd05b310 | d7489808})`; then `this+24` delegate (handle, event) and every subscriber of the
  event type (`_0xED16F67F17EC96DA`, `T4633.s27`) through `this+80` (handle, event).
- `T4917` f_14a681 (`SP/wf1/branch/t4917_v7.asm`): GUID = `_0xCF9E785D13044A44(handle)`, listeners of that GUID
  (`T4866.s27`), `T19260.s0(listener, ...)` for each.
- `T4883` f_14823c (flow.asm line 439552): ignore if a result is stored (+112); release the 833d9a19 request
  (`_0x95B2FC8B4221753B`); content off; `switch(code) 0..4 -> result 1..5`, other codes keep the stored value (0);
  `f_1478e4` adds tokens (`_0xDB9375109C264048`) and posts the port with kind 0 (branch table:
  35d4c724 result 1 = completed; 5ccd7730 / 16a2ba4b / 3a48571f / b5dacfe6 result n = option n).
- The link between the mission's `+120` sink and the T5590 queue (i.e. that the delegate behind T536 enqueues there)
  was NOT traced; branch reports the same chain from the content manager side (0e8e47d1 f_2273f9).

### 2.3 What is written at that moment, and by whom
| writer | what | evidence |
|---|---|---|
| mission script (f_20055) | T10152 to its sink; T163.s6; T2422.s31; natives AF10CDDE / 9A57564F for 0 and 1; T5353.s2; T7707.s11; 4B9F4236(0); T381.s16 / s17 / s4 with T151.s16(); f_666614(reason) | 2.1 |
| parent instance (f_17ae5e) | native `_0xD247C0815238CA93(x, ev.+8, ev.+4)`; f_666614 | 2.2 |
| flow node (T4883) | content off; result tokens 6b2d33c9 (any) and the per-result token; port post kind 0 | 2.2, branch.md 3 |
| runner | list A / list B of the port (structure.md) | |
| ScriptGameCompletion, stats, Discovery 0x80 | NOT FOUND. save.md: written on a real pass, not on a forced post of the same node, so the writer sits in the mission / instance path above (or in what it triggers). Best candidate to open next: the x86 of `_0xD247C0815238CA93` (handler RVA 0x4464A80, calls 0x447C770). | |

## 3. Smallest legitimate "passed" (task item 3)

What was shown: the flow node only reacts to a T10152 that arrives for a script INSTANCE whose handle maps to the
content GUID. Switching the content on / off (`_0x7467DC6EF5A16C74`) posts nothing. So, in order of size:
1. Let the content's script run (accept the offer: the intro / main script is started for the GUID through T1063 ->
   `_0x03029916C19AE4B1`), then make the mission framework end it with code 0: i.e. run
   `b63fe7d7:f_20055(mission, 1, 0, 0xfd05b310)` (or the mission's own pass stage) inside that script. This is
   what a real pass does; it also runs the parent's `_0xD247C0815238CA93` and every subscriber.
2. Cheaper but unproven: from the parent, call `_0xD247C0815238CA93(inst.+56.+64, b, a)` with the values of a pass
   ({code 0, a = T163.s4(), b = T163.s5()} or {0, 0, 1}) and post the port. Whether that native writes the
   completion is NOT known.
Worked example, Unwanted Attention (com_kbos_colat, joaat 5ae70594):
- content record: zdatb `2df2f9204443fc32.zdatb` offset 233352 (0x38F88): GUID bytes `f868a5c6352bd911b4b6af958981ccdf`
  (file order), name 5ae70594, kind 98eb7fe1 (contactmission).
- node BE16EF50 (35d4c724) is active in the Lab Fees save; result code 0 -> port `completed` -> list A
  D55E735E, 3D7D67F2, 1D3D679D, 3504C7E5, 71564050, 492FA6C0, 4FE665EC, 6154332B; list B empty.
- scripts: `keysbosscarcollateral` (4d27c0b1, main) and `keysbosscarcollateralintro` (96ac78cc); joaat checked.
- the end call to make in the main script: `f_20055(this, 1, 0, fd05b310)`; no single native that does the same
  without the script was found.

## 4. Other node types (task item 4)

Classes from branch.md table A, ports from a47 (count of nodes with a non-empty port), behaviour from the listed
sources. Only 8ea8f71f was read in code (scripts.md section 5, re-read in this run: `T974.v13` f_39573a); the rest are
class + port facts and stay UNDECODED here.

- 8ea8f71f (498; completed 287, activated 142, unlocked 97, fail 42): data 17ca1d94:T3449 {bool 98bab591, bool
  e64e0807, i32 1abb5826}, behaviour 0e8e47d1:T974. The bridge to the script content manager (gamemodes.story000
  T6287): 1abb5826 is a content id registered by story000 (f_26660b, with a factory); completed when the entry is
  done (T6287.v9), fail when v10. com_mech_intr (Moses) is launched through one of them (section 5).
- 5b5fb344 (79; pass 34, fail 5): behaviour 17ca1d94:T4607, a tracked-item (phone list) producer (content.md 7).
- 72d5b19e (52; completed 36): T4987, stateful, waits on a subscription (structure.md).
- 2f5a98ef (188; continue 172): T958 (stateful base T4163). 9D546259 (2f5a98ef) activates Pipework's node 3A0F4AB6.
- 3ebc1e63 (143; continue 100): T3081 (stateful base T1232).
- dd9259e4 (37; continue 25): 08d17348:T26626, instant (own Execute f_39f529).
- 835d31c9 (217; continue 215): T2465, instant (Execute f_2aba8).
- 17ccc125 (340; continue 271): T2507, instant (Execute f_1f2776).

## 5. com_mech_intr, mtl_check, bil_motel (task item 5)

- mtl_check "Play Nurse": two storymission records named ea21629b (node 898411BC) and 030b538d (node 8C9868E8), both
  35d4c724. Message node C552E3FC (cb534cdb) `received` activates 898411BC (list A) and terminates 8C9868E8 (list B);
  99EC861A (2f5a98ef) `continue` activates 8C9868E8. Offer "Check on Jason" (b1c98c12 = joaat("mtl_check_pm")).
- bil_motel "Checking Out": storymission records 23bf8778 (node 54204C4D) and e0f59574 (node CFF805D4), both
  35d4c724; 54204C4D `completed` terminates CFF805D4; both lead to B9B1AA7E. Offer "Move to Vice City"
  (af31cc68 = joaat("bil_motel_pm")).
- com_mech_intr "Moses": record at zdatb 0x39048 (GUID `44c4152e16a9d911a77f4ba101c21041`, contactmission), and no
  node holds that GUID (searched the whole correct props dump). Node 79017EDE (8ea8f71f, input 0B4CDB30 1868b8dd
  `continue`) has 1abb5826 = a6ba36fb = joaat("mechanicintro") = the mission's script program. So Moses is started
  by the script content manager entry of 8ea8f71f node 79017EDE, not by a GUID content node. Offer record exists
  (6b92d0ba -> "Take a Vehicle to Moses").
- Why lead L3 missed the first two: their content names are not joaat(mission id). The completion id is still
  joaat(mission id) (the mission script's descriptor holds it; scripts.md section 3).

## 6. Tools and outputs

- `R/mission_offers.py` (new): offer definitions (`Tasks`) with texts. Output JSON: `SP/wf1/mission/offers.json`.
- `R/mission_endcalls.py` (new): every call of `b63fe7d7:f_20055` / `f_20408` with the argument instructions.
  Output: `SP/wf1/mission/endcalls.txt`.
- `R/mission_ext.py`: joaat length extension (self-check: run without arguments).
- `R/mission_descr.py`: mission script descriptors (program -> mission id hash).
- `R/mission_behav.py`: node type -> behaviour classes / natives / ports (slow: scans all programs).
- `R/mission_content.py`, `R/mission_saves.py`, `R/missionmap.json`: built on the WRONG GUID column (see top). Keep
  for the save comparison logic only.
- Scratch: `SP/wf1/mission/asm/` (listings of the two Lab Fees follow-up intro scripts), `pb63fe7d7.asm`.

## 7. Dead ends
- "_pm" / "%s_pm" / "_desc" are not strings in the exe (searched) and not plain strings in the script programs
  (program data is encoded; a raw search finds nothing useful).
- psojson.py cannot decode `87b4d574e51be485.zmt` unaided (map `#c550947d` has no Key/Item template).
- The State enum values of `Tasks` (`?60`) were not read from raw bytes (one attempt failed on the swiss-map layout).

## 8. Open
- Writer of ScriptGameCompletion / Discovery 0x80 / the five story stats on a pass (start: `_0xD247C0815238CA93` x86).
- Which `T2747.s1` caller launches mission intros, and how the content's offer (Discovery 0x140) becomes a blip.
- Meaning of codes 1..4 per mission; whether failure sends any T10152.
- The link from the mission's `+120` sink to the parent's queue.

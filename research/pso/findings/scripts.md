# scripts: script programs vs the story flow (2026-12-01, finished 2026-12-02, offline)

Status 2026-12-03: stands. Of the open points, where ScriptGameCompletion gets its entries was found later (17ca1d94
T1067 -> T5558, ch2entry.md 2, passwriter.md); who calls the jump is still open. The scratch folder venv named under
'Tools' (SP/venv) was not copied to H:/GTA6/research-scratch: the numpy tools need a new venv with numpy.

Scope: the 745 v111 programs of `story000_script.rpf/6f50e302767e8a04.rpf` (= `levels/americas/script/script_story000_master`),
plus raw sweeps of the other script-archive files (2,309 + 13 + 1,012 `.zmt`, the `.zdatb`, the two files of
`script.rpf/1226fe4ecee1c07e.rpf`). Everything below was checked with the tools named; "NOT CHECKED" / "UNKNOWN" mark the rest.

## Tools (all `python -I`, use the scratch folder venv: `SP/venv/Scripts/python.exe -I <tool>`; numpy lives there)
| tool | does |
|---|---|
| `scripts_sweep.py` | sweep (1.5 min): every 4-byte window of every decoded operand + every u32 outside code (4 alignments) + strings -> `SP/wf1/scripts/consthits.json`, `consts.npz` (all 1,675,720 push.i32/f32 immediates). Decoy targets (scrambled copies) measure false positives |
| `scripts_tables.py` | `prognames.json`, `summary.tsv` (program -> hits per kind), `missions.tsv/json` (script <-> mission id), `contentids.tsv` |
| `scripts_dis.py <prog> [--func OFF] [--out F]` | annotated disassembly (mission ids + titles, ports, registry text, node ids, content ids, program names) |
| `scripts_suffix.py <hash|s:name> <targets> [maxlen]` | joaat suffix search (works without knowing the base string) |
| `scripts_rawfind.py <hex,..> <dir..>` | raw little-endian u32 search in every file under folders (mmap) |
| `scripts_xr.py <mod> <type>` / `scripts_impl.py <mod> <type> [n]` / `scripts_tinfo.py <prog> T<n>` | xref census of a type's slots / interface implementers / type record (wrappers so `-I` works with SP/re-vm) |
| `scripts_endcalls.py` | every call of the mission end routine b63fe7d7:f_20055 and every box of T10152, with the argument pushes -> `SP/wf1/scripts/endcalls.txt` |
| `scripts_natwin.py`, `scripts_ctx.py`, `scripts_layouts.py` | natives called right after a mission-id immediate / idiom census / which scriptlayout holds which ids |

Bulky outputs: `SP/wf1/scripts/` (`*.asm` listings of keysbossshoprent, keysbossshoprentintro, b63fe7d7, 0e8e47d1, 5b5eeffe,
c3607fd5, 17ca1d94, native; `natwin.json`, `layouts.json`, `hashnames.json`, `contentid_hits.json`).

## 1. Sweep result
32,469,691 instructions, 0 undecodable. Constants only occur in push.i32 (op 46), push16 (op 50, 4 dwords), select.i32 (op 235),
push.i64 (op 48); the only other opcodes with hits are call targets (op 133, 16 hits) and a 3-float push (op 489, 2 hits) = coincidences.

| kind (targets) | code hits | programs | distinct values | decoy code hits |
|---|---|---|---|---|
| node ids (13,339) | 26 | 3 | 18 | 5 (op 46) + 2 |
| content ids = values of node property 1abb5826 (477) | 3,159 | 86 | 473 | 0 |
| registry keys (7,498) | 4,914 | 184 | 3,477 | 4 |
| completion / place ids `#a3a8a292` (421) | 2,534 | 223 | 277 | 0 |
| mission ids joaat(id) (169 known strings) | 1,098 | 248 | 141 | 0 |
| property hashes (248) | 1,901 | 206 | 247 | 0 |
| port hashes (13) | 655 | 60 | 13 | 0 |
| registry entry types (182) | 78 | 10 | 39 | 0 |
| node type hashes u64 (164) | 7 | 1 (shared) | 7 | - |
| joaat(id+"_desc"), the two offer keys, column-store type hashes | 0 | 0 | 0 | 0 |

257 of 745 programs have no hit at all. Top holders (code immediates): gamemodes.story000 0e8e47d1 (reg 2541, prop 368, comp 254,
mission 237, contentid 127, node 4), story000 5b5eeffe (contentid 1131, comp 399, reg 145, node 21), gamemodes 17ca1d94 (prop 555,
port 304), shared 08d17348 (prop 245, comp 180, port 108, regtype 56). Full table: `SP/wf1/scripts/summary.tsv`.
Data sections: mission ids sit raw in `native` 48391b87 (122 words) and gamemodes.story000 (108); strings: no mission id string
exists in any program (ASCII or UTF-16).

Other files of the script archives (4-aligned words, decoys in brackets): `scriptdatb_final` .zdatb: 716 program-name hashes
(4,651 words), 134 mission ids, 152 completion ids, 45 registry keys, 16 content ids, 0 node ids, 0 ports [0 decoys] - e.g. at
0x39e80 `{2d7d2164, 7, -2950.0, -6374.4, 3.63, 00 06 06 06}` = Lab Fees with coordinates. `scriptdata_story000_final` (2,309 .zmt):
487 are `scriptlayout/<script name>`; content ids in 50 files, no real node ids (71 hits vs 58 decoys). `animscript_master`
ed6778b1ca538829 is a 746th program (b407af85, 233,756 instr): no flow / content constant.

## 2. Flow node ids in scripts: only the save-upgrade code and three special cases
- story000 `T20.v4` = f_257eb (21 sites, 14 distinct nodes): a **save migration**. Args: arg2 = in-progress list, arg3 = finished
  list, arg7 = saved version. Helpers in shared: f_24989 / f_1ff580 = binary search in a sorted set (8-byte / 4-byte elements),
  f_601bf2 / f_6899eb = insert if absent. What it does:
  - always: if CA5E874F is in progress -> remove it and add F729F426 `{Id, i16 @+4 = 1, i16 @+6 = 0}`; FC6228EF: removed from in-progress and from finished;
  - version < 4095: (D9181F44 in progress and 01A90CF1 not finished) -> move 01A90CF1 from in-progress to finished; same for B2C0872F if 248C4922 finished;
  - version < 4098: ... add DDE63EAE `{1, 0}` to in-progress (conditions on DDE63EAE / ACFD0B83);
  - version < 4099: finished(0FAA04E6) and not finished(197E03FB) and 7C5F80B6, 7050A4E9 not in progress -> add 2CC76962 `{1, 0}`.
  So the game itself patches a saved flow state by editing the two lists and nothing else.
- gamemodes.story000: 3E30DC56 (type 8ea8f71f) is special-cased in the content-node behaviour (0x39581f, 0x396142); f_2b9a99 maps
  two hashes to nodes 0C4F16B8 / 85C90323 (type a46faa0e).
- ecogroupaquariumprotestintro 0x2a01 = 712373C6: single hit, NOT CHECKED (decoy rate says it may be chance).

## 3. Program names and mission ids
- Program hash (file +0x10) = joaat(script name); file name = MurmurHash3-x64 low 64 of the name. 659 of 745 programs get a name
  from the vicerpf name list (`prognames.json`): shared 08d17348, scriptbase e435bf6c, headerdata b6cb0ceb, native 48391b87,
  worldevents bab1b2fb, gamemodes 17ca1d94, gamemodes.story000 0e8e47d1, shared.story000 c3607fd5, story000 5b5eeffe.
  86 stay unnamed (largest: 9edaab12, 1b8bd131, e47a9882; **b63fe7d7 = the mission framework**, base class T151).
- Script names are descriptive, never the mission id: none of the 169 known ids hashes to a program. Lab Fees = `keysbossshoprent`
  (c287757f, file 4b964e7cc9e02659) + `keysbossshoprentintro` (57d93009).
- Every mission script has an info function storing its own name hash at +4: 5-cell struct (mission classes, 138 programs, 135
  distinct ids): +0 joaat("scriptlayout/<name>"), +4 program, +8 first stage, +16 mission id, +20 audio id (joaat(id+"au")), +28, +32;
  4-cell struct (intro / event scripts, 129 programs): mission id at +12. Table: `missions.tsv`.

| mission id | hash | title | main script | intro script |
|---|---|---|---|---|
| com_kbos_shop | 2d7d2164 | Lab Fees | keysbossshoprent c287757f | keysbossshoprentintro 57d93009 |
| com_kbos_colat | 5ae70594 | Unwanted Attention | keysbosscarcollateral 4d27c0b1 | keysbosscarcollateralintro 96ac78cc |
| com_kbos_neighb | c8513199 | Pipework | keysbossneighborrent 232799fc | keysbossneighborrentintro db774d77 |
| mtl_wake | 3c9b93b4 | What's in the Bag? | motelwakeup 2ac6bea2 | - |
| mtl_ambul | 43449fd5 | Ambulance Chaser | motelambulance 054f6c98 | motelambulanceintro 0c55e763 |
| mtl_drive | 80c53aad | Girls' Trip | moteldrivetotown 3401d520 | moteldrivetotownintro f8e0ba29 |
| com_mech_intr | 6b92d0ba | Moses | mechanicintro a6ba36fb | - |
| mtl_pain | 91e56ead | Slam Dunk | motelgetpainkillers 12a06bc0 | motelgetpainkillersintro 55a12034 |
| mtl_mont | 9b42c930 | Breakfast Run | motelmontage 9a376125 | motelmontageintro b8987e7b |
| mtl_check | a3e62b5f | Play Nurse | motelcheck 0bb76a92 | motelcheckintro a2562f78 |
| ho_par_frint | 2c9251ad | Coffee Break | hangoutpartnerfreeroamintro 0ff67b9b (6-cell info) | - |
| mtl_cont | f7fabd00 | Afternoon Delight | motelstealcontracts cfbacd79 | motelstealcontractsintro cce0bb42 |
| bil_motel | 0a2f20f8 | Checking Out | billionairemotel 0b496285 | billionairemotelintro 4a56cffe |

No program holds another mission script's name hash as an immediate (keysbossshoprentintro: referenced nowhere), so missions are
started from data (the .zdatb has both names and ids), not by a hard-coded launch. HOW a mission offer is started: UNKNOWN.

## 4. Text keys: the two offers
- `joaat(<mission id> + "_pm")` = the offer text ("pre-mission" marker title). Holds for 140 of 550 ids tried.
  bc09a269 "Collect Mandy's Rent" = joaat("com_kbos_neighb_pm") (mission Pipework); 173f4bae "Go See Cal" = joaat("com_kbos_colat_pm")
  (mission Unwanted Attention); Lab Fees' own offer = cc009838 "Collect Brian's Rent".
- Neither key is in any program (immediates, data at any alignment) nor in any of the 4,082 files of both script archives as raw
  bytes, nor in a47 / dada / m52. Where the game composes the key: UNKNOWN (not in scripts).
- Port names found on the way: option3 = 35749c75, option4 = 46dd3f46, option5 = f9c1a50c (all 13 ports are now named).

## 5. Flow <-> scripts bridge: content ids (the 8ea8f71f family; the GUID family is section 8)
NOTE (2026-12-02): there are TWO bridges. This section is the 8ea8f71f family (i32 content id in 1abb5826, content
manager gamemodes.story000 T6287). Story / contact missions themselves sit on the GUID family (types 35d4c724, 5ccd7730,
16a2ba4b, ...; lead L2, findings/branch.md section 3); how a mission script reports into that family is section 8.
- Node type 8ea8f71f7cf3a042 (498 nodes; data class gamemodes T3449, loader f_e2de3: bool 98bab591, bool e64e0807, i32 1abb5826)
  carries a **content id** in 1abb5826 (477 distinct). 13 of them equal a program name hash (mechanicintro a6ba36fb, motelrecoverrent...),
  115 equal a registry `#a3a8a292` value, none equals a known mission id.
- story000 holds 472 of the 477 as immediates: f_1de82 and neighbours register each content id with
  `gamemodes.story000:f_26660b(registry, Hash(contentId), Hash, x, flags, factory delegate)` (350 call sites). 86 programs hold content ids.
- The content manager is gamemodes.story000 `T6287` (implements shared interfaces T20955 at vtable 4 and T22458 at vtable 18,
  47 slots). Entry lookup `T2236.s27(contentId, &entry)`; entry +36 = u16 flags, +24 = live instance (state byte +148).
  `T6287.v9` (f_1b8a2e): true when flags & 1 (else asks the instance); `T6287.v10` (f_1b8b1c): (flags & 2) == 2.
- The node behaviour is gamemodes.story000 `T974` (base gamemodes T3286 = typed behaviour for T3449). v13 = f_39573a (activation):
  `T6287.v9(node content id)` true -> returns PostEvent T15867 {node, port completed 362e5b2f, kind 0}; else `v10` true (plus a
  condition) -> PostEvent {node, fail 894a7a12}; else it waits (f_41162).
- Who can post at all: T15867 is constructed in gamemodes (263 sites), gamemodes.story000 (19), shared (16) and nowhere else; only
  defaultgamemode, gamemodes.story000, photomode, storepage, story000 import gamemodes; only story000 imports gamemodes.story000.
  **Mission scripts never post into the flow.** They talk to the content manager through T22458 (s9 262 sites, s15 369, s8 122,
  s14 134, s5 78 ... over ~40 programs).
- Saved content state: save block **86572177** (`$0x24d043f2/$0x86572177/$0x45a134ec`): `$0xaf556d70` = [{Id = content id,
  `$0xa7840733` stamp, `$0x4b621302`, `$0x53261866` state}], `$0x94a3467d` = [{Id, `$0xbf79dde4`}], `$0xf0bdb803` = [{Id 829a9fec, 11, 0, 0}].
  Checked on 4 saves (Gone Fishing, Gear Up, Just a Scratch, Lab Fees): every in-progress node of type 8ea8f71f has exactly one
  entry keyed by its content id (26 cases: state 2 x25, state 1 x1), no such node lacks one; 8a0c2578 (node A48E92B4) went from
  state 2 to state 0 with a frozen stamp (3945) when its node left the in-progress list (it is in neither list afterwards);
  0d7b4e73 (no node) is state 0, stamp 3939. Live entries all carry the save's stamp (2851, 4729).
  Meaning of states 0/1/2 beyond this correlation: GUESS (2 = open, 1 = started, 0 = closed).

## 6. Lab Fees (`keysbossshoprent`): what the script does
- Class T41 (base b63fe7d7:T151). Stages by name hash (f_1584c): 4addd72b, ee1c0c23, 47d51950, 3ed9dc7e, 68d94767, **e1c0e231 "pass"**
  -> classes T57, T48, T54, T8, T35, T18 (T41.v86 f_f35). In mission scripts the `pass` hash is a stage name, not a flow post
  (every stage enter/exit calls natives _0x75549F1970AC6ACD(stage, flags), _0xD5CD19991353BE92(stage), _0xD061D7EC020433E7(0),
  _0x8AA8F2901B2AADEC(...)).
- Start (T41.v4 f_2d265): `T22458.s5(Hash(X))`, `s8(Hash(0d7b4e73))`, `s40(Hash(0d7b4e73), 1<<10)` on the content manager (+1000).
- f_b1a3 / f_b379 / f_d6xx: `T22458.s15` / `s9` on content id **12cc1ab7** (node CD0030F3, type 8ea8f71f, active in the Lab Fees
  save) to choose a text, then `T3882.s2(.., label, Hash(com_kbos_shop), 2913c629, 4b2eeb83, 14, ..)` (+952).
- Pass (stage T18, v7 f_953, second tick) = inlined b63fe7d7:f_20408: `T151.s12()`; `T151.s20(Hash(0),0,0,0)`;
  `(+120).s8(box shared:T16261{4})`; `b63fe7d7:f_b724(mission, 0)`; **`b63fe7d7:f_20055(mission, 1, bit26 of +528, fd05b310)`**.
- f_20055 (b63fe7d7, the generic end-of-mission routine): `(+232 shared:T15606).s0()`; `(+120).s8(box shared:T10152{arg2, ..})`;
  `(+240 shared.story000:T163).s6()`; `(+128 shared:T2422).s31()`; natives _0xAF10CDDE830690ED(0|1) -> _0x9A57564FCCB72942(0|1);
  `(+208 shared:T5353).s2(.., GET_PLAYER_INDEX())`; `(+136 shared:T7707).s11()`; _0x4B9F42360C260690(0); three event
  subscriptions (c57cc72d, 7fda4c5a, d0bd8ebc) through shared:T13364.s1; `(+224 shared.story000:T381).s16 / s17(T151.s16(), .., 1) / s4`
  (T381 is implemented by shared.story000 T3 -> T1071.s2 = gamemodes.story000 T6258 f_432c76, and by T677 = a message proxy
  sending 53a9388f / 89982ee9); `shared:f_666614(+448, fd05b310, 0)`; `T151.s44()`; if arg1 `(+120).s13()`.
- Cleanup (T41.v9 f_2fc88): `T22458.s4(Hash(0d7b4e73))` = T6287.v22 f_437727: skips when flags & 3, else resets the instance
  state (+148) to 0 and raises instance events 1 (and 8 when the state was 2) through f_43bb84.
- Save after the pass ('(Autosave) Lab Fees'): ScriptGameCompletion has 2d7d2164; block 86572177 has 0d7b4e73 state 0.
- **The result call (checked 2026-12-02).** Stage T18 (`pass`) v7 = f_953 (keysbossshoprent.asm line 891): first tick
  sets +112 = 1; second tick: `ok = (mission+528 & 1<<26) == 1<<26`; `T151.s12()`; `T151.s20(&{0}, 0, 0, 0)`;
  `(+120 worldevents:T40).s8(box shared:T16261{4})`; `b63fe7d7:f_b724(mission, loc2)`;
  **`b63fe7d7:f_20055(mission, 1, ok, 0xfd05b310)`** (site 0xa0d). A second end path f_9a4f (site 0x9ac2) calls
  `f_20055(mission, 1, 0, 0xfd05b310)`.
  f_20055 (b63fe7d7.asm line 39974) puts arg2 into the first field of **`box 08d17348:T10152 {arg2, T163.s4(), T163.s5()}`**
  (or `{arg2, 0, 1}` when +232 T15606.s0() is false) and raises it with `(+120 bab1b2fb:T40).s8(event)` (sites 0x200ae / 0x200f7).
  So the result code of Lab Fees is 0, or 1 when bit 26 of +528 is set. Bit 26 is set in f_2e28..f_2f41 (0x2f13..0x2f3f)
  when native `VI_GET_SCRIPT_ENTITY_BY_NAME(0x6d59c3f2)` gives a ped and `IS_PED_DEAD_OR_DYING` is true, i.e. a named
  script ped died (which ped: not checked).
  With lead L2 (result = code + 1): code 0 -> option1 (bc3baa01), code 1 -> option2 (ce764e76) on Lab Fees' content node
  AA6777D0 (type 5ccd7730). In a47 **both ports lead to the same node, 29F527AD (type d65a6753, a merge)**, so the outcome
  does not change the story path here.
- What else runs at that moment (f_20055 after the event; meaning of the targets NOT decoded): `c3607fd5:T163.s6`,
  `T2422.s31`, natives `_0xAF10CDDE830690ED(0|1)` -> `_0x9A57564FCCB72942(0|1)`, `T5353.s2(.., GET_PLAYER_INDEX())`,
  `T7707.s11`, `_0x4B9F42360C260690(0)`, three event subscriptions (c57cc72d, 7fda4c5a, d0bd8ebc), `c3607fd5:T381.s16 / s17 / s4`,
  `shared:f_666614(+448, 0xfd05b310, 0)`, `T151.s44`, `(+120).s13`; f_b724 calls `_0x75974C32670BA685` (2 args; constants
  0xd0e73696 and -1 are pushed nearby, argument order not checked) and native-program f_1a4b9. No money, stat or completion-list write is visible as a direct native in f_20055 / f_b724 / f_953.
- STILL NOT FOUND: the call that appends {2d7d2164, 1} to ScriptGameCompletion. Its entry schema (members ea0ddfb4, 56a4ee91 of struct
  61b52c47) is in the exe's data at 0x695a2c1 / 0x695a2e9 and in no script file; neither block name hash is a script constant.

## 7. Natives that receive mission / completion ids as immediates
Window heuristic (`scripts_natwin.py`: first native within 12 instructions after the immediate, straight-line code), then read by hand
in story000 f_264f5: `_0x1F246A04BDDA99AE(Hash(com_mech_intr), 10) -> bool`, `_0xF7049FB4CE6EA969(id, 18)`,
`_0xC663AE0D5D968A80(id, 18)`.
| native | handler | sites / programs | shape |
|---|---|---|---|
| _0xC663AE0D5D968A80 | 0x3CCE580 | 44 / 10 (gamemodes.story000 28, story000 5) | (id, n): x86 switches on n 0..6 and calls per-flag setters with false |
| _0xF7049FB4CE6EA969 | 0x3CD8A00 | 39 / 11 | (id, n) |
| _0x4B5929AFD4A6BC22 | 0x3CD75F0 | 25 / 8 | (id, bool) |
| _0x480014E54CD33903 | 0x3CD6C10 | 25 / 6 | (id, bool) |
| _0x1F246A04BDDA99AE | 0x3CD4AC0 | 6 / 3 | (id, n) -> bool |
| _0x33F3AD9A608AC56E | 0x3CD6A60 | 6 / 2 | (id, n) |
| _0x7191C011FD1040FD / _0xB0584804833510A0 / _0x7A6B9C85D0AEC247 | 0x3C1A050 / 0x3C1A920 / 0x3C19F20 | 36 / 29 / 17 sites, mission scripts | (x, y, z) -> bool |
Handlers of C663AE0D, 4B5929AF and 9F423A43 take the same lock (G_aad44e0) as the registry lookup. These are per-id flag
get / set / clear calls (flags 2, 10, 18 seen). That they write ScriptGameCompletion is NOT shown; given the live trace
(the same id returned from an entity and passed to remove-like calls) they look like map-marker state. UNKNOWN.

## 8. Who reports content results (GUID family): the mission framework's end routine
Tool: `scripts_endcalls.py` -> `SP/wf1/scripts/endcalls.txt` (every call of b63fe7d7:f_20055 with the 4 instructions
before it; every box of 08d17348:T10152 with the 6 before it).
- **234 call sites of `b63fe7d7:f_20055` in 135 programs** (the mission scripts on base class b63fe7d7:T151). arg2 (= T10152
  code) when it is a constant: 0 x143, 1 x38, 2 x10, 3 x5, 4 x4; the rest are computed (bools, locals). Max constant 4 =
  result 5 = option5, the largest port family (b5dacfe6), as lead L2 predicts.
- Only **16 sites box T10152 at all**, in 11 programs: f_20055 (2), gamemodes.story000 f_2273f9 (2; the completion delegate
  named in L2), and 12 sites in 9 other programs (partnerconversationvignette, switchscenes, moneykidnapintro, 9edaab12 x4,
  36e7f7bd, 0427ff14, 28810676, 0206057f, c66560e7) that do the same thing outside the framework. Nothing else creates
  the event (newstruct / newobj of T10152: 0 sites). Readers (cast T10152): gamemodes 12 functions incl. T4883.v12
  (content node), f_17ae5e; gamemodes.story000 3.
- **Cross-check against the flow graph (a47 link lists, checked):** the code constants of each chapter-2 / Lab Fees script match
  the ports of its content node (L3 table):

| script | f_20055 codes | content node | type | ports |
|---|---|---|---|---|
| motelwakeup (mtl_wake) | 0 | A03CE927 | 35d4c724 | completed |
| moteldrivetotown (mtl_drive) | 0 | 33EE17F7 | 35d4c724 | completed |
| motelgetpainkillers (mtl_pain) | 0 | 2485051D | 35d4c724 | completed |
| motelambulance (mtl_ambul) | 1, 0, 0 | 4D0DD718 | 5ccd7730 | option1, option2 |
| motelmontage (mtl_mont) | 2, 0, 1 (f_1245b) + 0 | 2C0933CE | 16a2ba4b | option1, option2, option3 |
| keysbossshoprent (com_kbos_shop) | bit26 bool, 0 | AA6777D0 | 5ccd7730 | option1, option2 (both -> 29F527AD) |
| motelstealcontracts (mtl_cont) | computed | AF9FDBBE | 16a2ba4b | option1, option2 |
  Other rows from endcalls.txt: motelcheck 0, mechanicintro 0, billionairemotel 0, keysbossneighborrent 0,
  keysbosscarcollateral 0 (no mtl_check / bil_motel content node exists, L3).
- So: a mission script ends its content with `f_20055(mission, b, code, reason)` -> event T10152{code,..} on its +120 channel;
  the flow node (T4883) maps it to port code+1. Mission scripts never call PostNodeEvent and never name a flow node.
  How the +120 channel is tied to the content instance / GUID: L2 says the T4917 dispatcher maps handle -> GUID with
  `_0xCF9E785D13044A44`; not re-checked here.

## 9. Who calls the built-in flow jump (sweep of all 745 programs; xrefs.pkl = calls, ldftn, callvirt, newobj, box, cast)
Query script: `SP/wf1/scripts/q1.py`, `q2.py` (run from SP/re-vm). Results:
- `callvirt 08d17348:T17986.s8` (the controller method that L8 reaches as T17881.v12): **exactly 2 sites in all programs**:
  gamemodes 17ca1d94 f_1e0b26 @0x1e0c1e and shared 08d17348 f_3abcad @0x3abdbc. Direct calls / ldftn of T17881.v12 body
  0x7bc90e: 0; of f_75b67b: 1 (from 0x7bc90e itself); of f_703f7d: 1 (from f_75b67b). T4540.s11 (-> T3830.v15): 1 site.
  Not covered: ldvirtftn (ops 127/400 are stored raw in xrefs.pkl) and calls from native (x86) code.
- **Specific jump** (by content id): f_1e0b26 is the async body (MoveNext) of `17ca1d94:T4316.v8` (f_262d0d -> f_24c343 ->
  f_1e0b26). It looks up, with `T17986.s10(predicate f_11b3fb)`, a node whose data is T3449 (type 8ea8f71f) with
  `T3449.s6()` (= property 1abb5826 per L8, not re-checked) == this.+8.+12 and T3449 bool +0 or +1 set (or a T280 node whose list contains the id), then
  `T17986.s8(this.+16, {node id}, 30, token = arg +32, bool = this.+8.+16)`.
- **Generic jump**: f_3abcad is the async body of `08d17348:T12584.v8` (f_6ab990 -> f_65513a -> f_3abcad): copies
  `this.+8.+16` (int[]) into a set and calls `T17986.s8(this.+16, set, this.+8.+24 (flags), token, false)`; if the set is
  empty it returns status 2 without calling.
- Both classes derive from `08d17348:T3327` (an async command). Chain: `T24338.s5` = T3327.v5 f_776ed2 (async; keeps this
  and arg1) -> f_65526e -> f_624ba8 (its MoveNext) -> `callvirt T3327.s8(this, arg1)` (the only T3327.s8 site in all
  programs) -> T4316.v8 / T12584.v8. arg1 arrives in the jump call as the token argument. `T24338.s5` is called from only
  2 generic places (shared T15727.v5 f_31bc38, shared f_61a1eb), i.e. a generic command runner.
- The node id / content id / flags are NOT taken from arg1 but from the handler's own field +8 (generic: +8.+16 = int[],
  +8.+24 = flags; specific: +8.+12 = id). Both factory lambdas pass their captured value to the constructor
  (`ldthis.i64 +0; newstruct T4316 / T12584`), and both registrars are called in T6471.v7 with the same argument
  `ldarg.0; ldflda +24; ldind.i64 +80` (0x2dbbed..0x2dbbf5 and 0x2dbc18..0x2dbc20). Whether that captured object is the
  request itself or a service context the constructor reads it from: NOT determined.
- **Who creates them**: T4316 only in `gamemodes f_49517` (factory lambda) registered by `gamemodes f_11b3b3` with key type
  `typeof(17ca1d94:T108)`; T12584 only in `shared f_2dbaf5` registered by `shared f_6ab936` with key `typeof(08d17348:T98)`.
  Both registrars are called only from `gamemodes.story000 T6471.v7` (f_2daee9; an iterator that yields ~40 such
  {type, factory} pairs `08d17348:T21102`; the jumps are items 28 and 29). T6471 is created by gamemodes.story000 f_1ce006,
  called only from **story000 setup f_4347a @0x50813**; the list goes into `08d17348:T26503.s0` via f_6b75eb / f_282722.
- **Outermost chain** therefore: story000 f_4347a (flow bootstrap) registers the handler factories; at run time some
  dispatcher builds the handler for a request object and runs `T24338.s5` -> T3327.v5 -> v8 -> f_1e0b26 / f_3abcad ->
  T17986.s8. **Which feature sends a request of type T108 / T98 (and where the content id / node-id array comes from)
  stayed UNKNOWN**: T108 and T98 are generic instantiations (+0x34 generic definition 0x80000060 / 0x8000005e) with abstract
  vtables; their implementers found by impls.py (T3173, T4938) are collection-like types, not the request. No mission script,
  no story000 code and no other program references T4316, T12584, f_1e0b26, f_3abcad, f_11b3b3 or f_6ab936.
- Practical consequence for a skip tool: the specific jump can only target 8ea8f71f nodes (content id in 1abb5826, plus one
  of the bools 98bab591 / e64e0807 set). Chapter 2 mission content nodes are GUID-family (35d4c724 / 5ccd7730 / 16a2ba4b), so
  for them only the generic form (node-id array, flags) applies. The flags used by the specific caller are 30.

## 10. Summary tables
- `SP/wf1/scripts/summary.tsv` / `consthits.json`: program -> hits per kind (code immediates and data words). Top programs
  (code immediates):

|program|hash|node|contentid|reg|comp|mission|prop|port|regtype|
|---|---|---|---|---|---|---|---|---|---|
|gamemodes.story000|0e8e47d1|4|127|2541|254|237|368|31|10|
|story000|5b5eeffe|21|1131|145|399|19|10|0|3|
|gamemodes|17ca1d94|0|8|27|10|4|555|304|1|
|shared|08d17348|0|36|10|180|7|245|108|56|
|-|eb70469c|0|275|177|2|0|0|0|0|
|syntheticslab|2fc90815|0|190|104|140|0|1|0|0|
|showroomcontact|7915dfdf|0|210|1|93|0|0|0|0|
|dealercontact|0068a77e|0|211|0|91|0|0|0|0|
|vehicletip|33cd097c|0|124|2|85|1|0|0|0|
|mechaniccontact|9d86d5eb|0|126|0|81|0|0|0|0|
|cubancontact|13eaf9d3|0|123|0|52|0|0|0|0|
|shared.story000|c3607fd5|0|32|23|49|12|21|0|0|
|-|558d2660|0|0|111|1|13|1|0|0|
|busybodyneighbourshoppingtask|44605999|0|84|3|29|0|0|0|0|
|busybodyneighbourcollectscooter|3c428ac5|0|72|0|37|0|0|0|0|
|moneyescort|c734c960|0|0|14|40|40|1|0|0|
  257 of 745 programs have no hit. "contentid" = 8ea8f71f content ids (1abb5826). GUID-family content GUIDs (f22c0512,
  16 bytes) were NOT swept (they would show up as push16; the sweep keyed on 4-byte windows of the a47 values, which L5
  says are wrong for 16-byte properties).
- Mission script list with ids: `SP/wf1/scripts/missions.tsv` (section 3 table for chapter 1/2).
- Text keys bc09a269 / 173f4bae: section 4 (= joaat(<id>_pm); in no script, script-archive file, a47, dada or m52).

## Dead ends
- joaat(script name) == mission id: false for all 169. Mission id strings in programs: none.
- Property 1abb5826 = joaat(name + short suffix): only "meditationminigame01/02/03/07/08".
- `SP/mission-ids.txt` contains brute-force junk (e.g. com_kbos_0z32u): not used for names; names come from the vicerpf list only.
- x86 of the flag natives' callees (0x2f69030, 0x2f6bdb0, 0x3cdc810) not followed.

## Open
- Which game feature sends the requests that run the two jump handlers (T4316 / T12584), and what object their field +8 is.
- Where ScriptGameCompletion gets {mission id, 1} appended (not in f_20055 / f_953 / f_b724 as a direct native).
- How a mission script's +120 event channel is bound to its content GUID (L2 says T4917 + `_0xCF9E785D13044A44`; not re-checked).
- Which ped 0x6d59c3f2 is in Lab Fees (its death selects option2).
- GUID-family content ids (16-byte f22c0512) were not swept over the scripts.

# exe: flow natives, content natives, completion / save, debug leftovers (game_scarlett_master.exe 1.0.2.1)

Status 2026-12-03: section 4 is confirmed by the game's saves and load menu: the menu reads +0x154 (bits 24-18
story %, 31-25 total %, 15-8 the mission index), and +0x158 holds the total % once the story is complete (savetruth.md
8). The appender of ScriptGameCompletion, open here, was found later (ch2entry.md 2, passwriter.md: 17ca1d94 T1067 ->
T5558). The index table at [[0x7BDBFF0]+0x20] is still not read; 13 of its values are known from saves.
SP (the research scratch folder) is now H:/GTA6/research-scratch; its numpy venv was not copied (scripts.md).

Investigator key `exe`, 2026-12-02 (resumes the cut-off attempt of 2026-12-01). Offline only: static reading of the
exe (SP/re-flow/img.py + capstone), the extracted assets and the script listings. No game, no emulator.
RVAs are image-relative. "Checked" = read in the x86 and/or reproduced on the data; "reading" = my interpretation
of code I read but did not test against data; "open" = not established.

Tools (stdlib only, in REPO/research/pso):
- `exe_flowdef.py` - re-implementation of the flow-definition natives over the raw .zmt files
  (`<dir> selfcheck | node <id> | stats | crosscheck <a47.json> <dada.json>`), `<dir>` =
  SP/rpf-story000/story000.rpf/98b264c880a63667.rpf.
- `exe_natives.py` (numpy) - native handler scanner: `list lo hi`, `id <id>`, `calls <rva> [depth]`, `xref <rva>`,
  `imm32`, `selfcheck` (6,829 handlers).
Scratch (SP/wf1/exe): `d.py <rva>` (disassemble), `natsites.py <handler rva>` (script call sites), `saveblocks.py`
(decrypted save block names -> saveblocks.json), `binders.py` (script save block -> script type -> binders.json),
`all_handlers.txt` (all 6,829 handlers with impl), `flow_natives_raw.txt`, `content_neigh.txt`, *.asm dumps.

## 1. Flow definition natives (checked)

Two loaded assets, both from story000.rpf/98b264c880a63667.rpf:
- `a47ff4c987bc8103.zmt` = flow DEFINITION, object pointer at global **[0x9E25720]** (getter 0x19F8490
  `mov rax,[0x9E25720]`). PSO root type 0xbddc5950. Header words: 5b5eeffe (story000), 61804a0b, 9693653f (each 0x1003).
- `dada722e47deec15.zmt` = planner METADATA, object pointer at **[0x9E25738]** (getter 0x450DB00), root type 0x1ff4b051.

Layouts (all read off the getter code; `exe_flowdef.py` implements exactly these offsets):
- node map: swiss table at root+0x20 (u32 groups) / +0x28 (ptr); group = 16 control bytes + 16 x 0x40-byte entries.
  Entry: +0 node id, +8 u64 type hash, +0x10 port map {ptr +8, u16 count +0x10} of 0x28-byte entries sorted by
  port (unsigned) = {u32 port, +8 list A array, +0x18 list B array}, +0x28 i32 max activations, +0x30 component
  array (u64 component type hashes, count at +0x34).
- property store 1 (node properties) at root+0x30, store 2 (component properties) at root+0x180, 14 columns each of
  0x18 bytes: int, hash, float, bool, vec4, guid(16), u64a, u64b, int[], hash[], float[], bool[], vec[], guid[].
  Column = sorted map property hash -> sorted map key -> value. Store 1 key = node id (signed compare).
  **Store 2 key = (node id << 32) + sign_extend(component index)**: the natives take (node, component index, property).

Cross-checks (this note):
- `python -I exe_flowdef.py <dir> crosscheck SP/a47.json SP/dada.json` -> 13,339 nodes, 38,779 32-bit property
  values, **0 mismatches** in type, ports, list A, list B, max activations (#b5184450), component lists
  (#e7a3009e), the 4 scalar 32-bit columns, all 13,339 dada node records, all 7,150 rule records (mode, ids,
  trigger, 'also' list) and all 1,057 per-port lists.
- All 14 node-property columns (40,734 values, incl. guid, u64, vec, arrays) agree with the branch investigator's
  independent dump SP/wf1/branch/props.json (after normalising hex/int/sign/vec3-vs-vec4 formatting).
- Store 2 agrees with SP/wf1/structure/store2.json on 8,064 of 8,092 values. **The 28 differences are a bug in
  store2.json**: its guid column (#b35dbac1, all 28 values, property f22c0512 on components) holds float garbage
  (e.g. `0:2167374931` -> [0.0, 77104816.0, 0.0, 876.04]); the exe getter (entry 0x18 bytes, value at +8,
  0x450EE20) gives 16-byte values and **all 28 occur in the content database zdatb** (2df2f9204443fc32.zdatb), e.g.
  812F8453/0 -> 3d940d2fd610934c99b7a3049d025b44 at zdatb 0x31ed0. So components can carry content GUIDs too.

Native table (handlers 0x44FF240..0x450A190; impl = command function; DEF = reads [0x9E25720], META = [0x9E25738]):

| native | handler | meaning (args -> result) |
|---|---|---|
| _0x1D3E605C8C266E8F | 0x4509F50 | (node, &u64) type hash; false if node unknown |
| _0xD23AE8BF4D6DF467 | 0x44FFC60 | (node, &i32) max activations (entry +0x28) |
| _0x62AEE2205EAFFC15 | 0x4500860 | (node) port count |
| _0x452DF102B925F743 | 0x4509FB0 | (node, i) i-th port hash (sorted unsigned) |
| _0x9385820775FF5704 | 0x4500740 | (node, port) list A count (impl 0x2B31B90: port entry+8, count at +4) |
| _0x45E7400267E0181B | 0x4509D10 | (node, port, i) list A [i] |
| _0xE0746C9CC3C338A1 | 0x45007A0 | (node, port) list B count (impl 0x2B31C40: port entry+0x18) |
| _0x65C66DBA6C3C6A4B | 0x4509D70 | (node, port, i) list B [i] |
| _0x5200D00C0C67AB21 | 0x4509DD0 | (node) component count (impl 0x5AF6950: entry +0x34) |
| _0xA879DC766CAD02DF | 0x4509E30 | (node, i) component [i] type hash |
| _0x655434928AD8173A / _0x8C7E3B143C915291 | 0x44FF470 / 0x4509890 | node count / i-th node id |
| _0xD55730B001DAFE90 | 0x44FF6F0 | root node id (root +0x18; 0F050DE2) |
| _0xECFE09382F8125E7, _0x7B0EB0FC814EBD45, _0x9914C97A3B571487, _0x9021C1961FBF4B10 | 0x44FFA40.. | header words |
| store 1 getters (node, prop, &out) | 0x45098F0..0x4509B90 | int _0xC6396759E4A85D45, hash _0x838FC95D5910AAFA, float _0x3485F4AEA9569DED, bool _0xB0376315DFDECD2D, vec _0xBB8624235B4B2E37, guid _0xE039897F40DCC014, u64 _0x4E2819059500D803 / _0x6537F43C1BA186C5 |
| store 1 arrays | 0x44FF4C0..0x44FF680 | int[] _0x0CA73D1CBCB7EB67, hash[] _0x81117D3AD6C08F2B, float[] _0x924D50736A78FDA3, vec[] _0x094D350D658FC9FF, guid[] _0x7EE9354ECFC00A3E |
| store 2 getters (node, comp, prop, &out) | 0x45095F0..0x4509830 | int _0xEDA1A08A5A88D791, hash **_0xBECF73D91A46571D**, float _0x2082B2A2816D154D, bool _0x6A6B0A7AC35D2D29, vec _0x7C8D371B53AD0347, guid _0xD4A05A2A942363DA, u64 _0x484BDE13288DF543 |
| store 2 arrays | 0x44FF240..0x44FF400 | int[] _0x2C9486A292777E21, hash[] _0x85AE99BD03132B2C, float[] _0x2BFC148BF0492F25, vec[] _0xD708C40729D70744, guid[] _0x2785B3FB4295D0FA |

Planner metadata natives (META; field names = dada.json keys; lead L7 names in brackets):

| native | handler | dada field |
|---|---|---|
| _0xA04DB08D465E063D (node, &pair) | 0x4509EF0 | #7263d15a {#15c49498, #fbb54295} (impl 0x2B320C0: map root+0x08, entry 0x28, value +8). Second field is -1 on exactly the 7,150 anchors |
| **_0x6AB115D955C103DB (node, &bool)** | 0x4509E90 | **#730a7cfe [auto-fire flag]** (impl 0x2B32130 returns byte entry+0x10) |
| **_0x11B15EEA1371A386 (node)** | 0x4500800 | **#ba74bd82 [default port] array** (entry +0x18) |
| _0x4120447EF3E09F9E (node, &u32) | 0x450A070 | #2210f816 [anchor kind] (map root+0x20, entry 0x20) |
| _0xC1C129DDC33173A2 (node) | 0x4501970 | #ecc3919f |
| _0xEA6D2F94BF0EA4A4 / _0x48C6960883FA7617 | 0x4501910 / 0x450A010 | rule (alternative) count / id [i] (#e2ef1d25, 0x40-byte rules) |
| _0x67EA04702D722FD5 / _0x0872A3BC859C70FC | 0x450A0D0 / 0x450A130 | rule trigger node / port (#2aed1825), rule found by linear id search 0x2B324B0 |
| _0x96151F28F799DF19 / _0x1F92EB6E86D71533 / _0x7BD20023EF9828A2 | 0x45019D0 / 0x450A190 / 0x4501A30 | #b5e276ad [the 'not' list]: count / node [i] / port array of entry i |
| _0xAFEFEECB03608D2A | 0x4501B10 | #d066f3fe ['also' list] array view |
| _0x4F82B1292711B1BA | 0x4501B80 | #7a73e7d4 (4 x i32 records) array view |
| _0x310E70095B7F69CA (node, port) | 0x4501AA0 | #80c1c929 per-port list of (i32, i32) (map root+0x38) |
| _0x1686F04F5757B0FB, _0x77F6F7E56E58787C | 0x4501BF0, 0x4501C50 | small META accessors (impl 0x2B320B0 / 0x2B320A0), not decoded |

Not a flow-definition native: **_0x85CF5CC01E0013D5** (handler 0x3CD34F0, impl 0x1027E20 -> 0x1027E50):
(u32 key, &found) -> pointer to a record in a swiss map at [[0x92DFB80]+0x28] (groups of 16 x 0x38-byte entries,
key u32 at +0, record at +8); not found -> found = 0 and a pointer to a default record at 0x92DFE68. That this map
is the m52 message registry comes from the content investigator's script reading; I did not tie [0x92DFB80] to a file.

## 2. Content system natives (checked unless marked)

Content registry (all GUID-keyed natives): GUID -> u64 key by 0x5258940; swiss map **[0xA922C10] / cap [0xA922C08]**
(groups 0x110 = 16 ctrl + 16 x {u64 key, record*}). Record +0x10 = u32 (returned by _0xFDE509DAE3D96C66),
record +0x24 bit 0 = "gated" flag. Enabled set: swiss set of u64 keys **[0x7BD6170] / cap [0x7BD6168]**.
- **_0x4EF42D5028285F5F(guid) -> bool** (0x4A83960 -> 0x213C9F0): true if the record exists with bit 0 of +0x24
  clear (always-on content), else true iff the key is in the enabled set. = "content is on".
- **_0x7467DC6EF5A16C74(guid, on)** (0x4A918B0 -> 0x5AAB2C0 -> 0x1D1EA70(key, on, 0)): does nothing unless the
  record exists AND is gated (bit 0 set). on=1: insert the key into the enabled set, then 0x58D6420(record, 1, 0)
  (notification, not decoded). on=0: removes it (the rest of 0x1D1EA70 only skimmed).
- _0xFDE509DAE3D96C66(guid) -> record +0x10 (0x4A84A50 -> 0x4AAEDB0), 0 when unknown. Reading: the name hash (the
  zdatb record has {GUID, name hash, kind hash}); not compared against the zdatb.
- Which save block holds the enabled set: OPEN. Users of [0x7BD6168]: 0x1D1EA70, 0x2AB3D70, 0x2AC0C20, 0x2B2E0B0,
  0x2B2E500, 0x2B2EEF0, 0x2B2F2D0; none is referenced from a decoded save-block vtable.

Content tags ("tokens" of lead L2/L4) = save block **ContentTags (joaat 8496351d)**:
- **_0xD0D3FDB70A5FEE95(tag) -> bool** (0x3CCF7C0 -> 0xFCE80): open-addressing table of 12-byte entries
  **[0x9DF7A30], capacity [0x9DF7A28]** (power of 2, linear probe, key 0 = empty): true iff the tag is present.
- **_0xDB9375109C264048(&{u32 tag, +4, +8, +0xC, +0x10, +0x14 owner}) -> handle** (0x3CCF5A0 -> 0x5A92EC0):
  0xC8AAB0(tag, +4, +8) inserts {tag, +4, +8} into a sorted 16-byte array [0x9DF7A18] (count u16 [0x9DF7A20]);
  0xC8AA30(tag, 0) allocates a handle slot (12-byte records [0x9DF79F8]) and puts the tag into the hash table;
  if +0x14 != 0 the owner is stored in the entry (+8) and in a map [0x9DF7A98]; +0xC > 0 -> list [0x9DF7A88],
  +0x10 != 0 -> list [0x9DF7A78] (timeouts, reading). Script callers pass {tag, 10, joaat("flow") 72f9f10c, ..}.
- ContentTags block = save-block vtable 0x62FBBF0 (name decrypted by saveblocks.py); its slots 1 and 2 (0x28906A0,
  0x28906B0) reach 0x3B26700 / 0x3B26FB0 / 0x3B27190, which index the same table [0x9DF7A28/30]. 860 script call
  sites of _0xDB9375109C264048 (17ca1d94 70, 0e8e47d1 68, ...).

Activity result set (gate type 23bc0e20):
- **_0x91F71D5FF7D9FD87(u32 a, 16-byte b, int c) -> bool** (0x3CD3770 -> 0x3CE1720 -> 0x2B357A0): looks up `a` in
  swiss map **[0x92DFF98] / [0x92DFF90]** (0x50-byte entries) and tests whether {key(b), c} is in that entry's
  set (0x2B32F00). The only writers reachable from natives: _0x28DE783E70651B27 (0x3CDA0D0 -> 0x2B35870) and
  _0x16BDCCE79127C2CE (0x3CD8EF0 -> 0x2B35930), both called from 17ca1d94 f_14D17B (14d1e3, 14d1f4; plus 18e325).
  Reading: the activity system clears and re-adds the result of activity `a`; not tested on data.

Kind -> group table at **0x632F198** (8 x {u32 kind, u32 group}, copied by ctor 0x5B76950 into a map):
storymission 303b6e25 -> 84a17480, contactmission 98eb7fe1 -> 84a17480, hangout 543d81c2 -> 336fb15c,
59a76cd8 -> 84a17480, charactermission 9258e032 -> 84a17480, 042879f4 -> b33662fa, aef8ab2c -> 84a17480,
dabc6e56 -> 84a17480. Group names not found (tried ~120 words). 6 of 8 kinds share group 84a17480.

Result event T10152: no native found that raises it. The branch investigator traced it to script code (completion
delegate in 0e8e47d1, forwarded by 17ca1d94 f_17AE5E); I did not re-check that and found no exe side to it.

## 3. Natives called with mission-id hashes (partly)

All in the handler block 0x3CC8000..0x3CDC000 (558 handlers, list in SP/wf1/exe/content_neigh.txt), the same block as
the content / tag / activity natives, most take lock G_AAD44E0.
- _0x9F423A432B425A7F(id) -> u32 (0x3CD33E0 -> 0x3CE18C0 -> 0x2F6BE40(id, 1)): record in swiss map
  **[0x9E25078] / [0x9E25070]** (0xD0-byte entries keyed by u32 id); returns record +0x10 OR'ed with the +0x68
  word of every parent (+8 chain) = inherited flag word; 0 when the id is unknown.
- _0xC663AE0D5D968A80(id, n) (0x3CCE580 -> 0x3CEA6E0): switch n 0..6 to per-flag clear calls (0x2F69F50,
  0x3CDC810, 0x3CDC8B0, 0x3CDC7F0, 0x3CDC770, 0x2F6BDB0(.., 6)). _0x4B5929AFD4A6BC22(id, bool) -> 0x3CDC810 (same
  setter, flag value), which reads the calling script thread's id (gs:[0x58] -> +0x1478 -> +8 -> +0x348) = an
  owner check. _0x817B0652BB38D9C2 -> 0x2F6D330. _0x2387008DF9672C78 -> 0x3E95950, _0xB26F723EC6E0F618 -> 0x3EAEEB0,
  _0xB3482A05B38622A2 -> 0x447C460 (not read).
- What the subsystem is: OPEN. The exe has no strings for it. It is a hierarchical, script-owned id -> flags store,
  not the flow definition and not ScriptGameCompletion (no path from these impls to the save builder was found).

## 4. Completion and save header (checked)

- ScriptGameCompletion (joaat 5299e475) is a SCRIPT-object binder block: save-block vtable 0x630B500 -> binder
  0x7BC4148, whose only registered script type key is **322aa3f0a3fd92ab = program 48391b87 ("native") T811**
  (binders.json). The exe serialises script objects of that type; no native writes completion entries. Script users
  of T811 (box/cast): program b6cb0ceb ("headerdata") T8607 (a generic container instance), T7436, T5383, T2772, and
  08d17348 T26281/T27652.v31 (generic). The code that appends an entry was not found (also open in scripts.md).
- **Header word +0x154** is computed by 0x28BB570 when an autosave is queued (0x28BBD50 stores it in [0x78CB7FC];
  0x28B8330 copies it to [0x78CCD80]; the header ctor 0x28D03A0 writes it at +0x154, from 0x289B800):
  `word = b0 | (idx & 0x3FF) << 8 | p(A) << 18 | p(B) << 25`
  - b0 = byte [[0xAAE3B70]+0x104] (0 in every known save; not identified);
  - idx = index (0x2B1C4C0 over the table at [[0x7BDBFF0]+0x20], count u16 +0x28) of the value of stat
    (0x702D5A0C, 0xD609028B) in scope story000 (0x5B5EEFFE; 0x994EDFE1 in the other mode) = the "last mission"
    field the save investigator saw (5 Lab Fees, 0x77 Gear Up, 0x79 Just a Scratch, 2 int_chase);
  - p(x) = 127 if x > [0x6162B50] else trunc(clamp(x, 0, 100) * 1.27 +- 0.5) (0x28BB670); A = float stat object
    0x8568710, B = float stat object 0x8568700.
  Decoded known words (save.md values): prologue idx 108 A 1 B 1; ch1 1/3/1; gf 2/4/2; gearup 119/10/5;
  scratch 121/11/6; labfees 5/13/6; cur 2/78/49. So byte 1 is not a mission counter; bytes 2-3 are two percentages.
- **Header float +0x158** = [0x78B49E0], set by 0x289C460: stat 0x8568710 (A) if its handle is valid, replaced by
  stat 0x8568700 (B) when A > [0x6162B50] (A complete). save.md: +0x158 = stat d3526971.story@story000 in 14 saves,
  so A = that story percentage (I did not read the two stat objects' keys). Writers of A / B are the generic stat
  setters; story scripts update them (save.md: +0.99 per pass).
- +0x15C slot = [0x692CF38], +0x152 autosave flag = [0x78CCD7C] (set by 0x28B8330 from the sign of the slot).
- _QUEUE_SAVEGAME_OPERATION (_0x25B9A814D864F969, 0x3E8EB30 -> 0x28BB810) is a different (manual) path. No native
  reaches the autosave request functions 0x28BBEF0 / 0x28BC000 / 0x28B7A80 / 0x28BBCF0 within 3 direct-call levels.

## 5. Debug / skip leftovers (negative except one flag)

- Command-line flags in the image (strings `\0[-+]name\0` in 0x6770000..0x6800000): `-skipToIIS`,
  `+randomDebugMemoryFilling`, `+disableSharedPools`, `+enableSharedPools`, `-forcepack` (plus +-infinity). That is
  the whole list. `-skipToIIS` is tested only as argv[1] (0x2216220, strncmp 10) and sets [0x74FC238]; its only
  reader 0x2348ED0 is a per-entity update (calls 0x198BB60 with 100.0) - no link to the story flow seen.
- No strings 'cheat', 'jump', 'bugstar', 'commandline', 'ScriptFlow', 'story000', '.ysc' in the image.
- Of 2,053 named natives none is a debug / flow-skip / completion setter (searched SKIP|DEBUG|CHEAT|FLOW|STORY|
  COMPLET|PERCENT|AUTOSAVE|SAVE): the SKIP_* ones are radio / conversation / vehicle recording.
- In the flow-definition block, every native is a read-only getter: nothing writes the definition or the planner
  metadata. Runtime flow state (active / finished) lives in scripts (08d17348 runner), so a skip has to go through
  script-side calls (lead L8, the built-in jump) or through save editing, not through a hidden native.

## Dead ends / open
- Who appends to ScriptGameCompletion (script side); which save block holds the enabled-content set; the
  subsystem behind the 0x9E25078 id->flags map; group names of the kind table; b0 of the header word; the keys of
  stat objects 0x8568710 / 0x8568700 (save.md's d3526971 identification of +0x158 was not re-derived here).
- exe_natives.py `calls` only follows direct call/jmp rel32; virtual / pointer calls are invisible to it.

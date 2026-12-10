# Offline research round 2026-12-10 (SP/wf2): self-starting missions, rewards, caps, completion, unlocks, endings, paint

All offline (exe, script VM listings, vicerpf extracts, saves read only); no game launch. Data, tools and working files
are in `H:/GTA6/research-scratch/wf2/<topic>/` (SP = H:/GTA6/research-scratch). What the page uses is noted per topic.

## Missions that start by themselves (wf2/selfstart)

Rule: a mission starts by itself when its row in the launch table `2df2f9204443fc32.zdatb` has a main script and no
intro script; with an intro script it waits on offer. All 14 cases seen in play fit (self-starting: Building a Life,
Home Sweet Home, Discharge Time, What's in the Bag?, Another Life, Bird in the Hand, Operation Savage Glory's two
nodes; waiting: Lab Fees, Pipework, Unwanted Attention, Dealer's Choice, Girls' Trip, Ambulance Chaser, Doggie Bag,
VC Baby). The table, decoded by `zdatb_cols.py` (all 4,307 rows in `cols.json`): 29 pages, each listing its columns as
{component id, element size (w1>>8)&0xff}, arrays column by column, each at align64(prev start + rows x size), a cell of
bytes `column index + 1` = absent. Columns: ff431401 {GUID, name, kind}, ce11cb07 {launch id, code, xyz, flags},
**410f9d7b intro script** and **9537b4a4 main script** ({program hash, variant}). Intro scripts use their own framework
class (b63fe7d7:T256; mission scripts T151) and set up the scene; their first stage is da8f5f53 = joaat("intro"). The
code field does not decide it (Dealer's Choice and bil_house both have 5). Not traced: where the exe picks intro or
main (native _0x03029916C19AE4B1, handler 0x4A965A0 -> 0x1B9BA00 -> 0x2B2D320, read partway).
Counts (`selfstart.json`, all 266 mission nodes): story 27/100, contact 14/24, character 69/114, flow tasks 28/28 (for a
task it only means its script runs at once). Page: `storyflow.json` missions[].selfStart (flow tasks off), the tag in
the Missions tab and "Skip past it instead".

## Load-menu index (wf2/selfstart): not solved

Taking Liberties confirmed: larp-ch5free-autosave-20261207 v3 +0x154 = 0x73C85C00, index 92, stat 702d5a0c 74367573
(joaat bil_boss). The writer 0x28BB570 computes idx = 0x2B1C4C0([obj+0x20], u16 [obj+0x28], stat): a scan of record
pointers returning the record's +8 field where +0xC equals the stat, so the index is a stored field. 0x1DAAEE0 checks
1..0x3FF, unique. Object made by 0x59884F0 (vtable 0x6325B90); records loaded by 0x5B959C0 (zmt/meta/pso.meta/xml/json)
from every data file of type 0x78; the file type enum (exe file offset 0x62E30E0, 683 entries, `filetype_enum.json`)
names type 0x78 by hash D88CCB88, not found in the manifests. The pause menu's Progress list (ui_content.rpf
bb07e51b07f62c2d.zmt) is close (9 known indexes) but not it (Pipework 7 vs 8, bil_confr 86 vs 90). Page: MENU_INDEX +
bil_boss 92, int_cred 108, Gear Up 119 (saverules.json); Just a Scratch 121 left out (two nodes can hold the stat).

## Rewards, caps, completion (wf2/rewards)

- Awards: `story000.rpf/data/itemdatabase/catalog_awards_sp.rpf/catalog_awards_sp.zmt`, 2,388 fixed (item, slot
  category, count) and 743 variable (item, min, max) awards; cash = item 7c407083. Grants: `08d17348:T26949.s33(award)`
  (fixed, 359 call sites in 104 programs) and `.s35` (list of {variable award, amount}; the cash cheat uses variable
  award 5a4bcfc9, max 300,000). PSO types 0x4d/0x52/0x07 that `psojson.py` cannot read: `tools/pso2.py`.
- Most story cash is paid by flow nodes, not mission scripts: type 17ccc125 (340 nodes, 17ca1d94 T2507; award key in
  property 367d8a76, character in 1f50843e) and a1726db3 / 17e6e1e0 / 8c92cd03 / 07228b6b / 4d559aae, 1-4 links after
  a result port (`tools/awardnodes.json`). Checked on the live-pass saves (flow ran, scripts did not): Island Dreams
  wallet +400, Unwanted Attention 200, Down to Earth 500, Recalibration 67 into Lucia's cash, Swamped + Don Gone + Clear
  Skies +1,800 in stash slot 0068544f, Discharge Time 146, Gone Fishing 20 (port ce764e76); the step totals equal the
  d5188146 deltas (+2,367, +146, +20), so d5188146 counts cash received. Open: a 1,200 stack (likely side activity), the
  -2,367 at the chapter 2 save, which character / slot an award lands in, script-paid awards (`script_awards`,
  conditional), items and unlocks from scripts. Page: storyflow.json `awards` (node -> cash, payment nodes d07db4dc
  left out), the skip's report.cash, and the preview's "add it to Jason's / Lucia's cash" (capped).
- Caps: a cash amount is a stack of 7c407083 in an item slot; the slot's max count in `catalog_sp.zmt` caps it. Slot
  f8248dc6 = 20,000 (both cash stacks the page edits; a save with 52,480 came back 20,000). `08d17348 f_43f8a2` sums
  `_GET_ITEM_SLOT_MAX_COUNT` over the item's slots. Other stash slots (0068544f, 937a8f70, ce5672f5): cap not found.
- Inventories: the item database gives c0000002 to Lucia (owner d058819f = joaat("player_lucia")) and c0000003 to Jason.
  The page's old "wallet" / "house stash" were Jason's and Lucia's cash; it now says so.
- Completion: `0e8e47d1 f_150b2d` registers 35 categories (stat d3526971.<cat>@story000) with weights summing to 100:
  story ae6e9c22 50, optional tasks 9cf7e52d (type-2 records) 6, 336165a1 3, nine at 2 (986f9d9b ...), 23 at 1 (7f85cc27,
  7fdaf325, the collectible groups). Total % = sum weight/100 x category %, reproducing 13 game-written saves to float
  rounding. Collectible categories are recomputed by the game from Collectibles_2 (1/45, 1/70 or 1/100 per item); no
  per-set count stat exists. Open: the item lists of the other 33 categories, so a true "100 % completion" is not
  writable yet (the page offers no such quick change).

## Unlocks and the Protective Custody endings (wf2/unlocks: findings.md, endings.md)

- The unlock manager (global 0xA922F90) is one open-addressing table (65,536 slots, slot = hash & (cap-1), linear
  probing, catalog order) of all 28,028 hashes of `catalog_unlocks_sp.zmt`. Flag byte bits, names by joaat of the
  game's flag-name hashes (decoder 0x609c10): 0x01 UF_NEW, 0x02 UF_UNLOCKED, 0x04 UF_VISIBLE, 0x08 UF_PURCHASABLE, 0x10
  UF_LOOTABLE, 0x80 not saved (writer 0x2b26290 skips it; recomputed on load from owned items). Part k = BlockIndex holds
  table iteration indexes 15000k..15000k+14999 (parts 2 and 3 empty); `tablesim.py` reproduces four saves exactly.
  In the saves the game changes flags only through award grants. Page: `names/mkunlocks.py` keeps the 818 items some
  award unlocks and none locks again (no collectibles); "Everything unlocked" sets (flags & 1) | target on entries in
  the save, adds none. Not checked in game.
- Protective Custody (billionaireprecinctassault ee3186af): "Shoot" or "Take Deal" with Mendez. Code 0 (ending A) at
  0x4c32/0x4d6b: shoot, or take the deal with Jason and Lucia's relationship 3/4 or 4/4; Brian gives The End of the Road
  (starts in the Keys) and offers 770BA421 (keysbosscollectganado) after. Code 1 (ending B) at 0x4ea4: take the deal at
  1/4 or 2/4; Mendez gives it, no 770BA421. The deal reads native _0x1042FF45EADB37E1 (exe 0x5F184B0, the relationship
  value behind "Running on Empty (1/4)" .. "Hot Together (4/4)"). Not decoded: a third code-0 report from an earlier
  stage.

## Paint names (wf2/paint)

Chain: part id = key (+8) of a `paintN_premix.zmt` record, its +0x30 array -> premix key; the premix record's +0x10
array -> two part ids in `paintN.zmt` (layers); their +0x30 -> a struct with the colour key at +0x14; the colour key is a
record of `albedopalettes.zmt` (RGBA +0x14, family hash +0x18, shade hash +0x1c). These are 0DRP resources (vicerpf
docs/FORMAT.md; `tools/drp.py`), not PSIN. Colour key = joaat of the lowercase name: mahogany and dark blue are whole
strings of the English text; seven more (Harbor Grey, Yellow Bird, Dark Beige, Pistachio Green, Met Blue, Harbor Blue,
Pure Violet) matched by token-pair search with a family and shade that agree (so a chance match is possible). Paints
1-3 hold the same 11 colours, 9 named, two by family + RGB; paint 4 three; paint 5 none (its ids are in no file).
Tints lead to `windowtintpalettes.zmt` grey levels (names in idb_vehiclemod but not linked); neon and wheels: no
names. Page: `schema/vehparts.py ... H:/GTA6/research-scratch/wf2/paint` adds names and colours; ViceHook 0.5.1 Looks.

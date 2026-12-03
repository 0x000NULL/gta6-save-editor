# savetruth: what the game writes when missions pass (measured 2026-12-02)

Status 2026-12-03: sections 1-7 stand as measured, except two rules that later saves corrected: story % counts type-1
records only and stops at 100, and total % is no longer the fitted formula of section 4 (section 8). Section 8
(added) also has the token order, Discovery at the end of the story, records ahead of the story, the header time
and the load-menu word. The writer of section 6 is `write()` in REPO/storyskip.js; saves it built loaded in the game
(FLOW.md 'Offline skip, the editor and its load tests').

Investigator `savetruth`. Read only: the game's own saves of today's live skip, the console log, the two loaded
candidates. Rules in machine form: `research/pso/saverules.json`. Scripts and outputs (scratch; since 2026-12-03 in
SP = H:/GTA6/research-scratch, kept):
`SP/eg/savetruth/` = `truth.py` (raw model per step), `truth2.py` (model anchored on the live listings + world oracle),
`tokens.py`, `listings.py`, `statdiff.js`, `statclass.js`, `hdr.js`, `dumps/*.json`, `steps*.txt`.

## 1. Data

| name | save | passes | written (local) | from |
|---|---|---|---|---|
| LF | saves-hidden-20261201/SARC0015 v92 '(Autosave) Lab Fees' | 0 | 12-01 | - |
| V94 / V95 | SP/lt/v94, v95 '(Autosave) Pipework' | 1 | 12:46:07 / 12:47:37 | run 1 from LF |
| V117 | keep-v117-8-missions '(Autosave) Down to Earth' | 8 | 13:15:55 | run 2 from LF |
| V127 | keep-v127-14-missions '(Autosave) Recalibration' | 14 | 14:30:23 | run 3 from V117 |
| V128 | keep-v128-16-missions '(Autosave) Home Sweet Home' | 16 | 14:42:05 | run 4 from V127 |
| CH2 | keep-CHAPTER2-v128-1543 "(Autosave) What's in the Bag?" | 18 | 15:43:03 | run 5 from V127 |
| V130 / V132 | keep-CHAPTER2-v130 / v132 | 18 | 15:46 / 15:48 | reload of CH2, no pass |
| R7 | tests-20261202/run-7/.../SARC0015~f3ad35e1a05a7da0/v2 '(Autosave) Discharge Time' | - | 15:54:05 | **the game's autosave 2 min after loading candidate 'play'** |

There is no real 16 -> 18 step: V128 (run 4) and CH2 (run 5) both start from V127. The steps used are 0->1, 0->8,
8->14, 14->16, 14->18. Times come from header +0x20 (UTC unix seconds). Events per step = every `the handler returned`
(pass) and `posted {...}` (post) line of ViceConsole.log between the load and the write: 0->1 1 pass; 0->8 8 passes 17
posts; 8->14 6 passes 6 posts; 14->16 2 passes; 14->18 4 passes. The log also holds 213 complete `flow active` /
`flow finished` listings, used as the truth of the game's memory between actions.

## 2. ScriptFlow per step

**A save is the runner's memory.** The listing taken within seconds of each write equals the saved in-progress and
finished id sets exactly (V94, V95, V117, V127, V128, CH2: 6/6), and the listing right after loading a game-written
save equals that save (LF, V117, V127 twice: 4/4).

| step | raw model (runner_sim, no world) | anchored on listings + world oracle, at the save |
|---|---|---|
| 0->1 | exact: 241 / 28, counts and masks | exact |
| 0->8 | 243 vs 473 in progress: 23 of 25 actions hit nodes the model never activated | ids: 1 node off (407DA2AD d65a6753); masks: 3 (08FF1023 message 4 vs 0; objectives CE0ACA82, F2FD0308 0 vs 0x88) |
| 8->14 | 473 vs 461: all 12 actions hit inactive nodes | 5 nodes off of 702 (782733D0 599aa6bd; 5FA2165F, A6B6A25A, E89B58E1 finished by the model only; 8A13EAEB forcing artifact); 1 mask (EA7A4976 message) |
| 14->16 | 433 vs 537 | exact after 8 world fires (121 new nodes, 106 finished) |
| 14->18 | 436 vs 468, A03CE927 never active | 1 node (A03CE927 re-activated after forcing: artifact) |

Anchored = before each action the model is synced to the last listing of the interval that is at least 45 s after
the previous action (the runner spreads a fan-out over ticks: earlier listings are mid-way and gave false misses), a
world oracle first fires the world-dependent nodes (skipdrive.world + texts) that the listing shows gone; a pass on a
node the model lacks is forced active (no listing in between: 0->8 3x, 8->14 1x, 14->18 1x).

Sorting the flow differences:
- (b) world moved by itself: text delivery (599aa6bd / b72f3453 continue, cb534cdb received after ~2.4 s and only
  with control), timers, phone calls, player-in-area gate 62D843FC (54beaf53) behind which 29 content switches sit.
  These are most of the raw-model gap: the chain does not move without them.
- (a) model: (1) message 'received' fired at once (game: on delivery; mask 0 in V95/V117/V127, 4 in V128/CH2);
  (2) component 52b05455 ('id not in a set') held; in 0->8 the game let ~30 gates and the objectives through (masks
  0x88), but treating it as always true makes 8->14 worse (14 vs 2 unexplained): state-dependent, not decoded;
  (3) the residual 5-7 nodes above, not classified further.
- (c) nothing outside the runner wrote ScriptFlow.

Content GUID set: 0->8 +2, 8->14 +1 (both behind world nodes, not matched), 14->16 +29 (model 29/29: all behind
62D843FC, the player was at the house), 14->18 +0 (62D843FC still in progress in CH2). No removal seen.

## 3. The other fields, per step

| field | 0->1 | 0->8 | 8->14 | 14->16 | 14->18 | sort |
|---|---|---|---|---|---|---|
| completion list (hook + whitelist + signed order) | = | = | = | = | = (+3 backfill) | rule, 5/5 |
| stat 702d5a0c = last new id | = | = | = | = | = | rule, 5/5 |
| story % = 0.99 x entries | 10.89 | 17.82 | 23.76 | 25.74 | 30.69 | rule, 5/5 (+R7) |
| total % | +0.495 | +3.972 (incl. 986f9d9b 0.6) | +2.97 | +0.99 | +3.485 (incl. 7f85cc27 +2) | rule |
| 88b7a27f@S, 6c7628d0@S | 1 | 7 rows / 8 | 6/6 | 2/2 | 4 (run-dependent times) | rule (c: stats bus), time (b) |
| tokens + / - | +1/-0 | +16/-4 | +11/-2 | +12/-5 | +20/-7 | rule; 1 add (954f931d) has no graph writer (c) |
| Discovery | 1 | 23 entries | 9 | 4 | 10 | partly rule, offers (c) |
| ScriptContentPersistent | - | int 17390157 | flag be52001b, ints 37561000, 7df7e008 | - | - | (c) |
| header label, +0x154, +0x158, +0x20; blob 1 | all | all | all | all | all | rule (display), time (b) |

Tokens in detail (`tokens.py`): all 18 removals are holders (dd87b432) that ended in the step, including FlowChapter1
01612dbb and b580be59 at chapter 2. Adds: 14 result tokens of the passes, 24 holders now in progress, 21 tokens that
a fea4e5f0 node writes (that this node ran in that step was not checked), 1 with no writer in the graph (954f931d,
0->8). No holder in progress lacked its token in any save. List order is `token & 0x1ff` ascending in 10 of 11 saves;
CH2 (and its reloads) has one exception (63f7f2eb after 046378ec), so the true order is a hash-map order this rule
only approximates. The game loaded bucket-ordered lists.

Discovery for the 18 passed ids (value before -> after the pass):

| case | ids | after |
|---|---|---|
| entry existed | c8513199 (0x140), 5ae70594 (0x100) | 0x1c0, 0x180 |
| put on offer earlier in the same step, then passed | 21d03e4f 617a1865 2f494854 e5a812fe 3aa96629 fe5bfe97 a4f1724d 30f17e42 10be4c94 420623af; 07560abe | 0x1c0; 0x180 |
| mission started the moment it came on, then passed | 69342474 bbbbebf6 1a05c1ab | 0x80 (new entry) |
| no entry ever | f59bc26a Discharge Time, 3c9b93b4 mtl_wake | none (F704(C,7) was sent for both) |

New offers get 0x140 (0094c57a, 8c5e4b4b, d7012b57, c943252b, at chapter 2 43449fd5 Ambulance Chaser, 145c5b23,
e5de4b4d, ae3bb950), side items 0x40; both are appended to DiscoveryOrder, passed ids leave it. 25dab739 ('Port
Gellhorn Motel', a place) got 0x80 at chapter 2; 96c8a5c5 0x600 -> 0x200.

Stats that move only across passes (`statclass.js`; 24 other rows also move with no pass = time): 88b7a27f / 6c7628d0
per mission scope; 2c89e9c5 counters per character scope (5b5eeffe +1 per pass, b3634b85 Lucia from Home Sweet Home);
money: d5188146 (+2300, +2367, +146), fac57990, 7b4b28be, f910bc27, 76ec53b8, b2b08393 20000; 8f831c79 / 0f678e23 /
d27ac355; 87f41b44 / e118b47e 55 -> 65; 89230bdc 13 -> 14; 7afe7032 3 -> 4 at chapter 2; d283bea7, 0f4a0603, 6cd9e9f2,
f5f071e8. None of these has a known writer in the flow; the result handler does not write them (resultcall.md), the
stats bus B348 / D247 and the content's own systems are the likely writers.

Blocks that change across passes but never in the no-pass intervals (V94->V95, CH2->V130->V132): ScriptTextMessage,
ScriptSocialMedia, ScriptNewsApp, ScriptCellphoneSim, ScriptCellphoneGallery, ScriptShops, ScriptBankLedger,
UnlockInfo_2_0/1, Vehicles, Challenges, Enterprises, ScriptFlowTaskLog, ScriptTutorials, OpportunityDataStorage,
ContentPools, ScriptRadioFlow, ScriptLaw, ScriptPlayerCharacterSchedule, ScriptAmbientInteraction,
ScriptSportsActivities, ScriptFence, ScriptVehicleTracking (c: node behaviours and rewards, not modelled). Blocks that
also change with no pass (b): clock (SimpleVariables, Persistence), PlayerPed, ScriptInitialSpawn, PersChars,
RadioStations, WorldEvents_2, InGameMedia, NonInteractiveEvents, PlayerAppearance, ScriptCharacterPhysique,
ScriptCachedTimer, ScriptTemperament, Audio, FogOfWar, ScriptOutfits, ScriptAppearanceDirector, ScriptMediaDisplay,
PlayerCharacter, Inventory_2, ScriptEntityInteraction, PlayerDiscoverables_2, ScriptAmbientObjective.

## 4. Rules found (details and exact evidence in saverules.json)

- **Completions**: whitelist + hook T3985.v7 (wf1/passwriter/f_10aa55.asm, read in full here). Adding mtl_wake
  3c9b93b4 force-adds 9 chapter-1 ids; the three new ones in CH2 (e48c934a 'Just a Scratch' text key, 0094c57a and
  eab842ac "Donnie's Drop") come from this list. Two more special cases exist: Ocean Beach (2625203a / 32367abd)
  adds the Dubious Provenance ids, and once stat 702d5a0c is 9530ab91 ('The End of the Road') it never changes.
  These two are code only, never observed.
- **Story %** = float32(0.99 x completion entries): 9.90 / 10.89 / 17.82 / 23.76 / 25.74 / 30.69 for 10 / 11 / 18 /
  24 / 26 / 31, and R7 26.730001 for 27. Backfilled ids count. **Total %** = 0.5 x story + 0.02 x d3526971.986f9d9b +
  0.01 x d3526971.7f85cc27 + 0.076508.
- **Header**: label '(Autosave) ' + text of stat 702d5a0c (7/7); +0x154 = idx<<8 | round(1.27 x story%)<<18 |
  round(1.27 x total%)<<25 (pA / pB right on 7/7); idx comes from a runtime table not found (values in
  saverules.json; a byte search of the extracted data was stopped unfinished); +0x158 = story %; +0x20 = UTC unix
  seconds; blob 1 mirrors the header (+0x10 time, +0x18 = +0x154, +0x24 label).
- **88b7a27f@S = 1**: S = C when that row exists, else the mission id with the same title (Coming Home e5a812fe ->
  97628e9f, Tourist Trap bbbbebf6 -> 8b35b6cc); Down to Earth has no row. 6c7628d0@S = time in ms (66..204 skipped).
- **Tokens, flow lists, GUIDs, Discovery**: section 2 and 3.

## 5. What the game tolerates, and what the load repairs

Both candidates loaded and resumed although their flow lists are far from any real state (vs CH2: play after load
219 of 468 active in common, finished 730 vs 363; jump 374 common, 556 vs 363). The load re-runs every saved
in-progress node:
- play: written 321 / 714, after load 377 / 730 (15:52:01), autosave R7 373 / 731. Left on load: 10 b72f3453 texts
  (deliver themselves), 6 d65a6753 merges and 2 joins (fired); started: 36 23bc0e20, 20 a46faa0e, 6 joins, 4 merges,
  3 objectives, 3 35d4c724, 2 dc632779; finished +16.
- jump: written 530 / 556, after load 501 / 556: 33 nodes of instant types that never sit in progress in a game save
  (2b21ea5e x18, 37789ae5 x7, ...) ran through, 2 texts, 6 successors started; finished unchanged.
- A game-written save comes back unchanged (4/4), so the load normalises only what a writer got wrong.

Repaired by the game (R7 vs play): story % and total % recomputed; header label / +0x154 / +0x158 / blob 1 at the
next save; ScriptAmbientObjective #af556d70 entries for in-progress objectives (play 4 of 7 had one, R7 10 of 10);
Discovery entries the game does not know dropped (play's mtl_wake 0x140 entry gone; its DiscoveryOrder slot stays);
9 new 0x40 entries added.

Kept as written (a writer must get these right): finished list, completion list, stat 702d5a0c, 88b7a27f /
6c7628d0 rows, ContentTags (R7: +2cbfe00d +55592b87 -dd38574d by the world only), GUID set, Discovery 0x80 bits and
missing entries of passed missions, DiscoveryOrder, ScriptContentPersistent, all pass stats of section 3.
Not recreated: nodes the writer never activated (after load vs CH2: play misses 249, jump 94, mostly a46faa0e /
23bc0e20 gates of optional content). Whether these matter is only known by playing on: not tested.

## 6. Rule set for an offline skip of N missions

| # | write | how | proven by |
|---|---|---|---|
| 1 | ScriptFlow in progress / finished | runner_sim from the source save; per chain result post its port; fire every world node on the way (texts, timers, gates, calls); write active {id, count, mask} and the finished set, both sorted by signed id; keep the flow header | snapshot: 6/6 saves; one pass exact (0->1); anchored model 0-5 nodes off per step (all 5); world firing: needed in 4 of 5 steps |
| 2 | masks | objectives 0x88 when their components hold, messages 0 or 4, joins count = inputs | all steps (both message values occur) |
| 3 | content GUID set | append f22c0512 of each 587765de that runs, in order | 14->16 29/29; others behind world nodes; one step only |
| 4 | completions | whitelist + hook incl. mtl_wake backfill; type 1; signed order | 5/5; backfill 1; Ocean Beach / 9530ab91 code only |
| 5 | stat 702d5a0c@story000 | last new hook id, frozen at 9530ab91 | 5/5 |
| 6 | story %, total %, header +0x158 | 0.99 x entries; 0.5 x story + other categories | 6 saves + R7; repaired on load anyway |
| 7 | 88b7a27f@S = 1, 6c7628d0@S = 60..200 | existing rows only; S per section 4 | 17 of 18 passes; not repaired |
| 8 | ContentTags | result tokens, fea4e5f0 tokens, holder rule (add on start, remove on end), {id,0,0}, bucket order | 5/5 steps, 77 of 78 changes (21 only by "a writer exists"); not repaired |
| 9 | Discovery | existing entry \|= 0x80; offered-then-passed {C,0x1c0}; started-at-once {C,0x80}; new offers 0x140 appended to the order; passed ids out of the order | 18 ids over 5 steps; unknown keys are dropped at load, so an extra entry is harmless (1 case) |
| 10 | label, +0x154, +0x20, blob 1 | '(Autosave) ' + text(702d5a0c); pA/pB formula; idx unknown (any value displays wrong only) | 7/7; rewritten at the next save |
| 11 | everything in the section-3 (c) lists | not derivable; the candidates without them loaded (2/2) | - |

## 7. Checked / not checked

Checked: every listed field of the 5 steps against the real saves; listings vs saves; R7 vs play; jump after load
(listing only, no game save of it exists). Not checked: any step after chapter 2 (all rules beyond it are
extrapolation: special completion cases, Discovery of later chapters, whitelist weights of the other 101 ids);
whether a save missing the (c) blocks plays on correctly; the +0x154 idx table; the 6-7 residual flow nodes; whether
the 21 fea4e5f0 token writers actually ran in their step; the 52b05455 set contents; what writes the ScriptContentPersistent
keys and the money / counter stats.

## 8. Later rules (2026-12-02 evening to 2026-12-03: engine build, reviews, load tests)

Where these were found: FLOW.md 'Offline skip, the editor and its load tests (2026-12-02)'. Code: REPO/storyskip.js
(`write()`, `verify()`, `aheadOf()`, `menuWord()`), data REPO/storyflow.json, tests test/skiptest.js and
`test/mkskip.js --selftest`.

- **Token order** (rule 8 of section 6). The game's ContentTags list follows the slot order of a 512-slot table with
  linear probing: a token goes to slot `token & 0x1ff`, or to the next free slot when that one is taken. That explains
  the CH2 exception of section 3: in keep-CHAPTER2-v130, 63f7f2eb (slot 0xeb) sits behind 157bc6eb (0xeb) and 046378ec
  (0xec). `verify()` accepts that order (and the plain bucket order `write()` produces); it finds nothing in the 11
  game saves of skiptest (e).
- **Discovery at the end of the story** (rule 9). When the skip ends the story (token eb86f9e1 FlowChapter5Complete
  is new), a mission still on offer is 0x40, not 0x140: `write()` lowers an existing 0x140 entry of an offer kind and
  writes new offers as 0x40. Evidence: Thrillbillies 03cdad54 is 0x40 in all six game autosaves written after loading
  an end save that had it 0x140, and 0x140 mid-story. Passed missions in `NO_DISCOVERY` get no entry: f59bc26a and
  3c9b93b4 (none in the live run, section 3) and 04914e8d, 0044803f, 9530ab91 (the game dropped their 0x1c0 at load).
- **Records ahead of the story.** A completion record does not prove that a mission ran: the editor's old 'mark
  done' wrote records only (the real Gone Fishing saves hold 62 / 63 records, nearly all added that way; the Lab Fees
  save 4). `aheadOf(G, S)` = the type-1 records of the mission table whose content is in progress now or is activated
  on the planner's way to the end from this state, played without looking at those records (a chain step counts as
  done only when all its contents finished); ids the pass hook adds beside a record that is not ahead (backfill,
  Ocean Beach adds) are not ahead. The 'already done' refusal, the chain and `missions()` ignore them. A pass whose
  record exists keeps that one entry and the hook adds nothing (the game's Has(id) rule). Option `dropAhead` (the
  page's checkbox, ticked by default; `mkskip --drop-ahead`): a record ahead of a mission the skip passes counts as
  not there, so the hook writes that pass in full (stat 702d5a0c, backfill, Ocean Beach adds), and after the skip
  the source's records still ahead (`aheadOf` on the result) are removed, never one the skip passed. The chapter 2 /
  3 skips from the real saves remove 24 / 16 records; both loaded (FLOW.md, final load tests).
- **Header time.** The game opens the story save with the newest header time: Unix seconds at blob 0 +0x20 = blob 1
  +0x10 (5 saves); file times do not matter. An edited save with its old time lost to a newer real autosave; the
  same save stamped 'now' won. savecore `buildContainer` writes `c.newTime`; mkskip stamps now, the page stamps every
  story save it rebuilds with changes (the one being edited now, the others now - 1 s).
- **Load-menu word +0x154** (rule 10; blob 1 +0x18 mirrors it). The load menu reads this word, not the label or
  +0x158: bits 31-25 p(total %), bits 24-18 p(story %), p(x) = min(127, round(1.27 x)) (127 when x >= 100: the menu
  then shows the total %), bits 15-8 the index of the last completed mission (stat 702d5a0c) in the game's mission
  list, bits 17-16 and 7-0 zero (`menuWord()` keeps the source's bits there). Index values read from game autosaves
  (storyflow.json `menuIndex`; 62131f35 from the live notes only): 62131f35 1, 03da4607 2, 2d7d2164 5, c8513199 8,
  420623af 18, 1a05c1ab 20, f59bc26a 21, 3c9b93b4 22, 44457a80 35, d1e3e73e 36, 34a82283 90, 9530ab91 134,
  3aa96629 142. For any other last mission `menuWord()` keeps the source's index, so the menu shows the old mission
  name until the game's first autosave. The table behind the index is not found. skiptest (f) rebuilds the word of
  every game autosave (slot SARC0015) under tests-20261202 whose last mission is in the table, from its own stats
  (50, and 1 skipped, on 2026-12-03).
- **Story % and total %** (rule 6; replaces the formulas of section 4). Story % = min(100, float32(0.99 x completion
  records of type 1)) (`$0x56a4ee91` = 1 only; the real autosave has a type-2 record 610ac10e), 100 once the story is
  complete (token eb86f9e1), and from then on header +0x158 holds the total % instead of the story % (the game's end
  autosaves). Total % = float32(0.5 x story % + rest); rest = d3526971.00000000 - 0.5 x d3526971.ae6e9c22 of the
  source save (its own total and story rows), but never less than the old fitted terms 0.02 x 986f9d9b + 0.01 x
  7f85cc27 + 0.076508. The fallback is for a story row raised by hand without its total (the real manual save: story
  61.38 beside total 1.545). The rest rule equals the game's autosave to 1e-5 on final-end-lf, final-end-real and
  final-ch2-real; the old formula was 8.003 low on every save made from the real autosave. Both rows are written only
  when the completion list changes (the game recomputes them on load).

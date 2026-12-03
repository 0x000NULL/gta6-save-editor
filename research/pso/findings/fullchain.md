# Full story chain: Lab Fees / chapter 2 to the end of the story (2026-12-02, investigator 'fullchain')

Status 2026-12-03: the chain holds. REPO/storyskip.js plays it offline (goalsim = `play()`, runner_sim =
`Runner`) from storyflow.json, which carries these 91 steps plus two walkthrough extras (93; section 7), and the
saves it built loaded in the game: the end of the story from Lab Fees and from the real autosave, and the starts of
chapters 2 to 5 (FLOW.md 'Offline skip, the editor and its load tests'). The planner needed one more rule, R16
(`raceFirst`, section 2). Missions were not played by hand after a skip; which ending is which is still not known.
SP (the research scratch folder) is now H:/GTA6/research-scratch.

Machine form: `research/pso/fullchain.json` (end, 91 steps, choices, gates, postGame, walkthroughCheck).
Programs (scratch folder, `SP/eg/fullchain/`): `goalsim.py` (the player), `lfrun.py` (whole story from Lab Fees),
`altcheck.py` / `altlf.py` (other result codes), `condcheck.py` (flag / token tests flipped), `gatecheck.py` (each pushed
world gate withheld), `tokcheck.py` (simulator vs the live chapter-2 save), `build.py` (writes fullchain.json).
Only steps 1-18 ever ran in game (live 2026-12-02). Everything after is the runner simulator.

## 1. The end of the story

- **Story-complete marker**: `E53DEC41` (fea4e5f0, writes token `eb86f9e1` = joaat FlowChapter5Complete). Path:
  `F729F426` bil_preci "Protective Custody" (5ccd7730, 2 results) -> three "The End of the Road" contents -> `FC6228EF`
  (1-of-2 merge) -> `5C57C0F6` achievement #36399c2c -> `327858D3` -> `26A50420` award #08f523cb -> `CA5E874F` script
  key **"lengthcutscenes"** -> `BBF0E50E` -> `E53DEC41`, and list B of `BBF0E50E` ends holder `B1392FE7` (FlowChapter5
  token `98175b29` goes). Nothing else in the graph reads `eb86f9e1`.
- **Two endings** (the only real story choice at the end): result 0 (option1) -> ending A `79791CD0` #9fd04b65 ->
  `5CBA76FA` #96f9a142 (= joaat "bil_final_b", the only name cracked) -> `90F3F919` #97cd310b; result 1 (option2) ->
  ending B `35697AD2` #14108683 -> `0057BCB7` #f8fb7acc -> `69F1DEC8` #8a13959c. Both are 35d4c724 chains (code 0 each)
  into the same merge. Both reach E53DEC41 in the simulator. Which one the game calls which ending is not known offline
  (all seven contents are titled "The End of the Road"; Protective Custody's text "You laid out all your past crimes for
  Abe").
- **Epilogue**: award `26A50420` also activates `9897C896` (storymission "The End of the Road" #9530ab91) at the same
  moment as the credits key; the story marker does not wait for it. Its completion -> savings-goal texts after 30 s and,
  only if token `1438f539` (completiontag of `5CBA76FA`, i.e. ending A) is present, aftermath content `770BA421`
  #5f93b69a. The chain passes it as step 91.
- `bil_pent` (070c0c9b), `bil_pent_rstr` (de89a4a2), `bil_final` (2ce5451c) name **no** flow content node: they are
  mission-list / text ids. The flow side is the 7 hashes above (brute force of `bil_*_<1-4 chars>` found only bil_final_b).
- Credits: inferred from the key name only (3b9bf9ea waits until a game script sets the key, T3960.s0, poll 1.2 s).

## 2. Method (why not mapdata_deps chain alone)

`mapdata_deps.py SP chain --save ch2v130 --target E53DEC41` (8 min 45 s) gives 66 required content groups. That knock-out
set **misses OR-alternatives**: Slam Dunk waits on Play Nurse OR the unnamed #0f9ed9c2 mission, neither required alone;
skipdrive's plan then stalls at Slam Dunk (reproduced: 3 passes, stall). `goalsim.py` replaces the planner: at every
step it asks the current runner_sim state what the next chain step still needs (AND-join 1868b8dd: all missing inputs;
d65a6753: its N cheapest; else the cheapest input; content result cost 100, world push 1; finished = impossible; token /
flag tests decided from the runner's tokens / flags), then does every world push on that way and ONE content result
(chain order first), like the live driver, and ticks. Added to runner_sim (class HRunner): a dd87b432 holder's token is
removed when the holder is ended. Check against the game: played from Lab Fees through the 18 live results, the
simulator removes exactly the 8 tokens the game removed (01612dbb 093ceff4 2cd889c0 6d955702 7f4e9999 a552585c a9f1591f
b580be59; 0 wrong) and adds 39 of the 42 the game added (missing 2cbfe00d, ba77da31: graph writers the lazy world did not
reach; 954f931d: no graph node writes it) plus 1 extra (1827915e); without the rule 14 extra tokens.
Limitation: `Search.need` memoises results cut by a graph cycle (the exact version is exponential: >10 min), so a goal far
away can look unreachable; the chain steps keep every goal near, and every run below reached the end.
Later (2026-12-02, engine build): rule R16, `raceFirst(G, r, Sr, x, p, done)` in storyskip.js. Before the planner
delivers a result it tries it on a copy of the runner. When the result lets an instant node cancel (list B) a world
node that, firing, would cancel that node in turn, and the world node can fire by world pushes alone (no content
result, no hold, no stateful gate, cost below `C_PASS`), those pushes go first, each at most once. It rests on one
race in the game's saves (keep-v117 .. keep-CHAPTER2: timer B3806E76 and message 1A8666A0 fired and ended BDCE1EA0
before Home Sweet Home; without the rule the texts toward Maritime Disputes die). It cleared 6 of the 12 skiptest
failures of that day. It also fires before Making Gainz (518DFA76) in chapter 5 and end skips, which no game save
shows.

## 3. Results of the simulation

- From the live chapter-2 save (ch2v130): **DONE** in 217 steps, 73 results (68 chain steps + 4 alternatives + epilogue),
  168 world pushes, 0 held / undecodable pushes needed. Ending B (`--code F729F426=1`): DONE, 73 results.
- From Lab Fees (97d0c460): **DONE** in 262 steps, 91 results, 196 pushes; the first 18 results are exactly the live order;
  results 19-91 are identical to the chapter-2 run.
- Every other result code of every multi-result step was played to the end (altcheck): all lead on. The only ones that
  change later content: Protective Custody (ending A / B), Delivery Method (Fully Catered variant BF3459D5 / 8DBD397B),
  Overnight Charges (code 0 also needs flowtask Behind on Payments).
- Every flag / token test met on the way (36: 23 flag tests 8bc1ed56, 13 token tests cda832e2) was flipped one at a time:
  all still reach the end; only flag `3ed6d5fb` (EB104E5E) swaps Ocean Beach 14145070 for its variant E095F276. So no
  script-written flag or token is required to reach the end.
- Guessed branches (runner_sim cannot evaluate): 51F73623 (74a2f7b1, no outputs) and C2C72DE4 (770aec34, only a news
  article): harmless.

Chapter starts (the FlowChapterN holder token is switched on after these results; FlowChapterNComplete tokens at the same
time; the previous holder ends and its token goes):
- ch2: after 553AED00 Discharge Time (step 17; live-confirmed). Token 63f7f2eb on, 01612dbb off, b09393b7 on.
- ch3: after ED45730F clb_meet Welcome to Vice City + script key C37CEC94 (#e8ea63d9) (step 29): 35c1167e on, b3156907 on, 63f7f2eb off.
- ch4: after 14145070 mny_hotel Ocean Beach (step 53): 47b03a5c on, cc9b51b9 on, 35c1167e off.
- ch5: after D56CD134 bil_confr Starting From Zero + script key 3F93FAFB (#a9425678) (step 79): 98175b29 on, 009dfbed on, 47b03a5c off.
- end: step 90 (third ending part) + script key lengthcutscenes: eb86f9e1 on, 98175b29 off. After the end **no**
  FlowChapterN holder token is present (08d17348 f_2b0d6e reads the first present one; what it does with none is not decoded).
Note: the walkthrough opens chapter 3 with clb_meet and chapter 4 with mny_hotel; the flow flips those tokens after them.

## 4. Gates (the heart: what the simulator had to open that the graph does not open by itself)

196 world pushes from Lab Fees; withholding each one in turn (gatecheck) shows 145 cannot be bypassed in the simulator.
An offline save written PAST a gate needs nothing for it in ScriptFlow (the node is gone from the lists); a save that
stops WHILE a gate is in progress needs the game to open it. By kind (pushes / required):

| gate | pushes | required | what a save past it needs / in progress | sure |
|---|---|---|---|---|
| timer (8e38e8ea) | 62 | 52 | nothing / running time after load | high |
| player in area (54beaf53) | 33 | 28 | nothing / the player walks there | high |
| time outside an area (915fdf59) | 9 | 8 | nothing / the player stays out | medium |
| player character (b18b520f) | 2 | 0 | nothing / the save's character | high |
| phone call (2f5a98ef) | 25 | 16 | nothing / delivery (live: 5 calls needed `flow post`) | medium |
| text message (599aa6bd) | 8 | 7 | nothing / delivery (live: texts did not deliver by themselves) | medium |
| text with replies, received (cb534cdb) | 4 | 3 | nothing / delivery | high |
| text conversation (3ebc1e63) | 8 | 1 | nothing / delivery | low |
| conversation pass/fail (5b5fb344) | 2 | 0 | nothing | low |
| **objective (8ea8f71f)** | 15 | 12 | flow nothing; the objective system (T6287) should hold these 12 objectives as complete, else a later node on the same objective waits; records not mapped | medium |
| **script key (3b9bf9ea)** | 15 | 14 | nothing past it; in progress only a game script can set the key (keys are not known to be saved). Live ch1->ch2: keys #dc4fe951 / #105edfc1 were set by the game itself after the skip | medium |
| **heist state (b0e83671)** | 2 | 2 | CC9BC5C2 heisthash=heists_bank (ch3, before Ocean Beach), 0105881D #cd6c768e (ch4, before VCIA Takedown): the heist system's own save state is NOT mapped | low |
| heist approach (28450e1e) | 1 | 0 | a choice (2247C3C6 unlock #958f8412 vs B35ADF01 #2ba56e04), picks the VCIA Takedown variant | low |
| **payment (d07db4dc)** | 2 | 2 | 0D1F10A4 (ch4) and E59E072B (ch5) "Mr. Gonzalez's Fee": the player pays Abe (texts: $150,000 via BuckMe); money / payment record NOT mapped | low |
| token present (04d39f78) | 1 | 0 | 437D1269 waits for token **a737b4c8, which no graph node writes** (a mission script does); bypassed by another input | high |
| undecoded components 1c899472 (3), c35fdab1 amount=5000 (1, live-posted), 1df04884 (1), 3ca0f5d9 (1), time of day 92bae128 (1) | 7 | 0 | none required | - |

Also not opened by the graph: the 52b05455 component (value #e18f4670 not in a service's set, 22 unnamed values) on two
passed contents, CF59487D Island Dreams (passed live without trouble) and 1654C7A8 Dubious Provenance (#16ee207a, not
tested), and on mtl_mud. Restricted executor mode: not evaluable offline, no sign of it in the runs.

What the offline skip must WRITE beside the flow lists (Route S, end save): ContentTags as the simulator ends them (from
Lab Fees +264 / -12; chapter tokens as in section 3; holder rule confirmed 8/8 live); ScriptGameCompletion: 87 of the 91
results have a whitelisted completion id (not: E825169C #0f9ed9c2, hangout #62d1ddec, coa_raid 3e56d9e3, 90F3F919
#97cd310b), stat 702d5a0c = the last one, Discovery 0x80 for each (FLOW.md rules); 6 flags the graph's 933d1311 writers
set (be52001b 19eac814 94939f4a 9124e457 50356a07 62986ac8). NOT derivable offline: what the 73 skipped mission scripts
would write (money, items, contacts, heist states, objective records, script-only tokens like 954f931d / a737b4c8, flags).

## 5. Story choices

- **F729F426 Protective Custody**: ending A (code 0, taken: the default of the chain tool) / ending B (code 1). Only A
  offers aftermath 770BA421 after the epilogue.
- 427A4991 Delivery Method: Fully Catered variant BF3459D5 (0) / 8DBD397B (1).
- Heist approach #cd6c768e (2247C3C6 / B35ADF01, world node, first one wins): VCIA Takedown D734A81D / 10FFCE8D.
- Flag 3ed6d5fb (EB104E5E): Ocean Beach 14145070 / E095F276.
- Variant slots where any one opens the next mission: Play Nurse (E825169C #0f9ed9c2 taken: it is already on offer in the
  chapter-2 save; 8C9868E8 / 898411BC = mtl_check), Checking Out (54204C4D / CFF805D4), Dubious Provenance (4 nodes),
  Crosstown Traffic (C3253109 / 6DA1950F), Fully Catered (3), VCIA Takedown (2), Overnight Charges (65BFF777 / 8B4CA7DE).
- All other multi-result steps: every code leads on with no change of later missions in the simulator.

## 6. Post game (simulator, after the epilogue and 23 rounds in which every waiting world node fired)

578 nodes stay active: 215 content offers (95 of kind 042879f4, 34 discoverable, 28 secret, 20 character missions incl.
the meditations, 15 puzzles, 7 aftermath incl. 770BA421, 3 flowtasks, 2 story: mtl_mud Thrillbillies and #6d9884b6
FDB3F3EC), 103 AND-joins, 55 config selectors, 40 building holders, 11 token holders for good (53521DC5 a75ce0f1,
55716671 959949ef, 57F26A23 b20f25e1, 5A115668 a5bf7bdd, 5BA69E28 7f79717e, 670503AF ecbd8eb2, 7347B10B 6a4404dd,
A7B2B0AB 90a7cd0b, AF4BA761 646a0731, CE21D9E8 157bc6eb, F43E7B01 eb8b660f). Tokens present: b09393b7 b3156907 cc9b51b9
009dfbed eb86f9e1; absent: all five FlowChapterN. Messages 3E9EADD3 / 8BF2367E need FlowChapter5 and never come after.
The real post game will differ by everything the lazy world did not fire (side content the player never touched).

## 7. Against the walkthrough order (missionorder.txt)

- com_mech_intr Moses is no content result in the flow but objective node 79017EDE (8ea8f71f #a6ba36fb), a required
  gate before step 22 (pushed in the simulator; the objective must complete).
- Walkthrough missions the chain does not need: mtl_ambul Ambulance Chaser, mtl_check Play Nurse
  (one of three alternatives), bil_red Caught Slipping (plus int_prolo / int_cred / int_chase / com_kbos_shop, done
  before Lab Fees).
  Later (2026-12-02, engine build): storyflow.json's chain has mtl_ambul (before Girls' Trip) and bil_red (after
  Credit Check) as extra steps (research/pso/storyflow_build.py `EXTRAS`): without them the skip let Ambulance Chaser
  time out into its aftermath version and Caught Slipping's window close. The planner passes them when reachable.
- Chain steps the walkthrough lacks: Pipework, Down to Earth, Overnight Charges, flowtask Just Moved In, storymission
  #0f9ed9c2 (E825169C), flowtask Behind on Payments, Here Kitty Kitty, Car Service, hangout #62d1ddec (6D872CB6).

## 8. Checked / not checked

Checked: both chains computed by mapdata_deps (Lab Fees: 84 groups = the 18 live + the 66 from chapter 2, same names);
skipdrive-style plan stalls at Slam Dunk (so the knock-out set alone is not enough); goalsim reaches E53DEC41 from both
saves and with both endings; first 18 results = live order; holder-token rule against the live chapter-2 save (8/8
removals, 39/42 additions); every alternative code, every flag / token decision and every pushed gate tested by replay.
Not checked: anything in game after step 18; whether the real game starts later missions by itself when they come on
(as Building a Life / Home Sweet Home / Discharge Time / mtl_wake did: the live burst would be needed again); the
heist / payment / objective systems' own save data; which ending is which; post-game behaviour with no FlowChapter
token; components the simulator cannot evaluate (52b05455, 3ca0f5d9, 1c899472, 1df04884, c35fdab1, restricted mode).
Every result above is runner_sim's model, whose live score so far is 34/35 removals and the 18-result chapter-2 run.
Later (2026-12-03): saves built on this chain loaded in the game (status above). At load the first mission of
chapter 4 (Another Life) started by itself every time, and Bird in the Hand (chapter 5) once; on a skipped chapter-3
save one more result (Dealer's Choice, `flow pass`) was given live and the story went on. Still not checked: playing
on by hand after a skip, the heist / payment / objective data, which ending is which, the post game.

## 9. The 91 steps (from Lab Fees; ch = chapter at the time of the result; gates = world pushes since the previous result, required ones in brackets, non-world kinds named)

| n | node | id | title | kind | ch | code | other codes | source | gates before (required in sim) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | BE16EF50 | com_kbos_colat | Unwanted Attention | contactmission | 1 | 0 | - | live |  |
| 2 | 3A0F4AB6 |  | Pipework | contactmission | 1 | 0 | - | live |  |
| 3 | 8D1D5CB9 | com_kbos_radr | Hey Arnold! | contactmission | 1 | 0 | opt2 ok | live | 5 (5): phone call |
| 4 | CF59487D | csc_trh_chart | Island Dreams | charactermission | 1 | 0 | - | live |  |
| 5 | 2BDCBCCF | com_sfh_mvfn | Feng Shui | storymission | 1 | 0 | - | live | 1 (1): text message |
| 6 | 82F71C77 |  | Coming Home | storymission | 1 | 0 | - | live | 3 (0) |
| 7 | 286E9662 | int_bank | Buck Me | storymission | 1 | 0 | - | live |  |
| 8 | 018E507B |  | Down to Earth | contactmission | 1 | 0 | - | live | 1 (0) |
| 9 | EA7EAE22 | int_plnsh | Clear Skies | storymission | 1 | 0 | opt2 ok | live | 5 (5): phone call, text message |
| 10 | 9958F01A | com_sfh_fltpk | Building a Life | contactmission | 1 | 0 | - | live |  |
| 11 | CD5BE500 | bil_fun | Day Release | storymission | 1 | 0 | - | live | 3 (3): text with replies |
| 12 | 8A13EAEB | int_air | Swamped | storymission | 1 | 0 | opt2 ok | live | 4 (4): objective, phone call |
| 13 | C0247E09 | com_kbos_clean | Don Gone | contactmission | 1 | 0 | opt2 ok | live | 1 (0) |
| 14 | 25012A4D | ho_par_keyco | Recalibration | storymission | 1 | 0 | - | live | 2 (2): phone call |
| 15 | C86B8CD3 |  | Tourist Trap | storymission | 1 | 0 | - | live |  |
| 16 | 9FD70CAD | bil_house | Home Sweet Home | storymission | 1 | 0 | opt2 ok | live |  |
| 17 | 553AED00 | bil_wheel | Discharge Time | storymission | 1 | 0 | - | live |  |
| 18 | A03CE927 | mtl_wake | What's in the Bag? | storymission | 2 | 0 | - | live | 2 (2): script key |
| 19 | 65BFF777 |  | Overnight Charges | contactmission | 2 | 0 | opt2 ok | chain | 1 (1): script key |
| 20 | 2ED28E2C |  | Just Moved In | flowtask | 2 | 0 | - | chain |  |
| 21 | 33EE17F7 | mtl_drive | Girls' Trip | storymission | 2 | 0 | - | chain | 3 (3): objective, script key |
| 22 | E825169C |  | #0f9ed9c2 | storymission | 2 | 0 | - | alt-input | 1 (1): objective |
| 23 | 2485051D | mtl_pain | Slam Dunk | storymission | 2 | 0 | - | chain | 2 (0) |
| 24 | 0EA3EE18 |  | Behind on Payments | flowtask | 2 | 0 | - | alt-input | 2 (0) |
| 25 | 2C0933CE | mtl_mont | Breakfast Run | storymission | 2 | 0 | opt2 ok, opt3 ok | chain | 4 (1): phone call |
| 26 | A0E1218E | ho_par_frint | Coffee Break | storymission | 2 | 0 | - | chain |  |
| 27 | AF9FDBBE | mtl_cont | Afternoon Delight | storymission | 2 | 0 | opt2 ok | chain | 7 (4): objective, phone call, script key |
| 28 | 54204C4D |  | Checking Out | storymission | 2 | 0 | - | chain | 4 (2) |
| 29 | ED45730F | clb_meet | Welcome to Vice City | storymission | 2 | 0 | - | chain | 1 (1): script key |
| 30 | B2150F00 | clb_deal | Dealer's Choice | storymission | 3 | 0 | opt2 ok, opt3 ok | chain |  |
| 31 | 1654C7A8 |  | Dubious Provenance | storymission | 3 | 0 | opt2 ok | chain | 1 (0) |
| 32 | 6BECA975 | csc_mom_flip | Mami Knows Best | charactermission | 3 | 0 | - | chain |  |
| 33 | 3F7D2082 | com_cbo_cbint | Boobie Time | contactmission | 3 | 0 | - | chain | 4 (2) |
| 34 | D0D962A8 | com_deal_intr | Tyrone | contactmission | 3 | 0 | - | chain | 2 (1) |
| 35 | 2AEA11A4 | rob_veh | Meet the Heders | storymission | 3 | 0 | - | chain | 3 (0) |
| 36 | DC43C745 |  | Here, Kitty Kitty | contactmission | 3 | 0 | - | chain |  |
| 37 | 2A54BD24 |  | Car Service | contactmission | 3 | 0 | - | chain | 2 (2): text message |
| 38 | 10BB0C98 | rob_drive | First Impressions | storymission | 3 | 0 | - | chain | 3 (3) |
| 39 | 180036EA | clb_scuff | Top Billing | storymission | 3 | 0 | - | chain | 2 (2) |
| 40 | C3253109 |  | Crosstown Traffic | storymission | 3 | 0 | - | chain | 3 (2) |
| 41 | 85AD5E13 | rob_bank | Credit Check | storymission | 3 | 0 | opt2 ok, opt3 ok | chain | 1 (1) |
| 42 | 3CF5D21B | clb_steal | Ride or Die | storymission | 3 | 0 | opt2 ok | chain | 7 (4) |
| 43 | C7C740D8 | ban_setup | Sinfrontera National Bank | storymission | 3 | 0 | - | chain | 3 (3): script key |
| 44 | FA81A355 | ban_rescu | Security Expert | storymission | 3 | 0 | - | chain |  |
| 45 | 8E675A9F | ban_explo | Company Property | storymission | 3 | 0 | opt2 ok, opt3 ok | chain |  |
| 46 | 8A7DD197 | ban_safe | Safe Word | storymission | 3 | 0 | opt2 ok | chain | 1 (0) |
| 47 | 685239C0 | ban_carte | The Missing Link | storymission | 3 | 0 | opt2 ok, opt3 ok | chain | 1 (1) |
| 48 | 1541778F | clb_video | Cooties | storymission | 3 | 0 | - | chain | 2 (2) |
| 49 | 1C44A526 | csc_mom_msevn | South Leonida Real Estate | charactermission | 3 | 0 | - | chain | 3 (3): phone call |
| 50 | 85EB6AB9 | ban_pkbmb | Hidden Charges | storymission | 3 | 0 | - | chain | 2 (2) |
| 51 | AAAC9F8A | clb_tower | Bricked Up | storymission | 3 | 0 | opt2 ok | chain | 3 (2) |
| 52 | B90DD244 | ban_final | The Cartel Heist | storymission | 3 | 0 | opt2 ok, opt3 ok, opt4 ok, opt5 ok | chain | 2 (2): script key |
| 53 | 14145070 | mny_hotel | Ocean Beach | storymission | 3 | 0 | - | alt-input | 2 (2): heist state, script key |
| 54 | F43E37C2 | sfh_taxi | Another Life | storymission | 4 | 0 | - | chain |  |
| 55 | 6D872CB6 |  | #62d1ddec | hangout | 4 | 0 | opt2 ok | chain |  |
| 56 | 3515AEE3 | csc_dig_data | Lawyer Up | charactermission | 4 | 0 | - | chain |  |
| 57 | 9545B768 | air_tail | Heavy Lifting | storymission | 4 | 0 | - | chain | 3 (2) |
| 58 | 5B2FAC83 | mny_car | Company Cars | storymission | 4 | 0 | opt2 ok | chain | 1 (1) |
| 59 | A898E844 | mny_party | Party Hard | storymission | 4 | 0 | - | chain | 3 (2) |
| 60 | D897FCC6 | clb_heli | Photo/Shoot | storymission | 4 | 0 | - | chain | 1 (1) |
| 61 | F4E396F2 | air_train | Making Gainz | storymission | 4 | 0 | - | chain | 28 (23): objective, payment d07db4dc, phone call, script key, text conversation, text message, text with replies |
| 62 | 86241177 | com_up_bbwor | Blood Sweat and Gear | contactmission | 4 | 0 | opt2 ok | chain |  |
| 63 | C4006BED | clb_promo | Watch It | storymission | 4 | 0 | opt2 ok | chain | 4 (4): phone call |
| 64 | 20AEA9DC | air_scope | Too Much Baggage | storymission | 4 | 0 | - | chain | 2 (2): phone call |
| 65 | F6CC073B | mny_escrt | Adventures in Babysitting | storymission | 4 | 0 | - | chain | 4 (3): phone call |
| 66 | 877CB7AC | air_bus | Amateur Hour | storymission | 4 | 0 | - | chain | 2 (2) |
| 67 | AFDA6AF7 | air_beach | Cash Injections | storymission | 4 | 0 | - | chain | 3 (2): text message |
| 68 | E6700EEA | clb_evi | Fresh Evidence | storymission | 4 | 0 | - | chain | 3 (3): text with replies |
| 69 | A6757BD6 | air_gang | Dirty Work | storymission | 4 | 0 | - | chain | 4 (4): text message |
| 70 | 7D77DE74 | mny_kidnp | Child's Play | storymission | 4 | 0 | - | alt-input | 3 (2): phone call |
| 71 | BAC3B1A5 | air_truck | Power Play | storymission | 4 | 0 | opt2 ok | chain | 2 (2): phone call |
| 72 | 1FDF224F | air_drone | Close Surveillance | storymission | 4 | 0 | - | chain |  |
| 73 | 427A4991 | air_hack | Delivery Method | storymission | 4 | 0 | opt2 ok | chain |  |
| 74 | 23DCA5C3 | air_recru | Team Building | storymission | 4 | 0 | - | chain | 1 (1) |
| 75 | BF3459D5 |  | Fully Catered | storymission | 4 | 0 | - | chain | 4 (4): text message |
| 76 | E187592C | clb_party | Headliners | storymission | 4 | 0 | opt2 ok, opt3 ok | chain | 7 (5): phone call |
| 77 | D734A81D |  | VCIA Takedown | storymission | 4 | 0 | - | chain | 3 (2) |
| 78 | 905FCFFC | rob_death | Sunset | storymission | 4 | 0 | - | chain | 10 (5): heist state, phone call, script key |
| 79 | D56CD134 | bil_confr | Starting From Zero | storymission | 4 | 0 | - | chain |  |
| 80 | 5D9F71F5 | coa_helis | Bird in the Hand | storymission | 5 | 0 | - | chain | 1 (1): script key |
| 81 | 12D68F90 | bil_boss | Taking Liberties | storymission | 5 | 0 | - | chain |  |
| 82 | D737BF42 | bil_preg | VC Baby | storymission | 5 | 0 | opt2 ok | chain |  |
| 83 | 531D79BB | coa_dog | Doggie Bag | storymission | 5 | 0 | - | chain |  |
| 84 | 2D95FB88 | coa_ship | Operation Savage Glory | storymission | 5 | 0 | - | chain |  |
| 85 | 807C964B | coa_raid | Operation Savage Glory | storymission | 5 | 0 | - | chain |  |
| 86 | A03CAEC5 | bil_law | Honest Abe | storymission | 5 | 0 | - | chain | 1 (1): script key |
| 87 | F729F426 | bil_preci | Protective Custody | storymission | 5 | 0 | opt2 ok | chain | 6 (3): payment d07db4dc |
| 88 | 79791CD0 |  | The End of the Road [ending A part 1] | storymission | 5 | 0 | - | chain |  |
| 89 | 5CBA76FA |  | The End of the Road [ending A part 2] | storymission | 5 | 0 | - | chain |  |
| 90 | 90F3F919 |  | The End of the Road [ending A part 3] | storymission | 5 | 0 | - | chain |  |
| 91 | 9897C896 |  | The End of the Road [epilogue] | storymission | 5 | 0 | - | epilogue | 1 (1): script key |

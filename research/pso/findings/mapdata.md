# mapdata: the story dependency graph, and what has to happen between Lab Fees and chapter 2

Status 2026-12-03: confirmed in the game: the 17 results of section 3, delivered live with 'flow pass' on 2026-12-02,
put mtl_wake A03CE927 on offer (FLOW.md 'Live tests 2026-12-02'). The knock-out chain does not reach the end of the
story (it misses OR-alternatives, fullchain.md 2); fullchain.md's goalsim, now `play()` in REPO/storyskip.js, replaced
it for the skip. Section 6's last limit does not apply to the live run: 'flow pass' writes completions and tokens.
SP (the research scratch folder) is now H:/GTA6/research-scratch.

Offline only (exe, script programs, extracted data, the four dumped saves). Nothing was run in the game.
SP = scratch folder, REPO = save editor repo, W = SP/wf1/mapdata. Date: 2026-12-02. Build 1.0.2.1.

## 0. Results

1. From the Lab Fees save, **17 content results are required, and they are enough** to activate A03CE927
   (mtl_wake "What's in the Bag?"). Two independent tests agree:
   - the abstract model (section 2): removing any one of the 17 makes A03CE927 unreachable;
   - a concrete replay with the exact runner rules of `structure_sim.py` (list-B terminations, finished list,
     joins, merge thresholds; conditions evaluated from the save's tokens and flags). Completing only these 17
     (option1 or completed) and letting every gate, timer and message node open activates A03CE927 after 37
     rounds. Leaving out any one of the 17 means A03CE927 never activates (17 of 17). Choosing option2 on the five
     "any result" missions also reaches it.
2. The chain (section 3) is the walkthrough order of lead L11 for chapter 1. There is one exception:
   "Clean Up After Donnie" is not in the flow graph at all.
3. `REPO/research/pso/storydeps.json` covers all 266 mission content nodes (storymission / contactmission /
   charactermission / flowtask, content node types 35d4c724 / 5ccd7730 / 16a2ba4b / 3a48571f / b5dacfe6). For each
   node it lists the required content (with the required result port), its direct mission requirements, the
   required condition outcomes, and the gates / waits, all counted from New Game. All 266 are reachable.
4. Real saves: in the three transitions Gone Fishing -> Gear Up -> Just a Scratch -> Lab Fees, every newly
   active node can be reached using only the content results that happened between the two saves. The check
   found 0 disagreements. Its weakness is described in section 5.
5. Tokens: 24 of the 39 tokens that cda832e2 nodes test, and 48 of the 49 flags that 8bc1ed56 nodes test, are
   written by **no** node of the graph. So they are set from outside the flow. This is proven for token c7dabc96
   (section 5). No token or flag condition is individually required on the Lab Fees -> mtl_wake chain, and the
   concrete replay reached the target with every outside token and flag left unset.

## 1. Data and tools

- Graph links and node types come from SP/a47.json (they are correct there). Properties come from
  SP/wf1/branch/props.json (the corrected stores, lead L5). Node -> content (name hash, kind) comes from
  SP/wf1/branch/guidinfo.json (lead L3). Titles come from REPO/missiontext.json, then SP/alltext.pkl.
- The earlier attempt's `missionmap.json` (built by `mapdata_build.py` from its own column decoder W/cols.json
  and W/zdatb.json) agrees with the branch GUID table. All 266 of its content nodes have the same name hash in
  guidinfo.json. guidinfo.json has 5 more mission-kind nodes, which are not of the five content node types.
- New tool: `REPO/research/pso/mapdata_deps.py` (stdlib only). It runs from SP (`cd SP`), and every command
  takes SP as its first argument:
  - `python -I mapdata_deps.py <SP> all` writes storydeps.json (about 8 min, about 6,600 reachability runs);
  - `python -I mapdata_deps.py <SP> chain` builds the Lab Fees -> A03CE927 chain into W/chain_lf.json (30 s);
  - `python -I mapdata_deps.py <SP> sim [--prefer option2]` runs the concrete replay of that chain (1 s);
  - `python -I mapdata_deps.py <SP> check` runs the save transitions (20 s);
  - `python -I mapdata_deps.py <SP> selftest` runs the self-check.

## 2. Model (abstract reachability, "can it ever fire")

- An event is (node, port). It activates every list-A target. List-B terminations are ignored in this model,
  so it can only miss requirements, never invent them. The concrete replay does apply list-B terminations.
- A node activates when the number of distinct incoming list-A events that fired reaches its need:
  - 1868b8dd: node field #b5184450;
  - d65a6753: ced85689 (default 1);
  - every other type: 1.
  
  Nodes in the save's finished list never activate. With a save, an active join or merge starts with its saved
  ActivationCount.
- Ports that can fire:
  - content nodes: any result;
  - 587765de: none;
  - 8bc1ed56 (flag e9806307): option2 if the flag can be true, option1 if it can be false;
  - cda832e2 (token 6e4a88bf): option2 if the token can be present, option1 always;
  - every other node: all linked ports. So gates with components are assumed to open.
- Token writers:
  - content result tokens: 6b2d33c9 on any result, dffe57d6 / d8d93120 / 320f66aa / b071b9a5 / 6f85d81e on
    results 1..5;
  - fea4e5f0 nodes (6e4a88bf) when they activate;
  - dd87b432 (7bf6dc5f) as a GUESS writer.
  
  Flag writers are 933d1311 / 9228d3ca (GUESS). Tokens and flags with no graph writer are treated as settable
  from outside; `--strict` turns this off. With `--strict`, only 13,102 of 13,339 nodes are reachable from New
  Game; without it, all 13,339 are.
- Required means: blocking that one thing (a content group, all its nodes; one result port of the group; or one
  non-content event) makes every node of the target unreachable. Content nodes with the same title form one
  group, because of variants: "Coming Home" = 82F71C77 + 76020812, and "Tourist Trap" = C86B8CD3 + 57992DCC.
  Merges with threshold 1 let either variant through.

## 3. The chain: Lab Fees save (97d0c460) -> A03CE927 mtl_wake

The gates column lists the required non-content events that lie after the step's own prerequisites, so each
must happen before that content activates. Joins and merges are left out. In that column:
- a46faa0e [x] is a gate with components (timer, player in area, game clock, other);
- "text w/ replies" is cb534cdb, whose port `received` means the message is delivered;
- "one-way text" is 599aa6bd;
- "social post" is b72f3453;
- 2f5a98ef is a waiting type that is not decoded.

The meanings of these message types come from the other agents' findings. They are not re-checked here.

| # | content | node(s) | required result | after | gates before it |
|---|---|---|---|---|---|
| 1 | com_kbos_colat "Unwanted Attention" | BE16EF50 (waiting in save) | completed | (Lab Fees state) | - |
| 2 | "Pipework" | 3A0F4AB6 (waiting in save) | completed | (Lab Fees state) | - |
| 3 | com_kbos_radr "Hey Arnold!" | 8D1D5CB9 | any result | Pipework, Unwanted Attention | 07E6B3AB [player in area]; D55E735E [timer]; 5A301667 [player in area]; 8D9D1980 text w/ replies: received; 543FD97B [timer]; 792CF635 2f5a98ef: continue |
| 4 | com_sfh_mvfn "Feng Shui" | 2BDCBCCF | completed | Hey Arnold! | 0F6F5FC9 one-way text [915fdf59] |
| 5 | csc_trh_chart "Island Dreams" | CF59487D | completed | Hey Arnold! | - |
| 6 | "Coming Home" (int_priso) | 82F71C77 or 76020812 | completed | Feng Shui | - |
| 7 | int_bank "Buck Me" | 286E9662 | completed | Coming Home | - |
| 8 | "Down to Earth" | 018E507B | completed | Buck Me | 070FC0CB text w/ replies: received |
| 9 | int_plnsh "Clear Skies" | EA7EAE22 | any result | Down to Earth | B875D9D1 [player in area]; 51E668B0 [player in area]; D37756D1 [timer]; 8C4606E0 2f5a98ef; EEAD7914 one-way text [timer] |
| 10 | bil_fun "Day Release" | CD5BE500 | completed | Down to Earth | 4000FDE7 [area, area]; DD1925DC [timer]; 08842867 text w/ replies [area, area]: received |
| 11 | com_sfh_fltpk "Building a Life" | 9958F01A | completed | Clear Skies | - |
| 12 | int_air "Swamped" | 8A13EAEB | any result | Day Release, Building a Life | 26120B44 [player in area]; 3B17C66B [timer]; 4C18E7C4 2f5a98ef; 7547991E social post |
| 13 | com_kbos_clean "Don Gone" | C0247E09 | any result | Swamped | 34A90A26 social post |
| 14 | ho_par_keyco "Recalibration" | 25012A4D | completed | Don Gone, Island Dreams | 773FD84B [915fdf59]; 33EB62F0 2f5a98ef |
| 15 | "Tourist Trap" (bil_pick) | C86B8CD3 or 57992DCC | completed | Recalibration | - |
| 16 | bil_house "Home Sweet Home" | 9FD70CAD | any result | Tourist Trap | - |
| 17 | bil_wheel "Discharge Time" | 553AED00 | completed | Home Sweet Home | - |
| -> | **A03CE927 mtl_wake "What's in the Bag?" activates** | | | Discharge Time | - |

- Flags and tokens: no 8bc1ed56 or cda832e2 outcome is individually required on this chain, in either the
  abstract or the concrete test. The replay wrote 102 new tokens on the way (content result tokens and fea4e5f0).
  The full list is not reproduced here.
- Full data, including the joins and merges: W/chain_lf.json (`steps[].gates_before`).
- From New Game, storydeps.json gives mtl_wake 23 required groups:
  - the 17 above;
  - Prologue int_prolo and int_cred;
  - Gone Fishing (any result);
  - Gear Up (flowtask 5cb7db5c, any result; it has no title text, hence the hash);
  - Just a Scratch (any result);
  - Lab Fees (any result).
  
  Direct requirements:
  - Hey Arnold!: Lab Fees, Unwanted Attention, Pipework;
  - Feng Shui: Gear Up (5cb7db5c), Hey Arnold!;
  - Swamped: Day Release, Building a Life and Just a Scratch, all three direct. The earlier attempt found the
    same.

## 4. Against the walkthrough (lead L11, findings/web_order.txt)

| walkthrough | graph | verdict |
|---|---|---|
| Gone Fishing unlocks Gear Up, Just a Scratch, Lab Fees, Unwanted Attention together | All four have Gone Fishing as their only direct mission requirement (storydeps). All four are waiting together in the Gone Fishing save (941FF956, 1F918674, AA6777D0, BE16EF50) | agrees |
| Pipework follows Lab Fees | Pipework 3A0F4AB6 <- gate 9D546259 <- merge D3EA08DD (threshold 1), whose inputs are Lab Fees (either result, via merge 29F527AD) **or** join A8A963D9 (Unwanted Attention branch + more). From New Game its only required mission is Gone Fishing | agrees as one of two routes. Not a strict requirement; in the player's save it came from Lab Fees |
| Hey Arnold! needs the early ones (sources differ) | needs Lab Fees, Unwanted Attention, Pipework; not Gear Up or Just a Scratch | specifies the vague source |
| Island Dreams, Feng Shui, Coming Home | Island Dreams and Feng Shui both only after Hey Arnold!; Coming Home after Feng Shui; Island Dreams is needed only later, for Recalibration | agrees (order free) |
| Buck Me and Clean Up After Donnie together; Down to Earth needs both | Down to Earth needs only Buck Me. No content record, node property or message entry carries "Clean Up After Donnie" (text key 063d968f; searched props.json values, W/zdatb.json, m52.json) | **disagrees**. Possibly part of Buck Me's own content or of the gates after it, such as join 2BB4138B (10 inputs, all fed by Buck Me's completion) and message 070FC0CB. Not resolved |
| Day Release and Clear Skies together; Building a Life right after Clear Skies | both after Down to Earth; Building a Life after Clear Skies | agrees |
| Swamped, Don Gone, Recalibration, Tourist Trap, Home Sweet Home, Discharge Time, then mtl_wake | the same order; Recalibration also needs Island Dreams | agrees |

## 5. Against the real saves (`mapdata_deps.py <SP> check`)

| transition | content finished in between | newly active nodes not reachable with only those results |
|---|---|---|
| Gone Fishing -> Gear Up | 941FF956 Gear Up | 0 of 6 |
| Gear Up -> Just a Scratch | 1F918674 Just a Scratch, 91AF3F93 aftermath | 0 of 2 |
| Just a Scratch -> Lab Fees | AA6777D0 Lab Fees | 0 of 27; the newly active mission node 3A0F4AB6 Pipework is consistent |

How the check works: from the earlier save, every content node that is still waiting in the later save is
blocked, and every node newly active in the later save must be reachable. A join counts as reached once one of
its inputs fired.

Disagreements that were explained:
- Before the outside-token rule existed, A7517504 (cb534cdb [timer]) in the Gear Up save could not be
  explained. Its path is Gear Up 941FF956 -> merge 13153CBB -> content 8FFEEA42 (kind 042879f4) -> token test
  F2111A63 option2 (token c7dabc96) -> A7517504. Token c7dabc96 is new in the Gear Up save, but no node property
  anywhere in the graph holds that value except the test itself. So the content script (or the game) wrote it.
  Three more new tokens in that save (1ef87d70, 41052e0c, 598568a8) have no graph writer either.
- The newly active joins F73A481E, 4FE665EC, 52E01AC6 and 15BAB540 appear in the save with ActivationCount below
  their need, so they are partly filled. That is not a disagreement.

Weakness of the check: it only tests that what appeared could appear. It does not test that everything the rules
predict did appear. Instant nodes that fire between two saves leave no trace, so missing predictions cannot be
seen.

## 6. Limits

- The concrete replay posts the first linked port among continue / received / read / pass / completed on
  every waiting non-content node. That means the world is assumed to cooperate: every timer runs out, every area
  is entered, every message is delivered. Which ports 2f5a98ef and the gates' components (915fdf59, 1d7e06dc)
  really need is not decoded.
- Gates with components are assumed to open. Clock gates (1bb642a2) can require a time of day.
- The "any result" verdicts come from the model. The replay checked option1 for all five and option2 for all five,
  not mixed choices.
- Variants: "Coming Home" and "Tourist Trap" each have two content nodes with different name hashes. Which one
  the game uses (Jason or Lucia, or another condition) is not known. The replay completed the first one that was
  active: 82F71C77 and C86B8CD3.
- Using these results to jump: a bare PostNodeEvent on a content node skips the completion id and the result
  tokens (branch.md section 9). The replay credits result tokens only because the model writes them; the game
  would not.

## 7. Files

- REPO/research/pso/mapdata_deps.py (new): the model, storydeps, the chain, the replay and the check.
- REPO/research/pso/storydeps.json (new): 266 mission nodes.
- W/chain_lf.json: the chain with every required event, including joins and merges. W/all.log: the run log.
- From the earlier attempt, kept: mapdata_build.py and missionmap.json (completion id -> title, kind, flow nodes).
  Also mapdata_cols.py, mapdata_pso.py, mapdata_text.py, mapdata_zdatb.py and the outputs in W. W/chain.txt is
  the earlier, cruder dependency report. It does not group variants, ignores conditions, and its gate lists
  include instant nodes; it is replaced by this file.

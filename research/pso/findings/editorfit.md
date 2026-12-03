# editorfit: putting the story skip into the browser editor and a Node CLI (2026-12-02)

Status 2026-12-03: built on this plan and deployed (REPO commit a019ede; the page's Missions tab). Engine A was
taken as recommended, but its planner is fullchain.md's goalsim, not skipdrive's lazy planner, and the chain comes
from fullchain.json, not from storydeps. The data script is research/pso/storyflow_build.py. Section 6 (added) says
what the page does now and what of sections 2-5 was built or dropped; the load tests are in FLOW.md 'Offline skip,
the editor and its load tests'. SP (the research scratch folder) is now H:/GTA6/research-scratch.

Question: how does the story skip (every mission in flow order, its state, "skip story to here") go into
`build/editor.html` as one implementation that a CLI shares? Measured on the six real saves; nothing was written
outside `SP/eg/editorfit/` and this file. Scripts: `SP/eg/editorfit/cmp.js` (candidates vs real saves),
`simcmp.py` and `endrun.py` (engine A from real saves), `jumpstates.json` (engine B, every story target).

## 1. Engine choice (measured)

### Faithfulness against the game's own chapter 2 save (keep-CHAPTER2-v130; v128-1543 and v132 are identical in every story field)

Set overlap per story field: common / candidate size vs real size, Jaccard.

| state | in progress (real 468) | finished (real 363) | tokens (real 72) | completions (real 31) |
|---|---|---|---|---|
| candidate `play` (mkch2, structure_sim + mapdata cmd_sim, loaded today) | 197/321, 0.333 | 352/714, 0.486 | 61/109, 0.508 | 27/27 |
| candidate `jump` (mkch2, jump model, loaded today) | 371/530, 0.592 | 342/556, 0.593 | 53/58, 0.688 | 27/27 |
| **engine A** = runner_sim (R1-R15) + skipdrive's lazy planner, from Lab Fees, 17 passes + 39 world posts, then mtl_wake passed | 402/457, **0.769** | 328/328, **0.904** | 66/88, 0.702 | (writer as mkch2) |
| engine A from v117 "Down to Earth" (9 passes, 14 posts; target not passed) | 430/461, 0.862 | 345/345, 0.950 | 66/79, 0.776 | |
| engine A from v127 "Recalibration" (3 passes, 2 posts) + mtl_wake passed | 450/463, **0.936** | 357/357, **0.983** | 68/75, 0.861 | |
| engine A from v128 "Home Sweet Home" (1 pass, 2 posts; target not passed) | 432/549, 0.738 | 359/360, 0.986 | 66/75, 0.815 | |

- Activation count and fired mask agree on every common node (385/387 from Lab Fees, 100% from the others).
- Engine A's finished list holds nothing wrong: the gap is nodes the real game finished that the model did not.
  Its errors are missing world activity: nodes the game moved by itself or because of the mission scripts. v128 was
  saved with Home Sweet Home's mission nodes live (125 nodes the game removed, the model removed 9).
- No engine reproduces the real save exactly. The game's own state is not a single exact target either. After loading
  `play` the game itself moved to 377/730, and after `jump` to 501/556 (FLOW.md). Both loaded and resumed, so the load
  path tolerates this much difference. Playing on from such a save is untested.
- Completions: both candidates miss 4 of the real 31. Three are completions the game wrote by itself (e48c934a eab842ac
  0094c57a, FLOW.md) and one is 3c9b93b4 (mtl_wake, not passed in the candidates). Engine A must add the completion
  of every content it passes, filtered by `wf1/ch2entry/completion_filter.json` (R15, 132 ids). The game's own
  self-completions remain a known gap.

### Size (as it would sit in the page)

| | raw JSON | deflate | deflate + base64 | gzip of whole page |
|---|---|---|---|---|
| page today (`build/editor.html`, of which wbsign.js 1.17 MB) | 1,775,054 | | | 643,802 |
| engine A blob: 13,339 nodes by index, 21,351 links, types, 13 ports, the 15 node properties and 4 component properties the sims read, content name/kind, behaviour table, completion filter | 748,900 | 219,379 | 292,508 | page + blob 863,218 (+219 KB) |
| of that: the raw 32-bit node ids alone | 143,275 | 63,040 | | |
| engine B: jump-model states for the 100 story-mission targets only (lists only; no chapters, no tokens) | 3,041,182 | 958,693 | 1,278,260 | |
| storydeps.json (for the order and "waits for"), before compaction | 1,026,025 | 46,713 | | |

Engine B is 4.4x larger for less than A covers, and it still needs the save writer. A plain JSON embed of A (the
`/*NAME*/` pattern mkeditor.py already uses) gives a 2.5 MB file and 863 KB of HTTP gzip. Base64 + `DecompressionStream`
would save about 450 KB of disk and nothing on the wire: not worth the code. The build has no size limit. mkeditor.py
string-replaces into one file, and the page is already 1.8 MB.

### Code and speed

- Engine A at run time: runner_sim's Runner (about 150 lines of Python: post / tick / propagate / activate / event /
  cancel / behaviours), skipdrive's plan / on_path / path_port / apply_line (about 80), and the save writer from mkch2
  `target()` + `apply()` (about 90). Estimate: about 450 lines of JS. The simulation itself is under 1 s in Python for
  Lab Fees to chapter 2.
- What does NOT port: `mapdata_deps.chain_doc` (the "required" knock-out analysis behind `skipdrive.chain_steps`).
  It takes 22.3 s in Python from Lab Fees to mtl_wake and 0.8 s from v127. To the end of the story it is far too
  slow for a page (see the end test above). Replace it with a build-time chain: one ordered list of
  (content node, result code) from New Game to every target, made by the generator from `storydeps.json`
  (`mapdata_deps.py all`). At run time the chain to a target = that list's steps that the target requires and the
  save has not done yet. Steps count as done when their content node is finished or their completion id is recorded.
- Engine B at run time: about 120 lines (replace lists + the same writer). jump_plan stays Python at build time
  (15.1 s for all 100 story targets, 0 failures). But it REPLACES the lists (as the game's jump does), so the player's
  side progress in the flow is dropped. It also scores lower on the only ground truth.

### End-of-story test of engine A (offline, `SP/eg/editorfit/endrun2.py` / `endrun3.py`)

From v127 "Recalibration" to The End of the Road (35697AD2). The chain was taken from storydeps `required_content`:
87 titles, 66 not done in the save, ordered by requirement count. Done = node finished or completion recorded.
- Required steps only: STOP after 7 passes (into chapter 2). The next step, Slam Dunk, waits behind content that is
  not "required" because it is one of several alternatives (E825169C, an unnamed story mission 0f9ed9c2).
- Also passing any active content on the path to the next step: **45 passes and 142 world posts, through chapters 2
  and 3 into chapter 4** (Ocean Beach, The Cartel Heist, Another Life, Heavy Lifting). It then STOPs at Photo/Shoot
  D897FCC6. Four AND-joins (27B88B95 5A27DDA0 D15FA5FF E7A66E32, counts 1/10, 3/4, 2/3) wait for relays
  (a46faa0e) whose upstream content the walk never reached. Simulation time 0.1 s.
- So the engine and its data are not the blocker for "end of story". The chain is: it must hold the alternatives and
  the AND-join inputs, not only the knock-out "required" set. That is the full-chain investigation's job. Its output
  (an ordered (node, code) list per target) is exactly what the blob carries.
- `mapdata_deps.chain_doc` from v127 to the end did not finish within its 590 s cap (Python). That confirms it cannot
  run in the page.

**Recommendation: engine A (runner + lazy planner on the user's own save, chain from build time). No B fallback in
the page.** B costs 1 MB of data and is less faithful. Keep `jump_plan.py` as an offline cross-check only.

## 2. Shared module: `REPO/storyskip.js`

No Node or DOM: plain functions, UMD tail like savecore.tmpl.js (`if (typeof module !== 'undefined') module.exports = StorySkip`).
Inputs are the 82 block TEXTS (what `STORY.c.jsav.entries[k].text` / `Doc.result()` hold) keyed by block hash hex.
The module edits only these blocks: ScriptFlow d9851844, ScriptGameCompletion 5299e475, ContentTags 8496351d,
Discovery 940e954d and Stats_2 0635cbd9.

```
StorySkip.load(blob)                          -> graph G (index maps built once; blob = the embedded STORYFLOW JSON)
StorySkip.read(G, texts)                      -> S = {active: Map(id -> [count, mask]), finished: Set, tokens: Set,
                                                  flags: Map, completions: Set, disc: Map}   (read only)
StorySkip.missions(G, S)                      -> [{node, name, kind, chapter, order, state, waits: [mission names]}]
StorySkip.skip(G, texts, target, opts)        -> {texts: {hashHex: newText} (changed blocks only), report}
     target = content node id | 'chapter:N' | 'end' (opts.ending = which "The End of the Road" variant, default first)
     opts.passTarget (default false: target left on offer; true: its result is delivered as well)
StorySkip.complete(G, texts, node, code = 0)  -> same shape: deliver one on-offer mission's result and run the flow on
report = {passes: [[node, code]], posts: [[node, port]], added: {active, finished, completions, tokens},
          removed: {...}, completionDelta: n * 0.99, stat702: id, notWritten: [...the CHECKLIST lines of skipdrive.end_report]}
```

- Lossless numbers: parse with `JSON.parse(t, (k, v, x) => typeof v === 'number' ? JSON.rawJSON(x.source) : v)`
  (flowdiff.js `parse`). Then stringify, and THROW `block <hash> does not round-trip` when the unedited object does
  not give back its own text (mkch2 `apply`). int64 stats and '0.000000' floats keep their text, so no stat goes
  through a double. Values read for logic (ids, counts, masks) are 32-bit: `Number(raw)` is exact.
- Errors (thrown, nothing returned half-done): `JSON.rawJSON` missing (old browser) ->
  'this browser cannot edit the story losslessly'. Missing block. Round-trip failure. Target unknown or not reachable
  from this save (finished without completion = cut off). A chain step can no longer happen (skipdrive.plan
  'stalled'). No progress after N steps. ScriptFlow header not 4099 / 5b5eeffe.
- After the edit the module runs mkch2's `verify` invariants on its own output (signed-id order without duplicates,
  every id in the graph, count / mask plausible, token holder rule, bucket order). On any failure it throws instead of
  returning. Move `verify` there from mkch2.js, so mkch2 and mkskip share it.
- Page: `for (const [h, t] of Object.entries(r.texts)) STORY.docs[blockIndex by hash].replace(t)`.
  Then `bumpCompletion(r.report.completionDelta)` (already sets Stats_2 % and header +0x158) and `renderTabs()`.
  The undo button per block already works (`Doc.reset`).
- CLI `REPO/test/mkskip.js <save dir> <target> <out root>`: open with savecore, call `skip`, set
  `c.entries[k].text` and `c.newCompletion`, `buildContainer`, re-open and verify, and write `<slot>~<fnv>/v1/{0,1,manifest}`
  (mkch2's tail). It refuses any out root other than `H:/GTA6/save-backups/skip-candidates/<name>`.

## 3. Story tab

- Rows: every content node in flowfacts `missions.contentNodes`: 271 nodes (101 story / 25 contact / 115 character /
  30 flow task) and 266 distinct names. They fold into rows by title, so the 7 "The End of the Road" variants are one
  row with an ending choice. storydeps.json covers 266 of them (100 / 24 / 114 / 28). The 5 without a dependency
  entry show as "order unknown" at the end of their chapter.
  Order = topological order of storydeps `required_content` (ties broken by requirement count, then by the
  walkthrough order of missionorder.txt).
- Chapter = the chapter-start content each mission requires. The boundaries are derivable from the graph (found
  here by walking upstream from the FlowChapterN holders / FlowChapterNComplete writers):
  ch1 start = Prologue 92396B93; ch2 = Discharge Time 553AED00; ch3 = Welcome to Vice City ED45730F;
  ch4 = Ocean Beach 14145070 / E095F276; ch5 = Sunset 905FCFFC or Starting From Zero D56CD134;
  ch5 complete = The End of the Road 69F1DEC8 / 90F3F919. (The Cartel Heist and Another Life also feed the ch3
  complete writer.) The walkthrough's missionorder.txt stays only as the tie-breaker and for missions with no
  content node.
- State per row, read from the open save: **done** = completion id recorded; **on offer** = content node in progress;
  **cut off** = content node finished without a completion; **not yet** = otherwise. "Waits for" = its
  required_content not done yet (names).
- Actions:
  - "Skip story to here" on every story row.
  - "Start of chapter N" on each chapter heading (target = that chapter's start content, passTarget).
  - "End of story" at the bottom (target = the ch5 complete content, passTarget).
  - "Complete" on an on-offer row (`StorySkip.complete`).
  - Each shows the report (passes, nodes changed, what was NOT written) before the user downloads.
- Today's "mark done" (writes only the completion record + 0.99%) becomes "Complete" where the mission is on offer.
  Elsewhere it moves to the expert view as "add completion record only (does not move the story)", together with
  "+ N earlier", because it leaves the flow and the records disagreeing.

## 4. Data pipeline

Later (2026-12-02): built as `python -I research/pso/storyflow_build.py <SP> storyflow.json`; storyblob_build.py
does not exist. Its inputs and asserts differ from the list below (section 6).

- `REPO/research/pso/storyblob_build.py <SP> <out REPO/storyflow.json>` (stdlib, `python -I`) writes the blob from:
  a47.json (nodes, links, types, max, components, root), wf1/branch/props.json (the 15 properties), wf1/structure/store2.json
  (timer h/m/s and component token), wf1/branch/guidinfo.json (content name / kind), flowfacts.json (nodeTypes exec,
  contentNodes, chapter markers), wf1/ch2entry/completion_filter.json, storydeps.json (order, required content,
  chapter). It also writes the build-time chain (ordered (node, code) from New Game to every story target).
  It asserts against the Python tools: the same chain_steps for Lab Fees -> A03CE927 (17 steps), and the same
  predicted active set as `skipdrive.py plan` on 97d0c460.
- All of these are game-derived. Add `storyflow.json` to README's "never committed" table, with "remake:
  `python -I research/pso/storyblob_build.py <SP> storyflow.json`". Its SP inputs also need backing up (a47.json,
  wf1/branch, wf1/structure/store2.json, wf1/ch2entry/completion_filter.json).
- mkeditor.py: one more entry, `('/*STORYFLOW*/', rd('storyflow.json'))`, and `('/*STORYSKIP*/', rd('storyskip.js'))`,
  in the same replace loop (the `</script` escape covers both).

## 5. Tests

- `node test/skiptest.js` (Node) on the real saves:
  - skip(Lab Fees -> A03CE927, passTarget) vs keep-CHAPTER2-v130.
  - skip(v117 -> same) and skip(v127 -> same).
  - complete() on Lab Fees' Pipework vs the v94 autosave.
  - Pass thresholds per field, starting at today's measured numbers (in progress >= 0.76 / 0.86 / 0.93 Jaccard,
    finished >= 0.90 / 0.95 / 0.98, nothing in our finished list absent from the real one, counts / masks equal on
    common nodes, completions a subset of the real ones plus nothing else). Exact equality is not achievable (see 1).
  - Plus: idempotence (a skip to a target already reached changes nothing).
  - Plus: verify-invariant self-test (mkch2 `--selftest` cases, moved).
  - Plus: the blob agrees with the Python tools on the two asserted cases above.
- `test/e2e.js`: load the Lab Fees zip.
  - The Story tab lists chapters 1-5 in flow order, with Pipework on offer and Gone Fishing done.
  - Click "Start of chapter 2". Only the 5 blocks are dirty, and A03CE927 is in ScriptFlow's in-progress list after
    rebuild + reopen.
  - Write test/out-story-{0,1}, then `python gamecheck.py test/out-story-0 test/out-story-1` (blob 1 fields, ASAV parse,
    MAC).
- Load test in game (by hand): the mkskip outputs for chapter 2..5 starts and the end, under
  H:/GTA6/save-backups/skip-candidates/.

## 6. What was built (2026-12-03)

Built as planned: `REPO/storyskip.js` (no Node or DOM, UMD tail), embedded by mkeditor.py as `/*STORYSKIP*/` and
`/*STORYFLOW*/`; lossless numbers through `JSON.rawJSON` with the round-trip throw; mkch2's invariants as the
module's `verify()`, run on every result (mkch2.js keeps its own copy); `test/mkskip.js` writing only to a folder
directly under H:/GTA6/save-backups/skip-candidates; `test/skiptest.js`; `test/e2e.js` with gamecheck.py on its
output.

Changed against sections 2-5:
- Planner and chain: fullchain.md's goalsim with R16 (`play()`, `raceFirst()`) over a build-time chain of 93 steps
  (fullchain.json's 91 plus Ambulance Chaser and Caught Slipping); missions not in the chain sit after the last
  chain step they require. storyflow.json also carries the mission table (266), the chapters and `menuIndex`.
- API: `load, read, verify, play, skip, complete, replay, missions, aheadOf, menuWord`; `missions(G, texts)` takes
  the texts; `skip(G, texts, target, opts)` with target a content node, a mission id, 'chapter N' or 'end' and opts
  `ending`, `epilogue` (default on), `passTarget`, `dropAhead`. The report holds the passes, pushes, completions
  added and removed, records ahead, `storyPct`, `totalPct`, `headerPct`, `label` and `notWritten`, not a
  `completionDelta`; `bumpCompletion` is not used.
- Blocks: six, not five: ScriptContentPersistent c5c89169 too (the flags the graph's 933d1311 nodes set).
- 'Start of chapter N' stops when the chapter's first chain step is on offer (no passTarget); 'End of story' passes
  the epilogue too.

The page (Missions tab under 'Story & missions'):
- Which save: the story save with the newest header time (blob 0 +0x20). 'Save files' marks it; the other story
  saves offer 'Edit this save instead'.
- Actions: 'Start of chapter N' for each later chapter, 'End of story', the Protective Custody outcome (first /
  second), 'Skip story to here' on missions not yet reached, 'Complete' on missions on offer. Each shows a preview
  (missions passed, what is on offer then, records +/-, completion %, what a skip does not give) before 'Apply';
  Undo works only while the save is as the skip left it.
- Header: when the records change, +0x158 = the report's `headerPct` (story %, the total % once the story is
  complete), the label '(Autosave) ' + the last mission's title, +0x154 = `StorySkip.menuWord`. On download every
  story save rebuilt with changes gets the current time (the one being edited now, others now - 1 s), so the game
  opens the edited one (savetruth.md 8).
- Records ahead of the story: when the save has records added by hand ahead of the story, the preview shows a
  checkbox, ticked by default, that removes the ones still ahead after the skip (`dropAhead`, savetruth.md 8);
  expert mode tags such missions 'record only'.
- 'mark done' (record only) is in expert mode only ('Completion records by hand'); the plain list with 'mark done'
  shows only when the engine cannot read the save.
- 'How far this is tested' names only what loaded: page-made saves of 3 December 2026 (the end and the starts of
  chapters 2 to 5, from chapter 1 saves, one with records added by hand); not tested: playing missions after a skip,
  the rewards of skipped missions, browsers other than Chrome.

Dropped: engine B (as recommended); the storydeps-ordered chain; `bumpCompletion(completionDelta)`; the build's
asserts against skipdrive (storyflow_build.py asserts the graph against runner_sim.Graph and mapdata_deps.G, and
checks the chain against SP/eg/fullchain/chain_ch2_end.json when present). Tests: skiptest (a)-(g) compare against
the game's own saves of 2026-12-02 instead of Jaccard thresholds alone; e2e gives 48 ok on the Lab Fees test saves
and 49 ok on the real saves (2026-12-03).

## What was checked and what was not

Checked: sizes (built page, prototype blob, jump states for all 100 story targets); field overlap of both loaded
candidates and of engine A from four real saves against the real chapter 2 save; Python times of the chain analysis
and the simulation; chapter boundaries from the graph.
Not checked: any JS (none written). Engine A beyond chapter 2 against a real save (none exists); offline it reaches
chapter 4 and stalls on the chain, not on the engine. Playing on from any built save. Safari / Firefox support of
`JSON.rawJSON`. A correct build-time chain to the end (not built; the storydeps-only chain stalls).

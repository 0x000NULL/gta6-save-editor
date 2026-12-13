# gta6-save-editor

Builds `editor.html`, the in-browser save editor for the GTA VI saves larp and VIctory write
(title build v1.0.2.1), published at
https://projects.ethanaldrich.net/gta6-save-editor/editor.html.

MIT licensed (see [LICENSE](LICENSE)). Game-derived inputs (the `*.json` and `*.bin` files the build
reads) are not committed.

**Also for GTA VI**, by the same author:

- [ViceHook](https://github.com/0x000NULL/vicehook): a script hook, .asi plugin loader and ViceMenu mod menu (trainer) for GTA VI story mode on Xbox Series under VIctory. [Project page](https://projects.ethanaldrich.net/vicehook/)
- [vicerpf](https://github.com/0x000NULL/vicerpf): an OpenIV-style tool for GTA VI's RPF9 archives: list, extract, search, mount, convert and repack. [Project page](https://projects.ethanaldrich.net/vicerpf/)
- Formats, decoded: [NATIVES.txt](https://projects.ethanaldrich.net/vicehook/NATIVES.txt.html) (GTA VI's natives and script VM), [RPF9 archives](https://projects.ethanaldrich.net/vicerpf/FORMAT.txt.html), [save files](https://projects.ethanaldrich.net/gta6-save-editor/FORMAT.txt.html)

The save format is written up in the site's
[`FORMAT.txt`](https://projects.ethanaldrich.net/gta6-save-editor/FORMAT.txt)
(source: `projects.ethanaldrich.net/site/gta6-save-editor/FORMAT.txt`).

## What the page does

It opens VIctory's F1 EXPORT SAVE zip (or a `saves` folder), edits any field of the
story, player and settings containers, and downloads a zip that F1 IMPORT SAVE takes.
larp (https://git.larpcity.xyz/larpcity/larp) keeps the same containers in `Larp\data\7952987A\saves`
(`LARP_DATA_DIR`; `%LOCALAPPDATA%\larp\data` when unset) and has no export or import menu: there the
`saves` folder is opened, and the download is unzipped into the folder that holds `saves`, with the game
closed. A folder opened above `saves` is cut down to `saves/...` so the zip always lands there. Checked
2026-12-07 on a copy of saves larp wrote (round trip byte for byte, the game's own load checks pass on the
rebuilt story save, unzip and re-read), and an edited save loaded in the game under larp the same day (a chapter 5
start made by `test/mkskip.js` from the Lab Fees save; the game then autosaved "Starting From Zero").
In Chrome and Edge, "Open saves folder to write back" opens the folder through the File System Access API, and the
edited files are then written over the opened ones and read back (no unzipping; VIctory or larp alike).

Before anything is written the page lists what changes, in the words the tabs showed ("Money: Lucia's cash: 20000 →
5000"), most lines with an undo, and the first download also downloads the save exactly as it was opened
(`… ORIGINAL backup ….zip`; "Back up original" in the bar does it any time). A save that does not hold what every
save of build 1.0.2.1 holds (`gamebuild.py` `SAVE`: header and document versions, `MasterVersion.saveVersion`, the
82 blocks of the schema) gets a warning naming the difference, and its download needs a tick. Quick changes above
each tab, each through the tabs' setters: max money ($20,000 each for Jason and Lucia, the cash slot's cap),
all collectibles (every one the save lists), everything unlocked (818 items the game's own awards unlock and nothing
locks again: `names/mkunlocks.py`; not checked in game). The Money and Items tabs name inventories c0000003 and
c0000002 as Jason's and Lucia's (the item database's owners), not "wallet" and "house stash" as before.
Presets below them, made from the save opened (no save is hosted): "Story complete + max money + all collectibles" (the
Missions tab's End of story, then those two quick changes), and a select of "Right after the prologue" and "Start of
chapter 2" to "5" with "+ max money". The story part is the Missions tab's own skip: the same preview (with what a skip
does not give), Apply, and one Undo, which also takes back the quick changes the preset ran (every block they change
joins the skip's undo); the list before download shows it as a "Story:" line whose undo takes back the last skip
applied. A part that cannot apply is named in the status line and the rest still applies: a save with no cash items yet
gets no max money; a story past the target is refused, with "Apply max money only" (or "Apply max money and all
collectibles only") offered. Forward only, as the Missions tab's chapter buttons: a chapter start the save is at or past
is refused, and going back stays in the Missions tab. "Right after the prologue" is `StorySkip.skip`'s `'chapter 1'`
(the Prologue and Gone Fishing passed; Unwanted Attention, Lab Fees, Gear Up and Just a Scratch on offer), for a save
made during the prologue. A save from early in the prologue (larp's (Autosave) Prologue of 2026-12-07) has no cash items
yet, and the skip does not hand them out, so max money is named as not applied there. Not checked in game: that skip,
and a preset with max money or collectibles as one save (on its own: the skips to chapters 2 to 5 and to the end, and
money; marking collectibles found was checked on five, notes.tsv e4fcc5fa, not on every one at once). From the game's
own (Autosave) Prologue of 2026-11-30, `'chapter 1'` leaves the completion records and finished steps of the game's own
(Autosave) Gone Fishing of that playthrough; the steps in progress differ (`test/skiptest.js` (h)). No preset is the
game's 100 % completion: 35 categories count toward it, and the page cannot write them all.
The offline research behind these, the self-starting missions, the award cash, the endings and the paint names:
`research/pso/findings/wf2.md`.
The story save's 82 blocks are all named, and every field is typed from the game's own
save schema (its parser reflection data), so lists can grow and shrink and new entries
carry the fields the game writes. Tabs group the blocks: characters, stats, inventory,
money, vehicles, story, collectables, unlocks, phone; plus every block and a search.
For the story save it decrypts (white-box AES-256-CTR), decompresses (LZ4), edits the
JSAV/JSON document, and rebuilds every size, checksum and the 32-byte tag. The tag is
computed by the game's own signing routine compiled to JavaScript (`wbsign.js`).
Proven in game on 2026-11-30: a save rebuilt by the page loaded.

## Building

Windows, Python 3.13 with `capstone` (and `unicorn` for `emu`-style experiments),
Node 24 for the tests, and the game dump at
`H:\GTA6\GTA6.Xbox.v1.0.2.1\game_scarlett_master.exe` (the path is in `native.py`,
`wbaes.py`, `reach.py`).

SP, the research scratch folder, is `H:/GTA6/research-scratch`: a copy (2026-12-03) of the session folder the story
flow was decoded in. The research notes' "SP", "the scratch folder" and "the research scratch folder" mean it. It holds
`a47.json` (the flow graph), `dada.json`, `m52.json`, `alltext.pkl`, `flow/` (save dumps), `wf1/` (workflow results,
verdicts, script listings), `re-vm/` (script VM listings and tools), `re-flow/`, `eg/` and `eg2/` (the editor rounds;
`eg/editor/saves/...` is the Lab Fees test save, SARC0015 v92), `lt/` (live-test outputs, logs, screenshots, heap
snapshots), `stall/`, `review3/`, the vicerpf extracts `rpf-story000_script/`, `rpf-script/`, `rpf-common/`,
`rpf-data/`, and three assets of story000.rpf under `rpf-story000/story000.rpf/` (`98b264c880a63667.rpf` the flow
graph archive, `4eb207b7227d3a40.zmt`, `f79fe4b91a3cb06a.zmt`). Not in it, to be extracted again with vicerpf from
the game files when needed: the full story000.rpf (25 GB), `rpf-packs`, `rpf-core_restofworld`,
`rpf-core_restofworld001`, `rpf-story000_restofworld`. Not copied either: the Python venv and a third-party ScriptHook
clone. The scripts in `research/pso` and `test/` default to SP or take it as an argument or as the environment
variable `SP`.

    python gamebuild.py     # checks the exe is the build gamebuild.py describes (every address the tools use is there)
    python mksnap.py        # runs the signer natively + in the Python interpreter -> wbsnap.json (~5 min)
    python jsgen.py         # wbsnap.json -> wbsign.js (the signer compiled to JS)
    node wbtest.js          # wbsign.js against the native signer's 40 vectors
    python mkaes.py         # aesdata.json from the exe's AES tables + ctx-story.bin
    python schema/vehparts.py <data.rpf 4709429e5ea758d5.bin> vehparts.json H:/GTA6/research-scratch/wf2/paint
    python names/mkunlocks.py H:/GTA6/research-scratch/wf2/unlocks/unlocks.json unlocktargets.json
    python -I research/pso/storyflow_build.py H:/GTA6/research-scratch storyflow.json   # the story skip's data
    node research/pso/mkstart.js <larp's (Autosave) Prologue v1 dir>   # adds the new game's start state (going back)
    python -I mkeditor.py build/editor.html   # embeds storyskip.js and storyflow.json too (page ~2.9 MB)

    node test/all.js        # builds the page and runs every test below plus the game's load checks on every output;
                            # one ok / FAIL / skipped line each, exit 1 on a FAIL. Run it before every deploy
                            # (--quick leaves out wbtest, ~2.5 min)

A new game build: `UPDATING.md` (what to redo, in order, and what each step needs).

Tests, with three saves dirs that hold what they need (the Lab Fees test saves, the real saves as they were
before the end-of-story tests, and larp's own "(Autosave) Prologue" of 2026-12-07, a save made during the prologue):

    LF=H:/GTA6/research-scratch/eg/editor/saves/0009000000000001/00000000-0000-0000-0000-00007952987a
    REAL=H:/GTA6/save-backups/real-saves-20261203-before-endgame/0009000000000001/00000000-0000-0000-0000-00007952987a
    PRO=H:/GTA6/save-backups/larp-saves-20261207-before-ch5/saves/0009000000000001/00000000-0000-0000-0000-00007952987a
    node coretest.js $LF                    # every container round-trips; writes out-story-{0,1}
    node test/e2e.js build/editor.html $LF $PRO  # headless Chrome: every tab, edits, rebuild, and (both saves are before
    node test/e2e.js build/editor.html $REAL     # chapter 2) a story skip to chapter 2 through the Missions tab,
                                              # compared with storyskip.js's own output; the quick changes; the presets
                                              # (story complete = Missions › End of story plus money and collectibles,
                                              # each chapter start = storyskip's 'chapter N', right after the prologue
                                              # refused here and, from $PRO, = 'chapter 1'; each Undo restores); leaves
                                              # test/out-story-{0,1}, -skip-{0,1}, -recipe-{0,1}, -preset-{0,1},
                                              # -preset-ch-{0,1} (chapter 3 + money) and -preset-prologue-{0,1}
    python -I gamecheck.py test/out-story-0 test/out-story-1            # the game's own load checks, run natively
    python -I gamecheck.py test/out-story-skip-0 test/out-story-skip-1  # the same on the e2e story skip's output
    python -I gamecheck.py test/out-story-preset-0 test/out-story-preset-1   # and on -preset-ch-*, -preset-prologue-*

The saves dir holds one folder per container, as VIctory and larp keep them: `SARC00NN~<16 hex>/vN/{0,1,manifest}`,
`Player~…/vN/…` and `SettingsProfileSettings~…/vN/…`.

Story skip (`storyskip.js`, data `storyflow.json`):

    python -I research/pso/storyflow_build.py H:/GTA6/research-scratch storyflow.json   # ~1 MB
    node test/skiptest.js             # engine vs the game's own saves of 2026-12-02 + candidate 'play'
    node test/mkskip.js --selftest    # checks catch tampering; a no-op skip changes nothing
    node test/flowdiff.js --selftest  # the four real passes (Gone Fishing .. Lab Fees) show what save.md documents
    node test/rewindtest.js           # going back from chapter 3, mid chapter 5 and end saves = the forward skip from
                                      # the new game's Prologue autosave; leaves test/out-story-rewind-{0,1}
    node test/flowdiff.js <dir A> <dir B>   # field-by-field diff of two story saves (folders holding 0 and 1)
    node test/mkskip.js <save dir> <target> H:/GTA6/save-backups/skip-candidates/<name>
        [--slot SARC00NN] [--label TEXT] [--ending A|B] [--pass] [--no-epilogue] [--drop-ahead]
        # target: content node hex, mission id, 'chapter N' or 'end'; writes only under skip-candidates

`storyflow_build.py` reads from SP `a47.json`, `wf1/branch/props.json` and `guidinfo.json`,
`wf1/structure/store2.json`, `wf1/ch2entry/completion_filter.json`, `alltext.pkl`, `eg/fullchain/chain_ch2_end.json`,
`wf1/assets/other/87b4d574e51be485.json` (the offer definitions: the titles of 38 missions whose name has no text);
from the repo `research/pso/flowfacts.json`, `fullchain.json`, `storydeps.json`, `missiontext.json`,
`missionorder.txt`.
`test/skiptest.js` reads SP (`eg/editor/saves`, `lt/v94`, `eg/savetruth/listings.json`),
`H:/GTA6/save-backups/tests-20261202` (keep-* and cand-*-autosave-*), `skip-candidates/_prev-before-engine-fix`,
`ch2-candidates/play`, the real saves backup above and `H:/GTA6/save-backups/{chapter1,openworld}-2026-11-30`;
`test/flowdiff.js --selftest` reads SP (`newzip/`, `e2e-saves/`, the Lab Fees save) and
`H:/GTA6/save-backups/{chapter1,openworld}-2026-11-30` and `test-slots`.

Deploying: copy `build/editor.html` to `projects.ethanaldrich.net/site/gta6-save-editor/` and deploy that folder with
the steps in that repo's README ("GTA VI save editor"). Each deploy of this page needs the owner's OK; the site's
standing approval does not cover it. Deployed 2026-11-30 (first), 2026-12-03 07:10 (Missions tab and story skip,
the build of commit a019ede), 2026-12-03 09:21 (five help texts and one source comment corrected, no change in
behaviour: seven lines; the build of commit da6c795), 2026-12-07 10:01 (larp, and the padding at the end of the
story text), 2026-12-10 (the list of changes, the backup, the build check, write back, going back, quick changes,
self-starting missions, award cash, paint names) and 2026-12-13 (38 more mission titles, from the offer definitions;
the page differs from the one before in those 38 titles only), then the presets and the no-cash-items note. The live
page is `build/editor.html` of commit db3e345: 2,956,091 bytes, sha256 0be103f0…5fb95.

## Inputs that are never committed

Game-derived, kept beside the scripts and ignored by git. Back them up.

| File | What | How to remake it |
|---|---|---|
| `ctx-story.bin` | the white-box AES context (round keys, output tables, counter) | `research/trace5.ps1` + `on-ctr.txt`: cdb on a running game while a story save loads |
| `hc1-state.bin` | the MAC's inner SHA-256 start state | any SHA-256 compress dump at the verifier's first block, or `mksnap`'s signer context |
| `aesdata.json` | AES tables from the exe + `ctx-story.bin` | see `wbaes.py` / `mkeditor.py` notes |
| `names.json` | the 16 key names recovered by hashing the exe's strings | joaat of every exe string against the save's `$0x` keys |
| `names-certain.json` | names whose strings the running game holds (all 82 block names, ~100 fields, value and stat words) | `schema/harvest.py` on a running game |
| `names-guess.json` | names found by dictionary search (`names/brute*.py`); likely but unproven | see "Naming" below |
| `editor-schema.json` | every struct the story save uses: members, types, element and key/value types | `schema/schema.py` on a running game, then `schema/match.py`, `schema/mkschema.py` |
| `blockstruct.json` | story block hash -> its struct | `schema/match.py` |
| `wbsnap.json`, `wbsign.js`, `savecore.js` | build outputs | `mksnap.py`, `jsgen.py`, `mkeditor.py` |
| `missionorder.txt` | missions grouped into story chapters and side threads, in play order | by hand, from the gtascoop.com and promptowy.com walkthroughs; every id in `missiontext.json` must appear once |
| `storyflow.json` | the story skip's data; `mkeditor.py` embeds it, so the page needs it | see "Building" |
| `missiontext.json` | mission hash -> [id, name, description] | `names/mkmissions.py` (usage in its head) |
| `collectibles.json` | collectible sets and items | `names/mkcollectibles.py` (usage in its head) |
| `vehparts.json` | vehicle parts by slot, with names | `schema/vehparts.py` (usage in its head) |
| `research/pso/flowfacts.json` | flow node behaviours and rules | `python research/pso/flowfacts_build.py <SP>` |
| `research/pso/fullchain.json` | the 91-step chain Lab Fees -> end | `SP/eg/fullchain/build.py` |
| `research/pso/storydeps.json` | what each mission node needs | `python research/pso/mapdata_deps.py <SP> all` |
| `itemnames.json` | inventory item hash -> English name (738 of 28,029 items) | `names/mkitems.py <0691181643bace08.bin> <story000.rpf/4eb207b7227d3a40.zmt> itemnames.json` |

## Files

- `native.py`: maps the exe at 0x140000000 in-process, binds the CRT, runs the crypto library's init.
- `signer.py`, `x86i.py`: the native signer and a Python x86-64 interpreter for its code (records pages read).
- `reach.py`, `mksnap.py`, `jsgen.py`: reachability, snapshot, x86 -> JS compiler.
- `savecore.tmpl.js`: the format core (AES-CTR, LZ4, JSAV, checksums, zip). `editor.tmpl.html`: the page.
- `storyskip.js`: the story skip (no Node / DOM): runner_sim + fullchain's goal planner ported to JS, and the save
  rules of `research/pso/findings/savetruth.md`. `skip(G, texts, target)`, `complete(G, texts, node)`,
  `missions(G, texts)`.
  The page's Missions tab runs it (see "Story skip" below); `test/mkskip.js` is the command-line twin.
- `wbaes.py`, `sha256c.py`, `hdrhash.py`, `lz4b.py`: Python references of each layer.
- `test/mkskip.js`: the skip from the command line; `test/skiptest.js`: the engine against the game's own saves;
  `test/flowdiff.js`: field-by-field comparison of two story saves (also a module for the other tests);
  `test/e2e.js` (with `test/cdp.js`): drives the built page in headless Chrome; `test/mkch2.js`: the older chapter 2
  candidate builder (writes under `H:/GTA6/save-backups/ch2-candidates`).
- `research/`: one-off cdb traces and helpers from the reverse engineering. The cdb command files (`on-*.txt`) still
  write to the old temporary folder; edit before reuse. Under cdb the game runs at ~3 fps (VIctory's
  access-violation-based tracking), so attach only around the event and cap breakpoint hits.
  `research/gamectl.ps1` drives the game by window focus and real key presses; it sends nothing when there is no
  real foreground window (a remote session with the client away), so use `research/live/gamectl2.ps1` there.
- `research/pso/`: the story flow decode. `FLOW.md` is the lab record, `findings/*.md` the per-question write-ups,
  `*.py` the tools (most read SP).
- `research/live/`: the live-test tools. `livetest.ps1` (begin | use | install | launch | run | log | g | saves |
  close | end; parks the real saves and never launches on them; always drives the game through `gamectl2.ps1`),
  `gamectl2.ps1` (launch | shot | keys | state through VIctory's keys file and PrintWindow, no focus needed),
  `lt_active.py`, `skiploop.ps1` (the Route R driver loop), and in `lt/` `cand.ps1` (load test of one candidate
  save), `finalseries.ps1` (the series of 2026-12-03), `pageskip.js` (a skip through the built page in headless
  Chrome, writes the save), `written.js`, `stamp.js` and smaller checks. Their outputs go to `research/live/lt`
  (git-ignored); the outputs of the 2026-12-02/03 runs are in SP `lt/`. The console lines they send (`flow`,
  `flow pass`, `flow active`, `flow ctl` and so on) are ViceHook's flow commands, released in ViceHook 0.4.0
  (2026-12-10; the tests of 2026-12-02/03 ran with a build of its branch). `skiploop.ps1` arms the missions that
  start by themselves with 0.4.0's `flow arm` instead of a burst of `flow pass` lines.

## Story skip

The Missions tab lists every mission of the game's story flow (266 content nodes; variants of one chain step folded
into one row) by chapter in flow order, each with its state in the open save: done (its completion record is there
and the story reached it, or for missions without one, the flow ran past it), on offer (in progress), cut off (its
content ended without a result), not yet (with the chain steps it waits for). It shows where the story is (the
FlowChapterN holder in progress) and offers "Start of chapter 2..5", "End of story" (with the Protective Custody
outcome), "Skip story to here" on every row not yet reached, "Complete" on offered missions, and "Go back to here" on
story missions done (and "Go back to the start" on chapters reached). Every action runs
`storyskip.js` in the page and shows a preview first (missions passed, counts, completion %, what is on offer
afterwards, what a skip does not give); Apply replaces only the blocks the engine changed and sets the header as the
game's autosave would (label `(Autosave) <last mission>`, +0x158 %, the load-menu word +0x154), and Undo puts them
back. Expert mode adds the full report and node ids; the old "mark done" (completion record only, walkthrough order)
moved there as "record only". Browsers without `JSON.rawJSON` (needed for lossless numbers) get the old walkthrough
list instead.

Which save: with several story saves in the zip or folder the page edits the one the game opens, the newest by
header time (blob 0 +0x20, mirrored at blob 1 +0x10); "Save files" marks it and can switch to another. On download
the edited story save gets the current time, so the game opens it (tested twice: the game picks the newest header
time, file times do not matter); another story save with changes gets the current time less a second, and "Save
files" says so.

Records ahead of the story: a completion record does not prove a mission ran (the old "mark done" wrote records
only). `aheadOf` calls a type-1 record of the mission table "ahead of the story" when its content is in progress, or
is started later on the planner's way to the end, played without looking at records. Such a mission reads not done
(expert mode: "record only"), skips and Complete play it like any other, and a skip removes the ones still ahead
afterwards (the preview's checkbox, ticked by default; `--drop-ahead` in `mkskip.js`). Never removed: other types,
ids outside the mission table, records of missions passed or ended, the ids the pass hook adds beside a record. In
the game's own saves of 2026-12-02 the only records ahead are the Lab Fees playthrough's 4 hand-added ones (Ocean
Beach, Party Hard, Adventures in Babysitting, Child's Play).

What it writes: ScriptFlow (in progress, finished, content GUIDs), ScriptGameCompletion, ContentTags,
ScriptContentPersistent flags, Discovery and its order, in Stats_2 the stats 702d5a0c, 88b7a27f, story % and total
%, and the header (label, +0x158, +0x154, time). Story % = min(100, 0.99 x type-1 records), 100 at the end, where
+0x158 holds the total % (as the game wrote it). Total % = half the story % plus the rest the source save's own two
rows leave (collectables and so on; the game's autosaves after a load agree to 1e-5), never less than the old
formula's terms fitted on the Lab Fees saves (0.02 x stat 986f9d9b + 0.01 x 7f85cc27 + 0.076508): a story row raised
by hand without its total (the real manual save) would leave less than nothing. +0x154 (`StorySkip.menuWord`): total
% and story % (each min(127, round(1.27 x %))) and the index of the last completed mission in the game's mission
list (a stored field of records from a data file of type 0x78 that was not found: findings/wf2.md); that index is
known for 16 missions (storyflow.json `menuIndex`, read from game autosaves), else the old one stays and the load menu
shows the old name until the game's first autosave.
Award cash: the cash the story's own award nodes pay on the way (storyflow.json `awards`, from catalog_awards_sp) is in
the report (`cash`, `awards`); the page adds it to Jason's or Lucia's cash, capped at $20,000 (the preview asks whom:
the data rarely says). Not written: what the skipped missions' own scripts hand out (bank ledger, items, vehicles,
contacts and texts, unlocks, social / news, heist and payment records, objective records, script-only tokens), stat
6c7628d0, the 2c89e9c5 counters.

Proven how: the 18 results from Lab Fees to chapter 2 were delivered live on 2026-12-02 and the game wrote its own
saves on the way; the engine reproduces those steps (`test/skiptest.js`). Loaded in the game on 2026-12-03 (the final
series, `research/pso/FLOW.md` "Offline skip"), all made by this page from chapter 1 saves: the end of the story
(from the Lab Fees save and from a save with 62 hand-added records), the starts of chapters 2 and 3 (24 / 16
hand-added records removed) and of chapters 4 and 5. All loaded. After the ends the game was in its after-the-finale
state and autosaved "The End of the Road" with the records, story 100 % and the load-menu word as written; with an
older save beside it the game opened the edited one. Chapters 2 and 3: free roam, and the game's autosave with the
right mission in the load menu. Chapter 5: the game's autosave ("Starting From Zero"). Chapter 4: the chapter's
first mission started by itself (no autosave; the load menu kept the old name). Saves of an earlier build loaded the
same way on 2026-12-02, and one more mission result given live on its chapter 3 save moved the story on. Not tested:
playing missions by hand after a skip, the rewards of the skipped missions, browsers other than Chrome.
A save made by the page after the total % fix (`final2-end-real`, before the fallback to the old terms was added)
loaded and the game changed none of its numbers; the deployed build's save from the same source differs from it in the
header time only. `test/e2e.js` checks that the page's skip equals the engine's own output, field by field (flowdiff)
and block by block.

Where things are (2026-12-03): the saves built by the skip in `H:/GTA6/save-backups/skip-candidates` (`final-*` the
page-made saves of the final series; `final-end-real-slot1` (built by mkskip) the end save that was installed into the
real saves; `final2-end-real`, `final3-end-real` later page builds from the real autosave; `final2-ch5-lf` a later
page build of the chapter 5 start from Lab Fees, no load test of it recorded; `_prev-before-engine-fix` the first
build's candidates, loaded 2026-12-02; `ch3`, `ch4`, `ch5`, `end`, `end-from-labfees`, `end-from-real-auto` the same
targets rebuilt with `mkskip.js` on 2026-12-02 18:24-18:27, no load test of them recorded; `_discard-wrong-source`,
`_final-end-real-slot1-old-total` superseded). The saves kept from the live tests in
`H:/GTA6/save-backups/tests-20261202` (keep-* stages, cand-*-autosave-* the game's autosaves after loading a
candidate, run-N test folders moved aside). The user's real saves as they were before the end-of-story tests in
`H:/GTA6/save-backups/real-saves-20261203-before-endgame` (sha256 list beside it); the game's saves folder holds them
again, plus the end-of-story save in SARC0001. The live-test tools are in `research/live` (see "Files"); the game is
driven only through VIctory's keys file and PrintWindow.

Limits: a mission with no intro script starts by itself as soon as it is on offer (the launch table; 14 of 14 seen in
play fit, findings/wf2.md): 27 story missions, tagged "starts by itself" in the Missions tab. A skip that stops in front
of one warns and offers "Skip past it instead" (its result delivered too), so the save loads into free roam. With the drop
unticked, a hand-added record of a mission the skip passes stays as it was and the pass hook adds nothing for it (the
game's rule), so its backfill and last-mission stat are missing; with the drop (the default) that record counts as not
there and the pass writes them. Side jobs the way to the end never starts keep their hand-added records, and they can
bring the story % to 100 before the end (the preview says so). Many side jobs off the chain cannot be reached.
Protective Custody (read from its script, not checked in game): ending A (code 0) is shooting Mendez, or taking his
deal with Jason and Lucia's relationship at 3/4 or 4/4, and then Brian gives The End of the Road and one more job;
ending B (code 1) is taking the deal at 1/4 or 2/4.

Going back (`StorySkip.rewind`): `unwind` puts what the story graph and the pass hook own in the six blocks back to
the game's first autosave of a new game (storyflow.json `start`, made by `research/pso/mkstart.js` from larp's own
"(Autosave) Prologue" of 2026-12-07): the in-progress and finished lists, the graph's content GUIDs, the tokens and
flags the graph writes or tests, the completion records of the mission table and the pass hook's extras, the missions'
Discovery entries and order, stats 702d5a0c and 88b7a27f. Then the forward skip runs to the target. Everything else
stays: map discoveries, collectables, script tokens and flags the graph never reads, what the later missions handed
out. `test/rewindtest.js`: from three saves the game wrote (chapter 3, mid chapter 5, the end) to chapter 2, chapter 3
and Lab Fees, the result equals the forward skip from the Prologue in every owned part, only the six story blocks
change, and the rebuilt save passes the game's load checks. Not yet loaded in the game. A target the replay from a
new game cannot reach (a branch decided by play, such as Dubious Provenance in the real saves) is refused.

## Schema and names (schema/, names/)

The save JSON is written by the game's parser (RAGE `parStructure` reflection). Every save struct is registered at
start-up, so a running game holds the full schema, even for lists that are empty in a given save:

1. Launch the game (`research/trace8.ps1` shows how; no debugger needed) and note the pid and the
   `victory-image-*` module base.
2. `schema/rpm.py` reads another process's memory (ReadProcessMemory). Find the parser structs by their vtable
   (scan the 0xd00000000 heap for the 8-byte vtable at struct+0, saved as `structobjs.json`), then
   `python schema/schema.py <pid> <image base hex>` walks each: name hash +0x68, size +0x70, base struct +0x08,
   member pointer array +0x20 (count u16 +0x28); each member is {vtable, descriptor}. A descriptor (in the image)
   holds the offset at +0x10, name hash +0x18, type +0x1c, subtype +0x1d; a struct member's struct object at +0x24;
   an array's element descriptor at +0x30 (element size +0x24, fixed count +0x2c); a map's key and value
   descriptors at +0x34 and +0x3c.
3. `schema/match.py` maps each story block to the struct whose members match its keys (all 82 match exactly);
   `schema/mkschema.py` writes `editor-schema.json` for the page.
4. `schema/targets.py` + `schema/harvest.py <pid> <tag>` hash every printable string in the process (case kept and
   lowered) against all hashes in the save and schema. That named all 82 blocks.

Types (type/subtype): 0 bool, 1 s8, 2 u8, 3 s16, 4 u16, 5 s32, 6 u32, 7 float, 11 string (/7 and /11 a 32-bit hash
written "0x%08x", /14 a 64-bit one, /3 and /8 text), 12 struct (/3 polymorphic: "$type" names the struct),
13 array (/1, /4, /11 fixed size; others growable; numbers as {"$content":"int_array" ...}), 14 enum, 15 bitset
({"$bits","$data":["0x…"]}), 16 map (list of {"$key":…, value fields}), 20 vector {"$x","$y","$z"}, 31 int64,
32 uint64, 39 GUID. Floats are written with six decimals.

Naming: field names are compile-time hashes (case-sensitive joaat), so most are not in memory. `names/brute.py`,
`brute3.py`, `brute4.py` try one- and two-word names in Pascal, camel, snake and upper case from game vocabulary
(`names/vocab*.txt`, words from recovered names) and an English list; results go to `names-guess.json` after a
plausibility pass (rejects in the scratch `reject.txt`). Stats (`Stats_2`) are named metric.subject@scope from
three hash tables stored in the block itself; single words crack many of them.

`names/dumpstory.js <vN dir> <out>` writes a story save's blocks to `<out>.json`; `names/diffstory.py a.json b.json`
lists changed fields by name, which is how a field's meaning is pinned down from two saves.

## Facts worth keeping

- Title RVAs: AES block 0x5646250, CTR 0x5644da0, counter at file offset 0x62fc890; signer key
  blob .rdata 0x66fd190 (init 0x5603f60, update 0x5604100, final 0x5604180); verifier key
  0x66fd310 (0x56037a0 / 0x5603940 / 0x56039c0); save load checks 0x28d3410, ASAV parse 0x28d0450.
- The tag is not HMAC/RSA-like in any testable way; only the title's code computes it.

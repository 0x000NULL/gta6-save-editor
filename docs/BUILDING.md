# Building

You need Windows, Python 3.13 with `capstone` (and `unicorn` for `emu`-style experiments),
Node 24 for the tests, and the game dump at
`H:\GTA6\GTA6.Xbox.v1.0.2.1\game_scarlett_master.exe`. The path is in `native.py`,
`wbaes.py` and `reach.py`.

SP, the research scratch folder, is `H:/GTA6/research-scratch`. It's a copy (2026-12-03) of the folder I decoded the
story flow in. The research notes' "SP", "the scratch folder" and "the research scratch folder" all mean it. It holds:

- `a47.json` (the flow graph), `dada.json`, `m52.json`, `alltext.pkl`
- `flow/` (save dumps), `wf1/` (workflow results, verdicts, script listings), `re-vm/` (script VM listings and
  tools), `re-flow/`
- `eg/` and `eg2/` (the editor rounds; `eg/editor/saves/...` is the Lab Fees test save, SARC0015 v92)
- `lt/` (live-test outputs, logs, screenshots, heap snapshots), `stall/`, `review3/`
- the vicerpf extracts `rpf-story000_script/`, `rpf-script/`, `rpf-common/`, `rpf-data/`
- three assets of story000.rpf under `rpf-story000/story000.rpf/`: `98b264c880a63667.rpf` (the flow graph
  archive), `4eb207b7227d3a40.zmt` and `f79fe4b91a3cb06a.zmt`

These aren't in it, so extract them again with vicerpf from the game files when you need them: the full
story000.rpf (25 GB), `rpf-packs`, `rpf-core_restofworld`, `rpf-core_restofworld001`, `rpf-story000_restofworld`.
The Python venv and a third-party ScriptHook clone weren't copied either. The scripts in `research/pso` and `test/`
default to SP. They also take it as an argument or as the environment variable `SP`.

    python gamebuild.py     # checks the exe is the build gamebuild.py describes (every address the tools use is there)
    python mksnap.py        # runs the signer natively + in the Python interpreter -> wbsnap.json (~5 min)
    python jsgen.py         # wbsnap.json -> wbsign.js (the signer compiled to JS)
    node wbtest.js          # wbsign.js against the native signer's 40 vectors
    python mkaes.py         # aesdata.json from the exe's AES tables + ctx-story.bin
    python schema/vehparts.py <data.rpf 4709429e5ea758d5.bin> vehparts.json H:/GTA6/research-scratch/wf2/paint
    python -I schema/cashslots.py H:/GTA6/research-scratch/wf2/unlocks/catalog_sp.json cashslots.json   # cash slot caps
    python names/mkunlocks.py H:/GTA6/research-scratch/wf2/unlocks/unlocks.json unlocktargets.json
    python -I research/pso/storyflow_build.py H:/GTA6/research-scratch storyflow.json   # the story skip's data
    node research/pso/mkstart.js <larp's (Autosave) Prologue v1 dir>   # adds the new game's start state (going back)
    python -I mkeditor.py build/editor.html   # embeds storyskip.js and storyflow.json too (page ~2.9 MB)

    node test/all.js        # builds the page and runs every test below plus the game's load checks on every output;
                            # one ok / FAIL / skipped line each, exit 1 on a FAIL. Run it before every deploy
                            # (--quick leaves out wbtest, ~2.5 min)

For a new game build, see [UPDATING.md](../UPDATING.md). It says what to redo, in order, and what each step needs.

The tests use three saves dirs that hold what they need:

- the Lab Fees test saves
- the real saves as they were before the end-of-story tests
- larp's own "(Autosave) Prologue" of 2026-12-07, a save made during the prologue
- for the Money tab: our Recalibration autosave (checking and savings in their first tier), and a player's chapter 2
  and 3 saves with tier stacks and savings over its caps

    LF=H:/GTA6/research-scratch/eg/editor/saves/0009000000000001/00000000-0000-0000-0000-00007952987a
    REAL=H:/GTA6/save-backups/real-saves-20261203-before-endgame/0009000000000001/00000000-0000-0000-0000-00007952987a
    PRO=H:/GTA6/save-backups/larp-saves-20261207-before-ch5/saves/0009000000000001/00000000-0000-0000-0000-00007952987a
    node test/docs.js                       # the simple view's tabs, the quick changes and the buttons written as
                                            # button('...') or <button> are named in PAGE.md or STORY-SKIP.md. It
                                            # doesn't see buttons made another way. --selftest checks the test
    node coretest.js $LF                    # every container round-trips; writes out-story-{0,1}
    node test/e2e.js build/editor.html $LF $PRO  # headless Chrome: every tab, edits, rebuild, and (both saves are before
    node test/e2e.js build/editor.html $REAL     # chapter 2) a story skip to chapter 2 through the Missions tab,
                                              # compared with storyskip.js's own output; the quick changes; the presets
                                              # (story complete = Missions › End of story plus money and collectibles,
                                              # each chapter start = storyskip's 'chapter N', right after the prologue
                                              # refused here and, from $PRO, = 'chapter 1'; each Undo restores); leaves
                                              # test/out-story-{0,1}, -skip-{0,1}, -recipe-{0,1}, -preset-{0,1},
                                              # -preset-ch-{0,1} (chapter 3 + money) and -preset-prologue-{0,1}.
                                              # The backup before a write back is checked with a stand-in for the save
                                              # dialog: click the real one by hand
    python -I gamecheck.py test/out-story-0 test/out-story-1            # the game's own load checks, run natively
    MONEY=H:/GTA6/save-backups/money-20261216/ours
    PLAYER=H:/GTA6/save-backups/discord-20261216
    node test/money.js build/editor.html $MONEY $PLAYER   # Money tab: names, tier sums, ledger entry, stat copy, Fix,
                                                          # collapse all; leaves test/out-story-money-{0,1}
    node test/modded.js build/editor.html $LF             # made-up saves with a mod's files beside the game's two: opens,
                                                          # edits as a zip and into a folder; leaves test/out-story-modded-{0,1}
    python -I gamecheck.py test/out-story-skip-0 test/out-story-skip-1  # the same on the e2e story skip's output
    python -I gamecheck.py test/out-story-preset-0 test/out-story-preset-1   # and on -preset-ch-*, -preset-prologue-*

The saves dir holds one folder per container, the way VIctory and larp keep them: `SARC00NN~<16 hex>/vN/{0,1,manifest}`,
`Player~…/vN/…` and `SettingsProfileSettings~…/vN/…`. A save with a mod's own files in it has higher numbers too. The
manifest names every file in order, and `blobNumbers` in `savecore.tmpl.js` finds the game's two by name.

Story skip (`storyskip.js`, data `storyflow.json`):

    python -I research/pso/storyflow_build.py H:/GTA6/research-scratch storyflow.json   # ~1 MB
    node test/skiptest.js             # engine vs the game's own saves of 2026-12-02 + candidate 'play'
    node test/mkskip.js --selftest    # checks catch tampering; a no-op skip changes nothing
    node test/flowdiff.js --selftest  # the four real passes (Gone Fishing .. Lab Fees) show what save.md documents
    node test/rewindtest.js           # going back from chapter 3, mid chapter 5 and end saves = the forward skip from
                                      # the new game's Prologue autosave; leaves test/out-story-rewind-{0,1}
    node test/flowdiff.js <dir A> <dir B>   # field-by-field diff of two story saves (folders holding 0 and 1)
    node test/mkskip.js <save dir> <target> H:/GTA6/save-backups/skip-candidates/<name>
        [--slot SARC00NN] [--label TEXT] [--ending A|B] [--pass] [--no-epilogue] [--drop-ahead] [--place]
        # target: content node hex, mission id, 'chapter N' or 'end'; writes only under skip-candidates
        # --place (target 'chapter 2'): also makes Lucia the character you play, at the chapter's start spot

`storyflow_build.py` reads these from SP: `a47.json`, `wf1/branch/props.json` and `guidinfo.json`,
`wf1/structure/store2.json`, `wf1/ch2entry/completion_filter.json`, `alltext.pkl`, `eg/fullchain/chain_ch2_end.json`
and `wf1/assets/other/87b4d574e51be485.json`. That last one is the offer definitions, with the titles of 38 missions
whose name has no text. From the repo it reads `research/pso/flowfacts.json`, `fullchain.json`, `storydeps.json`,
`missiontext.json` and `missionorder.txt`.

`test/skiptest.js` reads SP (`eg/editor/saves`, `lt/v94`, `eg/savetruth/listings.json`),
`H:/GTA6/save-backups/tests-20261202` (keep-* and cand-*-autosave-*), `skip-candidates/_prev-before-engine-fix`,
`ch2-candidates/play`, `tests-20261210` (keep-arm-chapter2-v93, skiploop1-ch2-v94, skiploop2-ch2-v94), the real saves backup
above and `H:/GTA6/save-backups/{chapter1,openworld}-2026-11-30`.

`test/flowdiff.js --selftest` reads SP (`newzip/`, `e2e-saves/`, the Lab Fees save),
`H:/GTA6/save-backups/{chapter1,openworld}-2026-11-30` and `test-slots`.

The page is at https://vicehook.com/save-editor/editor.html. The old address on projects.ethanaldrich.net goes there.
To deploy, copy `build/editor.html` to `site/gta6-save-editor/` in the `projects.ethanaldrich.net` repo, build
vicehook.com with that repo's `sites.py` and upload it. `sites.py` adds the site's own head tags and top links to the
page, so the live file isn't the same as `build/editor.html`.

Deploys so far:

- 2026-11-30, the first.
- 2026-12-03 07:10: Missions tab and story skip, the build of commit a019ede.
- 2026-12-03 09:21: five help texts and one source comment corrected, no change in behaviour. Seven lines; the build
  of commit da6c795.
- 2026-12-07 10:01: larp, and the padding at the end of the story text.
- 2026-12-10: the list of changes, the backup, the build check, write back, going back, quick changes, self-starting
  missions, award cash, paint names.
- 2026-12-13: 38 more mission titles, from the offer definitions. The page differs from the one before in those 38
  titles only. Then the presets and the no-cash-items note.
- 2026-12-15: VODKA, its backup folders left out, PlayStation save images named.
- 2026-12-16: the Money tab (wallets, home stash, checking and savings tiers, Fix) and collapse all, the build of
  commit 869908b. Then the checking limit shown, and a note when an empty tier has no stack (commit e7f1eca).
- 2026-12-19: the chapter 2 skip also makes Lucia the character you play, and a red ! on the Money tab while checking or
  savings are over their caps (commit 766c95b).
- 2026-12-22: a write back saves a backup first, reads it back, and writes nothing if that fails. "Back up original"
  always gives the save as opened. A changed car on one story save gets its checksum when another save is on screen
  (commit a2916c1).
- 2026-12-23: long folder names wrap on the start page (commit f1bce93).
- 2026-12-27 11:48: saves that hold a mod's own files open (commit 922d3cd).
- 2026-12-29 10:03: an intro, questions and a ViceHook link on the start page (commit 2f43e48).

The live page is made from `build/editor.html` of commit 2f43e48: 2,980,855 bytes, sha256 3c601c89…5b8e22f8. The live
file itself has sha256 00391961…c90a0f8f.

## Inputs that are never committed

These come from the game. They're kept beside the scripts and ignored by git, so back them up.

| File | What | How to remake it |
|---|---|---|
| `ctx-story.bin` | the white-box AES context (round keys, output tables, counter) | `research/trace5.ps1` + `on-ctr.txt`: cdb on a running game while a story save loads |
| `hc1-state.bin` | the MAC's inner SHA-256 start state | any SHA-256 compress dump at the verifier's first block, or `mksnap`'s signer context |
| `aesdata.json` | AES tables from the exe + `ctx-story.bin` | see `wbaes.py` / `mkeditor.py` notes |
| `names.json` | the 16 key names recovered by hashing the exe's strings | joaat of every exe string against the save's `$0x` keys |
| `names-certain.json` | names whose strings the running game holds (all 82 block names, ~100 fields, value and stat words) | `schema/harvest.py` on a running game |
| `names-guess.json` | names found by dictionary search (`names/brute*.py`); likely but unproven | see "Naming" in [SCHEMA.md](SCHEMA.md) |
| `editor-schema.json` | every struct the story save uses: members, types, element and key/value types | `schema/schema.py` on a running game, then `schema/match.py`, `schema/mkschema.py` |
| `blockstruct.json` | story block hash -> its struct | `schema/match.py` |
| `wbsnap.json`, `wbsign.js`, `savecore.js` | build outputs | `mksnap.py`, `jsgen.py`, `mkeditor.py` |
| `missionorder.txt` | missions grouped into story chapters and side threads, in play order | by hand, from the gtascoop.com and promptowy.com walkthroughs; every id in `missiontext.json` must appear once |
| `storyflow.json` | the story skip's data; `mkeditor.py` embeds it, so the page needs it | see the commands at the top of this file |
| `missiontext.json` | mission hash -> [id, name, description] | `names/mkmissions.py` (usage in its head) |
| `collectibles.json` | collectible sets and items | `names/mkcollectibles.py` (usage in its head) |
| `vehparts.json` | vehicle parts by slot, with names | `schema/vehparts.py` (usage in its head) |
| `cashslots.json` | every slot the cash item can sit in, with its cap | `schema/cashslots.py` from the decoded `catalog_sp` (usage in its head) |
| `research/pso/flowfacts.json` | flow node behaviours and rules | `python research/pso/flowfacts_build.py <SP>` |
| `research/pso/fullchain.json` | the 91-step chain Lab Fees -> end | `SP/eg/fullchain/build.py` |
| `research/pso/storydeps.json` | what each mission node needs | `python research/pso/mapdata_deps.py <SP> all` |
| `itemnames.json` | inventory item hash -> English name (738 of 28,029 items) | `names/mkitems.py <0691181643bace08.bin> <story000.rpf/4eb207b7227d3a40.zmt> itemnames.json` |

## Files

- `native.py`: maps the exe at 0x140000000 in-process, binds the CRT, runs the crypto library's init.
- `signer.py`, `x86i.py`: the native signer and a Python x86-64 interpreter for its code (records pages read).
- `reach.py`, `mksnap.py`, `jsgen.py`: reachability, snapshot, x86 -> JS compiler.
- `savecore.tmpl.js`: the format core (AES-CTR, LZ4, JSAV, checksums, zip). `editor.tmpl.html`: the page.
- `storyskip.js`: the story skip (no Node / DOM). It's runner_sim and fullchain's goal planner ported to JS, plus
  the save rules of `research/pso/findings/savetruth.md`. `skip(G, texts, target)`, `complete(G, texts, node)`,
  `missions(G, texts)`.
  The page's Missions tab runs it (see [STORY-SKIP.md](STORY-SKIP.md)). `test/mkskip.js` is the command-line twin.
- `wbaes.py`, `sha256c.py`, `hdrhash.py`, `lz4b.py`: Python references of each layer.
- `test/mkskip.js`: the skip from the command line; `test/skiptest.js`: the engine against the game's own saves;
  `test/flowdiff.js`: field-by-field comparison of two story saves (also a module for the other tests);
  `test/e2e.js` (with `test/cdp.js`): drives the built page in headless Chrome; `test/mkch2.js`: the older chapter 2
  candidate builder (writes under `H:/GTA6/save-backups/ch2-candidates`).
- `research/`: one-off cdb traces and helpers from the reverse engineering. The cdb command files (`on-*.txt`) still
  write to the old temporary folder, so edit them before reuse. Under cdb the game runs at ~3 fps (VIctory's
  access-violation-based tracking). So attach only around the event and cap breakpoint hits.
  `research/gamectl.ps1` drives the game by window focus and real key presses. It sends nothing when there is no
  real foreground window (a remote session with the client away). Use `research/live/gamectl2.ps1` there.
- `research/pso/`: the story flow decode. `FLOW.md` is the lab record, `findings/*.md` the per-question write-ups,
  `*.py` the tools (most read SP).
- `research/live/`: the live-test tools.
  - `livetest.ps1` (begin | use | install | launch | run | log | g | saves | close | end). It parks the real saves
    and never launches on them. It always drives the game through `gamectl2.ps1`.
  - `gamectl2.ps1` (launch | shot | keys | state through VIctory's keys file and PrintWindow, no focus needed).
  - `lt_active.py`, and `skiploop.ps1` (the Route R driver loop).
  - in `lt/`: `cand.ps1` (load test of one candidate save), `finalseries.ps1` (the series of 2026-12-03),
    `pageskip.js` (a skip through the built page in headless Chrome, writes the save), `written.js`, `stamp.js` and
    smaller checks.

  Their outputs go to `research/live/lt` (git-ignored). The outputs of the 2026-12-02/03 runs are in SP `lt/`. The
  console lines they send (`flow`, `flow pass`, `flow active`, `flow ctl` and so on) are ViceHook's flow commands.
  They were released in ViceHook 0.4.0 (2026-12-10); the tests of 2026-12-02/03 ran with a build of its branch.
  `skiploop.ps1` arms the missions that start by themselves with 0.4.0's `flow arm`, not a burst of `flow pass` lines.

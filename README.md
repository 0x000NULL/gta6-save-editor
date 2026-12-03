# gta6-save-editor

Builds `editor.html`, the in-browser save editor for the GTA VI saves VIctory writes
(title build v1.0.2.1), published at
https://projects.ethanaldrich.net/gta6-save-editor/editor.html.

The save format is written up in the site's
[`FORMAT.txt`](https://projects.ethanaldrich.net/gta6-save-editor/FORMAT.txt)
(source: `projects.ethanaldrich.net/site/gta6-save-editor/FORMAT.txt`).

## What the page does

It opens VIctory's F1 EXPORT SAVE zip (or a `saves` folder), edits any field of the
story, player and settings containers, and downloads a zip that F1 IMPORT SAVE takes.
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

    python mksnap.py        # runs the signer natively + in the Python interpreter -> wbsnap.json (~5 min)
    python jsgen.py         # wbsnap.json -> wbsign.js (the signer compiled to JS)
    node wbtest.js          # wbsign.js against the native signer's 40 vectors
    python -I research/pso/storyflow_build.py <SP> storyflow.json   # the story skip's data; mkeditor needs it (see below)
    python mkeditor.py build/editor.html                  # embeds storyskip.js and storyflow.json too (page ~2.9 MB)
    node coretest.js <saves root>/0009000000000001/00000000-0000-0000-0000-00007952987a
    node test/e2e.js build/editor.html <same saves dir>   # headless Chrome: every tab, edits, rebuild; on a save before
                                                          # chapter 2 (e.g. Lab Fees) also a story skip to chapter 2 through
                                                          # the Missions tab, compared with storyskip.js's own output
    python gamecheck.py test/out-story-0 test/out-story-1  # the game's own load checks, run natively
    python gamecheck.py test/out-story-skip-0 test/out-story-skip-1   # the same on the e2e story skip's output

The saves dir holds one folder per container, as VIctory keeps them: `SARC00NN~<16 hex>/vN/{0,1,manifest}`,
`Player~…/vN/…` and `SettingsProfileSettings~…/vN/…`.

Story skip (`storyskip.js`, data `storyflow.json`; SP = the research scratch folder with `a47.json`, `wf1/`, `alltext.pkl`):

    python -I research/pso/storyflow_build.py <SP> storyflow.json   # graph, behaviours, chain to the end, missions (~1 MB)
    node test/mkskip.js --selftest                                  # checks catch tampering; a no-op skip changes nothing
    node test/skiptest.js                                           # engine vs the game's own saves of 2026-12-02 + candidate 'play'
    node test/mkskip.js <save dir> <target> H:/GTA6/save-backups/skip-candidates/<name> [--slot SARC0009] [--label TEXT] [--ending A|B] [--pass] [--drop-ahead]
                                                                    # target: content node hex, mission id, 'chapter N' or 'end'

Then copy `build/editor.html` to `projects.ethanaldrich.net/site/gta6-save-editor/` and
deploy that folder (see that repo's README; this page is not under its standing approval).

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
| `storyflow.json` | the story flow data `storyskip.js` runs on: graph, node behaviours, chain New Game -> end, missions in flow order. `mkeditor.py` embeds it in the page, so the page cannot be built without it | `python -I research/pso/storyflow_build.py <SP> storyflow.json` (inputs: SP `a47.json`, `wf1/branch`, `wf1/structure/store2.json`, `wf1/ch2entry/completion_filter.json`, `alltext.pkl`; repo `research/pso/fullchain.json`, `storydeps.json`, `flowfacts.json`) |
| `itemnames.json` | inventory item hash -> English name (738 of 28,029 items) | `names/mkitems.py <0691181643bace08.bin> <story000.rpf/4eb207b7227d3a40.zmt> itemnames.json` |

## Files

- `native.py`: maps the exe at 0x140000000 in-process, binds the CRT, runs the crypto library's init.
- `signer.py`, `x86i.py`: the native signer and a Python x86-64 interpreter for its code (records pages read).
- `reach.py`, `mksnap.py`, `jsgen.py`: reachability, snapshot, x86 -> JS compiler.
- `savecore.tmpl.js`: the format core (AES-CTR, LZ4, JSAV, checksums, zip). `editor.tmpl.html`: the page.
- `storyskip.js`: the story skip (no Node / DOM): runner_sim + fullchain's goal planner ported to JS, and the save rules of
  `research/pso/findings/savetruth.md`. `skip(G, texts, target)`, `complete(G, texts, node)`, `missions(G, texts)`.
  The page's Missions tab runs it (see "Story skip" below); `test/mkskip.js` is the command-line twin.
- `wbaes.py`, `sha256c.py`, `hdrhash.py`, `lz4b.py`: Python references of each layer.
- `research/`: one-off cdb traces and helpers from the reverse engineering. Paths in them point
  at a research scratch folder; edit before reuse. Under cdb the game runs at ~3 fps (VIctory's
  access-violation-based tracking), so attach only around the event and cap breakpoint hits.

## Story skip

The Missions tab lists every mission of the game's story flow (266 content nodes; variants of one chain step folded
into one row) by chapter in flow order, each with its state in the open save: done (its completion record is there
and the story reached it, or for missions without one, the flow ran past it), on offer (in progress), cut off (its
content ended without a result), not yet (with the chain steps it waits for). It shows where the story is (the
FlowChapterN holder in progress) and offers "Start of chapter 2..5", "End of story" (with the Protective Custody
outcome), "Skip story to here" on every row not yet reached, and "Complete" on offered missions. Every action runs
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
rows leave (collectables and so on; the game's autosaves after a load agree to 1e-5), and never less than two
known terms: a story row raised by hand without its total would leave less than nothing. +0x154 (`StorySkip.menuWord`): total % and story % (x 1.27) and the
index of the last completed mission in the game's mission list; that index is known for 13 missions (storyflow.json
`menuIndex`, read from game autosaves), else the old one stays and the load menu shows the old name until the game's
first autosave. Not written: what the skipped missions' own scripts hand out (money, bank ledger, items, vehicles,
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
`test/e2e.js` checks that the page's skip equals the engine's own output, field by field (flowdiff) and block by
block.

Limits: the chapter's first mission can start by itself the moment a chapter-start save loads (chapter 4 every
time, chapters 5 and 2 once each; at chapter 3 it stayed on offer); "Complete" on its row skips past it. With the drop unticked, a
hand-added record of a mission the skip passes stays as it was and the pass hook adds nothing for it (the game's
rule), so its backfill and last-mission stat are missing; with the drop (the default) that record counts as not
there and the pass writes them. Side jobs the way to the end never starts keep their hand-added records, and they
can bring the story % to 100 before the end (the preview says so). Many side jobs off the chain cannot be reached.
Which ending each Protective Custody outcome gives is not known.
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

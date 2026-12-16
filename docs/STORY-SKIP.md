# Story skip

The Missions tab lists every mission of the game's story flow, by chapter and in flow order. There are 266 content
nodes. Variants of one chain step are folded into one row. Each mission shows its state in the open save:

- done: its completion record is there and the story reached it. For a mission without a record, the flow ran past
  it.
- on offer (in progress)
- cut off: its content ended without a result
- not yet, with the chain steps it's waiting for

The tab shows where the story is (the FlowChapterN holder in progress). It has these actions:

- "Start of chapter 2..5" and "End of story" (with the Protective Custody outcome)
- "Skip story to here" on every row that hasn't been reached yet
- "Complete" on missions that are on offer
- "Go back to here" on story missions that are done, and "Go back to the start" on chapters that were reached

Every action runs `storyskip.js` in the page and shows a preview first. The preview has the missions passed, counts,
completion %, what's on offer afterwards, and what a skip doesn't give. Apply only replaces the blocks the engine
changed. It sets the header the way the game's autosave would: label `(Autosave) <last mission>`, +0x158 %, the
load-menu word +0x154. Undo puts them back.

Expert mode adds the full report and node ids. The old "mark done" (completion record only, in walkthrough order)
moved there as "record only". Lossless numbers need `JSON.rawJSON`. Browsers without it get the old walkthrough
list.

## Which save

The zip or folder can have several story saves. The page edits the one the game opens. That's the newest by header
time (blob 0 +0x20, mirrored at blob 1 +0x10). "Save files" marks it and can switch to another. On download the
edited story save gets the current time, so the game opens it. I tested that twice: the game picks the newest header
time, and file times do not matter. Another story save with changes gets the current time less a second. "Save
files" says so.

## Records ahead of the story

A completion record does not prove a mission ran. The old "mark done" wrote records only. `aheadOf` calls a type-1
record of the mission table "ahead of the story" in two cases. Its content is in progress, or it's started later on
the planner's way to the end, played without looking at records. Such a mission reads not done (expert mode: "record
only"). Skips and Complete play it like any other. A skip removes the ones still ahead afterwards. That's the
preview's checkbox, ticked by default, or `--drop-ahead` in `mkskip.js`.

These are never removed: other types, ids outside the mission table, records of missions passed or ended, and the
ids the pass hook adds beside a record. In the game's own saves of 2026-12-02 the only records ahead are the Lab Fees
playthrough's 4 hand-added ones (Ocean Beach, Party Hard, Adventures in Babysitting, Child's Play).

## What it writes

It writes:

- ScriptFlow (in progress, finished, content GUIDs)
- ScriptGameCompletion, ContentTags, ScriptContentPersistent flags, Discovery and its order
- in Stats_2, the stats 702d5a0c, 88b7a27f, story % and total %
- the header (label, +0x158, +0x154, time)

Story % = min(100, 0.99 x type-1 records), and 100 at the end. +0x158 holds the total % (as the game wrote it).

Total % = half the story % plus the rest the source save's own two rows leave (collectables and so on). The game's
autosaves after a load agree to 1e-5. It's never less than the old formula's terms fitted on the Lab Fees saves
(0.02 x stat 986f9d9b + 0.01 x 7f85cc27 + 0.076508). Without that floor, a story row raised by hand without its total
(the real manual save) would leave less than nothing.

+0x154 (`StorySkip.menuWord`) holds three things:

- total % and story %, each min(127, round(1.27 x %))
- the index of the last completed mission in the game's mission list

That index is a stored field of records from a data file of type 0x78 that was not found (findings/wf2.md). It's
known for 16 missions (storyflow.json `menuIndex`, read from game autosaves). For the rest the old one stays. Then the
load menu shows the old name until the game's first autosave.

### Award cash

The story's own award nodes pay cash on the way (storyflow.json `awards`, from catalog_awards_sp). It's in the report
(`cash`, `awards`). The page adds it to Jason's or Lucia's cash, capped at $20,000. The preview asks whom, since the
data rarely says.

Not written: what the skipped missions' own scripts hand out (bank ledger, items, vehicles, contacts and texts,
unlocks, social / news, heist and payment records, objective records, script-only tokens), stat 6c7628d0, and the
2c89e9c5 counters.

## What was tested

The 18 results from Lab Fees to chapter 2 were delivered live on 2026-12-02. The game wrote its own saves on the way.
The engine reproduces those steps (`test/skiptest.js`).

These loaded in the game on 2026-12-03 (the final series, `research/pso/FLOW.md` "Offline skip"). The page made all
of them from chapter 1 saves:

- the end of the story, from the Lab Fees save and from a save with 62 hand-added records
- the starts of chapters 2 and 3 (24 / 16 hand-added records removed)
- the starts of chapters 4 and 5

All loaded. After the ends the game was in its after-the-finale state. It autosaved "The End of the Road" with the
records, story 100 % and the load-menu word as written. With an older save beside it, the game opened the edited one.
Chapters 2 and 3: free roam, and the game's autosave with the right mission in the load menu. Chapter 5: the game's
autosave ("Starting From Zero"). Chapter 4: the chapter's first mission started by itself (no autosave; the load menu
kept the old name).

Saves of an earlier build loaded the same way on 2026-12-02. One more mission result given live on its chapter 3 save
moved the story on.

Not tested: playing missions by hand after a skip, the rewards of the skipped missions, browsers other than Chrome.

A save made by the page after the total % fix (`final2-end-real`) loaded, and the game changed none of its numbers.
That was before the fallback to the old terms was added. The deployed build's save from the same source differs from
it in the header time only. `test/e2e.js` checks that the page's skip equals the engine's own output, field by field
(flowdiff) and block by block.

## Where the test saves are (2026-12-03)

The saves built by the skip are in `H:/GTA6/save-backups/skip-candidates`:

- `final-*`: the page-made saves of the final series
- `final-end-real-slot1` (built by mkskip): the end save that was installed into the real saves
- `final2-end-real`, `final3-end-real`: later page builds from the real autosave
- `final2-ch5-lf`: a later page build of the chapter 5 start from Lab Fees, no load test of it recorded
- `_prev-before-engine-fix`: the first build's candidates, loaded 2026-12-02
- `ch3`, `ch4`, `ch5`, `end`, `end-from-labfees`, `end-from-real-auto`: the same targets rebuilt with `mkskip.js` on
  2026-12-02 18:24-18:27, no load test of them recorded
- `_discard-wrong-source`, `_final-end-real-slot1-old-total`: superseded

The saves kept from the live tests are in `H:/GTA6/save-backups/tests-20261202`: keep-* stages, cand-*-autosave-*
(the game's autosaves after loading a candidate), and run-N test folders moved aside.

My real saves as they were before the end-of-story tests are in
`H:/GTA6/save-backups/real-saves-20261203-before-endgame` (sha256 list beside it). The game's saves folder holds them
again, plus the end-of-story save in SARC0001. The live-test tools are in `research/live` (see "Files" in
[BUILDING.md](BUILDING.md#files)). The game is driven only through VIctory's keys file and PrintWindow.

## Limits

A mission with no intro script starts by itself as soon as it is on offer. That's the launch table; 14 of 14 seen in
play fit (findings/wf2.md). 27 story missions do this, and the Missions tab tags them "starts by itself". A skip
that stops in front of one warns and offers "Skip past it instead" (its result delivered too). So the save loads into
free roam.

With the drop unticked, a hand-added record of a mission the skip passes stays as it was. The pass hook adds nothing
for it (the game's rule), so its backfill and last-mission stat are missing. With the drop (the default) that record
counts as not there, and the pass writes them.

Side jobs the way to the end never starts keep their hand-added records. They can bring the story % to 100 before the
end, and the preview says so. Many side jobs off the chain can't be reached.

Protective Custody (read from its script, not checked in game):

- ending A (code 0) is shooting Mendez, or taking his deal with Jason and Lucia's relationship at 3/4 or 4/4. Then
  Brian gives The End of the Road and one more job.
- ending B (code 1) is taking the deal at 1/4 or 2/4.

## Going back (`StorySkip.rewind`)

`unwind` resets what the story graph and the pass hook own in the six blocks. It puts them back to the game's first
autosave of a new game (storyflow.json `start`, made by `research/pso/mkstart.js` from larp's own "(Autosave)
Prologue" of 2026-12-07). That covers:

- the in-progress and finished lists, and the graph's content GUIDs
- the tokens and flags the graph writes or tests
- the completion records of the mission table and the pass hook's extras
- the missions' Discovery entries and order
- stats 702d5a0c and 88b7a27f

Then the forward skip runs to the target. Everything else stays: map discoveries, collectables, script tokens and
flags the graph never reads, and what the later missions handed out.

`test/rewindtest.js` goes from three saves the game wrote (chapter 3, mid chapter 5, the end) to chapter 2, chapter 3
and Lab Fees. The result equals the forward skip from the Prologue in every owned part. Only the six story blocks
change, and the rebuilt save passes the game's load checks. It hasn't been loaded in the game yet.

A target the replay from a new game can't reach is refused. That's a branch decided by play, such as Dubious
Provenance in the real saves.

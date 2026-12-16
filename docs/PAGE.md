# What the page does

## Opening and saving

The page opens the zip from VIctory's F1 EXPORT SAVE (or a `saves` folder). You can edit any field of the story,
player and settings containers, and then download a zip that F1 IMPORT SAVE takes.

larp (https://git.larpcity.xyz/larpcity/larp) keeps the same containers in `Larp\data\7952987A\saves`
(`LARP_DATA_DIR`, or `%LOCALAPPDATA%\larp\data` when that's unset), and it doesn't have an export or import menu. So
with larp you open the `saves` folder, and you unzip the download into the folder that holds `saves`, with the game
closed. If you open a folder above `saves`, it's cut down to `saves/...` so the zip always lands in the right place.

This was checked on 2026-12-07 on a copy of saves that larp wrote. The round trip was byte for byte, the game's own
load checks passed on the rebuilt story save, and it was unzipped and read again. An edited save also loaded in the
game under larp the same day. That one was a chapter 5 start made by `test/mkskip.js` from the Lab Fees save, and the
game then autosaved "Starting From Zero".

VODKA (https://github.com/skuza-oss/vodka) is a fork of larp, and it writes the same containers in the same layout. Its
data folder is `%LOCALAPPDATA%\larp\data` (the same one larp uses), or `data` beside `vodka.exe` for a portable install,
so its `saves` folder is in `data\7952987A` there. Its launcher keeps backups beside `saves`, in
`saves-backup-v1-<time>\saves`. When you open a folder above `saves`, folders below it named `saves-…` are left out, so
a backup never gets mixed into the live save. A round trip of every container VODKA wrote is part of `node test/all.js`
(`coretest VODKA`). An edited save hasn't been loaded in the game under VODKA yet.

A PlayStation save (an `sdimg_…` file, a Sony PFS image) is encrypted with the console's own key. The page names it
as one and can't open it.

In Chrome and Edge, "Open saves folder to write back" opens the folder through the File System Access API. The edited
files then get written over the opened ones and read back, so there's no unzipping. It works the same for VIctory, larp
and VODKA.

## Before it writes anything

Before anything is written, the page lists what's going to change, in the same words the tabs used ("Money: Lucia's
cash: 20000 → 5000"). Most lines have an undo. The first download also downloads the save exactly as it was opened
(`… ORIGINAL backup ….zip`), and "Back up original" in the bar does that any time.

If a save doesn't have what every save of build 1.0.2.1 has (`gamebuild.py` `SAVE`: the header and document versions,
`MasterVersion.saveVersion`, and the 82 blocks of the schema), you get a warning that names the difference, and you
have to tick a box to download.

## Quick changes

These are above each tab, and each one goes through the tabs' setters:

- max money: $20,000 each for Jason and Lucia, which is the cash slot's cap
- all collectibles: every one the save lists
- everything unlocked: 818 items that the game's own awards unlock and nothing locks again (`names/mkunlocks.py`).
  This hasn't been checked in game.

The Money and Items tabs call inventories c0000003 and c0000002 Jason's and Lucia's (those are the owners in the item
database). Before, they were called "wallet" and "house stash".

## Presets

The presets are below the quick changes. They're made from the save you opened, and no save is hosted anywhere.

- "Story complete + max money + all collectibles" is the Missions tab's End of story, and then those two quick
  changes.
- There's a select with "Right after the prologue" and "Start of chapter 2" to "5", with "+ max money".

The story part is the Missions tab's own skip. You get the same preview (including what a skip doesn't give), Apply,
and one Undo. The Undo also takes back the quick changes the preset ran, because every block they change joins the
skip's undo. The list before download shows it as a "Story:" line, and its undo takes back the last skip applied.

If part of a preset can't apply, it's named in the status line and the rest still applies. A save with no cash items
yet gets no max money. A story that's already past the target is refused, and you're offered "Apply max money only"
(or "Apply max money and all collectibles only"). Presets only go forward, like the Missions tab's chapter buttons. A
chapter start that the save is at or past is refused, and going back is only in the Missions tab.

"Right after the prologue" is `StorySkip.skip`'s `'chapter 1'` (the Prologue and Gone Fishing passed, and Unwanted
Attention, Lab Fees, Gear Up and Just a Scratch on offer). It's for a save made during the prologue. A save from
early in the prologue (larp's (Autosave) Prologue of 2026-12-07) has no cash items yet, and the skip doesn't hand
them out, so there max money is named as not applied.

What hasn't been checked in game: that skip, and a preset with max money or collectibles as one save. Checked on
their own: the skips to chapters 2 to 5 and to the end, and money. Marking collectibles found was checked on five
(notes.tsv e4fcc5fa), not on every one at once.

From the game's own (Autosave) Prologue of 2026-11-30, `'chapter 1'` leaves the completion records and finished steps
of the game's own (Autosave) Gone Fishing of that playthrough. The steps in progress differ (`test/skiptest.js` (h)).

No preset is the game's 100 % completion. 35 categories count toward it, and the page can't write all of them.

The offline research behind these (the self-starting missions, the award cash, the endings and the paint names) is in
`research/pso/findings/wf2.md`.

## The story save

All 82 of the story save's blocks are named, and every field is typed from the game's own save schema (its parser
reflection data). That's why lists can grow and shrink, and new entries have the fields the game writes. The tabs
group the blocks: characters, stats, inventory, money, vehicles, story, collectables, unlocks and phone. There's also
a tab with every block, and a search.

For the story save the page decrypts it (white-box AES-256-CTR), decompresses it (LZ4), edits the JSAV/JSON document,
and rebuilds every size and checksum and the 32-byte tag. The tag is computed by the game's own signing routine
compiled to JavaScript (`wbsign.js`). A save rebuilt by the page loaded in the game on 2026-11-30.

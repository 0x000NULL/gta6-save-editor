# What the page does

## Opening and saving

The page opens the zip from VIctory's F1 EXPORT SAVE ("Open zip") or a `saves` folder ("Open folder"). You can also
drop either one on the page. "Open another save" in the bar takes a new zip later. You can edit any field of the story,
player and settings containers. Then you download a zip that F1 IMPORT SAVE takes.

larp (https://git.larpcity.xyz/larpcity/larp) keeps the same containers in `Larp\data\7952987A\saves`. That's
`LARP_DATA_DIR`, or `%LOCALAPPDATA%\larp\data` when that's unset. It doesn't have an export or import menu. So with
larp you open the `saves` folder. Close the game, then unzip the download into the folder that holds `saves`. If you
open a folder above `saves`, it's cut down to `saves/...`, so the zip always lands in the right place.

I checked this on 2026-12-07 on a copy of saves that larp wrote. The round trip was byte for byte. The game's own
load checks passed on the rebuilt story save, and it was unzipped and read again. An edited save also loaded in the
game under larp the same day. That one was a chapter 5 start made by `test/mkskip.js` from the Lab Fees save. The
game then autosaved "Starting From Zero".

VODKA is a fork of larp. It writes the same containers in the same layout. To find its `saves` folder, open Saves in
VODKA's launcher and press "Open folder". These are the folders in the code of VODKA 0.8.1 and AmericasLauncher 3.7.4:

- With VODKA's launcher it's `%APPDATA%\app.skuza.vodka\data\7952987A\saves`. If there's already a `data` folder in the
  game folder or beside the launcher on the first start, it uses that one.
- For a portable install it's `data\7952987A\saves` beside `vodka.exe`.
- If AmericasLauncher set it up, it's `%LOCALAPPDATA%\vodka\data\7952987A\saves`.
- If you start `vodka.exe` without a launcher, it's `data\7952987A\saves` beside it. If there's no `data` folder there,
  it's `%LOCALAPPDATA%\larp\data\7952987A\saves`, the same one larp uses.

The other launchers are on https://vicehook.com/save-editor/save-location.html.

VODKA's launcher keeps backups beside `saves`, in `saves-backup-v1-<time>\saves`. When you open a folder above `saves`,
folders below it named `saves-…` are left out. So a backup never gets mixed into the live save. A round trip of every
container VODKA wrote is part of `node test/all.js` (`coretest VODKA`). An edited save hasn't been loaded in the game
under VODKA yet.

A mod can store files of its own inside a save, next to the game's two. Then the game's save isn't file 0 any more. The
page reads the container's `manifest` to find "Save Game Data" and "Save Game Header". It writes your changes back to
those same two files and leaves the mod's files as they are. Without a manifest it can read, it takes files 0 and 1.
`test/modded.js` checks this on made-up saves. One of our own test saves with three extra files in it, its money edited,
loaded in the game under larp on 2026-12-27, and the game had the edited money. It hasn't been tried under VIctory.

A PlayStation save (an `sdimg_…` file, a Sony PFS image) is encrypted with the console's own key. The page says
what it is and can't open it.

In Chrome and Edge, "Open saves folder to write back" opens the folder through the File System Access API. The
edited files then get written over the opened ones and read back. So there's no unzipping. It works the same for
VIctory, larp and VODKA.

The first write back asks where to save the `… ORIGINAL backup ….zip`. The page saves it there and reads it back
before it touches the folder. If you cancel, or the backup can't be saved or reads back different, nothing is written.
A second write back doesn't ask again. The backup stays the save as you first opened it.

If a write stops partway, or a file reads back different, the save may not load. The page names the files it replaced,
and the folder to unzip the ORIGINAL backup into. It goes by the folder you opened, so it's right for a copy too. You
can also write again: the next write covers those files too, even if you undid the change. If you open the folder again
and it doesn't load, the page keeps the save it had, with your changes and the original.
If the very first file can't be written, the page says that nothing was written.

## Before it writes anything

"Download edited save" in the bar doesn't download yet. First the page lists what's going to change. It uses the same words the tabs used ("Money:
Lucia's wallet: 20000 → 5000"). Most lines have an "undo". Under the list, "Download edited save" makes the zip. "Write into the folder" is there too
when you opened the folder to write back. "Back" closes the list, and your changes stay. The first download also downloads the save as it was opened
(`… ORIGINAL backup ….zip`). "Back up original" in the bar does that any time, also after a write back. A write back
still asks for its own backup after a download, because the page can't tell if a download was cancelled.

Every save of build 1.0.2.1 has the things in `gamebuild.py` `SAVE`: the header and document versions,
`MasterVersion.saveVersion`, and the 82 blocks of the schema. If a save doesn't, you get a warning that names the
difference. You have to tick a box to download.

## The tabs

The page starts in the simple view, with seven tabs in plain words:

- "Jason & Lucia": the relationship score, and each one's score toward the other. The game kept a score raised from
  36 to 80 (tested 2026-12-01).
- "Stats": kills, distances, skills and the other numbers the game counts. Type in the filter to find one. Stats at
  zero are hidden until you untick "only stats above zero". The table shows the first 400 matches.
- "Items": what Jason and Lucia have, with a count you can change. Ammo counts were tested in game. Only items with a
  name in the game's English text are listed. You can't add an item that isn't in the save.
- "Money": see [Money](#money).
- "Cars": each owned car's model, plate and body damage. A plate takes up to 8 characters. The repair button takes the
  dents off. The tests check that the page writes both right. There's no record of a check of either in the game.
- "Missions": every mission in story order, see [STORY-SKIP.md](STORY-SKIP.md). A chapter you haven't reached has
  "Skip to the start". Once a skip is applied there's an "Undo: ..." button for it, and "Cancel" closes a preview.
- "Collectibles": every collectible by set. Tick one to mark it found, or use "mark all found" on a set.

If the zip holds more than one story save, "Save files" at the bottom lists them. "Edit this save instead" switches.

### Expert mode

"Show expert tools" is under Expert mode at the bottom of the page. The browser remembers it. It adds:

- the Unlocks and Phone & media tabs, a tab with every block, and a search
- the player profile and the settings
- in the vehicles tab: where a car is parked, its parts and paint, and a look code you can paste onto another car
- the bank ledger, and stats and items without a known name
- "raw JSON" on a block. "apply" keeps your text if it's valid JSON, and "back" drops it. Nothing else checks it, and
  the game reads what it finds.

## Quick changes

These are above each tab. Each one goes through the tabs' setters:

- "Max money": $20,000 in Jason's and Lucia's wallets, and in Jason's home stash while there is one. That's the cap
  of the slot they're in. Checking and savings are set in the Money tab.
- "All collectibles": every one the save lists
- "Everything unlocked": 818 items that the game's own awards unlock and nothing locks again (`names/mkunlocks.py`).
  This hasn't been checked in game.

## Money

The Money tab shows five amounts: Jason's wallet, Lucia's wallet, Jason's home stash, BuckMe checking and Family
Savings. Each is cash in Inventory_2, and the slot a stack sits in sets its cap. Checking and savings are one stack
per tier, so the tab shows the total and then each tier:

- checking: $15,000 + $85,000 + $400,000 + $1,500,000 (Standard, Silver, Gold, Black: limits of $15k, $100k, $500k
  and $2M)
- savings: $5,000 + $95,000 + $400,000 + $500,000 + $1,000,000 (goals of $5k, $100k, $500k, $1M and $2M)

You type the total and the page fills the tiers in order, each up to its cap. It never adds a stack, so the most an
account can hold is the caps of the stacks the save has. Anything over that is left out and the status line says so.
An empty account or wallet has no stack, so it can't be set. A change also moves the copy the game keeps in its
stats, and an account change adds one entry to the ledger (ScriptBankLedger) with the difference. The checking list
keeps 100 entries, so the oldest one goes.

If a tier holds more than its cap, the tab says so and offers "Fix". It moves the extra up into the higher tiers and
keeps the total. A mod menu can put savings past its tier caps. Then the game doesn't count the savings goals, and
the checking limit stays low. One player fixed that by hand this way and got the $500,000 checking limit back.

While checking or savings are over their caps, the Money tab has a small red ! on its name (in the simple and the
expert view). Its tooltip says which one. Fix takes the flag away once nothing is over.

The page hasn't loaded an account change or a Fix in the game itself yet. The research is in
[research/pso/findings/money.md](../research/pso/findings/money.md).

## Presets

The presets are below the quick changes. They're made from the save you opened. No save is hosted anywhere.

- "Story complete + max money + all collectibles" is the Missions tab's End of story, then those two quick changes.
- There's a select with "Right after the prologue" and "Start of chapter 2" to "5", with "+ max money". "Skip there" opens the preview.

The story part is the Missions tab's own skip. You get the same preview (including what a skip doesn't give), "Apply",
"Cancel" and one Undo. The Undo also takes back the quick changes the preset ran. That's because every block they change
joins the skip's undo. The list before download shows it as a "Story:" line. Its undo takes back the last skip
applied.

The chapter 2 preset (and the Missions tab's "Start of chapter 2") also makes Lucia the character you play, with a
box in the preview that's ticked by default. [STORY-SKIP.md](STORY-SKIP.md) has what it writes and how it was checked.

If part of a preset can't apply, the status line names it and the rest still applies. A save with no cash items yet
gets no max money. A story that's already past the target is refused. You're offered "Apply max money only" (or
"Apply max money and all collectibles only"). Presets only go forward, like the Missions tab's chapter buttons. A
chapter start that the save is at or past is refused. Going back is only in the Missions tab.

"Right after the prologue" is `StorySkip.skip`'s `'chapter 1'`. That's the Prologue and Gone Fishing passed, and
Unwanted Attention, Lab Fees, Gear Up and Just a Scratch on offer. It's for a save made during the prologue. A save
from early in the prologue (larp's (Autosave) Prologue of 2026-12-07) has no cash items yet. The skip doesn't hand
them out, so there max money is named as not applied.

Not checked in game: that skip, and a preset with max money or collectibles as one save. Checked on their own: the
skips to chapters 2 to 5 and to the end, and money. Marking collectibles found was checked on five (notes.tsv
e4fcc5fa), not on every one at once.

Start from the game's own (Autosave) Prologue of 2026-11-30. `'chapter 1'` then leaves the completion records and
finished steps of the game's own (Autosave) Gone Fishing of that playthrough. The steps in progress differ
(`test/skiptest.js` (h)).

No preset is the game's 100 % completion. 35 categories count toward it, and the page can't write all of them.

The offline research behind these is in `research/pso/findings/wf2.md`. That's the self-starting missions, the
award cash, the endings and the paint names.

## The story save

All 82 of the story save's blocks are named. Every field is typed from the game's own save schema (its parser
reflection data). That's why lists can grow and shrink, and new entries have the fields the game writes. The tabs
group the blocks: characters, stats, inventory, money, vehicles, story, collectables, unlocks and phone. There's also
a tab with every block, and a search.

For the story save, the page decrypts it (white-box AES-256-CTR) and decompresses it (LZ4). It edits the JSAV/JSON
document. Then it rebuilds every size and checksum and the 32-byte tag. The tag comes from the game's own signing
routine, compiled to JavaScript (`wbsign.js`). A save rebuilt by the page loaded in the game on 2026-11-30.

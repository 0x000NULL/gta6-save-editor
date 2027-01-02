# gta6-save-editor

A free GTA 6 save editor for larp, VODKA and VIctory saves on PC. It runs in your browser and nothing gets uploaded.

- Open the editor: https://vicehook.com/save-editor/editor.html
- Find your save folder: https://vicehook.com/save-editor/save-location.html

You open your save, change what you want, and download a new one the game loads. It's for the story saves of title
build v1.0.2.1 on Xbox Series. This repo builds the page, `editor.html`.

It's MIT licensed (see [LICENSE](LICENSE)). The inputs the build reads from the game (the `*.json` and `*.bin` files)
aren't committed.

[`FORMAT.txt`](https://vicehook.com/save-editor/FORMAT.txt.html) on the project page has the save
format. There's a longer write-up on my blog:
[Reverse-engineering GTA VI's save files](https://ethanaldrich.org/blog/gta6-save-format).

## Using it

- With VIctory, F1 EXPORT SAVE makes a zip. Open that zip in the page, make your changes and download. Then bring
  it back in with F1 IMPORT SAVE.
- larp doesn't have an export or import menu. Open the `saves` folder (`Larp\data\7952987A\saves`). Close the game,
  then unzip the download into the folder that holds `saves`.
- VODKA works the same way as larp. To find its `saves` folder, open Saves in VODKA's launcher and press
  "Open folder". That's normally `%APPDATA%\app.skuza.vodka\data\7952987A\saves`. For a portable install it's
  `data\7952987A\saves` beside `vodka.exe`. If AmericasLauncher set it up, it's
  `%LOCALAPPDATA%\vodka\data\7952987A\saves`. If you start `vodka.exe` without a launcher and there's no `data` folder
  beside it, it's `%LOCALAPPDATA%\larp\data\7952987A\saves`.
- The folders for other launchers are in [the full list](https://vicehook.com/save-editor/save-location.html).
- In Chrome and Edge you can also use "Open saves folder to write back". It writes the edited files over the ones
  you opened.

Saves from a modded game open too. If a mod keeps files of its own inside the save, the page leaves them as they are.

PlayStation saves (`sdimg_…` files) can't be opened. They're encrypted with the console's own key.

Before it writes anything, the page lists every change. The first download also gives you a backup of the save as
you opened it. A write back asks where to save that backup first, and writes nothing if you cancel.

## What it can change

It can change any field in the story, player and settings containers. The story save's 82 blocks are all named. The
tabs group them: characters, stats, inventory, money, vehicles, story, collectables, unlocks and phone.

The Money tab has both wallets, Jason's home stash, BuckMe checking and Family Savings. Checking and savings are
stored as one stack per tier, each with its own cap. The tab sets the total and fills the tiers in order. If a tier
is over its cap (a mod menu can do that), Fix moves the extra up. That has to be right for the game to count your
savings goals and raise the checking limit.

There are also quick changes and presets:

- max money ($20,000 in each wallet, the most a wallet holds)
- all collectibles
- everything unlocked (818 items; this one hasn't been checked in game)
- story presets: right after the prologue, the start of chapters 2 to 5, or story complete

The Missions tab lists the story's missions. It can skip the story forward to any of them. It can also complete a
mission that's on offer, or go back. A skip doesn't give you what the skipped missions' own scripts hand out, like
items, vehicles and unlocks. A skip to the start of chapter 2 also makes Lucia the character you play, unless you
untick that box. The game starts the chapter with her.

[docs/PAGE.md](docs/PAGE.md) has more about the page. [docs/STORY-SKIP.md](docs/STORY-SKIP.md) has more about the
story skip.

## What's been tested

- A save rebuilt by the page loaded in the game on 2026-11-30.
- Story skips to the starts of chapters 2, 3, 4 and 5 and to the end of the story loaded in the game on 2026-12-03.
- An edited save loaded in the game under larp on 2026-12-07.
- A chapter 2 start with Lucia as the character you play loaded in the game under larp on 2026-12-19. The game started
  What's in the Bag? by itself. The same skip without her loaded as Jason in free roam.
- A test save with three extra files in it, the way a mod stores them, loaded in the game under larp on 2026-12-27 with
  its edited money.
- Every save VODKA wrote opens and rebuilds byte for byte in the tests. An edited one hasn't been loaded in the game
  under VODKA yet.

Not tested: playing missions by hand after a skip, the rewards of the skipped missions, and browsers other than
Chrome. Going back passes its tests, but I haven't loaded it in the game yet.

## How it works

The story save is encrypted with white-box AES-256-CTR and compressed with LZ4. Inside it is a JSAV/JSON document.
The page decrypts and decompresses it and edits the document. Then it rebuilds every size, every checksum and the
32-byte tag. The tag comes from the game's own signing routine, compiled to JavaScript (`wbsign.js`). Every field is
typed from the game's own save schema. So lists can grow and shrink, and new entries have the fields the game writes.

[docs/SCHEMA.md](docs/SCHEMA.md) has how the schema and the names were read out of the running game.

## Building

You need Windows, Python 3.13 with `capstone`, Node 24 for the tests, and the game's exe.

    node test/all.js        # builds the page and runs every test, plus the game's load checks on every output

[docs/BUILDING.md](docs/BUILDING.md) has every build step, the inputs that are never committed, and what each file
is. [UPDATING.md](UPDATING.md) says what to redo when the game updates.

## Help

Ask in the [Discord server](https://discord.gg/JMUHz5CDF3). If you're pretty sure it's a bug, open an
[issue](https://github.com/0x000NULL/gta6-save-editor/issues) and keep the backup the page downloaded.

## How it's built

Most of this code is written by an AI coding agent. I set the goals and the rules, write some
of the code myself and review the rest. I test releases in the game before they ship.

## Also for GTA VI

- [ViceHook](https://github.com/0x000NULL/vicehook) is a script hook, .asi plugin loader and mod menu (ViceMenu) for
  GTA VI story mode on Xbox Series. It works under any Xbox compatibility layer.
  [Project page](https://vicehook.com/)
- [vicerpf](https://github.com/0x000NULL/vicerpf) is an OpenIV-style tool for GTA VI's RPF9 archives: list, extract,
  search, mount, convert and repack. [Project page](https://vicehook.com/vicerpf/)
- Format write-ups: [NATIVES.txt](https://vicehook.com/NATIVES.txt.html) (GTA VI's natives and
  script VM), [RPF9 archives](https://vicehook.com/vicerpf/FORMAT.txt.html) and
  [save files](https://vicehook.com/save-editor/FORMAT.txt.html)

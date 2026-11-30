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
    python mkeditor.py build/editor.html
    node coretest.js <saves root>/0009000000000001/00000000-0000-0000-0000-00007952987a
    node test/e2e.js build/editor.html <same saves dir>   # headless Chrome: every tab, edits, rebuild
    python gamecheck.py test/out-story-0 test/out-story-1  # the game's own load checks, run natively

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

## Files

- `native.py`: maps the exe at 0x140000000 in-process, binds the CRT, runs the crypto library's init.
- `signer.py`, `x86i.py`: the native signer and a Python x86-64 interpreter for its code (records pages read).
- `reach.py`, `mksnap.py`, `jsgen.py`: reachability, snapshot, x86 -> JS compiler.
- `savecore.tmpl.js`: the format core (AES-CTR, LZ4, JSAV, checksums, zip). `editor.tmpl.html`: the page.
- `wbaes.py`, `sha256c.py`, `hdrhash.py`, `lz4b.py`: Python references of each layer.
- `research/`: one-off cdb traces and helpers from the reverse engineering. Paths in them point
  at a research scratch folder; edit before reuse. Under cdb the game runs at ~3 fps (VIctory's
  access-violation-based tracking), so attach only around the event and cap breakpoint hits.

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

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
    python gamecheck.py <blob0> <blob1>   # the game's own load checks, run natively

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

## Facts worth keeping

- Title RVAs: AES block 0x5646250, CTR 0x5644da0, counter at file offset 0x62fc890; signer key
  blob .rdata 0x66fd190 (init 0x5603f60, update 0x5604100, final 0x5604180); verifier key
  0x66fd310 (0x56037a0 / 0x5603940 / 0x56039c0); save load checks 0x28d3410, ASAV parse 0x28d0450.
- The tag is not HMAC/RSA-like in any testable way; only the title's code computes it.

# When the game updates

Everything here that comes from the game belongs to one build. `gamebuild.py` records it: build 1.0.2.1, the exe's
sha256 and every address the native tools call. A new build breaks the page in three places:

- the save signing (the tag check fails)
- the AES decryption (the story save does not open)
- the save schema (blocks or fields change)

This is the order to redo things in. Each step says what it needs: **exe** (the new `game_scarlett_master.exe`
only), **rpf** (an extract of the new game archives made with vicerpf) or **live** (the new game running, on copies
of saves).

Paths: REPO = this folder, SP = `H:/GTA6/research-scratch` (see [docs/BUILDING.md](docs/BUILDING.md)).

1. **Check what changed.** Set `GTA6_EXE` to the new exe and run `python gamebuild.py`. It prints FAIL when the
   sha256 differs. Then open a save the new build wrote in the live page. The build check banner lists the values
   that differ (JSAV version, `MasterVersion.saveVersion`, the ScriptFlow header, unknown blocks). If there's no
   banner and the save opens, only the addresses moved, or nothing at all.
2. **Find the addresses again (exe).** For each name in `gamebuild.py`, find the same function or table in the new
   exe. Search for the byte patterns around the old address. The crypto library is a third-party one and changes
   little. The key blobs start with the magic `25 77 f2 65`. The AES tables are 16 + 16 tables of 256 entries. Put
   the new values, the new sha256 and the build id in `gamebuild.py`.
3. **Signer (exe).** Run `python mksnap.py` → `wbsnap.json`. It takes ~5 min and checks the interpreter against the
   native signer on 40 inputs. Then `python jsgen.py` → `wbsign.js`. `node wbtest.js` must print tags 40/40.
   `hc1-state.bin` (the inner SHA-256 start state) comes from the same trace as `ctx-story.bin` (step 4).
4. **AES context (live).** Run `research/trace5.ps1` with `research/on-ctr.txt` → `ctx-story.bin`. That's cdb
   attached while a story save loads. Then `python mkaes.py` → `aesdata.json`. The real check is opening a save of
   the new build in the page (or `node coretest.js <saves>`). `python wbaes.py` and `python native.py` have
   self-checks too. But their inputs weren't kept: a keystream dump and a finalize-time context of the first trace.
5. **Save schema (live).** [docs/SCHEMA.md](docs/SCHEMA.md): `schema/schema.py <pid> <base>` → `schema-run.json` +
   `image-run.bin`, `schema/match.py` → `blockstruct.json`, `schema/mkschema.py` (set its `BASE` to the module base
   of that run) → `editor-schema.json`; `schema/targets.py` + `schema/harvest.py` → `names-certain.json`.
6. **Names (exe).** `names/exetok.py` and the `names/brute*.py` scripts → `names-guess.json` ([docs/SCHEMA.md](docs/SCHEMA.md)). Only needed for new fields.
7. **Game text and lists (rpf).** Extract the new `data.rpf` text table and data files with vicerpf, then:
   `names/mkmissions.py` → `missiontext.json`, `names/mkitems.py` → `itemnames.json`,
   `names/mkcollectibles.py` → `collectibles.json`, `schema/vehparts.py` → `vehparts.json`,
   `schema/cashslots.py` → `cashslots.json` (it checks the caps the Money tab relies on).
   [docs/BUILDING.md](docs/BUILDING.md#inputs-that-are-never-committed) gives each input file. vehparts.py takes
   the paint research folder too. `names/texttab.py` hard-codes string offsets, so check its self-check first. The
   unlock list (`names/mkunlocks.py`) and the research in `H:/GTA6/research-scratch/wf2` read the game's data files.
   That research is the launch table, awards, unlock catalog and paint chain (see `research/pso/findings/wf2.md`).
   Redo them from the new archives.
8. **Story flow (rpf + exe).** Redo the flow decode (`research/pso`, record in `research/pso/FLOW.md`). Then run
   `research/pso/storyflow_build.py SP storyflow.json`. It also reads SP/wf2 for selfStart and awards. It reads
   SP/wf1/assets/other/87b4d574e51be485.json for 38 titles too. That file is the offer definitions decoded from
   story000.rpf. Then run `node research/pso/mkstart.js <the new build's (Autosave) Prologue>` for going back. If the
   story data did not change, `storyflow.json` carries over. `node test/skiptest.js`, `node test/rewindtest.js` and
   `node test/mkskip.js --selftest` tell you.
9. **Build and test.** Run `node test/all.js`. It builds the page and runs every test and the game's own load checks
   on every output. When all are ok, edit a save from the new build and load it in the game (live, on a copy)
   before a deploy.
10. **Ship.** Deploy per "Deploying" in [docs/BUILDING.md](docs/BUILDING.md). Say on the page which build it is for.

# When the game updates

Everything game-derived here belongs to one build (`gamebuild.py`: build 1.0.2.1, the exe's sha256 and every
address the native tools call). A new build breaks the page in three places: the save signing (the tag check fails),
the AES decryption (the story save does not open), and the save schema (blocks or fields change). This is the order
to redo things in. Each step says what it needs: **exe** (the new `game_scarlett_master.exe` only), **rpf** (an
extract of the new game archives made with vicerpf) or **live** (the new game running, on copies of saves).

Paths: REPO = this folder, SP = `H:/GTA6/research-scratch` (see [docs/BUILDING.md](docs/BUILDING.md)).

1. **Check what changed.** `python gamebuild.py` with `GTA6_EXE` set to the new exe prints FAIL when its sha256
   differs. Open a save the new build wrote in the live page: the build check banner lists the values that differ
   (JSAV version, `MasterVersion.saveVersion`, the ScriptFlow header, unknown blocks). No banner and the save opens:
   only the addresses moved, or nothing at all.
2. **Find the addresses again (exe).** For each name in `gamebuild.py`, find the same function or table in the new
   exe: search for the byte patterns around the old address (the crypto library is a third-party one and changes
   little; the key blobs start with the magic `25 77 f2 65`; the AES tables are 16 + 16 tables of 256 entries).
   Put the new values and the new sha256 and build id in `gamebuild.py`.
3. **Signer (exe).** `python mksnap.py` (~5 min; it checks the interpreter against the native signer on 40 inputs) →
   `wbsnap.json`, `python jsgen.py` → `wbsign.js`, `node wbtest.js` must print tags 40/40.
   `hc1-state.bin` (the inner SHA-256 start state) comes from the same trace as `ctx-story.bin` (step 4).
4. **AES context (live).** `research/trace5.ps1` with `research/on-ctr.txt` (cdb attached while a story save loads)
   → `ctx-story.bin`; then `python mkaes.py` → `aesdata.json`. The real check is opening a save of the new build in
   the page (or `node coretest.js <saves>`). (`python wbaes.py` and `python native.py` have self-checks too, but
   their inputs, a keystream dump and a finalize-time context of the first trace, were not kept.)
5. **Save schema (live).** [docs/SCHEMA.md](docs/SCHEMA.md): `schema/schema.py <pid> <base>` → `schema-run.json` +
   `image-run.bin`, `schema/match.py` → `blockstruct.json`, `schema/mkschema.py` (set its `BASE` to the module base
   of that run) → `editor-schema.json`; `schema/targets.py` + `schema/harvest.py` → `names-certain.json`.
6. **Names (exe).** `names/exetok.py` and the `names/brute*.py` scripts → `names-guess.json` ([docs/SCHEMA.md](docs/SCHEMA.md)). Only needed for new fields.
7. **Game text and lists (rpf).** Extract the new `data.rpf` text table and data files with vicerpf, then:
   `names/mkmissions.py` → `missiontext.json`, `names/mkitems.py` → `itemnames.json`,
   `names/mkcollectibles.py` → `collectibles.json`, `schema/vehparts.py` → `vehparts.json`
   ([docs/BUILDING.md](docs/BUILDING.md#inputs-that-are-never-committed) gives each input file; vehparts.py takes the paint research folder too).
   `names/texttab.py` hard-codes string offsets: check its self-check first. The unlock list (`names/mkunlocks.py`)
   and the research in `H:/GTA6/research-scratch/wf2` (launch table, awards, unlock catalog, paint chain; see
   `research/pso/findings/wf2.md`) read the game's data files: redo them from the new archives.
8. **Story flow (rpf + exe).** The flow decode (`research/pso`, record in `research/pso/FLOW.md`) and
   `research/pso/storyflow_build.py SP storyflow.json` (it also reads SP/wf2 for selfStart and awards, and
   SP/wf1/assets/other/87b4d574e51be485.json, the offer definitions decoded from story000.rpf, for 38 titles), then
   `node research/pso/mkstart.js <the new build's (Autosave) Prologue>` for going back. If the story data did not
   change, `storyflow.json` carries over: `node test/skiptest.js`, `node test/rewindtest.js` and
   `node test/mkskip.js --selftest` tell.
9. **Build and test.** `node test/all.js` (builds the page, runs every test and the game's own load checks on every
   output). All ok, then a save from the new build edited, loaded in the game (live, on a copy) before a deploy.
10. **Ship.** Deploy per "Deploying" in [docs/BUILDING.md](docs/BUILDING.md), and say on the page which build it is for.

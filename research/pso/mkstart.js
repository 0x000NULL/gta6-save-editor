// node research/pso/mkstart.js <story save version dir (holds 0 and 1)> [storyflow.json]
// Adds 'start' to storyflow.json: the story state of the game's first autosave of a new game, for going back in the story
// (StorySkip.rewind). Run it after storyflow_build.py, on larp's own '(Autosave) Prologue' of 2026-12-07:
//   H:/GTA6/save-backups/larp-saves-20261207-before-ch5/saves/0009000000000001/00000000-0000-0000-0000-00007952987a/SARC0015~f3ad35e1a05a7da0/v1
// Only the parts the story graph and the pass hook own are kept (StorySkip.unwind puts them back).
global.WBSIGN = require('../../wbsign.js');
const fs = require('fs'), path = require('path'), C = require('../../savecore.js'), S = require('../../storyskip.js');
const [dir, out = path.join(__dirname, '../../storyflow.json')] = process.argv.slice(2);
const c = C.openContainer(new Uint8Array(fs.readFileSync(path.join(dir, '0'))), new Uint8Array(fs.readFileSync(path.join(dir, '1'))));
if (!/^\(Autosave\) Prologue$/.test(c.label)) throw new Error(`expected the game's '(Autosave) Prologue', got '${c.label}'`);
const texts = Object.fromEntries(c.jsav.entries.map(e => [(e.hash >>> 0).toString(16).padStart(8, '0'), e.text]));
const blob = JSON.parse(fs.readFileSync(out, 'utf8'));
delete blob.start;
const start = S.startOf(S.load(blob), texts);
if (start.finished !== 0 || start.completions.length !== 1) throw new Error('not the start of a new game: ' + JSON.stringify({ finished: start.finished, completions: start.completions }));
blob.start = { ...start, from: c.label + ' v' + path.basename(dir).slice(1) };
fs.writeFileSync(out, JSON.stringify(blob));
console.log('start state:', start.active.length, 'in progress,', start.tokens.length, 'tokens,', start.guids.length, 'guids,', start.disc.length, 'map entries; written to', out);

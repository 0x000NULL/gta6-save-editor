// node test/all.js [--quick]: builds the page and runs every test, one ok / FAIL / skipped line each; exit 1 on any FAIL.
// Run it from the repo root before every deploy. --quick leaves out wbtest (about 2.5 minutes).
// Save folders: env LF, REAL, PRO (a save made during the prologue), VODKA (saves VODKA wrote), MONEY and PLAYER (below);
// defaults as in docs/BUILDING.md. Research data: env SP.
const { spawnSync } = require('child_process'), fs = require('fs');
const LF = process.env.LF || 'H:/GTA6/research-scratch/eg/editor/saves/0009000000000001/00000000-0000-0000-0000-00007952987a';
const REAL = process.env.REAL || 'H:/GTA6/save-backups/real-saves-20261203-before-endgame/0009000000000001/00000000-0000-0000-0000-00007952987a';
const PRO = process.env.PRO || 'H:/GTA6/save-backups/larp-saves-20261207-before-ch5/saves/0009000000000001/00000000-0000-0000-0000-00007952987a';
const VODKA = process.env.VODKA || 'H:/GTA6/layers/vodka/home/data/7952987A/saves/0009000000000001/00000000-0000-0000-0000-00007952987a';
const MONEY = process.env.MONEY || 'H:/GTA6/save-backups/money-20261216/ours';   // our Recalibration autosave (keep-v127): checking and savings in their first tier
const PLAYER = process.env.PLAYER || 'H:/GTA6/save-backups/discord-20261216';   // a player's chapter 2+ saves: tier stacks, savings over its caps
const SP = process.env.SP || 'H:/GTA6/research-scratch';
const quick = process.argv.includes('--quick');
const results = [];

function step(name, needs, cmd, args) {
  const missing = needs.find(p => !fs.existsSync(p));
  if (missing) { results.push(['skipped', name, missing]); console.log(`skipped ${name}: ${missing} is missing`); return; }
  const t0 = Date.now();
  const r = spawnSync(cmd, args, { encoding: 'utf8', maxBuffer: 1 << 26 });
  const out = (r.stdout || '') + (r.stderr || '');
  const ok = r.status === 0;
  results.push([ok ? 'ok' : 'FAIL', name]);
  console.log(`${ok ? 'ok     ' : 'FAIL   '} ${name} (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
  if (!ok) console.log(out.split('\n').filter(l => /FAIL|false|Error|MISMATCH|differ/i.test(l)).slice(0, 15).map(l => '        ' + l).join('\n') || out.slice(-2000));
}
const py = (name, needs, ...args) => step(name, needs, 'python', ['-I', ...args]);
const node = (name, needs, ...args) => step(name, needs, 'node', args);

py('gamebuild: the exe is the build this page is for', [], 'gamebuild.py');
py('build the page', [], 'mkeditor.py', 'build/editor.html');
node('docs: the tabs, quick changes and plain buttons are in the docs', [], 'test/docs.js');
if (!quick) node('wbtest: JS signer = native signer', ['wbsnap.json'], 'wbtest.js');
for (const [tag, dir] of [['LF', LF], ['REAL', REAL]]) {
  node(`coretest ${tag}: every container round-trips`, [dir], 'coretest.js', dir);
  py(`gamecheck ${tag}: coretest output`, [dir], 'gamecheck.py', 'out-story-0', 'out-story-1');
  node(`e2e ${tag}: the page in headless Chrome`, [dir], 'test/e2e.js', 'build/editor.html', dir, ...(tag === 'LF' && fs.existsSync(PRO) ? [PRO] : []));
  py(`gamecheck ${tag}: e2e edited save`, [dir], 'gamecheck.py', 'test/out-story-0', 'test/out-story-1');
  py(`gamecheck ${tag}: e2e story skip`, [dir], 'gamecheck.py', 'test/out-story-skip-0', 'test/out-story-skip-1');
  py(`gamecheck ${tag}: e2e quick changes`, [dir], 'gamecheck.py', 'test/out-story-recipe-0', 'test/out-story-recipe-1');
  py(`gamecheck ${tag}: e2e preset story complete + money + collectibles`, [dir], 'gamecheck.py', 'test/out-story-preset-0', 'test/out-story-preset-1');
  py(`gamecheck ${tag}: e2e preset chapter 3 + money`, [dir], 'gamecheck.py', 'test/out-story-preset-ch-0', 'test/out-story-preset-ch-1');
  if (tag === 'LF') py('gamecheck LF: e2e preset right after the prologue (from PRO)', [dir, PRO], 'gamecheck.py', 'test/out-story-preset-prologue-0', 'test/out-story-preset-prologue-1');
}
node('modded: saves with a mod\'s own blobs beside the game\'s', [LF], 'test/modded.js', 'build/editor.html', LF, ...(process.env.MODDED ? [process.env.MODDED] : []));
py('gamecheck modded: the edited save', [LF], 'gamecheck.py', 'test/out-story-modded-0', 'test/out-story-modded-1');
node('money: wallets, home stash, checking and savings tiers, Fix, collapse all', [MONEY], 'test/money.js', 'build/editor.html', MONEY, ...(fs.existsSync(PLAYER) ? [PLAYER] : []));
py('gamecheck PLAYER: money Fix output', [PLAYER], 'gamecheck.py', 'test/out-story-money-0', 'test/out-story-money-1');
node('coretest VODKA: every container round-trips', [VODKA], 'coretest.js', VODKA);
py('gamecheck VODKA: coretest output', [VODKA], 'gamecheck.py', 'out-story-0', 'out-story-1');
node('skiptest: engine vs the game\'s own saves', [SP, 'H:/GTA6/save-backups/tests-20261202', 'H:/GTA6/save-backups/tests-20261210', 'H:/GTA6/save-backups/chapter1-2026-11-30', 'H:/GTA6/save-backups/openworld-2026-11-30'], 'test/skiptest.js');
node('rewindtest: going back = the forward skip from a new game', ['H:/GTA6/save-backups/larp-saves-20261207-before-ch5', 'H:/GTA6/save-backups/tests-20261202'], 'test/rewindtest.js');
py('gamecheck: a rewound save', ['H:/GTA6/save-backups/tests-20261202'], 'gamecheck.py', 'test/out-story-rewind-0', 'test/out-story-rewind-1');
node('mkskip --selftest', [SP], 'test/mkskip.js', '--selftest');
node('flowdiff --selftest', [SP], 'test/flowdiff.js', '--selftest');

const fails = results.filter(r => r[0] === 'FAIL').length, skips = results.filter(r => r[0] === 'skipped').length;
console.log(`\n${results.length - fails - skips} ok, ${fails} FAIL, ${skips} skipped`);
process.exitCode = fails ? 1 : 0;

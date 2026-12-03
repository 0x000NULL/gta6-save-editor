// node totalcheck.js : source save -> game autosave after loading the skip; what the total % rows hold (read only)
const REPO = 'C:/src/gta6-save-editor';
global.WBSIGN = require(REPO + '/wbsign.js');
const fs = require('fs'), path = require('path'), C = require(REPO + '/savecore.js'), D = require(REPO + '/test/flowdiff.js');
const open = d => C.openContainer(new Uint8Array(fs.readFileSync(path.join(d, '0'))), new Uint8Array(fs.readFileSync(path.join(d, '1'))));
const K = 'H:/GTA6/save-backups/tests-20261202', CAND = 'H:/GTA6/save-backups/skip-candidates';
const REAL = 'H:/GTA6/save-backups/real-saves-20261203-before-endgame/0009000000000001/00000000-0000-0000-0000-00007952987a';
const LF = 'H:/GTA6/research-scratch/eg/editor/saves/0009000000000001/00000000-0000-0000-0000-00007952987a/SARC0015~f3ad35e1a05a7da0/v92';
const rows = [
  ['LF -> end', LF, CAND + '/final-end-lf/SARC0015~f3ad35e1a05a7da0/v1', K + '/cand-final-end-lf-autosave-005543'],
  ['real auto -> end', REAL + '/SARC0015~f3ad35e1a05a7da0/v21', CAND + '/final-end-real/SARC0015~f3ad35e1a05a7da0/v1', K + '/cand-final-end-real-autosave-005728'],
  ['real auto -> ch2', REAL + '/SARC0015~f3ad35e1a05a7da0/v21', CAND + '/final-ch2-real/SARC0015~f3ad35e1a05a7da0/v1', K + '/cand-final-ch2-real-autosave-010010'],
];
const stat = (c, key) => { // every numeric row of the stats block whose key holds `key`
  const t = c.jsav.entries.map(e => e.text).find(x => x.includes('d3526971')) || ''; const out = [];
  return t; };
for (const [name, src, wr, game] of rows) {
  const S = D.read(open(src)), W = D.read(open(wr)), Gm = D.read(open(game));
  if (name === 'LF -> end') console.log('fields of flowdiff read:', Object.keys(S).join(' '));
  const pick = r => Object.fromEntries(Object.entries(r).filter(([k, v]) => /pct|total|story|f158|w154|comp/i.test(k)).map(([k, v]) => [k, Array.isArray(v) ? v.length : v]));
  console.log(name, '\n  source ', JSON.stringify(pick(S)), '\n  written', JSON.stringify(pick(W)), '\n  game   ', JSON.stringify(pick(Gm)));
}
console.log('--- stat rows d3526971.* (the completion stat group) per save');
for (const [name, src, wr, game] of rows) {
  const S = D.read(open(src)), W = D.read(open(wr)), Gm = D.read(open(game));
  const keys = [...new Set([S, W, Gm].flatMap(r => [...(r.stats instanceof Map ? r.stats.keys() : Object.keys(r.stats))]))].filter(k => k.startsWith('d3526971'));
  const g = (r, k) => { const v = r.stats instanceof Map ? r.stats.get(k) : r.stats[k]; return v === undefined ? '-' : String(typeof v === 'object' ? JSON.stringify(v) : v); };
  console.log(name);
  for (const k of keys) console.log('  ' + k.padEnd(34), 'source', g(S, k).padEnd(12), 'written', g(W, k).padEnd(12), 'game', g(Gm, k));
}

// node menupairs.js : every game-written save under tests-20261202 -> (stat 702d5a0c, load-menu mission index) pairs (read only)
const REPO = 'C:/src/gta6-save-editor';
global.WBSIGN = require(REPO + '/wbsign.js');
const fs = require('fs'), path = require('path'), C = require(REPO + '/savecore.js'), D = require(REPO + '/test/flowdiff.js');
const G = JSON.parse(fs.readFileSync(REPO + '/storyflow.json', 'utf8'));
const title = Object.fromEntries(G.missions.map(m => [m.name, m.title]));
const K = 'H:/GTA6/save-backups/tests-20261202', pairs = new Map();
const walk = d => { for (const e of fs.readdirSync(d, { withFileTypes: true })) { if (!e.isDirectory()) continue; const p = path.join(d, e.name);
  if (fs.existsSync(path.join(p, '0')) && fs.existsSync(path.join(p, '1')) && fs.existsSync(path.join(p, 'manifest'))) one(p); else walk(p); } };
function one(p) {
  let r; try { const c = C.openContainer(new Uint8Array(fs.readFileSync(path.join(p, '0'))), new Uint8Array(fs.readFileSync(path.join(p, '1')))); if (c.kind !== 'story') return; r = D.read(c); } catch (e) { return; }
  const st = r.stats instanceof Map ? r.stats : new Map(Object.entries(r.stats));
  const row = [...st.entries()].find(([k]) => k.startsWith('702d5a0c.00000000@'));
  if (!row) return; const v = row[1].v !== undefined ? row[1].v : row[1], id = ((Number(v) >>> 0).toString(16)).padStart(8, '0'), idx = (r.w154 >>> 8) & 255;
  const key = id + ':' + idx; if (!pairs.has(key)) pairs.set(key, { id, idx, label: r.label, n: 0, ex: path.relative(K, p) }); pairs.get(key).n++;
}
walk(K);
const rows = [...pairs.values()].sort((a, b) => a.idx - b.idx);
for (const r of rows) console.log(String(r.idx).padStart(4), r.id, (G.menuIndex[r.id] === undefined ? 'NEW ' : G.menuIndex[r.id] === r.idx ? 'ok  ' : 'DIFF'), String(r.n).padStart(3) + 'x', (title[r.id] || '?').padEnd(26), '| label:', r.label, '|', r.ex.slice(0, 60));

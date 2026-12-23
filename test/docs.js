// node test/docs.js [--selftest]: every tab of the simple view, every quick change and every button written as button('...')
// or <button>...</button> in editor.tmpl.html is named in docs/PAGE.md or docs/STORY-SKIP.md, as "Text" with the page's
// own capitals. Reads files only; exit 1 when one is not.
// shortcut: buttons made with el('button', ...) or a `...${}` text are not checked, read those when they change.
const fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..'), read = f => fs.readFileSync(path.join(root, f), 'utf8');

function labels(html) {
  const part = (from, to) => { const a = html.indexOf(from), b = html.indexOf(to, a); if (a < 0 || b < 0) throw new Error(`editor.tmpl.html has no ${from}: this test no longer reads it`); return html.slice(a, b); };
  const all = (text, re) => [...text.matchAll(re)].map(m => m[1].trim());
  const out = [...all(part('const SIMPLE = {', '};'), /: \['([^']+)'/g), ...all(part('const RECIPES = [', '\n];'), /\blabel: '([^']+)'/g),
    ...all(html, /\bbutton\('([^']+)'/g), ...all(html, /<button\b[^>]*>([^<$]+)</g)];
  return [...new Set(out)].filter(t => /[a-z]{2}/i.test(t)).map(t => t.replace(/[:\s]+$/, ''));   // 'Undo: ' + what
}
const flat = t => t.replace(/\s+/g, ' ');
const missing = (names, docs) => names.filter(t => !flat(docs).includes(`"${t}"`) && !flat(docs).includes(`"${t}: `));   // "Undo: ..."

if (process.argv.includes('--selftest')) {
  const h = "const SIMPLE = { A: ['Items', 'x'] };\nconst RECIPES = [\n  { label: 'Max money' },\n];\nbutton('Undo: ' + x) button(`a`) <button type=\"b\">Open zip</button><button>x</button><button>Max</button>";
  const got = labels(h).join('|');
  if (got !== 'Items|Max money|Undo|Open zip|Max') throw new Error(got);
  const m = missing(labels(h), 'Items, "Max\nmoney", "Undo: x" and "open zip"').join('|');
  if (m !== 'Items|Open zip|Max') throw new Error(m);
  console.log('docs selftest: ok');
} else {
  const names = labels(read('editor.tmpl.html')), bad = missing(names, read('docs/PAGE.md') + read('docs/STORY-SKIP.md'));
  for (const t of bad) console.log(`FAIL: "${t}" is on the page and in no doc`);
  console.log(`${names.length} labels, ${bad.length} not in the docs`);
  process.exitCode = bad.length ? 1 : 0;
}

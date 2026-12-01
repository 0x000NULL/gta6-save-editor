# Assembles the single-file editor: template + save core (with AES data) + generated signer + names + schema + notes.
#   mkeditor.py <out.html>
import sys, os, json
H = os.path.dirname(os.path.abspath(__file__))
rd = lambda n: open(os.path.join(H, n), encoding='utf-8').read()
js = lambda o: json.dumps(o, separators=(',', ':'), sort_keys=True)
core = rd('savecore.tmpl.js').replace('__AESDATA__', rd('aesdata.json'))
open(os.path.join(H, 'savecore.js'), 'w', newline='\n', encoding='utf-8').write(core)
certain = json.loads(rd('names-certain.json'))
guess = {k: v for k, v in json.loads(rd('names-guess.json')).items() if k not in certain}
notes = {}
for line in rd('notes.tsv').splitlines():
    if line and not line.startswith('#'):
        k, v = line.split('\t', 1); notes[k] = v
schema = json.loads(rd('editor-schema.json'))
page = rd('editor.tmpl.html')
for k, v in (('/*WBSIGN*/', rd('wbsign.js')), ('/*SAVECORE*/', core), ('/*NAMES*/', js(certain)), ('/*GUESS*/', js(guess)),
             ('/*SCHEMA*/', js(schema)), ('/*NOTES*/', js(notes)),
             ('/*MISSIONS*/', js(rd('missions.txt').split())), ('/*VEHPARTS*/', rd('vehparts.json')), ('/*MISSIONTEXT*/', rd('missiontext.json')), ('/*COLLECTIBLES*/', rd('collectibles.json'))):
    assert page.count(k) == 1, k
    page = page.replace(k, v.replace('</script', '<\\/script'))
open(sys.argv[1], 'w', newline='\n', encoding='utf-8').write(page)
print('wrote', sys.argv[1], len(page.encode()), 'bytes')

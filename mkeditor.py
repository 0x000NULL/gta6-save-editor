# Assembles the single-file editor: template + save core (with AES data) + generated signer + names + schema + notes + story skip.
#   mkeditor.py <out.html>
import sys, os, json
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import gamebuild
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
# missionorder.txt -> [[kind, title, [[mission hash hex, ...], ...]], ...]
hexof = {v[0]: k for k, v in json.loads(rd('missiontext.json')).items()}
order = []
for line in rd('missionorder.txt').splitlines():
    if line.startswith('== '): kind, title = line[3:].split(' ', 1); order.append([kind, title, []])
    elif line.strip() and not line.startswith('#'): order[-1][2].append([hexof[m] for m in line.split()])
page = rd('editor.tmpl.html')
for k, v in (('/*WBSIGN*/', rd('wbsign.js')), ('/*SAVECORE*/', core), ('/*NAMES*/', js(certain)), ('/*GUESS*/', js(guess)),
             ('/*SCHEMA*/', js(schema)), ('/*NOTES*/', js(notes)), ('/*BUILD*/', js({'id': gamebuild.BUILD, **gamebuild.SAVE})),
             ('/*MISSIONS*/', js(rd('missions.txt').split())), ('/*VEHPARTS*/', rd('vehparts.json')), ('/*UNLOCKS*/', rd('unlocktargets.json') if os.path.exists(os.path.join(H, 'unlocktargets.json')) else '{}'), ('/*MISSIONTEXT*/', rd('missiontext.json')), ('/*MISSIONORDER*/', json.dumps(order)), ('/*ITEMS*/', rd('itemnames.json')), ('/*CASHSLOTS*/', rd('cashslots.json')), ('/*COLLECTIBLES*/', rd('collectibles.json')),
             ('/*STORYSKIP*/', rd('storyskip.js')), ('/*STORYFLOW*/', rd('storyflow.json'))):   # the story skip and its data (research/pso/storyflow_build.py)
    assert page.count(k) == 1, k
    page = page.replace(k, v.replace('</script', '<\\/script'))
open(sys.argv[1], 'w', newline='\n', encoding='utf-8').write(page)
print('wrote', sys.argv[1], len(page.encode()), 'bytes')

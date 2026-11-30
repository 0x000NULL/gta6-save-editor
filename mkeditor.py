# Assembles the single-file editor: template + save core (with AES data) + generated signer + recovered key names.
#   mkeditor.py <out.html>
import sys, os, json
H = os.path.dirname(os.path.abspath(__file__))
rd = lambda n: open(os.path.join(H, n), encoding='utf-8').read()
core = rd('savecore.tmpl.js').replace('__AESDATA__', rd('aesdata.json'))
open(os.path.join(H, 'savecore.js'), 'w', newline='\n', encoding='utf-8').write(core)
sign = rd('wbsign.js')
names = json.dumps(json.load(open(os.path.join(H, 'names.json'))), separators=(',', ':'))
page = rd('editor.tmpl.html')
for k, v in (('/*WBSIGN*/', sign), ('/*SAVECORE*/', core), ('/*NAMES*/', names)):
    assert page.count(k) == 1, k
    page = page.replace(k, v.replace('</script', '<\\/script'))
open(sys.argv[1], 'w', newline='\n', encoding='utf-8').write(page)
print('wrote', sys.argv[1], len(page.encode()), 'bytes')

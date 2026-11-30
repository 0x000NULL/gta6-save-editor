# Collect every hash in the story document: keys, $key/$data hex strings, $type ints, block ids.
import json, re, collections, sys
d = json.load(open(sys.argv[1]))
keys = collections.Counter(); vals = collections.Counter()
for b in d['blocks']:
    t = b['text']
    for m in re.finditer(r'"\$0x([0-9a-f]{8})"', t): keys[m.group(1)] += 1
    for m in re.finditer(r'"\$(?:key|data)":"0x([0-9a-f]{8})"', t): vals[m.group(1)] += 1
    for m in re.finditer(r'"\$type":(-?\d+)', t): vals['%08x' % (int(m.group(1)) & 0xffffffff)] += 1
    keys[b['hash']] += 1
json.dump({'keys': keys, 'vals': vals}, open('hashes.json', 'w'))
print(len(keys), 'keys', len(vals), 'value hashes')

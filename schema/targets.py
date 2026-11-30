import json, re
S = json.load(open('schema-run.json')); R = json.load(open('reach-structs.json'))
d = json.load(open('story.json'))
T = {}
def add(h, why): T.setdefault(h & 0xffffffff, why)
def addm(m):
    add(int(m['hash'], 16), 'member')
    if 'elem' in m: addm(m['elem'])
for sn in S:
    add(int(sn, 16), 'struct')
for sn in R:
    for m in S[sn][0]['members']: addm(m)
for b in d['blocks']:
    add(int(b['hash'], 16), 'block')
    for m in re.finditer(r'"\$0x([0-9a-f]{8})"', b['text']): add(int(m.group(1), 16), 'member')
    for m in re.finditer(r'"0x([0-9a-f]{8})"', b['text']): add(int(m.group(1), 16), 'value')
    for m in re.finditer(r'(?<![\w.])(-?\d{6,10})(?![\w.])', b['text']):
        v = int(m.group(1))
        if -2**31 <= v < 2**32 and not (1500000000 < v < 1800000000): add(v, 'int')
json.dump({'%08x' % k: v for k, v in T.items()}, open('targets.json', 'w'))
import collections; print(len(T), collections.Counter(T.values()))

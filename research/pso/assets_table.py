# Markdown table of the decoded .zmt files of story000.rpf/98b264c880a63667.rpf (JSON from assets_decode.py; the decode
# log _decode.log gives the PSO root type / block counts).  One row per file, biggest first:
#   file | bytes | root | top-level members (map[n] / arr[n] / scalar) | what it holds
#   python -I assets_table.py <json dir> <folder with the .zmt files> <_decode.log>
# The 'what it holds' column comes from HOLDS (hand-written from the field contents, see findings/assets.md) or, for the
# 92 small files of root f6097c7e, from their two maps.  stdlib only.
import sys, os, json, re
jd, zd, log = sys.argv[1:4]
HOLDS = {
 'a47ff4c987bc8103': 'THE flow graph: 13,339 nodes + property column stores',
 'dada722e47deec15': 'path-planner metadata of the graph (anchors, chain members, per-port lists)',
 'f686df80aea1bb66': 'chapter-gated catalogue: 10 chapter sets (FlowChapter1..5 tag combinations -> 1,615 ids) + 826 id -> chapter-tag lists; 3,005 / 2,176 / 2,162-entry id tables (names like @FMM, Pfister)',
 '52fdc36226b76ab0': 'content registry / message database (7,498 entries, 193 groups)',
 '091c744f4e40268d': 'interaction catalogue: 535 interaction objects (Bed, Shower, Wardrobe, Parking, phone ...) in 92 named groups',
 '4d8357e43697c761': 'tag action table: 768 ids -> action lists; 7 of them add a FlowTag (TagId = FlowChapter2/3/4Complete, FlowMotelWakeUpComplete, FlowMotelGetPainkillersComplete, FlowIntroBoatChaseComplete, FlowJasonRecovered); 600 more (#598598ab)',
 'a299ea2d07ef16f7': 'ambient rules (RBF AmbientRules::ConditionContainer: RuleData + CandidateData)',
 '8e8920b49334b70a': 'tutorial / help-text triggers: 509 named help entries (texts, mission names such as Gone Fishing, Girls Trip, map blips)',
 'fbd24631510fcb0d': 'TV / radio programming: 813 broadcast entries, 103 flags, 34 shows (Weazel, Megamundo), 29 segments',
 '49469bf2adca7d65': 'ambient rules (RBF), second container',
 '00399c3f8a71925e': 'shop enums (RBF ShopEnums: ShopType 43, ShopBrand 46, ShopStandType 32, ShopId 1017, ShopMapStateSelector 934)',
 '51ba3e9101b9fcb1': 'Enterprises: 69 enterprise definitions (Compound* ids); 135 + 135 entries test FlowChapter2Complete / FlowChapter4Complete',
 '53c767067378ff42': '563-entry table with text labels carrying ~BLIP_EMOJI_TEMPERAMENT_*~ (Psycho, Incognito, Cash Retrieved ...); purpose not determined',
 '0f5532d8edd17f33': 'in-game web / news text: 16 outlets (Weazel Sports ...), 340 articles',
 'bffe1fc97dccb611': '23-entry table (single map #02a530aa)',
 '8d2d66dd152d5fbc': 'ambient rules (RBF), third container',
 'ca9f3968a901e122': 'ambient rules (RBF), fourth container',
 '01790436cb326308': '27 property entries (PROPERTY_*_GARAGE_* names, neighbourhood texts, ContentTags)',
 'aa80bc769d1e8141': 'two character tables keyed by player_jason / player_lucia hashes',
 '71168962349d6657': 'the two playable characters {Name, Type}: Jason PLAYER_JASON, Lucia PLAYER_LUCIA',
}
def desc(v):
    if isinstance(v, dict): return 'map[%d]' % len(v)
    if isinstance(v, list): return 'arr[%d]' % len(v)
    return repr(v)[:24]
roots = {}
for l in open(log, encoding='utf-8'):
    m = re.match(r'OK\s+(\w+)\s+(\d+) (PSO|RBF0)\s+root (\S+)', l)
    if m: roots[m.group(1)] = m.group(4)
rows = []
for f in os.listdir(zd):
    n = f.split('.')[0]; sz = os.path.getsize(os.path.join(zd, f))
    j = json.load(open(os.path.join(jd, n + '.json'), encoding='utf-8'))
    top = []
    for k, v in j.items():
        if isinstance(v, dict) and 0 < len(v) <= 12 and all(isinstance(x, (dict, list)) for x in v.values()):
            top.append('%s{%s}' % (k, ','.join('%s:%s' % (a[:8], desc(b)) for a, b in list(v.items())[:6])))
        else: top.append('%s:%s' % (k, desc(v)))
    holds = HOLDS.get(n)
    if not holds and roots.get(n) == '#f6097c7e':
        holds = 'family f6097c7e: header hash %s, %s entries in #37b8d303, %d in #ec36822d (float timings 0/20/60/120 inside); field names and purpose unresolved' % (
            j.get('#1ed8b497'), len(j['#37b8d303']) if isinstance(j.get('#37b8d303'), dict) else '?', len(j.get('#ec36822d') or {}))
    rows.append((sz, n, roots.get(n, '?'), '; '.join(top)[:150], holds or '?'))
rows.sort(reverse=True)
print('| file | bytes | root | top-level members | what it holds |\n|---|---|---|---|---|')
for r in rows: print('| %s | %d | %s | %s | %s |' % (r[1], r[0], r[2], r[3].replace('|', '/'), r[4].replace('|', '/')))

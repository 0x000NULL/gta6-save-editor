# loadpath_check.py - checks a story save against what the game's load path uses (findings/loadpath.md).
# Run:  python loadpath_check.py <container dir with blob 0> <dump.json from names/dumpstory.js> [<SP>/a47.json]
# Checks: (1) ScriptFlow header: the flow resumes the saved state only if Version or Id is non-zero (08d17348
# f_76f8a3); equal to the definition (4099 / 5b5eeffe) avoids the migrator. (2) every in-progress / finished id is
# in the graph (else silently dropped), no id both in progress and finished. (3) header +0x154 bits 18..24 (the
# load-menu percentage, inferred) agree with the float at +0x158. (4) PlayerPed and ScriptInitialSpawn agree on
# position and model. Exit code 1 if a hard check (1) fails. Read-only.
import json, struct, sys

def p(x):  # 0x28BB670: percentage byte of the header word
    return 127 if x > 100 else int(min(max(x, 0.0), 100.0) * 1.27 + 0.5)

def main(cdir, dump, a47=None):
    hdr = open(cdir.rstrip('/\\') + '/0', 'rb').read(0x170)
    w154, f158 = struct.unpack_from('<If', hdr, 0x154)
    print('header label', hdr[0x28:0x128].decode('utf-16-le').split('\0')[0], '| time +0x20 %x' % struct.unpack_from('<I', hdr, 0x20),
          '| +0x152', hdr[0x152], '| +0x15c', struct.unpack_from('<I', hdr, 0x15c)[0])
    idx, pa, pb = (w154 >> 8) & 0x3ff, (w154 >> 18) & 0x7f, (w154 >> 25) & 0x7f
    print('+0x154 %08x: b0 %d, last-mission index %d, pA %d, pB %d | +0x158 %.3f -> p() = %d %s' %
          (w154, w154 & 0xff, idx, pa, pb, f158, p(f158), 'OK' if p(f158) == pa else 'MISMATCH (display only)'))
    B = {b['hash']: b['text'] for b in json.load(open(dump, encoding='utf-8'))['blocks']}
    fl = json.loads(B['d9851844'])['$0x24d043f2']['$0xd9851844']['$0x45a134ec']['$0xb1c573d9']
    h = fl['$0x34a340f1']; ver, fid = h['$0x53149a19'], h['$0xe30a73b2'] & 0xffffffff
    ok = ver != 0 or fid != 0
    print('ScriptFlow Version %d Id %08x IsRunning %s ->' % (ver, fid, h['$0x8ef931f5']),
          'resume saved state' if ok else 'ROOT START (new game / prologue)',
          '' if (ver, fid) == (4099, 0x5b5eeffe) else '(differs from the definition: migrator runs)')
    ip = [e['$0xe30a73b2'] & 0xffffffff for e in fl['$0xaabfe8db']]
    fin = [e['$0xe30a73b2'] & 0xffffffff for e in fl['$0xe528edb8']]
    both = set(ip) & set(fin)
    print('in progress %d, finished %d, in both %d' % (len(ip), len(fin), len(both)))
    if a47:
        g = set(int(k) for k in json.load(open(a47, encoding='utf-8'))['#e492ee45'])
        print('not in the graph (dropped at load): in progress', ['%08X' % i for i in ip if i not in g],
              'finished', ['%08X' % i for i in fin if i not in g and i != 0])
    pp = json.loads(B['e528fe31'])['$0x7a47cb05']['$0xe528fe31']
    sp = json.loads(B['ec2a7ce9'])['$0x24d043f2']['$0xec2a7ce9']['$0x45a134ec']['$0xdee94c27']
    a, b = pp['$0x0c928991'], sp['$0x2118c848']
    same = all(abs(a[k] - b[k]) < 1.0 for k in ('$x', '$y', '$z')) and pp['$0x4e97df33'] & 0xffffffff == sp['$0x72f469e2'] & 0xffffffff
    print('PlayerPed pos (%.1f, %.1f, %.1f) model %08x | InitialSpawn pos (%.1f, %.1f, %.1f) model %08x ->' % (
        a['$x'], a['$y'], a['$z'], pp['$0x4e97df33'] & 0xffffffff, b['$x'], b['$y'], b['$z'], sp['$0x72f469e2'] & 0xffffffff),
        'agree' if same else 'DIFFER')
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:4]))

# instance_check: asserts the instructions behind findings/instance.md (what the jump's content ApplyPort
# gets from T13046.s1 = 08d17348:T7817.v9, and when). Reads the big.asm listing only; stdlib.
#   python -I instance_check.py <SP>/re-vm/big.asm
# Prints each checked line; exits 1 on the first mismatch.
import sys

WANT = [  # (function, offset, text that must be in that line)
    ('f_665d29', '665d31', 'ldfld.u8 +60'),             # disposed -> FromResult(null)
    ('f_665d29', '665d50', 'callbuiltin builtin[21].m4'),  # guid == default -> FromResult(null)
    ('f_665d29', '665dc6', 'callvirt T18323.s0'),        # scan pending queue +24 for the same guid
    ('f_665d29', '665ea4', 'newstruct T11186'),
    ('f_665d29', '665ed4', 'callvirt T198.s5'),          # store ready (T11823 +28)
    ('f_665d29', '665edd', 'IS_SCREEN_FADED_OUT'),       # direct dispatch only when faded out
    ('f_665d29', '665f28', 'callvirt T198.s0 argc=3'),   # synchronous lookup
    ('f_665d29', '665f3e', 'callvirt T18323.s1 argc=3'), # SetResult(record or null)
    ('f_665d29', '665f58', 'call f_60e95a'),             # else: enqueue
    ('f_665d29', '665f72', 'stfld.i8 +0'),               # dirty = 1
    ('f_665d29', '665f8d', 'invoke args=3 rets=0'),      # raise update-request event (this, 1)
    ('f_666138', '66613d', 'ldfld.u8 +60'),              # pump: disposed -> return
    ('f_666138', '666148', 'callvirt T198.s5'),          # pump: store not ready -> return (requests stay queued)
    ('f_666138', '6661c2', 'callvirt T198.s0 argc=3'),
    ('f_666138', '6661d5', 'callvirt T18323.s1 argc=3'),
    ('f_666138', '6662d1', 'stfld.i8 +0'),               # queue empty -> dirty = 0
    ('f_1815d1', '1815db', 'callvirt T198.s0 argc=3'),   # T13046.s0 = same lookup, synchronous
    ('f_22416e', '22417e', 'call b6cb0ceb:f_1a3653'),    # T11186.s1: TCS.SetResult
    ('f_6a35ef', '6a35fe', 'call f_247f32'),             # T11823.s0: query by guid
    ('f_6a35ef', '6a3691', '_0xECBFED88A18A9D7F'),       # read the 24-byte component
    ('f_6a35ef', '6a3710', 'newstruct T3937'),
    ('f_6a35ef', '6a3740', 'push 0'),                    # not found -> null
    ('f_247f32', '247f7c', 'push.i64 0x20d6dc2e3659fd'),
    ('f_247f32', '248056', 'callvirt 48391b87:T222.s7'),
    ('f_338986', '3389dc', 'callvirt 48391b87:T222.s60'), # T11823 InitializeAsync: load the store
    ('f_338986', '338a5c', 'stfld.i8 +28'),              # ready = 1
    ('f_247bcd', '247c03', 'stfld.i8 +28'),              # Dispose: ready = 0
    ('f_756ccd', '756cf3', 'stfld.i8 +60'),              # T7817 shutdown: disposed = 1
    ('f_756ccd', '756d6f', 'callvirt T18323.s2'),        # ... and every queued request -> SetResult(null)
    ('f_5bdeb4', '5bdeb9', 'push 80'),                   # T7817 +64 = 80 (limit; x10 when faded)
    ('f_7006af', '700712', 'newstruct T11823'),
]

def main(path):
    need = {}
    for f, o, t in WANT: need.setdefault(f, {})[o] = t
    cur, seen = None, {}
    with open(path, encoding='utf-8', errors='replace') as fh:   # streamed: big.asm is 72 MB
        for line in fh:
            if line.startswith('=== '):
                cur = line.split()[1]; continue
            if cur in need:
                o = line[:8].strip()
                if o in need[cur]:
                    seen[(cur, o)] = line.rstrip()
    bad = 0
    for f, o, t in WANT:
        got = seen.get((f, o), '<missing>')
        ok = t in got
        bad += not ok
        print('ok ' if ok else 'BAD', f, got.strip())
    print('all %d checks pass' % len(WANT) if not bad else '%d checks FAILED' % bad)
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))

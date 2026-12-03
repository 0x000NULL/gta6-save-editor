# structure_sim.py - minimal forward simulator of the story-flow RUNNER rules decoded from program 08d17348
# (f_7ff57f link propagation, f_7b892a activate, f_31cca1 re-activate, f_7b84ee list-B terminate).
# It does NOT know node behaviours: a node type either "waits" (stays active until you post a port) or is
# "instant" (fires every linked output port at once and exits).  Which types wait is an input (default: the
# types that were seen active in real saves / live lists, see WAIT below).
#
#   python structure_sim.py newgame            simulate from the root; compare with the 13 nodes seen after New Game
#   python structure_sim.py root [--wait t1,t2] [--post NODEHEX:PORT ...]   print the resulting active set
# Paths: set SP to the scratch folder that holds a47.json (flow graph dump).  stdlib only.
import json, sys, os, collections
SP = os.environ.get('SP') or r'H:\GTA6\research-scratch'
A = json.load(open(os.path.join(SP, 'a47.json'))); N = A['#e492ee45']
CONT = '304d4edd'
PASS, MERGE, JOIN = 'a46faa0e1aff04c3', 'd65a6753fd8fadc9', '1868b8dd8cac6a0d'
# f_31cf2b: types the runner forwards through 'continue' without creating an active node
FWD = {'8c92cd03bf996c11', '7706f79abdd1bcfc', 'c0d84a704f177411', 'aa9ac97de85d060f', '887a861353a340a9',
       '62b83456dd233b68', '0a09362ee26b1d60', '530aa6e36f105803', '33112d05d5be9f82', 'a1726db35ac09fc1'}
CED = A['#eab9e422']['#b9d2406c']['ced85689']          # merge threshold (prop ced85689)
# node types seen in the in-progress list of real saves / live active lists (8-hex prefixes)
WAIT = set('35d4c724 dc632779 dd87b432 8ea8f71f 5ccd7730 31108767 b72f3453 e3f0759d 86ea4bc7 a4a8db73 72d5b19e '
           'cb62622b 23bc0e20 cb534cdb 5b5fb344 8bc1ed56 b891afdc e49121b9 35a6102b 5a8957fa 3a48571f 3d9916a2 '
           'f05743e8 9e78a805 49269997 40836152 2f5a98ef'.split())
T = lambda n: N[n]['#3165b05d']
links = lambda n: N[n]['#d9000d42']['#dfa67420']
maxact = lambda n: N[n]['#d9000d42']['#b5184450']
ncomp = lambda n: len(N[n]['#e7a3009e']['#e7a3009e'])

class Sim:
    def __init__(self, wait=WAIT):
        self.active = {}            # node -> activation count   (save: in-progress list)
        self.finished = set()       # save: finished list
        self.q = collections.deque()  # fired (node, port)
        self.wait = wait; self.log = []
    def fire(self, n, port): self.q.append((n, port))
    def post(self, n, port, exit=True):
        """PostNodeEvent(node, kind 0 if exit else 1, port): node must be active."""
        if n not in self.active: return False
        if exit: del self.active[n]
        self.fire(n, port); self.run(); return True
    def waits(self, n):
        t = T(n)
        if t == PASS: return ncomp(n) > 0          # gate: pass-through node with attached conditions
        if t == JOIN: return True
        if t == MERGE: return True                 # only reached when threshold > 1
        return t[:8] in self.wait
    def activate(self, n):
        t = T(n)
        if n in self.active:                        # f_31cca1
            if self.active[n] < maxact(n):
                self.active[n] += 1
                if t == JOIN and self.active[n] >= maxact(n): self.exit_fire(n)
                if t == MERGE and self.active[n] >= CED.get(n, 1): self.exit_fire(n, finish=True)
            return
        if n in self.finished: return
        if ncomp(n) == 0:
            if t == PASS: return self.fire(n, CONT)
            if t == MERGE and CED.get(n, 1) <= 1:
                if maxact(n) > 1: self.finished.add(n)
                return self.fire(n, CONT)
        if t in FWD: return self.fire(n, CONT)
        self.active[n] = 1
        if t == JOIN and maxact(n) <= 1: return self.exit_fire(n)
        if not self.waits(n): self.exit_fire(n)
    def exit_fire(self, n, finish=False):
        self.active.pop(n, None)
        if finish: self.finished.add(n)
        for p, l in links(n).items():
            if l['#50c89589'] or l['#d8cbfcd9']: self.fire(n, p)
    def terminate(self, n):                         # f_7b84ee + T10966.v4 cascade
        self.active.pop(n, None); self.finished.add(n)
        seen = set(); st = [n]
        while st:
            x = st.pop()
            for p, l in links(x).items():
                for t in map(str, l['#50c89589']):
                    if T(t) == MERGE or t in seen: continue      # cascade stops at merge nodes (T21780)
                    seen.add(t); st.append(t)
        for t in seen:
            was = self.active.pop(t, None)
            if T(t) == JOIN: self.finished.add(t)
    def run(self):
        while self.q:
            n, port = self.q.popleft()
            l = links(n).get(port)
            if not l: continue
            for t in l['#50c89589']: self.activate(str(t))
            for t in l['#d8cbfcd9']:
                if str(t) not in self.finished: self.terminate(str(t))

if __name__ == '__main__':
    args = sys.argv[1:]
    wait = set(WAIT)
    if '--wait' in args: wait = set(args[args.index('--wait') + 1].split(','))
    s = Sim(wait); root = str(A['#671d4ee2'])
    s.active[root] = 1; s.exit_fire(root); s.run()
    for a in args:
        if ':' in a and a[0] != '-':
            n, p = a.split(':'); print('post', a, s.post(str(int(n, 16)), p.lower()))
    act = sorted('%08X' % int(n) for n in s.active)
    if args and args[0] == 'newgame':
        seen = set('5C26B547 51B24FAF B6927B8C 2DD677E3 9F8452C9 C65226F6 371EC5A8 7D86F455 E8DE9E83 A9634CD7 31249C66 74441433 71DF4B41'.split())
        print('simulated active', len(act), 'observed after New Game', len(seen))
        print('both', len(seen & set(act)), 'only simulated', sorted(set(act) - seen), 'only observed', sorted(seen - set(act)))
        print('finished (simulated)', sorted('%08X' % int(n) for n in s.finished))
    else:
        print(len(act), 'active:', ' '.join(act)); print('finished:', ' '.join(sorted('%08X' % int(n) for n in s.finished)))

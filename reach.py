# Static reachability from a root function: follows direct calls/jumps, splits code into basic paths, reports the
# functions reached, their size, the mnemonics used, indirect branches, and rip-relative data references.
#   reach.py <rva>...
import sys, struct, collections
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_REG_RIP
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamebuild as G
EXE, BASE = G.EXE, G.BASE
b = open(EXE, 'rb').read()
pe = struct.unpack_from('<I', b, 0x3c)[0]; n = struct.unpack_from('<H', b, pe + 6)[0]
so = pe + 24 + struct.unpack_from('<H', b, pe + 20)[0]
secs = [struct.unpack_from('<8sIIII', b, so + 40 * i) for i in range(n)]
secs = [(nm.rstrip(b'\0').decode(), va, vsz, raw, rsz) for nm, vsz, va, rsz, raw in secs]
def off(rva):
    for nm, va, vsz, raw, rsz in secs:
        if va <= rva < va + rsz: return raw + rva - va
def secname(rva):
    for nm, va, vsz, raw, rsz in secs:
        if va <= rva < va + max(vsz, rsz): return nm
md = Cs(CS_ARCH_X86, CS_MODE_64); md.detail = True
def decode(rva):
    o = off(rva); return next(md.disasm(b[o:o + 16], BASE + rva), None)
insns = {}            # rva -> insn
calls = set(); indirect = []; data = collections.Counter(); work = list(int(x, 16) for x in sys.argv[1:])
roots = set(work)
while work:
    rva = work.pop()
    while rva not in insns:
        i = decode(rva)
        if i is None: print('undecodable at', hex(rva)); break
        insns[rva] = i
        nxt = rva + i.size
        for op in i.operands:
            if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP:
                t = nxt + op.mem.disp; data[(secname(t), t)] += 1
        m = i.mnemonic
        if m == 'ret' or m == 'int3': break
        if m.startswith('j') or m == 'call':
            op = i.operands[0]
            if op.type == X86_OP_IMM:
                t = op.imm - BASE
                if m == 'call': calls.add(t); work.append(t)
                else: work.append(t)
                if m == 'jmp': break
            else:
                indirect.append((hex(rva), i.mnemonic, i.op_str))
                if m == 'jmp': break
        rva = nxt
mn = collections.Counter(i.mnemonic for i in insns.values())
print('instructions', len(insns), 'distinct mnemonics', len(mn), 'functions called', len(calls))
print('mnemonics:', ' '.join(f'{k}:{v}' for k, v in sorted(mn.items(), key=lambda kv: -kv[1])))
print('indirect branches:', indirect[:20])
print('called:', ' '.join(hex(c) for c in sorted(calls)))
secs_used = collections.Counter(s for s, _ in data)
print('rip-relative data refs by section:', dict(secs_used))
print('distinct data targets:', len(data))

def collect(roots):
    """rva -> capstone insn for everything reachable from roots (same walk as above, reusable)."""
    out = {}; work = list(roots)
    while work:
        rva = work.pop()
        while rva not in out:
            i = decode(rva); out[rva] = i; nxt = rva + i.size; m = i.mnemonic
            if m in ('ret', 'int3', 'int'): break
            if m.startswith('j') or m == 'call':
                op = i.operands[0]
                if op.type == X86_OP_IMM:
                    work.append(op.imm - BASE)
                    if m == 'jmp': break
                elif m == 'jmp': break
            rva = nxt
    return out

# A small x86-64 interpreter for the instruction subset the title's save signer uses (reach.py lists it).
# It runs against THIS process's memory after native.map_title() (the real exe mapping and crypto init), and records
# the pages it reads, so the JS port can ship only those. memset (the one import used) and the CRT helpers
# __chkstk / __security_check_cookie are handled as built-ins.
import ctypes, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from capstone.x86 import X86_OP_REG, X86_OP_IMM, X86_OP_MEM
from capstone import x86_const as X

BASE = 0x140000000
M64 = (1 << 64) - 1
md = Cs(CS_ARCH_X86, CS_MODE_64); md.detail = True

# capstone register id -> (gpr index, bit offset, width) or ('x', vector index, width)
GPR = {}
names64 = ['rax', 'rcx', 'rdx', 'rbx', 'rsp', 'rbp', 'rsi', 'rdi'] + [f'r{i}' for i in range(8, 16)]
def _reg(name):
    return getattr(X, 'X86_REG_' + name.upper())
for i, n in enumerate(names64):
    GPR[_reg(n)] = (i, 0, 64)
legacy = ['ax', 'cx', 'dx', 'bx', 'sp', 'bp', 'si', 'di']
for i, n in enumerate(legacy):
    GPR[_reg('e' + n)] = (i, 0, 32); GPR[_reg(n)] = (i, 0, 16)
for i, n in enumerate(['al', 'cl', 'dl', 'bl', 'spl', 'bpl', 'sil', 'dil']):
    GPR[_reg(n)] = (i, 0, 8)
for i, n in enumerate(['ah', 'ch', 'dh', 'bh']):
    GPR[_reg(n)] = (i, 8, 8)
for i in range(8, 16):
    GPR[_reg(f'r{i}d')] = (i, 0, 32); GPR[_reg(f'r{i}w')] = (i, 0, 16); GPR[_reg(f'r{i}b')] = (i, 0, 8)
VEC = {}
for i in range(16):
    VEC[_reg(f'xmm{i}')] = (i, 128); VEC[_reg(f'ymm{i}')] = (i, 256)

class Halt(Exception): pass

class CPU:
    def __init__(self, record=True):
        self.r = [0] * 16
        self.v = [bytearray(32) for _ in range(16)]
        self.cf = self.zf = self.sf = self.of = 0
        self.code = {}
        self.pages = set() if record else None
        self.stack = ctypes.create_string_buffer(0x100000)
        self.steps = 0
    # memory ----------------------------------------------------------------------------------------------
    def _note(self, a, n):
        if self.pages is not None and not (self.sbase <= a < self.sbase + 0x100000):
            for p in range(a >> 12, ((a + n - 1) >> 12) + 1): self.pages.add(p)
    def rd(self, a, n):
        self._note(a, n); return ctypes.string_at(a, n)
    def wr(self, a, data):
        ctypes.memmove(a, bytes(data), len(data))
    def rdi(self, a, n): return int.from_bytes(self.rd(a, n // 8), 'little')
    def wri(self, a, n, val): self.wr(a, (val & ((1 << n) - 1)).to_bytes(n // 8, 'little'))
    # operands --------------------------------------------------------------------------------------------
    def ea(self, op):
        m = op.mem; a = m.disp
        if m.base == X.X86_REG_RIP: a += self.next
        elif m.base: a += self.r[GPR[m.base][0]]
        if m.index: a += self.r[GPR[m.index][0]] * m.scale
        return a & M64
    def get(self, op, size=None):
        if op.type == X86_OP_REG:
            g = GPR.get(op.reg)
            if g: i, sh, w = g; return (self.r[i] >> sh) & ((1 << w) - 1)
            i, w = VEC[op.reg]; return int.from_bytes(self.v[i][:w // 8], 'little')
        if op.type == X86_OP_IMM: return op.imm & ((1 << (8 * (size or op.size))) - 1)
        return self.rdi(self.ea(op), 8 * op.size)
    def put(self, op, val):
        if op.type == X86_OP_REG:
            g = GPR.get(op.reg)
            if g:
                i, sh, w = g
                if w == 64: self.r[i] = val & M64
                elif w == 32: self.r[i] = val & 0xffffffff
                else:
                    mask = ((1 << w) - 1) << sh
                    self.r[i] = (self.r[i] & ~mask & M64) | ((val << sh) & mask)
                return
            raise NotImplementedError('vector put via put()')
        self.wri(self.ea(op), 8 * op.size, val)
    # flags -----------------------------------------------------------------------------------------------
    def flags_logic(self, res, bits):
        res &= (1 << bits) - 1
        self.cf = self.of = 0; self.zf = int(res == 0); self.sf = res >> (bits - 1)
    def flags_add(self, a, b, res, bits):
        m = (1 << bits) - 1; s = bits - 1
        self.cf = int(res > m); r = res & m
        self.zf = int(r == 0); self.sf = r >> s
        self.of = int(((a ^ r) & (b ^ r)) >> s & 1)
    def flags_sub(self, a, b, bits):
        m = (1 << bits) - 1; s = bits - 1; r = (a - b) & m
        self.cf = int(a < b); self.zf = int(r == 0); self.sf = r >> s
        self.of = int(((a ^ b) & (a ^ r)) >> s & 1)
        return r
    def cond(self, cc):
        return {'e': self.zf, 'z': self.zf, 'ne': not self.zf, 'nz': not self.zf, 'b': self.cf, 'ae': not self.cf,
                'be': self.cf or self.zf, 'a': not (self.cf or self.zf), 'l': self.sf != self.of,
                'ge': self.sf == self.of, 'le': self.zf or self.sf != self.of, 'g': not self.zf and self.sf == self.of,
                's': self.sf, 'ns': not self.sf}[cc]
    # execution -------------------------------------------------------------------------------------------
    def insn(self, a):
        i = self.code.get(a)
        if i is None:
            i = next(md.disasm(ctypes.string_at(a, 16), a)); self.code[a] = i
        return i
    def push(self, v): self.r[4] = (self.r[4] - 8) & M64; self.wri(self.r[4], 64, v)
    def pop(self):
        v = self.rdi(self.r[4], 64); self.r[4] = (self.r[4] + 8) & M64; return v
    def call(self, rva, *args, limit=500_000_000):
        self.sbase = ctypes.addressof(self.stack)
        self.r[4] = self.sbase + 0x100000 - 0x1000
        for k, v in zip((1, 2, 8, 9), args): self.r[k] = v
        self.push(0xdead0000)
        rip = BASE + rva
        while rip != 0xdead0000:
            rip = self.step(rip); self.steps += 1
            if self.steps > limit: raise Halt('step limit')
        return self.r[0]
    def step(self, rip):
        i = self.insn(rip); self.next = rip + i.size; nxt = self.next
        m = i.mnemonic; ops = i.operands
        # built-ins by target address ---------------------------------------------------------------------
        if m == 'call' and ops[0].type == X86_OP_IMM:
            t = ops[0].imm
            if t == BASE + 0x55ea040 or t == BASE + 0x5647140: return nxt      # cookie check / __chkstk: no-ops
            if t == BASE + 0x5f40580: self._memset(); return nxt
            self.push(nxt); return t
        if m in ('mov', 'movabs'):
            self.put(ops[0], self.get(ops[1], ops[0].size)); return nxt
        if m == 'movzx':
            self.put(ops[0], self.get(ops[1])); return nxt
        if m in ('movsx', 'movsxd'):
            s = 8 * ops[1].size; v = self.get(ops[1]); v = v - (1 << s) if v >> (s - 1) else v
            self.put(ops[0], v & ((1 << (8 * ops[0].size)) - 1)); return nxt
        if m == 'lea':
            self.put(ops[0], self.ea(ops[1])); return nxt
        if m in ('add', 'sub', 'cmp', 'and', 'xor', 'or', 'test'):
            bits = 8 * ops[0].size; a = self.get(ops[0]); b = self.get(ops[1], ops[0].size)
            if ops[1].type == X86_OP_IMM and ops[1].size < ops[0].size and (ops[1].imm < 0):
                b = ops[1].imm & ((1 << bits) - 1)
            if m == 'add': r = a + b; self.flags_add(a, b, r, bits); self.put(ops[0], r); return nxt
            if m in ('sub', 'cmp'):
                r = self.flags_sub(a, b, bits)
                if m == 'sub': self.put(ops[0], r)
                return nxt
            r = a & b if m in ('and', 'test') else a ^ b if m == 'xor' else a | b
            self.flags_logic(r, bits)
            if m != 'test': self.put(ops[0], r)
            return nxt
        if m in ('inc', 'dec'):
            bits = 8 * ops[0].size; a = self.get(ops[0]); cf = self.cf
            if m == 'inc': r = a + 1; self.flags_add(a, 1, r, bits)
            else: r = self.flags_sub(a, 1, bits)
            self.cf = cf; self.put(ops[0], r); return nxt
        if m in ('shl', 'shr', 'sar', 'rol', 'ror'):
            bits = 8 * ops[0].size; a = self.get(ops[0])
            c = (self.get(ops[1]) if len(ops) > 1 else 1) & (63 if bits == 64 else 31)
            if c == 0: return nxt
            mask = (1 << bits) - 1
            if m == 'shl': r = (a << c) & mask; self.cf = (a >> (bits - c)) & 1
            elif m == 'shr': r = a >> c; self.cf = (a >> (c - 1)) & 1
            elif m == 'sar':
                sa = a - (1 << bits) if a >> (bits - 1) else a; r = (sa >> c) & mask; self.cf = (sa >> (c - 1)) & 1
            elif m == 'rol': c %= bits; r = ((a << c) | (a >> (bits - c))) & mask; self.cf = r & 1
            else: c %= bits; r = ((a >> c) | (a << (bits - c))) & mask; self.cf = r >> (bits - 1)
            if m in ('shl', 'shr', 'sar'): self.zf = int(r == 0); self.sf = r >> (bits - 1)
            self.put(ops[0], r); return nxt
        if m in ('shrx', 'shlx'):
            bits = 8 * ops[0].size; c = self.get(ops[2]) & (bits - 1); a = self.get(ops[1])
            self.put(ops[0], (a >> c) if m == 'shrx' else (a << c) & ((1 << bits) - 1)); return nxt
        if m == 'imul':
            bits = 8 * ops[0].size
            def sx(v): return v - (1 << bits) if v >> (bits - 1) else v
            if len(ops) == 3: r = sx(self.get(ops[1])) * sx(self.get(ops[2], ops[0].size))
            elif len(ops) == 2: r = sx(self.get(ops[0])) * sx(self.get(ops[1]))
            else: raise NotImplementedError('imul one-operand')
            self.put(ops[0], r & ((1 << bits) - 1)); return nxt
        if m.startswith('cmov'):
            if self.cond(m[4:]): self.put(ops[0], self.get(ops[1]))
            elif ops[0].size == 4: self.put(ops[0], self.get(ops[0]))     # 32-bit cmov zero-extends either way
            return nxt
        if m.startswith('set'):
            self.put(ops[0], 1 if self.cond(m[3:]) else 0); return nxt
        if m == 'jmp':
            if ops[0].type == X86_OP_IMM: return ops[0].imm
            raise NotImplementedError(f'indirect jmp at {rip - BASE:#x}')
        if m.startswith('j'):
            return ops[0].imm if self.cond(m[1:]) else nxt
        if m == 'call': raise NotImplementedError(f'indirect call at {rip - BASE:#x}')
        if m == 'ret': return self.pop()
        if m == 'push': self.push(self.get(ops[0])); return nxt
        if m == 'pop': self.put(ops[0], self.pop()); return nxt
        if m == 'nop' or m == 'vzeroupper':
            if m == 'vzeroupper':
                for v in self.v: v[16:] = bytes(16)
            return nxt
        if m in ('vmovups', 'vmovdqu', 'vmovaps', 'vmovdqa'):
            d, s = ops
            if s.type == X86_OP_MEM: data = self.rd(self.ea(s), s.size)
            else: i2, w = VEC[s.reg]; data = bytes(self.v[i2][:w // 8])
            if d.type == X86_OP_MEM: self.wr(self.ea(d), data)
            else: i2, w = VEC[d.reg]; self.v[i2][:] = data + bytes(32 - len(data))
            return nxt
        if m == 'vmovsd' or m == 'vmovss':
            n = 8 if m == 'vmovsd' else 4
            if len(ops) == 2:
                d, s = ops
                if s.type == X86_OP_MEM:
                    i2, _ = VEC[d.reg]; self.v[i2][:] = self.rd(self.ea(s), n) + bytes(32 - n)
                else:
                    i2, _ = VEC[s.reg]; self.wr(self.ea(d), self.v[i2][:n])
                return nxt
            raise NotImplementedError('3-operand ' + m)
        if m == 'vpxor':
            d, a1, a2 = ops; i0, w = VEC[d.reg]; n = w // 8
            x = bytes(self.v[VEC[a1.reg][0]][:n])
            y = self.rd(self.ea(a2), n) if a2.type == X86_OP_MEM else bytes(self.v[VEC[a2.reg][0]][:n])
            self.v[i0][:] = bytes(p ^ q for p, q in zip(x, y)) + bytes(32 - n); return nxt
        if m == 'int': raise Halt(f'int at {rip - BASE:#x} (fast fail)')
        raise NotImplementedError(f'{m} {i.op_str} at {rip - BASE:#x}')
    def _memset(self):
        dst, val, n = self.r[1], self.r[2] & 0xff, self.r[8]
        self.wr(dst, bytes([val]) * n); self.r[0] = dst

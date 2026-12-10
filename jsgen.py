# Compiles the title's save-signer code (x86-64) into one JavaScript function, plus its data snapshot.
#   jsgen.py  (reads wbsnap.json)  -> wbsign.js
# 64-bit registers are pairs of uint32 in R (R[2i] low, R[2i+1] high); addresses are doubles (all < 2^53).
# Every instruction becomes a `case <rva>:` of one switch; straight-line code falls through.
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamebuild as G
sys.argv = ['reach.py', hex(G.SIGN_INNER)]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reach.py')).read().split('\nmn = collections')[0])
exec('def collect' + open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reach.py')).read().split('\ndef collect')[1])
from capstone.x86 import X86_OP_REG, X86_OP_IMM, X86_OP_MEM, X86_REG_RIP
from capstone import x86_const as X

HERE = os.path.dirname(os.path.abspath(__file__))
snap = json.load(open(os.path.join(HERE, 'wbsnap.json')))
code = collect([G.SIGN_INNER, G.SIGN_FINAL])
for a in snap['executed']:
    if a not in code: code[a] = decode(a)

names64 = ['rax', 'rcx', 'rdx', 'rbx', 'rsp', 'rbp', 'rsi', 'rdi'] + [f'r{i}' for i in range(8, 16)]
GPR = {}
def R(n): return getattr(X, 'X86_REG_' + n.upper())
for i, n in enumerate(names64): GPR[R(n)] = (i, 0, 64)
for i, n in enumerate(['ax', 'cx', 'dx', 'bx', 'sp', 'bp', 'si', 'di']): GPR[R('e' + n)] = (i, 0, 32); GPR[R(n)] = (i, 0, 16)
for i, n in enumerate(['al', 'cl', 'dl', 'bl', 'spl', 'bpl', 'sil', 'dil']): GPR[R(n)] = (i, 0, 8)
for i, n in enumerate(['ah', 'ch', 'dh', 'bh']): GPR[R(n)] = (i, 8, 8)
for i in range(8, 16): GPR[R(f'r{i}d')] = (i, 0, 32); GPR[R(f'r{i}w')] = (i, 0, 16); GPR[R(f'r{i}b')] = (i, 0, 8)
VEC = {}
for i in range(16): VEC[R(f'xmm{i}')] = (i, 16); VEC[R(f'ymm{i}')] = (i, 32)
B = G.BASE
SKIP = {G.SECURITY_CHECK_COOKIE, G.CHKSTK}
MEMSET = G.MEMSET

class Unsupported(Exception): pass

def ea(op, nxt):
    m = op.mem
    if m.segment: raise Unsupported('segment')
    parts = []
    disp = m.disp
    if m.base == X86_REG_RIP: return str(B + nxt + disp)
    if m.base: i = GPR[m.base][0]; parts.append(f'((R[{2*i+1}]|0)*4294967296+R[{2*i}])')
    if m.index:
        i = GPR[m.index][0]; parts.append(f'((R[{2*i+1}]|0)*4294967296+R[{2*i}])*{m.scale}')
    if disp: parts.append(str(disp))
    return '(' + '+'.join(parts or ['0']) + ')'

def rd(op, nxt, size=None):
    """JS expression of an operand <= 32 bits wide (unsigned)."""
    if op.type == X86_OP_REG:
        i, sh, w = GPR[op.reg]
        if w == 32 or w == 64: return f'R[{2*i}]'
        if w == 16: return f'(R[{2*i}]&65535)'
        return f'(R[{2*i}]&255)' if sh == 0 else f'((R[{2*i}]>>>8)&255)'
    if op.type == X86_OP_IMM:
        bits = 8 * (size or op.size); return str(op.imm & ((1 << bits) - 1))
    n = op.size
    return {1: f'rd8({ea(op, nxt)})', 2: f'rd16({ea(op, nxt)})', 4: f'rd32({ea(op, nxt)})'}[n]

def wr(op, nxt, v):
    if op.type == X86_OP_REG:
        i, sh, w = GPR[op.reg]
        if w == 32: return f'R[{2*i}]={v};R[{2*i+1}]=0;'
        if w == 16: return f'R[{2*i}]=(R[{2*i}]&0xffff0000)|(({v})&65535);'
        if sh == 0: return f'R[{2*i}]=(R[{2*i}]&0xffffff00)|(({v})&255);'
        return f'R[{2*i}]=(R[{2*i}]&0xffff00ff)|((({v})&255)<<8);'
    n = op.size
    return {1: f'wr8({ea(op, nxt)},{v});', 2: f'wr16({ea(op, nxt)},{v});', 4: f'wr32({ea(op, nxt)},{v});'}[n]

def rd64(op, nxt, sz=8):
    """(lo, hi) expressions of a 64-bit operand; immediates are sign-extended."""
    if op.type == X86_OP_REG:
        i = GPR[op.reg][0]; return f'R[{2*i}]', f'R[{2*i+1}]'
    if op.type == X86_OP_IMM:
        v = op.imm & ((1 << 64) - 1); return str(v & 0xffffffff), str(v >> 32)
    return None

def wr64(op, nxt, lo, hi):
    if op.type == X86_OP_REG:
        i = GPR[op.reg][0]; return f'R[{2*i}]={lo};R[{2*i+1}]={hi};'
    return f'wr64({ea(op, nxt)},{lo},{hi});'

COND = {'e': 'zf', 'ne': '!zf', 'b': 'cf', 'ae': '!cf', 'be': '(cf||zf)', 'a': '!(cf||zf)', 'l': '(!sf!==!of)',
        'ge': '(!sf===!of)', 'le': '(zf||!sf!==!of)', 'g': '(!zf&&!sf===!of)', 's': 'sf', 'ns': '!sf'}   # sf is 0/1, of boolean

def load64(op, nxt):
    """statements putting a 64-bit operand into a,b (lo,hi)."""
    if op.type == X86_OP_MEM: return f'rd64({ea(op, nxt)});a=TL;b=TH;'
    lo, hi = rd64(op, nxt); return f'a={lo};b={hi};'
def load64y(op, nxt):
    if op.type == X86_OP_MEM: return f'rd64({ea(op, nxt)});c=TL;d=TH;'
    lo, hi = rd64(op, nxt); return f'c={lo};d={hi};'

def gen(i):
    rva = i.address - B; nxt = rva + i.size; m = i.mnemonic; ops = i.operands
    sz = ops[0].size if ops else 0
    if m == 'call':
        if ops[0].type != X86_OP_IMM: raise Unsupported('indirect call')
        t = ops[0].imm - B
        if t in SKIP: return ''
        if t == MEMSET: return 'memset();'
        return f'push64({B + nxt});pc={t};continue;'
    if m == 'ret': return 'pc=pop64()-' + str(B) + ';continue;'
    if m == 'jmp':
        if ops[0].type != X86_OP_IMM: raise Unsupported('indirect jmp')
        return f'pc={ops[0].imm - B};continue;'
    if m.startswith('j'):
        return f'if({COND[m[1:]]}){{pc={ops[0].imm - B};continue;}}'
    if m in ('nop',): return ''
    if m == 'push':
        lo, hi = rd64(ops[0], nxt); return f'push64v({lo},{hi});'
    if m == 'pop':
        i0 = GPR[ops[0].reg][0]; return f'pop64();R[{2*i0}]=TL;R[{2*i0+1}]=TH;'
    if m in ('mov', 'movabs'):
        if sz == 8:
            return load64(ops[1], nxt) + wr64(ops[0], nxt, 'a', 'b')
        return wr(ops[0], nxt, rd(ops[1], nxt, sz))
    if m == 'movzx': return wr(ops[0], nxt, rd(ops[1], nxt))
    if m == 'movsxd':
        i0 = GPR[ops[0].reg][0]; return f'a={rd(ops[1], nxt)};R[{2*i0}]=a;R[{2*i0+1}]=(a|0)<0?4294967295:0;'
    if m == 'lea':
        i0, _, w = GPR[ops[0].reg]
        e = ea(ops[1], nxt)
        if w == 64: return f'x={e};R[{2*i0}]=x>>>0;R[{2*i0+1}]=Math.floor(x/4294967296)>>>0;'
        return f'x={e};R[{2*i0}]=x>>>0;R[{2*i0+1}]=0;'
    if m in ('add', 'sub', 'cmp', 'and', 'or', 'xor', 'test'):
        if sz == 8:
            s = load64(ops[0], nxt) + load64y(ops[1], nxt)
            if m == 'add': s += 'x=a+c;lo=x>>>0;y=b+d+(x>4294967295?1:0);hi=y>>>0;cf=y>4294967295;zf=(lo|hi)===0;sf=hi>>>31;of=(((b^hi)&(d^hi))>>>31)===1;'
            elif m in ('sub', 'cmp'): s += 'x=a-c;lo=x>>>0;y=b-d-(x<0?1:0);hi=y>>>0;cf=y<0;zf=(lo|hi)===0;sf=hi>>>31;of=(((b^d)&(b^hi))>>>31)===1;'
            else:
                o = {'and': '&', 'test': '&', 'or': '|', 'xor': '^'}[m]
                s += f'lo=(a{o}c)>>>0;hi=(b{o}d)>>>0;cf=false;of=false;zf=(lo|hi)===0;sf=hi>>>31;'
            if m not in ('cmp', 'test'): s += wr64(ops[0], nxt, 'lo', 'hi')
            return s
        bits = 8 * sz; mask = (1 << bits) - 1; top = bits - 1
        s = f'a={rd(ops[0], nxt)};c={rd(ops[1], nxt, sz)};'
        if m == 'add': s += f'x=a+c;r=x&{mask};r>>>=0;cf=x>{mask};of=((((a^r)&(c^r))>>>{top})&1)===1;'
        elif m in ('sub', 'cmp'): s += f'x=a-c;r=(x&{mask})>>>0;cf=a<c;of=((((a^c)&(a^r))>>>{top})&1)===1;'
        else:
            o = {'and': '&', 'test': '&', 'or': '|', 'xor': '^'}[m]
            s += f'r=((a{o}c)&{mask})>>>0;cf=false;of=false;'
        s += f'zf=r===0;sf=(r>>>{top})&1;'
        if m not in ('cmp', 'test'): s += wr(ops[0], nxt, 'r')
        return s
    if m in ('inc', 'dec'):
        if sz == 8:
            s = load64(ops[0], nxt)
            s += ('x=a+1;lo=x>>>0;hi=(b+(x>4294967295?1:0))>>>0;of=b===0x7fffffff&&lo===0&&hi===0x80000000;' if m == 'inc'
                  else 'x=a-1;lo=x>>>0;hi=(b-(x<0?1:0))>>>0;of=b===0x80000000&&a===0;')
            return s + 'zf=(lo|hi)===0;sf=hi>>>31;' + wr64(ops[0], nxt, 'lo', 'hi')
        bits = 8 * sz; mask = (1 << bits) - 1; top = bits - 1
        s = f'a={rd(ops[0], nxt)};r=((a{"+" if m == "inc" else "-"}1)&{mask})>>>0;'
        s += f'of=a==={(1 << top) - 1 if m == "inc" else 1 << top};zf=r===0;sf=(r>>>{top})&1;'
        return s + wr(ops[0], nxt, 'r')
    if m == 'neg' and sz == 4:
        return f'a={rd(ops[0], nxt)};r=(-a)>>>0;cf=a!==0;of=a===0x80000000;zf=r===0;sf=r>>>31;' + wr(ops[0], nxt, 'r')
    if m in ('shl', 'shr', 'rol', 'ror'):
        cnt = rd(ops[1], nxt) if len(ops) > 1 else '1'
        if sz == 8:
            s = load64(ops[0], nxt) + f'n=({cnt})&63;'
            fn = {'shl': 'shl64', 'shr': 'shr64', 'rol': 'rol64', 'ror': 'ror64'}[m]
            s += f'if(n){{{fn}(a,b,n);'
            if m == 'shl': s += 'cf=n?((n<=32?(b>>>(32-n)):(a>>>(64-n)))&1)===1:cf;'
            elif m == 'shr': s += 'cf=((n<=32?(n===32?b:(a>>>(n-1))):(b>>>(n-33)))&1)===1;'
            if m in ('shl', 'shr'): s += 'zf=(TL|TH)===0;sf=TH>>>31;'
            return s + wr64(ops[0], nxt, 'TL', 'TH') + '}'
        bits = 8 * sz; mask = (1 << bits) - 1; top = bits - 1
        s = f'a={rd(ops[0], nxt)};n=({cnt})&31;if(n){{'
        if m == 'shl': s += f'r=(n>={bits}?0:(a*Math.pow(2,n))%{mask + 1})>>>0;cf=n<={bits}&&((a>>>({bits}-n))&1)===1;'
        elif m == 'shr': s += f'r=(n>={bits}?0:a>>>n)>>>0;cf=((a>>>(n-1))&1)===1;'
        else: raise Unsupported(f'{m} r{sz}')
        s += f'r=(r&{mask})>>>0;zf=r===0;sf=(r>>>{top})&1;' + wr(ops[0], nxt, 'r') + '}'
        return s
    if m in ('shlx', 'shrx'):
        if sz == 8:
            s = load64(ops[1], nxt) + f'n=({rd(ops[2], nxt)})&63;'
            return s + f'{"shl64" if m == "shlx" else "shr64"}(a,b,n);' + wr64(ops[0], nxt, 'TL', 'TH')
        return wr(ops[0], nxt, f'(({rd(ops[1], nxt)})' + (f'<<' if m == 'shlx' else '>>>') + f'(({rd(ops[2], nxt)})&31))>>>0')
    if m == 'imul':
        if sz == 4 and len(ops) == 2: return wr(ops[0], nxt, f'Math.imul({rd(ops[0], nxt)},{rd(ops[1], nxt)})>>>0')
        if sz == 4 and len(ops) == 3: return wr(ops[0], nxt, f'Math.imul({rd(ops[1], nxt)},{rd(ops[2], nxt, 4)})>>>0')
        if sz == 8 and len(ops) == 3:
            return load64(ops[1], nxt) + load64y(ops[2], nxt) + 'mul64(a,b,c,d);' + wr64(ops[0], nxt, 'TL', 'TH')
        raise Unsupported('imul form')
    if m.startswith('cmov'):
        cc = COND[m[4:]]
        if sz == 8: return f'if({cc}){{' + load64(ops[1], nxt) + wr64(ops[0], nxt, 'a', 'b') + '}'
        i0 = GPR[ops[0].reg][0]
        return f'if({cc}){{R[{2*i0}]={rd(ops[1], nxt)};}}R[{2*i0+1}]=0;'
    if m == 'vzeroupper': return 'vzu();'
    if m in ('vmovups', 'vmovdqu', 'vmovaps', 'vmovdqa'):
        d, s_ = ops
        if s_.type == X86_OP_MEM: return f'vld({VEC[d.reg][0]},{ea(s_, nxt)},{s_.size});'
        if d.type == X86_OP_MEM: return f'vst({ea(d, nxt)},{VEC[s_.reg][0]},{d.size});'
        return f'vcp({VEC[d.reg][0]},{VEC[s_.reg][0]},{VEC[d.reg][1]});'
    if m == 'vmovsd' and len(ops) == 2:
        d, s_ = ops
        if s_.type == X86_OP_MEM: return f'vld({VEC[d.reg][0]},{ea(s_, nxt)},8);'
        return f'vst({ea(d, nxt)},{VEC[s_.reg][0]},8);'
    if m == 'vmovss' and len(ops) == 2:
        d, s_ = ops
        if s_.type == X86_OP_MEM: return f'vld({VEC[d.reg][0]},{ea(s_, nxt)},4);'
        return f'vst({ea(d, nxt)},{VEC[s_.reg][0]},4);'
    if m == 'vpxor':
        d, a1, a2 = ops; n = VEC[d.reg][1]
        if a2.type == X86_OP_MEM: return f'vxorm({VEC[d.reg][0]},{VEC[a1.reg][0]},{ea(a2, nxt)},{n});'
        return f'vxor({VEC[d.reg][0]},{VEC[a1.reg][0]},{VEC[a2.reg][0]},{n});'
    raise Unsupported(m)

cases = []; unsupported = {}
addrs = sorted(code)
for k, a in enumerate(addrs):
    i = code[a]
    try: body = gen(i)
    except (Unsupported, KeyError) as e:
        body = f'throw new Error("unsupported {i.mnemonic} {i.op_str} at {a:#x}");'
        unsupported[a] = f'{i.mnemonic} {i.op_str}: {e!r}'
    nxt = a + i.size
    falls = not (i.mnemonic in ('ret', 'jmp', 'int', 'int3') or body.endswith('continue;') and i.mnemonic in ('call',) and 'push64' in body)
    tail = ''
    if falls and (k + 1 == len(addrs) or addrs[k + 1] != nxt) and not body.startswith('throw'):
        tail = f'pc={nxt};continue;'
    dbg = f'TR({a});' if os.environ.get('WBDEBUG') else ''
    cases.append(f'case {a}:{dbg}{body}{tail}')
executed_unsupported = [f'{a:#x} {unsupported[a]}' for a in snap['executed'] if a in unsupported]
print('compiled', len(addrs), 'instructions;', len(unsupported), 'unsupported (none executed in tests)')
assert not executed_unsupported, f'executed but unsupported: {executed_unsupported[:5]}'

js = r'''// Generated by jsgen.py from the title's save signer (do not edit). Runs its x86-64 code over a data snapshot.
const WBSIGN = (() => {
const B = __BASE__, CTX = B + 0x7f00000, OUT = B + 0x7f01000, STK = B + 0x7f80000;
const PAGES = __PAGES__;
const INIT_CTX = '__INIT_CTX__';
const H0 = __H0__;
let P = null;
function b64(s) { const t = atob(s), u = new Uint8Array(t.length); for (let i = 0; i < t.length; i++) u[i] = t.charCodeAt(i); return u; }
const pristine = PAGES.map(([rva, d]) => [rva >>> 12, b64(d)]);
function freshMem() {
  P = new Array(0x8000);
  for (const [pg, u] of pristine) P[pg] = u.slice();
  for (let pg = (CTX - B) >>> 12; pg < ((CTX - B) >>> 12) + 2; pg++) P[pg] = new Uint8Array(4096);
  for (let pg = (STK - B - 0x40000) >>> 12; pg < ((STK - B) >>> 12) + 4; pg++) P[pg] = new Uint8Array(4096);
}
function pg(a) { const o = a - B; const p = P[o >>> 12]; if (!p || o < 0 || o >= 0x8000000) throw new Error('unmapped ' + a.toString(16)); return p; }
function rd8(a) { return pg(a)[(a - B) & 4095]; }
function rd16(a) { return rd8(a) | (rd8(a + 1) << 8); }
function rd32(a) { const o = (a - B) & 4095; if (o <= 4092) { const p = pg(a); return (p[o] | (p[o+1] << 8) | (p[o+2] << 16) | (p[o+3] << 24)) >>> 0; } return (rd16(a) | (rd16(a + 2) << 16)) >>> 0; }
let TL = 0, TH = 0;
function rd64(a) { TL = rd32(a); TH = rd32(a + 4); }
function wr8(a, v) { pg(a)[(a - B) & 4095] = v; }
function wr16(a, v) { wr8(a, v & 255); wr8(a + 1, (v >>> 8) & 255); }
function wr32(a, v) { const o = (a - B) & 4095; if (o <= 4092) { const p = pg(a); p[o] = v; p[o+1] = v >>> 8; p[o+2] = v >>> 16; p[o+3] = v >>> 24; } else { wr16(a, v & 65535); wr16(a + 2, v >>> 16); } }
function wr64(a, lo, hi) { wr32(a, lo); wr32(a + 4, hi); }
const R = new Uint32Array(32);
const TRACE = []; function TR(a) { if (TRACE.length < 3000000) TRACE.push(a); }
const V = Array.from({ length: 16 }, () => new Uint8Array(32));
function sp() { return R[9] * 4294967296 + R[8]; }
function setsp(x) { R[8] = x >>> 0; R[9] = Math.floor(x / 4294967296) >>> 0; }
function push64v(lo, hi) { const s = sp() - 8; setsp(s); wr64(s, lo, hi); }
function push64(x) { push64v(x >>> 0, Math.floor(x / 4294967296) >>> 0); }
function pop64() { const s = sp(); rd64(s); setsp(s + 8); return TH * 4294967296 + TL; }
function shl64(a, b, n) { if (n >= 32) { TH = (a << (n - 32)) >>> 0; TL = 0; } else if (n) { TH = ((b << n) | (a >>> (32 - n))) >>> 0; TL = (a << n) >>> 0; } else { TL = a; TH = b; } }
function shr64(a, b, n) { if (n >= 32) { TL = (b >>> (n - 32)) >>> 0; TH = 0; } else if (n) { TL = ((a >>> n) | (b << (32 - n))) >>> 0; TH = b >>> n; } else { TL = a; TH = b; } }
function rol64(a, b, n) { shl64(a, b, n); const l = TL, h = TH; shr64(a, b, 64 - n); TL = (TL | l) >>> 0; TH = (TH | h) >>> 0; }
function ror64(a, b, n) { shr64(a, b, n); const l = TL, h = TH; shl64(a, b, 64 - n); TL = (TL | l) >>> 0; TH = (TH | h) >>> 0; }
function mul64(a, b, c, d) { const x = BigInt.asUintN(64, ((BigInt(b) << 32n) | BigInt(a)) * ((BigInt(d) << 32n) | BigInt(c))); TL = Number(x & 0xffffffffn); TH = Number(x >> 32n); }
function vzu() { for (const v of V) v.fill(0, 16); }
function vld(r, a, n) { const v = V[r]; v.fill(0); for (let i = 0; i < n; i++) v[i] = rd8(a + i); }
function vst(a, r, n) { const v = V[r]; for (let i = 0; i < n; i++) wr8(a + i, v[i]); }
function vcp(d, s, n) { const t = V[s].slice(0, n); V[d].fill(0); V[d].set(t); }
function vxor(d, x, y, n) { const t = new Uint8Array(32); for (let i = 0; i < n; i++) t[i] = V[x][i] ^ V[y][i]; V[d].set(t); }
function vxorm(d, x, a, n) { const t = new Uint8Array(32); for (let i = 0; i < n; i++) t[i] = V[x][i] ^ rd8(a + i); V[d].set(t); }
function memset() { const d = R[3] * 4294967296 + R[2], v = R[4] & 255, n = R[17] * 4294967296 + R[16]; for (let i = 0; i < n; i++) wr8(d + i, v); R[0] = R[2]; R[1] = R[3]; }
function run(entry, rcx, rdx) {
  R.fill(0); for (const v of V) v.fill(0);
  setsp(STK - 0x1000); push64(0);
  R[2] = rcx >>> 0; R[3] = Math.floor(rcx / 4294967296); R[4] = rdx >>> 0; R[5] = Math.floor(rdx / 4294967296);
  let pc = entry, a = 0, b = 0, c = 0, d = 0, x = 0, y = 0, r = 0, n = 0, lo = 0, hi = 0, cf = false, zf = false, sf = 0, of = false;
  for (;;) {
    if (pc === -B) return R[0];
    switch (pc) {
__CASES__
    default: throw new Error('no code at ' + pc.toString(16));
    }
  }
}
// The save MAC: SHA-256 from the title's fixed inner state (64 key bytes already counted), finished by the white-box.
const K = [0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
function compress(h, m, o) {
  const w = new Uint32Array(64);
  for (let i = 0; i < 16; i++) w[i] = (m[o+4*i] << 24 | m[o+4*i+1] << 16 | m[o+4*i+2] << 8 | m[o+4*i+3]) >>> 0;
  const rr = (x, k) => (x >>> k) | (x << (32 - k));
  for (let i = 16; i < 64; i++) { const s0 = rr(w[i-15], 7) ^ rr(w[i-15], 18) ^ (w[i-15] >>> 3), s1 = rr(w[i-2], 17) ^ rr(w[i-2], 19) ^ (w[i-2] >>> 10); w[i] = (w[i-16] + s0 + w[i-7] + s1) >>> 0; }
  let [A, Bb, C, D, E, F, G, Hh] = h;
  for (let i = 0; i < 64; i++) {
    const t1 = (Hh + (rr(E, 6) ^ rr(E, 11) ^ rr(E, 25)) + ((E & F) ^ (~E & G)) + K[i] + w[i]) >>> 0;
    const t2 = ((rr(A, 2) ^ rr(A, 13) ^ rr(A, 22)) + ((A & Bb) ^ (A & C) ^ (Bb & C))) >>> 0;
    Hh = G; G = F; F = E; E = (D + t1) >>> 0; D = C; C = Bb; Bb = A; A = (t1 + t2) >>> 0;
  }
  return [A, Bb, C, D, E, F, G, Hh].map((v, i) => (v + h[i]) >>> 0);
}
// Builds the signer context exactly as the title's update leaves it: total bytes at +0, a flag at +0x1a8, the
// partial block at +0x1a9 with its length at +0x1f0, and the plain state words at +0x1f8.
function context(msg) {
  const c = b64(INIT_CTX);
  if (msg.length === 0) return c;
  let h = H0.slice(), full = msg.length - (msg.length % 64);
  for (let o = 0; o < full; o += 64) h = compress(h, msg, o);
  const dv = new DataView(c.buffer), tail = msg.length - full;
  dv.setUint32(0, 64 + full, true); dv.setUint32(4, 0, true);
  c[0x1a8] = 1; c.set(msg.subarray(full), 0x1a9); dv.setUint32(0x1f0, tail, true); dv.setUint32(0x1f4, 0, true);
  h.forEach((v, i) => dv.setUint32(0x1f8 + 4 * i, v, true));
  return c;
}
function sign(msg) {
  freshMem();
  const c = context(msg);
  for (let i = 0; i < c.length; i++) wr8(CTX + i, c[i]);
  const rc = run(__SIGN_FINAL__, CTX, OUT) >>> 0;
  if (rc !== __OK__) throw new Error('signer failed ' + rc.toString(16));
  const out = new Uint8Array(32); for (let i = 0; i < 32; i++) out[i] = rd8(OUT + i);
  return out;
}
return { sign, context, TRACE, R };
})();
if (typeof module !== 'undefined') module.exports = WBSIGN;
'''
js = js.replace('__PAGES__', json.dumps(snap['pages'])).replace('__INIT_CTX__', __import__('base64').b64encode(bytes.fromhex(snap['init_ctx'])).decode())
js = js.replace('__BASE__', hex(G.BASE)).replace('__SIGN_FINAL__', hex(G.SIGN_FINAL)).replace('__OK__', hex(G.CRYPTO_OK))
js = js.replace('__H0__', json.dumps(snap['inner_state'])).replace('__CASES__', '\n'.join(cases))
open(os.path.join(HERE, 'wbsign.js'), 'w', newline='\n').write(js)
print('wrote wbsign.js', len(js), 'bytes')

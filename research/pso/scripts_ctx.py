# For every mission/completion-id constant in a listing: the first call / callvirt / native that follows (idiom census).
# python -I scripts_ctx.py <listing.asm> [max instr look-ahead]
import sys, re, collections
L = open(sys.argv[1], encoding='utf-8').read().split('\n'); K = int(sys.argv[2]) if len(sys.argv) > 2 else 14
c = collections.Counter(); ex = {}
for i, l in enumerate(L):
    if '; mission ' in l or '; completion-id' in l:
        for j in range(i + 1, min(i + 1 + K, len(L))):
            m = re.search(r'\b(call|callvirt|native|callbuiltin|beq|bne|bgt|ceq|ret|stelem|sti)\S*\s*([^;(]*)', L[j])
            if m and m.group(1) in ('call', 'callvirt', 'native', 'beq', 'bne', 'bgt', 'ceq', 'stelem', 'sti'):
                key = m.group(1) + ' ' + (m.group(2).split(' argc')[0].strip() if m.group(1) in ('call', 'callvirt', 'native') else '')
                c[key] += 1; ex.setdefault(key, L[i].split()[0]); break
for k, n in c.most_common(45): print(f'{n:5d}  {k:60s} e.g. at {ex[k]}')

# Writes aesdata.json, the white-box AES data the page decrypts story saves with: the 16 input encodings and the
# 16 round tables from the exe (addresses in gamebuild.py), and the CTR context dumped from the running game
# (ctx-story.bin, made with research/trace5.ps1), without its trailing zero bytes.
#   mkaes.py [ctx-story.bin] [aesdata.json]
import base64, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wbaes

ctx_path = sys.argv[1] if len(sys.argv) > 1 else 'ctx-story.bin'
out_path = sys.argv[2] if len(sys.argv) > 2 else 'aesdata.json'
at = wbaes._exe_reader(wbaes.EXE)
order = list(wbaes.T_RVA)
b64 = lambda b: base64.b64encode(b).decode()
d = {'in': b64(b''.join(at(wbaes.IN_RVA + 0x100 * i, 0x100) for i in range(16))),
     'T': b64(b''.join(at(wbaes.T_RVA[k], 0x400) for k in order)),
     'T_order': order,
     'ctx': b64(open(ctx_path, 'rb').read().rstrip(b'\0'))}
json.dump(d, open(out_path, 'w'))
print('wrote', out_path)

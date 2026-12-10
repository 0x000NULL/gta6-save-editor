# Everything that ties the tools to one game build: the exe, its hash and the addresses (RVAs from image base
# 0x140000000) the native checks, the signer snapshot, the JS signer and the AES tables use. A new build means
# finding each of these again (UPDATING.md) and changing only this file.
#   python gamebuild.py   checks that EXE is the exe this file describes
import hashlib, os, sys

BUILD = '1.0.2.1'                                   # also shown by the page (mkeditor.py)
EXE = os.environ.get('GTA6_EXE', r'H:\GTA6\GTA6.Xbox.v1.0.2.1\game_scarlett_master.exe')
EXE_SHA256 = 'e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993'
BASE = 0x140000000

# crypto library (save MAC)
CRYPTO_INIT = 0x5601240          # lazy init of its tables and heap table
SIGN_KEY = 0x66fd190             # .rdata key blob of the signing key (magic 25 77 f2 65)
VERIFY_KEY = 0x66fd310           # .rdata key blob the load check verifies with (key 5)
SIGN_OPEN = 0x5603f60            # (key blob, &ctx)
VERIFY_OPEN = 0x56037a0          # (key blob, &ctx)
SIGN_UPDATE = 0x5604100          # (ctx, data, len)
VERIFY_UPDATE = 0x5603940        # (ctx, data, len)
SIGN_FINAL = 0x5604180           # (ctx, out32)
VERIFY_FINAL = 0x56039c0         # (ctx, tag32, &ok)
CRYPTO_OK = 0x21a4eec3           # the library's success code
SIGN_INNER = 0x5613400           # second root of the signer's code (jsgen.py)
SECURITY_CHECK_COOKIE, CHKSTK, MEMSET = 0x55ea040, 0x5647140, 0x5f40580

# load checks (gamecheck.py)
ASAV_PARSE = 0x28d0450           # (obj, blob0) -> 1
ASAV_OBJ_INIT = 0x1a5e1c0        # (obj)

# white-box AES-256 (wbaes.py): 16 x 256-byte input encodings, then 16 x 256 u32 round tables 0x400 apart
AES_IN = 0x60c5be0
AES_T0 = 0x60c6be0

# what every story save of this build holds (seen in all 110 saves on hand, 2026-12-10): the page warns when a save
# differs, as it was then written by another build. The block list is the schema's (editor-schema.json "b").
SAVE = {'asav': 2,            # ASAV header +0x04
        'jsav': 3,            # JSAV +0x04
        'saveVersion': 15}    # MasterVersion (029bbf82) saveVersion (2e4a1cda)


def check(exe=EXE):
    h = hashlib.sha256()
    with open(exe, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
    return h.hexdigest() == EXE_SHA256


if __name__ == '__main__':
    ok = check()
    print(f'{"ok  " if ok else "FAIL"} {EXE} is build {BUILD}' + ('' if ok else ' (sha256 differs: see UPDATING.md)'))
    sys.exit(0 if ok else 1)

# web_sibling.py - find title/description pairs in the English text table WITHOUT knowing the text id strings.
# joaat's last three steps are invertible, so from a key K = joaat(id) the state before them can be recovered and
# hashing continued: sibling(K, "_desc") == joaat(id + "_desc") for the unknown id. A key whose "_desc" sibling
# is also a text key is a mission-like entry (title + description). This lists the ones missiontext.json lacks.
# (Brute-forcing id strings and "confirming" them with _desc does NOT work: any string that collides with the
#  real id on joaat collides on id+"_desc" too. Tried on 2026-12-01, gave nonsense like com_deal_rdfra.)
# Stdlib only. Run with the scratch folder as working directory, on an exact text table (the shared alltext.pkl is
# mis-keyed; build one with: python -I mapdata_text.py <rpf-data/data.rpf/8410e9bb60b98d7e.rpf> <out.pkl>):
#   python <repo>/research/pso/web_sibling.py --text wf1/web/alltext_exact.pkl                walkthrough titles that
#                                                                                              have no id in missiontext.json
#   python <repo>/research/pso/web_sibling.py --text wf1/web/alltext_exact.pkl --all          every pair whose key is
#                                                                                              not in missiontext.json
#   python <repo>/research/pso/web_sibling.py --text wf1/web/alltext_exact.pkl --suffix _tip  use another suffix
import json, os, pickle, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
M = 0xFFFFFFFF
INV9, INV32769 = pow(9, -1, 1 << 32), pow(32769, -1, 1 << 32)
TITLES = ["Gear Up", "Just a Scratch", "Pipework", "Clean Up After Donnie", "Down to Earth", "Daily Driver",
          "Just Moved In", "Here, Kitty Kitty", "Car Service", "Clonin' Keys, Makin' Gs", "Unfinished Business",
          "Heist Planning", "Tie Up Loose Ends", "Get Shirley's Rum", "Steal the Scooter", "If the Clothes Fit",
          "Overnight Charges", "New Look", "How Do I Look?", "Painkiller Supplier", "Prepare for Vice City",
          "Hit Avery Pawn", "Hit Kingpin Bowling", "Deposit Cash Into BuckMe", "Donnie's Lost Drugs",
          "Find the Lost Drugs", "Catch a Bigger Fish", "Behind on Payments", "Pick Up A Gun", "Yasmani's Jewelry Jobs",
          "Send Money to Lorena", "Encrypted Hard Drive", "Get Your Wheels", "It's A Date!", "Bad Driver!",
          "Got Pills?", "Ring the Bell!", "Building a Life", "Play Nurse", "Meditate with Lucia", "Impounded Vehicle"]


def mix(h, s):
    for c in s.lower().encode():
        h = (h + c) & M
        h = (h + (h << 10)) & M
        h ^= h >> 6
    return h


def fin(h):
    h = (h + (h << 3)) & M
    h ^= h >> 11
    return (h + (h << 15)) & M


def unfin(k):
    h = (k * INV32769) & M          # undo h += h << 15
    h ^= h >> 11                    # undo h ^= h >> 11 (two rounds are enough for a 32-bit value)
    h ^= h >> 22
    return (h * INV9) & M           # undo h += h << 3


def sibling(k, suffix):
    return fin(mix(unfin(k), suffix))


if __name__ == "__main__":
    for s in ("com_kbos_shop", "mtl_wake", "a"):
        assert unfin(fin(mix(0, s))) == mix(0, s) and sibling(fin(mix(0, s)), "_desc") == fin(mix(0, s + "_desc"))
    suffix = sys.argv[sys.argv.index("--suffix") + 1] if "--suffix" in sys.argv else "_desc"
    path = sys.argv[sys.argv.index("--text") + 1] if "--text" in sys.argv else "alltext.pkl"
    text, src = pickle.load(open(path, "rb"))
    if text.get(0x5CB7DB5C) != "Gear Up":   # the shared alltext.pkl of 2026-12-01 is mis-keyed on 202,642 keys
        print(f"WARNING: {path} is the mis-keyed text table (key 5cb7db5c is not 'Gear Up'); results may be wrong")
    mt = json.load(open(os.path.join(REPO, "missiontext.json"), encoding="utf-8"))
    known = {int(k, 16) for k in mt}
    norm = lambda s: " ".join(s.replace("\u2019", "'").lower().split())
    pairs = {k: sibling(k, suffix) for k, v in text.items() if isinstance(v, str) and sibling(k, suffix) in text}
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"{len(pairs)} text keys have a '{suffix}' sibling; {sum(k in known for k in pairs)} of them are in "
          f"missiontext.json ({len(known)} entries); {sum(k not in pairs for k in known)} missiontext.json ids have none")
    if "--all" in sys.argv:
        rows = [k for k in pairs if k not in known]
    else:
        want = {norm(t) for t in TITLES}
        rows = [k for k, v in text.items() if isinstance(v, str) and norm(v) in want]
    for k in sorted(rows, key=lambda k: (norm(text[k]), k)):
        d = pairs.get(k)
        print(f"{k:08x} {text[k]!r:36s} " + (f"{suffix} {d:08x}: {text[d]!r}" if d is not None else f"(no {suffix} sibling)")
              + ("   [already in missiontext.json]" if k in known else ""))

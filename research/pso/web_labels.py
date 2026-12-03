# web_labels.py - check the "pending mission" map labels that public walkthroughs print (PowerPyx writes every
# mission as "Title (starting name on the map)") against the game's own English text table, then list the flow
# graph nodes whose property columns hold that text key. Ties public vocabulary to node ids.
# Stdlib only. Run with the scratch folder (the folder holding a47.json, lf-live.txt) as working directory:
#   python <repo>/research/pso/web_labels.py --text wf1/web/alltext_exact.pkl                (built-in chapter 1/2 labels)
#   python <repo>/research/pso/web_labels.py --text wf1/web/alltext_exact.pkl "Go See Cal"   (any strings: exact match,
#                                                                                             case and apostrophes ignored)
#   python <repo>/research/pso/web_labels.py --text wf1/web/alltext_exact.pkl --missions     (walkthrough titles that
#                                                                                             missiontext.json lacks)
# The text table must be an exact one: python -I mapdata_text.py <rpf-data/data.rpf/8410e9bb60b98d7e.rpf> <out.pkl>.
# Without --text the shared alltext.pkl is read, which is mis-keyed (the script warns).
import json, os, pickle, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# (mission title, label on the map before it starts) as printed on powerpyx.com/gta-6-full-walkthrough-all-missions/
LABELS = [
    ("Gear Up", "Pick Up Another Gun"), ("Lab Fees", "Collect Brian's Rent"), ("Just a Scratch", "Fix Your Car"),
    ("Unwanted Attention", "Go See Cal"), ("Pipework", "Collect Mandy's Rent"), ("Hey Arnold!", "Meet Brian"),
    ("Island Dreams", "Work for Kenton"), ("Feng Shui", "Meet Cal"), ("Coming Home", "Lucia's Release"),
    ("Clean Up After Donnie", "Donnie's Drop"), ("Buck Me", "Set Up Bank Account"), ("Down to Earth", "Meet Brian"),
    ("Day Release", "Meet Mattia & Kat"), ("Clear Skies", "Join Donnie On A Job"), ("Swamped", "Meet Brian"),
    ("Don Gone", "Head to Donnie's Trailer"), ("Recalibration", "Talk to Lucia"),
    ("Tourist Trap", "Take Up Mattia's Offer"), ("Take Care of Jason", "Play Nurse"),
    ("Overnight Charges", "See Linda, The Manager"), ("Girls' Trip", "Find Painkillers"),
    ("Moses", "Take A Vehicle to Moses"), ("Ambulance Chaser", "Move the Ambulance"),
    ("Slam Dunk", "Find Painkillers"), ("Daily Driver", "Steal the Crawler for Moses"),
    ("Breakfast Run", "Check on Jason"), ("Afternoon Delight", "Rob Vicki's Boss"),
    ("Checking Out", "Move to Vice City"), ("Thrillbillies", "Check Out the Mud Club"),
    ("Twist Wrist, Smash, Grab", "Join Billy on a Job"), ("Veteran Hunted", "Meet Bret"),
    # missions that the walkthroughs list without a second name (title = list entry)
    ("Get Shirley's Rum", "Get Shirley's Rum"), ("Steal the Scooter", "Steal the Scooter"),
    ("Deposit Cash Into BuckMe", "Deposit Cash Into BuckMe"), ("Save for the Future", "Save for the Future"),
    ("Building a Life", "Building a Life"), ("Just Moved In", "Just Moved In"), ("New Look", "New Look"),
    ("How Do I Look?", "How Do I Look?"), ("Painkiller Supplier", "Painkiller Supplier"),
    ("Got Pills?", "Got Pills?"), ("Behind on Payments", "Behind on Payments"),
    ("Prepare for Vice City", "Prepare for Vice City"), ("Pick Up A Gun", "Pick Up A Gun"),
    ("Hit Avery Pawn", "Hit Avery Pawn"), ("Hit Kingpin Bowling", "Hit Kingpin Bowling"),
    ("Impounded Vehicle", "Impounded Vehicle"), ("Pick up Groceries", "Pick up Groceries"),
    ("Buy Flowers", "Buy Flowers"), ("Buy Lucia a Necklace", "Buy Lucia a Necklace"), ("Get The Chop", "Get The Chop"),
    ("Get Lucia's Clothes", "Get Lucia's Clothes"), ("Catch a Bigger Fish", "Catch a Bigger Fish"),
    ("Meditate with Lucia", "Meditate with Lucia"), ("Find the Lost Drugs", "Find the Lost Drugs"),
    ("Clock Out", "Clock Out"), ("Ring the Bell!", "Ring the Bell!"), ("Donnie's Lost Drugs", "Donnie's Lost Drugs"),
    # the "Starting Objective" names on ign.com where they differ from PowerPyx's
    ("Coming Home", "Pick Up Lucia"), ("Clean Up After Donnie", "Find Donnie's Package"),
    ("Play Nurse", "Take Care of Jason"), ("Girls' Trip", "Got Pills?"),
]

# walkthrough titles of main missions that missiontext.json has no id for (to look up in the text table)
NEW_TITLES = ["Gear Up", "Just a Scratch", "Pipework", "Clean Up After Donnie", "Down to Earth", "Daily Driver",
              "Just Moved In", "Here, Kitty Kitty", "Car Service", "Clonin' Keys, Makin' Gs", "Honest Abe",
              "Unfinished Business", "Starting From Zero", "Heist Planning", "Tie Up Loose Ends", "Got Pills?",
              "Ring the Bell!", "If the Clothes Fit", "Overnight Charges", "Prepare for Vice City"]


def norm(s):
    return " ".join(s.replace("’", "'").replace("‘", "'").lower().split())


def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xFFFFFFFF
        h = (h + (h << 10)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF
    h ^= h >> 11
    return (h + (h << 15)) & 0xFFFFFFFF


def load():
    # --text <pkl>: the shared alltext.pkl of 2026-12-01 is mis-keyed on 202,642 of 323,901 keys (868 in the main
    # file); use a table rebuilt with mapdata_text.py, which this check recognises by a key from the bad zone
    path = sys.argv[sys.argv.index("--text") + 1] if "--text" in sys.argv else "alltext.pkl"
    text, src = pickle.load(open(path, "rb"))
    if text.get(0x5CB7DB5C) != "Gear Up":
        print(f"WARNING: {path} is the mis-keyed text table (key 5cb7db5c is not 'Gear Up'); results may be wrong")
    by = {}
    for k, v in text.items():
        if isinstance(v, str) and len(v) < 80:
            by.setdefault(norm(v), []).append(k)
    return text, src, by


def node_index():
    a = json.load(open("a47.json"))
    idx = {}  # value -> [(table, column, node)]
    for tname, col in a["#eab9e422"].items():
        if not isinstance(col, dict):
            continue
        for pname, per in col.items():
            if isinstance(per, dict):
                for node, v in per.items():
                    if isinstance(v, int) and v > 0xFFFF:
                        idx.setdefault(v, []).append((tname.lstrip("#"), pname, int(node)))
    return a["#e492ee45"], idx


if __name__ == "__main__":
    assert joaat("com_kbos_shop") == 0x2D7D2164 and norm("Mandy’s  Rent") == "mandy's rent"
    sys.stdout.reconfigure(encoding="utf-8")
    text, src, by = load()
    if "--missions" in sys.argv:
        mt = json.load(open(os.path.join(REPO, "missiontext.json"), encoding="utf-8"))
        known = {norm(v[1]): v[0] for v in mt.values() if v[1]}
        for t in NEW_TITLES:
            keys = by.get(norm(t), [])
            print(f"{t!r}: in missiontext.json: {known.get(norm(t), 'NO')}; text keys with this exact string: "
                  + (", ".join(f"{k:08x}({src.get(k)})" for k in keys) or "none"))
        sys.exit(0)
    nodes, idx = node_index()
    live = set()
    if os.path.exists("lf-live.txt"):
        live = {int(x, 16) for x in open("lf-live.txt").read().replace(",", " ").split() if x.strip()}
    skip = {sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--text"}
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a not in skip]
    todo = [("", a) for a in args] or LABELS
    hit = 0
    for title, label in todo:
        keys = by.get(norm(label), [])
        hit += bool(keys)
        print(f"{label!r}" + (f"  <- map label of '{title}'" if title and title != label else ""))
        if not keys:
            print("     NOT in the English text table")
        for k in keys:
            refs = idx.get(k, [])
            print(f"     text key {k:08x} ({src.get(k)}): {len(refs)} node reference(s)")
            for tn, pn, n in refs[:12]:
                nt = nodes.get(str(n), {}).get("#3165b05d", "?")[:8]
                print(f"        node {n:08X} type {nt} column {tn}/{pn}" + ("  [active in the Lab Fees save]" if n in live else ""))
    print(f"{hit} of {len(todo)} labels exist verbatim in the game's English text")

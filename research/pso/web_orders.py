# web_orders.py - read the mission lists out of six saved public walkthrough pages (made into text with
# web_html2txt.py --links), print them side by side per chapter, and compare with missionorder.txt / missiontext.json.
# Stdlib only. The pages are untrusted data: keep this script outside the folder that holds them.
# Run:  python -I web_orders.py <txt folder> [--json out.json] [--chapters 1,2] [--compare <repo root>]
#       python -I web_orders.py <txt folder> --chapters 0 --compare <repo root> --emit <web_order.txt>   (corrected order)
#   <txt folder> must hold: www.dexerto.com_wikis_gta-6_mission-list_.txt, www.gtabase.com_gta-6_missions.txt,
#   gta.wiki_wiki_Missions_in_GTA_VI.txt, misc/ign_walkthrough.txt, misc/vgc_hub.txt, powerpyx/p367985.txt
# The script checks the counts it found against the counts read by hand on 2026-12-01 and stops if a page changed.
import json, os, re, sys

LINK = re.compile(r"\s*<[^>]*>")


def key(t):
    """title -> comparison key ("Girl's Trip" == "Girls' Trip", "Just A Scratch" == "Just a Scratch")"""
    return re.sub(r"[^a-z0-9]", "", t.replace("&", "and").lower())


def lines(folder, name):
    return open(os.path.join(folder, name), encoding="utf-8").read().split("\n")


def dexerto(folder):
    out, ch = {}, None
    for l in lines(folder, "www.dexerto.com_wikis_gta-6_mission-list_.txt"):
        m = re.match(r"### Chapter (\d): ", l)
        if m:
            ch = int(m.group(1))
        elif l.startswith("#"):
            ch = None
        elif ch and l and "Article continues" not in l:
            out.setdefault(ch, []).append((LINK.sub("", l).strip(), "main", ""))
    return out


def gtabase(folder):
    out, ch = {}, None
    L = lines(folder, "www.gtabase.com_gta-6_missions.txt")
    for i, l in enumerate(L):
        m = re.match(r"## Chapter (\d)$", l)
        if l == "## Prologue":
            ch = 1
            out.setdefault(1, []).append(("Prologue", "main", ""))
        elif m:
            ch = int(m.group(1))
        elif l.startswith("## "):
            ch = None if out else ch
        elif ch and l.startswith("### ") and len(l) > 4:
            t = l[4:]
            kind = "optional" if "OPTIONAL" in t else "main"
            note = "missable" if "MISSABLE" in t else ("point of no return" if "POINT OF NO RETURN" in t else "")
            t = re.sub(r"\s*(OPTIONAL(MISSABLE)?|CHAPTER \d POINT OF NO RETURN)$", "", t)
            out.setdefault(ch, []).append((re.sub(r"^\d+\.\s*", "", t), kind, note))
    return out


def ign(folder):
    out, ch, L = {}, None, lines(folder, os.path.join("misc", "ign_walkthrough.txt"))
    for i, l in enumerate(L):
        m = re.match(r"## Chapter (\d) - ", l)
        if m:
            ch = int(m.group(1))
        elif l.startswith("## ") or l.startswith("### Up Next"):
            ch = None
        elif ch and l.startswith("### "):
            # the heading above "Building a Life" is mis-typed on the page: the link line below it has the real name
            name = next((LINK.sub("", x).replace(" Walkthrough", "").strip() for x in L[i + 1:i + 5]
                         if x.strip().endswith(">") and "Walkthrough" in x), l[4:])
            lab = next((x[2:] for x in L[i + 1:i + 8] if x.startswith("| ") and "Rewards" not in x and len(x) > 3), "")
            lab = re.split(r"\s+[–-]\s*|[–-]\s+", lab, maxsplit=1)[0] if re.search(r"\s[–-]\s?|[–-]\s", lab) else ""
            out.setdefault(ch, []).append((name, "main", lab if len(lab) < 45 else ""))
    return out


def vgc(folder):
    out, ch = {}, None
    for l in lines(folder, os.path.join("misc", "vgc_hub.txt")):
        m = re.match(r"###? Chapter (\d)$", l)
        if m:
            ch = int(m.group(1))
        elif l.startswith("#"):
            ch = None
        elif ch and re.search(r"Mission [Ww]alkthrough", l):
            out.setdefault(ch, []).append((LINK.sub("", l).split(" Mission ")[0].strip(), "main", ""))
    return out


def powerpyx(folder):
    out, ch = {}, None
    for l in lines(folder, os.path.join("powerpyx", "p367985.txt")):
        m = re.match(r"## Chapter (\d)$", l)
        if l == "## Prologue":
            ch = 1
        elif m:
            ch = int(m.group(1))
        elif l.startswith("## "):
            ch = None
        elif ch and "<https://www.powerpyx.com/gta-6-" in l:
            t = l.split(" <https://")[0]
            kind = "optional" if t.startswith("Optional") else "main"
            t = re.sub(r"^Optional – |^\[[^\]]*\]\s*", "", t)
            m2 = re.match(r"(.*?)\s*\((.*)\)$", t)
            out.setdefault(ch, []).append((m2.group(1), kind, m2.group(2)) if m2 else (t, kind, ""))
    return out


def gtawiki(folder):
    out, ch = {}, None
    for l in lines(folder, "gta.wiki_wiki_Missions_in_GTA_VI.txt"):
        m = re.match(r"## Chapter (\d): ", l)
        if l == "## Prologue":
            ch = 1
        elif m:
            ch = int(m.group(1))
        elif l.startswith("## "):
            ch = None
        elif ch and l.startswith("| ") and " </w/" in l and "File:" not in l:
            t = l[2:].split(" </w/")[0]
            out.setdefault(ch, []).append((t, "optional" if "(Optional)" in l else "main", ""))
    return out


SOURCES = [("dexerto", dexerto), ("vgc", vgc), ("ign", ign), ("gtawiki", gtawiki), ("gtabase", gtabase), ("powerpyx", powerpyx)]
# main-mission counts per chapter read by hand from the pages on 2026-12-01 (chapter 1 includes the Prologue)
EXPECT = {"dexerto": [22, 11, 26, 25, 7], "vgc": [22, 13, 28], "ign": [23, 18, 27, 27, 8],
          "gtabase": [25, 18, 30, 26, 9], "gtawiki": [22, 11]}
# gtabase: its own summary table says 27 main missions in chapter 4, but its numbered headings skip number 76
# ("Pool Day" sits there with an OPTIONAL badge), so 26 numbered headings are found.


def compare(repo, data):
    mt = json.load(open(os.path.join(repo, "missiontext.json"), encoding="utf-8"))
    by_title = {}
    for v in mt.values():
        if v[1]:
            by_title.setdefault(key(v[1]), []).append(v[0])
    order, ch = {}, None
    for l in open(os.path.join(repo, "missionorder.txt"), encoding="utf-8"):
        m = re.match(r"== story Chapter (\d)", l)
        if m:
            ch = int(m.group(1))
        elif l.startswith("=="):
            ch = None
        elif ch and l.strip() and not l.startswith("#"):
            order.setdefault(ch, []).append(l.split())
    titles = {v[0]: v[1] for v in mt.values()}
    for c in sorted(order):
        have = {key(titles.get(i, i)) for ids in order[c] for i in ids}
        print(f"\n== chapter {c}: missionorder.txt has {len(order[c])} lines")
        seen = {}
        for s, d in data.items():
            for t, kind, lab in d.get(c, []):
                seen.setdefault(key(t), [t, kind, set()])[2].add(s)
                if kind == "main":
                    seen[key(t)][1] = "main"
        for k, (t, kind, src) in seen.items():
            if k not in have:
                ids = by_title.get(k)
                print(f"   not in missionorder.txt chapter {c}: {t!r} ({kind}; {len(src)} sources: {', '.join(sorted(src))})"
                      f" -> {'id ' + '/'.join(ids) + ' is known (listed elsewhere or missing)' if ids else 'NO id in missiontext.json'}")
        for ids in order[c]:
            if not any(key(titles.get(i, i)) in seen for i in ids):
                print(f"   in missionorder.txt chapter {c} but in no walkthrough list for it: {' '.join(ids)} "
                      f"({titles.get(ids[0], '?')!r})")


# Chapters 1 and 2 in a play order that respects every unlock rule the walkthroughs give (see findings/web.md).
# A "#..." entry is copied as a comment line. Chapters 3-5 are taken from the IGN list as it stands.
CURATED = {
    1: ["Prologue", "Gone Fishing",
        "# Gone Fishing unlocks four missions at once, playable in any order: Gear Up, Just a Scratch, Lab Fees,",
        "# Unwanted Attention. Pipework follows Lab Fees. Hey Arnold! needs the early ones done (sources differ on which).",
        "Gear Up", "Just a Scratch", "Lab Fees", "Unwanted Attention", "Pipework", "Hey Arnold!", "Island Dreams",
        "Feng Shui", "Coming Home",
        "# Buck Me and Clean Up After Donnie unlock together; Down to Earth needs both.",
        "Buck Me", "Clean Up After Donnie", "Down to Earth",
        "# Day Release and Clear Skies unlock together; Building a Life starts by itself right after Clear Skies.",
        "Day Release", "Clear Skies", "Building a Life", "Swamped", "Don Gone", "Recalibration",
        "# Tourist Trap = point of no return; the next two start by themselves, then chapter 2.",
        "Tourist Trap", "Home Sweet Home", "Discharge Time"],
    2: ["What's in the Bag?",
        "# Play Nurse (objective 'Take Care of Jason') has no map marker and runs until Slam Dunk.",
        "Play Nurse", "Overnight Charges", "Just Moved In", "Ambulance Chaser", "Girls' Trip", "Moses", "New Look",
        "How Do I Look?", "Painkiller Supplier", "Daily Driver", "Behind on Payments", "Slam Dunk", "Breakfast Run",
        "# Coffee Break starts by itself after Breakfast Run; from here Jason and Lucia can be switched.",
        "Coffee Break", "Prepare for Vice City", "Afternoon Delight",
        "# Checking Out = point of no return of chapter 2.",
        "Checking Out"],
}
CHAPTER_NAMES = {1: "Just Like Paradise", 2: "Paradise Lost", 3: "Tits Ass Drug Money", 4: "Vice City, Baby",
                 5: "Top of the World, Ma"}
# hashes found for titles without an id string: s = new completion id in the player's save taken after that
# mission, t = title key that has a "_desc" sibling (web_sibling.py), i.e. what joaat(mission id) would be
NOID = {"Gear Up": "s 5cb7db5c", "Just a Scratch": "s d244cb70", "Pipework": "t c8513199",
        "Clean Up After Donnie": "t 063d968f", "Down to Earth": "t 4cb8cc47", "Just Moved In": "t 145c5b23",
        "Daily Driver": "t bcb712d0", "Overnight Charges": "t e5de4b4d", "New Look": "t 635cc097",
        "How Do I Look?": "t bbccbfe6", "Painkiller Supplier": "t 52ffc75d", "Behind on Payments": "t 0bda9996",
        "Prepare for Vice City": "t d28de264", "Here, Kitty Kitty": "t 04914e8d", "Car Service": "t 2be94893",
        "Clonin' Keys, Makin' Gs": "t dcf9647d", "Yasmani's Jewelry Jobs": "t a9cca81a"}


def emit(repo, data, out):
    mt = json.load(open(os.path.join(repo, "missiontext.json"), encoding="utf-8"))
    old = open(os.path.join(repo, "missionorder.txt"), encoding="utf-8").read().split("\n")
    pos = {i: (n, j) for n, l in enumerate(old) if not l.startswith(("#", "==")) for j, i in enumerate(l.split())}
    by_title = {}
    for v in mt.values():
        if v[1]:
            by_title.setdefault(key(v[1]), []).append(v[0])
    used, res = set(), [
        "# Corrected story order from public walkthroughs, 2026-12-01. Same syntax as missionorder.txt.",
        "# Written by research/pso/web_orders.py --emit; sources and doubts are in research/pso/findings/web.md.",
        "# '# ? Title' = a mission every walkthrough lists but missiontext.json has no id string for",
        "#   (s = completion id seen in the player's save, t = title text key with a _desc sibling).",
        "# Order inside a chapter is one valid play order; many missions unlock together and can be swapped.",
        "# Chapters 1-2 were cross-checked source by source; chapters 3-5 simply follow the IGN list order."]
    for c in range(1, 6):
        res.append(f"== story Chapter {c}: {CHAPTER_NAMES[c]}")
        for t in CURATED.get(c) or [x[0] for x in data["ign"][c]]:
            ids = sorted(by_title.get(key(t), []), key=lambda i: pos.get(i, (1 << 30, 0)))
            if t.startswith("#"):
                res.append(t)
            elif ids:
                res.append(" ".join(ids))
                used.update(ids)
            else:
                res.append(f"# ? {t}" + (f"   ({NOID[t]})" if t in NOID else ""))
    side = False
    for l in old:  # side threads stay as they were, minus what the walkthroughs place in the story chapters
        side = side or l.startswith("== side")
        if side and l.strip():
            keep = [i for i in l.split() if i not in used] if not l.startswith(("#", "==")) else [l]
            if keep:
                res.append(" ".join(keep))
    lost = [i for i in pos if i not in " ".join(res).split()]
    assert not lost, f"ids dropped from missionorder.txt: {lost}"
    open(out, "w", encoding="utf-8", newline="\n").write("\n".join(res) + "\n")
    print(f"wrote {out}: {len(res)} lines, {len(used)} ids placed in story chapters")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = {a: sys.argv[i + 1] for i, a in enumerate(sys.argv) if a.startswith("--") and i + 1 < len(sys.argv)}
    assert key("Girl’s Trip") == key("Girls' Trip") and key("Just A Scratch") == key("Just a Scratch")
    data = {n: f(args[0]) for n, f in SOURCES}
    for n, exp in EXPECT.items():
        got = [sum(1 for x in data[n].get(c, []) if x[1] == "main") for c in range(1, len(exp) + 1)]
        assert got == exp, f"{n}: main missions per chapter {got}, expected {exp} (page layout changed?)"
    sys.stdout.reconfigure(encoding="utf-8")
    if "--json" in opt:
        json.dump(data, open(opt["--json"], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for c in [int(x) for x in opt.get("--chapters", "1,2,3,4,5").split(",")]:
        print(f"\n===== CHAPTER {c} =====")
        for n, d in data.items():
            print(f"-- {n} ({sum(1 for x in d.get(c, []) if x[1] == 'main')} main, "
                  f"{sum(1 for x in d.get(c, []) if x[1] != 'main')} optional)")
            for i, (t, kind, lab) in enumerate(d.get(c, [])):
                print(f"   {i + 1:2d}. {'' if kind == 'main' else '[opt] '}{t}" + (f"   ({lab})" if lab else ""))
    if "--compare" in opt:
        compare(opt["--compare"], data)
    if "--emit" in opt:  # needs --compare <repo root> too
        emit(opt["--compare"], data, opt["--emit"])

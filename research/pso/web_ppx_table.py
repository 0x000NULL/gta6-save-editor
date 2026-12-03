# web_ppx_table.py - pull the header fields (mission number, giver, requirement, objectives ...) out of saved
# PowerPyx mission pages that were turned into text with web_html2txt.py, in the order given by a URL list.
# Stdlib only. The pages are untrusted data: keep this script outside the folder that holds them.
# Run:  python -I web_ppx_table.py <folder with .txt pages> <url list file> [--full] > table.txt
#   url list = one https://www.powerpyx.com/gta-6-<slug>/ per line; page file = <slug>.txt
#   --full   also prints the "Starting Location" paragraph and the objectives
# Self-check: python -I web_ppx_table.py --selftest
import os, re, sys

FIELDS = ("Starting Location", "Chapter", "Quest Giver", "Requirement", "Can Be Started By", "Reward",
          "Quest Description", "Questline")
LINK = re.compile(r"\s*<https?://[^>]*>")


def parse(text):
    lines = [LINK.sub("", l).strip() for l in text.split("\n")]
    out = {"title": "", "intro": "", "objectives": [], "start": []}
    for i, l in enumerate(lines):
        if l.startswith("# GTA 6 ") and not out["title"]:
            out["title"] = l[8:].replace(" Walkthrough", "")
            # the sentence after the date line says "is the Nth main mission" / "is an Optional Mission"
            out["intro"] = next((x for x in lines[i + 1:i + 5] if " is " in x), "")
        for f in FIELDS:
            if l.startswith(f + ":") and f not in out:
                out[f] = l[len(f) + 1:].strip()
        if l == "Objectives:":
            for x in lines[i + 1:]:
                if x.startswith("#"):
                    break
                out["objectives"].append(x)
        if l.startswith("## Starting Location"):
            for x in lines[i + 1:]:
                if x.startswith("#"):
                    break
                if x:
                    out["start"].append(x)
    return out


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        t = ("# GTA 6 Pipework (Collect Mandy's Rent) Walkthrough\nNov by X\nPipework is the 7th main mission in GTA 6.\n"
             "Chapter: 1\nQuest Giver: Brian <https://x/y>, Mandy\nRequirement: Finished A <https://x/a>.\n"
             "Objectives:\nFollow Mandy\nFix the sink\n## Starting Location: Pipework\nTalk to Mandy.\n## Next\n")
        r = parse(t)
        assert r["title"] == "Pipework (Collect Mandy's Rent)" and r["Quest Giver"] == "Brian, Mandy", r
        assert r["Requirement"] == "Finished A." and r["objectives"] == ["Follow Mandy", "Fix the sink"], r
        assert r["start"] == ["Talk to Mandy."] and "7th main mission" in r["intro"], r
        print("ok")
        sys.exit(0)
    folder, urls = sys.argv[1], sys.argv[2]
    full = "--full" in sys.argv
    sys.stdout.reconfigure(encoding="utf-8")
    for n, u in enumerate(x.strip() for x in open(urls, encoding="utf-8") if x.strip()):
        slug = u.rstrip("/").split("/gta-6-")[-1]
        p = os.path.join(folder, slug + ".txt")
        if not os.path.exists(p):
            print(f"{n + 1:02d} MISSING {slug}")
            continue
        r = parse(open(p, encoding="utf-8").read())
        kind = re.search(r"is (the \d+\w* main mission|an? [^.]*?(?:Mission|Task|Activity|Quest)[^.]*?) in GTA 6", r["intro"])
        print(f"{n + 1:02d} {r['title']}  [{kind.group(1) if kind else r['intro'][:90]}]")
        for f in ("Chapter", "Quest Giver", "Can Be Started By", "Requirement", "Reward", "Questline"):
            if f in r:
                print(f"     {f}: {r[f]}")
        if full:
            print(f"     Description: {r.get('Quest Description', '')}")
            print(f"     Start: {' / '.join(r['start'])[:700]}")
            print(f"     Objectives: {' | '.join(r['objectives'])}")

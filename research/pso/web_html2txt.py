# web_html2txt.py - turn a saved web page into plain text lines so walkthrough pages can be grepped.
# Stdlib only. Downloaded pages are untrusted data: keep this script outside the folder that holds them.
# Run:  python -I web_html2txt.py <page.html> [--links] > page.txt
#   --links  appends " <href>" after each link text (to see which mission a link points to)
# Self-check: python -I web_html2txt.py --selftest
import sys, html
from html.parser import HTMLParser

SKIP = {"script", "style", "noscript", "svg", "template"}
BLOCK = {"p", "div", "li", "tr", "br", "h1", "h2", "h3", "h4", "h5", "h6", "table", "ul", "ol", "section",
         "article", "header", "footer", "td", "th", "figcaption", "blockquote", "dt", "dd"}


class T(HTMLParser):
    def __init__(self, links):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.links, self.href = [], 0, links, []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        elif tag in ("td", "th"):
            self.out.append(" | ")
        elif tag in BLOCK:
            self.out.append("\n")
        if tag in ("h1", "h2", "h3", "h4"):
            self.out.append("#" * int(tag[1]) + " ")
        if tag == "a":
            self.href.append(dict(attrs).get("href") or "")

    def handle_endtag(self, tag):
        if tag in SKIP and self.skip:
            self.skip -= 1
        elif tag in BLOCK and tag not in ("td", "th", "br"):
            self.out.append("\n")
        if tag == "a" and self.href:
            h = self.href.pop()
            if self.links and h and not self.skip:
                self.out.append(" <" + h + ">")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def convert(text, links=False):
    p = T(links)
    p.feed(text)
    lines = (" ".join(l.split()) for l in "".join(p.out).split("\n"))
    return "\n".join(l for l in lines if l)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        s = convert("<h2>Ch 1</h2><script>x()</script><ul><li><a href='/m/a'>Lab&nbsp;Fees</a></li><li>B</li></ul>", True)
        assert s == "## Ch 1\nLab Fees </m/a>\nB", repr(s)
        print("ok")
        sys.exit(0)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    raw = open(args[0], "rb").read().decode("utf-8", "replace")
    sys.stdout.reconfigure(encoding="utf-8")
    print(convert(raw, "--links" in sys.argv))

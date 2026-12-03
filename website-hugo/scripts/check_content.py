#!/usr/bin/env python3
"""Deploy check: every built page has its heading and its body text (issue #27).

Why this exists: on 2026-12-03 all 28 /new/projects/<slug>/ pages were built blank
(no heading, no article) while Hugo's exit status, the link checker (htmlproofer)
and every HTTP status all said "fine". This reads the built HTML and fails the
build when a page is empty, so a layout mistake cannot ship silently.

Run from the repo root after `hugo --minify`:

    python3 website-hugo/scripts/check_content.py            # checks website-hugo/public
    python3 website-hugo/scripts/check_content.py --stats    # also print the measured numbers

Python 3 standard library only (runs on the Actions runner's system Python).
Exit status 0 = all good, 1 = at least one page failed (each is named on stderr).

What it asserts, for every .html file under public/ except redirect pages
(a <meta http-equiv=refresh> page, e.g. about.html -> /about/):

  1. exactly one <h1> with non-empty text   (a known-two-h1 allowlist is below)
  2. a non-empty <title>
  3. enough body text in the page's content container (thresholds below)
  3a. every /new/ page has exactly one <main> (issue #28: the landmark and the skip
     link's target; a second one, or none, means top.html/bottom.html went wrong)
  4. for content pages (notes, projects, members), text from the source .md file
     actually appears in each built copy: main, /new/ and /bh/.

Hugo's --minify drops attribute quotes and optional end tags (</p>, </li>), so this
uses html.parser rather than regexes, and compares text, not markup.
"""
import html
import os
import re
import sys
from html.parser import HTMLParser

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HUGO = os.path.join(REPO, "website-hugo")
PUBLIC = os.path.join(HUGO, "public")
CONTENT = os.path.join(HUGO, "content")

# ── Known cases, expected to SHRINK ───────────────────────────────────────────────────
# Pages that today have more than one <h1>. They are allowed for now (so the check can
# go live) but each is named here on purpose: fix the page, then delete its line. When an
# allowlisted page turns out clean the script says so, so stale lines get noticed.
# Keys are the address WITHOUT the /new/ or /bh/ prefix; the entry covers all three
# families (a page that has two h1 on the live site has them in the copies too).
TWO_H1_ALLOWED = {
    "/checkin/",                              # live page only; no /new/ or /bh/ copy
    # The five below get their second <h1> from the source markdown (a "# Pre-Read" or
    # "# Mond(AI)y Coffee - Speaker Pre-Read" line in the .md body), so it appears in
    # all three families. Fix = demote it to ## in the content file.
    "/notes/2026-04-20-anatoly-shilman/",
    "/notes/2026-06-22-sharon-meltzer/",
    "/notes/2026-07-06/",
    "/notes/2026-11-02/",
    "/projects/agentic-return/",
}

# ── Thresholds (measured on the build of origin/main 81e5181, see --stats) ────────────
# Body text = words in the content container, not counting the h1 itself, scripts,
# styles, svg. Blank pages have ~0; the smallest healthy page measured is listed here.
MIN_BODY_WORDS = {
    "main": 5,    # <main>. Smallest real page: 8 words, a "Pre-read coming soon." note
    "new": 10,    # <article>. Smallest real page: 16 words (a short member card)
    "bh": 5,      # <body> above the footer rule. Smallest real page: 8 words (a member card)
}
# The /new/ home page is the one rocket page with no <article>; it is checked on its <main>
# (issue #28; until then on <body>, which also counted the menu and footer words).
NEW_HOME = "/new/index.html"

SKIP_TAGS = {"script", "style", "svg", "template", "noscript"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}


class Page(HTMLParser):
    """Collects title, h1 texts, refresh meta, and word text for main / article / body."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.h1s = []
        self.refresh = False
        self.has = {"main": False, "article": False}
        self.n_main = 0
        self.text = {"main": [], "article": [], "body": []}
        self._skip = 0
        self._depth = {"main": 0, "article": 0, "body": 0, "h1": 0, "title": 0}
        self._h1_buf = None
        self.before_hr = []   # body text up to the first <hr> (the /bh/ footer starts there)
        self._seen_hr = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and "refresh" in (a.get("http-equiv") or "").lower():
            self.refresh = True
        if tag == "hr":
            self._seen_hr = True
        if tag in SKIP_TAGS:
            self._skip += 1
        if tag in ("main", "article"):
            self.has[tag] = True
        if tag == "main":
            self.n_main += 1
        if tag in self._depth and tag not in VOID:
            self._depth[tag] += 1
        if tag == "h1":
            self._h1_buf = []

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS and self._skip:
            self._skip -= 1
        if tag in self._depth and self._depth[tag]:
            self._depth[tag] -= 1
        if tag == "h1" and self._h1_buf is not None:
            self.h1s.append(" ".join("".join(self._h1_buf).split()))
            self._h1_buf = None

    def handle_data(self, data):
        if self._depth["title"] and not self._skip:
            self.title += data
        if self._skip:
            return
        if self._h1_buf is not None:
            self._h1_buf.append(data)
            return  # the heading itself is not "body text"
        if self._depth["body"] and not self._seen_hr:
            self.before_hr.append(data)
        for k in ("main", "article", "body"):
            if self._depth[k]:
                self.text[k].append(data)


def words(text):
    """Lowercase alphanumeric words. Both sides of every comparison go through this, so
    markdown syntax, smart quotes, entities and whitespace differences cancel out."""
    return re.findall(r"[^\W_]+", html.unescape(text).casefold())


def family(addr):
    if addr.startswith("/new/"):
        return "new"
    if addr.startswith("/bh/"):
        return "bh"
    return "main"


def strip_family(addr):
    for p in ("/new", "/bh"):
        if addr.startswith(p + "/"):
            return addr[len(p):]
    return addr


# ── Source content files ─────────────────────────────────────────────────────────────
def read_source(path):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"---\s*\n(.*?)\n---\s*\n?(.*)", raw, re.S)
    fm, body = (m.group(1), m.group(2)) if m else ("", raw)
    t = re.search(r'^title:\s*(.+?)\s*$', fm, re.M)
    title = None
    if t:
        title = t.group(1).strip()
        if title[:1] in "\"'" and title[-1:] == title[:1]:
            title = title[1:-1].replace('\\"', '"')
    draft = bool(re.search(r"^draft:\s*true\s*$", fm, re.M))
    return title, body, draft


def probes(body):
    """Pick distinctive runs of 8 words from the markdown body: the start of the first
    and of the last real paragraph (so a page cut short is caught too).
    A "real paragraph" is a prose line with 8+ words after stripping markdown; headings,
    tables and raw HTML lines are skipped."""
    paras = []
    for block in re.split(r"\n\s*\n", body):
        block = block.strip()
        if not block or block[0] in "#|<>" or block.startswith(("---", "```")):
            continue
        block = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", block)       # images
        block = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", block)    # links keep their text
        block = re.sub(r"https?://\S+", " ", block)               # bare URLs
        block = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", block, flags=re.M)  # list markers
        w = words(block)
        if len(w) >= 8:
            paras.append(w)
    out = []
    for w in (paras[:1] + paras[-1:]):
        run = w[:8]
        if run not in out:
            out.append(run)
    return out


def contains_run(haystack, run):
    n = len(run)
    return any(haystack[i:i + n] == run for i in range(len(haystack) - n + 1))


def content_sources():
    """Yield (section, slug, title, probes) for every non-draft notes/projects/members .md."""
    for section in ("notes", "projects", "members"):
        d = os.path.join(CONTENT, section)
        for name in sorted(os.listdir(d)):
            if not name.endswith(".md") or name.startswith("_"):
                continue
            title, body, draft = read_source(os.path.join(d, name))
            if draft:
                continue
            slug = re.sub(r"\s+", "-", name[:-3].strip().lower())
            yield section, slug, title, probes(body)


def main():
    stats = "--stats" in sys.argv
    if not os.path.isdir(PUBLIC):
        sys.exit("check_content: %s does not exist; run hugo --minify first" % PUBLIC)

    errors, notes = [], []
    parsed = {}      # address -> Page, for the source comparison
    counts = {"main": 0, "new": 0, "bh": 0}
    redirects = {"main": 0, "new": 0, "bh": 0}
    smallest = {"main": (10**9, ""), "new": (10**9, ""), "bh": (10**9, "")}
    allowed_seen = set()

    for root, _dirs, files in os.walk(PUBLIC):
        for f in files:
            if not f.endswith(".html"):
                continue
            full = os.path.join(root, f)
            addr = "/" + os.path.relpath(full, PUBLIC).replace(os.sep, "/")
            fam = family(addr)
            p = Page()
            p.feed(open(full, encoding="utf-8", errors="replace").read())
            if p.refresh:
                redirects[fam] += 1
                continue
            counts[fam] += 1
            parsed[addr] = p
            shown = addr[:-len("index.html")] if addr.endswith("/index.html") else addr

            # 1. exactly one non-empty <h1>
            if len(p.h1s) == 1 and p.h1s[0]:
                pass
            elif len(p.h1s) == 0:
                errors.append("%s: no <h1> (the page has no heading)" % shown)
            elif len(p.h1s) > 1 and strip_family(shown) in TWO_H1_ALLOWED:
                allowed_seen.add(strip_family(shown))
            elif len(p.h1s) > 1:
                errors.append("%s: %d <h1> elements, expected exactly one: %r"
                              % (shown, len(p.h1s), p.h1s))
            else:
                errors.append("%s: the <h1> is empty" % shown)

            # 2. <title>
            if not p.title.strip():
                errors.append("%s: empty or missing <title>" % shown)

            # 3. body text in the content container
            if fam == "main":
                box, label = "main", "<main>"
            elif fam == "bh":
                box, label = "body", "<body>"
            elif addr == NEW_HOME:
                box, label = "main", "<main>"
            else:
                box, label = "article", "<article>"
            if box in ("main", "article") and not p.has[box]:
                errors.append("%s: no %s element (the page body was not drawn)" % (shown, label))
                n = 0
            else:
                # /bh/ pages end in a boilerplate footer after an <hr>; count only what is above it,
                # otherwise a blank /bh/ page would still show ~35 footer words.
                n = len(words(" ".join(p.before_hr if fam == "bh" else p.text[box])))
                if n < MIN_BODY_WORDS[fam]:
                    errors.append("%s: only %d words of body text in %s, need at least %d"
                                  % (shown, n, label, MIN_BODY_WORDS[fam]))
            # 3a. one main landmark on every /new/ page
            if fam == "new" and p.n_main != 1:
                errors.append("%s: %d <main> elements, expected exactly one" % (shown, p.n_main))
            if n < smallest[fam][0]:
                smallest[fam] = (n, shown)
            p.n_words = n

    for stale in sorted(TWO_H1_ALLOWED - allowed_seen):
        notes.append("note: %s is in TWO_H1_ALLOWED but no longer has two <h1>s; "
                     "delete it from the allowlist in check_content.py" % stale)

    # 4. source text appears in every built copy
    checked = 0
    for section, slug, title, runs in content_sources():
        for prefix in ("", "/new", "/bh"):
            addr = "%s/%s/%s/index.html" % (prefix, section, slug)
            shown = addr[:-len("index.html")]
            p = parsed.get(addr)
            if p is None:
                errors.append("%s: built page is missing (source: content/%s/%s.md)"
                              % (shown, section, slug))
                continue
            checked += 1
            box = "body" if prefix == "/bh" else ("main" if prefix == "" else "article")
            hay = words(" ".join(p.text[box]) + " " + " ".join(p.h1s) + " " + p.title)
            # The live and /bh/ note pages are headed with the date, not the front-matter title
            # (e.g. "A Community Project"); only /new/ shows it. So notes check it on /new/ only.
            title_shown = section != "notes" or prefix == "/new"
            if title and title_shown and not contains_run(hay, words(title)):
                errors.append("%s: the title from the source (%r) is not on the page" % (shown, title))
            for run in runs:
                if not contains_run(hay, run):
                    errors.append("%s: source text %r from content/%s/%s.md is not on the page"
                                  % (shown, " ".join(run), section, slug))

    print("check_content: %d main, %d /new/, %d /bh/ pages checked (%d redirect pages skipped: %d/%d/%d); "
          "%d source-vs-built comparisons"
          % (counts["main"], counts["new"], counts["bh"], sum(redirects.values()),
             redirects["main"], redirects["new"], redirects["bh"], checked))
    if stats:
        for fam in ("main", "new", "bh"):
            print("  smallest body, %-4s: %d words (%s)" % (fam, smallest[fam][0], smallest[fam][1]))
    for n in notes:
        print(n)
    if errors:
        print("\ncheck_content FAILED, %d problem(s):" % len(errors), file=sys.stderr)
        for e in errors:
            print("  - " + e, file=sys.stderr)
        sys.exit(1)
    print("check_content: OK")


if __name__ == "__main__":
    main()

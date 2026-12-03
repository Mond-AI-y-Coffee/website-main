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

Two families of page since the swap (issue #33): the site at its main addresses (the
rocket design, which until then was a test copy under /new/) and its plain copy under /bh/.

What it asserts, for every .html file under public/ except redirect pages
(a <meta http-equiv=refresh> page, e.g. about.html -> /about/):

  1. exactly one <h1> with non-empty text   (a known-two-h1 allowlist is below)
  2. a non-empty <title>
  3. enough body text in the page's content container (thresholds below): on a main
     page its <article> (the page that slides in), or its <main> on the few pages that
     have no article (home, 404, Check In: MAIN_ONLY below); on a /bh/ page its <body>
  3a. every main page has exactly one <main> (issue #28: the landmark and the skip
     link's target; a second one, or none, means top.html/bottom.html went wrong)
  4. for content pages (notes, projects, members), text from the source .md file
     actually appears in both built copies: main and /bh/.

Redirect pages are exempt from 1-4 by an explicit rule (issue #33), and checked instead:
  5. every redirect page has a canonical link, says noindex, and its refresh goes to the
     same page as its canonical. Two kinds: Hugo's alias pages (/about.html and friends)
     and the forwarding pages at the old /new/... addresses and /new-paper/ (written by
     layouts/partials/forward/publish.html). Under those old prefixes there may be ONLY
     forwarding pages, and each also carries a visible link to its target.
     (That every old /new/ page HAS a forwarder is check_addresses.py's job.)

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
# Keys are the address WITHOUT the /bh/ prefix; the entry covers both families (a page
# that has two h1 on the site has them in the plain copy too).
# Empty since issue #30: Check In and the five pages with a "# " line in their markdown were fixed at
# the source. A new entry here should be rare and say why, e.g. {"/notes/2026-01-05/"}. (set(), not {}:
# an empty {} is a dict, and the stale-entry note below subtracts sets.)
TWO_H1_ALLOWED = set()

# ── Thresholds (measured on the build of origin/main 81e5181, see --stats) ────────────
# Body text = words in the content container, not counting the h1 itself, scripts,
# styles, svg. Blank pages have ~0; the smallest healthy page measured is listed here.
# (Before the swap, issue #33, "main" was the old design on <main> at 5 words and the
# rocket pages were "new" at 10; the rocket pages are now "main" and keep the 10.)
MIN_BODY_WORDS = {
    "main": 10,   # <article>. Smallest real page: 10 words (a short member card, /members/demitrus-jones/;
                  # 16 until issue #33 dropped the five-word "This page on the current site" link)
    "bh": 5,      # <body> above the footer rule. Smallest real page: 8 words (a member card)
}
# Main pages with no <article>, checked on their <main> instead, each with its own floor.
# The home page (issue #28; until then on <body>, which also counted the menu and footer
# words) and the two pages of their own with no side trip: 404 and Check In (issue #33).
MAIN_ONLY = {
    "/index.html": 10,
    "/404.html": 5,
    "/checkin/index.html": 5,
}
# Old addresses that may hold only forwarding pages (issue #33). See 5. above.
FORWARD_PREFIXES = ("/new/", "/new-paper/")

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
        self.refresh_to = None   # for redirect pages: where the refresh, the canonical and the links go
        self.canonical = None
        self.robots = ""
        self.links = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and "refresh" in (a.get("http-equiv") or "").lower():
            self.refresh = True
            m = re.search(r"url\s*=\s*(\S+)", a.get("content") or "", re.I)
            self.refresh_to = m.group(1).strip("'\"") if m else None
        if tag == "meta" and (a.get("name") or "").lower() == "robots":
            self.robots = (a.get("content") or "").lower()
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical = a.get("href")
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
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
    return "bh" if addr.startswith("/bh/") else "main"


def strip_family(addr):
    return addr[len("/bh"):] if addr.startswith("/bh/") else addr


def url_path(u):
    """The path of an address, absolute or root-relative: "https://x.com/about/" -> "/about/"."""
    return re.sub(r"^[a-z]+://[^/]+", "", u or "", flags=re.I) or "/"


def check_redirect(shown, p, forward):
    """Rule 5: a redirect page is well formed. Returns a list of problems."""
    out = []
    if not p.canonical:
        out.append("%s: redirect page with no canonical link" % shown)
    if "noindex" not in p.robots:
        out.append("%s: redirect page does not say noindex" % shown)
    if not p.refresh_to:
        out.append("%s: refresh with no url" % shown)
    elif p.canonical and url_path(p.refresh_to) != url_path(p.canonical):
        out.append("%s: refresh goes to %s but the canonical is %s" % (shown, p.refresh_to, p.canonical))
    if forward:
        if not p.refresh_to or url_path(p.refresh_to).startswith(FORWARD_PREFIXES):
            out.append("%s: a forwarding page must go to a main address, not %r" % (shown, p.refresh_to))
        if p.refresh_to and url_path(p.refresh_to) not in [url_path(h) for h in p.links]:
            out.append("%s: forwarding page has no visible link to %s" % (shown, p.refresh_to))
    return out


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
    counts = {"main": 0, "bh": 0}
    redirects = {"alias": 0, "forward": 0}
    smallest = {"main": (10**9, ""), "bh": (10**9, "")}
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
            shown = addr[:-len("index.html")] if addr.endswith("/index.html") else addr
            forward = addr.startswith(FORWARD_PREFIXES)
            # 5. redirect pages: exempt from the content rules, checked for their shape instead
            if p.refresh:
                redirects["forward" if forward else "alias"] += 1
                errors.extend(check_redirect(shown, p, forward))
                continue
            if forward:
                errors.append("%s: a real page under an old /new/ address; only forwarding pages belong there"
                              % shown)
                continue
            counts[fam] += 1
            parsed[addr] = p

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
            floor = MIN_BODY_WORDS[fam]
            if fam == "bh":
                box, label = "body", "<body>"
            elif addr in MAIN_ONLY:
                box, label, floor = "main", "<main>", MAIN_ONLY[addr]
            else:
                box, label = "article", "<article>"
            if box in ("main", "article") and not p.has[box]:
                errors.append("%s: no %s element (the page body was not drawn)" % (shown, label))
                n = 0
            else:
                # /bh/ pages end in a boilerplate footer after an <hr>; count only what is above it,
                # otherwise a blank /bh/ page would still show ~35 footer words.
                n = len(words(" ".join(p.before_hr if fam == "bh" else p.text[box])))
                if n < floor:
                    errors.append("%s: only %d words of body text in %s, need at least %d"
                                  % (shown, n, label, floor))
            # 3a. one main landmark on every main page
            if fam == "main" and p.n_main != 1:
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
        for prefix in ("", "/bh"):
            addr = "%s/%s/%s/index.html" % (prefix, section, slug)
            shown = addr[:-len("index.html")]
            p = parsed.get(addr)
            if p is None:
                errors.append("%s: built page is missing (source: content/%s/%s.md)"
                              % (shown, section, slug))
                continue
            checked += 1
            box = "body" if prefix == "/bh" else "article"
            hay = words(" ".join(p.text[box]) + " " + " ".join(p.h1s) + " " + p.title)
            # The /bh/ note pages are headed with the date, not the front-matter title
            # (e.g. "A Community Project"); the main page shows it. So notes check it on main only.
            title_shown = section != "notes" or prefix == ""
            if title and title_shown and not contains_run(hay, words(title)):
                errors.append("%s: the title from the source (%r) is not on the page" % (shown, title))
            for run in runs:
                if not contains_run(hay, run):
                    errors.append("%s: source text %r from content/%s/%s.md is not on the page"
                                  % (shown, " ".join(run), section, slug))

    print("check_content: %d main, %d /bh/ pages checked; %d redirect pages checked as redirects "
          "(%d aliases, %d forwarding pages at old /new/ addresses); %d source-vs-built comparisons"
          % (counts["main"], counts["bh"], sum(redirects.values()),
             redirects["alias"], redirects["forward"], checked))
    if stats:
        for fam in ("main", "bh"):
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
